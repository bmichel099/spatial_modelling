"""The masterplan tool: what the height model expects on a site, and what a plan could add to it. One page per site, for readers without statistics.
What it does and by which rules was written first: docs/masterplan_tool.md. The height model is used as it is. Heights around the site are never an input.

site.json     anywhere under data/, which git ignores, next to the drawings it names (GeoJSON or shapefile, any coordinates)
  title, city, boundary     needed
  about                     a sentence or two under the title
  centres                   {"name": [lon, lat], ..}: needed where no published business centre covers the city; elsewhere, a large centre that is missing
  stations                  [{"name": .., "lon": .., "lat": .., "links": {"neighbour on the line": minutes or null, ..}}], or "reach": stations within 30 minutes
  streets                   centrelines of the whole layout; they replace today's streets inside the site. Lines that cross become a junction: leave out bridges and tunnels
  water, parks              new water and parks
  steep_land                "in" counts land steeper than 15% as usable; else it is taken out
  planning_limit            {"text": .., "source": ..}
  proposed_floors           average floors of the proposal

Output: result.json and page.html next to it. The page is made from result.json alone (masterplan_page.py)
Run from pipeline/:  python3 masterplan.py ../data/sites/<name>/site.json          (about a minute: it opens the data of all 24 cities)
"""
import contextlib
import difflib
import io
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from datetime import date
from functools import cached_property, lru_cache
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

import config
from config import DATA, ON_THE_MAP, ROOT, SETS
from masterplan_page import AREA, page

PIPELINE = ROOT / "pipeline"
sys.path.append(str(PIPELINE / "checks"))
from metro_candidates import CANDIDATES, RADIUS_KM, use               # cities outside the 24 whose data can be on disk

KNOWN = [k for k in SETS if k not in CANDIDATES]                      # the 24 cities of the model. Another city is added for one run only (find_city)
KEYS = {"title", "city", "boundary", "about", "centres", "stations", "streets", "water", "parks", "steep_land", "planning_limit", "proposed_floors"}
NEEDED = ["model_table", "hex_floors", "terrain_r9", "causes_r9", "centre_minutes", "stations_network", "stations_links"]             # tables of a city
SMALL_HA, LEAST = 30, {"water": 1e5, "parks": 5e4}                    # smaller sites are compared with places of 10 ha, others of 70 ha; m2 from which the model knows water and parks
KMH, STOP_MIN, WALK_KMH, CHANGE_MIN, WALK_M, REACH_MIN = 40, 1, 5, 3, 400, 30             # stations, as in station_network.py
JOIN_M, CLIP_M, AROUND_M, JUNCTIONS_M = 20, 1300, 150, 800            # streets: ends that are joined; the last two as in s04_network.py
FEW_STREETS, UNBUILT, HARDLY_BUILT, RUNWAY_M = .5, .35, .08, 1200
SIMILAR, RECENT, EXAMPLES, PER_CITY, APART_M, NAMED_WITHIN_M, SAME_M = 100, 30, 10, 2, 2000, 1500, 300
BAND_M, LITTLE_BUILT = 900, .05                                       # the benchmark: around the site as around the projects (checks/project_model.py); share of that land under buildings below which there is none
MODEL, ALONE, AVERAGE = "height model", "distance alone", "city average"
QUARTERS = {"low": .25, "half": .5, "high": .75, "top": .9}


class Stop(SystemExit):
    """Something the user has to put right first, in plain words."""


# ---------------------------------------------------------------- the site file

plain = lambda s: re.sub("[^a-z]", "", unicodedata.normalize("NFKD", str(s)).lower())
alike = lambda s: re.sub(r"\W", "", str(s).casefold())
label = lambda code, key: {"den_haag": "The Hague"}.get(key, SETS[code]["cities"][key]["name"])


def find_city(name):
    """City set and key of a city. One outside the 24 needs its data on disk (checks/two_new_cities.py); it is added to the settings of this run only."""
    wanted = {"thehague": "denhaag"}.get(plain(name), plain(name))
    for code, s in SETS.items():
        for key, c in s["cities"].items():
            if wanted in (plain(key), plain(c["name"])):
                return code, key
    ready = {k: c for k, c in CANDIDATES.items() if all((DATA / f"out_{k}/{f}.parquet").exists() for f in NEEDED)}
    for code, c in ready.items():
        if wanted == plain(c["name"]):
            SETS[code] = dict(crs=c["crs"], cities={code: {"name": c["name"], "centre": c["centre"], "max_radius_km": RADIUS_KM}}, bbox=c["bbox"])
            return code, code
    cities = [label(k, x) for k in KNOWN for x in SETS[k]["cities"]] + [c["name"] for c in ready.values()]
    raise Stop(f"There are no data for {name} yet. Cities that are ready: {', '.join(cities)}. A new city needs mapped buildings and the usual steps first (checks/two_new_cities.py).")


def published(code, key):
    """The published business centres that a city is measured to (prime locations of Ahlfeldt, Albers and Behrens). Some cities have none."""
    if code in KNOWN:
        return pd.read_csv(PIPELINE / "main_centres.csv").query("lies_in == @key and used and id != 'present centre'")[["id", "lon", "lat"]]
    g = gpd.read_file(f"zip://{DATA / 'prime_locations/shape_all.zip'}", bbox=SETS[code]["bbox"])
    middle, here = g.to_crs(SETS[code]["crs"]).centroid.to_crs(4326), set(pd.read_parquet(DATA / f"out_{code}/grid.parquet", columns=["h3"]).h3)
    t = pd.DataFrame({"id": g.PLID_Globa, "lon": middle.x, "lat": middle.y})
    return t[[h3.latlng_to_cell(y, x, 10) in here for x, y in zip(t.lon, t.lat)]]


