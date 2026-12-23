"""Terrain, scarce land and runways for every ~10 ha hexagon of a city set. For the height model; the live model does not use them.

Ground   Copernicus GLO-30, 30 m, worldwide. It is a surface model: buildings and trees are in it. The lowest tenth of each block of 270 m
         counts as the ground. Tiles that do not exist are open sea, at 0 m.
Slope    between blocks (270 m to either side), in %, averaged over the hexagon.
Lost     share of the land within 2 km that is water (above 10 ha, Overture) or steeper than 15%, on the same blocks. No parks.
Checks   Tall buildings leak into the ground level all the same: in New York, places above 30 floors look 2.8% steep and are 1.1%
         (checks/height_terrain.py survey). So there are two other slopes. slope_open: every rise of the ground narrower than 5 blocks is
         cut off first, a morphological opening as laser surveys use to remove buildings; it leaks least, but loses small hills.
         slope_bare: from GEDTM30, 240 m, a worldwide model said to be without buildings and trees; it leaks as much as the first.
Runways  Overture, theme base, type infrastructure, subtype airport, class runway. Pieces of the same strip are joined; runways on water are
         left out. Elevation: the highest part of the strip (95th percentile). International standards set a flat surface 45 m above the
         airport within 4 km of runways of 1,200 m or more. limit_m = that surface minus the ground of the hexagon, the lowest if there are
         several; empty beyond 4 km. "any": the same for runways of every length.

Output: data/out_<set>/terrain_r9.parquet, data/raw_<set>/runways.parquet      Run: CITYSET=rom python3 terrain_airports.py     (1-3 minutes)
"""
import urllib.error
import urllib.request

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as pafs
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.vrt import WarpedVRT
from scipy.ndimage import grey_opening
from scipy.signal import fftconvolve
from shapely import wkb

from config import CITYSET, DATA, OVERTURE_BUCKET, PROXY, PROXY_HOSTPORT, SETS

DEM = "https://copernicus-dem-30m.s3.amazonaws.com"
BARE = "https://zenodo.org/api/records/25388087/files/gedtm_rf_m_240m_s_20060101_20151231_go_epsg.4326.3855_v1.3.1.tif/content"
PIXEL, PER_BLOCK, MARGIN_M = 30, 9, 9000
BLOCK = PIXEL * PER_BLOCK
OPENING = 5                                       # blocks: rises of the ground narrower than this are taken for buildings
REACH_M, STEEP = 2000, 15                         # land lost: within this distance; % slope from which land counts as lost
LIMIT_M, LIMIT_REACH_M, LARGE_M = 45, 4000, 1200  # surface above the airport, its reach, and the shortest runway it applies to
GDAL = dict(GDAL_HTTP_PROXY=PROXY_HOSTPORT, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="3")


