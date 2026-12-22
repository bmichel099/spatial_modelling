"""Lever sizes in v0.9: predicted change in GFA for sites in the outer half of each city with no train or metro within 2 km.
Two models: with amenity density, and without it. A station often brings shops, so with amenities held fixed the station's own
effect is the smaller, direct part. Associations across existing places, not proven effects. Output: data/out/levers_v09.json"""
import sys, json, numpy as np, pandas as pd, lightgbm as lgb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from s17_split_model import *
be = slope(np.ones(len(b), bool)); y = b.y_ - be * b[CTX]; y = y - own_mean(y); NA = [f for f in COLS if f not in ("amen", "dif_amen")]
fit = lambda cols: lgb.LGBMRegressor(**KW, monotone_constraints=[MONO[COLS.index(f)] for f in cols]).fit(b[cols], y)
M = {"with amenities": (fit(COLS), COLS), "without amenities": (fit(NA), NA)}
s = b[(b.rel_d_centre > b.groupby("city").rel_d_centre.transform("median")) & (b.d_rail_m > 2000) & (b.d_metro_m > 2000)]
Q = lambda f, q: b.groupby("city")[f].transform(lambda v: v.quantile(q)).loc[s.index]
def put(X, ch):
    X = X.copy()
    for f, v in ch.items(): X[f"dif_{f}"] = X[f"dif_{f}"] + (v - X[f]); X[f] = v
    return X
am = lambda q: np.log(Q("am_ha", q) / city_am.loc[s.index] + .05)
T = {"metro station at 400 m": ({}, {"d_metro_m": 400}), "train station at 400 m": ({}, {"d_rail_m": 400}), "tram stop at 400 m": ({}, {"d_tram_m": 400}),
     "main roads (25th to 75th percentile)": ({"main_road_800": Q("main_road_800", .25), "d_main_road_m": Q("d_main_road_m", .75)}, {"main_road_800": Q("main_road_800", .75), "d_main_road_m": Q("d_main_road_m", .25)}),
     "street layout (25th to 75th percentile)": ({f: Q(f, .25) for f in ("integ_800", "node_density_800")}, {f: Q(f, .75) for f in ("integ_800", "node_density_800")}),
     "amenities doubled": ({}, {"amen": np.log(2 * s.am_ha / city_am.loc[s.index] + .05)}),
     "amenities (25th to 75th percentile)": ({"amen": am(.25)}, {"amen": am(.75)}), "amenities (median to 90th percentile)": ({"amen": am(.5)}, {"amen": am(.9)})}
out = {"sites": len(s), "levers": {}, "amenities_per_ha": {k: g.am_ha.quantile([.25, .5, .75, .9, .99]).round(2).tolist() for k, g in b.groupby("city")}}
for n_, (a, z) in T.items():
    o = {}
    for k, (m, cols) in M.items():
        if "amen" in z and k == "without amenities": continue
        d = np.exp(m.predict(put(s[COLS], z)[cols]) - m.predict(put(s[COLS], a)[cols])) - 1; o[k] = np.quantile(d, [.5, .25, .75]).round(3).tolist()
    out["levers"][n_] = o; print(f"{n_:42s}", {k: f"{v[0]:+.0%} ({v[1]:+.0%} to {v[2]:+.0%})" for k, v in o.items()})
print("sites", len(s)); print("amenities per ha, 25/50/75/90/99th percentile"); [print("  ", k, v) for k, v in out["amenities_per_ha"].items()]
json.dump(out, open(OUT / "levers_v09.json", "w"), indent=1)