def read_site(path):
    """The site file, with its drawings in the coordinates of the city. What is missing or wrong stops the tool here, before any data are opened."""
    path = Path(path).resolve()
    if DATA.resolve() not in path.parents:
        raise Stop(f"Keep site files under {DATA}/. Git ignores that folder, so nothing about a project can be published by accident.")
    s = json.loads(path.read_text())
    if missing := [k for k in ("title", "city", "boundary") if not s.get(k)]:
        raise Stop(f"The site file does not say: {', '.join(missing)}.")
    if unknown := set(s) - KEYS:
        raise Stop(f"The site file has entries that the tool does not know: {', '.join(sorted(unknown))}. It knows: {', '.join(sorted(KEYS))}.")
    if not isinstance(s.get("proposed_floors") or 1, (int, float)):
        raise Stop('"proposed_floors" is one number: the average floors of the proposal.')
    code, key = find_city(s["city"])
    crs, (x0, y0, x1, y1) = SETS[code]["crs"], SETS[code]["bbox"]

    def drawing(name, kind):
        if not s.get(name):
            return None
        g = gpd.read_file(path.parent / s[name])
        if g.crs is None:
            raise Stop(f"{s[name]} does not say which coordinates it uses. A shapefile needs its .prj file.")
        g = g.to_crs(crs).geometry.force_2d().make_valid().explode()
        g = g[g.geom_type == kind]
        if g.empty:
            raise Stop(f"{s[name]} holds no {'lines' if kind == 'LineString' else 'areas'}.")
        return g.union_all()
    s |= {"code": code, "key": key, "name": label(code, key), "folder": path.parent, "streets": drawing("streets", "LineString"), **{k: drawing(k, "Polygon") for k in ("boundary", "water", "parks")}}
    points = {**(s.get("centres") or {}), **{f"station {p['name']}": (p["lon"], p["lat"]) for p in s.get("stations") or []}}
    if far := [k for k, (lon, lat) in points.items() if not (x0 < lon < x1 and y0 < lat < y1)]:
        raise Stop(f"Not in or near {s['name']}: {', '.join(far)}. Positions are written as longitude, then latitude.")
    if published(code, key).empty and not s.get("centres"):
        raise Stop(f'No published business centre covers {s["name"]}. Add one or more to "centres" in the site file, as {{"name": [longitude, latitude]}}. The tool does not guess them, because they can decide the result.')
    return s


def minutes_to(code, centres):
    """Minutes by car from every hexagon of a city to the nearest of the centres entered by hand. In a process of its own, because the steps of the model
    read the city from config.py when they are opened."""
    with tempfile.TemporaryDirectory() as folder:
        f = Path(folder) / "minutes.parquet"
        done = subprocess.run([sys.executable, __file__, "minutes", code, json.dumps(centres), str(f)], capture_output=True, text=True, env={**os.environ, "CITYSET": code if code in KNOWN else ""})
        if done.returncode:
            raise RuntimeError(done.stderr)
        t = pd.read_parquet(f)
    if cut_off := [k for k in t if not t[k].min() < 60]:
        raise Stop(f"No road leads from the city to {', '.join(cut_off)}. Check the position: longitude, then latitude.")
    return t.min(axis=1)


def write_minutes(code, centres, f):
    if code not in KNOWN:
        use(code)
    from main_centres import car_minutes
    car_minutes(pd.DataFrame(centres, index=["lon", "lat"]).T).to_parquet(f)


# ---------------------------------------------------------------- stations and streets, measured as the model does

def network(code, planned=()):
    """The open stations of a city, the planned ones among them, and how many others each reaches within 30 minutes. A planned station is joined to its
    neighbours on the line, at 40 km/h plus a minute per stop if no minutes are given, and on foot to stations within 400 m (station_network.py)."""
    st, links = (pd.read_parquet(DATA / f"out_{code}/stations_{k}.parquet") for k in ("network", "links"))
    latin = names(code, "station")
    far, j = cKDTree(latin[["x", "y"]]).query(st[["x", "y"]])
    st = st.assign(planned=False, latin=np.where(far < SAME_M, latin.name.to_numpy()[j], st.name))
    if not planned:
        return st[st.open]
    at = gpd.GeoSeries.from_xy([p["lon"] for p in planned], [p["lat"] for p in planned], crs=4326).to_crs(SETS[code]["crs"])
    t = pd.concat([st, pd.DataFrame({"x": at.x, "y": at.y, "name": [p["name"] for p in planned], "latin": [p["name"] for p in planned], "open": True, "planned": True})], ignore_index=True)
    xy, rows = t[["x", "y"]].to_numpy(), [links[["a", "b", "minutes"]]]
    for i, p in enumerate(planned, len(st)):
        if p.get("reach") is None and not p.get("links"):
            raise Stop(f'Station {p["name"]}: name the stations it is linked to ("links"), or say how many it reaches within 30 minutes ("reach"). It cannot be credited without.')
        km = np.hypot(*(xy - xy[i]).T) / 1000
        wanted = p.get("links") or {}
        for name, minutes in (wanted if isinstance(wanted, dict) else dict.fromkeys(wanted)).items():
            same = [j for j in np.flatnonzero(t.open & ((t.name.map(alike) == alike(name)) | (t.latin.map(alike) == alike(name)))) if j != i]
            if not same:
                raise Stop(f'Station {p["name"]}: no station on the map is called "{name}". Closest names: {", ".join(difflib.get_close_matches(name, t.latin.dropna(), 3)) or "none"}. '
                           f'Stations nearby: {", ".join(t.latin[np.argsort(km)].dropna().iloc[1:8])}.')
            j = min(same, key=lambda j: km[j])
            rows.append(pd.DataFrame({"a": [i], "b": [j], "minutes": [minutes if minutes is not None else km[j] / KMH * 60 + STOP_MIN]}))
        close = np.flatnonzero(t.open & (km * 1000 <= WALK_M) & (np.arange(len(t)) != i))
        rows.append(pd.DataFrame({"a": i, "b": close, "minutes": 1.3 * km[close] / WALK_KMH * 60 + CHANGE_MIN}))
    q = pd.concat(rows)
    q = pd.DataFrame({"a": q[["a", "b"]].min(axis=1).astype(int), "b": q[["a", "b"]].max(axis=1).astype(int), "minutes": q.minutes}).groupby(["a", "b"]).minutes.min().reset_index()
    trip = dijkstra(csr_matrix((q.minutes, (q.a, q.b)), shape=(len(t), len(t))), directed=False, limit=REACH_MIN)
    given = [np.nan] * len(st) + [np.nan if p.get("reach") is None else p["reach"] for p in planned]
    t["reach"] = np.where(np.isnan(given), (trip <= REACH_MIN).sum(axis=1) - 1, given)
    return t[t.open]


def rail(points, stations):
    """The driver "rail station" of model.py at any point: closeness on foot times the log of the stations it reaches, the best of the eight nearest.
    Also how far that station is, in km, and how many it reaches."""
    from base import near
    from model import WALK
    d, j = cKDTree(stations[["x", "y"]]).query(points, k=np.arange(1, min(8, len(stations)) + 1))
    reach = stations.reach.to_numpy(float)[j]
    v = near(WALK * d) * np.log1p(reach)
    best = np.arange(len(v)), v.argmax(1)
    return v[best], d[best] / 1000, reach[best]


