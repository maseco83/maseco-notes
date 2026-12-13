import os, json, warnings, pandas as pd, numpy as np
warnings.filterwarnings("ignore"); pd.set_option("display.width",250)
ROOT=os.path.expanduser("~/maseco-notes/maseco-notes/05_投资/基金策略研究（回测、轮动、资产配置）")
CACHE=os.path.join(ROOT,"data_cache"); PE=os.path.join(CACHE,"csindex_pe")
def cs_pe(c):
    d=pd.DataFrame(json.load(open(os.path.join(PE,f"{c}.json"))))
    d["d"]=pd.to_datetime(d["tradeDate"],format="%Y%m%d")
    return d.set_index("d")["peg"].apply(pd.to_numeric,errors="coerce").sort_index()
# ---------- 估值序列 ----------
H=cs_pe("H30269"); DIV_K=0.0458*8.39
DIV=(100.0*DIV_K/H).rename("红利股息率")
INS=cs_pe("399809").rename("保险PE")
PE1000=cs_pe("000852").rename("中证1000PE")
PEYL=cs_pe("399989").rename("中证医疗PE")
sw=pd.read_csv(os.path.join(CACHE,"sw_coal_monthly.csv"),parse_dates=["发布日期"]).set_index("发布日期")["市净率"]
sw=sw[~sw.index.duplicated()].sort_index(); COAL_PB=sw.resample("ME").last().dropna().rename("煤炭PB")
SPX=pd.read_csv(os.path.join(PE,"SPX_monthly.csv"),parse_dates=["date"]).drop_duplicates("date").set_index("date")["pe"].rename("标普PE")
# ---------- 净值 ----------
def nav(c):
    return pd.read_csv(os.path.join(CACHE,f"otc_{c}.csv"),parse_dates=["净值日期"]).set_index("净值日期")["累计净值"]
px=pd.DataFrame({c:nav(c) for c in ["008163","167301","008279","050025","006484","009198","004191","162412"]}).sort_index()
# ---------- 六档 ----------
def tier_div(v):
    if v<3.0: return "清仓",0.0
    if v<3.5: return "大幅减仓",0.5
    if v<4.0: return "中度减仓",0.75
    if v<4.6: return "中性",1.0
    if v<5.0: return "轻度加仓",1.25
    return "激进加仓",1.5
def tier_ins(v):
    if v>12.0: return "清仓",0.0
    if v>10.0: return "大幅减仓",0.5
    if v>8.0:  return "中度减仓",0.75
    if v>5.0:  return "中性",1.0
    if v>4.0:  return "轻度加仓",1.25
    return "激进加仓",1.5
K_PB=1.48/1.7912
def tier_coal(v):
    if v>1.8*K_PB: return "清仓",0.0
    if v>1.5*K_PB: return "大幅减仓",0.5
    if v>1.2*K_PB: return "中度减仓",0.75
    if v>0.9*K_PB: return "中性",1.0
    if v>0.7*K_PB: return "轻度加仓",1.25
    return "激进加仓",1.5
def tier_spx(v):
    if v>30.0: return "清仓",0.0
    if v>26.0: return "大幅减仓",0.5
    if v>24.0: return "中度减仓",0.75
    if v>21.0: return "中性",1.0
    if v>19.0: return "轻度加仓",1.25
    return "激进加仓",1.5
# 新增两格：阈值由全历史分位锚定后取整（P20/P40/P60/P80/P95 → 六档）
def tier_1000(v):
    if v>61.0: return "清仓",0.0
    if v>46.0: return "大幅减仓",0.5
    if v>32.0: return "中度减仓",0.75
    if v>26.0: return "中性",1.0
    if v>22.0: return "轻度加仓",1.25
    return "激进加仓",1.5
def tier_yl(v):
    if v>75.0: return "清仓",0.0
    if v>58.0: return "大幅减仓",0.5
    if v>46.0: return "中度减仓",0.75
    if v>33.0: return "中性",1.0
    if v>27.0: return "轻度加仓",1.25
    return "激进加仓",1.5
