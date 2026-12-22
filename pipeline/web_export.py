"""Write the data behind the city map (web/data/). Run after model.py: python3 web_export.py

city/<city>.json  {"c": hexagons, "g": outlines}, loaded when the city is opened
    c  judged hexagons:  [h3, observed GFA, predicted GFA, baseline, one uplift part per summary.groups, amenities per hectare]
       others:           [h3, observed GFA, reason it is not judged]
       GFA in m2 per hectare; baseline + parts = predicted
    g  outlines in the same order: [lon1, lat1, ..., lon6, lat6], so that the page needs no H3 library
context.json      large water bodies, train and metro stations, city centres
summary.json      accuracy and figures per city (from model.py)
"""
import json
import shutil

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from config import DATA, OUT, ROOT, SETS

WEB = ROOT / "web" / "data"
WGS = "EPSG:4326"
compact = lambda x: json.dumps(x, separators=(",", ":"))


def hexagon_record(x, groups):
    if not x["built"]:
        return [x["r9"], round(x["fsi"] * 1e4), x["mask"] or "edge of the study area"]
    parts = [round(x["base_ha"])] + [round(x["part_" + g]) for g in groups]           # rounded parts still add up
    return [x["r9"], round(x["obs_ha"]), sum(parts), *parts, round(x["am_ha"], 1)]


def write_cities(groups):
    cells = pd.read_parquet(OUT / "model_cells.parquet")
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


def floors_known(raw, out):
    """Share of observed GFA, per city, whose floors are recorded on the map, estimated, or read from Google's heights."""
    f = pd.read_parquet(raw / "floor_features.parquet", columns=["A", "inside", "r9"]).join(pd.read_parquet(raw / "storeys.parquet"))[lambda t: t.inside]
    grid = pd.read_parquet(out / "grid.parquet", columns=["h3", "city"])
    city = f.r9.map(dict(zip((h3.cell_to_parent(x, 9) for x in grid.h3), grid.city)))
    how = f.src.map({"parts": "recorded", "floors": "recorded", "height": "recorded"}).fillna(f.src)
    gfa = (f.A * f.storeys).groupby([city, how]).sum().unstack(fill_value=0)
    return gfa.div(gfa.sum(axis=1), axis=0).round(3).to_dict("index")


def main():
    summary = json.loads((OUT / "model_summary.json").read_text())
    write_cities(summary["groups"])
    sets = [(DATA / f"raw_{k}", DATA / f"out_{k}", v["crs"]) for k, v in SETS.items()]
    water, stations = [], []
    for one in sets:
        for city, v in floors_known(*one[:2]).items():
            summary["per_city"][city]["floors"] = v
        w, s = water_and_stations(*one)
        water += w
        stations += s
    cities = {k: v for s in SETS.values() for k, v in s["cities"].items()}
    centres = {k: [v["name"], *v["centre"]] for k, v in cities.items()}
    (WEB / "context.json").write_text(compact({"water": water, "stations": stations, "centres": centres}))
    (WEB / "summary.json").write_text(json.dumps(summary, indent=1))
    print("water polygons", len(water), "| stations", len(stations), "| MB", round(sum(f.stat().st_size for f in WEB.rglob("*.json")) / 1e6, 1))


if __name__ == "__main__":
    main()
