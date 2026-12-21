"""Road layout and public-transport mode tests (worldwide-only drivers, H3 res 9, Dutch cities).

1. Contribution of driver groups: refit without the street-network measures, or without the transit measures.
2. Mode detail: separate rail / metro / tram distances vs one 'rapid transit' distance (rail or metro) + tram
   vs one 'any station' distance (rail, metro or tram); all keep the count of stops within 800 m.
3. Size of the levers in the fitted model (not causal): change in expected FSI for the median site when
   - local street measures (integration 800 m, node density 800 m) go from the 25th to the 75th percentile,
   - city-scale street choice (NACH 4.8 km) goes from the 25th to the 75th percentile,
   - distance to a metro / rail / tram stop goes from 2 km to 400 m.
"""
import sys, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "diagnostics" / "scale_and_worldwide_test.py").read().split("rng = np.random")[0])
d["d_rapid_m"] = d[["d_rail_m", "d_metro_m"]].min(axis=1); d["d_any_station_m"] = d[["d_rail_m", "d_metro_m", "d_tram_m"]].min(axis=1)
cols = sorted(set(cols + ["d_rapid_m", "d_any_station_m"]))
g = aggregate(9); kw = {**KW, "min_child_samples": 50}
rng = np.random.default_rng(0)
fold = g.block.map({b: i % 5 for i, b in enumerate(rng.permutation(g.block.unique()))}).to_numpy()
NET = ["nach_4800", "integ_800", "node_density_800"]; TRANSIT = ["d_rail_m", "d_metro_m", "d_tram_m", "stops_800"]
def evaluate(F):
    p = np.zeros(len(g))
    for k in range(5):
        tr = fold != k; p[~tr] = lgb.LGBMRegressor(**kw).fit(g.loc[tr, F], g.y[tr]).predict(g.loc[~tr, F])
    seen = np.mean([r2(g.y[g.city == c].to_numpy(), p[(g.city == c).to_numpy()]) for c in sorted(g.city.unique())])
    un = np.mean([r2(g[g.city == c].y.to_numpy(), lgb.LGBMRegressor(**kw).fit(g[g.city != c][F], g[g.city != c].y).predict(g[g.city == c][F]))
                  for c in sorted(g.city.unique())])
    return seen, un
base = [f for f in WORLD if f not in TRANSIT]
for name, F in (("worldwide 14 (reference)", WORLD), ("without street-network measures", [f for f in WORLD if f not in NET]),
                ("without public-transport measures", base),
                ("modes: rail / metro / tram separate", WORLD), ("modes: rapid (rail or metro) + tram", base + ["d_rapid_m", "d_tram_m", "stops_800"]),
                ("modes: any station (one distance)", base + ["d_any_station_m", "stops_800"])):
    s, u = evaluate(F); print(f"{name:42s} R2 seen {s:.2f} | unseen {u:.2f}", flush=True)

m = lgb.LGBMRegressor(**kw).fit(g[WORLD], g.y)
X0 = g[WORLD].copy()
def effect(changes):
    lo, hi = X0.copy(), X0.copy()
    for f, (a, b) in changes.items(): lo[f], hi[f] = a, b
    return np.median(np.exp(m.predict(hi) - m.predict(lo))) - 1
q = lambda f, p: g[f].quantile(p)
print("\nModel lever sizes (median site, association not causation):")
print(f"  local street layout p25 -> p75 (integration + node density, 800 m): {effect({'integ_800': (q('integ_800', .25), q('integ_800', .75)), 'node_density_800': (q('node_density_800', .25), q('node_density_800', .75))}):+.0%}")
print(f"  city-scale street choice p25 -> p75 (NACH 4.8 km):                 {effect({'nach_4800': (q('nach_4800', .25), q('nach_4800', .75))}):+.0%}")
for mode in ("metro", "rail", "tram"):
    print(f"  {mode} stop from 2 km to 400 m:                                       {effect({f'd_{mode}_m': (2000, 400)}):+.0%}")
print(f"  stops within 800 m p25 -> p75:                                      {effect({'stops_800': (q('stops_800', .25), q('stops_800', .75))}):+.0%}")
