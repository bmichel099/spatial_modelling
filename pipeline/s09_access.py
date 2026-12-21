"""Step 9 – regional accessibility drivers (drivers v2).

Origins: H3 res-9 cells (≈10 ha) covering the study hexagons. Destinations: H3 res-7 zones (≈5 km²) across the Randstad.
Opportunities per zone (globally available, so the method transfers to Kuala Lumpur / Dubai):
  jobs proxy = GHSL non-residential building volume 2020; residents = GHS-POP 2020.
Public transport (GTFS, reference Tuesday 9 June 2026, trips running 06:30–09:30): frequency-based network of line-stop nodes:
  boarding = half the 07:00–09:00 headway (max 15 min), in-vehicle = median scheduled time, transfers on foot between
  stops < 400 m (+60 s), access walk ≤ 1 km from origin, 5 min egress within the destination zone; walking 1.33 m/s × 1.3 detour.
Car: Overture roads (motorway–tertiary across the region + all streets in the study buffers), free-flow class speeds.
Measures per origin (destinations closer than 2.5 km are excluded – 'donut' – so a place's own density never counts
towards its own accessibility): jobs and residents within 45 min by public transport and 30 min by car; travel time to
the city centre by public transport and by car; peak departures (all modes) within 800 m; rail departures within 1.2 km;
straight-line distance to the nearest Intercity station.
Output: data/out/access_hex.parquet
"""
import time, zipfile, numpy as np, pandas as pd, geopandas as gpd, h3, rasterio, pyarrow.csv as pv, pyarrow as pa
import pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc
from rasterio.windows import from_bounds
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely import wkb
from pyproj import Transformer
from config import (OUT, RAW, CITIES, CRS_LOCAL, REGION_BBOX, GTFS_ZIP, GTFS_DATE, GHSL_VNRES_2020, GHSL_POP_2020,
                    OVERTURE_BUCKET, PROXY, PROXY_HOSTPORT)

t0 = time.time()
def log(*a): print(f"[{time.time()-t0:5.0f}s]", *a, flush=True)
WALK = 1.33 / 1.3                      # effective straight-line walking speed (m/s)
to_loc = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True)
to_moll = Transformer.from_crs("EPSG:4326", "ESRI:54009", always_xy=True)

grid = pd.read_parquet(OUT / "grid.parquet")
grid["r9"] = [h3.cell_to_parent(c, 9) for c in grid.h3]
orig = pd.DataFrame({"r9": grid.r9.unique()})
orig[["lat", "lon"]] = [h3.cell_to_latlng(c) for c in orig.r9]
orig["x"], orig["y"] = to_loc.transform(orig.lon.values, orig.lat.values)
orig["city"] = orig.r9.map(grid.groupby("r9").city.agg(lambda s: s.mode()[0]))

# ---------------- destination zones and opportunities (GHSL)
lon0, lat0, lon1, lat1 = REGION_BBOX
poly = {"type": "Polygon", "coordinates": [[(lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0)]]}
zones = pd.DataFrame({"z": sorted(h3.geo_to_cells(poly, 7))})
zones[["lat", "lon"]] = [h3.cell_to_latlng(c) for c in zones.z]
zones["x"], zones["y"] = to_loc.transform(zones.lon.values, zones.lat.values)
def ghsl_to_zones(url):
    xs, ys = to_moll.transform([lon0, lon1, lon0, lon1], [lat0, lat0, lat1, lat1])
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/" + url) as src:
            win = from_bounds(min(xs), min(ys), max(xs), max(ys), src.transform).round_offsets().round_lengths()
            a = src.read(1, window=win).astype(float); tr = src.window_transform(win); nod = src.nodata
    if nod is not None: a[a == nod] = 0
    r, c = np.nonzero(a > 0)
    mx, my = rasterio.transform.xy(tr, r, c)
    lon, lat = Transformer.from_crs("ESRI:54009", "EPSG:4326", always_xy=True).transform(mx, my)
    z = [h3.latlng_to_cell(la, lo, 7) for la, lo in zip(lat, lon)]
    return pd.Series(a[r, c]).groupby(np.array(z)).sum()
zones["jobs"] = zones.z.map(ghsl_to_zones(GHSL_VNRES_2020)).fillna(0)     # non-residential volume (m3) as jobs proxy
zones["pop"] = zones.z.map(ghsl_to_zones(GHSL_POP_2020)).fillna(0)
zones = zones[(zones.jobs > 0) | (zones["pop"] > 0)].reset_index(drop=True)
if (RAW / "country.parquet").exists():      # city next to a national border (config: country): only zones on its own side
    from shapely import contains_xy
    own = gpd.read_parquet(RAW / "country.parquet").union_all().buffer(0.005)
    zones = zones[contains_xy(own, zones.lon, zones.lat)].reset_index(drop=True)
