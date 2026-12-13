# -*- coding: utf-8 -*-
"""公募基金行业配置测算（东财 f10 行业配置口径，GICS 板块）。

为什么不用申万/股票持仓表：
  申万 akshare 页面改版后 sw_index_*_info 全部 NoneType；东财 push2 行情接口本机整段断连。
  东财基金 f10 接口（fund.eastmoney.com）稳定，单只 0.3 秒，且口径本身就是「行业占净值比例」，
  比从持仓表反推更准（它包含全部持仓，不只是前十大重仓股）。

抽样说明：股票型每 3 只取 1、混合型每 10 只取 1，约 1200 只，按持股市值加权。
"""
import os
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

import akshare as ak
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data_cache")
os.makedirs(CACHE, exist_ok=True)

# GICS 板块 -> 六大类
BIG6 = {
    "信息技术": "TMT", "电信服务": "TMT", "通信服务": "TMT",
    "医疗保健": "医药",
    "金融": "金融地产", "房地产": "金融地产",
    "非必需消费品": "消费", "必需消费品": "消费",
    "能源": "周期", "原材料": "周期", "公用事业": "周期",
    "工业": "制造",
}


def universe() -> list:
    p = os.path.join(CACHE, "fund_universe.csv")
    if os.path.exists(p):
        return pd.read_csv(p, dtype={"code": str})["code"].tolist()
    codes = []
    for sym, step in [("股票型", 3), ("混合型", 10)]:
        try:
            d = ak.fund_open_fund_rank_em(symbol=sym)
            codes += d["基金代码"].astype(str).str.zfill(6).tolist()[::step]
        except Exception as e:  # noqa: BLE001
            print(f"  {sym} 列表失败 {type(e).__name__}")
    codes = sorted(set(codes))
    pd.DataFrame({"code": codes}).to_csv(p, index=False)
    print(f"抽样池：{len(codes)} 只基金")
    return codes


def fetch_one(code: str, retries: int = 3):
    for i in range(retries):
        try:
            d = ak.fund_portfolio_industry_allocation_em(symbol=code, date="2026")
            if d is None or d.empty:
                return None
            d = d.copy()
            d["基金代码"] = code
            return d
        except Exception:  # noqa: BLE001
            time.sleep(0.5 * (i + 1))
    return None


def collect(refresh: bool = False) -> pd.DataFrame:
    p = os.path.join(CACHE, "fund_industry_raw.csv")
    if os.path.exists(p) and not refresh:
        return pd.read_csv(p)
    codes = universe()
    frames, t0 = [], time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, d in enumerate(ex.map(fetch_one, codes)):
            if d is not None:
                frames.append(d)
            if (i + 1) % 100 == 0:
                print(f"  {i+1}/{len(codes)}  成功 {len(frames)}  用时 {time.time()-t0:.0f}s")
    df = pd.concat(frames, ignore_index=True)
    df.to_csv(p, index=False)
    print(f"原始数据：{len(df)} 行 / {df['基金代码'].nunique()} 只基金")
    return df


def main():
    raw = collect()
    raw["截止时间"] = pd.to_datetime(raw["截止时间"])
    latest = raw["截止时间"].max()
    prev = sorted(raw["截止时间"].unique())[-2] if raw["截止时间"].nunique() > 1 else None
    print(f"最新报告期 {latest.date()}，对比期 {pd.Timestamp(prev).date() if prev is not None else '无'}")

    def snap(ts):
        d = raw[raw["截止时间"] == pd.Timestamp(ts)].copy()
        d["行业"] = d["行业类别"].astype(str).str.strip()
        d["市值"] = pd.to_numeric(d["市值"], errors="coerce")
        d["占净值比例"] = pd.to_numeric(d["占净值比例"], errors="coerce")
        return d.dropna(subset=["市值"])

    cur, old = snap(latest), snap(prev) if prev is not None else None

    agg = cur.groupby("行业").agg(市值=("市值", "sum"),
                                  基金数=("基金代码", "nunique"),
                                  单基中位数=("占净值比例", "median")).sort_values("市值", ascending=False)
    agg["占比"] = agg["市值"] / agg["市值"].sum() * 100
    tab = agg[["占比", "单基中位数", "基金数"]].copy()
    tab["类别"] = tab.index.map(BIG6).fillna("其他")
    if old is not None:
        o = old.groupby("行业")["市值"].sum()
        o = o / o.sum() * 100
        tab["上季占比"] = tab.index.map(o)
        tab["环比pp"] = tab["占比"] - tab["上季占比"]
    tab = tab.sort_values("占比", ascending=False)

    cls = tab.groupby("类别")[["占比", "单基中位数"]].sum().sort_values("占比", ascending=False)
    if "环比pp" in tab.columns:
        cls["环比pp"] = tab.groupby("类别")["环比pp"].sum()

    print("\n=== 六大类（GICS 口径，市值加权） ===")
    print(cls.round(2).to_string())
    print("\n=== 细分板块 ===")
    print(tab.round(2).to_string())
    print(f"\n样本：{cur['基金代码'].nunique()} 只基金，{len(cur)} 条行业记录")

    tab.round(2).to_csv(os.path.join(ROOT, "基金行业配置_GICS明细.csv"), encoding="utf-8-sig")
    cls.round(2).to_csv(os.path.join(ROOT, "基金行业配置_六大类.csv"), encoding="utf-8-sig")
    print(f"CSV 已存 {ROOT}")


if __name__ == "__main__":
    main()
