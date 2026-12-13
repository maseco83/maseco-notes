import os, json, warnings, pandas as pd, numpy as np
warnings.filterwarnings("ignore"); pd.set_option("display.width",250)
ROOT=os.path.expanduser("~/maseco-notes/maseco-notes/05_投资/基金策略研究（回测、轮动、资产配置）")
CACHE=os.path.join(ROOT,"data_cache"); PE=os.path.join(CACHE,"csindex_pe")
def cs_pe(c):
    d=pd.DataFrame(json.load(open(os.path.join(PE,f"{c}.json"))))
    d["d"]=pd.to_datetime(d["tradeDate"],format="%Y%m%d")
    return d.set_index("d")["peg"].apply(pd.to_numeric,errors="coerce").sort_index()
H=cs_pe("H30269"); DIV=(100.0*(0.0458*8.39)/H).rename("红利")
INS=cs_pe("399809").rename("保险PE"); PE1000=cs_pe("000852").rename("1000PE"); PEYL=cs_me if False else cs_pe("399989").rename("医疗PE")
sw=pd.read_csv(os.path.join(CACHE,"sw_coal_monthly.csv"),parse_dates=["发布日期"]).set_index("发布日期")["市净率"]
sw=sw[~sw.index.duplicated()].sort_index(); COAL_PB=sw.resample("ME").last().dropna()
SPX=pd.read_csv(os.path.join(PE,"SPX_monthly.csv"),parse_dates=["date"]).drop_duplicates("date").set_index("date")["pe"]
def nav(c): return pd.read_csv(os.path.join(CACHE,f"otc_{c}.csv"),parse_dates=["净值日期"]).set_index("净值日期")["累计净值"]
px=pd.DataFrame({c:nav(c) for c in ["008163","167301","008279","050025","006484","009198","004191","162412"]})
pc=pd.read_csv(os.path.join(CACHE,"probe","probe_close_clean.csv"),index_col=0,parse_dates=True)
px["159985"]=pc["豆粕"]; px=px.sort_index()
# 豆粕：价格分位锚定绝对价格阈值
cy=px["159985"].dropna(); Q=[cy.quantile(x) for x in (.2,.4,.6,.8,.95)]
print("豆粕 159985 价格分位锚点 P20/40/60/80/95 ="," / ".join(f"{x:.3f}" for x in Q),"现价",round(cy.iloc[-1],3))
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
    if v>8.0: return "中度减仓",0.75
    if v>5.0: return "中性",1.0
    if v>4.0: return "轻度加仓",1.25
    return "激进加仓",1.5
K=1.48/1.7912
def tier_coal(v):
    if v>1.8*K: return "清仓",0.0
    if v>1.5*K: return "大幅减仓",0.5
    if v>1.2*K: return "中度减仓",0.75
    if v>0.9*K: return "中性",1.0
    if v>0.7*K: return "轻度加仓",1.25
    return "激进加仓",1.5
def tier_spx(v):
    if v>30.0: return "清仓",0.0
    if v>26.0: return "大幅减仓",0.5
    if v>24.0: return "中度减仓",0.75
    if v>21.0: return "中性",1.0
    if v>19.0: return "轻度加仓",1.25
    return "激进加仓",1.5
def mk_tier(q):
    a,b,c,d,e=[round(float(x),2) for x in q]
    def f(v):
        if v>e: return "清仓",0.0
        if v>d: return "大幅减仓",0.5
        if v>c: return "中度减仓",0.75
        if v>b: return "中性",1.0
        if v>a: return "轻度加仓",1.25
        return "激进加仓",1.5
    return f
T1000=mk_tier([22.12,25.37,30.21,45.98,61.28]); TYL=mk_tier([27.32,32.54,48.03,58.31,75.64]); TDOU=mk_tier(Q)
def last_val(s,t):
    s=s.dropna(); s=s[s.index<=t]
    return (float(s.iloc[-1]), s.index[-1]) if len(s) else (np.nan,None)
SLOTS_CAND={
 "中证1000":("004191",PE1000,T1000),
 "中证医疗":("162412",PEYL,TYL),
 "豆粕":("159985",px["159985"],TDOU)}
