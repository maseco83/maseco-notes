import os, json, warnings, pandas as pd, numpy as np
warnings.filterwarnings("ignore"); pd.set_option("display.width",250)
ROOT=os.path.expanduser("~/maseco-notes/maseco-notes/05_投资/基金策略研究（回测、轮动、资产配置）")
CACHE=os.path.join(ROOT,"data_cache"); PE=os.path.join(CACHE,"csindex_pe")
def cs_pe(c):
    d=pd.DataFrame(json.load(open(os.path.join(PE,f"{c}.json"))))
    d["d"]=pd.to_datetime(d["tradeDate"],format="%Y%m%d")
    return d.set_index("d")["peg"].apply(pd.to_numeric,errors="coerce").sort_index()
# --- 估值序列 ---
H=cs_pe("H30269"); DIV_K=0.0458*8.39          # 锚定 2026-11 蛋卷股息率4.58% ↔ csindex PE 8.39
DIV=100.0*DIV_K/H                              # 股息率% = K / PE × 100
INS=cs_pe("399809")
sw=pd.read_csv(os.path.join(CACHE,"sw_coal_monthly.csv"),parse_dates=["发布日期"]).set_index("发布日期")["市净率"]
sw=sw[~sw.index.duplicated()].sort_index(); COAL_PB=sw.resample("ME").last().dropna()
SPX=pd.read_csv(os.path.join(PE,"SPX_monthly.csv"),parse_dates=["date"]).drop_duplicates("date").set_index("date")["pe"]
# --- 净值 ---
NAV={}
for c in ["008163","167301","008279","050025","006484","009198"]:
    NAV[c]=pd.read_csv(os.path.join(CACHE,f"otc_{c}.csv"),parse_dates=["净值日期"]).set_index("净值日期")["累计净值"]
px=pd.DataFrame(NAV).sort_index()
SLOT={"红利":"008163","保险":"167301","煤炭":"008279","标普":"050025","债":"006484","黄金":"009198"}
BASE={"红利":30,"保险":20,"煤炭":20,"标普":20}
SCHED={"008163":[(7,.015),(1e9,0)],"006484":[(7,.015),(30,.001),(1e9,0)],"009198":[(7,.015),(366,.001),(1e9,0)],
       "008279":[(7,.015),(30,.0075),(180,.005),(1e9,0)],"167301":[(7,.015),(365,.005),(730,.0025),(1e9,0)],
       "050025":[(7,.015),(365,.005),(730,.0),(1e9,0)]}
BUY=0.001
def rfee(c,d):
    for lim,r in SCHED[c]:
        if d<lim: return r
    return 0.0
# --- 用户六档规则 ---
def tier_div(v):   # 股息率：越低越贵
    if v<3.0: return "清仓",0.0
    if v<3.5: return "大幅减仓",0.5
    if v<4.0: return "中度减仓",0.75
    if v<4.6: return "中性",1.0
    if v<5.0: return "轻度加仓",1.25
    return "激进加仓",1.5
def tier_pe_ins(v):
    if v>12.0: return "清仓",0.0
    if v>10.0: return "大幅减仓",0.5
    if v>8.0:  return "中度减仓",0.75
    if v>5.0:  return "中性",1.0
    if v>4.0:  return "轻度加仓",1.25
    return "激进加仓",1.5
K_PB=1.48/1.7912   # 申万↔中证 口径比（当前值），用户阈值需 ×K_PB
def tier_pb(v):
    if v>1.8*K_PB: return "清仓",0.0
    if v>1.5*K_PB: return "大幅减仓",0.5
    if v>1.2*K_PB: return "中度减仓",0.75
    if v>0.9*K_PB: return "中性",1.0
    if v>0.7*K_PB: return "轻度加仓",1.25
    return "激进加仓",1.5
def tier_pe_spx(v):
    if v>30.0: return "清仓",0.0
    if v>26.0: return "大幅减仓",0.5
    if v>24.0: return "中度减仓",0.75
    if v>21.0: return "中性",1.0
    if v>19.0: return "轻度加仓",1.25
    return "激进加仓",1.5
# 月末"最后一次已知估值"
def last_val(s, t):
    s=s.dropna(); s=s[s.index<=t]
    return (float(s.iloc[-1]), s.index[-1]) if len(s) else (np.nan,None)
