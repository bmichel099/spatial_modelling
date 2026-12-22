"""Step 9 – measurements per building for the floor-count model (s10).

Which measurements: the outline, the outlines around it, the building class and satellite heights, following Stipek et al. 2024
(https://doi.org/10.1038/s41598-024-66467-2) and LandScan Mosaic (https://doi.org/10.1038/s41598-025-28125-z).
Drivers of the density model (streets, stations, amenities, main roads, distance to the centre) are left out, see s10.

A       outline area, m2                               la      log of A
ipq     compactness, 1 = circle                        nv      number of corners
short, long  sides of the enclosing rectangle          rect    share of that rectangle covered
nn      distance to the nearest building               cls     building class (CLASS, SUBTYPE below)
ml      1 = outline drawn by machine (not OpenStreetMap)
n, cov, ml, big + 50/100/250/500 m  neighbours: number, coverage, mean log area, share above 500 m2
rel100, rel500  own log area minus that of the neighbours
gh, gh3, gh9, ghx  GHSL mean height: own 100 m pixel, 300 m and 900 m average, highest pixel around
vh, v3  GHSL built volume per m2 of outline, and built volume (300 m)
known, how  recorded floors (count, else height / 3 m, or 4 m for workplaces; Dutch cities: official) and their source

Output: data/raw_<set>/floor_features.parquet, same order as buildings_full.parquet      Run: CITYSET=dxb python3 s09_floor_inputs.py
"""
import glob

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import from_bounds
from scipy.ndimage import maximum_filter, uniform_filter
from scipy.signal import fftconvolve
from scipy.spatial import cKDTree

from config import CITYSET, CRS_LOCAL, FLOOR_M, GHSL_H_2018, GHSL_V_2020, OUT, PROXY_HOSTPORT, RAW, WORK_CLASSES, WORK_FLOOR_M

CLASS = {"apartments": 1, "dormitory": 1, "residential": 2, "house": 3, "detached": 3, "semidetached_house": 3, "terrace": 3, "bungalow": 3,
         "commercial": 4, "office": 4, "hotel": 4, "retail": 5, "supermarket": 5, "mall": 5, "industrial": 6, "warehouse": 6, "factory": 6,
         "manufacture": 6, "garage": 7, "garages": 7, "shed": 7, "carport": 7, "roof": 7, "hut": 7, "greenhouse": 7, "barn": 7, "stable": 7,
         "farm_auxiliary": 7, "parking": 8, "school": 9, "university": 9, "hospital": 9, "college": 9}
SUBTYPE = {"residential": 2, "commercial": 4, "industrial": 6, "outbuilding": 7, "agricultural": 7, "education": 9, "medical": 9, "civic": 9,
           "religious": 10, "transportation": 8}
GRID_M, LARGE_M2, MOST_FLOORS = 25, 500, 170


def outline(shapes):
    area, edge = shapes.area.to_numpy(), shapes.length.to_numpy()
    f = pd.DataFrame({"A": area, "la": np.log(area), "ipq": 4 * np.pi * area / edge**2, "nv": shapely.get_num_coordinates(shapes.values)})
    box = shapely.get_coordinates(shapely.get_exterior_ring(shapely.oriented_envelope(shapes.values))).reshape(-1, 5, 2)
    a, b = (np.hypot(*(box[:, i + 1] - box[:, i]).T) for i in (0, 1))
    f["short"], f["long"], f["rect"] = np.minimum(a, b), np.maximum(a, b), area / np.maximum(a * b, 1)
    return f


def add_neighbours(f, x, y):
    """Counts and areas on a 25 m grid, summed over discs; the building itself is taken out."""
    f["nn"] = cKDTree(np.c_[x, y]).query(np.c_[x, y], k=2, workers=4)[0][:, 1]
    ix, iy = ((x - x.min()) / GRID_M).astype(int), ((y - y.min()) / GRID_M).astype(int)
    shape = (iy.max() + 1, ix.max() + 1)
    cell = iy * shape[1] + ix

    def around(v, radius):
        k = int(radius / GRID_M)
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        grid = np.bincount(cell, weights=v, minlength=shape[0] * shape[1]).reshape(shape).astype("float32")
        return fftconvolve(grid, (xx**2 + yy**2 <= k * k).astype("float32"), mode="same")[iy, ix] - v

    area, large = f.A.to_numpy(), (f.A > LARGE_M2).to_numpy(float)
    for r in (50, 100, 250, 500):
        n = np.maximum(np.round(around(np.ones(len(f)), r)), 0)
        mean = lambda v: np.where(n > 0, around(v, r) / np.maximum(n, 1), np.nan)
        f[f"n{r}"], f[f"cov{r}"] = n, np.maximum(around(area, r), 0) / (np.pi * r**2)
        f[f"ml{r}"], f[f"big{r}"] = mean(f.la.to_numpy()), mean(large)
    f["rel100"], f["rel500"] = f.la - f.ml100, f.la - f.ml500


