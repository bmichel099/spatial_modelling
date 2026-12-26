"""Finished projects drawn by a rule and not by fame, for the spatial height model (../model_spatial.py). Rules: docs/planned_projects.md. No height is read anywhere in this file.

A project covers 10 to 400 ha, was planned as a whole, is largely complete, and at least 60% of the ground area of its buildings dates from 2000 or later.
Every city is cut into three rings by minutes to its largest main centre. In each ring the named areas of the map are gone through in random order; the first two that are projects are kept.

named        every named area on the map (Overture), with its outline                                        -> data/raw_<set>/planned/named.parquet
satellites   around every city: built surface in 2000 and 2020 (GHSL), Landsat mosaics of about 2000 and 2024 (Global Forest Change)
screen       how likely an area was mostly built since 2000, from these two; learned where building years are published -> new_land_screen.csv
areas        the automatic checks of every named area                                                        -> data/out/planned_areas.parquet
next [n]     the areas that have to be looked up now, n for every project that a ring still lacks
write        the list and the reason for every area that was not kept                                        -> planned_projects.geojson, planned_projects_log.csv

What was found for an area that was looked up is written by hand in planned_projects_looked_up.csv, with the sources.
Run from pipeline/:  python3 checks/planned_projects.py named satellites screen areas        (about ten minutes, most of it downloads)
"""
import os
import struct
import sys
import warnings
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import rasterio
import shapely
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from config import DATA, GHSL, OUT, OVERTURE_BUCKET, PROXY, SETS

SIZE_HA, SINCE, SHARE = (10, 400), 2000, .6                                                         # what a project is
USES = {"residential", "commercial", "retail", "construction", "brownfield", "greenfield", "land"}   # homes, offices, shops, or no use given on the map ("land": districts, neighbourhoods)
BUILT, INSIDE, OVERLAP, DATED = .5, .5, .1, .8                                                       # least share of its hectares with a building; of its land inside the study area; most overlap with another project; least share of the ground area with an official year
UNLIKELY, LIKELY = .02, .5                                                                           # chance by satellite that 60% was built since 2000: below the first an area is not looked up; it needs the second where no source gives a date, or the dates begin before 2000
PER_RING, LOOK_UPS, AT_LEAST, SEED = 2, 5, 80, 0                                                     # projects per ring; most areas looked up for each of them; projects in all
LANDSAT = "https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/Hansen_GFC-2024-v1.12"
DEGREE = .00025                                                                                      # one pixel of the mosaics, about 28 m
SCREEN, LOOKED_UP, LOG, LIST = (HERE / f for f in ("new_land_screen.csv", "planned_projects_looked_up.csv", "planned_projects_log.csv", "planned_projects.geojson"))
KNOWN, AREAS = HERE / "finished_projects.geojson", OUT / "planned_areas.parquet"
CITIES = sorted(k for s in SETS.values() for k in s["cities"])
SET_OF = {k: code for code, s in SETS.items() for k in s["cities"]}
YEARS = ("nl", "nyc", "hou")                                                                         # city sets with published building years
folder = lambda code: DATA / f"raw_{code}/planned"


def each(work, jobs):
    with ProcessPoolExecutor(4) as pool:
        return list(pool.map(work, jobs))


def outlines_of(cells, crs):
    return gpd.GeoSeries([shapely.Polygon([(o, a) for a, o in h3.cell_to_boundary(z)]) for z in cells], crs=4326).to_crs(crs).to_numpy()


# ---------------------------------------------------------------- the map and the satellites

