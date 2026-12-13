import akshare as ak, pandas as pd, numpy as np, warnings
warnings.filterwarnings('ignore')
pd.set_option('display.width', 240)
PAIRS = {'000922': ('H00922', '中证红利'), '000015': ('H00015', '上证红利'),
         '000825': ('H00825', '央企红利'), '000824': ('H00824', '国企红利')}
def get(c):
    h = ak.stock_zh_index_hist_csindex(symbol=c, start_date='20140101', end_date='20261118')
    h['日期'] = pd.to_datetime(h['日期']); return h.set_index('日期')['收盘'].astype(float).sort_index()
px = pd.DataFrame({nm: get(p) for p, (t, nm) in PAIRS.items()}).dropna()
tr = pd.DataFrame({nm: get(t) for p, (t, nm) in PAIRS.items()}).reindex(px.index).ffill()
W = 244
Y = pd.DataFrame({c: (((tr[c]/tr[c].shift(W))/(px[c]/px[c].shift(W)))-1)*(px[c].shift(W)/px[c])*100 for c in px.columns}).dropna()
Y = Y[Y.index >= '2015-01-01']

def run(freq='M', cost=0.0010, mode='equal', k=1, th=(0.2, 0.5)):
    per = px.index.to_period(freq)
    dates = pd.DatetimeIndex(pd.Series(px.index, index=per).groupby(level=0).last().tolist())
    dates = dates[dates >= Y.index[0]]
    v=1.0; w=pd.Series(1/len(px.columns), index=px.columns); turns=[]; out={dates[0]:1.0}
    for i in range(len(dates)-1):
        dt, nxt = dates[i], dates[i+1]; y = Y.loc[:dt].iloc[-1]
        if mode=='equal':    wnew = pd.Series(1/len(px.columns), index=px.columns)
        elif mode=='yw':     wnew = y/y.sum()
        elif mode=='top':    wnew = pd.Series(0.0, index=px.columns); wnew[y.nlargest(k).index]=1/k
        elif mode=='bottom': wnew = pd.Series(0.0, index=px.columns); wnew[y.nsmallest(k).index]=1/k
        elif mode=='timing':
            q = (Y['中证红利'].loc[:dt] < y['中证红利']).mean()
            eq = 0.0 if q < th[0] else (0.5 if q < th[1] else 1.0)
            wnew = pd.Series(eq/len(px.columns), index=px.columns)
        turns.append((wnew-w).abs().sum()/2)
        v *= (1-cost*(wnew-w).abs().sum()/2)
        seg = tr.loc[nxt]/tr.loc[dt]-1
        v *= (1+(wnew*seg).sum()+(1-wnew.sum())*0.02/12)
        w = wnew*(1+seg); w = w/w.sum() if w.sum() else wnew
        out[nxt]=v
    s = pd.Series(out); yrs=(dates[-1]-dates[0]).days/365.25
    return round((s.iloc[-1]**(1/yrs)-1)*100,2), round((s/s.cummax()-1).min()*100,1), round(np.mean(turns)*100,1)

base = {f: run('M', 0.0010, 'equal') for f in ['M','Q']}
print('等权基准: 月调年化 %.2f%% / 季调 %.2f%%' % (base['M'][0], base['Q'][0]))
print('\n横截面(只买最高1只) 成本/频率敏感:')
for freq in ['M','Q','A']:
    for cost in [0.0005, 0.0010, 0.0020, 0.0030]:
        a = run(freq, cost, 'top', 1)
        print('  %s 调仓 %2dbp: 年化 %5.2f  回撤 %6.1f  换手 %4.1f%%/月' % (freq, cost*1e4, a[0], a[1], a[2]))
print('\n择时阈值敏感(月调, 10bp):')
for th in [(0.15,0.4),(0.2,0.5),(0.3,0.6),(0.4,0.7)]:
    a = run('M', 0.0010, 'timing', th=th)
    print('  %s: 年化 %5.2f  回撤 %6.1f  换手 %4.1f%%/月' % (th, a[0], a[1], a[2]))
print('\n权重∝股息率(月/季):', run('M',0.0010,'yw'), run('Q',0.0010,'yw'))