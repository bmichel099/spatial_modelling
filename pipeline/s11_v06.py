"""Step 11 – methodology v0.6: one global model at H3 resolution 9 with worldwide drivers only.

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
Outputs: data/out/v06_cells.parquet, data/out/v06_summary.json
"""
import os, json, numpy as np, pandas as pd, lightgbm as lgb, h3, shap
from config import OUT

WORLD = ["log_cma_car", "log_fma_car", "t_centre_car", "d_centre_km", "d_rail_m", "d_metro_m", "d_tram_m", "stops_800",
         "nach_4800", "integ_800", "node_density_800", "d_water_km", "d_park_km", "d_motorway_km",
         "main_road_800", "d_main_road_m"]   # v0.8: main roads (s15_main_roads.py)
LABEL = {"log_cma_car": "jobs reachable by car", "log_fma_car": "residents reachable by car", "t_centre_car": "car time to centre",
         "d_centre_km": "distance to centre", "d_rail_m": "distance to train station", "d_metro_m": "distance to metro",
         "d_tram_m": "distance to tram stop", "stops_800": "stops within 800 m", "nach_4800": "city-scale street choice",
         "integ_800": "local street integration", "node_density_800": "junction density", "d_water_km": "distance to water",
         "d_park_km": "distance to park", "d_motorway_km": "distance to motorway",
         "main_road_800": "main roads within 800 m", "d_main_road_m": "distance to main road"}
KW = dict(learning_rate=0.03, n_estimators=400, num_leaves=15, min_child_samples=50, subsample=0.7, subsample_freq=1,
          colsample_bytree=0.6, reg_lambda=5.0, verbose=-1, n_jobs=int(os.environ.get("N_JOBS", 4)))

from config import DATA
# ground truth kinds: official (3D BAG + BAG), satellite (Google Open Buildings), footprint (Overture footprints with
# OpenStreetMap floors/heights, else GHSL heights). Satellite and footprint cities are treated the same way.
SETS = {"nl": (DATA / "out", "official"), "kl": (DATA / "out_kl", "satellite"),
        "dxb": (DATA / "out_dxb", "satellite"), "ruh": (DATA / "out_ruh", "satellite"),
        "ldn": (DATA / "out_ldn", "satellite"),   # London, Sydney, Tokyo, New York, Prague: footprint truth (Overture + OSM heights)
        "syd": (DATA / "out_syd", "satellite"), "tyo": (DATA / "out_tyo", "satellite"),
        "nyc": (DATA / "out_nyc", "satellite"), "prg": (DATA / "out_prg", "satellite")}
SETS = {k: v for k, v in SETS.items() if k not in os.environ.get("SKIP_SETS", "").split(",")}   # for trial runs
USE_COLS = ["gfa_known", "gfa_res", "gfa_office", "gfa_industrial", "gfa_hotel", "gfa_other"]
def res9(out, truth_kind):
    t = pd.read_parquet(out / "model_table.parquet")
    truth = pd.read_parquet(out / "hex_truth.parquet")
    for k in USE_COLS: truth[k] = truth[k] if k in truth else 0.0
    n = pd.read_parquet(out / "network_hex.parquet")
    n["stops_800"] = sum(n.get(f"cc_{m}_800_nw", 0) for m in ("rail", "metro", "tram", "bus"))
    t = t.merge(pd.read_parquet(out / "main_roads_hex.parquet"), on="h3", how="left")
    t = t.merge(truth[["h3", "foot"] + USE_COLS], on="h3", how="left").merge(n[["h3", "stops_800"]], on="h3", how="left")
    t["r9"] = [h3.cell_to_parent(c, 9) for c in t.h3]
    t["hw"] = t.height.fillna(0) * t.foot
    t["wa"] = t.water_share * t.cell_area_m2; t["pa"] = t.parks_share * t.cell_area_m2
    t["ghsl_gfa"] = t.ghsl_fsi.fillna(0) * t.cell_area_m2
    t["x9"] = t.x * t.cell_area_m2; t["y9"] = t.y * t.cell_area_m2
    sums = ["gfa", "foot", "cell_area_m2", "hw", "wa", "pa", "ghsl_gfa", "x9", "y9"] + USE_COLS
    c = t.groupby("r9").agg(city=("city", lambda s: s.mode()[0]), n=("h3", "size"), **{k: (k, "sum") for k in sums},
                            **{f: (f, "mean") for f in WORLD}).reset_index()
    c["truth"] = truth_kind
    return c