log("zones", len(zones), "jobs-volume", f"{zones.jobs.sum():.3g}", "pop", f"{zones['pop'].sum():.3g}")
centre_zone = {k: h3.latlng_to_cell(c["centre"][1], c["centre"][0], 7) for k, c in CITIES.items()}

def times_from_zones(G, zone_nodes, target_nodes, limit):
    """Travel time from every target node TO each zone (Dijkstra on the reversed graph), in minutes."""
    GT = G.T.tocsr(); out = np.full((len(target_nodes), len(zone_nodes)), np.inf)
    for k in range(0, len(zone_nodes), 64):
        D = dijkstra(GT, indices=zone_nodes[k:k + 64], limit=limit)
        out[:, k:k + 64] = D[:, target_nodes].T
    return out / 60

HAS_GTFS = GTFS_ZIP is not None and GTFS_ZIP.exists()
oxy = np.c_[orig.x, orig.y]
if HAS_GTFS:
    # ---------------- GTFS: stops, trips on the reference day, stop_times 06:30–09:30
    z = zipfile.ZipFile(GTFS_ZIP)
    stops = pd.read_csv(z.open("stops.txt"), dtype={"stop_id": str, "parent_station": str}, low_memory=False)
    stops = stops[(stops.location_type == 0) & stops.stop_lon.between(lon0 - .07, lon1 + .07) & stops.stop_lat.between(lat0 - .05, lat1 + .05)]
    stops["x"], stops["y"] = to_loc.transform(stops.stop_lon.values, stops.stop_lat.values)
    cal = pd.read_csv(z.open("calendar_dates.txt"))
    svc = set(cal[(cal.date == GTFS_DATE) & (cal.exception_type == 1)].service_id)
    routes = pd.read_csv(z.open("routes.txt"), dtype={"route_id": str})
    trips = pd.read_csv(z.open("trips.txt"), dtype={"route_id": str, "trip_id": str}, low_memory=False)
    trips = trips[trips.service_id.isin(svc)].merge(routes[["route_id", "route_type"]], on="route_id")
    st = pv.read_csv(z.open("stop_times.txt"), convert_options=pv.ConvertOptions(
        include_columns=["trip_id", "stop_sequence", "stop_id", "arrival_time", "departure_time"],
        column_types={"trip_id": pa.string(), "stop_id": pa.string()})).to_pandas()
    st = st[st.trip_id.isin(set(trips.trip_id)) & st.stop_id.isin(set(stops.stop_id))]
    def secs(s):
        p = s.str.split(":", expand=True).astype(int); return p[0] * 3600 + p[1] * 60 + p[2]
    st["arr"], st["dep"] = secs(st.arrival_time), secs(st.departure_time)
    st = st.drop(columns=["arrival_time", "departure_time"]).merge(trips[["trip_id", "route_id", "direction_id", "route_type", "trip_long_name"]], on="trip_id")
    keep = st.groupby("trip_id").dep.transform(lambda d: ((d >= 6.5 * 3600) & (d <= 9.5 * 3600)).any())
    st = st[keep].sort_values(["trip_id", "stop_sequence"])
    log("stop_times in window", len(st), "trips", st.trip_id.nunique())

    # frequency per line-stop (07:00–09:00), headway and wait
    st["line"] = st.route_id + "|" + st.direction_id.astype(str)
    peak = st[(st.dep >= 7 * 3600) & (st.dep < 9 * 3600)]
    nd = peak.groupby(["stop_id", "line"]).size().rename("n").reset_index()
    nd["wait"] = np.minimum(120 * 60 / nd.n / 2, 15 * 60)
    # ride edges between consecutive stops of a trip
    nx_ = st.groupby("trip_id").shift(-1)
    rides = pd.DataFrame({"a": st.stop_id, "b": nx_.stop_id, "line": st.line, "t": nx_.arr - st.dep}).dropna()
    rides = rides[rides.t >= 0].groupby(["a", "b", "line"]).t.median().reset_index()

    # ---------------- transit graph: stop nodes, line-stop nodes, origin nodes, zone nodes
    S = stops.stop_id.tolist(); sidx = {s: i for i, s in enumerate(S)}
    ls = pd.concat([rides[["a", "line"]].rename(columns={"a": "stop_id"}), rides[["b", "line"]].rename(columns={"b": "stop_id"})]).drop_duplicates()
    ls = ls.merge(nd[["stop_id", "line", "wait"]], on=["stop_id", "line"], how="left")
    ls["wait"] = ls.wait.fillna(15 * 60)                                  # lines that do not run in the 07–09 peak
    lsidx = {k: len(S) + i for i, k in enumerate(zip(ls.stop_id, ls.line))}
    n_o0 = len(S) + len(ls); n_z0 = n_o0 + len(orig); N = n_z0 + len(zones)
    E = []
    E.append(pd.DataFrame({"u": ls.stop_id.map(sidx).values, "v": [lsidx[k] for k in zip(ls.stop_id, ls.line)], "w": ls.wait.values}))   # board
    E.append(pd.DataFrame({"u": [lsidx[k] for k in zip(ls.stop_id, ls.line)], "v": ls.stop_id.map(sidx).values, "w": 0.0}))              # alight
    E.append(pd.DataFrame({"u": [lsidx[k] for k in zip(rides.a, rides.line)], "v": [lsidx[k] for k in zip(rides.b, rides.line)], "w": rides.t.values}))
    sxy = np.c_[stops.x, stops.y]; tree = cKDTree(sxy)
    pairs = np.array(list(tree.query_pairs(400)))
    dd = np.hypot(*(sxy[pairs[:, 0]] - sxy[pairs[:, 1]]).T)
    for a, b in ((0, 1), (1, 0)):
        E.append(pd.DataFrame({"u": pairs[:, a], "v": pairs[:, b], "w": 60 + dd / WALK}))
    oxy = np.c_[orig.x, orig.y]
    acc = tree.query_ball_point(oxy, 1000)
    E.append(pd.DataFrame([(n_o0 + i, j, np.hypot(*(oxy[i] - sxy[j])) / WALK) for i, js in enumerate(acc) for j in js], columns=["u", "v", "w"]))
    stops["z"] = [h3.latlng_to_cell(la, lo, 7) for la, lo in zip(stops.stop_lat, stops.stop_lon)]
    zi = {zz: n_z0 + i for i, zz in enumerate(zones.z)}
    eg = stops[stops.z.isin(zi)]
    E.append(pd.DataFrame({"u": eg.stop_id.map(sidx).values, "v": eg.z.map(zi).values, "w": 300.0}))
    E = pd.concat(E, ignore_index=True)
    G = csr_matrix((E.w.values + 1e-3, (E.u.values, E.v.values)), shape=(N, N))
    log("transit graph", N, "nodes", len(E), "edges")

    Tpt = times_from_zones(G, np.arange(n_z0, N), np.arange(n_o0, n_z0), 75 * 60)
    log("transit times done; median time to own centre:")