def last_val(s,t):
    s=s.dropna(); s=s[s.index<=t]
    return (float(s.iloc[-1]), s.index[-1]) if len(s) else (np.nan,None)
# ---------- 槽位方案 ----------
OLD={"红利":("008163",30,DIV,tier_div),"保险":("167301",20,INS,tier_ins),
     "煤炭":("008279",20,COAL_PB,tier_coal),"标普":("050025",20,SPX,tier_spx)}
NEW={"红利":("008163",30,DIV,tier_div),"中证1000":("004191",20,PE1000,tier_1000),
     "中证医疗":("162412",20,PEYL,tier_yl),"标普":("050025",20,SPX,tier_spx)}
SCHED={"008163":[(7,.015),(1e9,0)],"006484":[(7,.015),(30,.001),(1e9,0)],"009198":[(7,.015),(366,.001),(1e9,0)],
       "008279":[(7,.015),(30,.0075),(180,.005),(1e9,0)],"167301":[(7,.015),(365,.005),(730,.0025),(1e9,0)],
       "050025":[(7,.015),(365,.005),(730,.0),(1e9,0)],"004191":[(7,.015),(7,.005),(365,.0025),(730,.0),(1e9,0)],
       "162412":[(7,.015),(7,.005),(365,.0025),(730,.0),(1e9,0)]}
BUY=0.001
def rfee(c,d):
    for lim,r in SCHED[c]:
        if d<lim: return r
    return 0.0
def build(t,SLOTS,use_rule=True,bond_floor=0.0,deadband=False,prev=None,fix_div=False):
    eq=90.0-bond_floor; raw={}; info={}
    if not use_rule:
        for k,(c,b,s,fn) in SLOTS.items(): raw[c]=b
    else:
        for k,(c,b,s,fn) in SLOTS.items():
            if k=="红利" and fix_div: raw[c]=b; info[k]=["固定",1.0,float('nan')]; continue
            v,d=last_val(s,t)
            if not np.isfinite(v): nm,m="数据缺失",1.0
            else: nm,m=fn(v)
            if deadband and prev and k in prev and prev[k][1]!=m:
                if abs(v-prev[k][2])/max(abs(prev[k][2]),1e-9)<0.02: nm,m,_v=prev[k]
            raw[c]=b*m; info[k]=[nm,m,v]
    S=sum(raw.values())
    if S>eq: raw={k:v*eq/S for k,v in raw.items()}; S=eq
    w={k:v/100 for k,v in raw.items()}
    w["债"]=bond_floor/100+max(0.0,(eq-S))/100; w["黄金"]=0.10
    return w,info
