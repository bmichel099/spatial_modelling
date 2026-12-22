"""Write the data behind the city map (web/data/). Run after model.py and centres.py: python3 web_export.py

city/<city>.json  {"c": hexagons, "g": outlines}, loaded when the city is opened
    c  judged hexagons:  [h3, observed GFA, predicted GFA, baseline, one uplift part per summary.groups, amenities per hectare,
                          centre potential (0 mostly housing, 1 some, 2 strong), centre today (0/1)]
       others:           [h3, observed GFA, reason it is not judged]
       GFA in m2 per hectare; baseline + parts = predicted
    g  outlines in the same order: [lon1, lat1, ..., lon6, lat6], so that the page needs no H3 library
context.json      large water bodies, train and metro stations, city centres
summary.json      accuracy and figures per city (from model.py and centres.py)
"""
import json
import shutil

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from config import DATA, NL_CITIES, NL_CRS, OUT, ROOT, SAT_SETS

WEB = ROOT / "web" / "data"
WGS = "EPSG:4326"
compact = lambda x: json.dumps(x, separators=(",", ":"))


def hexagon_record(x, groups):
    if not x["built"]:
        return [x["r9"], round(x["fsi"] * 1e4), x["mask"] or "edge of the study area"]
    parts = [round(x["base_ha"])] + [round(x["part_" + g]) for g in groups]           # rounded parts still add up
    return [x["r9"], round(x["obs_ha"]), sum(parts), *parts, round(x["am_ha"], 1), int(x["cls"]), int(x["centre"])]


def write_cities(groups):
    cells = pd.read_parquet(OUT / "model_cells.parquet")
    centres = pd.read_parquet(OUT / "centres.parquet").set_index("r8")
    site = pd.Series([h3.cell_to_parent(x, 8) for x in cells.r9])
    cells["cls"], cells["centre"] = site.map(centres.cls), site.map(centres.centre)
    shutil.rmtree(WEB / "city", ignore_errors=True)
    (WEB / "city").mkdir(parents=True)
    for city, g in cells.groupby("city", sort=False):
        rows = [compact(hexagon_record(x, groups)) for x in g.to_dict("records")]
        outlines = [compact([round(v, 5) for la, lo in h3.cell_to_boundary(x) for v in (lo, la)]) for x in g.r9]
        (WEB / "city" / f"{city}.json").write_text('{"c":[\n' + ",\n".join(rows) + '\n],\n"g":[\n' + ",\n".join(outlines) + "\n]}\n")


def water_and_stations(raw, out, crs):
    area = gpd.read_file(out / "study_areas.gpkg", layer="urban_centre").to_crs(crs).buffer(1500).union_all()
    water = gpd.read_parquet(raw / "overture_water.parquet").to_crs(crs).geometry.union_all().intersection(area)
    water = gpd.GeoSeries([water], crs=crs).explode(index_parts=False)
    water = water[water.area > 200_000].simplify(40).to_crs(WGS).explode(index_parts=False)
    line = lambda ring: [[round(a, 4), round(b, 4)] for a, b in ring.coords]
    polygons = [[line(p.exterior)] + [line(r) for r in p.interiors if len(r.coords) > 6] for p in water if p.geom_type == "Polygon" and not p.is_empty]
    stops = gpd.read_parquet(raw / "overture_transit.parquet").to_crs(crs)
    stops = stops[stops["mode"].isin(["rail", "metro"]) & stops.within(area)]
    stations = []
    for mode, g in stops.groupby("mode"):                                 # platforms within 150 m are one station
        xy = np.c_[g.geometry.x, g.geometry.y]
        middle = pd.DataFrame(xy).groupby(DBSCAN(eps=150, min_samples=1).fit_predict(xy)).mean().to_numpy()
        stations += [[mode, round(p.x, 4), round(p.y, 4)] for p in gpd.GeoSeries(gpd.points_from_xy(*middle.T), crs=crs).to_crs(WGS)]
    return polygons, stations


def main():
    summary = json.loads((OUT / "model_summary.json").read_text())
    summary["centres"] = json.loads((OUT / "centres_summary.json").read_text())
    write_cities(summary["groups"])
    sets = [(DATA / "raw", DATA / "out", NL_CRS)] + [(DATA / f"raw_{k}", DATA / f"out_{k}", v["crs"]) for k, v in SAT_SETS.items()]
    water, stations = [], []
    for one in sets:
        w, s = water_and_stations(*one)
        water += w
        stations += s
    cities = NL_CITIES | {k: v for s in SAT_SETS.values() for k, v in s["cities"].items()}
    centres = {k: [v["name"], *v["centre"]] for k, v in cities.items()}
    (WEB / "context.json").write_text(compact({"water": water, "stations": stations, "centres": centres}))
    (WEB / "summary.json").write_text(json.dumps(summary, indent=1))
    print("water polygons", len(water), "| stations", len(stations), "| MB", round(sum(f.stat().st_size for f in WEB.rglob("*.json")) / 1e6, 1))


if __name__ == "__main__":
    main()
