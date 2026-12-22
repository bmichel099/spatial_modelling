"""Step 5b – recompute only the stop-access measures of step 5 (after s04b re-classed street-running light rail).

Same network and method as s05 (Overture roads, cityseer accessibilities at 400/800/1,600/3,200 m, stops merged
within 150 m per mode, nodes averaged to hexagons within 150 m); street centralities are left as they are.
Run: CITYSET=<set> python3 s05b_transit_access.py  -> updates the cc_<mode>_* columns of <out>/network_hex.parquet
"""
import numpy as np, pandas as pd, geopandas as gpd
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN
from cityseer.tools import io, graphs
from cityseer.metrics import layers
from config import OUT, RAW, CRS_LOCAL

grid = pd.read_parquet(OUT / "grid.parquet")
roads = gpd.read_parquet(RAW / "overture_roads.parquet")
st = gpd.read_parquet(RAW / "overture_transit.parquet")
buf = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").dissolve().explode(index_parts=False)
stops = []
for m, g in st.groupby("mode"):
    xy = np.c_[g.geometry.x, g.geometry.y]
    c = pd.DataFrame(xy, columns=["x", "y"]).groupby(DBSCAN(eps=150, min_samples=1).fit_predict(xy)).mean()
    stops.append(gpd.GeoDataFrame({"mode": [m] * len(c)}, geometry=gpd.points_from_xy(c.x, c.y), crs=CRS_LOCAL))
stops = pd.concat(stops, ignore_index=True); stops["uid"] = stops.index.astype(str)
print(stops.groupby("mode").size().to_dict(), flush=True)
res = []
for area in buf.geometry:
    e = roads[roads.intersects(area)][["geometry"]].reset_index(drop=True)
    G = graphs.nx_remove_filler_nodes(io.nx_from_generic_geopandas(e))
    nodes, edges, ns = io.network_structure_from_nx(G, crs=CRS_LOCAL)
    s = stops[stops.within(area)].copy()
    keys = [m for m in ("rail", "metro", "tram", "bus") if (s["mode"] == m).any()]
    res.append(layers.compute_accessibilities(s, "mode", keys, nodes, ns, distances=[400, 800, 1600, 3200]))
nodes = pd.concat(res)
cols = [c for c in nodes.columns if c.startswith("cc_") and any(c.startswith(f"cc_{m}_") for m in ("rail", "metro", "tram", "bus"))]
vals = nodes[cols].astype(float).to_numpy(); tree = cKDTree(np.c_[nodes.x, nodes.y])
near = tree.query_ball_point(np.c_[grid.x, grid.y], r=150); _, nn = tree.query(np.c_[grid.x, grid.y])
new = pd.DataFrame(np.vstack([np.nanmean(vals[n], axis=0) if len(n) else vals[k] for n, k in zip(near, nn)]), columns=cols)
new.insert(0, "h3", grid.h3.values)
old = pd.read_parquet(OUT / "network_hex.parquet")
old = old.drop(columns=[c for c in old.columns if any(c.startswith(f"cc_{m}_") for m in ("rail", "metro", "tram", "bus"))])
old.merge(new, on="h3", how="left").to_parquet(OUT / "network_hex.parquet", index=False)
print("updated", len(cols), "stop-access columns")