else:
    Tpt = np.full((len(orig), len(zones)), np.inf)      # no timetable: public-transport times not computed
    log('no GTFS: public-transport travel times skipped')

# ---------------- car graph (Overture connectors give exact topology)
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
dset = ds.dataset(f"{OVERTURE_BUCKET}/theme=transportation/type=segment/", filesystem=fs, format="parquet")
SPEED = {"motorway": 100, "trunk": 80, "primary": 50, "secondary": 50, "tertiary": 40, "residential": 30,
         "living_street": 15, "unclassified": 40}
bb = (pc.field("bbox", "xmin") < lon1) & (pc.field("bbox", "xmax") > lon0) & (pc.field("bbox", "ymin") < lat1) & (pc.field("bbox", "ymax") > lat0)
local = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").to_crs("EPSG:4326").union_all()
seg = dset.to_table(columns=["class", "connectors", "geometry", "bbox"], filter=bb & (pc.field("subtype") == "road") & pc.field("class").isin(list(SPEED))).to_pandas()
geoms = [wkb.loads(g) for g in seg.geometry]
regional = seg["class"].isin(["motorway", "trunk", "primary", "secondary", "tertiary"]).values
inlocal = np.array([g.intersects(local) for g in geoms])
seg = seg[regional | inlocal]; geoms = [g for g, k in zip(geoms, regional | inlocal) if k]
log("car segments", len(seg))
rows = []
for cls, g, con in zip(seg["class"], geoms, seg.connectors):
    if con is None or len(con) < 2: continue
    gl = gpd.GeoSeries([g], crs="EPSG:4326").to_crs(CRS_LOCAL).iloc[0]; L = gl.length
    cs = sorted([(c["at"], c["connector_id"]) for c in con])
    for (a0, c0), (a1, c1) in zip(cs[:-1], cs[1:]):
        rows.append((c0, c1, (a1 - a0) * L / (SPEED[cls] / 3.6)))
