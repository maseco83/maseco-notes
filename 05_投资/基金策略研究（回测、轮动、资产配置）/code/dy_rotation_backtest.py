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
dates = pd.Series(px.index, index=px.index.to_period('M')).groupby(level=0).last().tolist()
dates = pd.DatetimeIndex(dates); dates = dates[(dates >= Y.index[0]) & (dates <= pd.Timestamp('2026-11-18'))]

def path(mode, k=1, cost=0.0010):
    v = 1.0; out = {dates[0]: 1.0}; w = pd.Series(1/len(px.columns), index=px.columns); turns=[]
    for i in range(len(dates)-1):
        dt, nxt = dates[i], dates[i+1]; y = Y.loc[:dt].iloc[-1]
        if mode=='equal':    wnew = pd.Series(1/len(px.columns), index=px.columns)
        elif mode=='yw':     wnew = y/y.sum()
        elif mode=='top':    wnew = pd.Series(0.0, index=px.columns); wnew[y.nlargest(k).index]=1/k
        elif mode=='bottom': wnew = pd.Series(0.0, index=px.columns); wnew[y.nsmallest(k).index]=1/k
        elif mode=='timing':
            q = (Y['中证红利'].loc[:dt] < y['中证红利']).mean()
            eq = 0.0 if q < 0.2 else (0.5 if q < 0.5 else 1.0)
            wnew = pd.Series(eq/len(px.columns), index=px.columns)
        turns.append((wnew-w).abs().sum()/2)
        v *= (1-cost*(wnew-w).abs().sum()/2)
        seg = tr.loc[nxt]/tr.loc[dt]-1
        v *= (1+(wnew*seg).sum()+(1-wnew.sum())*0.02/12)
        w = wnew*(1+seg); w = w/w.sum() if w.sum() else wnew
        out[nxt] = v
    return pd.Series(out), np.mean(turns)

P, T = {}, {}
for mode, k, nm in [('equal',1,'等权买入持有'), ('yw',1,'权重∝股息率'), ('top',1,'最高1只'),
                    ('top',2,'最高2只'), ('bottom',1,'最低1只'), ('timing',1,'股息率分位择时')]:
    P[nm], T[nm] = path(mode, k)
P = pd.DataFrame(P); mv = P.pct_change().dropna()
yrs = (pd.Timestamp(dates[-1])-pd.Timestamp(dates[0])).days/365.25
rows=[]
for nm in P:
    a = (P[nm].iloc[-1])**(1/yrs)-1
    rows.append(dict(策略=nm, 年化=round(a*100,2), 波动=round(mv[nm].std()*np.sqrt(12)*100,1),
                     夏普=round((a-0.02)/(mv[nm].std()*np.sqrt(12)),2),
                     回撤=round((P[nm]/P[nm].cummax()-1).min()*100,1), 换手=round(T[nm]*100,1)))
d = pd.DataFrame(rows)
for base in ['最高1只','股息率分位择时','权重∝股息率']:
    ex = mv[base]-mv['等权买入持有']
    d.loc[d['策略']==base, '超额pp'] = round(ex.mean()*12*100, 2)
    d.loc[d['策略']==base, 't值'] = round(ex.mean()/ex.std()*np.sqrt(len(ex)), 2)
print(d.to_string(index=False))
print('\n样本: %s ~ %s, %d 个月末, %d 个观测' % (dates[0].date(), dates[-1].date(), len(dates), len(mv)))
q = Y['中证红利']; pq = q.expanding().apply(lambda s: (s<s.iloc[-1]).mean(), raw=False)
print('分位<20%% 的日期占比 %.1f%%, <50%% %.1f%%' % ((pq<0.2).mean()*100, (pq<0.5).mean()*100))
P.to_csv('ROT_final_nav.csv', encoding='utf-8-sig')