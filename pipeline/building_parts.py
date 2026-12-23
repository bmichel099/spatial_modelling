"""Floors of buildings that are mapped in parts, such as a tower on a podium.

Many tall and stepped buildings are drawn in OpenStreetMap as several parts, each with its own floors or height. Overture gives them
for the whole world. The outline of the building often carries the floors of the highest part only, so that outline x floors counts
the tower over the whole podium (Empire State Building: 785,000 m2 instead of 225,000 m2).

Every point of the outline gets the highest part above it. Per building:
parts_share   share of the outline covered by parts with a number of floors or a height
parts_floors  mean number of floors over the covered area, from the parts with floors
parts_height  mean height over the covered area, from the parts with a height only: s10 divides it by the metres per floor of the city
The number of floors of the building is then parts_floors + parts_height / metres per floor, if parts_share is at least 80%.

That is an average. The floors of a tower on a podium are kept as well, one row per part that is the highest somewhere
(building_levels.parquet): row of the building, share of the covered outline, and floors or, without floors, height. s11 needs them to
measure tall buildings.

Tests: checks/building_parts_test.py (official floor area in New York), docs/building_parts.md.
Output: data/raw_<set>/building_parts.parquet, same order as buildings_full.parquet, and building_levels.parquet
Run: CITYSET=dxb python3 building_parts.py (up to 1 minute)
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as pafs
import shapely

from config import CITYSET, CRS_LOCAL, FLOOR_M, OUT, OVERTURE_BUCKET, PROXY, RAW

HIGHEST_FLOORS, HIGHEST_M = 170, 900
GRID_M = .01                         # overlays are computed on a 1 cm grid: exact ones fail on nearly identical edges


def download():
    area = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs("EPSG:4326")
    bucket = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
    parts, found = ds.dataset(f"{OVERTURE_BUCKET}/theme=buildings/type=building_part/", filesystem=bucket, format="parquet"), []
    for a in area.geometry:                                                              # one box per city
        x0, y0, x1, y1 = a.bounds
        box = ((pc.field("bbox", "xmin") < x1) & (pc.field("bbox", "xmax") > x0) & (pc.field("bbox", "ymin") < y1) & (pc.field("bbox", "ymax") > y0))
        found.append(parts.scanner(columns=["id", "building_id", "num_floors", "height", "geometry"], filter=box, batch_readahead=2, fragment_readahead=2).to_table().to_pandas())
    p = pd.concat(found).drop_duplicates("id")
    p = gpd.GeoDataFrame(p.drop(columns="geometry"), geometry=shapely.from_wkb(p.geometry.values), crs="EPSG:4326").to_crs(CRS_LOCAL)
    return p[p.geom_type.isin(["Polygon", "MultiPolygon"])]


def surface(shape):
    """Only the polygons of a shape: overlays can leave lines and points behind."""
    if shape.geom_type in ("Polygon", "MultiPolygon"):
        return shape
    return shapely.union_all([x for x in shapely.get_parts(shape) if x.geom_type in ("Polygon", "MultiPolygon")])


def overlay(how, a, b):
    return surface(how(a, b, grid_size=GRID_M))


def flatten(outline, parts):
    """Highest part at every point of the outline, from high to low: area, floors, height of the parts without floors."""
    outline, seen, levels = surface(outline), None, []
    for shape, n, h in zip(parts.geometry.values, parts.num_floors, parts.height):
        shape = overlay(shapely.intersection, surface(shape), outline)
        levels.append(((shape if seen is None else overlay(shapely.difference, shape, seen)).area, n, h))
        seen = shape if seen is None else overlay(shapely.union, seen, shape)
    return np.array(levels)


if __name__ == "__main__":
    b = gpd.read_parquet(RAW / "buildings_full.parquet", columns=["id", "geometry"])
    row = pd.Series(np.arange(len(b)), b.id)
    p = download()
    p = p[p.building_id.isin(row.index)].copy()
    p["row"], p["geometry"] = row[p.building_id].to_numpy(), shapely.make_valid(p.geometry.values)
    p["num_floors"] = p.num_floors.astype(float).where(p.num_floors.between(1, HIGHEST_FLOORS), 0)
    p["height"] = p.height.astype(float).where(p.height.between(2, HIGHEST_M) & (p.num_floors == 0), 0)
    p["order"] = np.where(p.num_floors > 0, p.num_floors, p.height / FLOOR_M)
    p = p[p.order > 0].sort_values("order", ascending=False)
    out, levels = np.zeros((len(b), 3)), []
    for i, g in p.groupby("row"):
        area, floors, height = flatten(b.geometry.values[i], g).T
        covered = area.sum()
        if covered > 0:
            out[i] = covered / b.geometry.values[i].area, (area * floors).sum() / covered, (area * height).sum() / covered
            levels.append(pd.DataFrame({"row": i, "share": area / covered, "floors": floors, "height": height})[area > 0])
    pd.concat(levels, ignore_index=True).to_parquet(RAW / "building_levels.parquet")
    out = pd.DataFrame(out, columns=["parts_share", "parts_floors", "parts_height"]).astype("float32")
    out.to_parquet(RAW / "building_parts.parquet")
    print(f"{CITYSET}: {len(p)} parts with floors or height in {p.row.nunique()} buildings, {(out.parts_share >= .8).sum()} of them covered for 80% or more", flush=True)
