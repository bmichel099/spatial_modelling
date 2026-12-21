"""Can worldwide drivers tell which 70 ha sites are denser than their surroundings (i.e. centres)? Review of v0.8.

Sites = H3 res-8 cells with >= 5 built res-9 hexagons. Surroundings = built hexagons outside the site within ~1.4 km.
Uplift = log(site FSI) - log(density of surroundings), city average removed.
a) v0.8 model on an empty site: sites sorted by the uplift it predicts, against the uplift that exists;
b) pairs of sites in one city with similar surroundings (within 10%): how often is the denser one picked?
c) a model aimed at the uplift itself, with the site's drivers and their difference from the surroundings;
d) the same for "centres" (>= 1.5x / 2x the surroundings) as a yes/no question (AUC: 0.5 = chance, 1 = perfect).
Folds: 36 km2 blocks (H3 res 6), and leave-one-city-out."""
import sys, json, warnings, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
from sklearn.metrics import roc_auc_score, average_precision_score
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
CTX = "ctx_logfsi"; NOCTX = [f for f in WORLD if f != CTX]
b["r8"] = [h3.cell_to_parent(x, 8) for x in b.r9]; b["r6"] = [h3.cell_to_parent(x, 6) for x in b.r9]
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
rng = np.random.default_rng(0); fm = {k: i % 5 for i, k in enumerate(rng.permutation(b.r6.unique()))}; fold = b.r6.map(fm).to_numpy()
X9 = b.set_index("r9")[NOCTX]; rows, idx = [], []
for s, g in b.groupby("r8"):
    if len(g) < 5: continue
    own = set(h3.cell_to_children(s, 9)); near = set()
    for x in g.r9: near.update(h3.grid_disk(x, 4))
    nb = [x for x in near - own if x in _ly]
    if len(nb) < 5: continue
    idx.append(nb); rows.append({"r8": s, "city": g.city.iloc[0], "fsi": g.gfa.sum() / g.cell_area_m2.sum(), "ctx": np.mean([_ly[x] for x in nb]), "d": g.rel_d_centre.mean(), "fold": fm[g.r6.iloc[0]]})
s = pd.DataFrame(rows); own_ = b[b.r8.isin(s.r8)].groupby("r8")[NOCTX].mean().loc[s.r8].reset_index(drop=True)
pos = {x: i for i, x in enumerate(X9.index)}; A9 = X9.to_numpy(float)
nbm = pd.DataFrame([np.nanmean(A9[[pos[x] for x in nb]], axis=0) for nb in idx], columns=NOCTX)
S = pd.concat([s, own_, (own_ - nbm).add_prefix("rel_nb_")], axis=1); S["ly"] = np.log(S.fsi)
dm = lambda v: v - v.groupby(S.city).transform("mean")
S["up"] = dm(S.ly - S.ctx)
# (a) v0.8 on an empty site
b["ctx8"] = b.r8.map(dict(zip(S.r8, S.ctx))); p = np.zeros(len(b))
for k in range(5):
    tr = fold != k; m = lgb.LGBMRegressor(**KW).fit(b.loc[tr, WORLD], b.y_[tr]); X = b.loc[~tr, WORLD].copy(); X[CTX] = b.ctx8[~tr].to_numpy(); p[~tr] = m.predict(X)
S["v08"] = dm(np.log(b.assign(q=np.exp(p) * b.cell_area_m2).groupby("r8").q.sum() / b.groupby("r8").cell_area_m2.sum()).loc[S.r8].reset_index(drop=True) - S.ctx)
FE = NOCTX + ["ctx"] + ["rel_nb_" + c_ for c_ in NOCTX]; KS_ = {**KW, "min_child_samples": 30}
def cv(y, cls, groups, feats=FE):
    q = np.zeros(len(S))
    for k in np.unique(groups):
        tr = groups != k; m = (lgb.LGBMClassifier if cls else lgb.LGBMRegressor)(**KS_).fit(S.loc[tr, feats], y[tr]); q[~tr] = m.predict_proba(S.loc[~tr, feats])[:, 1] if cls else m.predict(S.loc[~tr, feats])
    return q
