"""Step 15 – main-road drivers (v0.8), per H3 res-10 cell, for any city set.

Main roads = Overture road classes trunk, primary and secondary (motorways have their own driver).
- main_road_800: length of main road within 800 m of the cell centre, km per km²;
- d_main_road_m: distance to the nearest main road, capped at 5 km.
Roads are sampled every ~25 m and counted with a KD-tree. In Stream B the same measures are recomputed from the
road layout a user enters, so the road hierarchy becomes a masterplan lever.
Tested in docs/accuracy_review_v2.md: +0.006 R² on average, better in 7–8 of 8 cities.
Run: CITYSET=<set> python3 s15_main_roads.py  -> <out>/main_roads_hex.parquet
"""
import math, numpy as np, pandas as pd, geopandas as gpd, h3, shapely
from scipy.spatial import cKDTree
from pyproj import Transformer
from config import OUT, RAW, CRS_LOCAL

MAIN = ["trunk", "primary", "secondary"]
grid = pd.read_parquet(OUT / "grid.parquet")[["h3"]]
la, lo = np.array([h3.cell_to_latlng(x) for x in grid.h3]).T
x, y = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True).transform(lo, la)

r = gpd.read_parquet(RAW / "overture_roads.parquet")
r = r[r["class"].isin(MAIN)].to_crs(CRS_LOCAL)
L = r.length.to_numpy(); n = np.maximum(1, np.ceil(L / 25).astype(int))
gi = np.repeat(np.arange(len(r)), n)
fr = (np.concatenate([np.arange(k) for k in n]) + 0.5) / np.repeat(n, n)
pts = shapely.line_interpolate_point(r.geometry.to_numpy()[gi], fr, normalized=True)
w = np.repeat(L / n, n)
tree = cKDTree(np.c_[shapely.get_x(pts), shapely.get_y(pts)])
q = np.c_[x, y]
main_800 = np.array([w[i].sum() for i in tree.query_ball_point(q, 800)]) / 1000 / (math.pi * 0.8 ** 2)
out = pd.DataFrame({"h3": grid.h3, "main_road_800": main_800, "d_main_road_m": np.minimum(tree.query(q)[0], 5000)})
out.to_parquet(OUT / "main_roads_hex.parquet", index=False)
print(f"main-road segments {len(r)} | km {L.sum() / 1000:.0f}"); print(out.describe().round(2).to_string())
