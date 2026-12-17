# -*- coding: utf-8 -*-
"""博格三因子（股息率 + 盈利增速 + 估值变化）在指数/ETF 上的精确分解与前瞻检验
数据源：中证官网 index-perf（日频，close + PEG=PE-TTM），全收益指数同接口可得。
恒等式：1+总收益 = (1+股息贡献) × (1+EPS增速) × (1+PE变化)，三项可精确闭合，无估算。
"""
import os, json, warnings
import numpy as np
import pandas as pd
import requests

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(BASE, "data_cache", "bogle")
os.makedirs(CACHE, exist_ok=True)

# 价格指数 / 全收益指数 配对
PAIRS = {
    "沪深300":   ("000300", "H00300", "宽基"),
    "中证500":   ("000905", "H00905", "宽基"),
    "中证红利":  ("000922", "H00922", "策略红利"),
    "红利低波":  ("H30269", "H20269", "策略红利"),
    "800消费":   ("000932", "H00932", "行业消费"),
    "800医卫":   ("000933", "H00933", "行业医药"),
    "半导体":    ("H30184", "H20184", "行业科技"),
}


def fetch(code, s="20131201", e="20261215"):
    fp = os.path.join(CACHE, f"{code}.csv")
    if os.path.exists(fp):
        df = pd.read_csv(fp, parse_dates=["date"])
        if len(df) > 500:
            return df
    url = (f"https://www.csindex.com.cn/csindex-home/perf/index-perf"
           f"?indexCode={code}&startDate={s}&endDate={e}")
    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    d = r.json().get("data") or []
    df = pd.DataFrame([{"date": x["tradeDate"], "close": x["close"], "pe": x["peg"]} for x in d])
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    df = df.sort_values("date").reset_index(drop=True)
    df.to_csv(fp, index=False)
    return df


def ann(mult, years):
    return mult ** (1.0 / years) - 1.0


def decompose(px, tr, start=None, end=None):
    """精确三因子分解，返回各项年化贡献（几何口径，可乘性闭合）"""
    a = px if start is None else px[px.date >= start]
    b = tr if start is None else tr[tr.date >= start]
    if end is not None:
        a, b = a[a.date <= end], b[b.date <= end]
    mg = pd.merge(a[["date", "close", "pe"]], b[["date", "close"]], on="date", suffixes=("_p", "_t"))
    mg = mg[(mg.pe > 0) & mg.pe.notna() & (mg.close_p > 0) & (mg.close_t > 0)]
    if len(mg) < 200:
        return None
    mg = mg.reset_index(drop=True)
    s, e = mg.iloc[0], mg.iloc[-1]
    years = (e.date - s.date).days / 365.25
    r_tot = ann(e.close_t / s.close_t, years)
    r_div = ann(e.close_t / s.close_t / (e.close_p / s.close_p), years)
    eps_s, eps_e = s.close_p / s.pe, e.close_p / e.pe
    r_eps = ann(eps_e / eps_s, years)
    r_pe = ann(e.pe / s.pe, years)
    return dict(start=s.date.date(), end=e.date.date(), years=round(years, 2),
                total=r_tot, div=r_div, eps=r_eps, pe=r_pe,
                pe_start=s.pe, pe_end=e.pe,
                close_p=s.close_p, close_p_end=e.close_p,
                tr=s.close_t, tr_end=e.close_t,
                check=(1 + r_div) * (1 + r_eps) * (1 + r_pe) - (1 + r_tot))