c = pd.concat([res9(o, k) for o, k in SETS.values() if (o / "model_table.parquet").exists() and (o / "network_hex.parquet").exists()], ignore_index=True)
A = c.cell_area_m2
c["fsi"] = c.gfa / A; c["gsi"] = (c.foot / A).clip(upper=1); c["storeys"] = np.where(c.foot > 0, c.gfa / c.foot, np.nan)
c["height"] = np.where(c.foot > 0, c.hw / c.foot, np.nan); c["water"] = c.wa / A; c["parks"] = c.pa / A
c["ghsl_fsi"] = c.ghsl_gfa / A; c["x"] = c.x9 / A; c["y"] = c.y9 / A
c["block"] = c.city + "_" + (c.x // 2000).astype(int).astype(str) + "_" + (c.y // 2000).astype(int).astype(str)
sh = {u: np.where(c.gfa_known > 0, c[f"gfa_{u}"] / c.gfa_known, 0) for u in ("res", "office", "industrial", "other", "hotel")}
c["use"] = np.select([sh["res"] >= .75, sh["office"] >= .75, sh["industrial"] >= .75, (sh["other"] + sh["hotel"]) >= .75],
                     ["residential", "office", "industrial", "other"], "mixed")
c.loc[c.gfa_known <= 0, "use"] = "none"
c.loc[c.truth == "satellite", "use"] = "unknown"
c["built"] = (c.gsi > .05) & (c.water < .5) & (c.parks < .5) & (c.n >= 3)
c["mask"] = np.select([c.water >= .5, c.parks >= .5, c.gsi <= .05], ["water", "park", "little or no building"], "")
# city-scale drivers relative to their own city (v0.6.1): absolute values mostly tell cities/countries apart
# (all Kuala Lumpur sites fell outside the Dutch range); relative values describe position within the city
radius = c.groupby("city").cell_area_m2.sum().pipe(lambda a: np.sqrt(a / np.pi) / 1000)
b = c[c.built].reset_index(drop=True); b["y_"] = np.log(b.fsi)
med = b.groupby("city")[["log_cma_car", "log_fma_car", "t_centre_car"]].transform("median")
b["rel_cma_car"] = b.log_cma_car - med.log_cma_car; b["rel_fma_car"] = b.log_fma_car - med.log_fma_car
b["rel_t_centre_car"] = b.t_centre_car / med.t_centre_car; b["rel_d_centre"] = b.d_centre_km / b.city.map(radius)
# station distances matter at walking / short-ride scale; beyond 5 km = 'no station of this type nearby'. Without the cap,
# a city with no trams (Kuala Lumpur, Utrecht after its light rail is counted as metro) is identified by its tram distance.
for k in ("d_rail_m", "d_metro_m", "d_tram_m"): b[k] = b[k].clip(upper=5000)
# v0.7: neighbourhood context = mean log FSI of built sites 2–4 rings away (≈0.6–1.4 km), the site and its immediate
# neighbours excluded. For a new edge-of-city neighbourhood this is the known density of the existing surroundings.
# It raised R² most of all candidates and made the model transfer between countries (docs/accuracy_review_v1.md).
_ly = dict(zip(b.r9, b.y_))
def _ring_mean(cell):
    v = [_ly[x] for k in (2, 3, 4) for x in h3.grid_ring(cell, k) if x in _ly]
    return float(np.mean(v)) if v else np.nan
b["ctx_logfsi"] = [_ring_mean(x) for x in b.r9]
WORLD = WORLD + ["ctx_logfsi"]
LABEL["ctx_logfsi"] = "density of surrounding area"
WORLD = [f for f in WORLD if f not in ("log_cma_car", "log_fma_car", "t_centre_car", "d_centre_km")] + ["rel_cma_car", "rel_fma_car", "rel_t_centre_car", "rel_d_centre"]
LABEL.update({"rel_cma_car": "jobs reachable by car", "rel_fma_car": "residents reachable by car",
              "rel_t_centre_car": "car time to centre", "rel_d_centre": "distance to centre"})
print("res-9 cells", len(c), "built", len(b), b.groupby("city").size().to_dict(), flush=True)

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
out.to_parquet(OUT / "v06_cells.parquet", index=False)
summ = {"cells": int(len(c)), "built_cells": int(len(b)), "band_coverage": coverage, "level": level, "validation": val, "applicability": aoa, "site_accuracy": site_acc,
        "importance": {LABEL[k]: float(v / imp.sum()) for k, v in imp.items()}, "importance_by_city": imp_city,
        "per_city": {k: {"built_cells": int(len(g)), "median_fsi": float(g.fsi.median()), "median_typical": float(g.typical.median()),
                         "share_below": float((g.gap == "below").mean()), "share_above": float((g.gap == "above").mean()),
                         "gfa_mm2": float(g.gfa.sum() / 1e6), "truth": g.truth.iloc[0]} for k, g in b.groupby("city")}}
json.dump(summ, open(OUT / "v06_summary.json", "w"), indent=1)
print(imp.div(imp.sum()).round(3).to_string())