def joined(old, new, site):
    """Today's streets outside the site and the new layout inside it. The layout is cut wherever its lines cross, and joined where an end lies within 20 m of a
    street outside."""
    lines = lambda g: [p for p in shapely.get_parts(g) if p.geom_type == "LineString" and p.length > .01]
    outside, layout = lines(shapely.difference(old, site)), lines(shapely.node(shapely.intersection(new, site.buffer(JOIN_M))))
    ends = pd.Series([shapely.Point(np.round(c, 2)).wkb for p in layout for c in (p.coords[0], p.coords[-1])]).value_counts()
    tree, cuts, links = shapely.STRtree(outside), {}, []
    for end in shapely.from_wkb(ends.index[ends == 1].to_numpy()):
        for i in tree.query_nearest(end, max_distance=JOIN_M, all_matches=False):
            at = outside[i].project(end)
            cuts.setdefault(i, {0., outside[i].length}).add(at)
            links.append(shapely.LineString([end, outside[i].interpolate(at)]))
    for i, at in cuts.items():
        at = sorted(at)
        links += [shapely.ops.substring(outside[i], a, z) for a, z in zip(at, at[1:])]
    return lines(shapely.set_precision([*(p for i, p in enumerate(outside) if i not in cuts), *layout, *links], .01))


def junctions(code, hexagons, site=None, layout=None):
    """Junctions within a walk of 800 m of every hexagon, counted as in s04_network.py on the streets around it. A layout replaces the streets inside the site."""
    from cityseer.metrics import networks
    from cityseer.tools import graphs
    from cityseer.tools import io as cio
    crs, raw, out = SETS[code]["crs"], DATA / f"raw_{code}", DATA / f"out_{code}"
    part = pd.DataFrame([(c, x) for x in hexagons for c in h3.cell_to_children(x, 10)], columns=["h3", "r9"])
    part = part.merge(pd.read_parquet(out / "grid.parquet", columns=["h3", "x", "y"], filters=[("h3", "in", part.h3.tolist())]))
    streets = gpd.read_parquet(raw / "overture_roads.parquet", columns=["geometry"]).geometry
    streets = streets.iloc[streets.sindex.query(shapely.MultiPoint(part[["x", "y"]].to_numpy()).convex_hull.buffer(CLIP_M), predicate="intersects")].to_numpy()
    if layout is not None:
        streets = joined(streets, layout, site)
    before = logging.root.manager.disable
    logging.disable(logging.CRITICAL)                                 # cityseer reports every step
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        G = graphs.nx_remove_filler_nodes(cio.nx_from_generic_geopandas(gpd.GeoDataFrame(geometry=list(streets), crs=crs)))
        for _, d in G.nodes(data=True):
            d["live"] = True
        nodes, _, structure = cio.network_structure_from_nx(G, crs=crs)
        nodes = pd.DataFrame(networks.node_centrality_shortest(structure, nodes, distances=[JUNCTIONS_M]))
    logging.disable(before)
    urban = gpd.read_file(out / "study_areas.gpkg", layer="urban_centre").buffer(1000).union_all()
    nodes = nodes[shapely.contains_xy(urban, nodes.x.astype(float), nodes.y.astype(float))]
    tree, v = cKDTree(nodes[["x", "y"]]), nodes[f"cc_density_{JUNCTIONS_M}"].to_numpy(float)
    part["n"] = [v[i].mean() if i else v[k] for i, k in zip(tree.query_ball_point(part[["x", "y"]], AROUND_M), tree.query(part[["x", "y"]])[1])]
    return part.groupby("r9").n.mean().reindex(hexagons).to_numpy()


# ---------------------------------------------------------------- the model, opened once for any number of sites

def split(z, w):
    """How much each column of z adds to log(average of exp(sum of z)), with the weights w. The columns add up exactly: a logarithmic mean split."""
    e, w = np.exp(z.sum(1)), w / w.sum()
    L = lambda a: np.divide(a - 1, np.log(a), out=np.ones_like(a), where=np.abs(a - 1) > 1e-9)
    return (w * L(e) / L(np.array([w @ e]))) @ z


class Tool:
    """The height model and every place it was measured on. A city outside the 24 must be known by then (find_city); it is never compared with, only measured."""

    def __init__(self):
        import base
        import model_height as mh
        self.mh, self.b, self.city, self.row, self.cells = mh, mh.b, mh.city, base.row, base.cells.set_index("r9")
        self.new = [k for k in mh.NAMES if k not in KNOWN]
        t = pd.read_csv(PIPELINE / "height_coefficients.csv").dropna(subset=["where"]).set_index(["outcome", "where", "driver"]).coefficient
        order = [("in place", k) for k in mh.DRIVERS] + [(where, k) for where in ("surroundings", "wider area") for k in mh.NEARBY]
        self.beta = np.array([[t[outcome, *k] for outcome in mh.OUTCOMES] for k in order])
        self.published = Equation(self, "published")
        self.sums = mh.sums(self.published.X, mh.Y)
        limits = pd.read_csv(PIPELINE / "lever_limits.csv").set_index("lever")
        self.credit, self.street_limit = limits.loc["station", ["low", "central", "high"]].astype(float).to_dict(), float(limits.high["street layout"])
        self.ranges = pd.read_csv(PIPELINE / "height_ranges.csv").query("used").set_index(["size", "expected floors", "outcome"])[["low", "high"]]
        self.projects = pd.read_csv(PIPELINE / "project_benchmark.csv").set_index("group").to_dict("index")

    @lru_cache(None)
    def observed(self, size):
        """Every place of this size as it was observed: which, average and tall floors, coverage."""
        t, o, _, _ = self.mh.places(size, *self.published.values)
        return t.join(o)

    @lru_cache(None)
    def average(self, town, size):
        """The average building of a city, over its places of this size: average floors, tall floors, coverage."""
        mh, t, unit = self.mh, self.observed(size).query("city == @town").set_index("hexagon"), self.mh.SITES[size][1]
        q = self.b[(self.city == town) & self.b[unit].isin(t.index)]
        foot = q.groupby(unit).foot.sum()
        return {mh.FLOORS: q.gfa.sum() / q.foot.sum(), mh.TALL: (t[mh.TALL] * foot).sum() / foot.sum(), mh.COVER: q.foot.sum() / q.usable_m2.sum()}

    def means(self, X, size, t):
        """The seven drivers in place of some places, relative to their city: the mean of their hexagons, by usable land."""
        land, by = self.b.usable_m2, [self.city, self.b[self.mh.SITES[size][1]].to_numpy()]
        z = pd.DataFrame(X[:, :len(self.mh.DRIVERS)] * land.to_numpy()[:, None]).groupby(by).sum()
        return z.div(land.groupby(by).sum(), axis=0).loc[list(zip(t.city, t.hexagon))].to_numpy()

    @lru_cache(None)
    def places(self, size):
        """Every place of this size: its floors relative to its city, whether most of it was built after 2000, whether it belongs to the 24 cities, and its drivers."""
        mh, b, unit, t = self.mh, self.b, self.mh.SITES[size][1], self.observed(size)
        land = mh.read("causes_r9.parquet", "r9").reindex(b.r9)[["built_2000", "built_2020"]].groupby(b[unit].to_numpy()).sum().reindex(t.hexagon)
        average = pd.DataFrame({k: self.average(k, size) for k in t.city.unique()}).T.loc[t.city].reset_index(drop=True)
        recent = (land.built_2000 < UNBUILT * land.built_2020) & (land.built_2020 > 0)
        return t.assign(relative=t[mh.FLOORS] / average[mh.FLOORS], recent=recent.to_numpy(), known=t.set.isin(KNOWN)), self.means(self.published.X, size, t)

    @lru_cache(None)
    def yardstick(self, size, outcome):
        """For the similarity score: the average distance between places in the drivers, each times its effect on the outcome, and the score that 95 in 100 places stay
        below when their own city is left out."""
        t, z = self.places(size)
        t, z = t[t.known], z[t.known] * self.beta[:z.shape[1], list(self.mh.OUTCOMES).index(outcome)]
        some = z[np.random.default_rng(0).choice(len(z), 1000, replace=False)]
        average = np.mean([cdist(q, z).mean() for q in np.array_split(some, 20)])
        nearest = np.concatenate([cKDTree(z[t.set != k]).query(z[t.set == k])[0] for k in KNOWN])
        return average, np.quantile(nearest / average, .95)


