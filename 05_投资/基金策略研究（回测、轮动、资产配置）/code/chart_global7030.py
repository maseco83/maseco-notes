# -*- coding: utf-8 -*-
"""全球 70/30 回测曲线图（一次性版 + 定投版）"""
import os
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt_global7030 as g          # noqa: E402
import bt_global7030_dca as d      # noqa: E402
from data import load_panel, CACHE  # noqa: E402

warnings.filterwarnings("ignore")
plt.rcParams["font.family"] = "Hiragino Sans GB"
plt.rcParams["axes.unicode_minus"] = False

ROOT = os.path.dirname(CACHE)
px = load_panel(g.SPECS).loc[g.START:g.END].ffill()
sig = g.build_signals(px.index)

fig, axes = plt.subplots(1, 2, figsize=(15, 5.6))

ax = axes[0]
for mode, label, c in [("hold", "S1 买入持有 70/30", "#888"),
                       ("thresh", "S4 月度+5pp阈值", "#1f77b4"),
                       ("thresh_tilt", "S5 阈值+估值调速", "#d62728"),
                       ("thresh_tilt_flip", "S6 反向调速(对照)", "#2ca02c")]:
    eq, m = g.run(px, sig, mode)
    ax.plot(eq.index, eq / 1e4, label=f"{label}  {m['年化收益']*100:.2f}%/年", color=c, lw=1.4)
ax.set_title("一次性 100 万（2021-12-31 → 2026-12-04）", fontsize=12)
ax.set_ylabel("资产（万元）")
ax.legend(fontsize=8, loc="upper left")
ax.grid(alpha=.25)

ax = axes[1]
for mode, label, c in [("dca_fixed", "D1 定投+固定70/30", "#888"),
                       ("dca_tilt", "D3 定投+估值调速", "#d62728"),
                       ("dca_flip", "D4 反向调速(对照)", "#2ca02c")]:
    eq, m = d.run_dca(px, sig, mode)
    ax.plot(eq.index, eq / 1e4, label=f"{label}  IRR {m['年化IRR']*100:.2f}%", color=c, lw=1.4)
ax.set_title("定投：初始 10 万 + 月 1 万（60 期）", fontsize=12)
ax.legend(fontsize=8, loc="upper left")
ax.grid(alpha=.25)

fig.tight_layout()
out = os.path.join(ROOT, "回测_全球7030_五年.png")
fig.savefig(out, dpi=150)
print("saved", out)