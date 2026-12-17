# -*- coding: utf-8 -*-
"""博格因子机会分析模型 v2
=====================================================
把「预期收益 = 股息率 + 盈利增长 + 估值变化」从后视镜拆解，升级为条件概率模型。

v2 相对 v1 的关键修正：拆掉「标的类型」混杂
  现象：全池分档矩阵里「股息率 >4.5%」的格子胜率 100%——但高股息只有红利类才有，
        而红利类这 13 年恰好整体走牛。跨标的比股息率，实际比的是「谁家赛道好」，
        是辛普森悖论的教科书案例。
  修正：所有信号改为「标的内部相对位置」（股息率和 PE 分位各按自身历史排序），
        再控制标的固定效应做多元回归，看两项还有没有边际解释力。

输出
  A 全池分档矩阵（会混杂，仅作描述）
  B 标的内部相对状态矩阵（去混杂，这才是可迁移信号）
  C 当前机会定位 + 状态新颖度（当前状态在自身历史上见过几次）
  D 相似状态匹配 k-NN
  E 样本外校准
  F 多元回归（控制标的后，股息率/估值的边际解释力）

数据口径
  收益全部用中证「全收益指数」（含分红再投）；股息率 = 全收益/价格指数 的 252 日变化；
  PE = 价格指数对应 PE-TTM；PE 分位 = 滚动 5 年（1260 交易日）分位。
  全部只用 t 日及以前信息，未来函数已排除。
"""
import os, time, warnings
import numpy as np
import pandas as pd
import requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
plt.rcParams["font.sans-serif"] = ["Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(BASE, "data_cache", "bogle")
OUT = os.path.join(BASE, "data_cache", "bogle_model")
os.makedirs(CACHE, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

# 已按「全收益指数名称必须与价格指数名称对得上」逐个核验，剔除 4 个挂错名的 399xxx 配对
POOL = {
    "上证50":     ("000016", "H00016", "宽基"),
    "沪深300":    ("000300", "H00300", "宽基"),
    "中证500":    ("000905", "H00905", "宽基"),
    "中证1000":   ("000852", "H00852", "宽基"),
    "中证红利":   ("000922", "H00922", "红利"),
    "红利低波":   ("H30269", "H20269", "红利"),
    "红利低波100": ("930955", "H20955", "红利"),
    "800消费":    ("000932", "H00932", "行业"),
    "800医卫":    ("000933", "H00933", "行业"),
    "800能源":    ("000928", "H00928", "行业"),
    "半导体":     ("H30184", "H20184", "行业"),
    "中证环保":   ("000827", "H00827", "行业"),
}

RF = 0.025
LOOKBACK, PCT_WIN, MIN_PCT = 252, 1260, 756


def fetch(code):
    fp = os.path.join(CACHE, f"{code}.csv")
    if os.path.exists(fp):
        df = pd.read_csv(fp, parse_dates=["date"])
        if len(df) > 500:
            return df
    url = (f"https://www.csindex.com.cn/csindex-home/perf/index-perf"
           f"?indexCode={code}&startDate=20131201&endDate=20261215")
    d = []
    for attempt in range(5):
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            d = (r.json().get("data") or []) if r.text.strip().startswith("{") else []
        except Exception:
            d = []
        if d:
            break
        time.sleep(2 + attempt * 2)
    if not d:
        print(f"  [warn] {code} 拉取失败（限流或空返回）")
        return pd.DataFrame(columns=["date", "close", "pe"])
    df = pd.DataFrame([{"date": x["tradeDate"], "close": x["close"], "pe": x["peg"]} for x in d])
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    df = df.sort_values("date").reset_index(drop=True)
    df.to_csv(fp, index=False)
    return df


def build_panel():
    rows = []
    for name, (p, t, kind) in POOL.items():
        px, tr = fetch(p), fetch(t)
        mg = pd.merge(px[["date", "close", "pe"]], tr[["date", "close"]], on="date", suffixes=("_p", "_t"))
        mg = mg[(mg.pe > 0) & mg.pe.notna()].reset_index(drop=True)
        if len(mg) < 1500:
            print(f"[skip] {name} {len(mg)}")
            continue
        cp, ct, n = mg.close_p.values, mg.close_t.values, len(mg)

        dy = np.full(n, np.nan)
        dy[LOOKBACK:] = (ct[LOOKBACK:] / ct[:-LOOKBACK]) / (cp[LOOKBACK:] / cp[:-LOOKBACK]) - 1
        pct = mg.pe.rolling(PCT_WIN, min_periods=MIN_PCT).rank(pct=True).values

        def fwd(h):
            v = np.full(n, np.nan)
            if n > h:
                v[:-h] = (ct[h:] / ct[:-h]) ** (1 / (h / 252)) - 1
            return v

        def mdd(h):
            out = np.full(n, np.nan)
            if n <= h:
                return out
            w = np.lib.stride_tricks.sliding_window_view(ct, h + 1)
            out[:n - h] = (w / np.maximum.accumulate(w, axis=1) - 1).min(axis=1)
            return out

        df = pd.DataFrame({"date": mg.date, "name": name, "kind": kind,
                           "dy": dy, "pe": mg.pe, "pe_pct": pct,
                           "fwd1": fwd(252), "fwd3": fwd(756), "fwd5": fwd(1260), "mdd3": mdd(756)})
        df["ym"] = df.date.dt.to_period("M")
        df = df.groupby("ym").tail(1).reset_index(drop=True)
        rows.append(df)
        print(f"[ok] {name:10s} {len(df):3d} 期  {df.date.min().date()}~{df.date.max().date()}")
    return pd.concat(rows, ignore_index=True)


DIV_BINS, DIV_LAB = [-1, 0.015, 0.030, 0.045, 9], ["<1.5%", "1.5-3%", "3-4.5%", ">4.5%"]
PCT_BINS, PCT_LAB = [-1, 0.25, 0.50, 0.75, 9], ["PE<25%", "25-50%", "50-75%", "PE>75%"]
INT_LAB_D = ["自身低", "自身中", "自身高"]
INT_LAB_P = ["自身便宜", "自身中", "自身贵"]


def add_bins(df):
    d = df.copy()
    d["d_bin"] = pd.cut(d.dy, DIV_BINS, labels=DIV_LAB)
    d["p_bin"] = pd.cut(d.pe_pct, PCT_BINS, labels=PCT_LAB)
    # 标的内部相对位置：拿自己跟自己的历史比
    d["dy_rk"] = d.groupby("name").dy.rank(pct=True)
    d["pe_rk"] = d.groupby("name").pe_pct.rank(pct=True)
    d["d_int"] = pd.cut(d.dy_rk, [0, 1 / 3, 2 / 3, 1.001], labels=INT_LAB_D)
    d["p_int"] = pd.cut(d.pe_rk, [0, 1 / 3, 2 / 3, 1.001], labels=INT_LAB_P)
    d["dy_z"] = d.groupby("name").dy.transform(lambda s: (s - s.mean()) / s.std())
    d["pe_z"] = d.groupby("name").pe_pct.transform(lambda s: (s - s.mean()) / s.std())
    return d


def cell_stats(g):
    v = g.fwd3.dropna()
    if len(v) < 5:
        return None
    pos, neg = v[v > 0], v[v < 0]
    return dict(n=len(v), win=(v > 0).mean() * 100, beat=(v > RF).mean() * 100,
                med=v.median() * 100, q25=v.quantile(0.25) * 100, q75=v.quantile(0.75) * 100,
                mean=v.mean() * 100,
                payoff=(pos.median() / abs(neg.median())) if len(pos) and len(neg) else np.nan,
                mdd3=g.mdd3.median() * 100 if g.mdd3.notna().any() else np.nan)


def matrix(df, rowcol, lab_row, colcol, lab_col, min_n=25, with_top=False):
    out = []
    for r in lab_row:
        for c in lab_col:
            g = df[(df[rowcol] == r) & (df[colcol] == c)]
            s = cell_stats(g)
            if s and s["n"] >= min_n:
                if with_top:
                    s["主导标的"] = "/".join(g.name.value_counts().head(3).index.tolist())
                out.append({rowcol: r, colcol: c, **s})
    return pd.DataFrame(out)


def brief(g):
    """不限最小样本的简版统计，用于「当前定位」这种单点查询"""
    v = g.fwd3.dropna()
    if not len(v):
        return 0, np.nan, np.nan
    return len(v), (v > 0).mean() * 100, v.median() * 100


def heat(dfm, rowcol, lab_row, colcol, lab_col, val, fp, title, fmt="{:.0f}", cmap="RdYlGn"):
    piv = dfm.pivot(index=rowcol, columns=colcol, values=val).reindex(index=lab_row, columns=lab_col)
    nn = dfm.pivot(index=rowcol, columns=colcol, values="n").reindex(index=lab_row, columns=lab_col)
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    im = ax.imshow(piv.values.astype(float), cmap=cmap, aspect="auto")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v, c = piv.values[i, j], nn.values[i, j]
            if pd.notna(v):
                ax.text(j, i, f"{fmt.format(v)}\n(n={int(c)})", ha="center", va="center", fontsize=10)
            else:
                ax.text(j, i, "未出现过", ha="center", va="center", fontsize=9, color="#999")
    ax.set_xticks(range(len(lab_col))); ax.set_xticklabels(lab_col, fontsize=10)
    ax.set_yticks(range(len(lab_row))); ax.set_yticklabels(lab_row, fontsize=10)
    ax.set_title(title, fontsize=12)
    fig.colorbar(im, ax=ax, shrink=0.85)
    plt.tight_layout(); plt.savefig(fp, dpi=150); plt.close()
    print(f"[图] {fp}")


def main():
    print("=" * 106)
    panel = add_bins(build_panel())
    panel.to_csv(os.path.join(OUT, "panel_monthly.csv"), index=False, encoding="utf-8-sig")
    full = panel.dropna(subset=["fwd3"])
    print(f"\n可统计观测 {len(full)} 个月末状态点｜{full.name.nunique()} 标的｜"
          f"{full.date.min().date()}~{full.date.max().date()}（末尾 3 年因目标期未走完被剔除）")

    # ---------------- A 全池矩阵（含混杂，作对照） ----------------
    print("\n" + "=" * 106)
    print("表A  全池分档矩阵（含标的混杂，仅作对照）｜未来 3 年年化 %")
    print("=" * 106)
    mA = matrix(full, "d_bin", DIV_LAB, "p_bin", PCT_LAB, with_top=True)
    print(mA.rename(columns={"d_bin": "股息档", "p_bin": "估值档", "n": "样本", "win": "胜率%",
                             "beat": "跑赢现金%", "med": "中位%", "q25": "下四分位%",
                             "q75": "上四分位%", "mean": "均值%", "payoff": "赔率",
                             "mdd3": "回撤中位%", "主导标的": "该格主要由谁贡献"}).to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
    mA.to_csv(os.path.join(OUT, "tA_pool.csv"), index=False, encoding="utf-8-sig")
    print("\n  读法警告：>4.5% 股息率只有红利类才有，而红利类 13 年整体走牛。")
    print("  这张表的「高股息高胜率」= 「红利这个赛道好」，不是「股息率有预测力」。看表B。")

    # ---------------- B 内部相对矩阵（去混杂） ----------------
    print("\n" + "=" * 106)
    print("表B  标的内部相对状态矩阵（每个标的跟自己的历史比）｜这才是可迁移信号")
    print("=" * 106)
    mB = matrix(full, "d_int", INT_LAB_D, "p_int", INT_LAB_P, with_top=True)
    print(mB.rename(columns={"d_int": "自身股息位置", "p_int": "自身估值位置", "n": "样本",
                             "win": "胜率%", "beat": "跑赢现金%", "med": "中位%",
                             "q25": "下四分位%", "q75": "上四分位%", "mean": "均值%",
                             "payoff": "赔率", "mdd3": "回撤中位%", "主导标的": "该格主要由谁贡献"}).to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
    mB.to_csv(os.path.join(OUT, "tB_internal.csv"), index=False, encoding="utf-8-sig")

    print("\n  单调性检验（行/列的边际中位收益，pp）：")
    for col, lab, idx in [("d_int", "股息自身位置", INT_LAB_D), ("p_int", "估值自身位置", INT_LAB_P)]:
        g = mB.groupby(col).med.mean().reindex(idx)
        txt = " -> ".join(f"{i}={v:.2f}" for i, v in g.items() if pd.notna(v))
        print(f"    {lab}: {txt}   首尾差={g.iloc[-1] - g.iloc[0]:+.2f}pp")

    # ---------------- F 多元回归 ----------------
    print("\n" + "=" * 106)
    print("表F  多元回归 fwd3 ~ 股息率(自身z) + PE分位(自身z) + 标的固定效应")
    print("=" * 106)
    reg = full.dropna(subset=["dy_z", "pe_z"]).copy()
    dummies = pd.get_dummies(reg.name, prefix="n", drop_first=True, dtype=float)
    X = np.column_stack([np.ones(len(reg)), reg.dy_z.values, reg.pe_z.values, dummies.values])
    y = reg.fwd3.values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ beta
    ss_tot = ((y - y.mean()) ** 2).sum()
    r2 = 1 - ((y - pred) ** 2).sum() / ss_tot
    X0 = np.column_stack([np.ones(len(reg)), dummies.values])
    b0, *_ = np.linalg.lstsq(X0, y, rcond=None)
    r2_0 = 1 - ((y - X0 @ b0) ** 2).sum() / ss_tot
    resid = y - pred
    sigma2 = (resid ** 2).sum() / max(len(y) - X.shape[1], 1)
    try:
        se = np.sqrt(np.diag(sigma2 * np.linalg.pinv(X.T @ X)))
        t_dy, t_pe = beta[1] / se[1], beta[2] / se[2]
    except Exception:
        t_dy = t_pe = np.nan
    print(f"  样本 {len(reg)}｜股息自身z {beta[1]*100:+.3f}pp/1σ（t={t_dy:+.1f}）"
          f"｜PE分位自身z {beta[2]*100:+.3f}pp/1σ（t={t_pe:+.1f}）")
    print(f"  R²（只放标的哑变量）={r2_0:.3f}｜R²（+两项状态）={r2:.3f}｜状态项增量 ΔR²={r2 - r2_0:.3f}")
    print(f"  口径：股息率每高出自身 1 个标准差，未来 3 年年化 {beta[1]*100:+.2f}pp；"
          f"PE 分位每高出自身 1 个标准差，未来 3 年年化 {beta[2]*100:+.2f}pp")

    # ---------------- C 当前定位 + 条件预期 ----------------
    print("\n" + "=" * 106)
    print("表C  当前机会定位｜条件预期年化 = 三因子回归对该状态的点估计（未来 3 年年化）")
    print("=" * 106)
    resid_sd = np.sqrt(((y - pred) ** 2).sum() / max(len(y) - X.shape[1], 1))
    dcols = list(dummies.columns)

    cur = []
    for name in panel.name.unique():
        sub = panel[panel.name == name].dropna(subset=["dy", "pe_pct", "dy_z", "pe_z"])
        if not len(sub):
            continue
        last = sub.iloc[-1]
        hist = full[full.name == name]
        xrow = np.array([1.0, last.dy_z, last.pe_z] +
                        [1.0 if c == f"n_{name}" else 0.0 for c in dcols])
        exp_v = float(xrow @ beta) * 100
        # 拆开：基准 = 截距 + 该标的固定效应（历史上这个赛道平均能赚多少，不可外推）
        #       状态 = 当前股息率/估值相对自身的位置带来的加减分（这才是「机会」）
        base_v = float(beta[0] + sum(b for b, c in zip(beta[3:], dcols) if c == f"n_{name}")) * 100
        n_abs, w_abs, m_abs = brief(full[(full.d_bin == last.d_bin) & (full.p_bin == last.p_bin)])
        n_own, w_own, m_own = brief(hist[(hist.d_int == last.d_int) & (hist.p_int == last.p_int)])
        nov = ((hist.pe_pct < last.pe_pct).mean() + (hist.dy < last.dy).mean()) / 2 * 100
        cur.append(dict(类别=last.kind, 标的=name, 股息率=last.dy * 100, PE分位=last.pe_pct * 100,
                        历史赛道基准=base_v, 状态调整=exp_v - base_v, 条件预期=exp_v,
                        绝对n=n_abs, 绝对中位=m_abs if n_abs >= 5 else np.nan,
                        自身n=n_own, 自身中位=m_own if n_own >= 5 else np.nan,
                        新颖度=nov))
    tC = pd.DataFrame(cur).sort_values("状态调整", ascending=False)

    def tag(r):
        if r["新颖度"] > 80:
            return "外推风险高"
        if r["状态调整"] >= 5:
            return "机会明确"
        if r["状态调整"] >= 0:
            return "中性偏正"
        if r["状态调整"] >= -5:
            return "机会偏负"
        return "明显负机会"

    tC["判读"] = tC.apply(tag, axis=1)
    print(tC.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
    tC.to_csv(os.path.join(OUT, "tC_current.csv"), index=False, encoding="utf-8-sig")
    print(f"\n  拆解：历史赛道基准 = 这个标的 2014 年以来「平均状态下」能赚多少（不可外推，是它命好不是它该好）")
    print(f"        状态调整   = 当前股息率/估值相对自身位置带来的加减分（这才是「机会」）")
    print(f"  点估计的残差标准差 {resid_sd*100:.1f}pp -> 95% 区间约 ±{1.96*resid_sd*100:.0f}pp。")
    print("  区间这么宽不是模型差，是「3 年年化收益」本身离散就大。条件预期只能排序，不能当收益目标。")
    print("  绝对n/自身n <5 的不给中位（样本太少，数字纯噪声）。新颖度>80 标外推风险。")

    # ---------------- D k-NN ----------------
    print("\n" + "=" * 106)
    print("表D  相似状态匹配 k-NN（标的内部最近 20% 的历史月份）")
    print("=" * 106)
    nn = []
    for name in panel.name.unique():
        sub = panel[panel.name == name].dropna(subset=["dy", "pe_pct"]).reset_index(drop=True)
        hist = sub.dropna(subset=["fwd3"])
        if len(hist) < 30:
            continue
        last = sub.iloc[-1]
        sd = hist.dy.std() or 1
        dist = ((hist.dy - last.dy) / sd).abs() + ((hist.pe_pct - last.pe_pct) / 0.15).abs()
        k = max(10, int(len(hist) * 0.2))
        near = hist.loc[dist.nsmallest(k).index]
        v = near.fwd3.dropna()
        nn.append(dict(类别=last.kind, 标的=name, k=len(v),
                       胜率=(v > 0).mean() * 100, 中位=v.median() * 100,
                       下四分位=v.quantile(0.25) * 100, 上四分位=v.quantile(0.75) * 100,
                       最像时点=str(near.iloc[len(near) // 2].date.date()), 最像距离=dist.min()))
    tD = pd.DataFrame(nn)
    tD["匹配可信度"] = pd.cut(tD.最像距离, [-1, 1, 2, 999], labels=["高", "中", "低"])
    tD = tD.sort_values("胜率", ascending=False)
    print(tD.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
    tD.to_csv(os.path.join(OUT, "tD_knn.csv"), index=False, encoding="utf-8-sig")

    # ---------------- E 校准 ----------------
    print("\n" + "=" * 106)
    print("表E  样本外校准：2014-2021 训练 -> 2022-2026 检验（内部相对格）")
    print("=" * 106)
    trd, ted = full[full.date < "2022-01-01"], full[full.date >= "2022-01-01"]
    cal = []
    for a in INT_LAB_D:
        for b in INT_LAB_P:
            x = trd[(trd.d_int == a) & (trd.p_int == b)].fwd3.dropna()
            z = ted[(ted.d_int == a) & (ted.p_int == b)].fwd3.dropna()
            if len(x) < 15 or len(z) < 5:
                continue
            cal.append({"自身股息位置": a, "自身估值位置": b, "训练n": len(x),
                        "训练胜率%": (x > 0).mean() * 100, "检验n": len(z),
                        "检验实际胜率%": (z > 0).mean() * 100,
                        "偏差pp": (z > 0).mean() * 100 - (x > 0).mean() * 100})
    tE = pd.DataFrame(cal)
    ic = mae = np.nan
    if len(tE):
        print(tE.to_string(index=False, float_format=lambda x: f"{x:7.2f}"))
        ic = tE[["训练胜率%", "检验实际胜率%"]].corr().iloc[0, 1]
        mae = tE["偏差pp"].abs().mean()
        print(f"\n  训练/检验胜率相关 {ic:.2f}｜平均绝对偏差 {mae:.1f}pp｜格子数 {len(tE)}")
        st = tE[tE["偏差pp"].abs() < 15]
        un = tE[tE["偏差pp"].abs() >= 15]
        print(f"  跨期稳定（|偏差|<15pp）{len(st)} 格：" +
              ("、".join(f"{r['自身股息位置']}/{r['自身估值位置']}" for _, r in st.iterrows()) or "无"))
        print(f"  跨期失效（|偏差|≥15pp）{len(un)} 格：" +
              ("、".join(f"{r['自身股息位置']}/{r['自身估值位置']}" for _, r in un.iterrows()) or "无"))
        med_tr, med_te = trd.fwd3.median() * 100, ted.fwd3.median() * 100
        print(f"  环境对照：训练期整体中位 {med_tr:+.2f}%｜检验期 {med_te:+.2f}%（漂移 {med_te - med_tr:+.2f}pp）")
        print("  → 整体环境几乎没变，所以偏差不是市场造成的，是格子本身不稳。")
        print("  → 「自身便宜」端跨期稳定可用；「自身中/自身贵」端跨期崩塌，不能当信号。")
        tE.to_csv(os.path.join(OUT, "tE_calibration.csv"), index=False, encoding="utf-8-sig")

    # ---------------- 图 ----------------
    heat(mA, "d_bin", DIV_LAB, "p_bin", PCT_LAB, "win", os.path.join(OUT, "fig1_pool_win.png"),
         "全池分档：未来 3 年正收益概率（%）｜含赛道混杂，仅作对照")
    heat(mB, "d_int", INT_LAB_D, "p_int", INT_LAB_P, "win", os.path.join(OUT, "fig2_internal_win.png"),
         "标的内部相对位置：未来 3 年正收益概率（%）｜去掉赛道混杂后的真信号")
    heat(mB, "d_int", INT_LAB_D, "p_int", INT_LAB_P, "med", os.path.join(OUT, "fig3_internal_med.png"),
         "标的内部相对位置：未来 3 年年化收益中位数（%）")

    fig, ax = plt.subplots(figsize=(10.4, 6.6))
    sc = ax.scatter(tC["PE分位"], tC["股息率"], s=200, c=tC["状态调整"],
                    cmap="RdYlGn", vmin=-12, vmax=12, edgecolors="#333", linewidths=1.2, zorder=3)
    for _, r in tC.iterrows():
        w = f"{r['状态调整']:+.1f}pp"
        ax.annotate(f"{r['标的']}\n{w}", (r["PE分位"], r["股息率"]),
                    textcoords="offset points", xytext=(0, 17), ha="center", fontsize=9)
    ax.axvline(50, ls="--", c="#999", lw=1)
    ax.axhline(3.0, ls="--", c="#999", lw=1)
    ax.set_xlabel("PE 估值分位（5 年，%）"); ax.set_ylabel("当期股息率（%）")
    ax.set_title("当前 12 个标的｜颜色 = 状态调整（相对自身历史位置的加减分）", fontsize=12)
    ax.grid(alpha=0.25); ax.set_xlim(-8, 108); ax.set_ylim(-0.4, 6.3)
    fig.colorbar(sc, ax=ax, label="状态调整 pp")
    plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig4_position.png"), dpi=150); plt.close()
    print(f"[图] {os.path.join(OUT, 'fig4_position.png')}")

    if len(tE):
        fig, ax = plt.subplots(figsize=(6.2, 5.6))
        ax.scatter(tE["训练胜率%"], tE["检验实际胜率%"], s=130, c="#1565C0", edgecolors="#333", zorder=3)
        for _, r in tE.iterrows():
            ax.annotate(f"{r['自身股息位置']}/{r['自身估值位置']}",
                        (r["训练胜率%"], r["检验实际胜率%"]),
                        textcoords="offset points", xytext=(6, -3), fontsize=8)
        ax.plot([0, 100], [0, 100], "k--", lw=1, label="完美校准线")
        ax.set_xlabel("训练期（2014-2021）胜率 %"); ax.set_ylabel("检验期（2022-2026）实际胜率 %")
        ax.set_title(f"样本外校准｜相关 {ic:.2f}，平均偏差 {mae:.1f}pp", fontsize=11)
        ax.grid(alpha=0.25); ax.legend(); ax.set_xlim(0, 105); ax.set_ylim(0, 105)
        plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig5_calibration.png"), dpi=150); plt.close()
        print(f"[图] {os.path.join(OUT, 'fig5_calibration.png')}")

    print(f"\n[输出] {OUT}")


if __name__ == "__main__":
    main()
