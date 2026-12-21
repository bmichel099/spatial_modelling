"""Is the model useful for testing a masterplan site? (review of v0.8)

1. Benchmarks: the full model against simpler guesses (city average; same density as the surroundings; location, streets
   and transport without the surroundings).
2. Empty-site test: in s11 the surroundings of a hexagon (2-4 rings away) can include other hexagons of the same 70 ha or
   5 km2 site. A masterplan site is empty, so here the surroundings are measured outside the whole site only, and the
   model is trained without the site's ~36 km2 area (H3 res 6).
3. Where it fails: city edge, and places much denser than their surroundings (new centres).
4. Lever sizes: predicted change in density from a station, better streets or main roads, with and without surroundings.
Output: printed tables, data/out/site_use_test.json"""
import sys, json, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
CTX = "ctx_logfsi"; NOCTX = [f for f in WORLD if f != CTX]
b["r8"] = [h3.cell_to_parent(x, 8) for x in b.r9]; b["r7"] = [h3.cell_to_parent(x, 7) for x in b.r9]
b["r6"] = [h3.cell_to_parent(x, 6) for x in b.r9]
city_mean = b.groupby("city").y_.transform("mean").to_numpy()
b[CTX] = b[CTX].fillna(pd.Series(city_mean, index=b.index))
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
rng = np.random.default_rng(0)
def folds(col): return b[col].map({k: i % 5 for i, k in enumerate(rng.permutation(b[col].unique()))}).to_numpy()
F = {"2 km blocks (as s11)": folds("block"), "36 km2 blocks": folds("r6")}

def site_context(col, k=4):
    """mean log FSI of built hexagons outside the site and within k rings (~1.4 km) of its edge; one value per site"""
    out = {}
    for s, g in b.groupby(col).r9:
        own = set(h3.cell_to_children(s, 9)); near = set()
        for x in g: near.update(h3.grid_disk(x, k))
        v = [_ly[x] for x in near - own if x in _ly]
        out[s] = np.mean(v) if v else np.nan
    return b[col].map(out)
b["ctx8"], b["ctx7"] = site_context("r8"), site_context("r7")
print("sites with no built surroundings: 70 ha", round(b.ctx8.isna().mean(), 4), "5 km2", round(b.ctx7.isna().mean(), 4))
for k in ("ctx8", "ctx7"): b[k] = b[k].fillna(pd.Series(city_mean, index=b.index))

def oof(cols, fold, test_ctx=None):
    p = np.zeros(len(b))
    for k in range(5):
        tr = fold != k; m = lgb.LGBMRegressor(**KW).fit(b.loc[tr, cols], b.y_[tr]); X = b.loc[~tr, cols].copy()
        if test_ctx: X[CTX] = b.loc[~tr, test_ctx].to_numpy()
        p[~tr] = m.predict(X)
    return p
def lev(p):   # each city's overall level from its own data (as for any new city); benchmarks get the same help
    return p + (b.y_ - p).groupby(b.city).transform("mean").to_numpy()
def sites(p, col, min_cells):
    sm = np.exp(np.var(b.y_ - p) / 2)
    g = b.assign(pg=np.exp(p) * sm * b.cell_area_m2, d=b.rel_d_centre, c8=np.exp(b[{"r9": CTX, "r8": "ctx8", "r7": "ctx7"}[col]]), n_=1)
    g = g.groupby(["city", col]).agg(gfa=("gfa", "sum"), pg=("pg", "sum"), a=("cell_area_m2", "sum"), d=("d", "mean"), ctx=("c8", "mean"), n=("n_", "sum")).reset_index()
    return g[g.n >= min_cells]
def err(g):
    e = np.abs(g.pg / g.gfa - 1); return {"median_error": round(float(np.median(e)), 3), "within_25pct": round(float((e <= .25).mean()), 3)}
def by_city(g): return {k: v for k, v in g.groupby("city").apply(lambda q: float(np.median(np.abs(q.pg / q.gfa - 1))), include_groups=False).round(2).items()}
def meanr2(p): return round(float(np.mean([r2(b.y_[i].to_numpy(), p[i.to_numpy()]) for i in (b.city == c_ for c_ in sorted(b.city.unique()))])), 3)
def mean_city(g): return round(float(np.mean(list(by_city(g).values()))), 3)

out = {}
f = F["36 km2 blocks"]
P = {"city average": lev(np.zeros(len(b))), "same as surroundings": lev(b[CTX].to_numpy()),
     "location, streets, transport only": lev(oof(NOCTX, f)), "full model": lev(oof(WORLD, f)), "full model, 2 km blocks (as published)": lev(oof(WORLD, F["2 km blocks (as s11)"]))}
print("\n1. Benchmarks. R2 at 9 ha = mean over cities; errors = mean over cities of the median site error")
for n_, p in P.items():
    g8 = sites(p, "r8", 5); print(f"{n_:42s} R2 9ha {meanr2(p):6.3f} | 9 ha err {mean_city(sites(p,'r9',1)):.3f} | 70 ha err {mean_city(g8):.3f} within25 {err(g8)['within_25pct']:.3f}")
    out["bench|" + n_] = {"r2_9ha": meanr2(p), "err_9ha": mean_city(sites(p, "r9", 1)), "err_70ha": mean_city(g8)}

