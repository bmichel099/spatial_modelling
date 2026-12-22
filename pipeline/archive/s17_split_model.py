"""Step 17 – methodology v0.9: predicted GFA in two steps, for every city.

  predicted GFA = baseline from the surroundings  x  uplift from the site's own conditions

1. Baseline: density of the built hexagons 0.6-1.4 km away (own hexagon and its neighbours excluded), with one slope for
   all cities.
2. Uplift: LightGBM on what the baseline leaves unexplained, using public transport, streets, main roads, location and
   amenity density – each as its own value and as the difference from the surroundings.
   Amenity density = shops, food and drink, daily services, health, education and leisure per hectare (no offices or
   hotels) over the ~70 ha around the hexagon (s16_amenities.py), relative to the city average because map coverage differs by country.
   The model may not lower the prediction when amenities rise.
3. Level: each city's predicted total equals its observed total, so differences show where a city is denser or less dense
   than its conditions suggest.
Predictions are out of fold (5 folds on ~36 km2 areas, H3 res 6): no hexagon is predicted by a model that saw its area.
Accuracy for sites is measured as if the site were empty: surroundings are taken from outside the whole site.
Outputs: data/out/v09_cells.parquet, data/out/v09_summary.json
Run: python3 s17_split_model.py   (about 2 minutes, 4 cores)
"""
import json, warnings, numpy as np, pandas as pd, lightgbm as lgb, h3
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
from config import OUT
from features_r9 import b, c, WORLD, LABEL, KW, SETS
warnings.filterwarnings("ignore")
CTX = "ctx_logfsi"; SITE = [f for f in WORLD if f != CTX]
GROUP = {"Public transport": ["d_rail_m", "d_metro_m", "d_tram_m", "stops_800"], "Street layout": ["nach_4800", "integ_800", "node_density_800"],
         "Main roads": ["main_road_800", "d_main_road_m", "d_motorway_km"], "Amenities": ["amen"],
         "Location": ["rel_cma_car", "rel_fma_car", "rel_t_centre_car", "rel_d_centre", "d_water_km", "d_park_km"]}

# ---- amenity density over the ~70 ha around each hexagon (own + first ring), log, relative to the city average
am = pd.concat([pd.read_parquet(o / "amenities_r9.parquet") for o, _ in SETS.values()]).drop_duplicates("r9").set_index("r9")["all"].to_dict()
ha = np.array([h3.cell_area(x, "m^2") / 1e4 for x in b.r9])
b["am_own"] = [am.get(x, 0) for x in b.r9] / ha                                      # amenities per hectare, own hexagon
b["am_ha"] = [sum(am.get(y, 0) for y in h3.grid_disk(x, 1)) for x in b.r9] / (7 * ha)  # amenities per hectare, ~70 ha
city_am = b.groupby("city").am_own.transform("mean"); rel_am = lambda v: np.log(v / city_am + .05)
b["amen"] = rel_am(b.am_ha)
b = b.copy(); own_mean = lambda v: v.groupby(b.city).transform("mean")
b[CTX] = b[CTX].fillna(own_mean(b.y_))
for r_ in (8, 7, 6): b[f"r{r_}"] = [h3.cell_to_parent(x, r_) for x in b.r9]

# ---- drivers of the surroundings: hexagon view (rings 2-4) and empty-site views (outside the whole 70 ha / 5 km2 site)
FEAT = SITE + ["amen"]; pos = {x: i for i, x in enumerate(b.r9)}; A = b[SITE + ["am_own"]].to_numpy(float); Y = b.y_.to_numpy()
def surround(idx):
    m = np.array([np.nanmean(A[i], axis=0) if len(i) else np.full(A.shape[1], np.nan) for i in idx]); return m
def relative(m, tag):
    for j, f in enumerate(SITE): b[f"{tag}_{f}"] = b[f] - m[:, j]
    b[f"{tag}_amen"] = b.amen - rel_am(pd.Series(m[:, -1], index=b.index))
