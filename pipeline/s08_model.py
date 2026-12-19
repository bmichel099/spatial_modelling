"""Step 8 – models and validation (methodology v0.4, sections 4 and 8).

Target: log FSI of built hexagons (coverage > 5%, < 50% large water or park).
Models:
  baseline – OLS density gradient: log FSI on log distances (centre, rail, metro, tram, bus, water), city-scale
             integration, local choice and node density, with a city intercept and city-specific centre gradient
  main     – LightGBM, no city identifier: central estimate with transit distances constrained so that being
             further from a stop never raises expected density; 25th-75th percentile band from quantile models
City calibration: residual intercept + centre-gradient adjustment fitted on the city's own data.
Leave-city-out test: train on 3 cities, predict the 4th, calibrated with
  (a) nothing, (b) official data on half of its 2 km blocks (tested on the other half),
  (c) satellite data only (GHSL, bias-corrected with a mapping learned in the 3 training cities).
Outputs: data/out/validation.csv, data/out/importance.csv, data/out/results_hex.parquet
"""
import numpy as np, pandas as pd, lightgbm as lgb, h3
from config import OUT

t = pd.read_parquet(OUT / "model_table.parquet")
groups = pd.read_csv(OUT / "feature_groups.csv", index_col=0)["group"]
F = list(groups.index)
d = t[t.built].reset_index(drop=True)
d["y"] = np.log(d.fsi)
d["lc"] = np.log(d.d_centre_km + 0.2)
d["block"] = (d.x // 2000).astype(int).astype(str) + "_" + (d.y // 2000).astype(int).astype(str)
d["r8"] = [h3.cell_to_parent(c, 8) for c in d.h3]
CITIES = sorted(d.city.unique())
Q = (0.25, 0.5, 0.75)
MONO = [-1 if f in ("d_rail_m", "d_metro_m", "d_tram_m", "d_bus_m") else 0 for f in F]

def fit_gbm(X, y):
    """Central estimate: L2 model with monotone transit constraints. Band: offsets of unconstrained
    25th/75th percentile models from their own median (LightGBM cannot constrain quantile models)."""
    kw = dict(learning_rate=0.05, n_estimators=600, num_leaves=63, min_child_samples=40, subsample=0.8,
              subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=4)
    out = {"c": lgb.LGBMRegressor(objective="regression", monotone_constraints=MONO, **kw).fit(X, y)}
    for q in Q:
        out[q] = lgb.LGBMRegressor(objective="quantile", alpha=q, **kw).fit(X, y)
    return out

def pred_gbm(ms, X):
    c = ms["c"].predict(X); q = {k: ms[k].predict(X) for k in Q}
    lo = np.minimum(q[0.25] - q[0.5], 0); hi = np.maximum(q[0.75] - q[0.5], 0)
    return np.column_stack([c + lo, c, c + hi])

BASE = ["lc", "l_rail", "l_metro", "l_tram", "l_bus", "l_water", "integ_4800", "nach_800", "node_density_800"]
for m in ("rail", "metro", "tram", "bus"): d[f"l_{m}"] = np.log(d[f"d_{m}_m"] + 100)
d["l_water"] = np.log(d.d_water_km + 0.1)
d[BASE] = d[BASE].fillna(d[BASE].median())   # a few hexagons with no network measure (OLS needs complete rows)

def fit_ols(df):
    X = df[BASE].to_numpy(); mu, sd = X.mean(0), X.std(0)
    Z = (X - mu) / sd
    C = pd.get_dummies(df.city).to_numpy(float)
    CL = C * df.lc.to_numpy()[:, None]
    A = np.column_stack([Z, C, CL - CL.mean(0)])
    beta = np.linalg.lstsq(A, df.y.to_numpy(), rcond=None)[0]
    k = Z.shape[1]; n = C.shape[1]
    res = df.y.to_numpy() - A @ beta
    q25, q75 = np.quantile(res, [.25, .75])
    return dict(mu=mu, sd=sd, b=beta[:k], a0=beta[k:k + n].mean(), q=(q25, q75))

def pred_ols(m, df):
    p = m["a0"] + ((df[BASE].to_numpy() - m["mu"]) / m["sd"]) @ m["b"]
    return np.column_stack([p + m["q"][0], p, p + m["q"][1]])

def calibrate(p50, lc, y, mask):
    """Residual intercept + centre-gradient adjustment, fitted where mask is True (ridge on the slope)."""
    r = y[mask] - p50[mask]; x = lc[mask] - lc[mask].mean()
    a = r.mean(); b = (x @ (r - a)) / (x @ x + 0.05 * len(x))
    return a + b * (lc - lc[mask].mean())

def metrics(y, P, area, r8, name):
    err = np.exp(P[:, 1]) / np.exp(y) - 1
    # district (H3 res 8) FSI = summed GFA / summed built area; districts with >= 4 built hexagons
    df = pd.DataFrame({"g": np.exp(y) * area, "p": np.exp(P[:, 1]) * area, "a": area, "r8": r8}).groupby("r8").sum()
    df = df[df.a > 4 * 12600]
    fy, fp = np.log(df.g / df.a), np.log(df.p / df.a)
    return dict(variant=name, r2_log_hex=1 - np.sum((y - P[:, 1])**2) / np.sum((y - y.mean())**2),
                median_abs_pct_err_hex=np.median(np.abs(err)), band_25_75_coverage=np.mean((y >= P[:, 0]) & (y <= P[:, 2])),
                r2_log_district_fsi=1 - np.sum((fy - fp)**2) / np.sum((fy - fy.mean())**2),
                median_district_ratio=np.median(df.p / df.g))

rows = []
rng = np.random.default_rng(0)
for c in CITIES:
    tr, te = d[d.city != c], d[d.city == c].reset_index(drop=True)
    gbm = fit_gbm(tr[F], tr.y); Pg = pred_gbm(gbm, te[F])
    ols = fit_ols(tr); Po = pred_ols(ols, te)
    # satellite -> official mapping learned in the training cities (log-log)
    ok = tr.ghsl_fsi > 0.01
    sb = np.polyfit(np.log(tr.ghsl_fsi[ok]), tr.y[ok], 1)
    y_sat = np.polyval(sb, np.log(te.ghsl_fsi.clip(lower=0.01)))
    blocks = te.block.unique(); rng.shuffle(blocks); half = set(blocks[: len(blocks) // 2])
    calset = te.block.isin(half).to_numpy()
    y, lc, area, r8 = te.y.to_numpy(), te.lc.to_numpy(), te.cell_area_m2.to_numpy(), te.r8.to_numpy()
    for model, P in (("LightGBM", Pg), ("OLS baseline", Po)):
        for split in (calset, ~calset):                     # calibrate on one half, test on the other, then swap
            test = ~split
            rows.append({"city": c, "model": model, **metrics(y[test], P[test], area[test], r8[test], "a) no calibration")})
            adj = calibrate(P[:, 1], lc, y, split)
            rows.append({"city": c, "model": model, **metrics(y[test], (P + adj[:, None])[test], area[test], r8[test], "b) calibrated: official data, other half")})
            adj = calibrate(P[:, 1], lc, y_sat, np.ones(len(y), bool))
            rows.append({"city": c, "model": model, **metrics(y[test], (P + adj[:, None])[test], area[test], r8[test], "c) calibrated: satellite only")})
    print(c, "done", flush=True)

val = pd.DataFrame(rows).groupby(["model", "variant", "city"]).mean(numeric_only=True).reset_index()
val.to_csv(OUT / "validation.csv", index=False)
summ = val.groupby(["model", "variant"]).mean(numeric_only=True).round(3)
print(summ.to_string())

# ---- final model on all cities: out-of-fold expected values (spatial blocks), city-calibrated
folds = {b: i % 5 for i, b in enumerate(rng.permutation(d.block.unique()))}
d["fold"] = d.block.map(folds)
P = np.zeros((len(d), 3))
for k in range(5):
    tr = d.fold != k
    P[~tr.to_numpy()] = pred_gbm(fit_gbm(d.loc[tr, F], d.y[tr]), d.loc[~tr, F])
for c in CITIES:
    i = (d.city == c).to_numpy()
    P[i] += calibrate(P[i, 1], d.lc.to_numpy()[i], d.y.to_numpy()[i], np.ones(i.sum(), bool))[:, None]
d[["exp_p25", "exp_p50", "exp_p75"]] = np.exp(P)
d["gap"] = np.select([d.y < P[:, 0], d.y > P[:, 2]], ["below", "above"], "within")
d.drop(columns=["fold"]).to_parquet(OUT / "results_hex.parquet", index=False)

# ---- driver importance (SHAP, median model on all data)
import shap
full = fit_gbm(d[F], d.y)
S = d[F].sample(8000, random_state=1)
sv = shap.TreeExplainer(full["c"]).shap_values(S)
imp = pd.DataFrame({"feature": F, "group": [groups[f] for f in F], "mean_abs_shap": np.abs(sv).mean(0)})
imp["share"] = imp.mean_abs_shap / imp.mean_abs_shap.sum()
imp = imp.sort_values("mean_abs_shap", ascending=False)
imp.to_csv(OUT / "importance.csv", index=False)
print(imp.round(3).to_string(index=False))
print(imp.groupby("group").share.sum().round(3))
pd.DataFrame(sv, columns=F, index=S.index).to_parquet(OUT / "shap_sample.parquet")
