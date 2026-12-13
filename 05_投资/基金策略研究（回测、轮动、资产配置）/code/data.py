# -*- coding: utf-8 -*-
"""数据层：基金净值 / ETF 行情拉取与本地缓存。

口径约定：
- 场外基金一律用「累计净值」（含分红再投），单位净值会把分红当亏损。
- 场内 ETF/LOF 一律用「后复权收盘价」，前复权会随分红不断改写历史。
"""
import os
import warnings

import akshare as ak
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data_cache")
os.makedirs(CACHE, exist_ok=True)


def _cache_path(kind: str, code: str) -> str:
    return os.path.join(CACHE, f"{kind}_{code}.csv")


def _retry(fn, times: int = 4, delay: float = 1.5):
    """东财接口经常 RemoteDisconnected，必须带退避重试，否则整批回测跑不动。"""
    import time
    last = None
    for i in range(times):
        try:
            return fn()
        except Exception as e:          # noqa: BLE001
            last = e
            time.sleep(delay * (i + 1))
    raise last


def load_otc_nav(code: str, refresh: bool = False) -> pd.Series:
    """场外基金累计净值。"""
    p = _cache_path("otc", code)
    if os.path.exists(p) and not refresh:
        df = pd.read_csv(p, parse_dates=["date"])
    else:
        d = _retry(lambda: ak.fund_open_fund_info_em(symbol=code, indicator="累计净值走势"))
        df = pd.DataFrame({
            "date": pd.to_datetime(d["净值日期"]),
            "nav": pd.to_numeric(d["累计净值"], errors="coerce"),
        }).dropna()
        df.to_csv(p, index=False)
    return df.set_index("date")["nav"].sort_index()


def load_etf_close(code: str, adjust: str = "hfq", refresh: bool = False) -> pd.Series:
    """场内 ETF/LOF 收盘价（默认后复权）。"""
    p = _cache_path("etf", f"{code}_{adjust}")
    if os.path.exists(p) and not refresh:
        df = pd.read_csv(p, parse_dates=["date"])
    else:
        try:
            d = _retry(lambda: ak.fund_etf_hist_em(
                symbol=code, period="daily",
                start_date="20050101", end_date="20500101", adjust=adjust,
            ))
            df = pd.DataFrame({
                "date": pd.to_datetime(d["日期"]),
                "nav": pd.to_numeric(d["收盘"], errors="coerce"),
            }).dropna()
        except Exception:
            # 东财整批断连时的兜底：新浪日线（不复权，ETF 分红影响小）
            pre = "sh" if code.startswith(("5", "6")) else "sz"
            d = _retry(lambda: ak.fund_etf_hist_sina(symbol=f"{pre}{code}"))
            df = pd.DataFrame({
                "date": pd.to_datetime(d["date"]),
                "nav": pd.to_numeric(d["close"], errors="coerce"),
            }).dropna()
            print(f"  [兜底] {code} 走新浪日线（不复权）")
        df.to_csv(p, index=False)
    return df.set_index("date")["nav"].sort_index()


def load_panel(specs: dict, refresh: bool = False) -> pd.DataFrame:
    """specs = {'510300': 'etf', '000171': 'otc'} -> 对齐后的净值/价格面板。"""
    cols = {}
    for code, kind in specs.items():
        s = load_otc_nav(code, refresh) if kind == "otc" else load_etf_close(code, refresh=refresh)
        cols[code] = s
    px = pd.DataFrame(cols).sort_index()
    # 只在所有标的都有数据之后才开始回测，避免早期空值污染
    first_valid = px.apply(lambda c: c.first_valid_index()).max()
    return px.loc[first_valid:].ffill()


def fund_catalog() -> pd.DataFrame:
    """全市场基金名录：基金代码 / 基金简称 / 基金类型。"""
    return ak.fund_name_em()
