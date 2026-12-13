# -*- coding: utf-8 -*-
"""策略库：每个函数都返回「信号日 → 目标权重」的 DataFrame。

约定：函数里只用 t 日及以前的数据，成交由引擎统一滞后 1 天，避免未来函数。
"""
import numpy as np
import pandas as pd


def _rebal_dates(index: pd.DatetimeIndex, freq: str = "ME") -> pd.DatetimeIndex:
    """取每个周期最后一个交易日作为调仓信号日。"""
    s = pd.Series(index=index, data=1.0)
    return s.resample(freq).last().dropna().index.intersection(index)


def buy_hold(px: pd.DataFrame, code: str) -> pd.DataFrame:
    w = pd.DataFrame(0.0, index=_rebal_dates(px.index), columns=px.columns)
    w[code] = 1.0
    return w


def static_mix(px: pd.DataFrame, weights: dict, freq: str = "ME") -> pd.DataFrame:
    w = pd.DataFrame(0.0, index=_rebal_dates(px.index, freq), columns=px.columns)
    for k, v in weights.items():
        w[k] = v
    return w


def ma_timing(px: pd.DataFrame, code: str, fast: int = 20, slow: int = 60,
              defensive: str = None, freq: str = "ME") -> pd.DataFrame:
    """双均线择时：快线上穿慢线持仓，下穿空仓（或转防御资产）。"""
    dates = _rebal_dates(px.index, freq)
    f, s = px[code].rolling(fast).mean(), px[code].rolling(slow).mean()
    on = (f > s).reindex(dates).fillna(False)
    w = pd.DataFrame(0.0, index=dates, columns=px.columns)
    w.loc[on, code] = 1.0
    if defensive:
        w.loc[~on, defensive] = 1.0
    return w


def momentum_rotation(px: pd.DataFrame, lookback: int = 60, top_n: int = 2,
                      freq: str = "ME", abs_momentum: bool = True,
                      defensive: str = None) -> pd.DataFrame:
    """截面动量轮动：按近 lookback 日涨幅排序，等权持有前 top_n 只。

    abs_momentum=True 时要求涨幅为正，否则转防御资产（趋势过滤，熊市里别硬扛）。
    """
    dates = _rebal_dates(px.index, freq)
    mom = px.pct_change(lookback)
    w = pd.DataFrame(0.0, index=dates, columns=px.columns)
    for d in dates:
        row = mom.loc[d].dropna()
        if row.empty:
            continue
        picks = row.sort_values(ascending=False).head(top_n)
        if abs_momentum:
            picks = picks[picks > 0]
        if picks.empty:
            if defensive:
                w.loc[d, defensive] = 1.0
            continue
        w.loc[d, picks.index] = 1.0 / len(picks)
    return w


def valuation_bucket(px: pd.DataFrame, code: str, pe: pd.Series,
                     low: float = 0.3, high: float = 0.7,
                     freq: str = "ME") -> pd.DataFrame:
    """估值分位加减仓：按 PE 历史分位调仓位（需外部传入 pe 序列，见 cn-market-data-fetching）。"""
    dates = _rebal_dates(px.index, freq)
    pct = pe.expanding().apply(lambda x: (x[-1] >= x).mean(), raw=True)
    w = pd.DataFrame(0.0, index=dates, columns=px.columns)
    for d in dates:
        p = pct.get(d, np.nan)
        if pd.isna(p):
            continue
        w.loc[d, code] = 1.0 if p < low else (0.5 if p < high else 0.2)
    return w
