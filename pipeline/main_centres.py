"""The main centres of the height model, and minutes by car to them. The rule was written first: docs/published_centres.md.

Centres    the middle of the published prime locations of Ahlfeldt, Albers and Behrens, very dense clusters of business services, if it lies in the
           study area of its city. A city without any keeps the centre of config.py. No height, floor area or building volume is used
Minutes    same roads, speeds and method as s06_car_access.py, from every hexagon to
             nearest   the centre that takes the fewest minutes: the driver "minutes to main centre" of model_height.py
             largest   the first centre in the authors' ranking by jobs
             present   the centre of config.py, which the live model and the study areas use
             any       the nearest of all published centres in the study area, whichever city they were published for; for comparison only

Needs shape_all.zip and PL-data.csv from https://github.com/Ahlfeldt/AABPL-toolkit (SHAPEFILES and DATA, GlobalCities; commit 05c4b40, MIT licence,
(c) 2024 Gabriel M. Ahlfeldt) in data/prime_locations/.
Run (after s06):  python3 main_centres.py list          -> main_centres.csv, the centres of all cities
                  CITYSET=rom python3 main_centres.py   -> data/out_<set>/centre_minutes.parquet; the roads stay on disk for checks/centre_simulation.py
"""
import sys

import geopandas as gpd
import h3
import numpy as np
import pandas as pd

from config import CITIES, DATA, OUT, RAW, ROOT, SETS

PRIME = {"amsterdam": 1, "rotterdam": 97, "utrecht": 119, "kuala_lumpur": 55, "dubai": 31, "riyadh": 96, "london": 61, "sydney": 111, "tokyo": 117, "new_york": 79, "manila": 92, "seoul": 106,
         "singapore": 108, "sao_paulo": 112, "houston": 48, "santiago": 104, "istanbul": 50, "bangkok": 7}      # their city numbers; Manila is called Quezon City there
LIST, LIMIT_MIN = ROOT / "pipeline/main_centres.csv", 180


def published():
    """Every published prime location with its middle in one of our study areas or published for one of our cities, and whether it is used."""
    prime = gpd.read_file(f"zip://{DATA / 'prime_locations/shape_all.zip'}").rename(columns={"PLrankByCi": "rank", "PLID_Globa": "id"})
    share = pd.read_csv(DATA / "prime_locations/PL-data.csv", encoding="latin1").set_index("PLID_Global")
    out = []
    for key, s in SETS.items():
        x0, y0, x1, y1 = s["bbox"]
        q = prime.cx[x0:x1, y0:y1].to_crs(s["crs"])
        assert set(prime.id[prime.metro_id.isin([PRIME.get(k) for k in s["cities"]])]) <= set(q.id)
        middle = q.centroid
        ll = middle.to_crs(4326)
        here = pd.read_parquet(DATA / f"out_{key}/grid.parquet", columns=["h3", "city"]).set_index("h3").city
        for i in q.index:
            own = next((k for k in s["cities"] if PRIME.get(k) == q.metro_id[i]), None)
            lies_in = here.get(h3.latlng_to_cell(ll[i].y, ll[i].x, 10))
            if own or lies_in:
                assert q.geometry[i].contains(middle[i])
                out.append({"published_for": own or share.metro[q.id[i]], "lies_in": lies_in, "id": q.id[i], "rank": int(q["rank"][i]), "share_of_jobs": share.PL_TS_emp_pct[q.id[i]], "lon": ll[i].x, "lat": ll[i].y, "used": own is not None and own == lies_in})
        for k, c in s["cities"].items():
            if k not in PRIME:
                out.append({"published_for": "not published", "lies_in": k, "id": "present centre", "rank": 1, "lon": c["centre"][0], "lat": c["centre"][1], "used": True})
    return pd.DataFrame(out).sort_values(["lies_in", "published_for", "rank"], ignore_index=True)


def roads():
    """The road links of s06_car_access.py, read once and kept on disk."""
    import s06_car_access as car
    f = RAW / "car_links.npz"
    if not f.exists():
        links, where = car.road_links()
        names = pd.unique(pd.concat([links.a, links.b]))
        code = dict(zip(names, range(len(names))))
        np.savez(f, a=links.a.map(code), b=links.b.map(code), t=links.t, at=np.array([where[c] for c in names]))
    z = np.load(f)
    return pd.DataFrame({k: z[k] for k in "abt"}), z["at"]


def car_minutes(points):
    """Minutes by car from every hexagon of the city set (rows, by res-9 cell) to every point (columns, by the index of points: lon, lat)."""
    import s06_car_access as car
    kept = roads()
    car.road_links, car.LIMIT_MIN = lambda: kept, LIMIT_MIN
    grid = pd.read_parquet(OUT / "grid.parquet", columns=["h3"])
    origins = car.with_xy(pd.unique(np.array([h3.cell_to_parent(c, 9) for c in grid.h3])), "r9")
    zones = points.assign(**dict(zip("xy", car.to_local.transform(points.lon.to_numpy(), points.lat.to_numpy()))))
    return pd.DataFrame(car.car_times(origins, zones), index=origins.r9, columns=points.index)


def by_cell(name, column):
    """A column of a res-10 table, by res-9 cell."""
    t = pd.read_parquet(OUT / name, columns=["h3", column])
    return t.groupby(np.array([h3.cell_to_parent(x, 9) for x in t.h3]))[column].first()


def minutes():
    listed = pd.read_csv(LIST).query("lies_in in @CITIES").reset_index(drop=True)
    today = pd.DataFrame([{"lies_in": k, "lon": v["centre"][0], "lat": v["centre"][1]} for k, v in CITIES.items()], index=[f"today, {k}" for k in CITIES])
    t = car_minutes(pd.concat([listed, today]))
    city, out = by_cell("grid.parquet", "city").reindex(t.index), pd.DataFrame(index=t.index, columns=["nearest", "largest", "present", "any"], dtype=float)
    for k in CITIES:
        i, own = (city == k).to_numpy(), listed[listed.lies_in == k]
        used, all_published = own[own.used], own[own.id != "present centre"]
        out.loc[i, "nearest"] = t.loc[i, used.index].min(axis=1)
        out.loc[i, "largest"] = t.loc[i, used["rank"].idxmin()]
        out.loc[i, "present"] = t.loc[i, f"today, {k}"]
        out.loc[i, "any"] = t.loc[i, (all_published if len(all_published) else used).index].min(axis=1)
    gap = (out.present - by_cell("access_hex.parquet", "t_main").reindex(t.index)).abs().max()
    print(f"minutes to the present centre, largest gap to s06: {gap:.1e} | missing {int((~np.isfinite(out)).sum().sum())} | longest {out.max().max():.0f}")
    print(out.groupby(city.to_numpy()).median().round(1).to_string())
    out.assign(city=city).rename_axis("r9").reset_index().to_parquet(OUT / "centre_minutes.parquet", index=False)


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        t = published()
        t.to_csv(LIST, index=False, float_format="%.5f")
        print(t.to_string(index=False))
        print("published for our cities:", int(t.published_for.isin(PRIME).sum()), "| used:", int((t.used & t.published_for.isin(PRIME)).sum()))
    else:
        minutes()