def add_satellite(f, x, y):
    mx, my = Transformer.from_crs(CRS_LOCAL, "ESRI:54009", always_xy=True).transform(x, y)

    def read(url):
        with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            with rasterio.open("/vsicurl/" + url) as src:
                window = from_bounds(mx.min() - 600, my.min() - 600, mx.max() + 600, my.max() + 600, src.transform).round_offsets().round_lengths()
                a, transform = src.read(1, window=window).astype("float32"), src.window_transform(window)
        a[(a < 0) | (a > 1e7)] = 0
        return a, tuple(np.asarray(i) for i in rasterio.transform.rowcol(transform, mx, my))

    height, at = read(GHSL_H_2018)
    built = (height > 0).astype("float32")
    mean = lambda k: (uniform_filter(height, k) / np.maximum(uniform_filter(built, k), .05))[at]
    f["gh"], f["gh3"], f["gh9"], f["ghx"] = height[at], mean(3), mean(9), maximum_filter(height, 3)[at]
    volume, at = read(GHSL_V_2020)
    footprint = np.zeros(volume.shape, "float32")
    np.add.at(footprint, at, f.A.to_numpy())
    f["v3"] = uniform_filter(volume, 3)[at]
    f["vh"] = np.minimum(f.v3 / np.maximum(uniform_filter(footprint, 3)[at], 50), 200)


def official_floors(shapes):
    """3D BAG: number of floors, else roof height / 3 m, of the official building under the middle of each outline."""
    b = pd.concat([pd.read_parquet(p) for p in glob.glob(str(RAW / "bag3d" / "*.parquet"))], ignore_index=True).drop_duplicates("identificatie")
    for k in ("b3_h_70p", "b3_h_maaiveld", "b3_bouwlagen", "b3_opp_grond"):
        b[k] = pd.to_numeric(b[k], errors="coerce")
    height = b.b3_h_70p - b.b3_h_maaiveld
    b["floors"] = b.b3_bouwlagen.where(b.b3_bouwlagen > 0, (height / FLOOR_M).clip(lower=1)).astype(float)
    b = b[(height > 1.5) & (b.b3_opp_grond > 0)]
    i, j = shapely.STRtree(shapely.make_valid(shapely.from_wkb(b.wkb.values))).query(shapely.point_on_surface(shapes.values), predicate="intersects")
    out = np.full(len(shapes), np.nan)
    out[i] = b.floors.to_numpy()[j]
    return out, np.where(np.isfinite(out), "official", "")


def recorded_floors(b, cls):
    count, height = b.num_floors.fillna(0).to_numpy(float), b.height.fillna(0).to_numpy(float)
    known = np.where(count > 0, count, np.where(height > 0, np.maximum(1, height / np.where(cls.isin(WORK_CLASSES), WORK_FLOOR_M, FLOOR_M)), np.nan))
    return known, np.select([count > 0, height > 0], ["floors", "height"], "")


b = gpd.read_parquet(RAW / "buildings_full.parquet")
middle = b.geometry.centroid
x, y = middle.x.to_numpy(), middle.y.to_numpy()
f = outline(b.geometry)
add_neighbours(f, x, y)
add_satellite(f, x, y)
f["cls"] = b["class"].map(CLASS).fillna(b.subtype.map(SUBTYPE)).fillna(0).astype(int)
f["ml"] = (~b.source.eq("OpenStreetMap")).astype(int)
f["known"], f["how"] = official_floors(b.geometry) if CITYSET == "nl" else recorded_floors(b, f.cls)
f.loc[f.known > MOST_FLOORS, ["known", "how"]] = [np.nan, ""]
lon, lat = Transformer.from_crs(CRS_LOCAL, "EPSG:4326", always_xy=True).transform(x, y)
cell, grid = [h3.latlng_to_cell(a, o, 10) for a, o in zip(lat, lon)], set(pd.read_parquet(OUT / "grid.parquet").h3)
f["inside"] = [c in grid for c in cell]
for r in (9, 8, 7):
    f[f"r{r}"] = [h3.cell_to_parent(c, r) for c in cell]
f["x"], f["y"] = x, y
wide = f.columns[f.dtypes == "float64"].drop(["A", "x", "y"])
f[wide] = f[wide].astype("float32")
f.to_parquet(RAW / "floor_features.parquet")
print(CITYSET, "buildings", len(f), "| with recorded floors", round(float(f.known[f.inside].notna().mean()), 2))
