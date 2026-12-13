import akshare as ak, pandas as pd, numpy as np, warnings
warnings.filterwarnings('ignore')
pd.set_option('display.width', 260)
W0, W1 = pd.Timestamp('2025-09-30'), pd.Timestamp('2026-09-30')

# 1) 分红窗口 & 9-30 净值
d = pd.read_csv('fh_raw.csv', dtype={'基金代码': str})
d['除息日期'] = pd.to_datetime(d['除息日期'], errors='coerce')
funds = {'008163':('H30269',None),'021561':('931231','931231'),'020466':('000825',None),'012761':('000015',None),
         '008114':('930955',None),'007466':('H30269',None),'021971':('931722',None),'513530':('930914',None),
         '520550':('HS',None),'561580':('000825',None),'510720':('000824',None),'159581':('000922',None)}
rows = []
for code,(idx,alt) in funds.items():
    t = d[(d['基金代码']==code)&(d['除息日期']>W0)&(d['除息日期']<=W1)]
    pay = t['分红'].sum(); n = len(t)
    try:
        f = ak.fund_open_fund_info_em(symbol=code, indicator='单位净值走势')
        f['净值日期']=pd.to_datetime(f['净值日期'])
        s = f.set_index('净值日期')['单位净值'].astype(float).sort_index()
        nav = s[s.index<=W1].iloc[-1]
    except Exception as e:
        nav=np.nan; print('navfail',code,e)
    rows.append(dict(代码=code, 次=n, 派=round(pay,4), NAV930=nav, 派息率=round(pay/nav*100,2)))
r = pd.DataFrame(rows).merge(pd.read_csv('perf_2026Q3.csv',dtype={'代码':str}), on='代码')

# 2) 指数同窗价格收益 + 9-30 股息率
idx = ['930914','932596','931722','000825','000015','000922','H30269','930955','931231','000824']
out = {}
for c in idx:
    try:
        h = ak.stock_zh_index_hist_csindex(symbol=c, start_date='20250930', end_date='20260930')
        h['日期']=pd.to_datetime(h['日期']); h=h.sort_values('日期')
        col='收盘' if '收盘' in h.columns else h.columns[3]
        out[c] = round((h[col].iloc[-1]/h[col].iloc[0]-1)*100, 2)
    except Exception as e:
        out[c]=None
    try:
        v = ak.stock_zh_index_value_csindex(symbol=c)
        v['日期']=pd.to_datetime(v['日期'])
        v = v[v['日期']<=W1].sort_values('日期').iloc[-1]
        out[c+'_y'] = (v['股息率1'], v['股息率2'])
    except Exception as e:
        out[c+'_y']=None
print('指数同窗价格收益:', {k:v for k,v in out.items() if not k.endswith('_y')})
print('9-30股息率:', {k:v for k,v in out.items() if k.endswith('_y')})
r.to_csv('WIN_季报窗.csv', index=False, encoding='utf-8-sig')
print(r.to_string(index=False))