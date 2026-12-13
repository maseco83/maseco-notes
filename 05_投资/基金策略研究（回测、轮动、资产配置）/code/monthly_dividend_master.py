import akshare as ak, pandas as pd, numpy as np, warnings, time
warnings.filterwarnings('ignore')
pd.set_option('display.width', 320)

END = pd.Timestamp('2026-11-19'); START = END - pd.Timedelta(days=365)

funds = [
 ('008163','南方标普红利低波50ETF联接A','标普中国A股大盘红利低波50','S&P自编(无中证口径)','H30269',4.47,4.65,False),
 ('021056','南方标普红利低波50ETF联接I','标普中国A股大盘红利低波50','S&P自编(无中证口径)','H30269',4.47,4.65,False),
 ('021561','天弘中证央企红利50指数A','中证央企红利50','931231',931231,3.96,3.68,False),
 ('021562','天弘中证央企红利50指数C','中证央企红利50','931231',931231,3.96,3.68,False),
 ('020466','华泰柏瑞中证央企红利ETF联接A','中证中央企业红利','000825',0,4.29,4.04,False),
 ('020467','华泰柏瑞中证央企红利ETF联接C','中证中央企业红利','000825',0,4.29,4.04,False),
 ('012761','华泰柏瑞上证红利ETF联接A','上证红利','000015',0,4.43,4.09,False),
 ('012762','华泰柏瑞上证红利ETF联接C','上证红利','000015',0,4.43,4.09,False),
 ('008114','天弘中证红利低波100联接A','中证红利低波动100','930955',0,4.47,4.79,False),
 ('007466','华泰柏瑞中证红利低波ETF联接A','中证红利低波动','H30269',0,4.47,4.65,False),
 ('021971','南方港股通央企红利ETF联接A','中证国新港股通央企红利','931722',0,6.00,5.75,False),
 ('513530','港股通红利ETF华泰柏瑞','中证港股通高股息投资(港元)','930914',0,5.41,6.29,True),
 ('520550','港股红利低波ETF招商','恒生港股通红利低波动','HSHDLV(恒生)','932596',5.18,5.25,True),
 ('561580','央企红利ETF华泰柏瑞','中证中央企业红利','000825',0,4.29,4.04,True),
 ('510720','红利国企ETF国泰','上证国有企业红利','0000xx(未取到)','000824',4.46,4.23,True),
 ('159581','红利ETF万家','中证红利','000922',0,4.48,4.24,True),
]

d = pd.read_csv('fh_raw.csv', dtype={'基金代码': str})
d['除息日期'] = pd.to_datetime(d['除息日期'], errors='coerce')

rows = []
for code, name, iname, icode, iproxy, y1, y2, is_etf in funds:
    t = d[(d['基金代码'] == code) & (d['除息日期'] > START) & (d['除息日期'] <= END)].sort_values('除息日期')
    pay12 = t['分红'].sum()
    n = len(t)
    last6 = t['分红'].iloc[-6:].sum() * 2
    # NAV series
    nav_now = nav_1y = None
    try:
        f = ak.fund_open_fund_info_em(symbol=code, indicator='单位净值走势')
        f['净值日期'] = pd.to_datetime(f['净值日期'])
        s = f.set_index('净值日期')['单位净值'].astype(float).sort_index()
        nav_now = s.iloc[-1]
        sub = s[s.index <= START]
        nav_1y = sub.iloc[-1] if len(sub) else np.nan
    except Exception as e:
        print('nav fail', code, e)
    price_now = np.nan
    if is_etf:
        try:
            h = ak.fund_etf_hist_sina(symbol=('sh' if code.startswith('5') else 'sz') + code)
            h['日期'] = pd.to_datetime(h['date'])
            h = h[h['日期'] <= END].sort_values('日期')
            price_now = h['close'].iloc[-1]
        except Exception as e:
            print('price fail', code, e)
    rows.append(dict(代码=code, 名称=name, 跟踪指数=iname, 指数代码=icode, 次=n,
                     派息12m=round(pay12, 4), run_rate=round(last6, 4),
                     NAV_1y=nav_1y, NAV_now=nav_now, 市价=price_now,
                     股息率1=y1, 股息率2=y2))

r = pd.DataFrame(rows)
r['派息率_t365%'] = (r['派息12m'] / r['NAV_1y'] * 100).round(2)
r['派息率_当期%'] = (r['派息12m'] / r['NAV_now'] * 100).round(2)
r['派息率_市价%'] = (r['派息12m'] / r['市价'] * 100).round(2)
r['run_rate%'] = (r['run_rate'] / r['NAV_now'] * 100).round(2)
r['衰减pp'] = (r['run_rate%'] - r['派息率_当期%']).round(2)
r['净值变动%'] = ((r['NAV_now'] - r['NAV_1y']) / r['NAV_1y'] * 100).round(2)
r['上限%'] = (r['股息率1'] + r['净值变动%']).round(2)
r['上限2%'] = (r['股息率2'] + r['净值变动%']).round(2)
r['缺口_12m'] = (r['派息率_当期%'] - r['上限%']).round(2)
r['缺口_run'] = (r['run_rate%'] - r['上限%']).round(2)
cols = ['代码','名称','跟踪指数','指数代码','次','派息12m','派息率_t365%','派息率_当期%','派息率_市价%','run_rate%','衰减pp','净值变动%','股息率1','股息率2','上限%','缺口_12m','缺口_run']
print(r[cols].sort_values('run_rate%', ascending=False).to_string(index=False))
r.to_csv('MASTER_月频红利_20261119.csv', index=False, encoding='utf-8-sig')