def build(t, use_rule=True, bond_floor=0.0, deadband=False, prev=None, fix_div=False):
    eq=90.0-bond_floor
    if not use_rule:
        w={SLOT[k]:BASE[k]/100 for k in BASE}; w[SLOT["黄金"]]=0.10; w[SLOT["债"]]=bond_floor/100
        return w,{}
    raw={}; info={}
    for k,s,fn in [("红利",DIV,tier_div),("保险",INS,tier_pe_ins),("煤炭",COAL_PB,tier_pb),("标普",SPX,tier_pe_spx)]:
        if k=="红利" and fix_div:
            raw[k]=BASE[k]; info[k]=["固定",1.0,float('nan')]; continue
        v,d=last_val(s,t)
        if not np.isfinite(v): nm,m="数据缺失",1.0
        else: nm,m=fn(v)
        if deadband and prev and k in prev and prev[k][1]!=m:   # 死区：乘数变化需确认
            if abs(v-prev[k][2])/max(abs(prev[k][2]),1e-9)<0.02:
                nm,m,_v=prev[k]
        raw[k]=BASE[k]*m; info[k]=[nm,m,v]
    S=sum(raw.values())
    if S>eq: raw={k:v*eq/S for k,v in raw.items()}; S=eq
    w={SLOT[k]:v/100 for k,v in raw.items()}
    w[SLOT["债"]]=bond_floor/100 + max(0.0,(eq-S))/100
    w[SLOT["黄金"]]=0.10
    return w,info
def run(start="2021-01-04",end="2026-11-12",use_rule=True,bond_floor=0.0,deadband=False,name="",fix_div=False):
    p=px.loc[start:end].dropna(); idx=p.index
    first=p.groupby([idx.year,idx.month]).head(1).index
    lastd=p.groupby([idx.year,idx.month]).tail(1).index
    cash=0.; lots={c:[] for c in p.columns}; inv=0.; fee=0.; turn=0.; vals=[]; ws=[]; tiers=[]
    prev=None; tiers={}
    for i,t in enumerate(first):
        cash+=10000 if i==0 else 1500; inv+=10000 if i==0 else 1500
        sig=[x for x in lastd if x<t]; st=pd.Timestamp(sig[-1]) if sig else pd.Timestamp(t)
        w,info=build(st,use_rule,bond_floor,deadband,prev,fix_div)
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
                amt=min(nd,cash); f=amt*BUY; cash-=amt; fee+=f; turn+=amt; lots[c].append([(amt-f)/p.loc[t,c], t])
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
R.append(run(use_rule=False,name="B 固定基准 30/20/20/20+金10（债0）"))
R.append(run(use_rule=True,name="A 你的六档规则·月度"))
R.append(run(use_rule=True,bond_floor=20,name="A2 你的规则+债固定20%"))
R.append(run(use_rule=True,deadband=True,name="A3 你的规则+2%死区确认"))
R.append(run(use_rule=True,fix_div=True,name="A4 红利固定30%（剔除红利格失真）"))
out=pd.DataFrame([{k:v for k,v in r.items() if k not in ("avgw","tw","tiers")} for r in R])
print(out.to_string(index=False))
print("\n平均仓位：")
for r in R: print(f"  {r['方案']:38s}",r["avgw"])
print("\n档位触发次数：")
for r in R:
    if r["tiers"]: print(f"  {r['方案']}:",{k:dict(v) for k,v in r["tiers"].items()})
# 归因
p=px.loc["2021-01-04":"2026-11-12"].dropna(); yrs=(p.index[-1]-p.index[0]).days/365.25
ann={c:((p[c].iloc[-1]/p[c].iloc[0])**(1/yrs)-1)*100 for c in p.columns}
print("\n各资产区间年化%(2021-2026)：",{k:round(v,2) for k,v in ann.items()})
A=[r for r in R if r["方案"].startswith("A 你的")][0]; Bb=R[0]
print("\n归因（A 相对 B）：")
tot=0
for c in p.columns:
    dw=(A["avgw"][c]-Bb["avgw"][c])/100; ct=dw*ann[c]; tot+=ct
    print(f"  {c}: {Bb['avgw'][c]:5.1f}%→{A['avgw'][c]:5.1f}%  偏离{dw*100:+6.1f}pp × 年化{ann[c]:6.2f}% = {ct:+5.2f}pp")
print(f"  合计 {tot:+.2f}pp ，实际差 {A['年化']-Bb['年化']:+.2f}pp")
import pickle
pickle.dump(R,open("/tmp/bt_user.pkl","wb"))