def main():
    data = {}
    for name, (p, t, kind) in PAIRS.items():
        px, tr = fetch(p), fetch(t)
        if len(px) < 200 or len(tr) < 200:
            print(f"[skip] {name} 数据不足 px={len(px)} tr={len(tr)}")
            continue
        data[name] = (px, tr, kind)
        print(f"[ok] {name:8s} px={len(px)} tr={len(tr)}  {px.date.min().date()}~{px.date.max().date()}  PE {px.iloc[-1].pe}")

    print("\n" + "=" * 108)
    print("表1  全区间精确三因子分解（几何口径，乘性闭合；单位：年化 %）")
    print("=" * 108)
    rows = []
    for name, (px, tr, kind) in data.items():
        r = decompose(px, tr)
        if not r:
            continue
        rows.append(dict(类别=kind, 标的=name, 起=r["start"], 止=r["end"], 年数=r["years"],
                         总收益=r["total"] * 100, 股息=r["div"] * 100, EPS增速=r["eps"] * 100,
                         PE变化=r["pe"] * 100, PE起=r["pe_start"], PE止=r["pe_end"],
                         闭合误差=r["check"] * 100))
    t1 = pd.DataFrame(rows).sort_values("总收益", ascending=False)
    print(t1.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
    t1.to_csv(os.path.join(CACHE, "t1_full_decompose.csv"), index=False, encoding="utf-8-sig")

    print("\n" + "=" * 108)
    print("表2  分区间归因：三项贡献如何漂移（年化 %）")
    print("=" * 108)
    segs = [("2014-01-01", "2017-12-31"), ("2018-01-01", "2020-12-31"),
            ("2021-01-01", "2023-12-31"), ("2024-01-01", "2026-12-31")]
    seg_rows = []
    for name, (px, tr, kind) in data.items():
        for s, e in segs:
            r = decompose(px, tr, s, e)
            if not r or r["years"] < 1.5:
                continue
            seg_rows.append(dict(标的=name, 区间=f"{s[:4]}-{e[:4]}", 年数=r["years"],
                                 总收益=r["total"] * 100, 股息=r["div"] * 100,
                                 EPS=r["eps"] * 100, PE=r["pe"] * 100))
    t2 = pd.DataFrame(seg_rows)
    print(t2.pivot_table(index="标的", columns="区间",
                         values=["总收益", "股息", "EPS", "PE"]).round(2).to_string())
    t2.to_csv(os.path.join(CACHE, "t2_segment.csv"), index=False, encoding="utf-8-sig")

    # ---------- 前瞻检验：起始 PE 分位 -> 未来收益 ----------
    print("\n" + "=" * 108)
    print("表3  前瞻检验：起始 PE 5年分位 分档 -> 未来 3 年年化收益（沪深300 / 中证红利）")
    print("=" * 108)
    fwd_rows = []
    for name in ["沪深300", "中证500", "中证红利", "红利低波"]:
        if name not in data:
            continue
        px, tr, kind = data[name]
        mg = pd.merge(px[["date", "close", "pe"]], tr[["date", "close"]], on="date", suffixes=("_p", "_t"))
        mg = mg[(mg.pe > 0) & mg.pe.notna()].reset_index(drop=True)
        mg["pct"] = mg.pe.rolling(1260, min_periods=756).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
        for hz, col in [(3, "fwd3"), (5, "fwd5")]:
            n = int(hz * 252)
            mg[col] = (mg.close_t.shift(-n) / mg.close_t) ** (1 / hz) - 1
        sub = mg.dropna(subset=["pct", "fwd3"])
        sub = sub[sub.date >= "2019-01-01"]
        bins = [-0.01, 0.2, 0.4, 0.6, 0.8, 1.01]
        labels = ["0-20%(极低估)", "20-40%", "40-60%", "60-80%", "80-100%(极高估)"]
        sub = sub.assign(档=pd.cut(sub["pct"], bins, labels=labels))
        for lab in labels:
            g = sub[sub["档"] == lab]
            if len(g) < 20:
                continue
            fwd_rows.append(dict(标的=name, 档位=lab, 观测数=len(g),
                                 未来3年年化=g.fwd3.mean() * 100,
                                 未来3年中位=g.fwd3.median() * 100,
                                 未来3年胜率=(g.fwd3 > 0).mean() * 100,
                                 未来5年年化=g.fwd5.mean() * 100 if g.fwd5.notna().any() else np.nan))
    t3 = pd.DataFrame(fwd_rows)
    if len(t3):
        print(t3.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
        t3.to_csv(os.path.join(CACHE, "t3_forward_test.csv"), index=False, encoding="utf-8-sig")

    # ---------- 当前快照 + 三情景 ----------
    print("\n" + "=" * 108)
    print("表4  当前快照（截至最新交易日）与三情景 10 年测算")
    print("=" * 108)
    snap = []
    for name, (px, tr, kind) in data.items():
        mg = pd.merge(px[["date", "close", "pe"]], tr[["date", "close"]], on="date", suffixes=("_p", "_t"))
        mg = mg[(mg.pe > 0) & mg.pe.notna()].reset_index(drop=True)
        last = mg.iloc[-1]
        y1 = mg.iloc[-252]
        div_ttm = (last.close_t / y1.close_t) / (last.close_p / y1.close_p) - 1
        pct5 = (mg.pe.tail(1260)[:-1] < last.pe).mean()
        eps5 = decompose(px, tr, start=str((last.date - pd.Timedelta(days=1826)).date()))["eps"]
        snap.append(dict(类别=kind, 标的=name, 日期=str(last.date.date()), PE=last.pe,
                         近一年股息贡献=div_ttm * 100, 当前PE分位5年=pct5 * 100, 近5年EPS增速=eps5 * 100))
    t4 = pd.DataFrame(snap)
    print(t4.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
    t4.to_csv(os.path.join(CACHE, "t4_snapshot.csv"), index=False, encoding="utf-8-sig")

    print("\n" + "-" * 108)
    print("三情景：预期年化 = 股息率 + EPS增速 + PE年化变化  （悲观/中性/乐观）")
    print("-" * 108)
    sc = []
    for _, r in t4.iterrows():
        d, g = r["近一年股息贡献"] / 100, r["近5年EPS增速"] / 100
        p0, pct = r["PE"], r["当前PE分位5年"] / 100
        # 估值回归假设：10 年后 PE 回到 5 年分位 25% / 50% / 75% 对应水平
        mg = None
        px, tr, kind = data[r["标的"]]
        pes = px[px.pe > 0].pe.tail(1260)
        q25, q50, q75 = np.percentile(pes, [25, 50, 75])
        for lab, pt, gg in [("悲观", q25, g * 0.5), ("中性", q50, g), ("乐观", q75, g * 1.25)]:
            pe_ann = (pt / p0) ** (1 / 10) - 1
            tot = (1 + d) * (1 + gg) * (1 + pe_ann) - 1
            sc.append(dict(标的=r["标的"], 情景=lab, 股息率=d * 100, EPS增速=gg * 100,
                           目标PE=round(pt, 2), PE年化=pe_ann * 100, 预期年化=tot * 100))
    t5 = pd.DataFrame(sc)
    print(t5.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
    t5.to_csv(os.path.join(CACHE, "t5_scenarios.csv"), index=False, encoding="utf-8-sig")
    print(f"\n[cache] {CACHE}")


if __name__ == "__main__":
    main()
