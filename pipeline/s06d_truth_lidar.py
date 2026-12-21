"""Step 6d – official London check: building heights from Environment Agency lidar on a sample of 1 km tiles.

Why a sample: the national lidar service (WCS) is rate-limited, so London-wide 1 m coverage is impractical here.
The sample is enough to test (a) the global-data "actual" density used for London and (b) the model's predictions.

Method per 1 km British National Grid tile (stratified random sample by distance from the centre):
  nDSM = first-return DSM − DTM (both 1 m composites, Open Government Licence);
  building height = median nDSM inside each Overture footprint (cached by s06c);
  storeys = max(1, height / 3 m), as in s06c; GFA = footprint × storeys; split across H3 res-10 cells by overlap;
  res-9 values are kept only for cells whose seven children lie fully inside a downloaded tile.
Run: CITYSET=ldn python3 s06d_truth_lidar.py   (resumes; already-downloaded tiles are skipped)
Output: data/out_ldn/lidar_check_r9.parquet
"""
import time, json, urllib.request, numpy as np, pandas as pd, geopandas as gpd, h3, shapely, rasterio
from rasterio.features import rasterize
from shapely.geometry import Polygon, box
from pyproj import Transformer
from config import OUT, RAW, CRS_LOCAL, CITIES, PROXY

assert CRS_LOCAL == "EPSG:27700", "run with CITYSET=ldn"
N_PER_RING, RINGS_KM, SEED = 10, [0, 4, 8, 12, 16, 40], 42
BASE = "https://environment.data.gov.uk/spatialdata"
COV = {"dsm": "lidar-composite-digital-surface-model-first-return-dsm-1m/wcs?service=WCS&version=2.0.1&request=GetCoverage"
              "&coverageId=df4e3ec3-315e-48aa-aaaf-b5ae74d7b2bb__Lidar_Composite_Elevation_FZ_DSM_1m",
       "dtm": "lidar-composite-digital-terrain-model-dtm-1m/wcs?service=WCS&version=2.0.1&request=GetCoverage"
              "&coverageId=13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m"}
TILES = RAW / "lidar"; TILES.mkdir(parents=True, exist_ok=True)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({"https": PROXY, "http": PROXY}))
log = lambda *a: print(time.strftime("[%H:%M:%S]"), *a, flush=True)

