import os, json, warnings, pandas as pd, numpy as np
warnings.filterwarnings("ignore")
pd.set_option("display.width",250)
ROOT=os.path.expanduser("~/maseco-notes/maseco-notes/05_投资/基金策略研究（回测、轮动、资产配置）")
CACHE=os.path.join(ROOT,"data_cache"); PE=os.path.join(CACHE,"csindex_pe")
def cs_pe(c):
    df=pd.DataFrame(json.load(open(os.path.join(PE,f"{c}.json"))))
    df["tradeDate"]=pd.to_datetime(df["tradeDate"],format="%Y%m%d")
    return pd.Series(pd.to_numeric(df["peg"],errors="coerce").values,index=df["tradeDate"]).sort_index()
PEs={"红利":cs_pe("H30269"),"煤炭":cs_pe("399998"),"证保":cs_pe("399966")}
spx=pd.read_csv(os.path.join(PE,"SPX_monthly.csv"),parse_dates=["date"]).drop_duplicates("date").set_index("date")["pe"]
PEs["标普"]=spx.resample("ME").last().dropna()
def ph(s,w):
    v=s.values.astype(float); o=np.full(len(v),np.nan)
    for i in range(len(v)):
        seg=v[max(0,i-w+1):i+1]; seg=seg[~np.isnan(seg)]
        if len(seg)>=w*0.6: o[i]=(seg<=v[i]).mean()*100
    return pd.Series(o,index=s.index)
PCT={k:ph(s,60 if k=="标普" else 1260) for k,s in PEs.items()}
nav={}
for c in ["008163","008279","000950","006484","009198"]:
    nav[c]=pd.read_csv(os.path.join(CACHE,f"otc_{c}.csv"),parse_dates=["净值日期"]).set_index("净值日期")["累计净值"]
nav["SPX"]=pd.read_csv(os.path.join(CACHE,"etf_513500_hfq.csv"),parse_dates=["date"]).set_index("date")["close"]
px=pd.DataFrame(nav).sort_index()
SCHED={"008163":[(7,.015),(1e9,0)],"006484":[(7,.015),(30,.001),(1e9,0)],"009198":[(7,.015),(366,.001),(1e9,0)],
       "008279":[(7,.015),(30,.0075),(180,.005),(1e9,0)],"000950":[(7,.015),(365,.005),(730,.0025),(1e9,0)],
       "SPX":[(7,.015),(365,.005),(730,.0025),(1e9,0)]}
BUY=0.001
def rfee(c,d):
    for lim,r in SCHED[c]:
        if d<lim: return r
BASE={"红利":30,"煤炭":20,"证保":20,"标普":20}; SLOT={"红利":"008163","煤炭":"008279","证保":"000950","标普":"SPX"}
BOND,GOLD="006484","009198"
T5=[("高估",90,1e9,0.0),("偏高",70,90,0.5),("普通",30,70,1.0),("偏低",10,30,1.25),("低估",-1,10,1.5)]
T3=[("高估",80,1e9,0.0),("普通",20,80,1.0),("低估",-1,20,1.5)]
def pick(p,t):
    for nm,lo,hi,m in t:
        if lo<=p<hi: return nm,m
    return "普通",1.0
def tw_est(st,tbl):
    raw={}
    for k,b in BASE.items():
        d=PCT[k].dropna(); d=d[d.index<=st]
        v=round(float(d.iloc[-1]),2) if len(d) else 50.0
        raw[k]=b*pick(v,tbl)[1]
    S=sum(raw.values())
    if S>90: raw={k:v*90/S for k,v in raw.items()}
    w={SLOT[k]:v/100 for k,v in raw.items()}; w[BOND]=(90-S)/100 if S<90 else 0.0; w[GOLD]=.10
    return w