fo, ci = S.fold.to_numpy(), S.city.to_numpy()
S["new"] = dm(pd.Series(cv(S.up, False, fo))); S["new_unseen"] = dm(pd.Series(cv(S.up, False, ci)))
# plain regression-to-the-mean benchmark: uplift predicted from the surroundings' density alone
S["ctx_only"] = dm(pd.Series(cv(S.up, False, fo, ["ctx"])))
print("sites", len(S), S.city.value_counts().to_dict())
out = {"n": len(S)}
def pairs(col, n=200000):
    r_ = np.random.default_rng(1); ok = tot = big = bt = 0
    for c_, g in S.groupby("city"):
        i, j = r_.integers(0, len(g), (2, n // 12)); v = g[["ctx", "ly", col]].to_numpy(); tq = v[:, 2] + v[:, 0]
        m = (np.abs(v[i, 0] - v[j, 0]) < .1) & (i != j); dy, dq = (v[i, 1] - v[j, 1])[m], (tq[i] - tq[j])[m]
        ok += (np.sign(dy) == np.sign(dq)).sum(); tot += m.sum(); w = np.abs(dy) > np.log(1.5); big += (np.sign(dy) == np.sign(dq))[w].sum(); bt += w.sum()
    return round(ok / tot, 3), round(big / bt, 3)
for col, lab in (("ctx_only", "surroundings only"), ("v08", "v0.8 model"), ("new", "uplift model"), ("new_unseen", "uplift model, unseen city")):
    qn = S.groupby("city")[col].transform(lambda v: pd.qcut(v, 10, labels=False, duplicates="drop"))
    tab = S.groupby(qn).agg(pred=(col, "median"), act=("up", "median")); tab = (np.exp(tab) - 1).round(2)
    pr = pairs(col); out[lab] = {"r2_uplift": round(r2(S.up, S[col]), 3), "pairs": pr, "deciles_actual": tab.act.tolist(), "deciles_pred": tab.pred.tolist()}
    print(f"{lab:28s} R2 of uplift {r2(S.up, S[col]):.3f} | right order, similar surroundings: all pairs {pr[0]:.0%}, pairs >1.5x apart {pr[1]:.0%}"); print("   predicted uplift by tenth", tab.pred.tolist()); print("   actual uplift by tenth   ", tab.act.tolist())
ratio = np.exp(S.ly - S.ctx)
for th in (1.5, 2.0):
    y = (ratio >= th).astype(int); a = cv(y, True, fo); u = cv(y, True, ci); base = np.exp(S.v08)
    outer = S.d > S.groupby("city").d.transform("median")
    wc = lambda q, m=slice(None): np.mean([roc_auc_score(y[i], q[i]) for i in ((S.city == c_) & (True if isinstance(m, slice) else m) for c_ in S.city.unique()) if y[i].nunique() > 1 and y[i].sum() >= 5])
    top = pd.Series(a).groupby(S.city).rank(pct=True) > .9
    print(f"centre >= {th}x surroundings: {y.mean():.1%} of sites | AUC v0.8 {wc(base):.2f}, centre model {wc(pd.Series(a)):.2f}, unseen city {wc(pd.Series(u)):.2f}, outer half {wc(pd.Series(a), outer):.2f} | share of centres in top 10% of sites {y[top].sum()/y.sum():.0%}, hit rate there {y[top].mean():.0%}")
    out[f"centre_{th}"] = {"share": round(float(y.mean()), 3), "auc_v08": round(wc(base), 3), "auc": round(wc(pd.Series(a)), 3), "auc_unseen": round(wc(pd.Series(u)), 3), "auc_outer": round(wc(pd.Series(a), outer), 3), "recall_top10": round(float(y[top].sum() / y.sum()), 3), "hit_top10": round(float(y[top].mean()), 3)}
m = lgb.LGBMClassifier(**KS_).fit(S[FE], (ratio >= 1.5).astype(int)); imp = pd.Series(m.booster_.feature_importance("gain"), FE); imp = (imp / imp.sum()).sort_values(ascending=False); print("what separates centres (share of gain)\n", imp.head(12).round(3).to_string())
out["centre_importance"] = imp.head(12).round(3).to_dict(); json.dump(out, open(OUT / "centre_uplift_test.json", "w"), indent=1)
