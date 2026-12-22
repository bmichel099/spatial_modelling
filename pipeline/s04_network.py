"""Step 4 – street network and transit access measures (cityseer), per urban area.

Network = Overture roads (no footpaths/cycleways/service roads), study area + 3 km buffer.
Measures (computed on network nodes, then averaged to each hexagon within 150 m of its centre):
- junction density and shortest-path centrality at 800 m
- with STAGE=all: angular ('simplest path', space-syntax-like) integration at 800 m, for the checks only (hours in a large city)
- network distance to the nearest rail, metro, tram and bus stop (stops merged within 150 m)
Only nodes within 1 km of the urban area are computed ("live"); the rest of the buffer is used for routes only.
This gives the same values as computing every node, in less time.
By default: what the model needs. STAGE=metric and STAGE=angular can also run as two processes, then STAGE=hex joins them.
STAGE=stops recomputes only the distances to stops, e.g. after a correction to the stations.
Output: data/out_<set>/network_hex.parquet      Run: CITYSET=rom python3 s04_network.py
"""
import os, gc, time, numpy as np, pandas as pd, geopandas as gpd, h3
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN
from cityseer.tools import io, graphs
from cityseer.metrics import networks, layers
from shapely.geometry import Point
from shapely import prepared
from config import OUT, RAW, CRS_LOCAL

STAGE = os.environ.get("STAGE", "tool")
grid = pd.read_parquet(OUT / "grid.parquet")
buf = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").dissolve().explode(index_parts=False)
live_area = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").buffer(1000).union_all()
part = lambda kind, i: OUT / f"_network_{kind}_{i}.parquet"   # per-stage node results

def build_graph(area):
    roads = gpd.read_parquet(RAW / "overture_roads.parquet")
    e = roads[roads.intersects(area)][["geometry"]].reset_index(drop=True); del roads
    G = graphs.nx_remove_filler_nodes(io.nx_from_generic_geopandas(e)); del e
    for n, d in G.nodes(data=True):   # live = computed; others only carry routes
        d["live"] = bool(live_area.contains(Point(d["x"], d["y"])))
    return G

def keep(nodes):   # node results without geometry, as plain floats
    nodes = pd.DataFrame(nodes)
    return nodes[["x", "y", "live"] + [c for c in nodes.columns if c.startswith("cc_")]]

# merge stop positions/platforms of the same stop (per mode, within 150 m)
st = gpd.read_parquet(RAW / "overture_transit.parquet")
stops = []
for m, g in st.groupby("mode"):
    xy = np.c_[g.geometry.x, g.geometry.y]
    lab = DBSCAN(eps=150, min_samples=1).fit_predict(xy)
    c = pd.DataFrame(xy, columns=["x", "y"]).groupby(lab).mean()
    stops.append(gpd.GeoDataFrame({"mode": [m] * len(c)}, geometry=gpd.points_from_xy(c.x, c.y), crs=CRS_LOCAL))
stops = pd.concat(stops, ignore_index=True); stops["uid"] = stops.index.astype(str)
print(stops.groupby("mode").size().to_dict(), flush=True)

# Only the 800 m angular result is used, but it depends on the longest distance asked for (simplest paths are searched up to
# that length). 4,800 m must therefore stay the same for every city.
D_SHORT, D_ANG, D_ACC = [800], [800, 4800], [800, 3200]
live_area = prepared.prep(live_area)
for i, area in enumerate(buf.geometry):
    if STAGE in ("tool", "all", "metric", "stops") and not part("metric", i).exists():
        t0 = time.time(); G = build_graph(area)
        nodes, edges, ns = io.network_structure_from_nx(G, crs=CRS_LOCAL); del G, edges; gc.collect()
        print(f"area {i}: {len(nodes)} nodes, {int(nodes.live.sum())} live", flush=True)
        if STAGE != "stops":
            nodes = networks.node_centrality_shortest(ns, nodes, distances=D_SHORT)
        s = stops[stops.within(area)].copy()
        keys = [m for m in ("rail", "metro", "tram", "bus") if (s["mode"] == m).any()]       # e.g. no trams in Kuala Lumpur
        nodes = layers.compute_accessibilities(s, "mode", keys, nodes, ns, distances=D_ACC)
        keep(nodes).to_parquet(part("metric", i)); del nodes, ns; gc.collect()
        print(f"area {i}: metric + access done {time.time()-t0:.0f}s", flush=True)
    if STAGE in ("all", "angular") and not part("angular", i).exists():
        # angular analysis runs on the dual graph: one node per street segment (as in space syntax segment analysis)
        t0 = time.time(); G = build_graph(area)
        Gd = graphs.nx_to_dual(G); del G; gc.collect()
        nd, ed, nsd = io.network_structure_from_nx(Gd, crs=CRS_LOCAL); del Gd, ed; gc.collect()
        print(f"area {i}: dual graph built, {len(nd)} segments, {int(nd.live.sum())} live", flush=True)
        nd = networks.node_centrality_simplest(nsd, nd, distances=D_ANG)
        keep(nd).to_parquet(part("angular", i)); del nd, nsd; gc.collect()
        print(f"area {i}: angular done {time.time()-t0:.0f}s", flush=True)
if STAGE not in ("tool", "all", "hex", "stops"):
    raise SystemExit
res = [pd.read_parquet(part("metric", i)) for i in range(len(buf))]

def to_hex(nodes, r=150):
    nodes = pd.DataFrame(nodes); nodes = nodes[nodes.live.astype(bool)]
    num = nodes[[c for c in nodes.columns if c.startswith("cc_")]].astype(float)
    tree = cKDTree(np.c_[nodes.x, nodes.y])
    near = tree.query_ball_point(np.c_[grid.x, grid.y], r=r)
    _, nn = tree.query(np.c_[grid.x, grid.y])
    vals = num.to_numpy()
    out = np.vstack([np.nanmean(vals[n], axis=0) if len(n) else vals[k] for n, k in zip(near, nn)])
    return pd.DataFrame(out, columns=num.columns), [len(n) for n in near]

# nodes -> hexagons: mean of nodes within 150 m of the hexagon centre, else the nearest node
a, n_near = to_hex(pd.concat(res))
if STAGE == "stops":
    old = pd.read_parquet(OUT / "network_hex.parquet")
    assert (old.h3.to_numpy() == grid.h3.to_numpy()).all()
    is_stop = lambda c: c.startswith(("cc_rail_", "cc_metro_", "cc_tram_", "cc_bus_"))
    new = old.drop(columns=[c for c in old if is_stop(c)]).join(a[[c for c in a if is_stop(c)]])
    new.to_parquet(OUT / "network_hex.parquet", index=False)
    for i in range(len(buf)):
        part("metric", i).unlink()
    both = [c for c in old if is_stop(c) and c in new]
    print("stop columns:", sum(map(is_stop, old)), "->", sum(map(is_stop, new)), "| hexagons changed:", int((old[both].sub(new[both]).abs() > 1).any(axis=1).sum()), "of", len(new))
    raise SystemExit
hexn = a
if STAGE != "tool":
    b, _ = to_hex(pd.concat([pd.read_parquet(part("angular", i)) for i in range(len(buf))]))
    hexn = pd.concat([a, b[[c for c in b.columns if c not in a.columns]]], axis=1)
hexn.insert(0, "h3", grid.h3.values); hexn["n_nodes_150m"] = n_near
hexn.to_parquet(OUT / "network_hex.parquet", index=False)
for i in range(len(buf)):
    part("metric", i).unlink(); part("angular", i).unlink(missing_ok=True)
print(hexn.describe().T[["mean", "50%"]].to_string())
