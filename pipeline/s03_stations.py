"""Step 3 – public-transport stops by type: train, metro, tram, bus.

1. Interchanges count for every type they serve: a station tagged train and subway (e.g. Amsterdam Amstel) is both a
   train station and a metro station.
2. Street-running light rail counts as tram.
3. Only open stations count. Planned, unfinished and closed stations are in OpenStreetMap too, but without a working
   track: a train or metro stop with no passenger track within 150 m is left out, or becomes tram when tram track is there.

Methodology: metro = subway, light metro, monorail (segregated); tram = tram, street-running light rail, BRT.
OpenStreetMap's "light rail" tag covers both: Kuala Lumpur's elevated LRT and London's DLR (segregated light metro)
as well as Sydney's or The Hague's street-running light rail.
Rule here, worldwide: a stop classed as metro becomes tram when there is no subway or monorail track within 150 m and
at least half of the light-rail / tram track within 150 m runs at ground level along a street (rail sample points
within 12 m of a road centreline, not on a bridge or in a tunnel; Overture rail_flags).
Output: data/raw_<set>/overture_transit.parquet      Run (after s02): CITYSET=rom python3 s03_stations.py
"""
import numpy as np, pandas as pd, geopandas as gpd, shapely, pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc
from scipy.spatial import cKDTree
from shapely import wkb
from config import OUT, RAW, CRS_LOCAL, OVERTURE_BUCKET, PROXY, KEEP_METRO

buf = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer")
area = buf.union_all()
b = buf.to_crs("EPSG:4326").total_bounds
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
bf = (pc.field("bbox", "xmin") < b[2]) & (pc.field("bbox", "xmax") > b[0]) & (pc.field("bbox", "ymin") < b[3]) & (pc.field("bbox", "ymax") > b[1])

# 1. stops and the types they serve (several types per stop where tagged)
def modes(c, t):
    sts = set(str(t.get("station", "")).split(";"))
    if "freight" in sts: return []
    out = []
    if c == "subway_station" or sts & {"subway", "light_rail", "monorail"} or t.get("subway") == "yes" \
            or t.get("monorail") == "yes" or (t.get("light_rail") == "yes" and t.get("tram") != "yes"):
        out.append("metro")
    if c in ("railway_station", "railway_halt") and (not out or t.get("train") == "yes" or "train" in sts):
        out.append("rail")
    if t.get("tram") == "yes" or "tram" in sts: out.append("tram")
    if c in ("bus_station", "bus_stop") or t.get("bus") == "yes": out.append("bus")
    return out
di = ds.dataset(f"{OVERTURE_BUCKET}/theme=base/type=infrastructure/", filesystem=fs, format="parquet")
ti = di.to_table(columns=["class", "names", "source_tags", "geometry"], filter=bf & (pc.field("subtype") == "transit")).to_pandas()
inf = gpd.GeoDataFrame(ti.drop(columns="geometry"), geometry=[wkb.loads(x) for x in ti.geometry], crs="EPSG:4326").to_crs(CRS_LOCAL)
inf = inf[inf.intersects(area)]
inf["mode"] = [modes(c, dict(t) if t is not None else {}) for c, t in zip(inf["class"], inf.source_tags)]
inf["name"] = inf.names.apply(lambda x: x["primary"] if x is not None else None)
st = inf[inf["mode"].map(len) > 0].explode("mode")[["class", "mode", "name", "geometry"]].reset_index(drop=True)
st["geometry"] = st.geometry.representative_point()
st = gpd.GeoDataFrame(st, geometry="geometry", crs=CRS_LOCAL)
print("stop points by type (interchanges counted for each type):", st.groupby("mode").size().to_dict(), flush=True)

d = ds.dataset(f"{OVERTURE_BUCKET}/theme=transportation/type=segment/", filesystem=fs, format="parquet")
f = bf & (pc.field("subtype") == "rail") & pc.field("class").isin(["light_rail", "tram", "subway", "monorail", "standard_gauge", "narrow_gauge", "funicular"])
t = d.to_table(columns=["class", "rail_flags", "geometry"], filter=f).to_pandas()
rail = gpd.GeoDataFrame(t[["class", "rail_flags"]], geometry=[wkb.loads(x) for x in t.geometry], crs="EPSG:4326").to_crs(CRS_LOCAL)
rail = rail[rail.geom_type == "LineString"].reset_index(drop=True)

# only open stations: working passenger track within 150 m (tracks being built or taken up have no class in Overture)
def beside(classes, metres=150):
    lines = rail.geometry[rail["class"].isin(classes)].to_numpy()
    out = np.zeros(len(st), bool)
    if len(lines):
        out[shapely.STRtree(lines).query(st.geometry.to_numpy(), predicate="dwithin", distance=metres)[0]] = True
    return out
