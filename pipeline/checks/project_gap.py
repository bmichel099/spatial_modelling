"""Where does the gap between finished projects and the other places come from? Only where years and floor areas are official: New York City, Houston and the four Dutch cities.
Rules: docs/planned_projects.md, section 6. No pass mark.

Average floors are here floor area / ground area from the records.
  New York   one row per plot: floor area and year from PLUTO 26v3, ground area from the city's building footprints. "told": the number of floors that PLUTO records for the plot,
             which is that of its tallest building
  Houston    one row per plot: floor area and years from HCAD 2026, ground area from the footprints of the map whose middle lies on the plot
  Dutch      one row per building: usable floor area of its units and year from BAG, ground area from 3DBAG. Buildings without a unit (sheds, garages) are left out

records    the three tables                                                                            -> data/out/official_buildings.parquet
sites      1 buildings since 2000 against all buildings on the same sites of about 70 ha, per ring
projects   2 every project against the other buildings since 2000 around it                            -> project_gap.csv
pluto      3 the figure we were given for New York: buildings since 2010, close to the main centre and far from it

Run from pipeline/ (after project_model.py heights):  python3 checks/project_gap.py records sites projects pluto
"""
import struct
import sys
import zipfile
from pathlib import Path

import h3
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from config import DATA, OUT, SETS
from model_spatial import TABLE, main_centres
from planned_projects import YEARS, inside
from project_model import everything
from spatial_model import BAND_M

RECORDS, RESULTS = OUT / "official_buildings.parquet", Path(__file__).resolve().parent / "project_gap.csv"
FT2, SINCE, FEWEST, WIDER_M = .09290304, 2000, 10, 2000
floors = lambda d: d.floor.sum() / d.ground.sum()


# ---------------------------------------------------------------- the records

def new_york():
    raw = DATA / "raw_nyc/pluto"
    d = pd.read_parquet(raw / "plots.parquet", columns=["bbl", "latitude", "longitude", "bldgarea", "yearbuilt", "numfloors"]).dropna(subset=["latitude"])
    f = pd.concat([pd.read_csv(p, usecols=["mappluto_bbl", "feature_code", "shape_area"]) for p in sorted(raw.glob("f*.csv"))])
    d["ground"] = d.bbl.map(f[f.feature_code.isin([2100, 2110, 5100, 5110])].groupby("mappluto_bbl").shape_area.sum()) * np.cos(np.radians(d.latitude)) ** 2      # the area is given in web mercator
    x, y = Transformer.from_crs(4326, SETS["nyc"]["crs"], always_xy=True).transform(d.longitude.to_numpy(), d.latitude.to_numpy())
    return pd.DataFrame({"set": "nyc", "x": x, "y": y, "floor": d.bldgarea * FT2, "ground": d.ground, "year": d.yearbuilt, "told": d.numfloors})


def houston():
    import pyogrio
    raw, part = DATA / "raw_hou", []
    for name in ("building_res.txt", "building_other.txt"):
        with zipfile.ZipFile(raw / "hcad/buildings_2026.zip").open(name) as f:
            part.append(pd.read_csv(f, sep="\t", encoding="latin-1", usecols=["acct", "date_erected", "im_sq_ft"], dtype=str, quoting=3, on_bad_lines="skip"))
    d = pd.concat(part)
    d["acct"], d["year"], d["floor"] = d.acct.str.strip(), pd.to_numeric(d.date_erected, errors="coerce"), pd.to_numeric(d.im_sq_ft, errors="coerce") * FT2
    d = d[d.year.between(1800, 2027) & (d.floor > 0)].sort_values("floor")
    d = d.groupby("acct").agg(floor=("floor", "sum"), year=("year", "last"))                          # the year of the largest building on the plot
    f = pd.read_parquet(raw / "floor_features.parquet", columns=["x", "y", "A"])
    x, y = Transformer.from_crs(SETS["hou"]["crs"], 2278, always_xy=True).transform(f.x.to_numpy(), f.y.to_numpy())
    _, _, plots, (number,) = pyogrio.raw.read(f"/vsizip/{raw}/hcad/parcels_2026.zip/Parcels.gdb", columns=["HCAD_NUM_1"], bbox=(x.min(), y.min(), x.max(), y.max()), force_2d=True)
    plain = np.array([p is not None and struct.unpack("<I", bytes(p[1:5]))[0] in (3, 6) for p in plots])
    i, j = shapely.STRtree(shapely.from_wkb(plots[plain], on_invalid="ignore")).query(shapely.points(x, y), predicate="within")
    m = pd.DataFrame({"acct": pd.Series(number[plain][j]).astype(str).str.strip().to_numpy(), "x": f.x.to_numpy()[i], "y": f.y.to_numpy()[i], "A": f.A.to_numpy()[i], "building": i}).drop_duplicates("building").sort_values("A")
    m = m.groupby("acct").agg(x=("x", "last"), y=("y", "last"), ground=("A", "sum"))                  # the plot stands where its largest building stands
    d = m.join(d, how="inner")
    return pd.DataFrame({"set": "hou", "x": d.x, "y": d.y, "floor": d.floor, "ground": d.ground, "year": d.year})


