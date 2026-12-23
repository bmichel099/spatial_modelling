"""Model table: one row per H3 resolution-9 hexagon (about 10 ha), for every city.

cells  every hexagon of the study areas: observed GFA, building coverage and, if it is not judged, why
built  hexagons the model is trained and judged on: coverage above 5%, less than half water or park, not cut by the
       edge of the study area; with every driver except amenities (added in model.py, because they are relative)

The model (model.py) uses the tram stops, stops, junctions and POSITION, plus three variables of its own: rail by the stations it reaches,
distance to a secondary centre and "is a centre". SITE_DRIVERS and TESTED also serve the likelihood of a centre (centres.py) and the
earlier models. Two rules keep them comparable between cities:
- jobs within reach and distance to the centre are measured relative to the city, because their absolute values mostly tell
  cities apart instead of places within a city;
- distances to stations and main roads stop at 5 km ("none nearby").
"""
import h3
import numpy as np
import pandas as pd
from config import DATA, SETS

FOLDERS = {k: DATA / f"out_{k}" for k in SETS}                          # results of each city set
SET_OF = {city: k for k, v in SETS.items() for city in v["cities"]}

# column: (label, group)
SITE_DRIVERS = {
    "d_rail_m": ("distance to train station", "Public transport"),
    "d_metro_m": ("distance to metro", "Public transport"),
    "d_tram_m": ("distance to tram stop", "Public transport"),
    "stops_800": ("stops within 800 m", "Public transport"),
    "node_density_800": ("junction density", "Street layout"),
    "d_main_road_m": ("distance to main road", "Main roads"),
}
TESTED = {
    "integ_800": "local street integration",
    "main_road_800": "main roads within 800 m",
    "rel_cma_car": "jobs reachable by car",
    "rel_d_centre": "distance to centre",
    "d_water_km": "distance to water",
    "d_park_km": "distance to park",
}
POSITION = ["t_main", "jobs_15"]           # minutes by car to the main centre; jobs within 15 minutes by car (s06_car_access.py)
RELATIVE = {"rel_cma_car": "log_cma_car", "rel_d_centre": "d_centre_km"}
RAW_DRIVERS = [RELATIVE.get(k, k) for k in [*SITE_DRIVERS, *TESTED]] + POSITION
STATION_CAP_M = 5000
RINGS = (2, 3, 4)                       # surroundings: built hexagons 2-4 rings away, about 0.6-1.4 km


def load_set(folder):
    """Sum the res-10 results of one city set to res 9: areas and floor area are added up, drivers averaged."""
    t = pd.read_parquet(folder / "model_table.parquet")
    t["r9"] = [h3.cell_to_parent(x, 9) for x in t.h3]
    t["water_m2"], t["parks_m2"] = t.water_share * t.cell_area_m2, t.parks_share * t.cell_area_m2
    t["xa"], t["ya"] = t.x * t.cell_area_m2, t.y * t.cell_area_m2
    sums = ["gfa", "foot", "cell_area_m2", "water_m2", "parks_m2", "xa", "ya"]
    by = t.groupby("r9")
    out = by.agg(city=("city", "first"), n=("h3", "size"), **{k: (k, "sum") for k in sums}, **{k: (k, "mean") for k in RAW_DRIVERS})
    if t.city.nunique() > 1:                    # a hexagon on the border of two cities belongs to the one with most of it
        shared = by.city.nunique() > 1
        out.loc[shared, "city"] = t[t.r9.map(shared)].groupby("r9").city.agg(lambda s: s.mode()[0])
    return out.reset_index()


def build():
    cells = pd.concat([load_set(f) for f in FOLDERS.values() if (f / "model_table.parquet").exists()], ignore_index=True)
    area = cells.cell_area_m2
    cells["fsi"], cells["gsi"] = cells.gfa / area, (cells.foot / area).clip(upper=1)
    cells["x"], cells["y"] = cells.xa / area, cells.ya / area
    water, parks = cells.water_m2 / area, cells.parks_m2 / area
    cells["built"] = (cells.gsi > .05) & (water < .5) & (parks < .5) & (cells.n >= 3)
    cells["mask"] = np.select([water >= .5, parks >= .5, cells.gsi <= .05], ["water", "park", "little or no building"], "")

    built = cells[cells.built].reset_index(drop=True)
    built["log_fsi"] = np.log(built.fsi)
    by_city = built.groupby("city")
    built["rel_cma_car"] = built.log_cma_car - by_city.log_cma_car.transform("median")
    radius_km = np.sqrt(cells.groupby("city").cell_area_m2.sum() / np.pi) / 1000
    built["rel_d_centre"] = built.d_centre_km / built.city.map(radius_km)
    for k in ("d_rail_m", "d_metro_m", "d_tram_m"):
        built[k] = built[k].clip(upper=STATION_CAP_M)
    for r in (8, 7, 6):
        built[f"r{r}"] = [h3.cell_to_parent(x, r) for x in built.r9]
    return cells, built


cells, built = build()

if __name__ == "__main__":
    print("hexagons", len(cells), "| built", len(built))
    print(built.groupby("city").size().to_string())
