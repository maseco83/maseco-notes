# -*- coding: utf-8 -*-
"""基线对照：同一批 ETF 上跑 4 种典型基金策略，验证引擎可用 + 给出对比基准。

跑法：cd code && python3 run_baseline.py
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import data
import engine
import strategies as st

pd.set_option("display.width", 200)
pd.set_option("display.unicode.east_asian_width", True)

UNIVERSE = {
    "510300": "沪深300",     # 大盘
    "510500": "中证500",     # 中小盘
    "159915": "创业板",      # 成长
    "511010": "国债",        # 防御/固收
    "518880": "黄金",        # 商品
    "513100": "纳指",        # 海外
}
KINDS = {c: "etf" for c in UNIVERSE}


def main():
    print("拉取数据（首次会联网，之后走本地缓存）…")
    px = data.load_panel(KINDS)
    print(f"面板：{px.shape[0]} 个交易日  {px.index[0].date()} → {px.index[-1].date()}")

    runs = {
        "A 买入持有沪深300": st.buy_hold(px, "510300"),
        "B 60/40月度再平衡": st.static_mix(px, {"510300": 0.6, "511010": 0.4}),
        "C 双均线择时(300,MA20/60)+国债": st.ma_timing(px, "510300", 20, 60, defensive="511010"),
        "D 多资产动量轮动(60日,top2)": st.momentum_rotation(
            px, lookback=60, top_n=2, defensive="511010"),
    }

    rows, curves = {}, {}
    for name, w in runs.items():
        res = engine.backtest(px, w, KINDS)
        m = engine.metrics(res["equity"])
        m["交易成本"] = res["fees"]
        rows[name] = m
        curves[name] = res["equity"]

    out = pd.DataFrame(rows).T
    pct_cols = ["累计收益", "年化收益", "年化波动", "最大回撤", "月胜率"]
    out[pct_cols] = (out[pct_cols] * 100).round(2)
    out["夏普"] = out["夏普"].round(2)
    out["卡玛"] = out["卡玛"].round(2)
    out["年数"] = out["年数"].round(1)
    out["期末资产"] = out["期末资产"].round(0).astype(int)
    out["交易成本"] = out["交易成本"].round(0).astype(int)
    print("\n" + out.to_string())

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out.to_csv(os.path.join(root, "baseline_metrics.csv"), encoding="utf-8-sig")
    chart = pd.DataFrame(curves).assign(
        date=lambda d: d.index).set_index("date").resample("ME").last()
    chart.to_csv(os.path.join(root, "baseline_equity.csv"), encoding="utf-8-sig")
    print(f"\n已保存：{root}/baseline_metrics.csv, baseline_equity.csv")


if __name__ == "__main__":
    main()
