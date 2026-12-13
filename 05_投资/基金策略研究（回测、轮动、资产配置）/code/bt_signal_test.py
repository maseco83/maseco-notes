import os, json, warnings, pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
warnings.filterwarnings("ignore")
pd.set_option("display.width",250)
ROOT=os.path.expanduser("~/maseco-notes/maseco-notes/05_投资/基金策略研究（回测、轮动、资产配置）")
CACHE=os.path.join(ROOT,"data_cache"); PE=os.path.join(CACHE,"csindex_pe")
fm.fontManager.addfont("/System/Library/Fonts/Hiragino Sans GB.ttc")
plt.rcParams["font.family"]="Hiragino Sans GB"; plt.rcParams["axes.unicode_minus"]=False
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
SLOT={"红利":"008163","煤炭":"008279","证保":"000950","标普":"SPX"}

# 1) 档位分布 + 前瞻收益检验
def band(v):
    if v>=90: return "高估"
    if v>=70: return "偏高"
    if v>=30: return "普通"
    if v>=10: return "偏低"
    return "低估"
print("=== 各档位出现月数 & 该档位后未来12个月平均收益 ===")
for k in PEs:
    m=PCT[k].resample("ME").last().dropna()
    m=m[m.index>="2020-05-01"]
    s=px[SLOT[k]]
    fwd={}
    for d in m.index:
        pos=s.index.searchsorted(d,side="right")-1
        if pos<0: continue
        j=s.index.searchsorted(s.index[pos]+pd.Timedelta(days=365),side="left")
        if j>=len(s): continue
        fwd[d]=(s.iloc[j]/s.iloc[pos]-1)*100
    df=pd.DataFrame({"pct":m,"fwd":pd.Series(fwd)}).dropna()
    df["档"]=df["pct"].apply(band)
    g=df.groupby("档").agg(月数=("fwd","size"),未来12月均值=("fwd","mean")).reindex(["低估","偏低","普通","偏高","高估"]).dropna()
    print(f"\n{k}（{df.index.min():%Y-%m}~{df.index.max():%Y-%m}，共{len(df)}月）")
    print(g.round(1).to_string())

# 2) 图
fig,ax=plt.subplots(1,2,figsize=(15,6),gridspec_kw={"width_ratios":[1.5,1]})
cols={"A1":"#c0392b","B":"#2c3e50","A4":"#27ae60","A8":"#e67e22"}
lab={"A1":"A1 你的5档·月度","B":"B 固定基准","A4":"A4 三档80/20·月度","A8":"A8 只买不卖·5档"}
for k,f in cols.items():
    t=pd.read_csv(os.path.join(CACHE,f"t_{k}.csv"),index_col=0,parse_dates=True).iloc[:,0]
    ax[0].plot(t.index,t.values,label=lab[k],color=f,lw=1.8)
ax[0].set_title("定投+再平衡 净值曲线（剔除现金流，初始=1）"); ax[0].legend(loc="upper left")
ax[0].grid(alpha=.3); ax[0].axhline(1,color="k",lw=.5,ls=":")
W={"红利":(23.4,30),"煤炭":(14.4,20),"证券保险":(21.8,20),"标普":(12.4,20),"债":(18.0,0),"黄金":(10.0,10)}
names=list(W); x=np.arange(len(names)); a=[W[n][0] for n in names]; b=[W[n][1] for n in names]
ax[1].barh(x-0.2,a,0.38,label="A1 你的规则",color="#c0392b")
ax[1].barh(x+0.2,b,0.38,label="B 固定基准",color="#2c3e50")
ax[1].set_yticks(x); ax[1].set_yticklabels(names); ax[1].invert_yaxis()
for i,(va,vb) in enumerate(zip(a,b)):
    ax[1].text(va+.3,i-0.2,f"{va:.1f}%",va="center",fontsize=9)
    ax[1].text(vb+.3,i+0.2,f"{vb:.1f}%",va="center",fontsize=9)
ax[1].set_title("6.5 年平均仓位：规则 vs 基准"); ax[1].legend(); ax[1].grid(alpha=.3,axis="x")
plt.tight_layout()
out=os.path.join(ROOT,"回测_估值乘数策略.png"); plt.savefig(out,dpi=150); print("\n图已存",out,os.path.getsize(out))
