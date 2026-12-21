"""Step 3 – satellite-only density from GHSL (for the degradation test).

Reads only the study-area window of two global GHSL rasters (Mollweide, 100 m):
- GHS-BUILT-V 2020: built volume (m3) per 100 m cell
- GHS-BUILT-H ANBH 2018: average net building height (m) per 100 m cell
Each 100 m pixel is split into 4x4 sub-pixels (25 m) and allocated to H3 res-10 cells, so a pixel that
straddles two hexagons is shared between them. Output: data/out/ghsl_hex.parquet
"""
import numpy as np, pandas as pd, geopandas as gpd, h3, rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
from config import OUT, GHSL_V_2020, GHSL_H_2018, PROXY, PROXY_HOSTPORT

grid = pd.read_parquet(OUT / "grid.parquet")
cells = set(grid.h3)
sa = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").to_crs("ESRI:54009")
bx = sa.total_bounds
to_ll = Transformer.from_crs("ESRI:54009", "EPSG:4326", always_xy=True)

def read(url):
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                      GDAL_HTTP_MULTIRANGE="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/" + url) as src:
            win = from_bounds(*bx, src.transform).round_offsets().round_lengths()
            a = src.read(1, window=win).astype("float64"); tr = src.window_transform(win)
            nod = src.nodata
    if nod is not None: a[a == nod] = np.nan
    return a, tr

vol, tr = read(GHSL_V_2020)
hgt, tr2 = read(GHSL_H_2018)
assert tr == tr2 and vol.shape == hgt.shape
print("window", vol.shape)

n = 4; rows, cols = np.indices(vol.shape)
out = []
for i in range(n):
    for j in range(n):
        xs, ys = rasterio.transform.xy(tr, rows.ravel(), cols.ravel(), offset="ul")
        xs = np.asarray(xs) + (j + 0.5) * tr.a / n; ys = np.asarray(ys) + (i + 0.5) * tr.e / n
        lon, lat = to_ll.transform(xs, ys)
        hx = [h3.latlng_to_cell(la, lo, 10) for la, lo in zip(lat, lon)]
        out.append(pd.DataFrame({"h3": hx, "vol": vol.ravel() / n**2, "h": hgt.ravel()}))
df = pd.concat(out); df = df[df.h3.isin(cells)]
# built volume / (net height) = built footprint area -> coverage; volume / storey height -> floor area
df["foot"] = np.where(df.h > 0, df.vol / df.h, 0.0)
g = df.groupby("h3").agg(ghsl_vol=("vol", "sum"), ghsl_foot=("foot", "sum")).reset_index()
g = g.merge(grid[["h3", "cell_area_m2"]], on="h3")
STOREY = 3.0  # assumed floor-to-floor height (m) used to turn volume into floor area
g["ghsl_fsi"] = g.ghsl_vol / STOREY / g.cell_area_m2
g["ghsl_gsi"] = (g.ghsl_foot / g.cell_area_m2).clip(upper=1)
g["ghsl_height"] = np.where(g.ghsl_foot > 0, g.ghsl_vol / g.ghsl_foot, np.nan)
g.drop(columns="cell_area_m2").to_parquet(OUT / "ghsl_hex.parquet", index=False)
print(g.describe().T[["mean", "50%", "max"]])
