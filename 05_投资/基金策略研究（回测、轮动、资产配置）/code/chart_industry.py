# -*- coding: utf-8 -*-
"""基金行业配置图：六大类 基金 vs 沪深300，申万一级 top 10。"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FP = "/System/Library/Fonts/Hiragino Sans GB.ttc"
font_manager.fontManager.addfont(FP)
CN = font_manager.FontProperties(fname=FP).get_name()
plt.rcParams["font.family"] = CN
plt.rcParams["axes.unicode_minus"] = False

cls = pd.read_csv(os.path.join(ROOT, "基金行业配置_六大类.csv"), index_col=0)
tab = pd.read_csv(os.path.join(ROOT, "基金行业配置_申万一级.csv"), index_col=0)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 6.2), gridspec_kw={"width_ratios": [1, 1.15]})

c = cls.sort_values("26Q3")
y = range(len(c))
ax1.barh([i + 0.2 for i in y], c["26Q3"], height=0.38, color="#c0392b", label="公募基金（26Q3）")
ax1.barh([i - 0.2 for i in y], c["沪深300权重"], height=0.38, color="#7f8c8d", label="沪深300 权重")
ax1.set_yticks(list(y))
ax1.set_yticklabels(c.index)
ax1.set_xlabel("占股票投资市值 %")
ax1.set_title("六大类：基金配置 vs 沪深300", fontsize=13)
ax1.legend(frameon=False, loc="lower right", fontsize=9)
ax1.grid(axis="x", alpha=0.25)
for i, v in enumerate(c["26Q3"]):
    ax1.text(v + 0.6, i + 0.2, f"{v:.1f}%", va="center", fontsize=9, color="#c0392b")

top = tab.head(10).sort_values("26Q3")
y2 = range(len(top))
colors = ["#c0392b" if v >= 0 else "#27ae60" for v in top["超低配pp"]]
ax2.barh(list(y2), top["26Q3"], color="#c0392b", alpha=0.85, label="基金配置")
ax2.set_yticks(list(y2))
ax2.set_yticklabels(top.index)
ax2.set_xlabel("占股票投资市值 %")
ax2.set_title("申万一级 top10 与沪深300 的偏离", fontsize=13)
ax2.grid(axis="x", alpha=0.25)
for i, (v, d) in enumerate(zip(top["26Q3"], top["超低配pp"])):
    ax2.text(v + 0.4, i, f"{v:.1f}%  ({d:+.1f}pp vs 300)", va="center", fontsize=8.5)

ax2.legend(frameon=False, loc="lower right", fontsize=9)
fig.suptitle("公募基金行业配置（2026Q3 三季报，前十大重仓股口径，市值加权）", fontsize=14)
fig.tight_layout(rect=[0, 0, 1, 0.95])
out = os.path.join(ROOT, "基金行业配置.png")
fig.savefig(out, dpi=150)
print("saved", out, os.path.getsize(out))

# 同口径环比（季报 vs 季报、全持仓 vs 全持仓）
print("\n同口径变化：")
print("  26Q3 vs 26Q1（均为季报·前十大）：")
for k in cls.index:
    print(f"    {k}: {cls.loc[k,'26Q3']:.2f}% vs {tab.loc[tab['类别']==k,'26Q1'].sum():.2f}%"
          f"  ({cls.loc[k,'26Q3']-tab.loc[tab['类别']==k,'26Q1'].sum():+.2f}pp)")
