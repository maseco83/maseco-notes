import akshare as ak, pandas as pd, numpy as np, warnings
warnings.filterwarnings('ignore'); pd.set_option('display.width', 220)
CODES = {'007466': '华泰柏瑞红利低波A', '008114': '天弘红利低波100A',
         '008163': '南方标普红利低波50A', '012761': '华泰柏瑞上证红利A'}
nav, cum = {}, {}
for c in CODES:
    u = ak.fund_open_fund_info_em(symbol=c, indicator='单位净值走势')
    u['净值日期'] = pd.to_datetime(u['净值日期']); nav[c] = u.set_index('净值日期')['单位净值'].astype(float)
    k = ak.fund_open_fund_info_em(symbol=c, indicator='累计净值走势')
    k['净值日期'] = pd.to_datetime(k['净值日期']); cum[c] = k.set_index('净值日期')['累计净值'].astype(float)
nav = pd.DataFrame(nav).sort_index(); cum = pd.DataFrame(cum).sort_index()
nav = nav.reindex(cum.index).ffill(); tr = cum.dropna()
print('样本', tr.index[0].date(), '→', tr.index[-1].date(), '行', len(tr))

d = pd.read_csv('fh_raw.csv', dtype={'基金代码': str}); d['除息日期'] = pd.to_datetime(d['除息日期'], errors='coerce')
def payout_rate(t):
    out = {}
    for c in CODES:
        w = d[(d['基金代码'] == c) & (d['除息日期'] > t - pd.Timedelta(days=365)) & (d['除息日期'] <= t)]
        out[c] = w['分红'].sum() / nav.loc[:t, c].iloc[-1] * 100
    return pd.Series(out)
Y = pd.DataFrame({c: [ ((d[(d['基金代码']==c)&(d['除息日期']>t-pd.Timedelta(days=365))&(d['除息日期']<=t)]['分红'].sum())/nav.loc[:t,c].iloc[-1]*100) for t in tr.index] for c in CODES}, index=tr.index)
Y = Y[Y.index >= '2021-01-01']
dates = pd.DatetimeIndex(pd.Series(tr.index, index=tr.index.to_period('M')).groupby(level=0).last().tolist())
dates = dates[dates >= Y.index[0]]
print('月末数', len(dates))
print('\n派息率12m 区间:')
print(pd.DataFrame({'最新': Y.iloc[-1].round(2), '均值': Y.mean().round(2), '最低': Y.min().round(2), '最高': Y.max().round(2)}).round(2))
print('相关性(月收益):\n', (tr.loc[dates].pct_change().corr()*100).round(0).to_string())

def run(mode, cls='C', k=1):
    v = 1.0; out = {dates[0]: 1.0}
    w = pd.Series(1/len(CODES), index=CODES)
    fee = 0.0035/12 if cls == 'C' else 0.0
    traded_year = 0.0; switches = 0
    for i in range(len(dates)-1):
        dt, nxt = dates[i], dates[i+1]; y = Y.loc[:dt].iloc[-1]
        if mode == 'equal': wnew = pd.Series(1/len(CODES), index=CODES)
        elif mode == 'top': wnew = pd.Series(0.0, index=CODES); wnew[y.nlargest(k).index] = 1/k
        elif mode == 'bottom': wnew = pd.Series(0.0, index=CODES); wnew[y.nsmallest(k).index] = 1/k
        elif mode == 'gate':
            wnew = w if (y.max()-y.min()) < 1.0 else None
            if wnew is None:
                wnew = pd.Series(0.0, index=CODES); wnew[y.idxmax()] = 1.0
        dw = wnew - w
        sell = dw.clip(-1, 0).abs().sum(); buy = dw.clip(0, 1).sum()
        c = sell*0.005 + buy*0.0012 if cls == 'A' else 0.0
        traded_year += sell+buy
        sw = 1 if (sell+buy) > 0.02 else 0; switches += sw
        seg = (tr.loc[nxt]/tr.loc[dt]-1)
        gross = (wnew*seg).sum() * (0.90 if (cls=='A' and sw) else 1.0)   # A类T+1确认+资金空窗约2日
        v *= (1-c) * (1+gross-fee)
        w = wnew*(1+seg); w = w/w.sum() if w.sum() else wnew
        out[nxt] = v
    return pd.Series(out), traded_year, switches

def st(s):
    yrs = (s.index[-1]-s.index[0]).days/365.25; r = s.pct_change().dropna()
    return '年化 %5.2f | 波动 %4.1f | 回撤 %6.1f' % (((s.iloc[-1]/s.iloc[0])**(1/yrs)-1)*100, r.std()*np.sqrt(12)*100, (s/s.cummax()-1).min()*100)

print('\n=== 场外实测（%s ~ %s）===' % (dates[0].date(), dates[-1].date()))
for lab, cls in [('C类(0申赎+0.35%服务费)','C'), ('A类(申0.12%+赎0.50%+2日空窗)','A')]:
    print(lab)
    for mode, k, nm in [('equal',1,'等权持有'), ('top',1,'派息率最高1只'), ('bottom',1,'派息率最低1只'), ('gate',1,'门槛1pp换仓')]:
        s, ty, sw = run(mode, cls, k)
        print('   %-12s %s | 年交易额 %4.0f%% | 换仓 %d 次' % (nm, st(s), ty/((dates[-1]-dates[0]).days/365.25)*100, sw))