# 1. sample tiles among built-up res-9 cells, stratified by distance from the centre
grid = pd.read_parquet(OUT / "grid.parquet")
gh = pd.read_parquet(OUT / "ghsl_hex.parquet")[["h3", "ghsl_gsi"]]
grid = grid.merge(gh, on="h3", how="left")
grid["h9"] = [h3.cell_to_parent(x, 9) for x in grid.h3]
built9 = grid.groupby("h9").ghsl_gsi.mean().loc[lambda s: s > 0.15].index
to_bng = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True)
la, lo = np.array([h3.cell_to_latlng(x) for x in built9]).T
ex, ny = to_bng.transform(lo, la)
cx, cy = to_bng.transform(*next(iter(CITIES.values()))["centre"])
t = pd.DataFrame({"e0": (ex // 1000 * 1000).astype(int), "n0": (ny // 1000 * 1000).astype(int)}).value_counts().reset_index(name="n9")
t = t[t.n9 >= 6]  # tiles that are mostly built up
t["d_km"] = np.hypot(t.e0 + 500 - cx, t.n0 + 500 - cy) / 1000
t["ring"] = pd.cut(t.d_km, RINGS_KM, right=False)
sample = t.sample(frac=1, random_state=SEED).groupby("ring", observed=True).head(N_PER_RING)
log("tiles sampled", len(sample), sample.ring.value_counts().sort_index().to_dict())

# 2. download, politely: one request at a time, long back-off when the service says "too many requests"
def fetch(kind, e0, n0, deadline):
    f = TILES / f"{kind}_{e0}_{n0}.tif"
    if f.exists() and f.stat().st_size > 10_000: return f
    url = f"{BASE}/{COV[kind]}&subset=E({e0},{e0 + 1000})&subset=N({n0},{n0 + 1000})&format=image/tiff"
    wait = 300
    while time.time() < deadline:
        try:
            with opener.open(url, timeout=180) as r: data = r.read()
            if data[:2] in (b"II", b"MM"): f.write_bytes(data); time.sleep(5); return f
            log("not a tiff", kind, e0, n0, data[:80])
        except urllib.error.HTTPError as err:
            if err.code != 429: log("HTTP", err.code, kind, e0, n0); return None
            log(f"429 too many requests – waiting {wait // 60} min")
        except Exception as err: log("error", type(err).__name__, str(err)[:80])
        time.sleep(wait); wait = min(wait * 2, 1800)
    return None

deadline = time.time() + 4 * 3600
done = []
for e0, n0 in zip(sample.e0, sample.n0):
    if all(fetch(k, e0, n0, deadline) for k in ("dsm", "dtm")): done.append((e0, n0))
    if time.time() > deadline: break
log("tiles with both layers", len(done), "of", len(sample))
if not done: raise SystemExit("no lidar tiles – service unavailable")

# 3. building heights from nDSM, split into res-10 cells
while not (RAW / "overture_buildings.parquet").exists(): log("waiting for s06c footprints"); time.sleep(120)
time.sleep(30)
bld = gpd.read_parquet(RAW / "overture_buildings.parquet")
polys = gpd.GeoDataFrame({"h3": grid.h3, "h9": grid.h9}, crs="EPSG:4326",
                         geometry=[Polygon([(lo, la) for la, lo in h3.cell_to_boundary(x)]) for x in grid.h3]).to_crs(CRS_LOCAL)
rows, h_rows = [], []
for e0, n0 in done:
    tb = box(e0, n0, e0 + 1000, n0 + 1000)
    with rasterio.open(TILES / f"dsm_{e0}_{n0}.tif") as a, rasterio.open(TILES / f"dtm_{e0}_{n0}.tif") as b:
        dsm, dtm, tr = a.read(1, masked=True), b.read(1, masked=True), a.transform
    nd = (dsm - dtm).filled(np.nan).astype("float32")
    bt = bld.iloc[bld.sindex.query(tb, predicate="intersects")].copy()
    bt["geometry"] = shapely.intersection(bt.geometry.values, tb); bt = bt[bt.area > 10]
    if bt.empty: continue
    lab = rasterize(zip(bt.geometry, range(1, len(bt) + 1)), out_shape=nd.shape, transform=tr, fill=0, dtype="int32")
    m = (lab > 0) & np.isfinite(nd)
    px = pd.DataFrame({"i": lab[m] - 1, "h": nd[m]}).groupby("i").h.agg(["median", "size"])
    bt["h_lidar"] = px["median"].reindex(range(len(bt))).values
    bt["px_share"] = px["size"].reindex(range(len(bt))).fillna(0).values / bt.area.values
    ok = bt.px_share > 0.5
    bt["storeys"] = np.where(ok, np.maximum(1, bt.h_lidar / 3.0), np.nan)
    h_rows.append(pd.DataFrame({"tile": f"{e0}_{n0}", "h_lidar": bt.h_lidar, "num_floors": bt.num_floors, "height": bt.height, "ok": ok}))
    bt = bt[ok]
    pc = polys.iloc[polys.sindex.query(tb, predicate="intersects")]
    pairs = gpd.sjoin(bt[["geometry"]], pc, predicate="intersects")
    ia = shapely.area(shapely.intersection(bt.geometry.loc[pairs.index].values, pc.geometry.loc[pairs.index_right].values))
    sh = ia / bt.geometry.loc[pairs.index].area.values
    rows.append(pd.DataFrame({"h3": pc.h3.loc[pairs.index_right].values, "h9": pc.h9.loc[pairs.index_right].values,
                              "gfa": (bt.area * bt.storeys).loc[pairs.index].values * sh, "foot": bt.area.loc[pairs.index].values * sh,
                              "unmeasured": 0.0}))
    # res-9 cells counted only if all seven children are inside this tile
    inside = pc[pc.geometry.within(tb.buffer(-1))].groupby("h9").size().loc[lambda s: s == 7].index
    rows[-1]["full"] = rows[-1].h9.isin(inside)
    log("tile", e0, n0, "buildings", len(bt), "| median building height", round(float(np.nanmedian(bt.h_lidar)), 1), "m | full res-9 cells", len(inside))

p = pd.concat(rows)
p = p[p.full]
area9 = grid.groupby("h9").cell_area_m2.sum()
g = p.groupby("h9")[["gfa", "foot"]].sum()
g["fsi_lidar"] = g.gfa / area9.reindex(g.index).values
g["gsi_lidar"] = g.foot / area9.reindex(g.index).values
g["storeys_lidar"] = g.gfa / g.foot
g.reset_index().to_parquet(OUT / "lidar_check_r9.parquet", index=False)
hb = pd.concat(h_rows); hb.to_parquet(OUT / "lidar_buildings_sample.parquet", index=False)
log("res-9 cells with lidar truth", len(g), "| median FSI", round(g.fsi_lidar.median(), 2), "| median storeys", round(g.storeys_lidar.median(), 2))
# how well do OpenStreetMap floors and Overture heights agree with lidar where both exist?
hb = hb[hb.ok]
for col, f in (("num_floors", 3.0), ("height", 1.0)):
    s = hb[hb[col] > 0]
    if len(s) > 30: log(f"{col}: n={len(s)}, r(log)={np.corrcoef(np.log(s[col] * f), np.log(s.h_lidar.clip(lower=1)))[0, 1]:.2f}, median ratio lidar/{col}={np.median(s.h_lidar / (s[col] * f)):.2f}")
