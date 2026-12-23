"""Step 12 – one table per city set: observed GFA and the raw drivers for every H3 res-10 hexagon.

Distances to stations are along the street network; where none is reachable within 3.2 km, or the stop is not attached to the
network, 1.3 x the straight line.

Output: data/out_<set>/model_table.parquet      Run: CITYSET=rom python3 s12_drivers.py
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN

from config import CITIES, CRS_LOCAL, OUT, RAW

DETOUR, NETWORK_LIMIT_M = 1.3, 3200
g = pd.read_parquet(OUT / "hex_truth.parquet", columns=["h3", "city", "x", "y", "cell_area_m2", "gfa", "foot", "water_share", "parks_share"])
for name in ("network_hex", "access_hex", "main_roads_hex"):
    g = g.merge(pd.read_parquet(OUT / f"{name}.parquet"), on="h3", how="left")
here = g[["x", "y"]].to_numpy()


def points_along(line, step=25):
    """Points about every 25 m along a line or the edges of an area. (Shapely's own version is slow on very long outlines.)"""
    xy, part = shapely.get_coordinates(shapely.get_parts(line), return_index=True)
    length = np.hypot(*np.diff(xy, axis=0).T) * (np.diff(part) == 0)
    at = np.r_[0, np.cumsum(length)]
    to = np.linspace(0, at[-1], max(2, int(at[-1] / step)))
    return np.c_[np.interp(to, at, xy[:, 0]), np.interp(to, at, xy[:, 1])]


def km_to(shapes):
    """Kilometres to the nearest edge of an area."""
    return cKDTree(np.concatenate([points_along(x) for x in shapes.boundary])).query(here)[0] / 1000


def metres_to_stop(stops, mode):
    xy = shapely.get_coordinates(stops.geometry[stops["mode"] == mode])
    if len(xy) == 0:
        return np.full(len(g), 20_000.0)
    stop = pd.DataFrame(xy).groupby(DBSCAN(eps=150, min_samples=1).fit_predict(xy)).mean().to_numpy()       # platforms of one stop
    line = cKDTree(stop).query(here)[0]
    walk = g.get(f"cc_{mode}_nearest_max_{NETWORK_LIMIT_M}", pd.Series(np.nan, index=g.index))
    d = np.where(walk < NETWORK_LIMIT_M - 1, walk, np.maximum(NETWORK_LIMIT_M, DETOUR * line))
    return np.where((line < 1000) & (DETOUR * line < d), DETOUR * line, d)


t = g[["h3", "city", "x", "y", "cell_area_m2", "gfa", "foot", "water_share", "parks_share"]].copy()
stops = gpd.read_parquet(RAW / "overture_transit.parquet")
for mode in ("rail", "metro", "tram"):
    t[f"d_{mode}_m"] = metres_to_stop(stops, mode)
t["stops_800"] = sum(g.get(f"cc_{mode}_800_nw", 0) for mode in ("rail", "metro", "tram", "bus"))
t["integ_800"] = g.get("cc_hillier_800_ang", np.nan)                      # for the checks only; not measured in every city
t["node_density_800"] = g.cc_density_800
t["d_water_km"] = km_to(gpd.read_parquet(RAW / "overture_water.parquet"))
t["d_park_km"] = km_to(gpd.read_parquet(RAW / "overture_parks.parquet"))
t["main_road_800"], t["d_main_road_m"] = g.main_road_800, g.d_main_road_m
t["log_cma_car"], t["jobs_15"], t["t_main"] = np.log1p(g.cma_car), g.jobs_15, g.t_main.replace(np.inf, np.nan)
to_local = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True)
centre = {k: to_local.transform(*c["centre"]) for k, c in CITIES.items()}
t["d_centre_km"] = np.hypot(*(here - np.array([centre[c] for c in t.city])).T) / 1000
t.to_parquet(OUT / "model_table.parquet", index=False)
print(t.drop(columns=["h3", "city"]).describe().T[["mean", "50%", "min", "max"]].round(2).to_string())
