import requests, re, fitz, akshare as ak, pandas as pd, warnings
warnings.filterwarnings('ignore')
pd.set_option('display.width', 260)
UA = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://fundf10.eastmoney.com/'}

codes = ['008163','021561','020466','012761','008114','007466','021971','513530','520550','561580','510720','159581']
res = []
for code in codes:
    try:
        r = requests.get(f'https://api.fund.eastmoney.com/f10/JJGG?fundcode={code}&pageIndex=1&pageSize=30&type=3',
                         headers=UA, timeout=20).json()
        it = [i for i in r['Data'] if '季度报告' in i['TITLE']][0]
        pdf = requests.get(f"https://pdf.dfcfw.com/pdf/H2_{it['ID']}_1.pdf", headers=UA, timeout=40).content
        doc = fitz.open(stream=pdf, filetype='pdf')
        txt = re.sub(r'[ \t]+', ' ', '\n'.join(p.get_text() for p in doc))
        m = re.search(r'过去一年\s*([\-\d\.]+)%\s*([\d\.]+)%\s*([\-\d\.]+)%', txt)
        m3 = re.search(r'过去三个月\s*([\-\d\.]+)%', txt)
        res.append(dict(代码=code, 净值1y=float(m.group(1)), 基准1y=float(m.group(3)),
                        sd=float(m.group(2)), 净值3m=float(m3.group(1)) if m3 else None))
        print(code, 'ok', res[-1])
    except Exception as e:
        print(code, 'FAIL', repr(e)[:80])
pd.DataFrame(res).to_csv('perf_2026Q3.csv', index=False, encoding='utf-8-sig')