def run(SLOTS,name,start="2021-01-04",end="2026-11-12",use_rule=True,bond_floor=0.0,deadband=False,fix_div=False):
    cols=[v[0] for v in SLOTS.values()]+["006484","009198"]
    p=px.loc[start:end][cols].dropna(); idx=p.index
    first=p.groupby([idx.year,idx.month]).head(1).index
    lastd=p.groupby([idx.year,idx.month]).tail(1).index
    cash=0.; lots={c:[] for c in p.columns}; inv=0.; fee=0.; turn=0.; vals=[]; ws=[]
    prev=None; tiers={}
    for i,t in enumerate(first):
        cash+=10000 if i==0 else 1500; inv+=10000 if i==0 else 1500
        sig=[x for x in lastd if x<t]; st=pd.Timestamp(sig[-1]) if sig else pd.Timestamp(t)
        w,info=build(st,SLOTS,use_rule,bond_floor,deadband,prev,fix_div)
        if info: prev={k:[v[0],v[1],v[2]] for k,v in info.items()}
        for k,v in (info or {}).items():
            tiers.setdefault(k,{}).setdefault(v[0],0); tiers[k][v[0]]+=1
        val={c:(sum(s for s,_ in lots[c])*p.loc[t,c] if lots[c] else 0.) for c in p.columns}
        tot=cash+sum(val.values()); tgt={c:tot*w.get(c,0.) for c in p.columns}
        for c in p.columns:
            need=val[c]-tgt[c]
            while need>1e-6 and lots[c]:
                sh,dt=lots[c][0]; pr=p.loc[t,c]; lv=sh*pr
                if lv<=need:
                    f=rfee(c,(t-dt).days)*lv; cash+=lv-f; fee+=f; turn+=lv; need-=lv; lots[c].pop(0)
                else:
                    part=need/pr; f=rfee(c,(t-dt).days)*need; lots[c][0]=[sh-part,dt]; cash+=need-f; fee+=f; turn+=need; need=0.
        for c in p.columns:
            have=(sum(s for s,_ in lots[c])*p.loc[t,c]) if lots[c] else 0.
            nd=tgt[c]-have
            if nd>1e-6 and cash>1e-6:
                amt=min(nd,cash); f=amt*BUY; cash-=amt; fee+=f; turn+=amt; lots[c].append([(amt-f)/p.loc[t,c],t])
        val={c:(sum(s for s,_ in lots[c])*p.loc[t,c] if lots[c] else 0.) for c in p.columns}
        tot=cash+sum(val.values()); vals.append(tot); ws.append({c:val[c]/tot for c in p.columns})
    s=pd.Series(vals,index=first); tw=[1.]; pre=s.iloc[0]
    for i in range(1,len(s)): tw.append(tw[-1]*(s.iloc[i]/(pre+1500))); pre=s.iloc[i]
    tws=pd.Series(tw,index=s.index); yrs=(s.index[-1]-s.index[0]).days/365.25
    ann=tws.iloc[-1]**(1/yrs)-1; vol=tws.pct_change().std()*np.sqrt(12); dd=(tws/tws.cummax()-1).min()
    return dict(方案=name,期末=round(s.iloc[-1]),年化=round(ann*100,2),波动=round(vol*100,2),
                回撤=round(dd*100,1),卡玛=round(ann/abs(dd),2),费用=round(fee),换手=round(turn/inv*100),
                avgw={c:round(np.mean([x[c] for x in ws])*100,1) for c in p.columns},tw=tws,tiers=tiers)
R=[]
R.append(run(OLD,"O 原方案 红利/保险/煤炭/标普+金10"))
R.append(run(NEW,"N 替换版 红利/中证1000/中证医疗/标普+金10"))
R.append(run(OLD,"O 原方案·固定基准",use_rule=False))
R.append(run(NEW,"N 替换版·固定基准",use_rule=False))
R.append(run(NEW,"N + 债20%底仓",bond_floor=20))
R.append(run(NEW,"N + 2%死区",deadband=True))
R.append(run(OLD,"O + 债20%底仓",bond_floor=20))
R.append(run(NEW,"N 近3年",start="2023-11-16"))
R.append(run(OLD,"O 近3年",start="2023-11-16"))
out=pd.DataFrame([{k:v for k,v in r.items() if k not in ("avgw","tw","tiers")} for r in R])
print(out.to_string(index=False))
print("\n平均仓位：")
for r in R: print(f"  {r['方案']:34s}",r["avgw"])
print("\n档位触发次数：")
for r in R:
    if r["tiers"]: print(f"  {r['方案']}:",{k:dict(v) for k,v in r["tiers"].items()})
print("\n今日(2026-11)各格判档：")
for SL,nm in [(OLD,"O 原方案"),(NEW,"N 替换版")]:
    tot=0; line=[]
    for k,(c,b,s,fn) in SL.items():
        v,d=last_val(s,pd.Timestamp("2026-11-16"))
        n,m=fn(v) if np.isfinite(v) else ("数据缺失",1.0)
        line.append(f"{k} {v:.2f}→{n}({b*m:.1f}%)"); tot+=b*m
    print(f"  {nm}: "+" | ".join(line)+f" | 合计{tot:.1f}% → 归一后债{max(0,90-tot):.1f}%")
import pickle; pickle.dump(R,open("/tmp/bt_v11.pkl","wb"))