print("\n2. Empty-site test: surroundings measured outside the whole site")
for col, ctx, lab, mc in (("r8", "ctx8", "70 ha", 5), ("r7", "ctx7", "5 km2", 25)):
    pe = lev(oof(WORLD, f, ctx)); ps = lev(b[ctx].to_numpy()); pl = P["location, streets, transport only"]; pc = P["city average"]
    for n_, p in (("published way", P["full model, 2 km blocks (as published)"]), ("empty site, full model", pe), ("empty site, same as surroundings", ps), ("location, streets, transport only", pl), ("city average", pc)):
        g = sites(p, col, mc); q = np.quantile(np.log(g.gfa / g.pg), [.1, .25, .5, .75, .9])
        # agreement on site density (log), pooled within city
        ly, lp = np.log(g.gfa / g.a), np.log(g.pg / g.a); r2s = np.mean([r2(ly[g.city == c_].to_numpy(), lp[g.city == c_].to_numpy()) for c_ in g.city.unique()])
        print(f"{lab:6s} {n_:36s} mean city err {mean_city(g):.3f} | all sites {err(g)} | site R2 {r2s:.2f} | actual/expected 10-90%: {np.exp(q).round(2)} n={len(g)}")
        out[f"{lab}|{n_}"] = {"mean_city_err": mean_city(g), **err(g), "site_r2": round(float(r2s), 3), "ratio_q10_25_50_75_90": np.exp(q).round(3).tolist(), "n": len(g), "by_city": by_city(g)}
        if n_ == "empty site, full model": print("       by city", by_city(g)); keep_ = g if col == "r8" else keep_

print("\n3. Where it fails (70 ha, empty-site)")
g = keep_.copy(); g["e"] = np.abs(g.pg / g.gfa - 1); g["fsi"] = g.gfa / g.a; g["zone"] = g.groupby("city").d.transform(lambda s: pd.qcut(s, 4, labels=False))
print(g.groupby("zone").apply(lambda q: pd.Series({"median_err": q.e.median(), "within25": (q.e <= .25).mean(), "exp/actual": (q.pg / q.gfa).median(), "fsi": q.fsi.median()}), include_groups=False).round(2).to_string())
g["rel"] = pd.cut(g.fsi / g.ctx, [0, .5, .8, 1.25, 2, 99], labels=["<0.5x", "0.5-0.8x", "0.8-1.25x", "1.25-2x", ">2x surroundings"])
t = g.groupby("rel", observed=True).apply(lambda q: pd.Series({"n": len(q), "expected/actual": (q.pg / q.gfa).median(), "median_err": q.e.median()}), include_groups=False).round(2); print(t.to_string())
o = g[g.zone == 3]; t2 = o.groupby("rel", observed=True).apply(lambda q: pd.Series({"n": len(q), "expected/actual": (q.pg / q.gfa).median()}), include_groups=False).round(2); print("outer quarter only\n", t2.to_string())
out["zones"] = g.groupby("zone").e.median().round(3).to_dict(); out["vs_surroundings"] = {str(k): v for k, v in t.to_dict("index").items()}; out["vs_surroundings_outer"] = {str(k): v for k, v in t2.to_dict("index").items()}

print("\n4. Lever sizes: change in expected density, sites in the outer half with no station within 2 km")
full = lgb.LGBMRegressor(**KW).fit(b[WORLD], b.y_); noc = lgb.LGBMRegressor(**KW).fit(b[NOCTX], b.y_)
s = b[(b.rel_d_centre > b.groupby("city").rel_d_centre.transform("median")) & (b.d_rail_m > 2000) & (b.d_metro_m > 2000)]
Q = lambda c_, q: b.groupby("city")[c_].transform(lambda v: v.quantile(q)).loc[s.index]
def change(m, cols, ch):
    X = s[cols].copy(); p0 = m.predict(X)
    for k, v in ch.items(): X[k] = v
    return m.predict(X) - p0
poor = {"integ_800": Q("integ_800", .25), "node_density_800": Q("node_density_800", .25)}; good = {"integ_800": Q("integ_800", .75), "node_density_800": Q("node_density_800", .75)}
for n_, ch in {"metro station at 400 m": {"d_metro_m": 400}, "train station at 400 m": {"d_rail_m": 400},
               "metro + more stops (75th pct)": {"d_metro_m": 400, "stops_800": Q("stops_800", .75)},
               "main road network (75th pct)": {"main_road_800": Q("main_road_800", .75), "d_main_road_m": 200}}.items():
    a, z = change(full, WORLD, ch), change(noc, NOCTX, ch); print(f"{n_:34s} full {np.exp(np.median(a))-1:+.0%} | without surroundings {np.exp(np.median(z))-1:+.0%}")
    out["lever|" + n_] = [round(float(np.exp(np.median(a)) - 1), 3), round(float(np.exp(np.median(z)) - 1), 3)]
for lab, m, cols in (("full", full, WORLD), ("without surroundings", noc, NOCTX)):
    X0, X1 = s[cols].copy(), s[cols].copy()
    for k in poor: X0[k], X1[k] = poor[k], good[k]
    v = np.exp(np.median(m.predict(X1) - m.predict(X0))) - 1; print(f"street layout poor -> good (25th to 75th) {lab}: {v:+.0%}"); out["lever|streets|" + lab] = round(float(v), 3)
    for k, v_ in {"d_metro_m": 400, "d_rail_m": 400, "stops_800": Q("stops_800", .75), "main_road_800": Q("main_road_800", .75), "d_main_road_m": 200}.items(): X1[k] = v_
    v = np.exp(np.median(m.predict(X1) - m.predict(X0))) - 1; print(f"all levers together {lab}: {v:+.0%}"); out["lever|all|" + lab] = round(float(v), 3)
print("sites used", len(s)); json.dump(out, open(OUT / "site_use_test.json", "w"), indent=1)
