"""How well connected is each train or metro station? Built from track layout alone, so that it works in any city.

Line names are too patchy worldwide (36% of Kuala Lumpur's metro tracks carry one), so lines are not counted by name.
1. Train and metro stop points within 250 m of each other form one station.
2. Tracks (Overture rail segments, joined at their connectors) are cut into pieces of at most 100 m. Track within 150 m
   of a station belongs to it.
3. Two stations are neighbours when track joins them without passing a third station and without a large detour (at most
   1.6 times the straight line, 20 km). Stations up to 400 m apart are also joined by a walk.

Per station:
  directions   neighbours by rail: 1 at the end of a line, 2 on a line, 4 where two lines cross, 6 for three
  reach        stations within 30 minutes: 40 km/h, one minute per stop, walks at 5 km/h plus 3 minutes
  between      share of all quickest trips in the network that pass through (betweenness)
Per ~10 ha hexagon (centre point, walking at 5 km/h in a straight line x 1.3):
  stations_1600   stations within 1.6 km                         (station density)
  directions_800  most directions at one station within 800 m    (meeting point of lines)
  directions_sum  directions of all stations within 1.6 km       (both together)
  reach_30        most stations reachable within 30 minutes, the walk included   (network closeness)
  between_800     highest betweenness within 800 m

The tracks are downloaded from Overture on the first run.

Run: CITYSET=kl python3 checks/station_network.py     -> data/out_<set>/station_network_r9.parquet, stations_network.parquet,
     stations_links.parquet
"""
import sys
from pathlib import Path

import geopandas as gpd
import h3
import networkx as nx
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CRS_LOCAL, OUT, OVERTURE_BUCKET, PROXY, RAW

PASSENGER = ["subway", "light_rail", "monorail", "standard_gauge", "narrow_gauge"]
KMH, STOP_MIN, WALK_KMH, CHANGE_MIN = 40, 1, 5, 3



