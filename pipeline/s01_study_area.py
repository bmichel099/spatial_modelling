"""Step 1 – study areas and H3 grid.

Study area = the GHSL urban centre (GHS-SMOD 2020 class 30, 'urban centre') cluster that contains
the city's historic centre. This is the same 'core urban area' rule we can apply in any country.
Output: data/out/grid.parquet (one row per H3 res-10 cell: h3, city, lon, lat, x, y)
        data/out/study_areas.gpkg (urban-centre polygons and their network buffers)
"""
import numpy as np, geopandas as gpd, pandas as pd, h3, rasterio
from rasterio.windows import from_bounds
from rasterio.features import shapes
from scipy import ndimage
from shapely.geometry import shape, Point
from pyproj import Transformer
from config import CITIES, OUT, RAW, H3_RES, CRS_LOCAL, NETWORK_BUFFER_M, GHSL_SMOD_2020, REGION_BBOX, PROXY, PROXY_HOSTPORT, OVERTURE_BUCKET

def country_area(code):
    import pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc, shapely
    fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
    d = ds.dataset(f"{OVERTURE_BUCKET}/theme=divisions/type=division_area/", filesystem=fs, format="parquet")
    t = d.to_table(columns=["class", "geometry"], filter=(pc.field("country") == code) & (pc.field("subtype") == "country")).to_pandas()
    if (t["class"] == "land").any(): t = t[t["class"] == "land"]
    return gpd.GeoDataFrame(t[["class"]], geometry=shapely.from_wkb(t.geometry.to_numpy()), crs="EPSG:4326")

MOLL = "ESRI:54009"
to_moll = Transformer.from_crs("EPSG:4326", MOLL, always_xy=True)

# 1. Read the GHS-SMOD window around the region (small 1 km raster)
with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
    with rasterio.open("/vsicurl/" + GHSL_SMOD_2020) as src:
        b = REGION_BBOX
        xs, ys = to_moll.transform([b[0], b[2], b[0], b[2]], [b[1], b[1], b[3], b[3]])
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
        win = from_bounds(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), src.transform)
        smod = src.read(1, window=win); tr = src.window_transform(win)

urban_centre = smod == 30
labels, _ = ndimage.label(urban_centre, structure=np.ones((3, 3)))

rows, areas = [], []
for key, c in CITIES.items():
    mx, my = to_moll.transform(*c["centre"])
    col, row = ~tr * (mx, my)
    lab = labels[int(row), int(col)]
    assert lab > 0, f"{key}: centre point not inside a GHSL urban centre"
    poly = [shape(g) for g, v in shapes((labels == lab).astype("uint8"), transform=tr) if v == 1]
    geom = gpd.GeoSeries(poly, crs=MOLL).union_all()
    areas.append({"city": key, "geometry": geom})

sa = gpd.GeoDataFrame(areas, crs=MOLL).to_crs(CRS_LOCAL)
# Very large urban centres (Tokyo-Yokohama, New York-New Jersey) are clipped to a circle around the centre
# (config: max_radius_km) to keep compute comparable with London.
_loc = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True)
sa["geometry"] = [g.intersection(Point(*_loc.transform(*CITIES[k]["centre"])).buffer(CITIES[k]["max_radius_km"] * 1000))
                  if CITIES[k].get("max_radius_km") else g for k, g in zip(sa.city, sa.geometry)]
# Urban centres that cross a national border (config: country) are clipped to the city's own country (Overture divisions).
for k, c in CITIES.items():
    if c.get("country"):
        land = country_area(c["country"]); land.to_parquet(RAW / "country.parquet")
        sa.loc[sa.city == k, "geometry"] = sa.loc[sa.city == k, "geometry"].intersection(land.to_crs(CRS_LOCAL).union_all())
sa["area_km2"] = sa.area / 1e6
buf = sa.copy(); buf["geometry"] = sa.buffer(NETWORK_BUFFER_M)
sa.to_file(OUT / "study_areas.gpkg", layer="urban_centre", driver="GPKG")
buf.to_file(OUT / "study_areas.gpkg", layer="network_buffer", driver="GPKG")
print(sa[["city", "area_km2"]])

# 2. H3 res-10 cells whose centre falls inside each urban centre
for _, r in sa.to_crs("EPSG:4326").iterrows():
    cells = h3.geo_to_cells(r.geometry.__geo_interface__, H3_RES)
    for cell in cells:
        lat, lon = h3.cell_to_latlng(cell)
        rows.append((cell, r.city, lon, lat))
grid = pd.DataFrame(rows, columns=["h3", "city", "lon", "lat"])
x, y = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True).transform(grid.lon.values, grid.lat.values)
grid["x"], grid["y"] = x, y
# Where one urban centre holds two city centres (Rotterdam and Den Haag merge into one GHSL
# urban centre), give each cell to the nearer city centre.
to_loc = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True)
cxy = {k: to_loc.transform(*c["centre"]) for k, c in CITIES.items()}
grid["d_centre"] = [((xx - cxy[c][0])**2 + (yy - cxy[c][1])**2) ** 0.5 for xx, yy, c in zip(grid.x, grid.y, grid.city)]
grid = grid.sort_values("d_centre").drop_duplicates("h3").drop(columns="d_centre")
grid["cell_area_m2"] = [h3.cell_area(c, unit="m^2") for c in grid.h3]
grid.to_parquet(OUT / "grid.parquet", index=False)
print(grid.groupby("city").size())