BASE_SLOT={"保险":("167301",INS,tier_ins),"煤炭":("008279",COAL_PB,tier_coal)}
FIXED={"红利":("008163",DIV,tier_div),"标普":("050025",SPX,tier_spx)}
SCHED={"008163":[(7,.015),(1e9,0)],"006484":[(7,.015),(30,.001),(1e9,0)],"009198":[(7,.015),(366,.001),(1e9,0)],
 "008279":[(7,.015),(30,.0075),(180,.005),(1e9,0)],"167301":[(7,.015),(365,.005),(730,.0025),(1e9,0)],
 "050025":[(7,.015),(365,.005),(730,0),(1e9,0)],"004191":[(7,.015),(7,.005),(365,.0025),(730,0),(1e9,0)],
 "162412":[(7,.015),(7,.005),(365,.0025),(730,0),(1e9,0)],"159985":[(1e9,.0002)]}
BUY=0.001
def rfee(c,d):
    for lim,r in SCHED.get(c,[(1e9,0)]):
        if d<lim: return r
    return 0.0
def run(slots,name,start="2021-01-04",end="2026-11-12",use_rule=True,bond_floor=0.0):
    cfg=dict(FIXED); cfg.update(slots)
    cols=[v[0] for v in cfg.values()]+["006484","009198"]
    p=px.loc[start:end][cols].dropna(); idx=p.index
    first=p.groupby([idx.year,idx.month]).head(1).index; lastd=p.groupby([idx.year,idx.month]).tail(1).index
    cash=0.;lots={c:[] for c in p.columns};inv=0.;fee=0.;turn=0.;vals=[];ws=[]
    for i,t in enumerate(first):
        cash+=10000 if i==0 else 1500; inv+=10000 if i==0 else 1500
        sig=[x for x in lastd if x<t]; st=pd.Timestamp(sig[-1]) if sig else pd.Timestamp(t)
        raw={}; under=0
        BASEB={"红利":30}
        if use_rule:
            for k,(c,s,fn) in cfg.items():
                v,_=last_val(s,st)
                m=fn(v)[1] if np.isfinite(v) else 1.0
                raw[c]=BASEB.get(k,20)*m
        else:
            for k,(c,s,fn) in cfg.items(): raw[c]=BASEB.get(k,20)
        eq=90.0-bond_floor; S=sum(raw.values())
        if S>eq: raw={k:v*eq/S for k,v in raw.items()}; S=eq
        w={k:v/100 for k,v in raw.items()}; w["006484"]=bond_floor/100+max(0.0,eq-S)/100; w["009198"]=0.10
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
    return dict(方案=name,期末=round(s.iloc[-1]),年化=round(ann*100,2),波动=round(vol*100,2),回撤=round(dd*100,1),
                卡玛=round(ann/abs(dd),2),费用=round(fee),换手=round(turn/inv*100),
                avgw={c:round(np.mean([x[c] for x in ws])*100,1) for c in p.columns},tw=tws)
R=[run(BASE_SLOT,"O 原方案：保险+煤炭")]
for nm in SLOTS_CAND:
    R.append(run({"保险":BASE_SLOT["保险"],"煤炭":SLOTS_CAND[nm]},f"煤炭→{nm}（保险留）"))
    R.append(run({"保险":SLOTS_CAND[nm],"煤炭":BASE_SLOT["煤炭"]},f"保险→{nm}（煤炭留）"))
import itertools
for a,b in itertools.combinations(SLOTS_CAND,2):
    R.append(run({"保险":SLOTS_CAND[a],"煤炭":SLOTS_CAND[b]},f"{a}+{b} 全替换"))
    R.append(run({"保险":SLOTS_CAND[a],"煤炭":SLOTS_CAND[b]},f"{a}+{b} 全替换·债20",bond_floor=20))
print("\n《全样本 2021-01→2026-11，初始1万+月1500，累计投入115,000》")
print(pd.DataFrame([{k:v for k,v in r.items() if k not in ("avgw","tw")} for r in R]).to_string(index=False))
print("\n平均仓位（前6列）:")
for r in R:
    aw=r["avgw"]; print(f"  {r['方案']:28s} 红利{aw['008163']:5.1f} 标普{aw['050025']:5.1f} 金{aw['009198']:5.1f} 债{aw['006484']:5.1f} | 槽1={aw.get('167301',aw.get('004191',aw.get('162412',0))):5.1f} 槽2={aw.get('008279',aw.get('004191',aw.get('162412',aw.get('159985',0)))):5.1f}")
import pickle; pickle.dump(R,open("/tmp/bt_iso.pkl","wb"))