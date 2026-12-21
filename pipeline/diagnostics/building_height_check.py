"""How good are satellite heights per building? Compares GHSL (100 m) and Google 2.5D (4 m) with known floor counts from
OpenStreetMap / Overture. Run: CITYSET=sgp python3 diagnostics/building_height_check.py"""
import sys, warnings; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, geopandas as gpd, rasterio, shapely
from rasterio.windows import from_bounds
from pyproj import Transformer
from config import OUT, RAW, CRS_LOCAL, CITYSET, PROXY_HOSTPORT, GHSL_H_2018
from google_heights import building_heights
bg = gpd.read_parquet(RAW / "overture_buildings.parquet"); sa = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs(CRS_LOCAL).union_all()
c = bg.geometry.centroid; k = shapely.contains_xy(sa, c.x, c.y); bg = bg[k].reset_index(drop=True); c = c[k]
mx, my = Transformer.from_crs(CRS_LOCAL, "ESRI:54009", always_xy=True).transform(c.x.values, c.y.values)
with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
    with rasterio.open("/vsicurl/" + GHSL_H_2018) as src:
        w = from_bounds(mx.min() - 200, my.min() - 200, mx.max() + 200, my.max() + 200, src.transform).round_offsets().round_lengths(); a = src.read(1, window=w).astype(float); tr = src.window_transform(w)
r, q = rasterio.transform.rowcol(tr, mx, my); gh = a[np.clip(r, 0, a.shape[0] - 1), np.clip(q, 0, a.shape[1] - 1)] / 3
go = building_heights(bg) / 3; A = bg.area.to_numpy(); fl = bg.num_floors.fillna(0).to_numpy(); kn = fl > 0
d = pd.DataFrame({"floors": fl, "ghsl": np.maximum(1, gh), "google": np.maximum(1, go), "A": A})[kn & np.isfinite(go)]
print(CITYSET, "buildings", len(bg), "with floors", int(kn.sum()), "| seen by Google", round(np.isfinite(go).mean(), 2), "of footprint", round(A[np.isfinite(go)].sum() / A.sum(), 2))
print(d.groupby(pd.cut(d.floors, [0, 2, 4, 8, 12, 20, 30, 100])).agg(n=("A", "size"), floors=("floors", "mean"), ghsl=("ghsl", "mean"), google=("google", "mean")).round(1).to_string())
for s in ("ghsl", "google"): print(s, "corr of logs", round(np.corrcoef(np.log(d.floors), np.log(d[s]))[0, 1], 2), "| known GFA ratio", round((d[s] * d.A).sum() / (d.floors * d.A).sum(), 2))
kn2 = kn | (bg.height.fillna(0).to_numpy() > 0); st = np.where(kn, fl, bg.height.fillna(0) / 3)
f = lambda z: (A * np.where(kn2, st, np.maximum(1, np.nan_to_num(z, nan=1)))).sum() / 1e6
print("total GFA (million m2): known floors + GHSL", round(f(gh)), "| known floors + Google", round(f(np.where(np.isfinite(go), go, gh))), "| known part", round((A * st)[kn2].sum() / 1e6))
