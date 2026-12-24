"""Which cities with a new metro could be added to repeat the timing test (height_timing.py)? A list to choose from. NOTHING IS FITTED FOR THEM.

What is measured, and how the chance of a clear answer is worked out, was written down first: docs/new_metro_cities.md, section 1.

get CODE      the map layers of a candidate, with the same steps as every city of the model: study area, streets, stations, buildings
measure       stations (new and older), mapped buildings, recorded floors, share of the built-up land older than the metro; the same for the
              21 city sets of the model as a yardstick
chance        how well the station effect could be measured in each candidate, from the layout of its stations alone, and what that adds to the
              chance of a clear answer. The yardstick is the error of the station effect in the present cities (height_timing_after.csv)

No height of a candidate is related to anything here. The candidates are not in config.py: this script adds them for its own run only.
Run from pipeline/:  python3 checks/metro_candidates.py get doh      (2 to 10 minutes a city)     -> data/raw_doh, data/out_doh
                     python3 checks/metro_candidates.py measure      (about a minute)             -> data/out/metro_candidates.csv
                     python3 checks/metro_candidates.py chance       (about a minute)             -> data/out/metro_candidates_chance.csv
"""
import runpy
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

PIPELINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PIPELINE), str(Path(__file__).resolve().parent)]

import config

# crs: local UTM zone; centre: historic centre, it picks the GHSL urban centre, as in config.py; bbox: box around the region
CANDIDATES = {
    "hyd": dict(name="Hyderabad", crs="EPSG:32644", centre=(78.4747, 17.3616), bbox=(78.05, 17.05, 78.90, 17.80)),           # Charminar
    "doh": dict(name="Doha", crs="EPSG:32639", centre=(51.5333, 25.2867), bbox=(51.15, 24.95, 51.75, 25.65)),                # Souq Waqif
    "lhe": dict(name="Lahore", crs="EPSG:32643", centre=(74.3150, 31.5880), bbox=(73.90, 31.20, 74.70, 31.90)),              # Lahore Fort
    "jkt": dict(name="Jakarta", crs="EPSG:32748", centre=(106.8272, -6.1754), bbox=(106.35, -6.65, 107.25, -5.85)),          # Merdeka Square
    "amd": dict(name="Ahmedabad", crs="EPSG:32643", centre=(72.5811, 23.0239), bbox=(72.30, 22.75, 72.90, 23.40)),           # Bhadra Fort
    "nag": dict(name="Nagpur", crs="EPSG:32644", centre=(79.0827, 21.1466), bbox=(78.85, 20.95, 79.30, 21.35)),              # Sitabuldi
    "pnq": dict(name="Pune", crs="EPSG:32643", centre=(73.8553, 18.5195), bbox=(73.50, 18.25, 74.20, 18.85)),                # Shaniwar Wada
    "tlv": dict(name="Tel Aviv", crs="EPSG:32636", centre=(34.7560, 32.0553), bbox=(34.55, 31.75, 35.15, 32.40)),            # Jaffa Clock Tower
    "txg": dict(name="Taichung", crs="EPSG:32651", centre=(120.6850, 24.1369), bbox=(120.40, 23.95, 120.90, 24.45)),         # Taichung Station
    "han": dict(name="Hanoi", crs="EPSG:32648", centre=(105.8522, 21.0287), bbox=(105.50, 20.75, 106.15, 21.30)),            # Hoan Kiem Lake
    "uio": dict(name="Quito", crs="EPSG:32717", centre=(-78.5123, -0.2202), bbox=(-78.70, -0.50, -78.25, 0.05)),             # Plaza Grande
    "xmn": dict(name="Xiamen", crs="EPSG:32650", centre=(118.0810, 24.4550), bbox=(117.80, 24.30, 118.45, 24.85)),           # Zhongshan Road
}
RADIUS_KM = 25                                                                                        # as for the large cities of config.py
STEPS = ["s01_study_area", "s02_overture", "s03_stations", "station_network", "buildings"]


def use(code):
    """Point config at a candidate, so that the usual steps work on it."""
    c = CANDIDATES[code]
    config.CITYSET, config.RAW, config.OUT = code, config.DATA / f"raw_{code}", config.DATA / f"out_{code}"
    for p in (config.RAW, config.OUT):
        p.mkdir(parents=True, exist_ok=True)
    config.CRS_LOCAL, config.REGION_BBOX, config.KEEP_METRO = c["crs"], c["bbox"], []
    config.CITIES = {code: {"name": c["name"], "centre": c["centre"], "max_radius_km": RADIUS_KM}}


