"""Does an open 10 m building-height map make the estimated floors (step 10) better?

The map (Chen et al. 2025, https://zenodo.org/records/13285155, CC BY 4.0) gives a height in metres for every 10 m cell, from the
Sentinel-1 and Sentinel-2 satellites. Tested in the five cities whose tiles were downloaded to data/raw_gbhm/tif and that have
enough buildings with known floors. Elsewhere the new inputs stay empty, as they do in training.

    python3 checks/height_map.py own    the city's own recorded floors help, but whole ~5 km2 areas are hidden
    python3 checks/height_map.py new    the whole city is hidden: what to expect where hardly any floor is recorded (Riyadh)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from scipy.ndimage import maximum_filter, uniform_filter

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
from config import DATA, SAT_SETS
from floor_model import area_fold, score
from s10_floor_model import INPUTS, NAMES, ORDER, SETTINGS, draw, fit, floors, load, usable

# tiles span 4 degrees around the longitude and latitude in their name
TILES = {"dxb": "GBH_lonA054_latA024", "kl": "GBH_lonA102_latA004", "sgp": "GBH_lonA102_latA000", "sao": "GBH_lonB046_latB024", "sel": "GBH_lonA126_latA036"}
MAP = ["map_here", "map_30m", "map_highest", "map_90m", "map_90m_built"]
FEWEST, MOST_TESTED, SEEDS = 4_000, 60_000, (0, 1)


def add_map(s, f):
    """Height at the building, around it (30 m and 90 m), and the average of built cells within 90 m."""
    if s not in TILES:
        return f.assign(**{k: np.float32(np.nan) for k in MAP})
    lon, lat = Transformer.from_crs(SAT_SETS[s]["crs"], "EPSG:4326", always_xy=True).transform(f.x.to_numpy(), f.y.to_numpy())
    with rasterio.open(DATA / "raw_gbhm" / "tif" / f"{TILES[s]}.tif") as src:
        w = rasterio.windows.from_bounds(lon.min() - .01, lat.min() - .01, lon.max() + .01, lat.max() + .01, src.transform).round_offsets().round_lengths()
        m, to = src.read(1, window=w).astype("float32") / 100, src.window_transform(w)
    m[m < 0] = 0
    r, c = (np.asarray(i) for i in rasterio.transform.rowcol(to, lon, lat))
    wide, built = uniform_filter(m, 9), uniform_filter((m > 0).astype("float32"), 9)
    layers = m, uniform_filter(m, 3), maximum_filter(m, 3), wide, wide / np.maximum(built, 1e-3)
    return f.assign(**{k: x[r, c] for k, x in zip(MAP, layers)})


def data():
    test, train = {}, []
    for s in ORDER:
        f = add_map(s, load(s))
        f["fold"] = area_fold(f.r7.to_numpy())
        f = usable(f)
        if len(f) < FEWEST:
            continue
        train.append(draw(f).assign(set=s))
        if s in TILES:
            sites = pd.Series(f.r8.unique())
            test[s] = f[f.r8.isin(sites.sample(frac=min(1, MOST_TESTED / len(f)), random_state=1))]
    return test, pd.concat(train, ignore_index=True)


def own(test, train, inputs, seed):
    p = {s: np.zeros(len(f)) for s, f in test.items()}
    for k in range(5):
        model = fit(train[train.fold != k], inputs, seed)
        for s, f in test.items():
            hidden = (f.fold == k).to_numpy()
            p[s][hidden] = floors(model, f[hidden], inputs)
    return p


def new(test, train, inputs, seed):
    return {s: floors(fit(train[train.set != s], inputs, seed), f, inputs) for s, f in test.items()}


if __name__ == "__main__":
    SETTINGS["num_threads"] = 2
    name = sys.argv[1]
    test, train = data()
    rows = []
    for how, inputs in (("as in use", INPUTS), ("with the map", INPUTS + MAP)):
        for seed in SEEDS:
            p = globals()[name](test, train, inputs, seed)
            rows += [score(f, p[s], how, s) for s, f in test.items()]
    r = pd.DataFrame(rows).groupby(["city", "how"], sort=False).mean(numeric_only=True)
    r.to_csv(DATA / "out" / f"height_map_{name}.csv")
    keep = ["error_r9", "error_r8", "corr_floors_r9", "tall_area_captured", "total"]
    print(name, "\n", r[keep].sort_index().round(3).to_string(), "\n", r.groupby("how")[keep].mean().round(3).to_string())