def run(mode="est",tbl=T5,fixed=None,annual=False,buyonly=False,start="2020-05-14",end="2026-11-12"):
    p=px.loc[start:end].dropna(); idx=p.index
    first=p.groupby([idx.year,idx.month]).head(1).index
    last=p.groupby([idx.year,idx.month]).tail(1).index
    cash=0.; lots={c:[] for c in p.columns}; inv=0.; fee=0.; turn=0.; vals=[]; ws=[]
    for i,t in enumerate(first):
        cash+=10000 if i==0 else 1500; inv+=10000 if i==0 else 1500
        sig=last[last<t]; st=pd.Timestamp(sig[-1]) if len(sig) else pd.Timestamp(t)
        w = tw_est(st,tbl) if mode=="est" else fixed
        do_reb = (i==0) or (not annual) or (t.month==1 and not buyonly)
        if buyonly:
            do_reb=False
        val={c:(sum(s for s,_ in lots[c])*p.loc[t,c] if lots[c] else 0.) for c in p.columns}
        total=cash+sum(val.values())
        if do_reb:
            tgt={c:total*w.get(c,0.) for c in p.columns}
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
                need=tgt[c]-have
                if need>1e-6 and cash>1e-6:
                    amt=min(need,cash); f=amt*BUY; cash-=amt; fee+=f; turn+=amt
                    lots[c].append([(amt-f)/p.loc[t,c], t])
        else:
            # 只买：把现金按目标权重与当前权重的缺口分配
            tot=cash+sum(val.values())
            gap={c:max(0., tot*w.get(c,0.)-val[c]) for c in p.columns}
            gs=sum(gap.values())
            if gs>0:
                for c in p.columns:
                    if gap[c]>0 and cash>1e-6:
                        amt=min(cash, cash*gap[c]/gs); f=amt*BUY; cash-=amt; fee+=f; turn+=amt
                        lots[c].append([(amt-f)/p.loc[t,c], t])
        val={c:(sum(s for s,_ in lots[c])*p.loc[t,c] if lots[c] else 0.) for c in p.columns}
        tot=cash+sum(val.values()); vals.append(tot); ws.append({c:val[c]/tot for c in p.columns})
    s=pd.Series(vals,index=first); tw=[1.]; prev=s.iloc[0]
    for i in range(1,len(s)):
        tw.append(tw[-1]*(s.iloc[i]/(prev+1500))); prev=s.iloc[i]
    tws=pd.Series(tw,index=s.index); yrs=(s.index[-1]-s.index[0]).days/365.25
    ann=tws.iloc[-1]**(1/yrs)-1; vol=tws.pct_change().std()*np.sqrt(12); dd=(tws/tws.cummax()-1).min()
    return dict(期末=round(s.iloc[-1]),TWR年化=round(ann*100,2),波动=round(vol*100,2),最大回撤=round(dd*100,1),
                卡玛=round(ann/abs(dd),2),费用=round(fee),换手=round(turn/inv*100),
                avgw={k:round(np.mean([x[k] for x in ws])*100,1) for k in p.columns},tw=tws)
FW={SLOT[k]:b/100 for k,b in BASE.items()}; FW[GOLD]=.10; FW[BOND]=0.
R=[("B 固定基准·月度",run("fixed",fixed=FW)),
   ("A1 你的5档·月度",run("est",T5)),
   ("A4 三档80/20·月度",run("est",T3)),
   ("A8 只买不卖·5档",run("est",T5,buyonly=True)),
   ("A9 5档·年度再平衡",run("est",T5,annual=True)),
   ("A10 三档·年度再平衡",run("est",T3,annual=True))]
df=pd.DataFrame([{k:v for k,v in r.items() if k not in ("avgw","tw")}|{"方案":n} for n,r in R])
print(df[["方案","期末","TWR年化","波动","最大回撤","卡玛","费用","换手"]].to_string(index=False))
print("\n平均仓位：")
for n,r in R: print(f"  {n:20s}",r["avgw"])
R[1][1]["tw"].to_csv(os.path.join(CACHE,"t_A1.csv")); R[0][1]["tw"].to_csv(os.path.join(CACHE,"t_B.csv"))
R[3][1]["tw"].to_csv(os.path.join(CACHE,"t_A8.csv")); R[2][1]["tw"].to_csv(os.path.join(CACHE,"t_A4.csv"))
print("\n曲线已存")