relative(surround([[pos[y] for q in (2, 3, 4) for y in h3.grid_ring(x, q) if y in pos] for x in b.r9]), "dif")
for r_ in (8, 7):
    ctx, idx = {}, {}
    for s, g in b.groupby(f"r{r_}").r9:
        near = set().union(*(h3.grid_disk(x, 4) for x in g)) - set(h3.cell_to_children(s, 9)); idx[s] = [pos[y] for y in near if y in pos]
        ctx[s] = Y[idx[s]].mean() if idx[s] else np.nan
    keys = list(idx); m = dict(zip(keys, surround([idx[k] for k in keys]))); relative(np.array([m[k] for k in b[f"r{r_}"]]), f"dif{r_}")
    b[f"ctx{r_}"] = b[f"r{r_}"].map(ctx).fillna(own_mean(b.y_))
COLS = FEAT + [CTX] + [f"dif_{f}" for f in FEAT]
MONO = [1 if f in ("amen", "dif_amen") else 0 for f in COLS]
def slope(tr):
    x, y = b.loc[tr, CTX], b.loc[tr, "y_"]; k = b.city[tr]; x, y = x - x.groupby(k).transform("mean"), y - y.groupby(k).transform("mean")
    return float((x * y).sum() / (x * x).sum())
def view(ix, r_):                          # inputs of the uplift model; r_ = 8 / 7: surroundings outside the whole site
    X = b.loc[ix, COLS].copy()
    if r_:
        for f in FEAT: X[f"dif_{f}"] = b.loc[ix, f"dif{r_}_{f}"]
        X[CTX] = b.loc[ix, f"ctx{r_}"]
    return X
def fit_predict(job):
    te, views, contrib, skip_amen, jobs = job; tr = ~te; be = slope(tr); y = b.y_ - be * b[CTX]; y = y - own_mean(y)
    cols = [f for f in COLS if not (skip_amen and f in ("amen", "dif_amen"))]
    m = lgb.LGBMRegressor(**{**KW, "n_jobs": jobs}, monotone_constraints=[MONO[COLS.index(f)] for f in cols]).fit(b.loc[tr, cols], y[tr]); out = {}
    for r_ in views:
        X = view(te, r_); out[r_] = (be * X[CTX].to_numpy(), m.predict(X[cols]))
    return be, out, (m.predict(b.loc[te, cols], pred_contrib=True) if contrib else None)
