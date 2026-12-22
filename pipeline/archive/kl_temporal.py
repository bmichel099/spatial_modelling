"""Building volume per H3 res-10 cell in Kuala Lumpur for an earlier year (Google Open Buildings 2.5D Temporal, same
method as s06b). Run: CITYSET=kl python3 diagnostics/kl_temporal.py 2016  -> data/out_kl/temporal_2016.parquet"""
import sys, json, urllib.request, numpy as np, pandas as pd, geopandas as gpd, h3, rasterio
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from shapely.geometry import box
from pyproj import Transformer
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import OUT, CRS_LOCAL, PROXY_HOSTPORT
YEAR = sys.argv[1]; BUCKET = "https://storage.googleapis.com/open-buildings-temporal-data"; epsg = CRS_LOCAL.split(":")[1]
grid = pd.read_parquet(OUT / "grid.parquet"); cells = set(grid.h3)
sa = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs(CRS_LOCAL).union_all(); tiles = []
for pre_ in ("31", "37"):
    m = json.load(urllib.request.urlopen(f"{BUCKET}/v1/manifests/{pre_}_EPSG_{epsg}_{YEAR}_06_30.json", timeout=120)); pre = m["uriPrefix"].replace("gs://open-buildings-temporal-data", BUCKET)
    for ts in m["tilesets"]:
        for s in ts["sources"]:
            a = s["affineTransform"]; w = s["dimensions"]["width"] * a["scaleX"]; h = s["dimensions"]["height"] * -a["scaleY"]
            if box(a["translateX"], a["translateY"] - h, a["translateX"] + w, a["translateY"]).intersects(sa): tiles.append(f"{pre}{s['uris'][0]}")
to_ll = Transformer.from_crs(CRS_LOCAL, "EPSG:4326", always_xy=True); B = 5
def one(url):
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_CACHEMAX=256), rasterio.open("/vsicurl/" + url) as src:
        f = src.width // 3125; a = src.read(out_shape=(3, src.height // f, src.width // f)).astype("float32"); tr = src.transform * src.transform.scale(f, f)
    a[a < 0] = 0; pres, hgt = a[2], np.minimum(a[1], 100); px = tr.a * -tr.e; foot, vol = pres * px, pres * hgt * px
    H, W = (foot.shape[0] // B) * B, (foot.shape[1] // B) * B
    fs = foot[:H, :W].reshape(H // B, B, W // B, B).sum(axis=(1, 3)); vs = vol[:H, :W].reshape(H // B, B, W // B, B).sum(axis=(1, 3))
    rr, cc = np.nonzero(fs > 0.5); return tr.c + (cc + .5) * B * tr.a, tr.f + (rr + .5) * B * tr.e, fs[rr, cc], vs[rr, cc]
print(YEAR, "tiles", len(tiles), flush=True); parts = []
with ThreadPoolExecutor(6) as ex:
    for k, (xs, ys, fs, vs) in enumerate(ex.map(one, tiles)):
        lon, lat = to_ll.transform(xs, ys); parts.append(pd.DataFrame({"h3": [h3.latlng_to_cell(la, lo, 10) for la, lo in zip(lat, lon)], "foot": fs, "vol": vs}).groupby("h3").sum())
g = pd.concat(parts).groupby(level=0).sum(); g = g[g.index.isin(cells)]
t = grid[["h3"]].merge(g, left_on="h3", right_index=True, how="left").fillna(0.0); t["gfa"] = t.vol / 3
t.to_parquet(OUT / f"temporal_{YEAR}.parquet", index=False); print(YEAR, "done, total GFA Mm2", round(t.gfa.sum() / 1e6, 1), flush=True)