class Equation:
    """The height model with one way to measure the position in the city: minutes to the published centres, to centres entered by hand, or access to jobs.
    The last is only a check, so its weights are worked out here, from the same 24 cities."""

    def __init__(self, tool, name, town=None, minutes=None, jobs=False):
        mh, first = tool.mh, tool.mh.DRIVERS[0]
        self.name, self.minutes, self.own, self.drivers = name, minutes, mh.OWN, [mh.JOBS if jobs else first, *mh.NEARBY]
        if minutes is not None:
            self.own = mh.OWN.assign(**{first: np.where(tool.city == town, np.log(minutes.reindex(tool.b.r9).to_numpy()), mh.OWN[first])})
        self.X = mh.design(self.drivers, own=self.own)
        self.beta = mh.fit(*mh.sums(self.X, mh.Y, np.isin(mh.sets, KNOWN)))[0] if jobs else tool.beta
        self.values = mh.expected(self.X, self.beta)


# ---------------------------------------------------------------- one site

class Site:
    """A site with its plan, laid over the hexagons of the model. spec: what read_site() returns."""

    def __init__(self, spec, tool):
        self.spec, self.tool, self.code, self.town, self.ground = spec, tool, spec["code"], spec["key"], spec["boundary"]
        self.crs, self.raw, self.out, self.here = SETS[self.code]["crs"], DATA / f"raw_{self.code}", DATA / f"out_{self.code}", tool.city == self.town
        self.size = "9 ha" if self.ground.area < SMALL_HA * 1e4 else "70 ha"
        self.measure_land()
        layout = spec.get("streets")
        self.stations_today, self.stations = network(self.code), network(self.code, spec.get("stations") or [])
        self.density = self.cell.node_density_800.to_numpy()
        self.density_plan = self.density if layout is None else junctions(self.code, list(self.ids), self.ground, layout)
        self.today = self.drivers(self.stations_today)
        self.plan = self.drivers(self.stations_today, planned=True)
        self.with_station = self.drivers(self.stations, planned=True)

    def measure_land(self):
        """Which part of which hexagon belongs to the site, and how much of it can be used: without water, parks and land steeper than 15%."""
        cells = self.tool.cells[self.tool.cells.city == self.town]
        area = gpd.GeoSeries([self.ground.buffer(300)], crs=self.crs).to_crs(4326).iloc[0]
        ids = pd.unique(np.array([x for p in shapely.get_parts(area) for x in h3.geo_to_cells(p, 9)]))
        part = gpd.GeoSeries([shapely.Polygon([(x, y) for y, x in h3.cell_to_boundary(i)]) for i in ids], index=ids, crs=4326).to_crs(self.crs).intersection(self.ground)
        part = part[part.area > 1]
        self.ids = part.index[part.index.isin(cells.index)]
        self.outside = 1 - part[self.ids].area.sum() / part.area.sum() if len(part) else 1
        if self.outside > .5:
            raise Stop(f"More than half of the site lies outside the study area of {self.spec['name']}, where nothing is measured yet.")
        self.cell, self.terrain = cells.loc[self.ids], pd.read_parquet(self.out / "terrain_r9.parquet").set_index("r9").loc[self.ids]
        on_map = lambda k: shapely.union_all(gpd.read_parquet(self.raw / f"overture_{k}.parquet").geometry.make_valid().clip(self.ground).to_numpy())
        self.wet, self.green = on_map("water"), on_map("parks")
        dry = part.difference(shapely.union_all([self.wet, self.green]))
        dry_plan = dry.difference(shapely.union_all([g for g in (self.large("water"), self.large("parks")) if g is not None])).area
        steep = (self.terrain.steep / (1 - self.cell.water_m2 / self.cell.cell_area_m2).clip(lower=.01)).clip(0, 1)
        flat = 1 - steep if self.spec.get("steep_land") != "in" else 1 + 0 * steep
        flat = flat.reindex(part.index).fillna(np.average(flat, weights=dry.area[self.ids] + 1))                            # outside the study area: as inside
        self.part, self.land, self.steep = part.area[self.ids].to_numpy(), (dry.area * flat)[self.ids].to_numpy(), float((dry.area * (1 - flat)).sum())
        self.usable, self.usable_plan = float((dry.area * flat).sum()), float((dry_plan * flat).sum())
        if self.land.sum() < 1:
            raise Stop("Nothing of this site can be built on: on today's map it is all water, park or steep land.")

    def large(self, k):
        """New water above 10 ha and new parks above 5 ha. Smaller ones stay part of the land: the model does not know them, and ordinary places have them too."""
        g = [p for p in shapely.get_parts(self.spec.get(k)) if p.area > LEAST[k]]
        return shapely.union_all(g) if g else None

    def small(self):
        return sum(p.area for k in LEAST for p in shapely.get_parts(self.spec.get(k)) if p.area <= LEAST[k])

    # ------------------------------------------------ drivers

    def drivers(self, stations, planned=False):
        """The drivers in place of every hexagon, built or not, as in model.py and model_height.py. planned: with the streets, water and parks of the plan."""
        from base import near
        from model_table import STATION_CAP_M
        mh, c, at = self.tool.mh, self.cell, shapely.points(self.cell[["x", "y"]].to_numpy())

        def km(column, k):
            new = self.large(k) if planned else None
            return c[column] if new is None else np.fmin(c[column], shapely.distance(at, new.boundary) / 1000)
        v = pd.DataFrame({"rail station": rail(c[["x", "y"]], stations)[0], "tram stop": near(c.d_tram_m.clip(upper=STATION_CAP_M)), "street junctions": np.log1p(self.density_plan if planned else self.density),
                          "water": near(1000 * km("d_water_km", "water")), "park": near(1000 * km("d_park_km", "parks")), "slope": np.log1p(self.terrain.slope), mh.JOBS: c.log_cma_car}, index=self.ids)
        return v.fillna(mh.OWN[self.here].mean())

    @cached_property
    def around(self):
        """The drivers of the surroundings and of the wider area of every hexagon, from the built hexagons there, as in design(). No plan changes them."""
        from base import RINGS
        mh, row, own = self.tool.mh, self.tool.row, self.tool.mh.OWN[self.tool.mh.NEARBY]
        average, v = own[self.here].mean().to_numpy(), own.to_numpy()
        rings = [[row[z] for k in RINGS for z in h3.grid_ring(x, k) if z in row] for x in self.ids]
        surroundings = np.array([v[i].mean(0) if i else average for i in rings]) - [mh.around(own[k])[self.here].mean() for k in own]
        wider = own[self.here].groupby(self.tool.b.r6[self.here]).mean().reindex([h3.cell_to_parent(x, 6) for x in self.ids]).to_numpy() - average
        return np.hstack([surroundings, np.nan_to_num(wider)])

    def rows(self, eq, v):
        """The row of every hexagon in an equation: its drivers and those around it, minus the average of the city."""
        first = v[eq.drivers[0]] if eq.minutes is None else np.log(eq.minutes.loc[self.ids])
        return np.hstack([np.column_stack([first, v[eq.drivers[1:]]]) - eq.own.loc[self.here, eq.drivers].mean().to_numpy(), self.around])

    def credited(self, v):
        """The streets of a plan as they count on coverage: in full up to the average of the city, and with at most +10% beyond it."""
        k, w = "street junctions", self.tool.beta[self.tool.mh.DRIVERS.index("street junctions"), 2]
        mean, old, new = self.tool.mh.OWN[k][self.here].mean(), self.today[k], v[k]
        beyond = (new.clip(lower=mean) - old.clip(lower=mean)).clip(upper=np.log1p(self.tool.street_limit) / w)
        return v.assign(**{k: old + new.clip(upper=mean) - old.clip(upper=mean) + beyond})

    # ------------------------------------------------ figures

    @lru_cache(None)
    def level(self, eq):
        """What turns the equation into floors and shares in this city, and the expected floors of its places of this size (places() of model_height.py)."""
        t, _, p, level = self.tool.mh.places(self.size, *eq.values)
        here = t.city == self.town
        return level[here].iloc[0], p[self.tool.mh.FLOORS][here]

    def figures(self, eq, v=None):
        """Average floors, tall floors and coverage of the site. v: the drivers with the plan. Of these, only streets count, on coverage. Hexagons are weighted by
        the land they have today, so that new water or a new park changes the usable land and nothing else."""
        mh, level, z = self.tool.mh, self.level(eq)[0], self.rows(eq, self.today) @ eq.beta
        foot, cover = self.land * np.exp(z[:, 2]), z[:, 2] if v is None else self.rows(eq, self.credited(v)) @ eq.beta[:, 2]
        return {mh.FLOORS: level[mh.FLOORS] * np.average(np.exp(z[:, 0]), weights=foot), mh.TALL: level[mh.TALL] * np.average(np.exp(z[:, 1]), weights=foot * np.exp(z[:, 0])),
                mh.COVER: level[mh.COVER] * np.average(np.exp(cover), weights=self.land)}

    def station(self, eq, credit):
        """What the new stations multiply average floors by. The credit counts in full for a station 400 m away on foot that reaches 40 others, and in part for one
        further away or with fewer connections. If there is a station already, only the improvement counts."""
        k = "rail station"
        share = ((self.with_station[k] - self.plan[k]) / self.tool.mh.CHANGE[k][1]).clip(0, 1)
        z = self.rows(eq, self.today) @ eq.beta
        return float(np.average((1 + credit) ** share, weights=self.land * np.exp(z[:, 2] + z[:, 0])))

    def third(self, eq):
        """The third of the city that the site falls in, by its expected average floors."""
        below = (self.level(eq)[1] <= self.figures(eq)[self.tool.mh.FLOORS] * (1 + 1e-9)).mean()
        return ["low", "middle", "high"][int(np.clip(np.ceil(3 * below), 1, 3)) - 1]

    @cached_property
    def city_places(self):
        """Which hexagons make up the places of this city, and in which place each lies."""
        t, unit = self.tool.observed(self.size), self.tool.b[self.tool.mh.SITES[self.size][1]]
        i = np.flatnonzero(self.here & unit.isin(t.hexagon[t.city == self.town]))
        return i, unit.iloc[i].to_numpy()

    def buildings(self, eq):
        """The share of every built hexagon in the ground covered by buildings in the city: with these weights, an average is one over buildings."""
        (i, place), b = self.city_places, self.tool.b
        t = pd.DataFrame({"foot": b.foot.iloc[i].to_numpy(), "expected": eq.values[1][i] * b.usable_m2.to_numpy()[i]}).groupby(place).transform("sum")
        w = t.foot * eq.values[1][i] * b.usable_m2.to_numpy()[i] / t.expected
        return (w / w.sum()).to_numpy()

    def contributions(self, eq):
        """From the average building of the city to the site: one factor per driver, one for the surroundings and the wider area. They multiply to the result."""
        n, i, lines = len(self.tool.mh.DRIVERS), self.city_places[0], [*eq.drivers, "area around"]
        parts = lambda X, j: np.column_stack([X[:, :n] * eq.beta[:n, j], X[:, n:] @ eq.beta[n:, j]])
        today, plan = self.rows(eq, self.today), self.rows(eq, self.credited(self.plan))
        floors = split(parts(today, 0), self.land * np.exp(today @ eq.beta[:, 2])) - split(parts(eq.X[i], 0), self.buildings(eq))
        cover = split(parts(plan, 2), self.land) - split(parts(eq.X[i], 2), self.tool.b.usable_m2.to_numpy()[i])
        return pd.DataFrame({"floors": np.exp(floors), "coverage": np.exp(cover)}, lines)

    def conditions(self, eq):
        """The drivers on the site and at the average building of the city, in units that can be read."""
        b, w, land = self.tool.b.iloc[self.city_places[0]], self.buildings(eq), self.land / self.land.sum()
        both = lambda column, of=(None, None): [land @ (self.cell[column] if of[0] is None else of[0]), w @ (b[column].fillna(b[column].mean()) if of[1] is None else of[1])]
        here, there = (rail(q[["x", "y"]], self.stations_today)[1:] for q in (self.cell, b))
        tram = self.tool.cells.d_tram_m / 1000                                                                              # as far as it is: b stops at 5 km
        return {"minutes": both(None, (eq.minutes[self.ids], eq.minutes[b.r9])), "station km": both(None, (here[0], there[0])), "station reach": both(None, (here[1], there[1])),
                "tram km": both(None, (tram[self.ids], tram[b.r9])) if tram[self.tool.cells.city == self.town].min() < 5 else None,
                "junctions": both("node_density_800"), "junctions planned": land @ self.density_plan,
                "water km": both("d_water_km"), "park km": both("d_park_km"), "slope": both(None, (self.terrain.slope, self.tool.mh.terrain.slope.iloc[self.city_places[0]]))}

    # ------------------------------------------------ similar places

    def similar(self, eq):
        """The places outside the city whose drivers are most like those of the site, and how unusual the site is. A new station counts in the score and not in the
        search: places near stations are taller for reasons that cannot be told apart from the station."""
        mh, (t, z) = self.tool.mh, self.tool.places(self.size)
        n, others, floors = z.shape[1], (t.known & (t.set != self.code)).to_numpy(), self.tool.average(self.town, self.size)[mh.FLOORS]
        t, z = t[others].reset_index(drop=True), z[others]

        def far(v, outcome):
            site = (self.land / self.land.sum()) @ self.rows(eq, v)[:, :n]
            return np.sqrt((((z - site) * self.tool.beta[:n, list(mh.OUTCOMES).index(outcome)]) ** 2).sum(1))
        score = {}
        for k in (mh.FLOORS, mh.COVER):
            unit, limit = self.tool.yardstick(self.size, k)
            score[k] = {"score": far(self.with_station, k).min() / unit, "limit": limit}
        order = np.argsort(far(self.plan, mh.FLOORS), kind="stable")
        recent, order_all = order[t.recent.to_numpy()[order]][:RECENT], order[:SIMILAR]
        bands = lambda i: (t.relative.iloc[i].quantile(list(QUARTERS.values())) * floors).set_axis(list(QUARTERS)).to_dict()
        return {"number": SIMILAR, "cities": t.city.iloc[order_all].nunique(), "floors": bands(order_all), "each": sorted(t.relative.iloc[order_all] * floors),
                "recent among": int(t.recent.iloc[order_all].sum()), "recent number": RECENT, "recent": bands(recent), "score": score, "marks held": self.marks(eq),
                "examples": self.examples(t.iloc[order])}

    def marks(self, eq):
        """How the two marks for reading a proposed height do in this city: the share of its own places that lie below the top quarter and below the top tenth of the
        places in other cities that are most like them."""
        t, _ = self.tool.places(self.size)
        others, own, w = (t.known & (t.set != self.code)).to_numpy(), t[t.city == self.town], self.tool.beta[:len(self.tool.mh.DRIVERS), 0]
        near = cKDTree(self.tool.places(self.size)[1][others] * w).query(self.tool.means(eq.X, self.size, own) * w, SIMILAR)[1]
        marks = np.quantile(t.relative.to_numpy()[others][near], [QUARTERS["high"], QUARTERS["top"]], axis=1)
        return {"high": (own.relative <= marks[0]).mean(), "top": (own.relative <= marks[1]).mean(), "places": len(own)}

    def examples(self, t):
        """The nearest places that have a name: at most two per city, at least 2 km apart."""
        chosen = []
        for r in t.itertuples(index=False):
            lat, lon = h3.cell_to_latlng(r.hexagon)
            at = gpd.GeoSeries.from_xy([lon], [lat], crs=4326).to_crs(SETS[r.set]["crs"]).iloc[0]
            same = [c for c in chosen if c["key"] == r.city]
            if len(same) >= PER_CITY or any(np.hypot(at.x - c["x"], at.y - c["y"]) < APART_M for c in same):
                continue
            named = names(r.set, "place")
            d, j = cKDTree(named[["x", "y"]]).query([at.x, at.y])
            if d > NAMED_WITHIN_M or named.name[j] in [c["name"] for c in chosen]:
                continue
            chosen.append({"name": named.name[j], "key": r.city, "city": label(r.set, r.city), "x": at.x, "y": at.y, "lon": lon, "lat": lat, "hexagon": r.hexagon, "relative": r.relative, "recent": r.recent,
                           "recorded": recorded(r.set, self.tool.mh.SITES[self.size][1]).get(r.hexagon, 0) >= .5})
            if len(chosen) == EXAMPLES:
                break
        seen = t.set_index("hexagon")
        return [{**c, "floors": seen[self.tool.mh.FLOORS][c["hexagon"]], "tall": seen[self.tool.mh.TALL][c["hexagon"]]} for c in chosen]

    # ------------------------------------------------ what finished projects reached

    def ring(self):
        """The third of the city that the site lies in by minutes to its largest main centre, 1 being the inner one, as for the finished projects; and these minutes."""
        mh, b, t = self.tool.mh, self.tool.b[self.here], self.tool.observed("70 ha")
        first, land = mh.DRIVERS[0], b.usable_m2
        places = ((mh.LARGEST[first][self.here] * land).groupby(b.r8).sum() / land.groupby(b.r8).sum()).loc[t.hexagon[t.city == self.town]]
        own = np.average(np.log(pd.read_parquet(self.out / "centre_minutes.parquet").set_index("r9").largest[self.ids]), weights=self.land)
        return 1 + int((own > places.quantile([1 / 3, 2 / 3])).sum()), np.exp(own)

    def benchmark(self):
        """The floors of the 900 m around the site, and how finished projects stand to the 900 m around them (checks/project_benchmark.py). A record of what was built: nothing else
        on the page uses it, and nothing in a plan changes it."""
        band = self.ground.buffer(BAND_M).difference(self.ground)
        t = pd.read_parquet(self.raw / "floor_features.parquet", columns=["A", "x", "y"]).join(pd.read_parquet(self.raw / "storeys.parquet"))
        t = t[shapely.contains_xy(band, t.x, t.y)]
        gfa, (ring, minutes), projects = t.A * t.storeys, self.ring(), self.tool.projects
        around = {"covered": t.A.sum() / band.area, "ring": ring, "minutes": minutes}
        if around["covered"] < LITTLE_BUILT:
            return around
        return around | {"floors": gfa.sum() / t.A.sum(), "recorded": gfa[t.src.isin(ON_THE_MAP)].sum() / gfa.sum(), "drawn": projects[f"ring {ring}"], "all drawn": projects["all"], "known": projects["known"], "own city": projects.get(self.town)}

    # ------------------------------------------------ how well the model works in the city

    def check(self, eq):
        """The test of checks/height_validation.py in this city: sites of about 70 ha, from equations that have not seen it, with ranges that do not come from it."""
        from base import r2
        mh, leave = self.tool.mh, [self.code, *self.tool.new]
        out = {k: {} for k in (*mh.OUTCOMES, AREA)}
        for rule in (MODEL, ALONE, AVERAGE):
            X = {MODEL: eq.X, AVERAGE: np.zeros((len(eq.X), 1))}.get(rule)
            X = mh.design(eq.drivers[:1], own=eq.own) if X is None else X
            t, o, p, _ = mh.places("70 ha", *mh.unseen(X, *(self.tool.sums if rule == MODEL else mh.sums(X, mh.Y)), leave))
            o[AREA], p[AREA], here = o[mh.FLOORS] * o[mh.COVER], p[mh.FLOORS] * p[mh.COVER], (t.city == self.town).to_numpy()
            for k in out:
                out[k][rule] = 100 * float((p[k][here] / o[k][here] - 1).abs().median())
            if rule == MODEL:
                third, others, e = np.ceil(3 * p[mh.FLOORS].groupby(t.city).rank(pct=True)).clip(1, 3), t.set.isin(KNOWN) & (t.set != self.code), np.log(o / p)
                for k, q in out.items():
                    wider = {}
                    for g in (1, 2, 3):
                        of = [others & (third == g), others & (third == g) & t.city.isin(mh.RECORDED)]
                        wider[g] = max((mh.site_range(e.loc[i, k].to_numpy(), t.set[i]) for i in of), key=lambda r: r[1] - r[0])
                    inside = [wider[g][0] <= x <= wider[g][1] for g, x in zip(third[here], e.loc[here, k])]
                    q |= {"R2": r2(np.log(o[k][here]), np.log(p[k][here])), "inside": 100 * np.mean(inside), "sites": int(here.sum())}
        for q in out.values():
            q["signs"] = [w for w, bad in (("no better than the city average", q[MODEL] >= q[AVERAGE]), ("explains less than 10% of the differences", q["R2"] < .1), ("the range holds fewer than 65 in 100 places", q["inside"] < 65)) if bad]
        return out

    # ------------------------------------------------ everything together

    def equations(self):
        """The main one, and those that stand beside it if centres were entered by hand. A covered city: the published centres, then with the added ones. Any other: the
        entered centres. And always the historic centre."""
        t, entered = pd.read_parquet(self.out / "centre_minutes.parquet").set_index("r9"), self.spec.get("centres") or {}
        make = lambda name, minutes: Equation(self.tool, name, self.town, minutes)
        if not entered:
            return make("published", t.nearest), []
        by_hand, historic = minutes_to(self.code, entered).reindex(t.index), make("historic", t.present)
        if published(self.code, self.town).empty:
            return make("entered", by_hand), [historic]
        return make("published", t.nearest), [make("added", np.minimum(t.nearest, by_hand)), historic]

    def result(self):
        """All figures of the page."""
        mh, spec, tool, k = self.tool.mh, self.spec, self.tool, "street junctions"
        eq, others = self.equations()
        third, check, conditions = self.third(eq), self.check(eq), self.conditions(eq)
        shown = [f for f in (mh.FLOORS, mh.COVER, AREA, mh.TALL) if f != mh.TALL or not check[f]["signs"]]                         # tall floors only where the check passes
        of = lambda f: {x: f[mh.FLOORS] * f[mh.COVER] if x == AREA else f[x] for x in shown}
        average, today, plan, ranges = of(tool.average(self.town, self.size)), of(self.figures(eq)), of(self.figures(eq, self.plan)), tool.ranges.loc[self.size, third]
        few = spec.get("streets") is None and conditions["junctions"][0] < FEW_STREETS * tool.b.node_density_800[self.here].mean()
        ordinary = self.today.assign(**{k: self.today[k].clip(lower=mh.OWN[k][self.here].mean())})
        stations = spec.get("stations") or []
        return {"title": spec["title"], "about": spec.get("about"), "city": spec["name"], "made": str(date.today()), "places of": self.size, "third": third,
                "site": {"area": self.ground.area, "usable": self.usable, "usable planned": self.usable_plan, "steep": self.steep, "steep in": spec.get("steep_land") == "in",
                         "water": self.wet.area, "parks": self.green.difference(self.wet).area, "outside": self.outside},
                "plan": {**{x: spec.get(x) is not None for x in ("streets", "water", "parks")}, "small": self.small(), "stations": [self.planned(p) for p in stations]},
                "figures": {x: {"expected": plan[x], "low": plan[x] * ranges.low[x], "high": plan[x] * ranges.high[x], "today": today[x], "city": average[x]} for x in shown},
                "station": {x: self.station(eq, credit) for x, credit in tool.credit.items()} if stations else None, "station credit": tool.credit,
                "contributions": [{"driver": x, **row} for x, row in self.contributions(eq).to_dict("index").items()], "conditions": conditions,
                "jobs": of(self.figures(Equation(tool, "access to jobs", jobs=True), self.plan)), "average streets": of(self.figures(eq, ordinary)) if few else None,
                "centres": {"main": eq.name, "published": self.centre_names(), "entered": list(spec.get("centres") or {}),
                            "beside": [{"name": q.name, "minutes": self.land @ q.minutes[self.ids] / self.land.sum(), "check": self.check(q), **of(self.figures(q, self.plan))} for q in others]},
                "check": check, "benchmark": self.benchmark(), "similar": self.similar(eq), "proposed": spec.get("proposed_floors"), "planning limit": spec.get("planning_limit"),
                "airport": self.airport(), **self.history(), "map": self.map()}

    def airport(self):
        """The nearest runway of 1,200 m or more, if it lies within 4 km, and the height left above the ground where that is at least 30 m."""
        t = gpd.read_parquet(self.raw / "runways.parquet").query("length_m >= @RUNWAY_M")
        far, left = t.distance(self.ground), self.terrain.limit_m.min()
        return {"km": far.min() / 1000, "name": t.airport[far.idxmin()], "left": left if left >= self.tool.mh.LEAST_M else None} if (far <= self.tool.mh.RUNWAY_M).any() else None

    def history(self):
        """The share of the land that was built over in 2000 and in 2020, and whether that makes the site a new neighbourhood."""
        land = pd.read_parquet(self.out / "causes_r9.parquet").set_index("r9").reindex(self.ids)[["built_2000", "built_2020"]].fillna(0)
        then, now = self.part @ land.to_numpy() / self.part.sum()
        return {"built": {"2000": then, "2020": now}, "new neighbourhood": then < UNBUILT * now or then < HARDLY_BUILT}

    def planned(self, p):
        st = self.stations[self.stations.planned & (self.stations.name == p["name"])].iloc[0]
        return {"name": p["name"], "reach": st.reach, "km": self.ground.distance(shapely.Point(st.x, st.y)) / 1000}

    def centre_names(self):
        """The published centres of the city, by the name of the place they lie in."""
        c, named = published(self.code, self.town), names(self.code, "place")
        if c.empty:
            return []
        at = gpd.GeoSeries.from_xy(c.lon, c.lat, crs=4326).to_crs(self.crs)
        return named.name.iloc[cKDTree(named[["x", "y"]]).query(np.c_[at.x, at.y])[1]].tolist()

    def map(self):
        """The site and what lies around it as simple shapes, in metres from the lower left corner. Drawn from our own tables: a map service would learn where the site is."""
        x0, y0, x1, y1 = self.ground.bounds
        wide = max(1.7 * (x1 - x0), 1.7 * 1.6 * (y1 - y0), 2200)
        left, low, fine = (x0 + x1 - wide) / 2, (y0 + y1 - wide / 1.6) / 2, wide / 900
        box = shapely.box(left, low, left + wide, low + wide / 1.6)

        def shapes(g, kind="Polygon", smallest=None):
            g = shapely.get_parts(shapely.simplify(shapely.intersection(shapely.make_valid(np.atleast_1d(np.asarray(g, dtype=object))), box), fine))
            size, smallest = (shapely.area, 20 * fine ** 2) if kind == "Polygon" else (shapely.length, 2 * fine)
            g = [p for q in g for p in shapely.get_parts(q) if p.geom_type == kind and size(p) > smallest]
            return [[np.round(np.asarray(r.coords) - [left, low]).astype(int).tolist() for r in ([p.exterior, *p.interiors] if kind == "Polygon" else [p])] for p in g]
        near_by = lambda f: (lambda g: g.iloc[g.sindex.query(box, predicate="intersects")])(gpd.read_parquet(self.raw / f))
        lines = lambda g: shapes(shapely.line_merge(shapely.union_all(np.asarray(g, dtype=object))), "LineString") if len(g) else []
        roads = near_by("overture_roads.parquet")
        big = roads["class"].isin(["motorway", "trunk", "primary", "secondary"])
        small = roads.geometry[~big] if self.spec.get("streets") is None else roads.geometry[~big].difference(self.ground)
        tracks = pd.read_parquet(self.raw / "overture_rail.parquet", columns=["class", "geometry"])
        tracks = gpd.GeoSeries.from_wkb(tracks.geometry[tracks["class"].isin(["subway", "light_rail", "monorail", "standard_gauge", "narrow_gauge"])], crs=4326).to_crs(self.crs)
        st = self.stations[shapely.contains_xy(box.buffer(-wide / 60), self.stations.x, self.stations.y)]
        new = lambda k: shapes(self.spec[k]) if self.spec.get(k) is not None else []
        return {"width": wide, "height": wide / 1.6, "site": shapes(self.ground), **{k: shapes(near_by(f"overture_{k}.parquet").geometry) for k in ("water", "parks")},
                "roads": lines(roads.geometry[big]), "streets": lines(small), "tracks": lines(tracks[tracks.intersects(box)]), "new water": new("water"), "new parks": new("parks"),
                "new streets": [] if self.spec.get("streets") is None else shapes(self.spec["streets"].intersection(self.ground), "LineString"),
                "stations": [{"name": n, "reach": k, "x": round(x - left), "y": round(y - low), "planned": p} for n, k, x, y, p in zip(st.latin, st.reach, st.x, st.y, st.planned)]}