ce = pd.DataFrame(rows, columns=["a", "b", "t"])
cid = {c: i for i, c in enumerate(pd.unique(pd.concat([ce.a, ce.b])))}
# connector coordinates: snap via segment endpoints is costly; use start points of edges from geometry instead
pts = {}
for g, con in zip(geoms, seg.connectors):
    if con is None: continue
    for c in con:
        if c["connector_id"] not in pts:
            p = g.interpolate(c["at"], normalized=True); pts[c["connector_id"]] = (p.x, p.y)
cxy = np.array([to_loc.transform(*pts[c]) for c in cid])
n_c = len(cid); n_co = n_c; n_cz = n_co + len(orig); NC = n_cz + len(zones)
ctree = cKDTree(cxy)
_, on = ctree.query(oxy); _, zn = ctree.query(np.c_[zones.x, zones.y])
u = np.r_[ce.a.map(cid), ce.b.map(cid), n_co + np.arange(len(orig)), zn]
v = np.r_[ce.b.map(cid), ce.a.map(cid), on, n_cz + np.arange(len(zones))]
w = np.r_[ce.t, ce.t, np.full(len(orig), 120.0), np.full(len(zones), 120.0)]       # 2 min to/from the car
GC = csr_matrix((w + 1e-3, (u, v)), shape=(NC, NC))
Tcar = times_from_zones(GC, np.arange(n_cz, NC), np.arange(n_co, n_cz), 60 * 60)
log("car times done")

# ---------------- accessibility measures per origin
dz = np.hypot(oxy[:, :1] - zones.x.values[None], oxy[:, 1:] - zones.y.values[None]) / 1000
donut = dz >= 2.5
J, P = zones.jobs.values[None], zones["pop"].values[None]
res = pd.DataFrame({"r9": orig.r9})
res["jobs_pt45"] = ((Tpt <= 45) & donut) @ zones.jobs.values
res["pop_pt45"] = ((Tpt <= 45) & donut) @ zones["pop"].values
res["jobs_car30"] = ((Tcar <= 30) & donut) @ zones.jobs.values
res["pop_car30"] = ((Tcar <= 30) & donut) @ zones["pop"].values
# gravity market access (quantitative spatial models, e.g. Ahlfeldt et al. 2015; IGC Cities Spatial Model defaults
# theta = 7, epsilon = 0.01/min -> decay 0.07 per minute): commuter market access (jobs) and firm market access (residents)
DECAY = 0.07
for mode, T in (("pt", Tpt), ("car", Tcar)):
    w = np.exp(-DECAY * T) * donut
    res[f"cma_{mode}"] = w @ zones.jobs.values
    res[f"fma_{mode}"] = w @ zones["pop"].values
zcol = {zz: i for i, zz in enumerate(zones.z)}
res["t_centre_pt"] = [Tpt[i, zcol[centre_zone[c]]] for i, c in enumerate(orig.city)]
res["t_centre_car"] = [Tcar[i, zcol[centre_zone[c]]] for i, c in enumerate(orig.city)]
for c in ("t_centre_pt", "t_centre_car"): res[c] = res[c].replace(np.inf, 90).clip(upper=90)

# frequency-weighted stop access and station hierarchy
if HAS_GTFS:
    dep = peak.groupby(["stop_id", "route_type"]).size().unstack(fill_value=0) / 2          # departures per hour, 07–09
    stops = stops.merge(dep, left_on="stop_id", right_index=True, how="left").fillna({k: 0 for k in dep.columns})
    stops["dep_all"] = stops[[c for c in dep.columns]].sum(axis=1)
    near800 = tree.query_ball_point(oxy, 800); near1200 = tree.query_ball_point(oxy, 1200)
    res["dep_all_800"] = [stops.dep_all.values[j].sum() for j in near800]
    res["rail_dep_1200"] = [stops[2].values[j].sum() if 2 in stops else 0 for j in near1200]
    ic_trips = set(st[(st.route_type == 2) & st.trip_long_name.fillna("").str.contains("Intercity", case=False)].stop_id)
    ic = stops[stops.stop_id.isin(ic_trips)]
    res["d_intercity_m"] = cKDTree(np.c_[ic.x, ic.y]).query(oxy)[0] * 1.3
    log("intercity stops", len(ic))

else:
    for k in ('dep_all_800', 'rail_dep_1200', 'd_intercity_m'): res[k] = np.nan

out = grid[["h3", "r9"]].merge(res, on="r9", how="left").drop(columns="r9")
out.to_parquet(OUT / "access_hex.parquet", index=False)
print(out.describe().T[["mean", "50%", "min", "max"]].round(1).to_string())
