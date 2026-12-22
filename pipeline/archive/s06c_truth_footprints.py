"""Step 6c – ground truth from building footprints for cities without official data or Google coverage (Dubai, Riyadh).

Footprints: Overture buildings (OpenStreetMap + Microsoft ML footprints).
Storeys per building: OpenStreetMap/Overture floor count where present; else height ÷ 3 m where a height is present;
else the GHSL average net building height (2018, 100 m cell at the building's centroid) ÷ 3 m. GFA = footprint × storeys.
Where Google Open Buildings 2.5D has data (v1.0: Kuala Lumpur, Manila, Singapore) its 4 m heights replace the GHSL average:
against known floor counts in Singapore they correlate at 0.87 per building, GHSL at 0.17 (diagnostics/building_height_check.py).
Google heights are turned into storeys with a storey height taken from the city's own buildings with known floor counts
(3 m if there are fewer than 500); a footprint in which Google sees no building counts as one storey.
Buildings are split across H3 res-10 cells by footprint overlap.
Run with CITYSET=nl to check the method against official Dutch data (writes hex_truth_footprint.parquet instead).
Output: data/out_<set>/hex_truth.parquet
"""
import os, numpy as np, pandas as pd, geopandas as gpd, h3, shapely, rasterio, pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc
from rasterio.windows import from_bounds
from shapely.geometry import Polygon, box
from pyproj import Transformer
from config import OUT, RAW, CRS_LOCAL, CITYSET, OVERTURE_BUCKET, PROXY, PROXY_HOSTPORT, GHSL_H_2018
from google_heights import tiles, building_heights

grid = pd.read_parquet(OUT / "grid.parquet")
sa = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs("EPSG:4326")
b = sa.total_bounds
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
d = ds.dataset(f"{OVERTURE_BUCKET}/theme=buildings/type=building/", filesystem=fs, format="parquet")
f = (pc.field("bbox", "xmin") < b[2]) & (pc.field("bbox", "xmax") > b[0]) & (pc.field("bbox", "ymin") < b[3]) & (pc.field("bbox", "ymax") > b[1])
t = d.to_table(columns=["geometry", "height", "num_floors"], filter=f).to_pandas()
bg = gpd.GeoDataFrame(t.drop(columns="geometry"), geometry=shapely.from_wkb(t.geometry.values), crs="EPSG:4326")
bg = bg[bg.geom_type.isin(["Polygon", "MultiPolygon"])].to_crs(CRS_LOCAL)
bg["geometry"] = shapely.make_valid(bg.geometry.values); bg = bg[bg.area > 10].reset_index(drop=True)
bg[["geometry", "height", "num_floors"]].to_parquet(RAW / "overture_buildings.parquet")  # reused by s06d (lidar check)
print("buildings", len(bg), "| with floors", round(bg.num_floors.notna().mean(), 3), "| with height", round(bg.height.notna().mean(), 3), flush=True)

# GHSL net height at each building centroid
cen = bg.geometry.centroid
mx, my = Transformer.from_crs(CRS_LOCAL, "ESRI:54009", always_xy=True).transform(cen.x.values, cen.y.values)
with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
    with rasterio.open("/vsicurl/" + GHSL_H_2018) as src:
        w = from_bounds(mx.min() - 200, my.min() - 200, mx.max() + 200, my.max() + 200, src.transform).round_offsets().round_lengths()
        a = src.read(1, window=w).astype(float); tr = src.window_transform(w)
r, c = rasterio.transform.rowcol(tr, mx, my)
ghsl_h = a[np.clip(r, 0, a.shape[0] - 1), np.clip(c, 0, a.shape[1] - 1)]
sat, sat_src = np.maximum(1, ghsl_h / 3.0), "ghsl"
if os.environ.get("GOOGLE", "1") == "1" and tiles(box(*bg.total_bounds)):
    gh = building_heights(bg); k = (bg.num_floors > 0).to_numpy() & np.isfinite(gh); A_ = bg.area.to_numpy()
    sh = float(np.clip((gh[k] * A_[k]).sum() / (bg.num_floors[k] * A_[k]).sum(), 2.5, 5)) if k.sum() >= 500 else 3.0
    print(f"Google heights: {np.isfinite(gh).mean():.2f} of buildings, storey height {sh:.2f} m from {int(k.sum())} buildings with floor counts", flush=True)
    sat, sat_src = np.maximum(1, np.nan_to_num(gh, nan=0) / sh), "google"
storeys = np.where(bg.num_floors > 0, bg.num_floors, np.where(bg.height > 0, bg.height / 3.0, sat))
bg["storeys"] = np.maximum(1, np.nan_to_num(storeys, nan=1.0)); bg["src"] = np.select([bg.num_floors > 0, bg.height > 0], ["floors", "height"], sat_src)
bg["gfa"] = bg.area * bg.storeys; bg["foot"] = bg.area

polys = gpd.GeoDataFrame({"h3": grid.h3}, geometry=[Polygon([(lo, la) for la, lo in h3.cell_to_boundary(x)]) for x in grid.h3], crs="EPSG:4326").to_crs(CRS_LOCAL)
pairs = gpd.sjoin(bg[["geometry"]], polys, predicate="intersects")[["index_right"]]
ia = shapely.area(shapely.intersection(bg.geometry.values[pairs.index.values], polys.geometry.values[pairs.index_right.values]))
share = ia / bg.geometry.area.values[pairs.index.values]
pieces = pd.DataFrame({"h3": polys.h3.values[pairs.index_right.values], "gfa": bg.gfa.values[pairs.index.values] * share,
                       "foot": bg.foot.values[pairs.index.values] * share, "hv": (bg.storeys.values * 3.0 * bg.foot.values)[pairs.index.values] * share})
g = pieces.groupby("h3")[["gfa", "foot", "hv"]].sum()
out = grid.merge(g, left_on="h3", right_index=True, how="left").fillna({"gfa": 0.0, "foot": 0.0, "hv": 0.0})
out["fsi"] = out.gfa / out.cell_area_m2; out["gsi"] = (out.foot / out.cell_area_m2).clip(upper=1)
out["height"] = np.where(out.foot > 0, out.hv / out.foot, np.nan); out["storeys"] = np.where(out.foot > 0, out.gfa / out.foot, np.nan)
out["main_use"] = "unknown"; out["year_med"] = np.nan; out["h_p90"] = np.nan
for name in ("water", "parks"):
    m = gpd.read_parquet(RAW / f"overture_{name}.parquet").to_crs(CRS_LOCAL)[["geometry"]].dissolve()
    inter = gpd.overlay(polys, m, how="intersection", keep_geom_type=True)
    out[f"{name}_share"] = out.h3.map(inter.assign(a=inter.area).groupby("h3").a.sum()).fillna(0) / out.cell_area_m2
out = out.drop(columns="hv").merge(pd.read_parquet(OUT / "ghsl_hex.parquet"), on="h3", how="left")
out.to_parquet(OUT / os.environ.get("TRUTH_FILE", "hex_truth_footprint.parquet" if CITYSET == "nl" else "hex_truth.parquet"), index=False)
print("storey source shares:", bg.groupby("src").gfa.sum().div(bg.gfa.sum()).round(3).to_dict())
mm = (out.gsi > .05) & (out.water_share < .5) & (out.parks_share < .5)
print("built hexagons", int(mm.sum()), "| median FSI", round(out.fsi[mm].median(), 2), "| median GHSL FSI", round(out.ghsl_fsi[mm].median(), 2), "| median coverage", round(out.gsi[mm].median(), 2))