def dutch():
    read = lambda folder, columns: pd.concat([x[columns] for x in map(pd.read_parquet, sorted((DATA / "raw_nl" / folder).glob("*.parquet"))) if len(x)]).dropna(subset="identificatie").drop_duplicates("identificatie")
    b = read("bag3d", ["identificatie", "b3_opp_grond", "oorspronkelijkbouwjaar", "cx", "cy"]).set_index("identificatie").apply(pd.to_numeric, errors="coerce")
    b.index = b.index.str.replace("NL.IMBAG.Pand.", "", regex=False)
    v = read("vbo", ["identificatie", "status", "oppervlakte", "pandidentificatie"])
    v = v[v.status.str.contains("in gebruik|Verbouw", case=False, na=False)].assign(m2=lambda d: pd.to_numeric(d.oppervlakte, errors="coerce"))
    v = v[v.m2.between(1, 100_000)]
    b["floor"] = v.groupby(v.pandidentificatie.astype(str).str.split(",").str[0].str.strip()).m2.sum()
    return pd.DataFrame({"set": "nl", "x": b.cx, "y": b.cy, "floor": b.floor, "ground": b.b3_opp_grond, "year": b.oorspronkelijkbouwjaar})


def records():
    d = pd.concat([new_york(), houston(), dutch()], ignore_index=True)
    d = d[(d.floor > 0) & (d.ground > 0) & d.year.between(1000, 2027)].reset_index(drop=True)
    at = np.empty(len(d), object)
    for code, i in d.groupby("set").indices.items():
        lon, lat = Transformer.from_crs(SETS[code]["crs"], 4326, always_xy=True).transform(d.x.to_numpy()[i], d.y.to_numpy()[i])
        at[i] = [h3.latlng_to_cell(a, o, 8) for a, o in zip(lat, lon)]
    t = pd.read_parquet(TABLE, columns=["city", "hexagon", "set", "x", "y", "minutes to main centre"])
    ring = t.groupby("city")["minutes to main centre"].rank(pct=True)
    t["ring"] = np.where(ring <= 1 / 3, 1, np.where(ring <= 2 / 3, 2, 3))
    t = t[t.set.isin(YEARS)].set_index("hexagon")
    d["site"], d["city"], d["ring"] = at, pd.Series(at).map(t.city), pd.Series(at).map(t.ring)
    c = main_centres().groupby("city").first()
    d["km"] = np.hypot(d.site.map(t.x) - d.city.map(c.x), d.site.map(t.y) - d.city.map(c.y)) / 1000  # from the middle of the site to the largest main centre
    d.to_parquet(RECORDS, index=False)
    print(d.groupby("set").agg(rows=("floor", "size"), floor_km2=("floor", lambda v: v.sum() / 1e6), ground_km2=("ground", lambda v: v.sum() / 1e6), since_2000=("year", lambda v: (v >= SINCE).mean()), on_a_site=("city", lambda v: v.notna().mean())).round(2).to_string())


# ---------------------------------------------------------------- 1 and 3: recent buildings against all buildings on the same sites

def compare(d, since):
    """For every site with at least ten recent buildings: average floors of these, of all buildings and of the older ones."""
    q = d.assign(new=d.year >= since)
    g = q.groupby(["set", "city", "ring", "site"])
    s = pd.DataFrame({"n": g.new.sum(), "all": g.floor.sum() / g.ground.sum(), "km": g.km.first()})
    s = s.join(q[q.new].groupby(["set", "city", "ring", "site"])[["floor", "ground"]].sum()).join(q[~q.new].groupby(["set", "city", "ring", "site"])[["floor", "ground"]].sum(), rsuffix=" of the older ones")
    s = s[s.n >= FEWEST].reset_index()
    s["recent"], s["older"] = s.floor / s.ground, s["floor of the older ones"] / s["ground of the older ones"]
    return s


def summary(s):
    """Recent / all: the typical site (average on the log scale), the plain average, and all sites taken together; and recent / older."""
    return pd.Series({"sites": len(s), "recent floors": np.exp(np.log(s.recent).mean()), "all floors": np.exp(np.log(s["all"]).mean()), "recent / all": np.exp(np.log(s.recent / s["all"]).mean()), "plain average": (s.recent / s["all"]).mean(),
                      "all sites together": (s.floor.sum() / s.ground.sum()) / ((s["all"] * (s.ground + s["ground of the older ones"].fillna(0))).sum() / (s.ground + s["ground of the older ones"].fillna(0)).sum()), "recent / older": np.exp(np.log(s.recent / s.older).mean())})


