# -*- coding: utf-8 -*-
"""主流指数估值分位 v3：中证官网 PE 序列落盘缓存 + 串行退避，蛋卷交叉校验。

为什么要缓存：中证 index-perf 并发几十个请求就会被 WAF 拦成 403（返回 HTML 而不是 JSON），
一旦落盘，后续重跑不用再打官网；403 时按 30s 递增退避。

输出两套分位，必须分开呈现：
- 中证官网自算：2014-01 起日频 PE-TTM，样本约 3000 天，两个窗口（全样本 / 近10年）。
- 蛋卷 pe_percentile：窗口含 2005-2013，比中证长，同一条指数数值会不一致，只作参考。
"""
import json
import os
import time
import warnings

import pandas as pd
import requests

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data_cache", "csindex_pe")
os.makedirs(CACHE, exist_ok=True)

H = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
     "Referer": "https://www.csindex.com.cn/"}

# (代码, 名称白名单, 类别, 蛋卷代码)
UNIVERSE = [
    ("000300", ["沪深300"], "宽基", "SH000300"),
    ("000905", ["中证500"], "宽基", "SH000905"),
    ("000852", ["中证1000"], "宽基", "SH000852"),
    ("000016", ["上证50"], "宽基", "SH000016"),
    ("000510", ["A500"], "宽基", None),
    ("000688", ["科创50"], "宽基", "SH000688"),
    ("000903", ["中证A100", "中证100"], "宽基", None),
    ("000985", ["中证全指"], "宽基", None),
    ("000922", ["红利"], "红利", "SH000922"),
    ("930955", ["红利低波"], "红利", None),
    ("H30269", ["红利低波"], "红利", "CSIH30269"),
    ("930914", ["高股息"], "红利", None),
    ("000928", ["能源"], "行业", None),
    ("000929", ["材料"], "行业", "SH000929"),
    ("000930", ["工业"], "行业", "SH000930"),
    ("000931", ["可选"], "行业", "SH000931"),
    ("000932", ["消费"], "行业", "SH000932"),
    ("000933", ["医卫", "医药"], "行业", "SH000933"),
    ("000934", ["金地", "金融"], "行业", "SH000934"),
    ("000935", ["信息"], "行业", None),
    ("000937", ["公用"], "行业", None),
    ("930601", ["软件"], "主题", None),
    ("931160", ["通信设备"], "主题", None),
    ("931743", ["半导体"], "主题", None),
    ("931151", ["光伏"], "主题", None),
    ("930997", ["新能源车"], "主题", None),
    ("H30590", ["机器人"], "主题", None),
    ("930726", ["生医"], "主题", None),
    ("000827", ["环保"], "主题", "SH000827"),
    ("399975", ["证券"], "行业", "SZ399975"),
    ("399989", ["医疗"], "行业", "SZ399989"),
    ("399808", ["新能"], "主题", "SZ399808"),
    ("399006", ["创业板"], "宽基", "SZ399006"),
    ("399330", ["深证100"], "宽基", "SZ399330"),
    ("HKHSTECH", ["恒生科技"], "跨境", "HKHSTECH"),
    ("HKHSI", ["恒生"], "跨境", "HKHSI"),
    ("NDX", ["纳斯达克100"], "跨境", "NDX"),
]


def fetch_csindex(code: str):
    p = os.path.join(CACHE, f"{code}.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    for i in range(5):
        try:
            r = requests.get("https://www.csindex.com.cn/csindex-home/perf/index-perf",
                             params={"indexCode": code, "startDate": "20140101",
                                     "endDate": time.strftime("%Y%m%d")},
                             headers=H, timeout=25)
            if r.status_code != 200 or not r.text.lstrip().startswith("{"):
                raise ValueError(f"HTTP{r.status_code}/非JSON")
            data = r.json().get("data") or []
            if data:
                json.dump(data, open(p, "w", encoding="utf-8"))
                return data
            return []
        except Exception as e:  # noqa: BLE001
            print(f"    {code} 第{i+1}次失败 {str(e)[:40]}，退避 {20*(i+1)}s")
            time.sleep(20 * (i + 1))
    return []


def fetch_danjuan(dj: str):
    p = os.path.join(CACHE, f"dj_{dj}.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    try:
        r = requests.get(f"https://danjuanfunds.com/djapi/index_eva/detail/{dj}",
                         headers={"Referer": "https://danjuanfunds.com/",
                                  "User-Agent": H["User-Agent"]}, timeout=15)
        d = (r.json() or {}).get("data") or {}
        if d:
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        return d
    except Exception:  # noqa: BLE001
        return {}


def pct(s, v):
    return float((s <= v).mean() * 100)


def main():
    rows = []
    for code, kws, cat, dj in UNIVERSE:
        out = {"代码": code, "类别": cat}
        data = fetch_csindex(code)
        if data:
            df = pd.DataFrame(data)
            name = str(df["indexNameCn"].iloc[0])
            if not any(k in name for k in kws):
                out["_err"] = f"名称不符:{name}"
            else:
                df["tradeDate"] = pd.to_datetime(df["tradeDate"], format="%Y%m%d")
                df["pe"] = pd.to_numeric(df["peg"], errors="coerce")
                df = df.dropna(subset=["pe"]).sort_values("tradeDate")
                cur = df["pe"].iloc[-1]
                ten = df[df["tradeDate"] >= df["tradeDate"].max() - pd.Timedelta(days=3653)]
                mn = df["pe"].min()
                out.update({"名称": name, "PE": round(cur, 2),
                            "分位_近10年": round(pct(ten["pe"], cur), 1),
                            "分位_全样本": round(pct(df["pe"], cur), 1),
                            "样本起点": df["tradeDate"].iloc[0].strftime("%Y-%m"),
                            "样本数": len(df),
                            "历史最低PE": round(mn, 2),
                            "最低PE日期": df.loc[df["pe"].idxmin(), "tradeDate"].strftime("%Y-%m"),
                            "距最低%": round((cur / mn - 1) * 100, 1)})
        else:
            out.setdefault("_err", "中证无数据/被限流")

        if dj:
            d = fetch_danjuan(dj)
            if d:
                out.setdefault("名称", d.get("name"))
                out["蛋卷_PE"] = d.get("pe")
                out["蛋卷_分位"] = (round(float(d["pe_percentile"]) * 100, 1)
                                   if d.get("pe_percentile") is not None else None)
                out["PB"] = d.get("pb")
                out["PB分位"] = (round(float(d["pb_percentile"]) * 100, 1)
                                 if d.get("pb_percentile") is not None else None)
                out["股息率%"] = (round(float(d["yeild"]) * 100, 2)
                                  if d.get("yeild") is not None else None)
        rows.append(out)
        time.sleep(1.2)          # 串行，避免触发 WAF

    df = pd.DataFrame(rows)
    df["分位参考"] = df.get("分位_近10年").fillna(df.get("蛋卷_分位"))
    df["分位来源"] = ["中证官网·近10年" if pd.notna(v) else
                     ("蛋卷·全历史" if pd.notna(d) else None)
                     for v, d in zip(df.get("分位_近10年", pd.Series()),
                                     df.get("蛋卷_分位", pd.Series()))]
    df = df.sort_values("分位参考", na_position="last")

    print(df.to_string(index=False))
    df.to_csv(os.path.join(ROOT, "指数估值分位.csv"), index=False, encoding="utf-8-sig")
    print("\nCSV 已存；缺中证数据：",
          df.loc[df.get("分位_近10年", pd.Series()).isna(), "代码"].tolist())


if __name__ == "__main__":
    main()
