# -*- coding: utf-8 -*-
"""全球 70/30 · 定投版回测（2021-12-31 → 2026-12）

与 bt_global7030.py 的区别：这里是「每月往里投钱」的真实形态，
估值调速作用于「当月投多少」，而不是「把已有仓位挪来挪去」。
初始 10 万 + 每月 1 万，共 60 期。

D1 固定 70/30（每月等额，不再平衡）
D2 固定 70/30 + 5pp 阈值再平衡
D3 D2 + 估值调速（综合分位 → 当月投入 ×0.5 / ×1.0 / ×1.5）
D4 D2 + 反向调速（对照）
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import load_panel, CACHE                      # noqa: E402
from engine import Fees, Account                        # noqa: E402
import bt_global7030 as g                              # noqa: E402

warnings.filterwarnings("ignore")

INIT, MONTHLY = 100_000, 10_000


def irr(cashflows):
    """现金流 IRR（月频），返回年化。"""
    lo, hi = -0.9, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        npv = sum(cf / (1 + mid) ** i for i, cf in enumerate(cashflows))
        if npv > 0:
            lo = mid
        else:
            hi = mid
    return (1 + (lo + hi) / 2) ** 12 - 1


def run_dca(px, sig, mode, thresh=0.05):
    px = px.loc[g.START:g.END].ffill()
    acc = Account(INIT, Fees(), g.KINDS)
    base = {k: v / 100 for k, v in g.BASE_W.items()}
    month_ends = set(px.resample("ME").last().index)
    d0 = px.index[0]
    acc.rebalance(base, d0, px.loc[d0])
    equity, flows, contrib, trig = [], [-INIT], INIT, 0
    pending = 0.0
    for date, row in px.iterrows():
        if date in month_ends and date != d0:
            mult = 1.0
            if mode in ("dca_tilt", "dca_flip"):
                pa = sig.loc[date, "A"]
                pu = sig.loc[date, "US"]
                vals = [v for v in (pa, pu) if np.isfinite(v)]
                p = float(np.mean(vals)) if vals else 0.5
                if mode == "dca_flip":
                    p = 1 - p
                mult = 1.5 if p < 0.3 else (0.5 if p > 0.7 else 1.0)
            amt = MONTHLY * mult
            acc.cash += amt
            contrib += amt
            flows.append(-amt)
            # 新钱当刻按目标配比买入（定投的正确做法：不等阈值、不留现金）
            for c, w in base.items():
                acc._buy(c, amt * w, date, row[c])
            pending = 1.0
        if date in month_ends and mode != "dca_fixed":
            total = acc.value(row)
            cur = {c: acc.shares(c) * row[c] / total for c in base}
            if max(abs(cur[c] - base[c]) for c in base) > thresh:
                acc.rebalance(base, date, row)
                trig += 1
        equity.append(acc.value(row))
    eq = pd.Series(equity, index=px.index)
    flows.append(eq.iloc[-1])
    annual = irr(flows)
    dd = eq / eq.cummax() - 1
    ret = eq.pct_change().dropna()
    return eq, {
        "累计投入": contrib,
        "期末资产": eq.iloc[-1],
        "总收益": eq.iloc[-1] / contrib - 1,
        "年化IRR": annual,
        "年化波动": ret.std() * np.sqrt(252),
        "最大回撤": dd.min(),
        "调仓次数": trig,
        "费用": acc.total_fee,
    }


def main():
    px = load_panel(g.SPECS).loc[g.START:g.END].ffill()
    sig = g.build_signals(px.index)
    rows, curves = [], {}
    for mode, label in [("dca_fixed", "D1 定投+固定70/30"),
                        ("dca_thresh", "D2 定投+5pp阈值"),
                        ("dca_tilt", "D3 D2+估值调速"),
                        ("dca_flip", "D4 反向调速(对照)")]:
        eq, m = run_dca(px, sig, mode)
        rows.append({"策略": label, **m})
        curves[label] = eq
    t = pd.DataFrame(rows).set_index("策略")
    f = t.copy()
    f["总收益"] = (f["总收益"] * 100).round(2).astype(str) + "%"
    f["年化IRR"] = (f["年化IRR"] * 100).round(2).astype(str) + "%"
    f["年化波动"] = (f["年化波动"] * 100).round(2).astype(str) + "%"
    f["最大回撤"] = (f["最大回撤"] * 100).round(2).astype(str) + "%"
    f["累计投入"] = f["累计投入"].round(0)
    f["期末资产"] = f["期末资产"].round(0)
    f["费用"] = f["费用"].round(0)
    print("\n=== 定投版（初始 10 万 + 月 1 万，60 期）===")
    print(f.to_string())
    pd.DataFrame(curves).to_csv(os.path.join(os.path.dirname(CACHE), "bt_global7030_dca_equity.csv"))

    # 阈值敏感性（一次性版本）
    print("\n=== 阈值敏感性（一次性 100 万，S4 规则）===")
    for th in (0.03, 0.05, 0.08, 0.10):
        _, m = g.run(px, sig, "thresh", thresh=th)
        print("阈值 %2.0fpp  年化 %.2f%%  回撤 %.2f%%  调仓 %d 次" % (
            th * 100, m["年化收益"] * 100, m["最大回撤"] * 100, m["调仓次数"]))

    # 起点敏感性：在不同起点重跑 S4 与 S5
    print("\n=== 起点敏感性（S4 阈值 vs S5 估值调速）===")
    for st in ("2021-12-31", "2022-06-30", "2023-06-30", "2024-06-28"):
        sub = load_panel(g.SPECS).loc[st:g.END].ffill()
        sg = g.build_signals(sub.index)
        _, m4 = g.run(sub, sg, "thresh")
        _, m5 = g.run(sub, sg, "thresh_tilt")
        print("%s 起  S4 %.2f%% / S5 %.2f%%  差 %+.2fpp" % (
            st, m4["年化收益"] * 100, m5["年化收益"] * 100,
            (m5["年化收益"] - m4["年化收益"]) * 100))


if __name__ == "__main__":
    main()