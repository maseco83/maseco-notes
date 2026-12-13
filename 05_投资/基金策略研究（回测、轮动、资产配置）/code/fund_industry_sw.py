# -*- coding: utf-8 -*-
"""公募基金行业配置（申万一级口径，自下而上从持仓表聚合）。

链路：
  巨潮 fund_report_stock_cninfo（全市场基金股票持仓，按报告期，单位万元）
  ×  巨潮 stock_industry_change_cninfo（逐股申万行业分类，取最新一条的「行业门类」=申万一级）
  →  一级行业占比 / 六大类 / 环比 / 相对沪深300 超低配

口径说明（必须随结论说）：
- 一季报、三季报只披露前十大重仓股 → 该期是「重仓股口径」，行业占比被重仓股放大；
  半年报（0630）、年报（1231）披露全部持仓 → 全持仓口径，更接近真实配置。
- 巨潮持仓表只含 A 股，港股通/QDII 的港股持仓不在此表，会被漏掉。
- 申万一级 31 个行业，映射不到的回落到中证一级，仍不到的记为未分类。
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

SW6 = {
    "电子": "TMT", "计算机": "TMT", "通信": "TMT", "传媒": "TMT",
    "医药生物": "医药",
    "银行": "金融地产", "非银金融": "金融地产", "房地产": "金融地产",
    "食品饮料": "消费", "家用电器": "消费", "纺织服饰": "消费", "轻工制造": "消费",
    "商贸零售": "消费", "社会服务": "消费", "美容护理": "消费", "农林牧渔": "消费",
    "基础化工": "周期", "钢铁": "周期", "有色金属": "周期", "煤炭": "周期",
    "石油石化": "周期", "建筑材料": "周期", "建筑装饰": "周期", "公用事业": "周期",
    "交通运输": "周期", "环保": "周期", "综合": "周期",
    "电力设备": "制造", "机械设备": "制造", "国防军工": "制造", "汽车": "制造",
}
# 中证一级兜底映射
CSI6 = {
    "信息技术": "TMT", "通信服务": "TMT", "医药卫生": "医药",
    "金融地产": "金融地产", "可选消费": "消费", "主要消费": "消费",
    "工业": "制造", "能源": "周期", "原材料": "周期", "公用事业": "周期",
}
# 申万 2014 版旧行业名 -> 2021 版新名（部分个股分类未更新，不改会掉进「其他」）
SW_RENAME = {
    "化工": "基础化工", "电气设备": "电力设备", "纺织服装": "纺织服饰",
    "商业贸易": "商贸零售", "采掘": "煤炭", "休闲服务": "社会服务",
    "电子元器件": "电子",
}


def _retry(fn, times=4, delay=1.0):
    last = None
    for i in range(times):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(delay * (i + 1))
    raise last


def stock_industry(code: str):
    """单只股票 -> (申万一级, 中证一级)。"""
    try:
        d = ak.stock_industry_change_cninfo(symbol=code, start_date="19900101",
                                            end_date="20261231")
    except Exception:  # noqa: BLE001
        return code, None, None
    if d is None or d.empty:
        return code, None, None
    d = d.copy()
    d["变更日期"] = pd.to_datetime(d["变更日期"], errors="coerce")
    sw = d[d["分类标准"].astype(str).str.contains("申银万国")].sort_values("变更日期")
    cs = d[d["分类标准"].astype(str).str.contains("中证行业")].sort_values("变更日期")
    sw1 = sw["行业门类"].iloc[-1] if len(sw) else None
    cs1 = cs["行业门类"].iloc[-1] if len(cs) else None
    return code, sw1, cs1


def industry_map(codes, refresh: bool = False) -> pd.DataFrame:
    p = os.path.join(CACHE, "stock_industry_sw.csv")
    if os.path.exists(p) and not refresh:
        return pd.read_csv(p, dtype={"code": str})
    out, t0 = [], time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, r in enumerate(ex.map(stock_industry, codes)):
            out.append(r)
            if (i + 1) % 300 == 0:
                print(f"  行业映射 {i+1}/{len(codes)}  {time.time()-t0:.0f}s")
    df = pd.DataFrame(out, columns=["code", "sw1", "cs1"])
    df.to_csv(p, index=False)
    print(f"行业映射完成 {len(df)} 只，申万命中 {df['sw1'].notna().mean():.1%}")
    return df


def fund_holding(date: str) -> pd.DataFrame:
    p = os.path.join(CACHE, f"fund_hold_{date}.csv")
    if os.path.exists(p):
        return pd.read_csv(p, dtype={"code": str})
    d = _retry(lambda: ak.fund_report_stock_cninfo(date=date))
    df = pd.DataFrame({
        "code": d["股票代码"].astype(str).str.zfill(6),
        "name": d["股票简称"],
        "funds": pd.to_numeric(d["基金覆盖家数"], errors="coerce"),
        "value": pd.to_numeric(d["持股总市值"], errors="coerce"),   # 万元
    }).dropna(subset=["value"])
    df.to_csv(p, index=False)
    return df


def main():
    periods = ["20260930", "20260630", "20260331", "20251231"]
    holds = {p: fund_holding(p) for p in periods}
    print("持仓表：", {p: len(h) for p, h in holds.items()})

    codes = sorted(set().union(*[set(h["code"]) for h in holds.values()]))
    mp = industry_map(codes)
    mp["一级"] = mp["sw1"].fillna(mp["cs1"]).replace(SW_RENAME)
    mp["类别"] = mp["一级"].map(SW6).fillna(mp["一级"].map(CSI6)).fillna("其他")
    mp["口径"] = mp["sw1"].map(lambda x: "申万" if pd.notna(x) else "中证")

    tabs = {}
    for p, h in holds.items():
        m = h.merge(mp, on="code", how="left")
        cov = m.loc[m["一级"].notna(), "value"].sum() / m["value"].sum()
        g = m.dropna(subset=["一级"]).groupby("一级")["value"].sum()
        tabs[p] = g / g.sum() * 100
        print(f"{p}：{len(h)} 只股票，行业覆盖市值 {cov:.2%}，"
              f"申万命中 {mp['口径'].eq('申万').mean():.1%}")

    tab = pd.DataFrame({"26Q3": tabs["20260930"], "26Q2": tabs["20260630"],
                        "26Q1": tabs["20260331"], "25年报": tabs["20251231"]})
    tab["类别"] = tab.index.map(SW6).fillna("其他")
    tab["Q3环比pp"] = tab["26Q3"] - tab["26Q2"]
    tab["较25年报pp"] = tab["26Q3"] - tab["25年报"]

    bench = None
    try:
        d = _retry(lambda: ak.index_stock_cons_weight_csindex(symbol="000300"))
        d["code"] = d["成分券代码"].astype(str).str.zfill(6)
        d["w"] = pd.to_numeric(d["权重"], errors="coerce")
        bm = d.merge(mp, on="code", how="left")
        b = bm.dropna(subset=["一级"]).groupby("一级")["w"].sum()
        bench = b / b.sum() * 100
        tab["沪深300权重"] = tab.index.map(bench)
        tab["超低配pp"] = tab["26Q3"] - tab["沪深300权重"]
    except Exception as e:  # noqa: BLE001
        print("沪深300 权重拉取失败：", type(e).__name__)

    tab = tab.sort_values("26Q3", ascending=False)
    cols = ["类别", "26Q3", "26Q2", "26Q1", "25年报", "Q3环比pp", "较25年报pp"] + \
           (["沪深300权重", "超低配pp"] if bench is not None else [])
    tab = tab[cols].round(2)

    cls = tab.groupby("类别")[["26Q3", "26Q2", "25年报", "Q3环比pp", "较25年报pp"]].sum().round(2)
    if bench is not None:
        cls["沪深300权重"] = tab.groupby("类别")["沪深300权重"].sum().round(2)
        cls["超低配pp"] = tab.groupby("类别")["超低配pp"].sum().round(2)
    cls = cls.sort_values("26Q3", ascending=False)

    print("\n=== 六大类 ===")
    print(cls.to_string())
    print("\n=== 申万一级明细 ===")
    print(tab.to_string())
    print("\n说明：26Q3 为三季报口径（只含前十大重仓股），26Q2 为半年报口径（全持仓）")

    tab.to_csv(os.path.join(ROOT, "基金行业配置_申万一级.csv"), encoding="utf-8-sig")
    cls.to_csv(os.path.join(ROOT, "基金行业配置_六大类.csv"), encoding="utf-8-sig")
    print("CSV 已存")


if __name__ == "__main__":
    main()