no_track = st["mode"].isin(["rail", "metro"]) & ~beside(["subway", "light_rail", "monorail", "standard_gauge", "narrow_gauge"])
is_tram = no_track & beside(["tram", "funicular"])
print(f"train and metro points without working track: {no_track.sum()}, of which tram: {is_tram.sum()} |",
      sorted(st.name[no_track & ~is_tram].dropna().unique())[:40])
st.loc[is_tram, "mode"] = "tram"
st = st[~no_track | is_tram].reset_index(drop=True)

def separated(flags):          # list of (from, to) fractions on a bridge or in a tunnel
    out = []
    for r in (flags if flags is not None else []):
        if any(v in ("is_bridge", "is_tunnel") for v in r["values"]):
            out.append((0.0, 1.0) if r.get("between") is None else tuple(r["between"]))
    return out
heavy = rail[rail["class"].isin(["subway", "monorail"])]
light = rail[rail["class"].isin(["light_rail", "tram"])].reset_index(drop=True)

# light-rail / tram track sampled every 10 m: at ground level along a street, or not
L = light.length.to_numpy(); n = np.maximum(1, np.ceil(L / 10).astype(int))
gi = np.repeat(np.arange(len(light)), n); fr = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + 0.5) / np.repeat(n, n)      # also when a city has none
sep = np.zeros(len(gi), bool); start = np.r_[0, np.cumsum(n)]
for i, iv in enumerate(light.rail_flags.map(separated)):
    if iv:
        sl = slice(start[i], start[i + 1])
        sep[sl] = np.any([(fr[sl] >= a0) & (fr[sl] <= a1) for a0, a1 in iv], axis=0)
pts = shapely.line_interpolate_point(light.geometry.to_numpy()[gi], fr, normalized=True)
px, py = shapely.get_x(pts), shapely.get_y(pts)
roads = gpd.read_parquet(RAW / "overture_roads.parquet")
roads = roads[roads["class"] != "motorway"]
RL = roads.length.to_numpy(); rn = np.maximum(1, np.ceil(RL / 8).astype(int))
rgi = np.repeat(np.arange(len(roads)), rn); rfr = (np.concatenate([np.arange(k) for k in rn]) + 0.5) / np.repeat(rn, rn)
rp = shapely.line_interpolate_point(roads.geometry.to_numpy()[rgi], rfr, normalized=True)
on_street = (cKDTree(np.c_[shapely.get_x(rp), shapely.get_y(rp)]).query(np.c_[px, py], distance_upper_bound=12)[0] < 12) & ~sep
track = cKDTree(np.c_[px, py])
heavy_pts = shapely.line_interpolate_point(heavy.geometry.to_numpy()[np.repeat(np.arange(len(heavy)), 20)],
                                           np.tile(np.linspace(0, 1, 20), len(heavy)), normalized=True) if len(heavy) else None
heavy_tree = cKDTree(np.c_[shapely.get_x(heavy_pts), shapely.get_y(heavy_pts)]) if len(heavy) else None

cand = np.where(st["mode"] == "metro")[0]
xy = np.c_[st.geometry.x.to_numpy()[cand], st.geometry.y.to_numpy()[cand]]
near = track.query_ball_point(xy, 150) if len(light) else [[] for _ in cand]
has_heavy = (np.array([len(x) > 0 for x in heavy_tree.query_ball_point(xy, 150)]) if heavy_tree is not None
             else np.zeros(len(cand), bool))
share = np.array([on_street[k].mean() if len(k) else np.nan for k in near])
to_tram = ~has_heavy & (share >= 0.5)
if KEEP_METRO:                 # named data corrections (config.py): every stop point within 200 m of the station
    named = st.name.iloc[cand].fillna("").str.startswith(tuple(KEEP_METRO)).to_numpy()
    to_tram &= ~(cKDTree(xy[named]).query(xy)[0] < 200)
st.loc[st.index[cand[to_tram]], "mode"] = "tram"
st.to_parquet(RAW / "overture_transit.parquet")
ch = st.iloc[cand[to_tram]]
print(f"rail segments: {len(heavy)} subway/monorail, {len(light)} light rail/tram | metro points re-classed as tram: "
      f"{len(ch)} of {len(cand)}", flush=True)
print("examples:", sorted(ch.name.dropna().unique())[:25])
kept = st.iloc[cand[~to_tram & (share > 0)]]
print("light-rail stops kept as metro (segregated):", sorted(kept.name.dropna().unique())[:25])
print(st.groupby("mode").size().to_dict())
