# -*- coding: utf-8 -*-
"""净值法基金回测引擎。

和股票回测引擎的关键差别（这三点不知道就白测）：
1. 场外基金按「未知净值」成交，你只能拿 T-1 的数据做决定、拿 T 日净值成交 → 信号必须滞后 1 天。
2. 赎回费按「持有天数阶梯」收，且惩罚 7 天内赎回（1.5%）。所以必须按批次(FIFO)跟踪买入日期，
   不能用一个平均成本算。高换手轮动策略的收益会被这一条吃掉一大截。
3. 场外只能整笔申赎，场内 ETF 有佣金无印花税。
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class Fees:
    sub_rate: float = 0.0015          # 申购费（A 类打折后常见 0.15%）
    etf_commission: float = 0.0003    # 场内佣金（万3，双边）
    # 赎回费阶梯：(持有天数上限, 费率)，取第一个满足的档
    redeem_tiers: tuple = ((7, 0.015), (30, 0.0075), (365, 0.005), (730, 0.0025), (10 ** 9, 0.0))

    def redeem_fee(self, hold_days: int) -> float:
        for limit, rate in self.redeem_tiers:
            if hold_days < limit:
                return rate
        return 0.0


@dataclass
class Lot:
    shares: float
    date: pd.Timestamp


@dataclass
class Account:
    cash: float
    fees: Fees
    kinds: dict                     # code -> 'otc' | 'etf'
    lots: dict = field(default_factory=dict)
    total_fee: float = 0.0
    turnover: float = 0.0

    def shares(self, code) -> float:
        return sum(l.shares for l in self.lots.get(code, []))

    def value(self, px: pd.Series) -> float:
        v = self.cash
        for code, lots in self.lots.items():
            v += sum(l.shares for l in lots) * px[code]
        return v

    def _buy(self, code, amount, date, nav):
        if amount <= 0 or nav <= 0:
            return
        fee = amount * (self.fees.etf_commission if self.kinds[code] == "etf" else self.fees.sub_rate)
        spend = min(amount, self.cash)
        fee *= spend / amount if amount else 0
        shares = (spend - fee) / nav
        if shares <= 0:
            return
        self.cash -= spend
        self.total_fee += fee
        self.turnover += spend
        self.lots.setdefault(code, []).append(Lot(shares, date))

    def _sell(self, code, amount, date, nav):
        """按 FIFO 卖出，逐批计算持有天数与赎回费。"""
        if amount <= 0 or nav <= 0:
            return
        lots = self.lots.get(code, [])
        remain = amount / nav
        while remain > 1e-12 and lots:
            lot = lots[0]
            take = min(remain, lot.shares)
            proceeds = take * nav
            if self.kinds[code] == "etf":
                fee = proceeds * self.fees.etf_commission
            else:
                fee = proceeds * self.fees.redeem_fee((date - lot.date).days)
            self.cash += proceeds - fee
            self.total_fee += fee
            self.turnover += proceeds
            lot.shares -= take
            remain -= take
            if lot.shares <= 1e-12:
                lots.pop(0)

    def rebalance(self, target: dict, date, px: pd.Series, tol: float = 0.01):
        total = self.value(px)
        if total <= 0:
            return
        codes = set(target) | set(self.lots)
        # 先卖：超配的减到目标（按 权重+代码 双重排序，保证跨进程结果一致）
        for code in sorted(codes, key=lambda c: (target.get(c, 0), c)):
            if code not in px or pd.isna(px[code]):
                continue
            tgt_val = target.get(code, 0.0) * total
            cur_val = self.shares(code) * px[code]
            if cur_val - tgt_val > tol * total:
                self._sell(code, cur_val - tgt_val, date, px[code])
        # 再买：用现金补低配
        for code in sorted(codes, key=lambda c: (-target.get(c, 0), c)):
            if code not in px or pd.isna(px[code]):
                continue
            tgt_val = target.get(code, 0.0) * total
            cur_val = self.shares(code) * px[code]
            if tgt_val - cur_val > tol * total:
                self._buy(code, min(tgt_val - cur_val, self.cash), date, px[code])


def backtest(px: pd.DataFrame, weights: pd.DataFrame, kinds: dict,
             fees: Fees = None, init_cash: float = 1_000_000, lag: int = 1) -> dict:
    """weights: index=信号日, columns=资产, 值为目标权重。lag=1 表示次日成交（基金的现实约束）。"""
    fees = fees or Fees()
    acc = Account(init_cash, fees, kinds)
    px = px.ffill()
    w = weights.reindex(px.index).ffill().shift(lag).fillna(0.0)
    w = w.clip(lower=0)
    wsum = w.sum(axis=1)
    w = w.div(wsum.replace(0, np.nan), axis=0).fillna(0.0)   # 归一化，允许留现金
    w = w.where(wsum > 0, 0.0)

    prev = None
    equity = []
    for date, row in px.iterrows():
        tgt = w.loc[date]
        key = tuple(round(v, 6) for v in tgt.values)
        if prev is None or key != prev:
            acc.rebalance(dict(zip(tgt.index, tgt.values)), date, row)
            prev = key
        equity.append(acc.value(row))

    eq = pd.Series(equity, index=px.index, name="equity")
    return {"equity": eq, "fees": acc.total_fee, "turnover": acc.turnover, "account": acc}


def metrics(eq: pd.Series, rf: float = 0.015) -> dict:
    ret = eq.pct_change().dropna()
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    total = eq.iloc[-1] / eq.iloc[0] - 1
    cagr = (eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1 if years > 0 else 0
    vol = ret.std() * np.sqrt(252)
    dd = eq / eq.cummax() - 1
    mdd = dd.min()
    sharpe = (cagr - rf) / vol if vol > 0 else 0
    monthly = eq.resample("ME").last().pct_change().dropna()
    return {
        "累计收益": total,
        "年化收益": cagr,
        "年化波动": vol,
        "夏普": sharpe,
        "最大回撤": mdd,
        "卡玛": cagr / abs(mdd) if mdd < 0 else np.nan,
        "月胜率": (monthly > 0).mean() if len(monthly) else np.nan,
        "年数": years,
        "期末资产": eq.iloc[-1],
    }