def download_tracks(path):
    """Rail segments of the study area with their connectors, from Overture Maps."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.fs as pafs

    x0, y0, x1, y1 = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").to_crs("EPSG:4326").total_bounds
    inside = ((pc.field("bbox", "xmin") < x1) & (pc.field("bbox", "xmax") > x0)
              & (pc.field("bbox", "ymin") < y1) & (pc.field("bbox", "ymax") > y0))
    bucket = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
    t = ds.dataset(f"{OVERTURE_BUCKET}/theme=transportation/type=segment/", filesystem=bucket, format="parquet").to_table(
        columns=["id", "class", "subclass", "names", "connectors", "geometry"], filter=inside & (pc.field("subtype") == "rail")).to_pandas()
    t["name"] = t.names.map(lambda n: n["primary"] if n is not None else None)
    t["conn"] = t.connectors.map(lambda c: [k["connector_id"] for k in c])
    t["at"] = t.connectors.map(lambda c: [float(k["at"]) for k in c])
    t.drop(columns=["names", "connectors"]).to_parquet(path, index=False)


if not (RAW / "overture_rail.parquet").exists():
    download_tracks(RAW / "overture_rail.parquet")

# 1. stations
st = gpd.read_parquet(RAW / "overture_transit.parquet")
st = st[st["mode"].isin(["rail", "metro"])]
xy = np.c_[st.geometry.x, st.geometry.y]
pairs = cKDTree(xy).query_pairs(250, output_type="ndarray")
n_station, label = connected_components(csr_matrix((np.ones(len(pairs)), pairs.T), shape=(len(xy), len(xy))), directed=False)
centre = pd.DataFrame(xy).groupby(label).mean().to_numpy()

# 2. tracks as a graph: connectors and points every 100 m at most
rail = pd.read_parquet(RAW / "overture_rail.parquet")
rail = rail[rail["class"].isin(PASSENGER)]
line = gpd.GeoSeries.from_wkb(rail.geometry, crs="EPSG:4326").to_crs(CRS_LOCAL).to_numpy()
key, node_xy, edges = {}, [], []


def node(name, point):
    if name not in key:
        key[name] = len(node_xy)
        node_xy.append(point)
    return key[name]


for i, (g, conn, at) in enumerate(zip(line, rail.conn, rail["at"])):
    L = g.length
    n = max(1, int(np.ceil(L / 100)))
    stops = sorted([(float(a), c) for a, c in zip(at, conn)] + [(k / n, f"{i}_{k}") for k in range(n + 1)])
    p = shapely.get_coordinates(shapely.line_interpolate_point(g, [a for a, _ in stops], normalized=True))
    ids = [node(c, q) for (_, c), q in zip(stops, p)]
    edges += [(u, v, (b - a) * L) for u, v, (a, _), (b, _) in zip(ids, ids[1:], stops, stops[1:]) if u != v]
node_xy = np.array(node_xy)
d, near = cKDTree(xy).query(node_xy, distance_upper_bound=150)
owner = np.where(np.isfinite(d), label[np.minimum(near, len(label) - 1)], -1)

# 3. neighbours: shortest track between stations through track that belongs to no station
e = pd.DataFrame(edges, columns=["u", "v", "m"])
ou, ov = owner[e.u], owner[e.v]
direct = e[(ou >= 0) & (ov >= 0) & (ou != ov)]
links = {(min(a, c), max(a, c)) for a, c in zip(owner[direct.u], owner[direct.v])}
free, N = e[(ou < 0) & (ov < 0)], len(node_xy)
one = np.maximum(free.m.to_numpy(), .01)
pair = pd.DataFrame({"a": np.minimum(free.u, free.v), "b": np.maximum(free.u, free.v), "m": one}).groupby(["a", "b"]).m.min().reset_index()
G = csr_matrix((pair.m, (pair.a, pair.b)), shape=(N, N))
gate = pd.concat([pd.DataFrame({"s": ou, "t": e.v, "m": e.m})[(ou >= 0) & (ov < 0)], pd.DataFrame({"s": ov, "t": e.u, "m": e.m})[(ov >= 0) & (ou < 0)]])
gates = gate.groupby("s").t.unique()
length = {}
owner_of_gate = gate.groupby("t").s.unique()
for s, ts in gates.items():
    dist = dijkstra(G, directed=False, indices=ts, limit=20000, min_only=True)
    for t, owners in owner_of_gate.items():
        if np.isfinite(dist[t]):
            for o in owners:
                if o != s:
                    k = (min(s, o), max(s, o))
                    length[k] = min(length.get(k, np.inf), dist[t] + 200)
straight = lambda k: float(np.hypot(*(centre[k[0]] - centre[k[1]])))
links = {k: straight(k) for k in links} | {k: v for k, v in length.items() if k not in links and v <= 1.6 * straight(k) + 300}
R = nx.Graph()
R.add_nodes_from(range(n_station))
for (a, c), metres in links.items():
    R.add_edge(a, c, minutes=metres / 1000 / KMH * 60 + STOP_MIN, rail=True)
    R[a][c]["m"] = straight((a, c))
# from the longest down, a link is dropped when other links make the trip with less than 30% detour (express or freight tracks)
for a, c, m in sorted(R.edges(data="m"), key=lambda t: -t[2]):
    R.remove_edge(a, c)
    if c not in nx.single_source_dijkstra_path_length(R, a, cutoff=1.3 * m, weight="m"):
        R.add_edge(a, c, minutes=links[(min(a, c), max(a, c))] / 1000 / KMH * 60 + STOP_MIN, m=m, rail=True)
directions = np.array([R.degree(i) for i in range(n_station)])
has_track = np.isin(np.arange(n_station), owner)                      # no track: planned, under construction or closed
for a, c in cKDTree(centre).query_pairs(400):
    if not R.has_edge(a, c) and has_track[a] and has_track[c]:
        R.add_edge(a, c, minutes=straight((a, c)) * 1.3 / 1000 / WALK_KMH * 60 + CHANGE_MIN, rail=False)
A = nx.to_scipy_sparse_array(R, nodelist=range(n_station), weight="minutes", format="csr")
T = dijkstra(A, directed=False, limit=60)
between = np.array([v for _, v in sorted(nx.betweenness_centrality(R, k=min(n_station, 400), weight="minutes", seed=0).items())])
stations = pd.DataFrame({"x": centre[:, 0], "y": centre[:, 1], "directions": directions, "reach": (T <= 30).sum(axis=1) - 1, "between": between,
                         "name": st.name.groupby(label).agg(lambda v: v.mode().iat[0] if v.notna().any() else None).to_numpy()})
stations.assign(open=has_track).to_parquet(OUT / "stations_network.parquet", index=False)
pd.DataFrame(R.edges(data="minutes"), columns=["a", "b", "minutes"]).to_parquet(OUT / "stations_links.parquet", index=False)      # for job_access.py

# 4. hexagons
cells = pd.read_parquet(OUT / "model_table.parquet", columns=["h3"]).h3
r9 = sorted({h3.cell_to_parent(x, 9) for x in cells})
lat, lon = np.array([h3.cell_to_latlng(x) for x in r9]).T
hx = np.c_[Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True).transform(lon, lat)]
tree, live = cKDTree(centre), set(np.where(has_track)[0])
near800, near1600 = ([[j for j in k if j in live] for k in tree.query_ball_point(hx, r)] for r in (800, 1600))
walk = lambda i, k: np.hypot(*(centre[k] - hx[i]).T) * 1.3 / 1000 / WALK_KMH * 60
out = pd.DataFrame({"r9": r9, "stations_1600": [len(k) for k in near1600],
                    "directions_800": [directions[k].max() if k else 0 for k in near800],
                    "directions_sum": [directions[k].sum() if k else 0 for k in near1600],
                    "between_800": [between[k].max() if k else 0. for k in near800],
                    "reach_30": [int(((T[k] + walk(i, k)[:, None]).min(axis=0) <= 30).sum()) if k else 0 for i, k in enumerate(near1600)]})
out.to_parquet(OUT / "station_network_r9.parquet", index=False)
big = stations.sort_values("directions", ascending=False).head(12)
print(f"{OUT.name}: {n_station} stations, {(~has_track).sum()} without track, {R.number_of_edges()} links | directions", np.bincount(directions).tolist(), "| best connected:",
      ", ".join(f"{n} {k}" for n, k in zip(big.name, big.directions)))
