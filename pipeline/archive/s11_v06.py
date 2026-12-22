"""Step 11 – SUPERSEDED by s17_split_model.py (v0.9); kept to reproduce v0.6–v0.8.

Methodology v0.6: one global model at H3 resolution 9 with worldwide drivers only.

City sets: Dutch cities (data/out, official ground truth: 3D BAG + BAG) and Kuala Lumpur (data/out_kl, satellite
ground truth: Google Open Buildings 2.5D Temporal 2023). Kuala Lumpur is also used for a transfer test: the model
trained on the Dutch cities only, applied to Kuala Lumpur, plus a check of how many of its sites lie outside the
range of conditions seen in the Dutch data.

1. Aggregate ground truth (built at res 10) and the worldwide drivers (16 since v0.8, incl. neighbourhood context and main
   roads) to res-9 cells (≈9 ha).
2. Built cells: coverage > 5%, < 50% large water or park, at least 3 res-10 children inside the study area.
3. One LightGBM model (no city identifier); expected values out of fold (5 folds on 2 km blocks), so no cell is
   predicted by a model that saw its own area.
4. City level from satellite data, as for any city: GHSL FSI, bias-corrected with a log-log mapping learned in the
   other cities, sets each city's level.
5. Typical / achievable = 50th / 75th percentile of the out-of-fold errors added to the prediction; low = 25th.
6. Top three drivers per cell (SHAP, model fitted on all built cells), main land use (75% rule), city summaries,
   validation (seen-city and unseen-city R² at res 9; unseen = trained on the Dutch cities only, and since v0.8 also
   trained on all other cities).
Outputs: data/out/v08_cells.parquet, data/out/v08_summary.json
"""
import json, numpy as np, pandas as pd, lightgbm as lgb, h3, shap
from config import OUT, DATA
from features_r9 import *                    # c, b, WORLD, LABEL, KW, SETS (model table at resolution 9)
from features_r9 import _ly
# ---- out-of-fold predictions (spatial blocks) and city level from satellite data
rng = np.random.default_rng(0)
fold = b.block.map({k: i % 5 for i, k in enumerate(rng.permutation(b.block.unique()))}).to_numpy()
p = np.zeros(len(b))
for k in range(5):
    tr = fold != k; p[~tr] = lgb.LGBMRegressor(**KW).fit(b.loc[tr, WORLD], b.y_[tr]).predict(b.loc[~tr, WORLD])
level = {}
for city in sorted(b.city.unique()):
    i = (b.city == city).to_numpy()
    if b.truth[i].iloc[0] == "satellite":                   # actual density itself comes from satellite data here
        level[city] = float(np.mean(b.y_[i] - p[i])); continue
    o = (b.city != city) & (b.ghsl_fsi > .01) & (b.truth == "official")
    m = np.polyfit(np.log(b.ghsl_fsi[o]), b.y_[o], 1)                       # satellite -> official, learned elsewhere
    i = (b.city == city).to_numpy()
    level[city] = float(np.mean(np.polyval(m, np.log(b.ghsl_fsi[i].clip(lower=.01))) - p[i]))
b["pred"] = p + b.city.map(level).to_numpy()
r = b.y_ - b.pred; q25, q50, q75 = np.quantile(r, [.25, .5, .75])
b["low"], b["typical"], b["achievable"] = np.exp(b.pred + q25), np.exp(b.pred + q50), np.exp(b.pred + q75)
b["ratio"] = b.fsi / b.typical
b["gap"] = np.select([b.fsi < b.low, b.fsi > b.achievable], ["below", "above"], "as expected")
coverage = float(np.mean((b.fsi >= b.low) & (b.fsi <= b.achievable)))
site_acc = {}
_sm = float(np.exp(np.var(b.y_ - b.pred) / 2))
for res, lab in ((9, "10 ha"), (8, "70 ha"), (7, "5 km2")):
    g = b.assign(pg=np.exp(b.pred) * _sm * b.cell_area_m2, s=[h3.cell_to_parent(x, res) for x in b.r9]).groupby(["city", "s"])[["gfa", "pg", "cell_area_m2"]].sum()
    g = g[g.cell_area_m2 > 0.5 * h3.average_hexagon_area(res, unit="m^2")]
    for city, gg in g.groupby(level=0):
        e = np.abs(gg.pg / gg.gfa - 1)
        site_acc.setdefault(city, {})[lab] = {"median_abs_error": float(np.median(e)), "within_25pct": float(np.mean(e <= .25)), "n": int(len(gg))}

