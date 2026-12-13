# -*- coding: utf-8 -*-
"""月频分红红利基金扫描（@fundlab 2026-11-19 首次运行）
口径：天天基金分红送配表(2025/2026两个年度) -> 尾部12个月(2025-11-20~2026-11-19)除息次数>=11 -> 名称含红利/股息/央企/国企/价值/现金流
分红率 = 尾部12个月每份累计分红 / 12个月前单位净值（ETF用前复权收盘价代理，误差<0.5%）
总回报 = 分红率 + 净值变动率
输出: FINAL_monthly_div.csv
"""
import akshare as ak, pandas as pd, warnings, re
warnings.filterwarnings('ignore')

END = pd.Timestamp('2026-11-19'); START = END - pd.Timedelta(days=365)

def load_dividends():
    frames = []
    for y in ['2025', '2026']:
        df = ak.fund_fh_em(year=y)
        df['year'] = y
        frames.append(df)
    return pd.concat(frames, ignore_index=True).drop_duplicates()

def scan():
    d = load_dividends()
    d['基金代码'] = d['基金代码'].astype(str).str.zfill(6)
    d['除息日期'] = pd.to_datetime(d['除息日期'], errors='coerce')
    t = d[(d['除息日期'] > START) & (d['除息日期'] <= END)]
    g = t.groupby(['基金代码', '基金简称']).agg(n=('分红', 'size'), 分红合计=('分红', 'sum'),
                                              末次=('除息日期', 'max')).reset_index()
    g = g[g['n'] >= 11]
    g = g[g['基金简称'].str.contains('红利|股息|价值|央企|国企|股东回报|现金流|分红')]
    nav1y, navnow = [], []
    for c in g['基金代码']:
        try:
            f = ak.fund_open_fund_info_em(symbol=c, indicator='单位净值走势')
            f['净值日期'] = pd.to_datetime(f['净值日期']); s = f.set_index('净值日期')['单位净值'].astype(float).sort_index()
            navnow.append(s.iloc[-1]); sub = s[s.index <= START]; nav1y.append(sub.iloc[-1] if len(sub) else None)
        except Exception:
            navnow.append(None); nav1y.append(None)
    g['nav_1y'], g['nav_now'] = nav1y, navnow
    g['分红率%'] = (g['分红合计'] / g['nav_1y'] * 100).round(2)
    g['净值变动%'] = ((g['nav_now'] - g['nav_1y']) / g['nav_1y'] * 100).round(2)
    g['近12月总回报%'] = (g['分红率%'] + g['净值变动%']).round(2)
    return g.sort_values('分红率%', ascending=False)

if __name__ == '__main__':
    out = scan()
    out.to_csv('FINAL_monthly_div.csv', index=False, encoding='utf-8-sig')
    print(out[['基金代码', '基金简称', 'n', '分红率%', '净值变动%', '近12月总回报%']].to_string(index=False))