rng = np.random.default_rng(0); fold = b.r6.map({k: i % 5 for i, k in enumerate(rng.permutation(b.r6.unique()))}).to_numpy()
cities = sorted(b.city.unique()); code = b.city.to_numpy()
jobs = [(fold == k, (0, 8, 7), True, False, 1) for k in range(5)] + [(fold == k, (0, 8, 7), False, True, 1) for k in range(5)] + [(code == k, (0, 8), False, skip, 1) for skip in (False, True) for k in cities]
if __name__ == "__main__":
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: res = list(ex.map(fit_predict, jobs))
    def gather(js, rs, r_):
        base, up = np.zeros(len(b)), np.zeros(len(b))
        for (te, *_), (_, o, _) in zip(js, rs): base[te], up[te] = o[r_]
        return base, up
    A_ = b.cell_area_m2.to_numpy()
    def level(p):                         # predicted GFA/ha with each city's total equal to the observed total
        d = np.exp(p); g = pd.Series(d * A_).groupby(code).sum(); o = b.gfa.groupby(code).sum(); return d * pd.Series(code).map(o / g).to_numpy() * 1e4
    base, up = gather(jobs[:5], res[:5], 0); pred = level(base + up); b["obs_ha"], b["pred_ha"] = b.gfa / b.cell_area_m2 * 1e4, pred
    # split of the prediction: log contributions -> GFA/ha with logarithmic-mean weights, so that the parts add up exactly
    con = np.zeros((len(b), len(COLS) + 1))
    for (te, *_), (_, _, k) in zip(jobs[:5], res[:5]): con[te] = k
    lg = pd.DataFrame({g: con[:, [COLS.index(p + f) for f in fs_ for p in ("", "dif_")]].sum(axis=1) for g, fs_ in GROUP.items()}, index=b.index)
    U = lg.sum(axis=1).to_numpy(); start = pred / np.exp(U); w = np.where(np.abs(U) > 1e-9, (pred - start) / np.where(np.abs(U) > 1e-9, U, 1), pred)
    b["base_ha"] = start; parts = lg.mul(w, axis=0)
    assert np.allclose(b.base_ha + parts.sum(axis=1), b.pred_ha, rtol=1e-6)
    for g in GROUP: b["part_" + g] = parts[g]
    b["ratio"] = b.obs_ha / b.pred_ha

    # ---- accuracy
    def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
    def score(p, r_, unit):
        g = pd.DataFrame({"city": code, "s": b[unit].to_numpy(), "o": b.gfa.to_numpy(), "p": level(p) * A_ / 1e4, "a": A_, "n": 1, "c": b[f"ctx{r_}" if r_ else CTX].to_numpy()}).groupby(["city", "s"]).agg(o=("o", "sum"), p=("p", "sum"), a=("a", "sum"), n=("n", "sum"), c=("c", "mean")).reset_index()
        g = g[g.n >= {"r9": 1, "r8": 5, "r7": 25}[unit]]; e = (g.p / g.o - 1).abs(); o = {}
        for k, i in g.groupby("city").groups.items():
            q = g.loc[i]; o[k] = {"r2": r2(np.log(q.o / q.a), np.log(q.p / q.a)), "median_error": float(e[i].median()), "within_25pct": float((e[i] <= .25).mean()), "n": len(q)}
        lo = np.log(g.o / g.a); hi = lo - g.c > np.log(2); u, v = lo - g.c, np.log(g.p / g.a) - g.c; dm = lambda z: z - z.groupby(g.city).transform("mean")
        return {"mean": {k: float(np.mean([z[k] for z in o.values()])) for k in ("r2", "median_error", "within_25pct")}, "by_city": o, "uplift_r2": r2(dm(u), dm(v)),
                "obs_over_pred_10_90": np.quantile(g.o / g.p, [.1, .9]).round(2).tolist(), "centres_pred_over_obs": float((g.p / g.o)[hi].median()), "n": len(g)}
    acc = {}
    for tag, js, rs in (("model", jobs[:5], res[:5]), ("without amenities", jobs[5:10], res[5:10])):
        for r_, unit, lab in ((0, "r9", "9 ha"), (8, "r8", "70 ha"), (7, "r7", "5 km2")): acc.setdefault(tag, {})[lab] = score(sum(gather(js, rs, r_)), r_, unit)
    for r_, unit, lab in ((0, "r9", "9 ha"), (8, "r8", "70 ha"), (7, "r7", "5 km2")): acc.setdefault("surroundings only", {})[lab] = score(b[f"ctx{r_}" if r_ else CTX].to_numpy(), r_, unit)
    for r_, unit, lab in ((0, "r9", "9 ha"), (8, "r8", "70 ha")): 
        for tag, i in (("unseen city", 10), ("unseen city, without amenities", 10 + len(cities))):
            js, rs = jobs[i:i + len(cities)], res[i:i + len(cities)]; acc.setdefault(tag, {})[lab] = score(sum(gather(js, rs, r_)), r_, unit)
    for k, v in acc.items():
        for l, z in v.items(): print(f"{k:31s} {l:6s} R2 {z['mean']['r2']:.3f} error {z['mean']['median_error']:.3f} within25 {z['mean']['within_25pct']:.2f} uplift R2 {z['uplift_r2']:.3f} obs/pred 10-90% {z['obs_over_pred_10_90']} centres pred/obs {z['centres_pred_over_obs']:.2f} n={z['n']}")
    share = lg.abs().mean(); share = (share / share.sum()).round(3).to_dict(); print("slope", [round(x[0], 3) for x in res[:5]], "uplift shares", share)
    share_city = {k: (lambda s: (s / s.sum()).round(3).to_dict())(lg[code == k].abs().mean()) for k in cities}

    out = c.merge(b[["r9", "obs_ha", "pred_ha", "base_ha", "ratio", "am_ha", "am_own"] + ["part_" + g for g in GROUP]], on="r9", how="left"); out.to_parquet(OUT / "v09_cells.parquet", index=False)
    json.dump({"cells": len(c), "built_cells": len(b), "groups": list(GROUP), "accuracy": acc, "uplift_shares": share, "uplift_shares_by_city": share_city, "slope": float(np.mean([x[0] for x in res[:5]])),
               "per_city": {k: {"built_cells": len(g), "truth": g.truth.iloc[0], "median_obs_ha": float(g.obs_ha.median()), "gfa_mm2": float(g.gfa.sum() / 1e6), "amenities_ha": float(g.am_own.mean()),
                                "share_below": float((g.ratio < .8).mean()), "share_above": float((g.ratio > 1.25).mean())} for k, g in b.groupby("city")}}, open(OUT / "v09_summary.json", "w"), indent=1)
