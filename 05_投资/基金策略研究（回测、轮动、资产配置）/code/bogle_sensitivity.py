# -*- coding: utf-8 -*-
"""博格三因子补充：EPS 增速的窗口敏感性 + 修正三情景 + 归因图
核心命题：股息率和 PE 都是可观测的当下值，只有「盈利增速」是隐藏变量，而它极不稳定。
"""
import os, warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

warnings.filterwarnings("ignore")
plt.rcParams["font.sans-serif"] = ["Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(BASE, "data_cache", "bogle")
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"

PAIRS = {
    "沪深300":  ("000300", "H00300"),
    "中证500":  ("000905", "H00905"),
    "中证红利": ("000922", "H00922"),
    "红利低波": ("H30269", "H20269"),
    "800消费":  ("000932", "H00932"),
    "800医卫":  ("000933", "H00933"),
    "半导体":   ("H30184", "H20184"),
}


def load(code):
    df = pd.read_csv(os.path.join(CACHE, f"{code}.csv"), parse_dates=["date"])
    return df[(df.pe > 0) & df.pe.notna()].reset_index(drop=True)


def ann(m, y):
    return m ** (1 / y) - 1


def eps_growth(px, years):
    """以最新交易日为终点，往前推 years 年，算隐含 EPS 年化增速"""
    end = px.iloc[-1]
    tgt = end.date - pd.Timedelta(days=int(years * 365.25))
    sub = px[px.date <= tgt]
    if len(sub) < 3:
        return np.nan
    s = sub.iloc[-1]
    y = (end.date - s.date).days / 365.25
    return ((end.close / end.pe) / (s.close / s.pe)) ** (1 / y) - 1


def div_contrib(px, tr, years):
    end_t, end_p = tr.iloc[-1].close, px.iloc[-1].close
    tgt = px.iloc[-1].date - pd.Timedelta(days=int(years * 365.25))
    s = px[px.date <= tgt]
    if len(s) < 3:
        return np.nan
    s = s.iloc[-1]
    st = tr[tr.date == s.date]
    if not len(st):
        return np.nan
    y = (px.iloc[-1].date - s.date).days / 365.25
    return ((end_t / st.iloc[0].close) / (end_p / s.close)) ** (1 / y) - 1


print("=" * 100)
print("表A  EPS 增速的窗口敏感性（同一个指数，只换回溯长度，年化 %）——这是公式里唯一「测不准」的项")
print("=" * 100)
rows = []
for name, (p, t) in PAIRS.items():
    px, tr = load(p), load(t)
    r = {"标的": name}
    for y in [3, 5, 8, 10, 12]:
        r[f"{y}年"] = eps_growth(px, y) * 100
    r["极差"] = np.nanmax([r[f"{y}年"] for y in [3, 5, 8, 10, 12]]) - np.nanmin([r[f"{y}年"] for y in [3, 5, 8, 10, 12]])
    rows.append(r)
tA = pd.DataFrame(rows)
print(tA.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
tA.to_csv(os.path.join(CACHE, "tA_eps_window.csv"), index=False, encoding="utf-8-sig")

print("\n" + "=" * 100)
print("表B  当前快照（截至最新交易日）：PE 5 年 vs 10 年分位 + 稳定锚")
print("=" * 100)
snap = []
for name, (p, t) in PAIRS.items():
    px, tr = load(p), load(t)
    last = px.iloc[-1]
    p5 = (px.pe.tail(1260)[:-1] < last.pe).mean() * 100
    p10 = (px.pe.tail(2520)[:-1] < last.pe).mean() * 100
    snap.append(dict(标的=name, 日期=str(last.date.date()), PE=last.pe,
                     PE分位5年=p5, PE分位10年=p10,
                     股息_12年=div_contrib(px, tr, 12) * 100,
                     股息_近1年=div_contrib(px, tr, 1) * 100,
                     EPS_12年锚=eps_growth(px, 12) * 100,
                     EPS_10年=eps_growth(px, 10) * 100,
                     EPS_5年=eps_growth(px, 5) * 100))
tB = pd.DataFrame(snap)
print(tB.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
tB.to_csv(os.path.join(CACHE, "tB_snapshot.csv"), index=False, encoding="utf-8-sig")

print("\n" + "=" * 100)
print("表C  修正三情景（10 年）：EPS 用「13 年长期锚」，估值项按 PE 分位回归假设")
print("     悲观=EPS 锚×0.4 + PE 回 25% 分位；中性=锚×1.0 + PE 回 50%；乐观=锚×1.0 + PE 不动")
print("=" * 100)
sc = []
for name, (p, t) in PAIRS.items():
    px, tr = load(p), load(t)
    last = px.iloc[-1]
    pes5 = px.pe.tail(1260)
    q25, q50 = np.percentile(pes5, [25, 50])
    d = div_contrib(px, tr, 1)
    g = eps_growth(px, 12)
    for lab, pt, gg in [("悲观", q25, g * 0.4), ("中性", q50, g), ("乐观", last.pe, g)]:
        pe_a = (pt / last.pe) ** (1 / 10) - 1
        sc.append(dict(标的=name, 情景=lab, 股息率=d * 100, EPS增速=gg * 100,
                       PE起=round(last.pe, 2), PE终=round(pt, 2),
                       PE年化=pe_a * 100, 预期年化=((1 + d) * (1 + gg) * (1 + pe_a) - 1) * 100))
tC = pd.DataFrame(sc)
print(tC.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
tC.to_csv(os.path.join(CACHE, "tC_scenarios_fixed.csv"), index=False, encoding="utf-8-sig")

# ---------------- 图：分年度三项贡献堆积（沪深300 / 中证红利） ----------------
def yearly_decomp(px, tr):
    mg = pd.merge(px[["date", "close", "pe"]], tr[["date", "close"]], on="date", suffixes=("_p", "_t"))
    mg = mg.dropna().reset_index(drop=True)
    out = []
    for yr, g in mg.groupby(mg.date.dt.year):
        if len(g) < 200:
            continue
        s, e = g.iloc[0], g.iloc[-1]
        tot = e.close_t / s.close_t - 1
        dv = (e.close_t / s.close_t) / (e.close_p / s.close_p) - 1
        eps = (e.close_p / e.pe) / (s.close_p / s.pe) - 1
        pe = e.pe / s.pe - 1
        # 改用对数贡献：log(1+总)=log(1+股息)+log(1+盈利)+log(1+估值)，加法堆叠精确闭合
        out.append(dict(年=yr, 股息=np.log1p(dv) * 100, 盈利=np.log1p(eps) * 100,
                        估值=np.log1p(pe) * 100, 合计=np.log1p(tot) * 100))
    return pd.DataFrame(out)


fig, axes = plt.subplots(2, 1, figsize=(14, 9.5))
for ax, name in zip(axes, ["沪深300", "中证红利"]):
    p_, t_ = PAIRS[name]
    d = yearly_decomp(load(p_), load(t_))
    x = np.arange(len(d))
    w = 0.2
    ax.bar(x - 1.5 * w, d["股息"], w, label="股息贡献", color="#2E7D32")
    ax.bar(x - 0.5 * w, d["盈利"], w, label="盈利增长", color="#1565C0")
    ax.bar(x + 0.5 * w, d["估值"], w, label="估值变化", color="#C62828")
    ax.bar(x + 1.5 * w, d["合计"], w, label="总收益（=三项合计）", color="#37474F", alpha=0.85)
    ax.axhline(0, color="#666", lw=0.9)
    ax.set_xticks(x)
    labs = [f"{y}*" if y == d["年"].max() else str(y) for y in d["年"]]
    ax.set_xticklabels(labs, rotation=0, fontsize=9)
    ax.set_title(f"{name}：三项收益来源逐年拆解（对数贡献口径，股息+盈利+估值 严格等于 总收益）", fontsize=12)
    ax.set_ylabel("对数贡献 %")
    ax.legend(loc="upper right", fontsize=9, ncol=4, framealpha=0.95)
    ax.grid(axis="y", alpha=0.25)
fig.text(0.01, 0.005, "* 2026 年为 1 月 1 日至 12 月 15 日，非完整年度。"
         "数据源：中证指数官网 index-perf（价格指数 + 全收益指数 + PE-TTM）。", fontsize=9, color="#555")
plt.tight_layout(rect=[0, 0.02, 1, 1])
fp = os.path.join(CACHE, "chart_bogle_yearly.png")
plt.savefig(fp, dpi=150, bbox_inches="tight")
print(f"[图] {fp}")
print(f"[cache] {CACHE}")