def sites():
    d = pd.read_parquet(RECORDS).dropna(subset="city")
    s = compare(d, SINCE)
    out = s.groupby(["set", "ring"]).apply(summary, include_groups=False)
    print(f"1 BUILDINGS SINCE {SINCE} AGAINST ALL BUILDINGS on the same sites, with at least {FEWEST} recent ones\n" + out.round(2).to_string())
    print("Dutch cities one by one:\n" + s[s.set == "nl"].groupby(["city", "ring"]).apply(summary, include_groups=False)[["sites", "recent / all"]].unstack().round(2).to_string())
    out.round(4).to_csv(OUT / "project_gap_sites.csv")


def pluto():
    """Floor area / measured outlines, as everywhere, beside what comes out with the recorded number of floors of each plot: its floor area then stands on floor area / floors of ground."""
    d = pd.read_parquet(RECORDS).query("set == 'nyc'").dropna(subset="city")
    q = d[d.told > 0].assign(ground=lambda q: q.floor / q.told)
    band = lambda s: pd.cut(s.km, [0, 6, 16, np.inf], labels=["within 6 km", "6 to 16 km", "beyond 16 km"])
    out, by_floors = (s.groupby(band(s), observed=True).apply(summary, include_groups=False) for s in (compare(d, 2010), compare(q, 2010)))
    out = out.join(by_floors[["sites", "recent / all"]].add_suffix(", recorded floors"))
    print("3 NEW YORK, plots built since 2010 against all plots, sites with at least 10 new ones (we were told 1.8 within 6 km and 1.2 beyond 16 km)\n" + out.round(2).to_string())
    out.round(4).to_csv(OUT / "project_gap_pluto.csv")
    q = q.assign(outlines=d.ground[q.index], built=np.where(q.year >= 2010, "since 2010", "before"), by_km=band(q), by_floors=pd.cut(q.told, [0, 6, 20, np.inf], labels=["up to 6 floors", "7 to 20 floors", "more than 20 floors"]))
    ground = pd.concat([q.groupby(["built", k], observed=True).agg(plots=("told", "size"), ground=("ground", "sum"), outlines=("outlines", "sum")).rename_axis(["built", "which"]) for k in ("by_km", "by_floors")])
    ground = ground.assign(share=ground.ground / ground.outlines)[["plots", "share"]]
    print("ground that the floor area would need, spread over the recorded number of floors / measured outlines\n" + ground.round(2).to_string())
    ground.round(4).to_csv(OUT / "project_gap_ground.csv")


# ---------------------------------------------------------------- 2: projects against the other recent buildings around them

def projects():
    d, (info, _, places, _, _), out = pd.read_parquet(RECORDS), everything(), []
    by = {k: v.reset_index(drop=True) for k, v in d.groupby("set")}
    for p, (_, r) in zip(places.found, info.iterrows()):
        if p.set not in YEARS:
            continue
        within = lambda shape: by[p.set].iloc[inside([shape], by[p.set].x, by[p.set].y)[1]]
        own, around = within(p.shape), within(p.band)
        if not len(own):                                                                              # New Jersey has no records
            continue
        recent, m = around[around.year >= SINCE], BAND_M
        if len(recent) < FEWEST:
            recent, m = within(p.shape.buffer(WIDER_M).difference(p.shape)).query("year >= @SINCE"), WIDER_M
        out.append({"list": r.list, "project": r["project"], "city": r.city, "set": p.set, "ring": r.ring, "hectares": r.hectares, "buildings": len(own), "since 2000, %": 100 * own.ground[own.year >= SINCE].sum() / own.ground.sum(), "floors": floors(own),
                    "floors as in the equation": r.observed, "recent buildings around": len(recent), "within m": m, "recent around": floors(recent), "all around": floors(around)})
    out = pd.DataFrame(out)
    out["project / recent around"], out["recent around / all around"] = out.floors / out["recent around"], out["recent around"] / out["all around"]
    out.round(3).to_csv(RESULTS, index=False)
    mean = lambda v: np.exp(np.log(v).mean())
    show = lambda q: pd.Series({"projects": len(q), "floors": mean(q.floors), "recent around": mean(q["recent around"]), "project / recent around": mean(q["project / recent around"]), "taller than the recent ones": (q["project / recent around"] > 1).sum(), "recent around / all around": mean(q["recent around / all around"])})
    print("2 PROJECTS AGAINST THE OTHER BUILDINGS SINCE 2000 AROUND THEM\n" + out.drop(columns="set").round(2).to_string(index=False))
    for k, q in out.groupby("list"):
        print(f"\n{k}, per ring\n{q.groupby('ring').apply(show, include_groups=False).round(2).to_string()}\nper city set\n{q.groupby('set').apply(show, include_groups=False).round(2).to_string()}\nall: {show(q).round(2).to_dict()}")


if __name__ == "__main__":
    for part in sys.argv[1:]:
        {"records": records, "sites": sites, "projects": projects, "pluto": pluto}[part]()