class Frame:
    """The hexagons of a city set and a grid of 30 m around them, in the metric coordinates of the city."""

    def __init__(self, city_set):
        self.crs = SETS[city_set]["crs"]
        cells = pd.read_parquet(DATA / f"out_{city_set}" / "model_table.parquet", columns=["h3"]).h3
        self.hexagon = pd.Series(sorted({h3.cell_to_parent(x, 9) for x in cells}))
        local = Transformer.from_crs(4326, self.crs, always_xy=True)
        xy = lambda ids: np.array(local.transform(*np.array([h3.cell_to_latlng(x) for x in ids]).T[::-1])).T
        self.centre, self.child = xy(self.hexagon), xy([c for x in self.hexagon for c in h3.cell_to_children(x, 10)])
        (self.left, bottom), (right, self.top) = self.centre.min(0) - MARGIN_M, self.centre.max(0) + MARGIN_M
        self.w, self.h = int((right - self.left) // PIXEL), int((self.top - bottom) // PIXEL)
        self.to = rasterio.transform.from_origin(self.left, self.top, PIXEL, PIXEL)
        self.box = Transformer.from_crs(self.crs, 4326, always_xy=True).transform_bounds(self.left, bottom, right, self.top)

    def read(self, url, per=1):
        """A raster on this grid (per = 9: on its blocks of 270 m); NaN where it has no value."""
        with rasterio.open(url) as src, WarpedVRT(src, crs=self.crs, transform=self.to * rasterio.Affine.scale(per), width=self.w // per, height=self.h // per,
                                                  resampling=Resampling.bilinear, nodata=-32768, dtype="float32") as v:
            z = v.read(1)
            return np.where(np.abs(z) < 32000, z * (src.scales[0] or 1), np.nan)

    def mosaic(self, urls):
        """Several tiles on this grid; what none of them covers is sea, at 0 m."""
        z = np.full((self.h, self.w), np.nan, "float32")
        for url in urls:
            new = self.read(url)
            z = np.where(np.isnan(z), new, z)
        return np.nan_to_num(z, nan=0)

    def at(self, v, points):
        return v[((self.top - points[:, 1]) // BLOCK).astype(int), ((points[:, 0] - self.left) // BLOCK).astype(int)]

    def average(self, v):
        """Average over each hexagon, from the centres of its seven parts."""
        return np.nanmean(self.at(v, self.child).reshape(-1, 7), 1)


def tile_urls(west, south, east, north):
    """Tiles of 1 degree that exist. A missing one is sea; any other failure stops the script."""
    for a in range(int(np.floor(south)), int(np.floor(north)) + 1):
        for o in range(int(np.floor(west)), int(np.floor(east)) + 1):
            name = f"Copernicus_DSM_COG_10_{'N' if a >= 0 else 'S'}{abs(a):02d}_00_{'E' if o >= 0 else 'W'}{abs(o):03d}_00_DEM"
            try:
                urllib.request.urlopen(urllib.request.Request(f"{DEM}/{name}/{name}.tif", method="HEAD"), timeout=60)
                yield f"/vsicurl/{DEM}/{name}/{name}.tif"
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                print("no tile, open sea:", name)


def blocks(z, how):
    h, w = (s // PER_BLOCK for s in z.shape)
    return how(z[:h * PER_BLOCK, :w * PER_BLOCK].reshape(h, PER_BLOCK, w, PER_BLOCK).swapaxes(1, 2).reshape(h, w, -1))


lowest_tenth = lambda v: np.percentile(v, 10, axis=2)


def slope(ground):
    return 100 * np.hypot(*np.gradient(ground, BLOCK))


def disc_share(v):
    """Average of v within REACH_M of every block."""
    n = int(REACH_M // BLOCK) + 1
    disc = np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) * BLOCK <= REACH_M
    return fftconvolve(v, disc / disc.sum(), "same").clip(0, 1)


def runways(f, z):
    """One row per strip: length, elevation and airport."""
    fs, box, to = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY), f.box, f.to
    here = (pc.field("bbox", "xmin") < box[2]) & (pc.field("bbox", "xmax") > box[0]) & (pc.field("bbox", "ymin") < box[3]) & (pc.field("bbox", "ymax") > box[1]) & (pc.field("subtype") == "airport")
    t = ds.dataset(f"{OVERTURE_BUCKET}/theme=base/type=infrastructure/", filesystem=fs, format="parquet").to_table(columns=["class", "names", "source_tags", "geometry"], filter=here).to_pandas()
    g = gpd.GeoDataFrame(t.drop(columns="geometry"), geometry=[wkb.loads(x) for x in t.geometry], crs=4326).to_crs(f.crs)
    tags = [dict(x) if x is not None else {} for x in g.source_tags]
    g["ref"], g["surface"], g["name"] = [x.get("ref") for x in tags], [x.get("surface") for x in tags], [(x or {}).get("primary") for x in g.names]
    fields, r = g[g["class"].str.contains("airport|airfield|aerodrome") & ~g["class"].str.contains("gate")], g[g["class"] == "runway"]
    on_water = r.surface == "water"
    r = r[~on_water].reset_index(drop=True)
    box = [x.minimum_rotated_rectangle for x in r.geometry.buffer(1)]
    sides = [np.diff(np.array(x.exterior.coords)[:3], axis=0) for x in box]
    long = [s[np.hypot(*s.T).argmax()] for s in sides]
    bearing = np.array([np.arctan2(*s) % np.pi for s in long]) if len(r) else np.zeros(0)
    group = np.arange(len(r))
    for i in range(len(r)):                       # same strip: the pieces touch, point the same way and do not have different names
        for j in range(i):
            turn = abs(bearing[i] - bearing[j])
            if min(turn, np.pi - turn) < np.radians(5) and not (r.ref[i] and r.ref[j] and r.ref[i] != r.ref[j]) and r.geometry[i].distance(r.geometry[j]) < 100:
                group[group == group[i]] = group[j]
    out = r.assign(group=group).dissolve("group", aggfunc={"ref": "first"}).reset_index(drop=True)
    rows = []
    for s in out.geometry:
        c = np.array(s.buffer(1).minimum_rotated_rectangle.exterior.coords)[:4]
        a, b = ((c[0] + c[1]) / 2, (c[2] + c[3]) / 2) if np.hypot(*(c[1] - c[0])) < np.hypot(*(c[2] - c[1])) else ((c[1] + c[2]) / 2, (c[3] + c[0]) / 2)
        length = np.hypot(*(b - a))
        p = a + (b - a) * np.linspace(0, 1, max(2, int(length / PIXEL)))[:, None]
        i, j = ((p[:, 1] - to.f) / to.e).astype(int), ((p[:, 0] - to.c) / to.a).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < z.shape[0]) & (j < z.shape[1])
        rows.append((length, np.nanpercentile(z[i[ok], j[ok]], 95) if ok.any() else np.nan))
    out[["length_m", "elevation_m"]] = np.array(rows).reshape(-1, 2)
    nearest = fields[fields.name.notna()]
    out["airport"] = [None if not len(nearest) or (d := nearest.distance(s)).min() > 1500 else nearest.name[d.idxmin()] for s in out.geometry]
    print(f"runways: {len(out)}, of which {int((out.length_m >= LARGE_M).sum())} of {LARGE_M} m or more; {int(on_water.sum())} on water left out")
    return out


def main(city_set):
    raw, out_dir, f = DATA / f"raw_{city_set}", DATA / f"out_{city_set}", Frame(city_set)
    with rasterio.Env(**GDAL):
        z, bare = f.mosaic(tile_urls(*f.box)), f.read(f"/vsicurl/{BARE}", PER_BLOCK)
    ground, water = blocks(z, lowest_tenth), gpd.read_parquet(raw / "overture_water.parquet").geometry
    wet = blocks(rasterize(water, z.shape, transform=f.to).astype("float32") if len(water) else np.zeros_like(z), lambda v: v.mean(2))
    steep = (1 - wet) * (slope(ground) > STEEP)
    out = pd.DataFrame({"r9": f.hexagon, "ground_m": f.average(ground), "slope": f.average(slope(ground)), "slope_open": f.average(slope(grey_opening(ground, size=OPENING))),
                        "slope_bare": f.average(slope(bare)), "steep": f.average(steep), "water_2km": f.at(disc_share(wet), f.centre), "steep_2km": f.at(disc_share(steep), f.centre)})
    out["lost_2km"] = out.water_2km + out.steep_2km
    r, points = runways(f, z), gpd.GeoSeries.from_xy(*f.centre.T, crs=f.crs)
    for name, some in {"": r[r.length_m >= LARGE_M], "_any": r}.items():
        far, limit = np.full(len(out), np.inf), np.full(len(out), np.inf)
        for s in some.itertuples():
            d = points.distance(s.geometry).to_numpy()
            far, limit = np.minimum(far, d), np.where(d <= LIMIT_REACH_M, np.minimum(limit, s.elevation_m + LIMIT_M - out.ground_m), limit)
        out[f"runway{name}_m"], out[f"limit{name}_m"] = far, np.where(np.isfinite(limit), limit, np.nan)
    r.to_parquet(raw / "runways.parquet")
    out.to_parquet(out_dir / "terrain_r9.parquet", index=False)
    print(city_set, len(out), "hexagons, missing", int(out.drop(columns=["limit_m", "limit_any_m"]).isna().sum().sum()), "|",
          out[["slope", "slope_open", "slope_bare", "steep", "water_2km", "steep_2km"]].mean().round(3).to_dict(), "| within 4 km of a large runway", round(float(out.limit_m.notna().mean()), 3), flush=True)


if __name__ == "__main__":
    main(CITYSET)