# ---------------------------------------------------------------- names, and where floors are recorded

NAMED = {"place": ("divisions", "division", "subtype", ["neighborhood", "macrohood", "locality"]),
         "station": ("base", "infrastructure", "class", ["railway_station", "subway_station", "railway_halt", "platform", "stop_position"])}


@lru_cache(None)
def names(code, what):
    """Names in Latin script, English first: of the neighbourhoods and districts of a city set ("place") or of its stations ("station"). From Overture, downloaded once."""
    f = DATA / f"raw_{code}/{what}_names.parquet"
    if not f.exists():
        import pyarrow.compute as pc
        import pyarrow.dataset as ds
        import pyarrow.fs as pafs
        theme, kind, column, wanted = NAMED[what]
        (x0, y0, x1, y1), box = SETS[code]["bbox"], lambda k: pc.field("bbox", k)
        d = ds.dataset(f"{config.OVERTURE_BUCKET}/theme={theme}/type={kind}/", filesystem=pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=config.PROXY), format="parquet")
        t = d.to_table(columns=["names", "geometry"], filter=(box("xmin") < x1) & (box("xmax") > x0) & (box("ymin") < y1) & (box("ymax") > y0) & pc.field(column).isin(wanted)).to_pandas()
        latin = lambda s: isinstance(s, str) and not re.search(r"[^\u0000-\u024F\u1E00-\u1EFF\u2000-\u206F]", s)

        def best(n):
            other = dict(n["common"]) if n and n["common"] is not None else {}
            return next((s for s in (other.get("en"), *(v for k, v in other.items() if k.endswith("-Latn")), n and n["primary"], *other.values()) if latin(s)), None)
        t["name"] = t.names.map(best)
        t = t[t.name.notna()]
        at = gpd.GeoSeries.from_wkb(t.geometry, crs=4326).to_crs(SETS[code]["crs"]).centroid
        t.assign(x=at.x, y=at.y)[["name", "x", "y"]].to_parquet(f, index=False)
    t, city = pd.read_parquet(f), [plain(c["name"]) for c in SETS[code]["cities"].values()]
    return t if what == "station" else t[~t.name.map(plain).isin(city)].reset_index(drop=True)                             # "London" says nothing about a place in London


