"""Step 5 – street network and transit access measures (cityseer), per urban area.

Network = Overture roads (no footpaths/cycleways/service roads), study area + 3 km buffer.
Measures (computed on network nodes, then averaged to each hexagon within 150 m of its centre):
- harmonic closeness and betweenness, shortest metric paths, at 800 m / 1,600 m / 4,800 m
- angular ('simplest path', space-syntax-like) harmonic closeness and betweenness at 800 m / 4,800 m
- network distance to the nearest rail, metro, tram and bus stop (stops merged within 150 m)
Output: data/out/network_hex.parquet
"""
import time, numpy as np, pandas as pd, geopandas as gpd, h3
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN
from cityseer.tools import io, graphs
from cityseer.metrics import networks, layers
from config import OUT, RAW, CRS_LOCAL

grid = pd.read_parquet(OUT / "grid.parquet")
roads = gpd.read_parquet(RAW / "overture_roads.parquet")
st = gpd.read_parquet(RAW / "overture_transit.parquet")
buf = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").dissolve().explode(index_parts=False)

# merge stop positions/platforms of the same stop (per mode, within 150 m)
stops = []
for m, g in st.groupby("mode"):
    xy = np.c_[g.geometry.x, g.geometry.y]
    lab = DBSCAN(eps=150, min_samples=1).fit_predict(xy)
    c = pd.DataFrame(xy, columns=["x", "y"]).groupby(lab).mean()
    stops.append(gpd.GeoDataFrame({"mode": [m] * len(c)}, geometry=gpd.points_from_xy(c.x, c.y), crs=CRS_LOCAL))
stops = pd.concat(stops, ignore_index=True); stops["uid"] = stops.index.astype(str)
print(stops.groupby("mode").size().to_dict(), flush=True)

D_SHORT, D_ANG, D_ACC = [800, 1600, 4800], [800, 4800], [400, 800, 1600, 3200]
res, res_d = [], []
for i, area in enumerate(buf.geometry):
    t0 = time.time()
    e = roads[roads.intersects(area)][["geometry"]].reset_index(drop=True)
    G = graphs.nx_remove_filler_nodes(io.nx_from_generic_geopandas(e))
    nodes, edges, ns = io.network_structure_from_nx(G, crs=CRS_LOCAL)
    print(f"area {i}: {len(nodes)} nodes", flush=True)
    nodes = networks.node_centrality_shortest(ns, nodes, distances=D_SHORT)
    s = stops[stops.within(area)].copy()
    keys = [m for m in ("rail", "metro", "tram", "bus") if (s["mode"] == m).any()]       # e.g. no trams in Kuala Lumpur
    nodes = layers.compute_accessibilities(s, "mode", keys, nodes, ns, distances=D_ACC)
    print(f"area {i}: metric + access done {time.time()-t0:.0f}s", flush=True)
    # angular analysis runs on the dual graph: one node per street segment (as in space syntax segment analysis)
    Gd = graphs.nx_to_dual(G)
    nd, ed, nsd = io.network_structure_from_nx(Gd, crs=CRS_LOCAL)
    nd = networks.node_centrality_simplest(nsd, nd, distances=D_ANG)
    print(f"area {i}: angular done {time.time()-t0:.0f}s", flush=True)
    res.append(nodes); res_d.append(nd)

def to_hex(nodes, r=150):
    nodes = pd.DataFrame(nodes)
    num = nodes[[c for c in nodes.columns if c.startswith("cc_")]].astype(float)
    tree = cKDTree(np.c_[nodes.x, nodes.y])
    near = tree.query_ball_point(np.c_[grid.x, grid.y], r=r)
    _, nn = tree.query(np.c_[grid.x, grid.y])
    vals = num.to_numpy()
    out = np.vstack([np.nanmean(vals[n], axis=0) if len(n) else vals[k] for n, k in zip(near, nn)])
    return pd.DataFrame(out, columns=num.columns), [len(n) for n in near]

# nodes -> hexagons: mean of nodes within 150 m of the hexagon centre, else the nearest node
a, n_near = to_hex(pd.concat(res)); b, _ = to_hex(pd.concat(res_d))
hexn = pd.concat([a, b[[c for c in b.columns if c not in a.columns]]], axis=1)
hexn.insert(0, "h3", grid.h3.values); hexn["n_nodes_150m"] = n_near
hexn.to_parquet(OUT / "network_hex.parquet", index=False)
print(hexn.describe().T[["mean", "50%"]].to_string())
