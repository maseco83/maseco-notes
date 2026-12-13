# -*- coding: utf-8 -*-
"""把东财 f10 行业配置原始表，归一成 GICS 11 大类，修正市值单位，输出配置占比。

原始表有三个坑（都已处理）：
1. 同一板块有 5 套名称：GICS 简写（信息技术）、GICS 带英文（信息技术InformationTechnology）、
   带数字前缀（45信息技术）、港股口径（资讯科技业）、证监会门类（信息传输、软件和信息技术服务业）。
2. 市值单位不统一：GICS 行是元，证监会门类行是万元，直接相加会差 1 万倍。
   处理：按每只基金的「行业占净值比例合计」反推净值，净值 < 500 万的判为万元口径 ×1e4。
3. 报告期不同：以行内 截止时间 为准，只比同一截止时间。
"""
import os
import re
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data_cache", "fund_industry_raw.csv")

SECTORS = ["信息技术", "通信服务", "医疗保健", "金融", "房地产",
           "非必需消费品", "必需消费品", "工业", "能源", "原材料", "公用事业"]

# 关键词 -> 标准板块（顺序敏感，先匹配先得）
RULES = [
    ("信息传输", "信息技术"), ("软件和信息技术", "信息技术"),
    ("资讯科技", "信息技术"), ("信息科技", "信息技术"), ("信息技术", "信息技术"),
    ("科技", "信息技术"), ("电子", "信息技术"), ("半导体", "信息技术"),
    ("电信服务", "通信服务"), ("通讯业务", "通信服务"), ("通讯服务", "通信服务"),
    ("通讯", "通信服务"), ("通信服务", "通信服务"), ("传媒", "通信服务"),
    ("文化、体育和娱乐", "通信服务"), ("互联网", "通信服务"),
    ("医疗", "医疗保健"), ("医药", "医疗保健"), ("保健", "医疗保健"),
    ("卫生和社会工作", "医疗保健"),
    ("银行", "金融"), ("非银", "金融"), ("金融", "金融"), ("保险", "金融"),
    ("房地产", "房地产"), ("地产", "房地产"),
    ("非必需消费", "非必需消费品"), ("非日常生活消费", "非必需消费品"),
    ("消费者非必需", "非必需消费品"), ("可选消费", "非必需消费品"),
    ("汽车", "非必需消费品"), ("家电", "非必需消费品"), ("纺织", "非必需消费品"),
    ("商贸", "非必需消费品"), ("批发和零售", "非必需消费品"),
    ("住宿和餐饮", "非必需消费品"), ("社会服务", "非必需消费品"),
    ("教育", "非必需消费品"), ("居民服务", "非必需消费品"),
    ("必需消费", "必需消费品"), ("日常消费", "必需消费品"),
    ("消费者常用", "必需消费品"), ("非周期消费", "必需消费品"),
    ("食品", "必需消费品"), ("饮料", "必需消费品"), ("农业", "必需消费品"),
    ("农林牧渔", "必需消费品"),
    ("工业", "工业"), ("制造业", "工业"), ("机械设备", "工业"),
    ("国防军工", "工业"), ("建筑", "工业"), ("交通运输", "工业"),
    ("科学研究和技术服务", "工业"), ("电力设备", "工业"),
    ("能源", "能源"), ("煤炭", "能源"), ("石油", "能源"), ("采掘", "能源"),
    ("采矿", "能源"),
    ("材料", "原材料"), ("原材料", "原材料"), ("化工", "原材料"),
    ("有色金属", "原材料"), ("钢铁", "原材料"),
    ("公用事业", "公用事业"), ("电力、热力", "公用事业"), ("燃气", "公用事业"),
    ("环保", "公用事业"), ("水利", "公用事业"),
    ("租赁", "工业"), ("综合", "工业"),
]


def to_sector(name: str) -> str:
    s = re.sub(r"[A-Za-z]", "", str(name))      # 去英文
    s = re.sub(r"^[0-9]+", "", s)               # 去数字前缀
    s = s.replace(" ", "")
    for kw, sec in RULES:
        if kw in s:
            return sec
    return "未分类"


def fix_units(df: pd.DataFrame) -> pd.DataFrame:
    """按基金反推净值，把万元口径的市值抬到元。"""
    df = df.copy()
    key = ["基金代码", "截止时间"]
    g = df.groupby(key).agg(v=("市值", "sum"), p=("占净值比例", "sum"))
    nav = g["v"] / (g["p"] / 100).replace(0, np.nan)
    scale = np.where(nav < 5e6, 1e4, 1.0)       # 净值 <500万 => 万元口径
    g["scale"] = scale
    df = df.merge(g["scale"].reset_index(), on=key, how="left")
    df["市值_元"] = df["市值"] * df["scale"]
    return df