# ---- validation at res 9: seen city (block CV, above) and unseen city (leave-city-out + satellite level)
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
val = {}
for city in sorted(b.city.unique()):
    i = (b.city == city).to_numpy(); tr = b[~i & (b.truth == "official").to_numpy()]   # unseen: trained on official-data cities only
    m = lgb.LGBMRegressor(**KW).fit(tr[WORLD], tr.y_); pu = m.predict(b.loc[i, WORLD])
    o = tr.ghsl_fsi > .01; mm = np.polyfit(np.log(tr.ghsl_fsi[o]), tr.y_[o], 1)
    pu = pu + (np.mean(b.y_[i] - pu) if b.truth[i].iloc[0] == "satellite" else np.mean(np.polyval(mm, np.log(b.ghsl_fsi[i].clip(lower=.01))) - pu))
    # v0.8: unseen city with a model trained on all other cities – what a new city gets from the deployed model
    pa = lgb.LGBMRegressor(**KW).fit(b.loc[~i, WORLD], b.y_[~i]).predict(b.loc[i, WORLD])
    pa = pa + (np.mean(b.y_[i] - pa) if b.truth[i].iloc[0] == "satellite" else np.mean(np.polyval(mm, np.log(b.ghsl_fsi[i].clip(lower=.01))) - pa))
    val[city] = {"seen_city_R2": r2(b.y_[i].to_numpy(), b.pred[i].to_numpy()), "unseen_city_R2": r2(b.y_[i].to_numpy(), pu),
                 "unseen_all_others_R2": r2(b.y_[i].to_numpy(), pa),
                 "unseen_city_R2_shape_only": r2(b.y_[i].to_numpy() - b.y_[i].mean(), pu - pu.mean()),
                 "band_coverage": float(np.mean((b.fsi[i] >= b.low[i]) & (b.fsi[i] <= b.achievable[i]))),
                 "truth": b.truth[i].iloc[0]}
# area of applicability (simplified): sites whose drivers fall outside the 1st–99th percentile range of the cities
# the model is trained on (all cities with ground truth)
aoa = {}
ref = b
lo_, hi_ = ref[WORLD].quantile(.01), ref[WORLD].quantile(.99)
for city in sorted(b.city.unique()):
    g = b[b.city == city]; out_ = (g[WORLD] < lo_) | (g[WORLD] > hi_)
    aoa[city] = {"share_outside_any": float(out_.any(axis=1).mean()), "by_driver": {LABEL[k]: float(v) for k, v in out_.mean().items() if v > 0.05}}
b["outside_range"] = ((b[WORLD] < lo_) | (b[WORLD] > hi_)).sum(axis=1)
print(json.dumps(val, indent=1), "overall band coverage", round(coverage, 3), flush=True)

# ---- top drivers per cell (SHAP on a model fitted on all built cells)
full = lgb.LGBMRegressor(**KW).fit(b[WORLD], b.y_)
sv = shap.TreeExplainer(full).shap_values(b[WORLD])
order = np.argsort(-np.abs(sv), axis=1)[:, :3]
b["drivers"] = [json.dumps([[WORLD[j], round(float(sv[i, j]), 3)] for j in order[i]]) for i in range(len(b))]
imp = pd.Series(np.abs(sv).mean(0), index=WORLD).sort_values(ascending=False)
imp_city = {}
for city in sorted(b.city.unique()):
    v = pd.Series(np.abs(sv[(b.city == city).to_numpy()]).mean(0), index=WORLD); imp_city[city] = {LABEL[k]: float(x / v.sum()) for k, x in v.items()}

out = c.merge(b[["r9", "low", "typical", "achievable", "ratio", "gap", "drivers", "outside_range"]], on="r9", how="left")
out.to_parquet(OUT / "v08_cells.parquet", index=False)
summ = {"cells": int(len(c)), "built_cells": int(len(b)), "band_coverage": coverage, "level": level, "validation": val, "applicability": aoa, "site_accuracy": site_acc,
        "importance": {LABEL[k]: float(v / imp.sum()) for k, v in imp.items()}, "importance_by_city": imp_city,
        "per_city": {k: {"built_cells": int(len(g)), "median_fsi": float(g.fsi.median()), "median_typical": float(g.typical.median()),
                         "share_below": float((g.gap == "below").mean()), "share_above": float((g.gap == "above").mean()),
                         "gfa_mm2": float(g.gfa.sum() / 1e6), "truth": g.truth.iloc[0]} for k, g in b.groupby("city")}}
json.dump(summ, open(OUT / "v08_summary.json", "w"), indent=1)
print(imp.div(imp.sum()).round(3).to_string())
