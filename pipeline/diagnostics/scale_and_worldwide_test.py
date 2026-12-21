"""Hexagon size vs accuracy, and a worldwide-only driver set (no timetables, no city-specific data).

Worldwide-only set (14): car gravity market access to jobs and residents (GHSL), car time to centre, distance to centre,
network distance to rail / metro / tram stops and number of stops within 800 m (Overture), street-network measures
(Overture + cityseer), distance to large water, parks and motorways (Overture).
Each set is fitted at H3 res 10 (≈1.3 ha here), res 9 (≈9 ha) and res 8 (≈65 ha) and scored at its own scale (log FSI R²),
seen city (2 km block CV) and unseen city (leave-city-out). Dutch cities only.
"""
import sys, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s10_compare.py").read().split("rows = []")[0])
from config import OUT
n = pd.read_parquet(OUT / "network_hex.parquet")
n["stops_800"] = n[["cc_rail_800_nw", "cc_metro_800_nw", "cc_tram_800_nw", "cc_bus_800_nw"]].sum(axis=1)
d = d.merge(n[["h3", "stops_800"]], on="h3", how="left")
WORLD = ["log_cma_car", "log_fma_car", "t_centre_car", "d_centre_km", "d_rail_m", "d_metro_m", "d_tram_m", "stops_800",
         "nach_4800", "integ_800", "node_density_800", "d_water_km", "d_park_km", "d_motorway_km"]
LEAN_GTFS = ["log_cma_pt", "log_cma_car", "log_fma_pt", "t_centre_pt", "d_centre_km", "log_dep_all_800", "d_rail_m",
             "nach_4800", "integ_800", "node_density_800", "d_water_km", "d_park_km", "d_motorway_km"]
cols = sorted(set(V2 + WORLD + LEAN_GTFS))
def r2(y, p): return 1 - np.sum((y - p) ** 2) / np.sum((y - np.mean(y)) ** 2)
def aggregate(res):
    if res == 10: g = d.copy()
    else:
        d["p"] = [h3.cell_to_parent(c, res) for c in d.h3]
        g = d.groupby("p").agg(gfa=("gfa", "sum"), cell_area_m2=("cell_area_m2", "sum"), city=("city", "first"),
                               block=("block", "first"), n=("h3", "size"), **{f: (f, "mean") for f in cols}).reset_index()
        g = g[g.n >= {9: 3, 8: 8}[res]]
    g["y"] = np.log(g.gfa / g.cell_area_m2); return g.reset_index(drop=True)
rng = np.random.default_rng(0); rows = []
for res in (10, 9, 8):
    g = aggregate(res); mcs = {10: 300, 9: 50, 8: 20}[res]; kw = {**KW, "min_child_samples": mcs}
    blk = g.block if res < 8 else (g.block.str.split("_").apply(lambda t: f"{int(t[0])//2}_{int(t[1])//2}"))   # 4 km blocks at res 8
    fold = blk.map({b: i % 5 for i, b in enumerate(rng.permutation(blk.unique()))}).to_numpy()
    for name, F in (("all 27 drivers (incl. timetables)", V2), ("lean 13 (incl. timetables)", LEAN_GTFS), ("worldwide-only 14 (no timetables)", WORLD)):
        p = np.zeros(len(g))
        for k in range(5):
            tr = fold != k; p[~tr] = lgb.LGBMRegressor(**kw).fit(g.loc[tr, F], g.y[tr]).predict(g.loc[~tr, F])
        seen = np.mean([r2(g.y[g.city == c].to_numpy(), p[(g.city == c).to_numpy()]) for c in sorted(g.city.unique())])
        un = np.mean([r2(g[g.city == c].y.to_numpy(), lgb.LGBMRegressor(**kw).fit(g[g.city != c][F], g[g.city != c].y).predict(g[g.city == c][F]))
                      for c in sorted(g.city.unique())])
        rows.append({"resolution": res, "units": len(g), "drivers": name, "R2 seen city": seen, "R2 unseen city": un})
    print("res", res, "done", flush=True)
out = pd.DataFrame(rows); out.to_csv(OUT / "scale_and_worldwide_test.csv", index=False)
print(out.round(2).to_string(index=False))