def classify_system(name: str) -> str:
    s = str(name)
    if any(k in s for k in ("信息传输", "制造业", "采矿业", "批发和零售业", "交通运输、仓储")):
        return "证监会"
    if any(k in s for k in ("资讯科技", "地产建筑", "电讯", "原材料业", "必需性消费")):
        return "港股GICS"
    return "GICS"


def load() -> pd.DataFrame:
    df = pd.read_csv(RAW)
    df["截止时间"] = pd.to_datetime(df["截止时间"])
    df["占净值比例"] = pd.to_numeric(df["占净值比例"], errors="coerce").fillna(0)
    df["市值"] = pd.to_numeric(df["市值"], errors="coerce").fillna(0)
    df["板块"] = df["行业类别"].map(to_sector)
    df["口径"] = df["行业类别"].map(classify_system)
    return fix_units(df)


def gics_only(df: pd.DataFrame) -> pd.DataFrame:
    """只保留 GICS 口径的基金。

    1197 只基金走的是证监会门类口径（把「制造业」当一个大类，占净值 60%+），
    与 GICS 的 11 板块不可加总；混在一起会把制造业全压进「工业」，制造业虚高、TMT/医药虚低。
    所以剔除这 1197 只，只用口径一致的 GICS 基金。
    """
    bad = set(df.loc[df["口径"] != "GICS", "基金代码"])
    out = df[~df["基金代码"].isin(bad)]
    print(f"剔除非 GICS 口径基金 {len(bad)} 只，保留 {out['基金代码'].nunique()} 只")
    return out


def snapshot(df: pd.DataFrame, ts) -> pd.DataFrame:
    return df[df["截止时间"] == pd.Timestamp(ts)]


def main():
    df = load()
    df = gics_only(df)
    periods = sorted(df["截止时间"].unique())
    latest = periods[-1]
    print("报告期：", [pd.Timestamp(p).strftime("%Y-%m-%d") for p in periods])
    print("未分类占比检查：",
          f"{(df.loc[df['板块']=='未分类','市值_元'].sum()/df['市值_元'].sum()):.3%}")

    cur = snapshot(df, latest)
    # 只用两个期都出现的基金，保证可比
    prev_ts = periods[-2] if len(periods) > 1 else None
    prev = snapshot(df, prev_ts) if prev_ts is not None else None
    if prev is not None:
        common = set(cur["基金代码"]) & set(prev["基金代码"])
        cur_p, prev_p = cur[cur["基金代码"].isin(common)], prev[prev["基金代码"].isin(common)]
        print(f"可比样本：{len(common)} 只基金")
    else:
        cur_p, prev_p = cur, None

    def agg(d):
        s = d.groupby("板块")["市值_元"].sum()
        return s / s.sum() * 100

    now = agg(cur_p)
    tab = pd.DataFrame({"占比": now})
    if prev_p is not None:
        tab["上季占比"] = agg(prev_p)
        tab["环比pp"] = tab["占比"] - tab["上季占比"]
    # 单只基金中位数（典型基金配置多少）
    med = cur_p.groupby(["基金代码", "板块"])["占净值比例"].sum().groupby("板块").median()
    tab["单基中位数"] = med
    tab["配置基金数"] = cur_p.groupby("板块")["基金代码"].nunique()
    tab = tab.reindex([s for s in SECTORS if s in tab.index] +
                      [s for s in tab.index if s not in SECTORS])
    tab = tab.sort_values("占比", ascending=False)

    BIG6 = {"信息技术": "TMT", "通信服务": "TMT", "医疗保健": "医药",
            "金融": "金融地产", "房地产": "金融地产",
            "非必需消费品": "消费", "必需消费品": "消费",
            "工业": "制造", "能源": "周期", "原材料": "周期", "公用事业": "周期"}
    cls = tab.copy()
    cls["大类"] = cls.index.map(BIG6).fillna("其他")
    cls6 = cls.groupby("大类")[["占比"]].sum()
    if "环比pp" in cls.columns:
        cls6["环比pp"] = cls.groupby("大类")["环比pp"].sum()
    cls6 = cls6.sort_values("占比", ascending=False)

    print("\n=== 六大类 ===")
    print(cls6.round(2).to_string())
    print("\n=== GICS 11 大类 ===")
    print(tab.round(2).to_string())
    print(f"\n口径：{cur_p['基金代码'].nunique()} 只基金市值加权，"
          f"报告期 {pd.Timestamp(latest).date()}")

    tab.round(3).to_csv(os.path.join(ROOT, "基金行业配置_GICS明细.csv"), encoding="utf-8-sig")
    cls6.round(3).to_csv(os.path.join(ROOT, "基金行业配置_六大类.csv"), encoding="utf-8-sig")
    print("CSV 已更新")


if __name__ == "__main__":
    main()