@lru_cache(None)
def recorded(code, unit):
    """The share of the floor area of every hexagon whose floors are on the map or follow from a height on the map; the rest is estimated. Kept on disk."""
    f, source = DATA / f"out_{code}/recorded_share_{unit}.parquet", DATA / f"raw_{code}/storeys.parquet"
    if not f.exists() or f.stat().st_mtime < source.stat().st_mtime:
        t = pd.read_parquet(DATA / f"raw_{code}/floor_features.parquet", columns=["A", unit]).join(pd.read_parquet(source))
        gfa = t.A * t.storeys
        ((gfa * t.src.isin(ON_THE_MAP)).groupby(t[unit]).sum() / gfa.groupby(t[unit]).sum()).rename("share").to_frame().to_parquet(f)
    return pd.read_parquet(f).share.to_dict()


# ---------------------------------------------------------------- run

def tidy(x):
    """Numbers as plain Python, to six figures."""
    if isinstance(x, dict):
        return {str(k): tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [tidy(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return float(f"{x:.6g}") if np.isfinite(x) else None
    return x.item() if isinstance(x, np.generic) else x


def run(path):
    """Work out one site, and write result.json and page.html next to its file."""
    spec = read_site(path)
    r = tidy(Site(spec, Tool()).result())
    (spec["folder"] / "result.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    (spec["folder"] / "page.html").write_text(page(r))
    print("written:", spec["folder"] / "page.html")


if __name__ == "__main__":
    if sys.argv[1:2] == ["minutes"]:
        write_minutes(sys.argv[2], json.loads(sys.argv[3]), sys.argv[4])
    elif len(sys.argv) == 2:
        run(sys.argv[1])
    else:
        sys.exit(__doc__)
