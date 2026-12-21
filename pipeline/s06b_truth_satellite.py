"""Step 6b – satellite ground truth for cities without official building data (e.g. Kuala Lumpur).

Google Open Buildings 2.5D Temporal (2023; 0.5 m tiles read at their 4 m effective resolution through the files'
overviews): building presence (0–1) and building height (m, capped at 100 m). Per 4 m pixel:
  footprint = presence × 16 m²; volume = presence × height × 16 m².
Summed to H3 res-10 cells: FSI = volume / 3 m / cell area (same storey assumption as for GHSL),
coverage = footprint / cell area, height = volume / footprint.
Presence is an uncalibrated model confidence, so coverage is approximate; heights above 100 m are cut off.
Masks (large water, parks) as for the Dutch cities. No land-use information.
Output: data/out_<city>/hex_truth.parquet (same columns as the Dutch file where they exist)
"""
import json, urllib.request, numpy as np, pandas as pd, geopandas as gpd, h3, rasterio
from shapely.geometry import Polygon, box
from pyproj import Transformer
from config import OUT, RAW, CRS_LOCAL, PROXY_HOSTPORT

YEAR = 2023
BUCKET = "https://storage.googleapis.com/open-buildings-temporal-data"
grid = pd.read_parquet(OUT / "grid.parquet")
sa = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs(CRS_LOCAL).union_all()
epsg = CRS_LOCAL.split(":")[1]

# tiles from the manifests for this UTM zone and year
names, tok = [], None
while True:
    u = f"{BUCKET.replace('storage.googleapis.com', 'storage.googleapis.com/storage/v1/b')}/o?prefix=v1/manifests/&maxResults=1000&fields=items(name),nextPageToken" + (f"&pageToken={tok}" if tok else "")
    d = json.load(urllib.request.urlopen(u, timeout=60)); names += [i["name"] for i in d.get("items", [])]; tok = d.get("nextPageToken")
    if not tok: break
tiles = []
for n in [n for n in names if f"EPSG_{epsg}_{YEAR}" in n]:
    m = json.load(urllib.request.urlopen(f"{BUCKET}/{n}", timeout=120)); pre = m["uriPrefix"].replace("gs://open-buildings-temporal-data", BUCKET)
    for ts in m["tilesets"]:
        for s in ts["sources"]:
            a = s["affineTransform"]; w = s["dimensions"]["width"] * a["scaleX"]; h = s["dimensions"]["height"] * -a["scaleY"]
            if box(a["translateX"], a["translateY"] - h, a["translateX"] + w, a["translateY"]).intersects(sa):
                tiles.append(f"{pre}{s['uris'][0]}")
print("tiles", len(tiles), flush=True)

to_ll = Transformer.from_crs(CRS_LOCAL, "EPSG:4326", always_xy=True)
cells = set(grid.h3); parts = []
with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
    for k, url in enumerate(tiles):
        with rasterio.open("/vsicurl/" + url) as src:
            f = src.width // 3125                                    # 0.5 m -> 4 m
            a = src.read(out_shape=(3, src.height // f, src.width // f)).astype("float32"); tr = src.transform * src.transform.scale(f, f)
        a[a < 0] = 0
        pres, hgt = a[2], np.minimum(a[1], 100)
        px = tr.a * -tr.e
        foot, vol = pres * px, pres * hgt * px
        B = 5                                                         # 4 m -> 20 m blocks before indexing
        H, W = (foot.shape[0] // B) * B, (foot.shape[1] // B) * B
        fs = foot[:H, :W].reshape(H // B, B, W // B, B).sum(axis=(1, 3)); vs = vol[:H, :W].reshape(H // B, B, W // B, B).sum(axis=(1, 3))
        rr, cc = np.nonzero(fs > 0.5)
        xs = tr.c + (cc + 0.5) * B * tr.a; ys = tr.f + (rr + 0.5) * B * tr.e
        lon, lat = to_ll.transform(xs, ys)
        hx = [h3.latlng_to_cell(la, lo, 10) for la, lo in zip(lat, lon)]
        parts.append(pd.DataFrame({"h3": hx, "foot": fs[rr, cc], "vol": vs[rr, cc]}))
        print(f"tile {k + 1}/{len(tiles)}: {len(rr)} built 20 m blocks", flush=True)
p = pd.concat(parts); p = p[p.h3.isin(cells)]
g = p.groupby("h3")[["foot", "vol"]].sum()
t = grid.merge(g, left_on="h3", right_index=True, how="left").fillna({"foot": 0.0, "vol": 0.0})
t["gfa"] = t.vol / 3.0; t["fsi"] = t.gfa / t.cell_area_m2; t["gsi"] = (t.foot / t.cell_area_m2).clip(upper=1)
t["height"] = np.where(t.foot > 0, t.vol / t.foot, np.nan); t["storeys"] = t.height / 3.0
t["main_use"] = "unknown"; t["year_med"] = np.nan; t["h_p90"] = np.nan

polys = gpd.GeoDataFrame({"h3": t.h3}, geometry=[Polygon([(lo, la) for la, lo in h3.cell_to_boundary(c)]) for c in t.h3], crs="EPSG:4326").to_crs(CRS_LOCAL)
for name in ("water", "parks"):
    m = gpd.read_parquet(RAW / f"overture_{name}.parquet")[["geometry"]].dissolve()
    inter = gpd.overlay(polys, m, how="intersection", keep_geom_type=True)
    t[f"{name}_share"] = t.h3.map(inter.assign(a=inter.area).groupby("h3").a.sum()).fillna(0) / t.cell_area_m2
t = t.merge(pd.read_parquet(OUT / "ghsl_hex.parquet"), on="h3", how="left")
t.drop(columns=["vol"]).to_parquet(OUT / "hex_truth.parquet", index=False)
m = (t.gsi > .05) & (t.water_share < .5) & (t.parks_share < .5)
print("built hexagons", int(m.sum()), "| median FSI", round(t.fsi[m].median(), 2), "| median GHSL FSI", round(t.ghsl_fsi[m].median(), 2),
      "| median coverage", round(t.gsi[m].median(), 2), "vs GHSL", round(t.ghsl_gsi[m].median(), 2),
      "| rank correlation with GHSL", round(t[m][["fsi", "ghsl_fsi"]].corr(method="spearman").iloc[0, 1], 2))
