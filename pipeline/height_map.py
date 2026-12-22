"""Heights around every building from the open 10 m height map (Chen et al. 2025, https://zenodo.org/records/13285155, CC BY 4.0),
estimated from Sentinel-1 and Sentinel-2 images. Used by the floor model (s10) where floors are not recorded.

download: the archives are cut by longitude (50-730 MB each); only the tiles a city needs are unpacked, to data/raw_gbhm/tif.
          Needs bsdtar (apt-get install libarchive-tools). A tile spans 2 degrees each side of the longitude and latitude in its name.
measure:  per building, in m: the cell at its centre, the mean and the highest of 3 x 3 cells, the mean within ~90 m of all cells and
          of built cells only.
Output: data/raw_<set>/height_map.parquet, same order as buildings_full.parquet      Run after s09: CITYSET=rom python3 height_map.py
"""
import math
import subprocess

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from scipy.ndimage import maximum_filter, uniform_filter

from config import CRS_LOCAL, DATA, OUT, RAW

FOLDER = DATA / "raw_gbhm"
URL = "https://zenodo.org/api/records/13285155/files/{}/content"
MEASURES = ["map_here", "map_30m", "map_highest", "map_90m", "map_90m_built"]


def tile(lon, lat):
    name = lambda v: ("A" if v >= 0 else "B") + f"{abs(v):03d}"
    return f"GBH_lon{name(4 * math.floor(lon / 4) + 2)}_lat{name(4 * math.floor((lat + 2) / 4))}"


def download(name):
    path = FOLDER / "tif" / f"{name}.tif"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        archive = FOLDER / (name.split("_lat")[0] + ".rar")
        if not archive.exists():
            part = archive.with_suffix(".part")
            subprocess.run(["curl", "-sfL", "--retry", "4", "-o", part, URL.format(archive.name)], check=True)
            part.rename(archive)
        subprocess.run(["bsdtar", "-xf", archive, "-C", FOLDER, f"{name}.tif"], check=True)
        (FOLDER / f"{name}.tif").rename(path)
    return path


def measure(lon, lat):
    out = np.full((len(lon), len(MEASURES)), np.nan, "float32")
    tiles = np.array([tile(*p) for p in zip(np.round(lon, 6), np.round(lat, 6))])
    for name in np.unique(tiles):
        i = np.flatnonzero(tiles == name)
        with rasterio.open(download(name)) as src:
            w = rasterio.windows.from_bounds(lon[i].min() - .01, lat[i].min() - .01, lon[i].max() + .01, lat[i].max() + .01, src.transform)
            w = w.intersection(rasterio.windows.Window(0, 0, src.width, src.height)).round_offsets().round_lengths()
            m, to = src.read(1, window=w).astype("float32") / 100, src.window_transform(w)
        m[m < 0] = 0
        r, c = (np.clip(np.asarray(v), 0, n - 1) for v, n in zip(rasterio.transform.rowcol(to, lon[i], lat[i]), m.shape))
        wide, built = uniform_filter(m, 9), uniform_filter((m > 0).astype("float32"), 9)
        for k, layer in enumerate((m, uniform_filter(m, 3), maximum_filter(m, 3), wide, wide / np.maximum(built, 1e-3))):
            out[i, k] = layer[r, c]
    return pd.DataFrame(out, columns=MEASURES)


if __name__ == "__main__":
    f = pd.read_parquet(RAW / "floor_features.parquet", columns=["x", "y"])
    lon, lat = Transformer.from_crs(CRS_LOCAL, "EPSG:4326", always_xy=True).transform(f.x.to_numpy(), f.y.to_numpy())
    h = measure(lon, lat)
    h.to_parquet(RAW / "height_map.parquet")
    print(OUT.name, len(h), "buildings |", h.isna().sum().sum(), "missing |", h.mean().round(1).to_dict(), flush=True)
