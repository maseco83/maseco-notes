# -*- coding: utf-8 -*-
"""全球 70/30 + 估值调速 回测（2021-12-31 → 2026-12，用户方案验证）

资产（场外为主，日经用场内 ETF）：
  000051 华夏沪深300ETF联接A      A股大盘   20%
  006486 广发中证1000ETF联接A      A股小盘    8%
  000071 华夏恒生ETF联接A         港股        7%
  050025 博时标普500ETF联接A      美股       20%
  513000 日经225ETF（场内后复权）  日本        5%
  006105 宏利印度股票(QDII)A      印度       10%
  006633 博时中债1-3政金债指数A    债券       30%

策略：
  S1 买入持有 70/30（不再平衡）
  S2 年度再平衡
  S3 月度再平衡
  S4 月度检查 + 5pp 阈值再平衡（无估值）
  S5 S4 + 估值调速（A股/美股分位 → 股票总仓位 70±5pp，桶间倾斜）
  S6 反向调速（对照，检验信号方向）

信号：
  A股 = 沪深300 PE 的 5 年滚动分位（乐咕日频）
  美股 = 标普500 PE 的 5 年滚动分位（multpl 月频，缓存 csindex_pe/SPX_monthly.csv）
  其余无可靠 PE 序列 → 中性 1.0（结论里必须披露）
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import load_panel, CACHE          # noqa: E402
from engine import Fees, Account           # noqa: E402
from engine import metrics                 # noqa: E402

warnings.filterwarnings("ignore")

SPECS = {
    "000051": "otc",   # A股大盘
    "006486": "otc",   # A股小盘
    "000071": "otc",   # 港股
    "050025": "otc",   # 美股
    "513000": "etf",   # 日本（场外无 5 年历史，用场内）
    "006105": "otc",   # 印度
    "006633": "otc",   # 债券
}
KINDS = {k: v for k, v in SPECS.items()}
BASE_W = {"000051": 20, "006486": 8, "000071": 7, "050025": 20,
          "513000": 5, "006105": 10, "006633": 30}
A_CODES = ["000051", "006486", "000071"]     # 受 A 股估值信号影响
US_CODES = ["050025"]
START, END = "2021-12-31", "2026-12-04"


def hs300_pe() -> pd.Series:
    p = os.path.join(CACHE, "hs300_pe.csv")
    if os.path.exists(p):
        d = pd.read_csv(p, parse_dates=["date"])
    else:
        import akshare as ak
        raw = ak.stock_index_pe_lg(symbol="沪深300")
        d = pd.DataFrame({"date": pd.to_datetime(raw["日期"]),
                          "pe": pd.to_numeric(raw["滚动市盈率"], errors="coerce")}).dropna()
        d.to_csv(p, index=False)
    return d.set_index("date")["pe"].sort_index()


def rolling_pct(s: pd.Series, win: int) -> pd.Series:
    """滚动窗口内当前值所处的分位（0-1）；窗口不足不输出。"""
    out = {}
    vals = s.values
    idx = s.index
    for i in range(len(s)):
        if i + 1 < win:
            out[idx[i]] = np.nan
            continue
        w = vals[i - win + 1: i + 1]
        out[idx[i]] = float((w <= vals[i]).mean())
    return pd.Series(out).sort_index()


def build_signals(px_index: pd.DatetimeIndex):
    """返回 (dataframe 信号分位, 覆盖说明)。月频对齐到月末。"""
    a = rolling_pct(hs300_pe(), 60)                          # 乐咕指数 PE 是月频，5 年 = 60 期
    us = pd.read_csv(os.path.join(CACHE, "csindex_pe", "SPX_monthly.csv"), parse_dates=["date"])
    us = us.set_index("date")["pe"].sort_index()
    u = rolling_pct(us, 60)                                 # 5y 月频
    sig = pd.DataFrame({"A": a.resample("ME").last(), "US": u.resample("ME").last()})
    sig = sig.reindex(px_index, method="ffill")
    return sig


def tilt_weights(base: dict, pa: float, pu: float, flip: bool = False) -> dict:
    """估值调速：股票总仓位 70%±5pp，桶间按分位倾斜。pa/pu∈[0,1]。"""
    if not np.isfinite(pa):
        pa = 0.5
    if not np.isfinite(pu):
        pu = 0.5
    if flip:
        pa, pu = 1 - pa, 1 - pu
    dev = (0.5 - (pa + pu) / 2) * 2                          # -1..1
    eq_total = 0.70 + 0.05 * float(np.clip(dev, -1, 1))
    w = {k: v / 100 for k, v in base.items()}
    equity = {k: v for k, v in w.items() if k != "006633"}
    bond = w["006633"]
    # 桶间倾斜：A股(pa) 与 美股(pu) 各按偏离调整，其余不变
    ta = float(np.clip((0.5 - pa) * 2, -1, 1)) * 0.15       # 最多 ±15% 相对调整
    tu = float(np.clip((0.5 - pu) * 2, -1, 1)) * 0.15
    for c in A_CODES:
        equity[c] *= (1 + ta)
    for c in US_CODES:
        equity[c] *= (1 + tu)
    scale = eq_total / max(sum(equity.values()), 1e-9)
    out = {k: v * scale for k, v in equity.items()}
    out["006633"] = 1 - eq_total
    assert abs(bond) < 1 and abs(sum(out.values()) - 1) < 1e-9
    return out


def run(px: pd.DataFrame, sig: pd.DataFrame, mode: str, thresh: float = 0.05):
    """mode: hold / annual / monthly / thresh / thresh_tilt / thresh_tilt_flip"""
    px = px.loc[START:END].ffill()
    acc = Account(1_000_000, Fees(), KINDS)
    base = {k: v / 100 for k, v in BASE_W.items()}
    month_ends = set(px.resample("ME").last().index)
    equity, trig = [], 0
    # 建仓
    d0 = px.index[0]
    acc.rebalance({k: v for k, v in base.items()}, d0, px.loc[d0])
    prev = d0.year
    for date, row in px.iterrows():
        do = False
        if mode == "annual" and date.year != prev and date in month_ends:
            do, prev = True, date.year
        elif mode == "monthly" and date in month_ends:
            do = True
        elif mode in ("thresh", "thresh_tilt", "thresh_tilt_flip") and date in month_ends:
            total = acc.value(row)
            cur = {c: acc.shares(c) * row[c] / total for c in base}
            if mode == "thresh":
                tgt = base
            else:
                pa = sig.loc[date, "A"] if "A" in sig.columns else np.nan
                pu = sig.loc[date, "US"] if "US" in sig.columns else np.nan
                tgt = tilt_weights(BASE_W, pa, pu, flip=(mode == "thresh_tilt_flip"))
            if max(abs(cur[c] - tgt[c]) for c in base) > thresh:
                do = True
        if do:
            total = acc.value(row)
            cur = {c: acc.shares(c) * row[c] / total for c in base}
            tgt = base if mode in ("annual", "monthly") else tgt
            if mode in ("thresh",):
                tgt = base
            if mode in ("thresh_tilt", "thresh_tilt_flip"):
                pa = sig.loc[date, "A"] if "A" in sig.columns else np.nan
                pu = sig.loc[date, "US"] if "US" in sig.columns else np.nan
                tgt = tilt_weights(BASE_W, pa, pu, flip=(mode == "thresh_tilt_flip"))
            if max(abs(cur[c] - tgt[c]) for c in base) > (thresh if mode.startswith("thresh") else 0):
                acc.rebalance(dict(tgt), date, row)
                trig += 1
        equity.append(acc.value(row))
    eq = pd.Series(equity, index=px.index, name=mode)
    m = metrics(eq)
    m["调仓次数"] = trig
    m["累计费用"] = acc.total_fee
    m["换手"] = acc.turnover / 1_000_000
    return eq, m


def signal_test(sig: pd.DataFrame, px: pd.DataFrame):
    """前瞻 12 个月收益按估值档分组：单调递减才叫信号有效。"""
    out = {}
    for name, col, code in [("沪深300", "A", "000051"), ("标普500", "US", "050025")]:
        s = px[code].dropna()
        m12 = s.resample("ME").last().pct_change(12).shift(-12)   # t 时点未来 12 个月收益
        p = sig[col].resample("ME").last()
        df = pd.DataFrame({"pct": p, "fwd": m12}).dropna()
        if df.empty:
            out[name] = None
            continue
        bins = pd.cut(df["pct"], [-0.01, 0.3, 0.7, 1.01], labels=["低(<30%)", "中(30-70%)", "高(>70%)"])
        g = df.groupby(bins)["fwd"].agg(["mean", "count"])
        out[name] = g
    return out


def main():
    px = load_panel(SPECS)
    px = px.loc[START:END].ffill()
    sig = build_signals(px.index)
    # 单资产 5 年表现（数据体检）
    print("\n=== 单资产（%s → %s，累计/年化）===" % (px.index[0].date(), px.index[-1].date()))
    for c in px.columns:
        s = px[c].dropna()
        yrs = (s.index[-1] - s.index[0]).days / 365.25
        print("%s  %7.1f → %7.1f   %6.1f%%  年化 %5.2f%%" % (
            c, s.iloc[0], s.iloc[-1], (s.iloc[-1] / s.iloc[0] - 1) * 100,
            ((s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1) * 100))
    rows, curves = [], {}
    for mode, label in [("hold", "S1 买入持有 70/30"),
                        ("annual", "S2 年度再平衡"),
                        ("monthly", "S3 月度再平衡"),
                        ("thresh", "S4 月度+5pp阈值"),
                        ("thresh_tilt", "S5 5pp阈值+估值调速"),
                        ("thresh_tilt_flip", "S6 反向调速(对照)")]:
        eq, m = run(px, sig, mode)
        rows.append({"策略": label, **m})
        curves[label] = eq
    tbl = pd.DataFrame(rows).set_index("策略")
    cols = ["累计收益", "年化收益", "年化波动", "夏普", "最大回撤", "卡玛", "月胜率", "调仓次数", "累计费用", "换手", "期末资产"]
    tbl = tbl[cols]
    fmt = tbl.copy()
    for c in ["累计收益", "年化收益", "年化波动", "最大回撤", "月胜率"]:
        fmt[c] = (fmt[c] * 100).round(2).astype(str) + "%"
    for c in ["夏普", "卡玛", "换手"]:
        fmt[c] = fmt[c].round(2)
    fmt["累计费用"] = fmt["累计费用"].round(0)
    fmt["期末资产"] = fmt["期末资产"].round(0)
    print("\n=== 主结果（样本 %s → %s，初始 100 万，含申购/赎回费）===" % (px.index[0].date(), px.index[-1].date()))
    print(fmt.to_string())
    print("\n=== 信号前瞻检验（该估值档位后未来 12 个月平均收益）===")
    for k, g in signal_test(sig, px).items():
        if g is None:
            print(k, "无数据")
        else:
            print("--", k)
            print((g.assign(mean=(g["mean"] * 100).round(2))).to_string())
    eqs = pd.DataFrame(curves)
    eqs.to_csv(os.path.join(os.path.dirname(CACHE), "bt_global7030_equity.csv"))
    tbl.to_csv(os.path.join(os.path.dirname(CACHE), "bt_global7030_metrics.csv"))
    print("\n信号覆盖：", sig.notna().sum().to_dict())


if __name__ == "__main__":
    main()