def named(code):
    """Every named polygon of 10 to 400 ha among the land uses and the districts of Overture."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.fs as pafs
    fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
    (x0, y0, x1, y1), box, out = SETS[code]["bbox"], lambda k: pc.field("bbox", k), []
    here = (box("xmin") < x1) & (box("xmax") > x0) & (box("ymin") < y1) & (box("ymax") > y0)
    for theme, kind in (("base", "land_use"), ("divisions", "division_area")):
        d = ds.dataset(f"{OVERTURE_BUCKET}/theme={theme}/type={kind}/", filesystem=fs, format="parquet")
        t = d.to_table(columns=["id", "names", "geometry", "subtype", "class"], filter=here & pc.is_valid(pc.field("names", "primary"))).to_pandas()
        t["name"] = t.names.map(lambda n: n["primary"])
        t["other names"] = t.names.map(lambda n: "; ".join(dict.fromkeys(v for _, v in (n["common"] if n["common"] is not None else []) if v and v != n["primary"])))
        out.append(t.drop(columns="names").assign(layer=kind))
    t = pd.concat(out, ignore_index=True).drop_duplicates("id")
    g = gpd.GeoDataFrame(t.drop(columns="geometry"), geometry=gpd.GeoSeries.from_wkb(t.geometry), crs=4326)
    b = g.bounds
    g = g[g.geom_type.isin(["Polygon", "MultiPolygon"]) & (b.maxx - b.minx < .3) & (b.maxy - b.miny < .3)].to_crs(SETS[code]["crs"])      # regions and countries are far too large, and may not fit the map projection
    g["geometry"] = g.geometry.make_valid()
    g["hectares"] = g.area / 1e4
    folder(code).mkdir(exist_ok=True)
    g[g.hectares.between(*SIZE_HA)].sort_values("id").to_parquet(folder(code) / "named.parquet", index=False)
    return f"{code}: {g.hectares.between(*SIZE_HA).sum()} named areas of {SIZE_HA[0]} to {SIZE_HA[1]} ha"


def around(city):
    """The study area of a city in degrees, with a margin of about 2 km."""
    h = pd.read_parquet(OUT / "spatial_hexagons.parquet", columns=["city", "x", "y"]).query("city == @city")
    lon, lat = Transformer.from_crs(SETS[SET_OF[city]]["crs"], 4326, always_xy=True).transform(h.x.to_numpy(), h.y.to_numpy())
    return lon.min() - .02, lat.min() - .02, lon.max() + .02, lat.max() + .02


def satellites(job):
    """One window around a city: built surface (m2 in every hectare) of 2000 and 2020, or one of the two Landsat mosaics (four bands)."""
    city, what = job
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")
    w, s, e, n = around(city)
    path = folder(SET_OF[city]) / f"{city}_{what}.npz"
    if path.exists():
        return f"{city} {what}: there already"
    if what == "surface":
        x, y = Transformer.from_crs(4326, "ESRI:54009", always_xy=True).transform([w, e, w, e], [s, n, n, s])
        out = {}
        for year in (2000, 2020):
            with rasterio.open(f"/vsicurl/{GHSL}/ghs-built-s/r2023a/54009/100m/{year}/GHS_BUILT_S_E{year}_GLOBE_R2023A_54009_100_V1_0.tif") as src:
                at = from_bounds(min(x) - 500, min(y) - 500, max(x) + 500, max(y) + 500, src.transform).round_offsets().round_lengths()
                out[str(year)], out["transform"] = src.read(1, window=at), np.array(src.window_transform(at))[:6]
        np.savez_compressed(path, **out)
        return f"{city} {what}"
    cols, rows = round((e - w) / DEGREE), round((n - s) / DEGREE)
    v = np.zeros((4, rows, cols), np.uint8)
    for top in range(int(np.ceil(s / 10)) * 10, int(np.ceil(n / 10)) * 10 + 1, 10):
        for left in range(int(np.floor(w / 10)) * 10, int(np.floor(e / 10)) * 10 + 1, 10):
            tile = f"{abs(top):02d}{'N' if top >= 0 else 'S'}_{abs(left):03d}{'E' if left >= 0 else 'W'}"
            with rasterio.open(f"/vsicurl/{LANDSAT}_{what}_{tile}.tif") as src:
                c, r = round((w - src.transform.c) / DEGREE), round((src.transform.f - n) / DEGREE)
                a, b, c1, r1 = max(c, 0), max(r, 0), min(c + cols, src.width), min(r + rows, src.height)
                if a < c1 and b < r1:
                    v[:, b - r:r1 - r, a - c:c1 - c] = src.read(window=Window(a, b, c1 - a, r1 - b))
    np.savez_compressed(path, v=v, west=w, north=n)
    return f"{city} {what}"


def cut(shape, to, size):
    """The part of a grid that a shape covers: rows, columns, and which cells lie inside."""
    x0, y0, x1, y1 = shape.bounds
    (c0, r0), (c1, r1) = ~to * (x0, y1), ~to * (x1, y0)
    c0, r0, c1, r1 = max(int(c0) - 1, 0), max(int(r0) - 1, 0), min(int(c1) + 2, size[1]), min(int(r1) + 2, size[0])
    return slice(r0, r1), slice(c0, c1), geometry_mask([shape], (r1 - r0, c1 - c0), to * rasterio.Affine.translation(c0, r0), invert=True)


def signs(g, city):
    """Two signs of building since 2000 for the areas of a city. unbuilt: the share of today's built surface that was not there in 2000. change: how little the pattern inside the area
    in the mosaic of about 2000 looks like that of 2024 (one minus the correlation of the pixels, averaged over the four bands). The second also sees land that was built over before and rebuilt."""
    s = np.load(folder(SET_OF[city]) / f"{city}_surface.npz")
    first, last = (np.load(folder(SET_OF[city]) / f"{city}_{k}.npz") for k in ("first", "last"))
    to, a, b = rasterio.Affine(DEGREE, 0, float(first["west"]), 0, -DEGREE, float(first["north"])), first["v"], last["v"]
    seen, out = (a > 0).all(0) & (b > 0).all(0), []
    for flat, round_ in zip(g.to_crs("ESRI:54009").geometry, g.to_crs(4326).geometry):
        r, c, m = cut(flat, rasterio.Affine(*s["transform"]), s["2000"].shape)
        old, new = (s[k][r, c][m].sum() for k in ("2000", "2020"))
        r, c, m = cut(round_, to, seen.shape)
        m &= seen[r, c]
        alike = [np.corrcoef(a[k, r, c][m], b[k, r, c][m])[0, 1] for k in range(4)] if m.sum() > 60 else np.nan
        out.append((np.clip(1 - old / new, 0, 1) if new else np.nan, 1 - np.mean(alike)))
    return np.array(out).T


# ---------------------------------------------------------------- official building years, where they are published

def years(code):
    """Position, ground area and share built since 2000 of every building with an official year."""
    raw = DATA / f"raw_{code}"
    if code == "nl":                                                                                 # BAG, through 3DBAG
        d = pd.concat([pd.read_parquet(f) for f in sorted((raw / "bag3d").glob("*.parquet"))]).dropna(subset="identificatie").drop_duplicates("identificatie")
        return pd.DataFrame({"x": d.cx, "y": d.cy, "ground": d.b3_opp_grond, "new": (d.oorspronkelijkbouwjaar >= SINCE) * 1.})
    if code == "nyc":                                                                                # building footprints of the city, at the middle of their lot; their area is given in web mercator
        f = pd.concat([pd.read_csv(p) for p in sorted((raw / "pluto").glob("f*.csv"))])
        d = f[f.feature_code.isin([2100, 2110, 5100, 5110]) & (f.construction_year > 0)].merge(pd.read_parquet(raw / "pluto/plots.parquet")[["bbl", "latitude", "longitude"]], left_on="mappluto_bbl", right_on="bbl")
        x, y = Transformer.from_crs(4326, SETS[code]["crs"], always_xy=True).transform(d.longitude.to_numpy(), d.latitude.to_numpy())
        return pd.DataFrame({"x": x, "y": y, "ground": d.shape_area * np.cos(np.radians(d.latitude)) ** 2, "new": (d.construction_year >= SINCE) * 1.})
    import pyogrio                                                                                   # Houston: the buildings on the plot (HCAD), for the footprints of the map
    part = []
    for name in ("building_res.txt", "building_other.txt"):
        with zipfile.ZipFile(raw / "hcad/buildings_2026.zip").open(name) as f:
            part.append(pd.read_csv(f, sep="\t", encoding="latin-1", usecols=["acct", "date_erected", "im_sq_ft"], dtype=str, quoting=3, on_bad_lines="skip"))
    d = pd.concat(part)
    d["acct"], d["year"], d["area"] = d.acct.str.strip(), pd.to_numeric(d.date_erected, errors="coerce"), pd.to_numeric(d.im_sq_ft, errors="coerce").fillna(0) + 1
    d = d[d.year.between(1800, 2027)]
    d["new"] = (d.year >= SINCE) * d.area
    d = d.groupby("acct")[["area", "new"]].sum()
    f = pd.read_parquet(raw / "floor_features.parquet", columns=["x", "y", "A"])
    x, y = Transformer.from_crs(SETS[code]["crs"], 2278, always_xy=True).transform(f.x.to_numpy(), f.y.to_numpy())
    _, _, plots, (number,) = pyogrio.raw.read(f"/vsizip/{raw}/hcad/parcels_2026.zip/Parcels.gdb", columns=["HCAD_NUM_1"], bbox=(x.min(), y.min(), x.max(), y.max()), force_2d=True)
    plain = np.array([p is not None and struct.unpack("<I", bytes(p[1:5]))[0] in (3, 6) for p in plots])
    i, j = shapely.STRtree(shapely.from_wkb(plots[plain], on_invalid="ignore")).query(shapely.points(x, y), predicate="within")
    m = d.reindex(pd.Series(number[plain][j]).astype(str).str.strip()).groupby(i).sum(min_count=1).dropna()
    return pd.DataFrame({"x": f.x[m.index], "y": f.y[m.index], "ground": f.A[m.index], "new": m.new / m.area})


def inside(shapes, x, y):
    """Which points lie in which shape."""
    return shapely.STRtree(shapely.points(np.asarray(x, float), np.asarray(y, float))).query(shapes, predicate="contains")


# ---------------------------------------------------------------- the automatic checks

def measure(code):
    """Everything the automatic checks need, for every named area of a city set that lies at least half in the built hexagons of a study area."""
    warnings.filterwarnings("ignore")
    g, crs = gpd.read_parquet(folder(code) / "named.parquet"), SETS[code]["crs"]
    h = pd.read_parquet(OUT / "spatial_hexagons.parquet")
    h = h[h.city.isin(SETS[code]["cities"])].reset_index(drop=True)
    cells, shapes = outlines_of(h.r9, crs), g.geometry.to_numpy()
    i, j = shapely.STRtree(cells).query(shapes, predicate="intersects")
    part = shapely.area(shapely.intersection(shapes[i], cells[j]))
    land = part / shapely.area(cells[j]) * h.usable_m2.to_numpy()[j]
    q = pd.DataFrame({"i": i, "city": h.city.to_numpy()[j], "part": part, "land": land, "m": land * h["minutes to main centre"].to_numpy()[j]}).groupby(["i", "city"]).sum().reset_index()
    q = q.sort_values("part").drop_duplicates("i", keep="last").set_index("i").reindex(range(len(g)))
    g["city"], g["inside"], g["minutes"] = q.city.to_numpy(), (q.part / shapely.area(shapes)).to_numpy(), np.exp(q.m / q.land).to_numpy()
    g = g[(g.inside >= INSIDE) & np.isfinite(g.minutes)].reset_index(drop=True)
    t = pd.read_parquet(OUT / "spatial_places.parquet", columns=["city", "minutes to main centre"])
    limits = np.exp(t.groupby("city")["minutes to main centre"].quantile([1 / 3, 2 / 3]).unstack())
    g["ring"] = 1 + (g.minutes.to_numpy()[:, None] > limits.loc[g.city].to_numpy()).sum(1)

    shapes = g.geometry.to_numpy()
    f = pd.read_parquet(DATA / f"raw_{code}/floor_features.parquet", columns=["A", "x", "y"])          # ground area and middle of every building
    x, y, A = (f[k].to_numpy(float) for k in ("x", "y", "A"))
    i, j = inside(shapes, x, y)
    g["buildings"], g["ground"] = np.bincount(i, minlength=len(g)), np.bincount(i, A[j], len(g))
    start = np.r_[0, np.bincount(i, minlength=len(g)).cumsum()]
    j, built = j[np.argsort(i, kind="stable")], []
    for n, s in enumerate(shapes):                                                                   # hectares with a building: a large one counts for all hectares whose middle lies within its own size
        x0, y0, x1, y1 = s.bounds
        gx, gy = np.meshgrid(np.arange(x0 + 50, x1 + 50, 100), np.arange(y0 + 50, y1 + 50, 100))
        m, some, k = shapely.contains_xy(s, gx, gy), np.zeros(gx.shape, bool), j[start[n]:start[n + 1]]
        some[np.minimum((y[k] - y0) // 100, gx.shape[0] - 1).astype(int), np.minimum((x[k] - x0) // 100, gx.shape[1] - 1).astype(int)] = True
        for b in k[A[k] > 2500]:
            some |= np.hypot(gx - x[b], gy - y[b]) < np.sqrt(A[b]) / 2 + 25
        built.append((some & m).sum() / max(m.sum(), 1))
    g["built"] = built
    for city, k in g.groupby("city").groups.items():
        g.loc[k, "unbuilt in 2000"], g.loc[k, "change"] = signs(g.loc[k], city)
    if code in YEARS:
        d = years(code)
        i, j = inside(shapes, d.x, d.y)
        ground = np.bincount(i, d.ground.to_numpy()[j], len(g))
        g["dated"], g["since 2000"] = ground / np.maximum(g.ground, 1), np.bincount(i, (d.ground * d.new).to_numpy()[j], len(g)) / np.maximum(ground, 1)
    known = gpd.read_file(KNOWN).query("city in @SETS[@code]['cities']").to_crs(crs)
    g["known"] = [next((n for n, k in zip(known["project"], known.geometry) if overlap(s, k) > OVERLAP), "") for s in shapes]
    return g.to_crs(4326)


def overlap(a, b):
    """The shared area as a share of the smaller one."""
    return a.intersection(b).area / min(a.area, b.area) if a.intersects(b) else 0.


def two(q):
    return np.column_stack([np.sqrt(q["unbuilt in 2000"]), q.change])


def screen(g):
    """Learns from the areas with official years how likely the two signs mean that at least 60% was built since 2000. Every city set counts the same, and is judged by a fit without it."""
    from sklearn.linear_model import LogisticRegression
    warnings.filterwarnings("ignore")
    q = g[g["class"].isin(USES) & (g.dated >= DATED) & (g.ground > 5000) & g.change.notna()].copy()
    q["set"], q["new"] = q.city.map(SET_OF), q["since 2000"] >= SHARE
    learn = lambda q: LogisticRegression(C=1e6).fit(two(q), q.new, sample_weight=1 / q.groupby("set").new.transform("size"))
    for s in YEARS:
        i = q.set == s
        q.loc[i, "chance"] = learn(q[~i]).predict_proba(two(q[i]))[:, 1]
    rebuilt = q["unbuilt in 2000"] < .35
    for limit in (UNLIKELY, .05, LIKELY):
        ok = q.chance >= limit
        print(f"chance of at least {100 * limit:.0f}%: finds {(ok & q.new).sum()} of {q.new.sum()} areas built since 2000 ({(ok & q.new & ~rebuilt).sum()} of {(q.new & ~rebuilt).sum()} on land mostly unbuilt in 2000, {(ok & q.new & rebuilt).sum()} of {(q.new & rebuilt).sum()} on land that was built over), "
              f"rejects {(~ok & ~q.new).sum()} of {(~q.new).sum()} older ones, and is right in {100 * q.new[ok].mean():.0f}%")
    m = learn(q)
    pd.DataFrame({"term": ["constant", "square root of the share unbuilt in 2000", "change of the pattern between about 2000 and 2024"], "value": np.r_[m.intercept_, m.coef_[0]].round(4)}).to_csv(SCREEN, index=False)
    print(f"learned from {len(q)} areas: {q.groupby('set').new.agg(['size', 'sum']).rename(columns={'size': 'areas', 'sum': 'built since 2000'}).to_dict('index')} -> {SCREEN.name}")


def areas():
    g = pd.concat(each(measure, list(SETS)), ignore_index=True)
    screen(g)
    b = pd.read_csv(SCREEN).value.to_numpy()
    g["chance"] = 1 / (1 + np.exp(-(b[0] + two(g) @ b[1:])))
    g.to_parquet(AREAS, index=False)
    print(len(g), "named areas;", int((g["class"].isin(USES)).sum()), "of them for homes, offices, shops or without a use on the map")


def rejected(a):
    """The first automatic check that an area fails, in this order."""
    official = a.dated >= DATED
    if a["class"] not in USES or a.subtype in ("county", "country"):
        return f"other use on the map: {a['class'].replace('_', ' ')}"
    if a.known:
        return f"overlaps a project of task 7e: {a.known}"
    if a.built < BUILT:
        return f"not largely complete: a building on {100 * a.built:.0f}% of its hectares"
    if official and a["since 2000"] < SHARE:
        return f"built before 2000: {100 * a['since 2000']:.0f}% of the ground area is newer, by official years"
    if not official and not a.chance >= UNLIKELY:
        return "built before 2000, by satellite" if a.chance == a.chance else "no satellite data"
    return ""


# ---------------------------------------------------------------- the draw

def draw(per_ring=PER_RING, ahead=0):
    """Goes through the named areas of every ring in random order, with what was found for those that were looked up. Returns the log, the projects, and the areas to look up next."""
    g = gpd.read_parquet(AREAS)
    found = pd.read_csv(LOOKED_UP, dtype={"kept": bool}).drop_duplicates("id", keep="last").set_index("id") if LOOKED_UP.exists() else pd.DataFrame(columns=["kept"])
    log, kept, todo = [], [], []
    for n, city in enumerate(CITIES):
        mine, flat = [], g[g.city == city].to_crs(SETS[SET_OF[city]]["crs"]).sort_values("id")
        for ring in (1, 2, 3):
            r, have, looked, missing = flat[flat.ring == ring], 0, 0, 0
            for place, i in enumerate(np.random.default_rng([SEED, n, ring]).permutation(len(r)), 1):
                a = r.iloc[i]
                why = rejected(a) or next((f"overlaps a project already kept: {k['name']}" for k in mine if overlap(a.geometry, k.geometry) > OVERLAP), "")
                row = {"city": city, "ring": ring, "place in the order": place, "of": len(r), "id": a.id, "name": a["name"], "other names": a["other names"], "on the map": f"{a.subtype or ''}, {a['class']}", "hectares": a.hectares, "minutes": a.minutes}
                if not why:
                    looked += 1
                    if a.id not in found.index:
                        todo.append(row | {"unbuilt in 2000": a["unbuilt in 2000"], "change": a.change, "chance": a.chance, "since 2000": a["since 2000"], "built": a.built, "looked": looked})
                        missing += 1
                        if missing >= ahead * (per_ring - have) or looked >= per_ring * LOOK_UPS:
                            break
                        continue
                    row |= found.loc[a.id].dropna().to_dict()
                    if found.kept[a.id]:
                        have += 1
                        mine.append(a)
                        kept.append(a)
                log.append(row | {"rejected because": why or (row.get("because", "") if not row["kept"] else ""), "looked up": not why})
                if have == per_ring or looked == per_ring * LOOK_UPS:
                    break
    return pd.DataFrame(log), kept, pd.DataFrame(todo)


def enough():
    """Two projects per ring; if that gives fewer than 80 in all, a third per ring in the same order, then a fourth, and so on."""
    per_ring = PER_RING
    while True:
        log, kept, todo = draw(per_ring, ahead=1)
        if len(todo) or len(kept) >= AT_LEAST:
            return per_ring, log, kept, todo
        per_ring += 1


def write():
    per_ring, log, kept, todo = enough()
    assert not len(todo), f"{len(todo)} areas still have to be looked up"
    text = ["in English", "planned by", "built", "used for", "sources"]
    log = log.assign(hectares=log.hectares.round(1), minutes=log.minutes.round(1), kept=log["rejected because"] == "").drop(columns="because")
    log[["city", "ring", "place in the order", "of", "name", "other names", "on the map", "hectares", "minutes", "kept", "rejected because", "looked up", *text, "id"]].to_csv(LOG, index=False)
    row = log.set_index("id")
    k = gpd.GeoDataFrame([{"project": a["name"], "city": a.city, "ring": a.ring, "hectares": round(a.hectares, 1), "minutes": round(a.minutes, 1), "built over in 2000, %": round(100 * (1 - a["unbuilt in 2000"])), "since 2000, by official years, %": round(100 * a["since 2000"]) if a.dated >= DATED else None,
                           "since 2000, chance by satellite, %": round(100 * a.chance), **{t: row[t][a.id] for t in text}, "id": a.id, "geometry": gpd.GeoSeries([a.geometry], crs=SETS[SET_OF[a.city]]["crs"]).to_crs(4326).iloc[0]} for a in kept], crs=4326)
    k["geometry"] = shapely.set_precision(k.geometry.to_numpy(), 1e-6)
    k.to_file(LIST, driver="GeoJSON")
    print(f"{len(k)} projects, {per_ring} per ring at most; {len(log)} areas gone through, {log['looked up'].sum()} looked up\n" + k.groupby(["city", "ring"]).size().unstack(fill_value=0).to_string())
    print(log[~log.kept]["rejected because"].str.split(":").str[0].value_counts().to_string())


if __name__ == "__main__":
    for part in sys.argv[1:]:
        if part == "named":
            print("\n".join(each(named, list(SETS))))
        elif part == "satellites":
            print("\n".join(each(satellites, [(k, w) for k in CITIES for w in ("surface", "first", "last")])))
        elif part in ("areas", "write"):
            {"areas": areas, "write": write}[part]()
        elif part == "next":
            _, kept, todo = draw(enough()[0], ahead=int(sys.argv[2]) if len(sys.argv) > 2 else 1)
            print(len(kept), "projects so far;", len(todo), "areas to look up now\n" + todo.round(2).to_string(index=False))
            break
