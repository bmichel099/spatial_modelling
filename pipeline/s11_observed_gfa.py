"""Step 11 – observed GFA per hexagon for every city without official data: building outline x floors.

Buildings (s08) are split over the H3 res-10 hexagons they touch, by area. Floors come from s10. The share of every hexagon
covered by large water bodies and parks is added, because hexagons that are mostly water or park are not judged.

Output: data/out_<set>/hex_truth.parquet      Run: CITYSET=sel python3 s11_observed_gfa.py
"""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import Polygon

from config import CITYSET, CRS_LOCAL, OUT, RAW

TILE_M = 2000

grid = pd.read_parquet(OUT / "grid.parquet")
outline = [Polygon([(lon, lat) for lat, lon in h3.cell_to_boundary(x)]) for x in grid.h3]
hexagon = gpd.GeoSeries(outline, crs="EPSG:4326").to_crs(CRS_LOCAL).values
building = shapely.make_valid(gpd.read_parquet(RAW / "buildings_full.parquet", columns=["geometry"]).to_crs(CRS_LOCAL).geometry.values)
floors = pd.read_parquet(RAW / "storeys.parquet")
assert len(floors) == len(building)

i, j = shapely.STRtree(building).query(hexagon, predicate="intersects")              # i: hexagon, j: building
part = pd.DataFrame({"i": i, "foot": shapely.area(shapely.intersection(building[j], hexagon[i])), "src": floors.src.to_numpy()[j]})
part["gfa"] = part.foot * floors.storeys.to_numpy(float)[j]
grid[["gfa", "foot"]] = part.groupby("i")[["gfa", "foot"]].sum().reindex(range(len(grid)), fill_value=0.0).to_numpy()
x0, y0, x1, y1 = shapely.total_bounds(hexagon)
tiles = shapely.box(*(v.ravel() for v in np.meshgrid(np.arange(x0, x1, TILE_M), np.arange(y0, y1, TILE_M))),
                    *(v.ravel() for v in np.meshgrid(np.arange(x0, x1, TILE_M) + TILE_M, np.arange(y0, y1, TILE_M) + TILE_M)))
for name in ("water", "parks"):                    # cut into 2 km tiles first: seas have very long outlines
    area = gpd.read_parquet(RAW / f"overture_{name}.parquet").to_crs(CRS_LOCAL).geometry.union_all()
    pieces = shapely.intersection(tiles, area)
    i, j = shapely.STRtree(pieces).query(hexagon, predicate="intersects")
    grid[f"{name}_share"] = np.bincount(i, shapely.area(shapely.intersection(hexagon[i], pieces[j])), len(grid)) / grid.cell_area_m2
grid.to_parquet(OUT / "hex_truth.parquet", index=False)
print(CITYSET, f"GFA {part.gfa.sum() / 1e6:.0f} million m2 | by source of floors", (part.groupby("src").gfa.sum() / part.gfa.sum()).round(2).to_dict())
