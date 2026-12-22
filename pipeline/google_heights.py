"""Google Open Buildings 2.5D Temporal (2023), read from the public bucket without an account.

tiles(area): URLs of the tiles that touch an area (in the city's UTM zone); empty where Google has no data
(it covers Africa, South and South-East Asia, Latin America and the Caribbean).
read(url): building presence (0-1) and height (m, 0-100) at the effective 4 m resolution, and the transform.
building_heights(gdf): mean height (m) of each building footprint, NaN where Google sees no building.
"""
import json, urllib.request, numpy as np, rasterio
from rasterio.features import rasterize
from shapely.geometry import box
from config import CRS_LOCAL, PROXY_HOSTPORT

BUCKET = "https://storage.googleapis.com/open-buildings-temporal-data"
API = "https://storage.googleapis.com/storage/v1/b/open-buildings-temporal-data/o"

def tiles(area, year=2023):
    names, tok = [], None
    while True:
        u = f"{API}?prefix=v1/manifests/&maxResults=1000&fields=items(name),nextPageToken" + (f"&pageToken={tok}" if tok else "")
        d = json.load(urllib.request.urlopen(u, timeout=60)); names += [i["name"] for i in d.get("items", [])]; tok = d.get("nextPageToken")
        if not tok: break
    out = []
    for n in [n for n in names if f"EPSG_{CRS_LOCAL.split(':')[1]}_{year}" in n]:
        m = json.load(urllib.request.urlopen(f"{BUCKET}/{n}", timeout=120)); pre = m["uriPrefix"].replace("gs://open-buildings-temporal-data", BUCKET)
        for ts in m["tilesets"]:
            for s in ts["sources"]:
                a = s["affineTransform"]; w = s["dimensions"]["width"] * a["scaleX"]; h = s["dimensions"]["height"] * -a["scaleY"]
                if box(a["translateX"], a["translateY"] - h, a["translateX"] + w, a["translateY"]).intersects(area): out.append(f"{pre}{s['uris'][0]}")
    return out

def read(url):
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        with rasterio.open("/vsicurl/" + url) as src:
            f = src.width // 3125                                    # 0.5 m -> 4 m
            a = src.read(out_shape=(3, src.height // f, src.width // f)).astype("float32"); tr = src.transform * src.transform.scale(f, f)
    a[a < 0] = 0
    return a[2], np.minimum(a[1], 100), tr

def building_heights(bg):
    num, den = np.zeros(len(bg)), np.zeros(len(bg)); b = bg.bounds.to_numpy(); c = bg.geometry.centroid
    for url in tiles(box(*bg.total_bounds)):
        pres, hgt, tr = read(url); H, W = pres.shape
        x0, y1 = tr.c, tr.f; x1, y0 = x0 + W * tr.a, y1 + H * tr.e
        i = np.where((b[:, 0] < x1) & (b[:, 2] > x0) & (b[:, 1] < y1) & (b[:, 3] > y0))[0]
        if len(i) == 0: continue
        ids = rasterize(((g, k + 1) for g, k in zip(bg.geometry.values[i], i)), out_shape=(H, W), transform=tr, dtype="int32").ravel()
        ok = ids > 0; w = np.where(pres.ravel()[ok] >= 0.2, pres.ravel()[ok], 0)
        num += np.bincount(ids[ok] - 1, weights=w * hgt.ravel()[ok], minlength=len(bg)); den += np.bincount(ids[ok] - 1, weights=w, minlength=len(bg))
        cc = ((c.x.to_numpy()[i] - x0) / tr.a).astype(int); rr = ((c.y.to_numpy()[i] - y1) / tr.e).astype(int)     # small buildings: centre pixel
        s = (cc >= 0) & (cc < W) & (rr >= 0) & (rr < H) & (den[i] == 0); j, p = i[s], pres[rr[s], cc[s]]; p = np.where(p >= 0.2, p, 0)
        num[j] += p * hgt[rr[s], cc[s]]; den[j] += p
    return np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)

if __name__ == "__main__":                    # CITYSET=sgp python3 google_heights.py -> height per building of buildings_full.parquet
    import warnings, geopandas as gpd, pandas as pd
    from config import OUT, RAW
    warnings.filterwarnings("ignore")
    if tiles(gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs(CRS_LOCAL).union_all()):
        bg = gpd.read_parquet(RAW / "buildings_full.parquet", columns=["geometry"]).to_crs(CRS_LOCAL)
        h = building_heights(bg)
        pd.DataFrame({"google_h": h.astype("float32")}).to_parquet(RAW / "google_h.parquet")
        print("Google sees", round(float(np.isfinite(h).mean()), 2), "of", len(h), "buildings")
    else:
        print("Google has no heights here")
