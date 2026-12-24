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
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

PIPELINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PIPELINE), str(Path(__file__).resolve().parent)]

import config

# published: stations open today; opened: first section; began: construction (sources: docs/new_metro_cities.md); crs: local UTM zone; centre: historic centre, it picks
# the GHSL urban centre, as in config.py; bbox: box around the region
CANDIDATES = {
    "hyd": dict(name="Hyderabad", published=57, opened="2017-11-29", began="2012-04-26", crs="EPSG:32644", centre=(78.4747, 17.3616), bbox=(78.05, 17.05, 78.90, 17.80)),           # Charminar
    "doh": dict(name="Doha", published=37, opened="2019-05-08", began="2013-01-01", crs="EPSG:32639", centre=(51.5333, 25.2867), bbox=(51.15, 24.95, 51.75, 25.65)),                # Souq Waqif
    "lhe": dict(name="Lahore", published=26, opened="2020-10-25", began="2015-10-01", crs="EPSG:32643", centre=(74.3150, 31.5880), bbox=(73.90, 31.20, 74.70, 31.90)),              # Lahore Fort
    "jkt": dict(name="Jakarta", published=42, opened="2019-03-24", began="2013-10-10", crs="EPSG:32748", centre=(106.8272, -6.1754), bbox=(106.35, -6.65, 107.25, -5.85)),          # Merdeka Square
    "amd": dict(name="Ahmedabad", published=54, opened="2019-03-04", began="2015-03-14", crs="EPSG:32643", centre=(72.5811, 23.0239), bbox=(72.30, 22.75, 72.90, 23.40)),           # Bhadra Fort
    "nag": dict(name="Nagpur", published=38, opened="2019-03-08", began="2015-05-31", crs="EPSG:32644", centre=(79.0827, 21.1466), bbox=(78.85, 20.95, 79.30, 21.35)),              # Sitabuldi
    "pnq": dict(name="Pune", published=47, opened="2022-03-06", began="2017-05-03", crs="EPSG:32643", centre=(73.8553, 18.5195), bbox=(73.50, 18.25, 74.20, 18.85)),                # Shaniwar Wada
    "tlv": dict(name="Tel Aviv", published=34, opened="2023-08-18", began="2011-09-01", crs="EPSG:32636", centre=(34.7560, 32.0553), bbox=(34.55, 31.75, 35.15, 32.40)),            # Jaffa Clock Tower
    "txg": dict(name="Taichung", published=18, opened="2021-04-25", began="2009-10-08", crs="EPSG:32651", centre=(120.6850, 24.1369), bbox=(120.40, 23.95, 120.90, 24.45)),         # Taichung Station
    "han": dict(name="Hanoi", published=20, opened="2021-11-06", began="2010-09-25", crs="EPSG:32648", centre=(105.8522, 21.0287), bbox=(105.50, 20.75, 106.15, 21.30)),            # Hoan Kiem Lake
    "uio": dict(name="Quito", published=15, opened="2023-12-01", began="2016-01-19", crs="EPSG:32717", centre=(-78.5123, -0.2202), bbox=(-78.70, -0.50, -78.25, 0.05)),             # Plaza Grande
    "xmn": dict(name="Xiamen", published=73, opened="2017-12-31", began="2014-04-01", crs="EPSG:32650", centre=(118.0810, 24.4550), bbox=(117.80, 24.30, 118.45, 24.85)),           # Zhongshan Road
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


# ---------------------------------------------------------------- what is there

MICROSOFT, METRO_M, NEAR_M = "Microsoft ML Buildings", 250, 800                                       # a metro stop within 250 m makes a station a metro station
SEEN = .2                                                                                             # Google sees a building: the threshold of google_heights.py
RECORDED = lambda t, floors: t[floors].notna() | (t.height.notna() & (t.source != MICROSOFT))         # Microsoft's heights are estimates


def stations(code):
    """Open stations of a city set or candidate, with the stations they reach, and which of them are metro stations (as in height_timing.py)."""
    import geopandas as gpd
    from scipy.spatial import cKDTree

    st, stop = pd.read_parquet(config.DATA / f"out_{code}/stations_network.parquet"), gpd.read_parquet(config.DATA / f"raw_{code}/overture_transit.parquet")
    st, stop = st[st.open].reset_index(drop=True), stop[stop["mode"] == "metro"].geometry
    return st.assign(metro=cKDTree(np.c_[stop.x, stop.y]).query(st[["x", "y"]])[0] <= METRO_M if len(stop) else False)


def ghsl(shapes, year):
    """Land covered by buildings in a year, m2, inside each shape (Mollweide): 100 m pixels seen by satellite, years after 2018 are extrapolated."""
    import rasterio
    from rasterio.features import geometry_mask
    from rasterio.windows import from_bounds

    out = []
    with rasterio.open(f"/vsicurl/{config.GHSL}/ghs-built-s/r2023a/54009/100m/{year}/GHS_BUILT_S_E{year}_GLOBE_R2023A_54009_100_V1_0.tif") as src:
        for g in shapes:
            w = from_bounds(*g.bounds, src.transform).round_offsets().round_lengths()
            a = src.read(1, window=w).astype(float)
            out.append(a[geometry_mask([g], a.shape, src.window_transform(w), invert=True)].sum())
    return np.array(out)


def google(shapes, year):
    """The same from Google's yearly layer (30 June, 8 m): m2 where it sees a building. None where Google has no data."""
    import google_heights as g
    import rasterio
    from rasterio.features import geometry_mask
    from shapely.ops import unary_union

    g.CRS_LOCAL = config.CRS_LOCAL
    urls, f = g.tiles(unary_union(shapes), year), 16

    def tile(url):
        with rasterio.Env(GDAL_HTTP_PROXY=config.PROXY_HOSTPORT, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"), rasterio.open("/vsicurl/" + url) as src:
            a, to = src.read(3, out_shape=(src.height // f, src.width // f)), src.transform * src.transform.scale(f, f)
        return [(a[geometry_mask([s], a.shape, to, invert=True)] >= SEEN).sum() * to.a * -to.e for s in shapes]
    with ThreadPoolExecutor(6) as ex:
        return np.sum(list(ex.map(tile, urls)), axis=0) if urls else None


def straight(at, years, values):
    """Value at a date, on a straight line between the years that were measured."""
    return np.array([np.interp(at, years, v) for v in np.transpose(values)])


def candidate(code):
    import geopandas as gpd

    use(code)
    c, st = CANDIDATES[code], stations(code)
    new = st[st.metro]
    shapes = [gpd.read_file(config.OUT / "study_areas.gpkg", layer="urban_centre").to_crs(config.CRS_LOCAL).union_all()]
    shapes += [gpd.GeoSeries(gpd.points_from_xy(new.x, new.y)).buffer(NEAR_M).union_all().intersection(shapes[0])]
    when = lambda day: pd.Timestamp(day).year + (pd.Timestamp(day).dayofyear - 1) / 365.25
    at, moll = when(c["opened"]), gpd.GeoSeries(shapes, crs=config.CRS_LOCAL).to_crs("ESRI:54009").tolist()
    epochs = (2005, 2010, 2015, 2020, 2025)
    seen = [ghsl(moll, y) for y in epochs]
    out = {"stations published": c["published"], "metro stations mapped": len(new), "older railway stations mapped": int((~st.metro).sum()), "opened": c["opened"]}
    b = pd.read_parquet(config.OUT / "candidate_buildings.parquet")
    out |= {"buildings": len(b), "recorded floors %": 100 * b.m2[RECORDED(b, "floors")].sum() / b.m2.sum(), "mapped / GHSL 2020 %": 100 * b.m2.sum() / seen[3][0]}
    old = 100 * straight(at, epochs, seen) / seen[-1]
    out |= {"GHSL: older, whole area %": old[0], "GHSL: older, near stations %": old[1],
            "GHSL: before construction, near stations %": 100 * straight(when(c["began"]), epochs, seen)[1] / seen[-1][1]}
    years = sorted({int(np.clip(np.floor(at - .5), 2016, 2023)), int(np.clip(np.floor(at - .5) + 1, 2016, 2023)), 2023})      # images of 30 June
    seen = [google(shapes, y) for y in years]
    old = 100 * straight(at, [y + .5 for y in years], seen) / seen[-1] if seen[0] is not None else [np.nan] * 2
    return {"code": code, "city": c["name"], **out, "Google: older, whole area %": old[0], "Google: older, near stations %": old[1], "Google heights": seen[0] is not None}


def present(code):
    """The same measures for a city set of the model, as a yardstick."""
    import geopandas as gpd

    at, raw = config.DATA / f"out_{code}", config.DATA / f"raw_{code}"
    b = pd.read_parquet(raw / "buildings_full.parquet", columns=["num_floors", "height", "source"])
    f, st = pd.read_parquet(raw / "floor_features.parquet", columns=["A", "inside"]), stations(code)
    m2, area = f.A.where(f.inside, 0), gpd.read_file(at / "study_areas.gpkg", layer="urban_centre").to_crs("ESRI:54009").union_all()
    return {"code": code, "metro stations mapped": int(st.metro.sum()), "older railway stations mapped": int((~st.metro).sum()), "buildings": int(f.inside.sum()),
            "recorded floors %": 100 * m2[RECORDED(b, "num_floors").to_numpy()].sum() / m2.sum(), "mapped / GHSL 2020 %": 100 * m2.sum() / ghsl([area], 2020)[0]}


def measure():
    with ProcessPoolExecutor(4) as ex:
        new, now = ex.map(candidate, CANDIDATES), ex.map(present, config.SETS)
        t = pd.concat([pd.DataFrame(new).assign(candidate=True), pd.DataFrame(now).assign(candidate=False)], ignore_index=True)
    listed = " ".join(pd.read_csv(config.DATA / "prime_locations/metro-data.csv", encoding="latin-1").metro_name)
    t["published centre"] = [c in listed if isinstance(c, str) else np.nan for c in t.city]
    print(t[t.candidate].drop(columns=["candidate"]).round(1).T.to_string(), "\n\nTHE PRESENT CITIES\n" + t[~t.candidate].dropna(axis=1).drop(columns=["candidate"]).round(1).to_string(index=False))
    t.to_csv(config.DATA / "out/metro_candidates.csv", index=False, float_format="%.6g")


# ---------------------------------------------------------------- what a city adds to the timing test

DRAWS, LEVEL, TRUTHS = 100_000, .05, {"all of it": 1., "half of it": .5}                              # how much of the extra floors at a station is a real effect
COUNTRY = {"hyd": "India", "amd": "India", "nag": "India", "pnq": "India"}


def closeness(x, y, st):
    """The rail driver of the model at some points, for these stations only: the best of the eight nearest, closeness x log(1 + stations it reaches)."""
    import model as m
    from scipy.spatial import cKDTree

    if len(st) == 0:
        return np.zeros(len(x))
    d, j = cKDTree(st[["x", "y"]]).query(np.c_[x, y], k=np.arange(1, min(8, len(st)) + 1))
    return (m.near(m.WALK * d) * np.log1p(st.reach.to_numpy()[j])).max(axis=1)


def spread(own, near, wide, group):
    """What is left to measure a metro station with: the sum of squares of closeness to one, once closeness to one in the surroundings and in the
    wider area, the same three for older railways, and the averages of the cities are taken out. All six columns: metro first, then train."""
    X = np.column_stack([own, near, wide])[:, [0, 2, 4, 1, 3, 5]]                                      # metro: own, around, wider area; train: the same
    X = X - pd.DataFrame(X).groupby(np.asarray(group)).transform("mean").to_numpy()
    X = X[:, [0, *(1 + np.flatnonzero((X[:, 1:] ** 2).sum(0) > 1e-9))]]
    left = X[:, 0] - X[:, 1:] @ np.linalg.lstsq(X[:, 1:], X[:, 0], rcond=None)[0]
    return left @ left


def layout(code):
    """The same for a candidate, from its stations and the hexagons with buildings on more than 5% of the ground (model_table.py)."""
    import h3
    from model_table import RINGS
    from pyproj import Transformer

    use(code)
    g, m2 = pd.read_parquet(config.OUT / "grid.parquet"), pd.read_parquet(config.OUT / "candidate_buildings.parquet", columns=["r10", "m2"]).groupby("r10").m2.sum()
    g = g.assign(m2=g.h3.map(m2).fillna(0), r9=[h3.cell_to_parent(k, 9) for k in g.h3]).groupby("r9").agg(m2=("m2", "sum"), area=("cell_area_m2", "sum"), n=("h3", "size"), x=("x", "mean"), y=("y", "mean"))
    g = g[(g.m2 > .05 * g.area) & (g.n >= 3)]
    st = stations(code)
    own = pd.DataFrame({"metro": closeness(g.x, g.y, st[st.metro]), "train": closeness(g.x, g.y, st[~st.metro])}, g.index)
    value, average = dict(zip(own.index, own.to_numpy())), own.mean().to_numpy()
    ring = [[value[z] for k in RINGS for z in h3.grid_ring(c, k) if z in value] for c in own.index]
    near = np.array([np.mean(v, axis=0) if v else average for v in ring])
    wide = own.groupby([h3.cell_to_parent(c, 6) for c in own.index]).transform("mean")
    return spread(own, near, wide, np.zeros(len(own))), len(own)


def chance_of(new, rest, gain, draws=DRAWS, groups=None, seed=0):
    """How often does a one-sided t-test find that metro stations go with fewer extra floors in the cities with a new metro? Every city counts once.
    new, rest: draws of the effect of every city, as if all metros were old; gain: what the new ones lack; groups: which new cities take part."""
    k, sq, own = rest.shape[1], (rest ** 2).sum(1), rest.sum(1)
    n = groups.sum(1)
    total, squares = new @ groups.T, new ** 2 @ groups.T
    total, squares = total - n * gain, squares - 2 * gain * total + n * gain ** 2                      # every new city lacks "gain"
    pooled = (squares - total ** 2 / n + (sq - own ** 2 / k)[:, None]) / (n + k - 2)
    return ((own / k)[:, None] - total / n > student.ppf(1 - LEVEL, n + k - 2) * np.sqrt(pooled * (1 / n + 1 / k))).mean(0)


def chance():
    import itertools

    import height_timing as ht

    every = pd.read_csv(config.DATA / "out/height_timing_after.csv").query("outcome == 'floors' and effect == effect")
    of = lambda version: every[(every.version == version) & every.place.isin(ht.NAMES)].set_index("place")[["effect", "se"]]

    def elsewhere(seen):
        """Average and real spread between the cities with older metros (method of moments), and made-up results for all present cities."""
        rest = seen.drop(ht.NEW)
        w = 1 / rest.se ** 2
        q, c = (w * (rest.effect - (w * rest.effect).sum() / w.sum()) ** 2).sum(), w.sum() - (w ** 2).sum() / w.sum()
        tau, mean = np.sqrt(max(0, (q - len(rest) + 1) / c)), rest.effect.mean()
        return rest, mean, tau, lambda se: mean + rng.normal(size=(DRAWS, len(se))) * np.sqrt(tau ** 2 + np.asarray(se) ** 2)
    rng, both = np.random.default_rng(0), np.ones((1, 2))
    seen = of("main")
    rest, mean, _, draw = elsewhere(seen)
    print(f"ALL RAIL STATIONS TOGETHER, today: {100 * np.expm1(mean):+.0f}% elsewhere, chance {100 * chance_of(draw(seen.se[ht.NEW]), draw(rest.se), mean, groups=both)[0]:.0f}% if all of it is a real effect")
    rng, seen = np.random.default_rng(0), of("metro and train stations apart")
    # 1. the error to expect from the layout of the stations
    kinds = ["metro station", "train station"]
    part = lambda k, tail="": ht.T.loc[ht.sets == k, [f"{v}{tail}" for v in kinds]]
    seen["spread"] = [spread(part(k), part(k, ", around"), part(k, ", wider area"), ht.city[ht.sets == k]) for k in seen.index]
    line = np.polyfit(np.log(seen.spread), np.log(seen.se), 1)
    miss = np.log(seen.se) - np.polyval(line, np.log(seen.spread))
    off = np.sqrt((miss ** 2).sum() / (len(seen) - 2))
    print(f"ERROR AND LAYOUT, {len(seen)} city sets: error falls with spread to the power {line[0]:.2f}, R2 {1 - miss.var() / np.log(seen.se).var():.2f}, usual miss x/÷ {np.exp(off):.2f}")
    t = pd.DataFrame([layout(k) for k in CANDIDATES], CANDIDATES, ["spread", "built hexagons"])
    t["error"] = np.exp(np.polyval(line, np.log(t.spread)))
    # 2. what elsewhere looks like, then made-up results
    rest, mean, tau, draw = elsewhere(seen)
    print(f"ELSEWHERE, {len(rest)} city sets: {100 * np.expm1(mean):+.0f}% on average, real spread between cities {tau:.3f}, spread of the measured effects {rest.effect.std():.3f}")
    old = draw(rest.se)
    new = np.hstack([draw(seen.se[ht.NEW]), mean + rng.normal(size=(DRAWS, len(t))) * np.sqrt(tau ** 2 + (t.error.to_numpy() * np.exp(rng.normal(size=(DRAWS, len(t))) * off)) ** 2)])
    groups = np.array([[1, 1, *c] for c in itertools.product([0, 1], repeat=len(t)) if sum(c) <= 6], float)
    out = pd.DataFrame(groups[:, 2:].astype(int), columns=t.index)
    for truth, share in TRUTHS.items():
        out[truth] = 100 * np.concatenate([chance_of(new, old, share * mean, groups=g) for g in np.array_split(groups, 1 + len(groups) // 400)])
    out["cities"] = out[t.index].sum(axis=1)
    base = out[out.cities == 0].iloc[0]
    print(f"\nTHE CHANCE TODAY, Riyadh and Dhaka: {base['all of it']:.0f}% if all of the extra floors at a metro station are a real effect, {base['half of it']:.0f}% if half of them are")
    for truth in TRUTHS:
        t[f"chance, {truth}"] = [out[(out.cities == 1) & (out[k] == 1)][truth].iloc[0] for k in t.index]
    t["points gained"] = t["chance, all of it"] - base["all of it"]
    t = t.sort_values("points gained", ascending=False)
    print(t.round(3).to_string())
    at_most = np.ones(len(out), bool)
    for land in set(COUNTRY.values()):
        at_most &= out[[k for k in t.index if COUNTRY.get(k) == land]].sum(axis=1) <= 2
    out["group"] = [" + ".join(CANDIDATES[k]["name"] for k in t.index if r[k]) or "none" for r in out.to_dict("records")]
    best = out[at_most].sort_values("all of it", ascending=False).groupby("cities").head(3).sort_values(["cities", "all of it"], ascending=[True, False])
    print("\nTHE BEST GROUPS, at most two cities from one country\n" + best[["cities", "group", *TRUTHS]].round(1).to_string(index=False))
    t.rename_axis("code").reset_index().to_csv(config.DATA / "out/metro_candidates_chance.csv", index=False, float_format="%.6g")
    out[["cities", "group", *TRUTHS]].to_csv(config.DATA / "out/metro_candidates_groups.csv", index=False, float_format="%.4g")


if __name__ == "__main__":
    if sys.argv[1] == "get":
        get(sys.argv[2], sys.argv[3:] or STEPS)
    else:
        for part in sys.argv[1:]:
            {"measure": measure, "chance": chance}[part]()
