"""Candidate worldwide drivers (test only): main-road density, slope and relative elevation, per H3 res-10 cell.

main roads: Overture trunk / primary / secondary; length within 800 m (km per km²) and distance to the nearest one.
terrain: Copernicus DEM GLO-30 (AWS open data, free incl. commercial use with attribution). It is a surface model, so the
ground is approximated by the 10th percentile of each ~270 m block; slope (degrees) and elevation minus the city median
are taken from that ground surface at the cell centre.
Run once per city set: CITYSET=<set> python3 diagnostics/extra_drivers.py  -> data/out_<set>/extra_hex.parquet
"""
import sys, math, numpy as np, pandas as pd, geopandas as gpd, h3, shapely, rasterio
from pathlib import Path
from scipy.spatial import cKDTree
from rasterio.windows import from_bounds
from pyproj import Transformer
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import OUT, RAW, CRS_LOCAL, PROXY_HOSTPORT

grid = pd.read_parquet(OUT / "grid.parquet")[["h3"]]
la, lo = np.array([h3.cell_to_latlng(x) for x in grid.h3]).T
x, y = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True).transform(lo, la)

# main roads, sampled every ~25 m
r = gpd.read_parquet(RAW / "overture_roads.parquet")
r = r[r["class"].isin(["trunk", "primary", "secondary"])].to_crs(CRS_LOCAL)
L = r.length.to_numpy(); n = np.maximum(1, np.ceil(L / 25).astype(int))
gi = np.repeat(np.arange(len(r)), n); fr = (np.concatenate([np.arange(k) for k in n]) + 0.5) / np.repeat(n, n)
pts = shapely.line_interpolate_point(r.geometry.to_numpy()[gi], fr, normalized=True)
w = np.repeat(L / n, n)
tree = cKDTree(np.c_[shapely.get_x(pts), shapely.get_y(pts)])
q = np.c_[x, y]
nb = tree.query_ball_point(q, 800)
main_800 = np.array([w[i].sum() for i in nb]) / 1000 / (math.pi * 0.8 ** 2)   # km per km²
d_main = tree.query(q)[0]

# Copernicus DEM tiles covering the grid
elev = np.full(len(grid), np.nan); slope = np.full(len(grid), np.nan)
env = dict(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR")
with rasterio.Env(**env):
    for tl in sorted(set(zip(np.floor(la).astype(int), np.floor(lo).astype(int)))):
        ns, ew = ("N" if tl[0] >= 0 else "S"), ("E" if tl[1] >= 0 else "W")
        name = f"Copernicus_DSM_COG_10_{ns}{abs(tl[0]):02d}_00_{ew}{abs(tl[1]):03d}_00_DEM"
        m = (np.floor(la) == tl[0]) & (np.floor(lo) == tl[1])
        try:
            src = rasterio.open(f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif")
        except Exception as e:
            print("no DEM tile", name, str(e)[:60]); continue
        with src:
            win = from_bounds(lo[m].min() - .002, la[m].min() - .002, lo[m].max() + .002, la[m].max() + .002, src.transform).round_offsets().round_lengths()
            a = src.read(1, window=win).astype(float); tr = src.window_transform(win)
        # GLO-30 is a surface model (buildings and trees included). Approximate the ground with the 10th percentile of
        # each 9×9-pixel block (~270 m): streets and open space are almost always present at that scale.
        k = 9; H, W = a.shape[0] // k * k, a.shape[1] // k * k
        a = np.nanpercentile(a[:H, :W].reshape(H // k, k, W // k, k).swapaxes(1, 2).reshape(H // k, W // k, -1), 10, axis=2)
        tr = tr * rasterio.Affine.scale(k)
        dy = abs(tr.e) * 111320.0; dx = tr.a * 111320.0 * np.cos(np.radians(la[m].mean()))
        gy, gx = np.gradient(a, dy, dx)
        sl = np.degrees(np.arctan(np.hypot(gx, gy)))
        rr, cc = rasterio.transform.rowcol(tr, lo[m], la[m])
        rr = np.clip(rr, 0, a.shape[0] - 1); cc = np.clip(cc, 0, a.shape[1] - 1)
        elev[m] = a[rr, cc]; slope[m] = sl[rr, cc]
        print(name, "cells", int(m.sum()), flush=True)

out = pd.DataFrame({"h3": grid.h3, "main_road_800": main_800, "d_main_road_m": np.minimum(d_main, 5000),
                    "slope_deg": slope, "elev_rel_m": elev - np.nanmedian(elev)})
out.to_parquet(OUT / "extra_hex.parquet", index=False)
print(out.describe().round(2).to_string())
