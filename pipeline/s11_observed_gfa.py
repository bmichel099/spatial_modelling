"""Step 11 – observed GFA per hexagon in every city (building outline x floors), and the floors of its tallest buildings.

Buildings (s08) are split over the H3 res-10 hexagons they touch, by area. Floors come from s10. The share of every hexagon
covered by large water bodies and parks is added, because hexagons that are mostly water or park are not judged.

Tall floors. An average hides towers, so every hexagon of about 10 ha (res 9) and every site of about 70 ha (res 8) also gets
floors_top10: the floors that the tallest tenth of its floor area reaches. Its buildings are sorted by floors, highest first, and the
value is the number of floors of the building at which the running total reaches a tenth of the floor area. It is taken from the
buildings each time, because it cannot be averaged from smaller hexagons. A building that is mapped in parts counts with the floors of
each part (building_levels.parquet): as one average, the 163 floors of the Burj Khalifa would be 54. Parts with a height only are
divided by the metres per floor of their own building, where its floors are counted, else by those of the city.

Output: data/out_<set>/hex_truth.parquet   per res-10 hexagon: gfa, foot (outline area), shares of water and parks
        data/out_<set>/hex_floors.parquet  per res-9 and res-8 hexagon: gfa, foot, floors (average), floors_top10
Run: CITYSET=sel python3 s11_observed_gfa.py      Test: python3 checks/tall_buildings.py example
"""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import Polygon

from config import CITYSET, CRS_LOCAL, OUT, RAW
from s10_floor_model import metres_per_floor, raw

TILE_M = 2000
TALLEST = .10                        # share of the floor area that counts as the tallest
SCALES = 9, 8                        # hexagons of about 10 ha, sites of about 70 ha


def floors_of_tallest(hexagon, floors, gfa, share=TALLEST):
    """Per hexagon: buildings from high to low, and the floors of the one at which the running total reaches this share of the GFA."""
    t = pd.DataFrame({"hexagon": hexagon, "floors": floors, "gfa": gfa}).query("gfa > 0").sort_values(["hexagon", "floors"], ascending=[True, False])
    by = t.groupby("hexagon").gfa
    return t[by.cumsum() >= share * by.transform("sum") * (1 - 1e-9)].groupby("hexagon").floors.first()


def with_parts(part, floors, city=CITYSET):
    """Rows of buildings that are mapped in parts, replaced by one row per part. The floor area stays the same."""
    level = pd.read_parquet(raw(city) / "building_levels.parquet")
    level = level[floors.src.to_numpy()[level.row] == "parts"]
    whole = pd.read_parquet(raw(city) / "floor_features.parquet", columns=["cls", "count", "height"]).iloc[level.row]
    own = np.fmax(level.groupby("row").height.transform("max"), whole.height.to_numpy(float)) / whole["count"].where(whole["count"] > 0).to_numpy(float)
    per_floor = np.where(own.between(2, 8), own, metres_per_floor(whole.cls, city))                # plausible range as in s10
    level["floors"] = np.maximum(1, np.where(level.floors > 0, level.floors, level.height / per_floor))
    level["of_gfa"] = level.share * level.floors
    level["of_gfa"] /= level.groupby("row").of_gfa.transform("sum")
    split = part.merge(level[["row", "floors", "of_gfa"]], left_on="j", right_on="row")
    split["gfa"] *= split.of_gfa
    others = part[~part.j.isin(level.row)].assign(floors=lambda d: floors.storeys.to_numpy(float)[d.j])
    return pd.concat([others, split])[["i", "floors", "gfa"]]


if __name__ == "__main__":
    grid = pd.read_parquet(OUT / "grid.parquet")
    outline = [Polygon([(lon, lat) for lat, lon in h3.cell_to_boundary(x)]) for x in grid.h3]
    hexagon = gpd.GeoSeries(outline, crs="EPSG:4326").to_crs(CRS_LOCAL).values
    building = shapely.make_valid(gpd.read_parquet(RAW / "buildings_full.parquet", columns=["geometry"]).to_crs(CRS_LOCAL).geometry.values)
    floors = pd.read_parquet(RAW / "storeys.parquet")
    assert len(floors) == len(building)

    i, j = shapely.STRtree(building).query(hexagon, predicate="intersects")              # i: hexagon, j: building
    part = pd.DataFrame({"i": i, "j": j, "foot": shapely.area(shapely.intersection(building[j], hexagon[i])), "src": floors.src.to_numpy()[j]})
    part["gfa"] = part.foot * floors.storeys.to_numpy(float)[j]
    grid[["gfa", "foot"]] = part.groupby("i")[["gfa", "foot"]].sum().reindex(range(len(grid)), fill_value=0.0).to_numpy()

    tall = with_parts(part, floors)
    out = []
    for res in SCALES:
        parent = np.array([h3.cell_to_parent(x, res) for x in grid.h3])
        t = grid.groupby(parent)[["gfa", "foot"]].sum()
        out.append(t.assign(res=res, floors=t.gfa / t.foot, floors_top10=floors_of_tallest(parent[tall.i], tall.floors.to_numpy(), tall.gfa.to_numpy())))
    pd.concat(out).rename_axis("hexagon").reset_index().to_parquet(OUT / "hex_floors.parquet", index=False)

    x0, y0, x1, y1 = shapely.total_bounds(hexagon)
    tiles = shapely.box(*(v.ravel() for v in np.meshgrid(np.arange(x0, x1, TILE_M), np.arange(y0, y1, TILE_M))),
                        *(v.ravel() for v in np.meshgrid(np.arange(x0, x1, TILE_M) + TILE_M, np.arange(y0, y1, TILE_M) + TILE_M)))
    for name in ("water", "parks"):                    # cut into 2 km tiles first: seas have very long outlines
        area = gpd.read_parquet(RAW / f"overture_{name}.parquet").to_crs(CRS_LOCAL).geometry.union_all()
        pieces = shapely.intersection(tiles, area)
        i, j = shapely.STRtree(pieces).query(hexagon, predicate="intersects")
        grid[f"{name}_share"] = np.bincount(i, shapely.area(shapely.intersection(hexagon[i], pieces[j])), len(grid)) / grid.cell_area_m2
    grid.to_parquet(OUT / "hex_truth.parquet", index=False)
    print(CITYSET, f"GFA {part.gfa.sum() / 1e6:.0f} million m2 | by source of floors", (part.groupby("src").gfa.sum() / part.gfa.sum()).round(2).to_dict(),
          "| typical floors, average and tallest tenth, at 70 ha", *out[1][["floors", "floors_top10"]].median().round(1), flush=True)