def blocks(folder):
    """Where the pieces of a worldwide Overture layer lie: file, block and box. Read once from the ends of the files, so that a city opens only its own."""
    import pyarrow.fs as pafs
    import pyarrow.parquet as pq

    bucket, index = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=config.PROXY), config.DATA / f"overture_blocks_{folder.split('=')[-1]}.parquet"
    if not index.exists():
        def of(path):
            m = pq.ParquetFile(bucket.open_input_file(path)).metadata
            at = {m.row_group(0).column(j).path_in_schema: j for j in range(m.num_columns)}
            box = lambda i: [m.row_group(i).column(at[f"bbox.{k}"]).statistics for k in ("xmin", "xmax", "ymin", "ymax")]
            return [(path, i, m.row_group(i).num_rows, a.min, b.max, c.min, d.max) for i in range(m.num_row_groups) for a, b, c, d in [box(i)]]
        files = [f.path for f in bucket.get_file_info(pafs.FileSelector(f"{config.OVERTURE_BUCKET}/{folder}")) if f.path.endswith(".parquet")]
        with ThreadPoolExecutor(24) as ex:
            pd.DataFrame([r for k in ex.map(of, files) for r in k], columns=["file", "block", "rows", "xmin", "xmax", "ymin", "ymax"]).to_parquet(index)
    return bucket, pd.read_parquet(index)


def buildings():
    """Every building of the study area with its outline area, recorded floors and height, who drew it, and its ~1.5 ha hexagon. The same source and
    the same filters as s08_buildings.py, but piece by piece and without keeping the outlines, because nothing is fitted here."""
    import geopandas as gpd
    import h3
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    import shapely
    from pyproj import Transformer

    x0, y0, x1, y1 = gpd.read_file(config.OUT / "study_areas.gpkg", layer="urban_centre").to_crs("EPSG:4326").total_bounds
    cells, to = set(pd.read_parquet(config.OUT / "grid.parquet", columns=["h3"]).h3), Transformer.from_crs("EPSG:4326", config.CRS_LOCAL, always_xy=True)
    bucket, at = blocks("theme=buildings/type=building")
    at = at[(at.xmin < x1) & (at.xmax > x0) & (at.ymin < y1) & (at.ymax > y0)]

    def piece(file, i):
        t = pq.ParquetFile(bucket.open_input_file(file)).read_row_group(i, columns=["geometry", "bbox", "height", "num_floors", "class", "sources"])
        box = {k: pc.struct_field(t["bbox"], k).to_numpy() for k in ("xmin", "xmax", "ymin", "ymax")}
        t = t.filter((box["xmin"] < x1) & (box["xmax"] > x0) & (box["ymin"] < y1) & (box["ymax"] > y0))
        g = shapely.from_wkb(t["geometry"].to_numpy())
        c = shapely.get_coordinates(shapely.centroid(g))
        f = pd.DataFrame({"r10": [h3.latlng_to_cell(y, x, 10) for x, y in c], "m2": shapely.area(shapely.transform(g, lambda p: np.c_[to.transform(p[:, 0], p[:, 1])])),
                          "height": t["height"].to_numpy(), "floors": t["num_floors"].to_numpy(), "class": t["class"].to_pandas(),
                          "source": pc.struct_field(pc.list_element(t["sources"], 0), "dataset").to_pandas()})
        return f[(f.m2 > 10) & f.r10.isin(cells)]

    with ThreadPoolExecutor(6) as ex:
        f = pd.concat(ex.map(piece, at.file, at.block), ignore_index=True)
    f.to_parquet(config.OUT / "candidate_buildings.parquet", index=False)
    print(len(at), "blocks,", len(f), "buildings |", f.source.value_counts(normalize=True).round(2).to_dict(), flush=True)


def get(code, steps=STEPS):
    use(code)
    for step in steps:
        print("==", CANDIDATES[code]["name"], step, flush=True)
        buildings() if step == "buildings" else runpy.run_path(str(PIPELINE / f"{step}.py"), run_name="__main__")


if __name__ == "__main__":
    if sys.argv[1] == "get":
        get(sys.argv[2], sys.argv[3:] or STEPS)
