"""The tests that the masterplan tool has to pass before it is used: docs/masterplan_tool.md, section 10. The sites are random places of the model, drawn as a
user would draw them, and in test 11 finished public projects. No masterplan of ours and neither of the two public sites is used here.

Run from pipeline/:  python3 checks/masterplan.py            all of them, about 8 minutes      -> data/out/masterplan_checks.csv
                     python3 checks/masterplan.py 3 4        only these; their lines in the table are replaced
"""
import json
import re
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely

PIPELINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PIPELINE), str(PIPELINE / "checks")]

import masterplan as mp
from config import DATA, SETS
from masterplan_page import AREA, page
from two_new_cities import CENTRES

CITIES = ["london", "seoul", "dubai", "den_haag", "sao_paulo", "istanbul"]                # with and without trams, hills, rivers; where the model works and where it fails
STATIONS = ["ldn", "sel", "kl", "nl", "tyo", "hyd"]                                       # the city sets on which section 10 measured the names of stations
rows = []


def report(test, what, passed, detail):
    rows.append({"test": test, "what": what, "passed": bool(passed), "detail": detail})
    print(f"{test:>2}  {'passes' if passed else 'FAILS '}  {what}: {detail}", flush=True)


# ---------------------------------------------------------------- random places, as a user would draw them

def outline(ids, crs):
    """The outline of some hexagons."""
    g = gpd.GeoSeries([shapely.Polygon([(x, y) for y, x in h3.cell_to_boundary(i)]) for i in ids], crs=4326).to_crs(crs)
    return shapely.union_all(shapely.set_precision(g.to_numpy(), .001))


def random_places(rng, cities=CITIES, each=1):
    """Places of about 70 ha that are built all over: city and hexagon."""
    n = tool.b.groupby("r8").agg(n=("r9", "size"), city=("city", "first")).query("n == 7")
    return [(key, r8) for key in cities for r8 in rng.choice(n.index[n.city == key], each, replace=False)]


def site(key, ground, **plan):
    """What read_site() would return. Steep land counts as usable, as it does in the model."""
    code = tool.mh.SET_OF[key]
    return mp.Site({"code": code, "key": key, "name": mp.label(code, key), "title": "Test", "boundary": ground, "steep_land": "in", **plan}, tool)


def place(key, r8, **plan):
    return site(key, outline(h3.cell_to_children(r8, 9), SETS[tool.mh.SET_OF[key]]["crs"]), **plan)


def at(key, x, y):
    p = gpd.GeoSeries.from_xy([x], [y], crs=SETS[tool.mh.SET_OF[key]]["crs"]).to_crs(4326).iloc[0]
    return {"lon": p.x, "lat": p.y}


def grid(ground, step):
    """Streets every so many metres, over the whole site."""
    x0, y0, x1, y1 = ground.bounds
    return shapely.MultiLineString([[(x, y0 - 50), (x, y1 + 50)] for x in np.arange(x0, x1, step)] + [[(x0 - 50, y), (x1 + 50, y)] for y in np.arange(y0, y1, step)])


largest = lambda g: f"{100 * np.max(np.abs(g)):.3f}%"


# ---------------------------------------------------------------- the tests, numbered as in section 10

def test_1():
    """An empty plan returns the site as it is today, and a site drawn as one place of 70 ha the figures that the model gives for it."""
    empty, gaps, eq = [], [], None
    for key, r8 in random_places(np.random.default_rng(1), each=3):
        s = place(key, r8)
        eq = s.equations()[0]
        today, plan = s.figures(eq), s.figures(eq, s.plan)
        empty += [plan[k] - today[k] for k in today]
        t, _, p, _ = tool.mh.places("70 ha", *eq.values)
        gaps.append([today[k] / p[k][t.hexagon == r8].iloc[0] - 1 for k in tool.mh.OUTCOMES])
    report(1, "an empty plan changes nothing", np.max(np.abs(empty)) < 1e-9, f"{len(gaps)} places in {len(CITIES)} cities, largest change {np.max(np.abs(empty)):.0e}")
    report(1, "a place of 70 ha drawn by hand gets the figures of the model", np.max(np.abs(gaps)) < .001,
           ", ".join(f"{k} within {largest(g)}" for k, g in zip(tool.mh.OUTCOMES, np.transpose(gaps))))


def test_2():
    """The contributions multiply to the total, on sites of any shape, with a plan."""
    rng, gaps, mh = np.random.default_rng(2), [], tool.mh
    for key, r8 in random_places(rng, each=2):
        c = place(key, r8).ground.centroid
        side = np.sqrt(rng.uniform(5, 250) * 1e4)
        ground = shapely.affinity.rotate(shapely.box(c.x - side * .7, c.y - side * .7, c.x + side * .7, c.y + side * .7), rng.uniform(0, 90))
        s = site(key, ground, streets=grid(ground, 110), steep_land="out")
        eq = s.equations()[0]
        f, parts, average = s.figures(eq, s.plan), s.contributions(eq), tool.average(s.town, s.size)
        gaps.append([parts.floors.prod() * average[mh.FLOORS] / f[mh.FLOORS] - 1, parts.coverage.prod() * average[mh.COVER] / f[mh.COVER] - 1])
    report(2, "the contributions multiply to the total", np.max(np.abs(gaps)) < 1e-9, f"{len(gaps)} sites of 10 to 490 ha with a plan, largest gap {np.max(np.abs(gaps)):.0e}")


def test_3():
    """A new station never adds more than 12% to average floors, whatever it reaches, and nothing to coverage."""
    rng, credit, other = np.random.default_rng(3), [], []
    for key, r8 in random_places(rng, each=2):
        s0 = place(key, r8)
        eq, (x0, y0, x1, y1) = s0.equations()[0], s0.ground.bounds
        for reach in (0, 5, 40, 1e6):
            s = place(key, r8, stations=[{"name": "new", "reach": reach, **at(key, rng.uniform(x0, x1), rng.uniform(y0, y1))}])
            credit.append([s.station(eq, c) - 1 for c in tool.credit.values()])
            f, before = s.figures(eq, s.plan), s0.figures(eq, s0.plan)
            other += [f[k] - before[k] for k in f]
    low, middle, high = np.transpose(credit)
    report(3, "a new station adds at most 12%, 6% in the middle", high.max() <= .12 + 1e-9 and middle.max() <= .06 + 1e-9 and not low.any() and high.min() >= 0,
           f"{len(credit)} stations that reach 0 to 1,000,000 others add 0 to {100 * high.max():.1f}%, in the middle 0 to {100 * middle.max():.1f}%")
    report(3, "it changes neither coverage nor the figure without it", np.max(np.abs(other)) < 1e-9, f"largest change {np.max(np.abs(other)):.0e}")


def test_4():
    """A site with impossible values triggers the warning."""
    ordinary, station, streets, k = [], [], [], (tool.mh.FLOORS, tool.mh.COVER)
    above = lambda s, eq: [v["score"] > v["limit"] for v in (s.similar(eq)["score"][x] for x in k)]
    for key, r8 in random_places(np.random.default_rng(4), each=1):
        s = place(key, r8)
        eq = s.equations()[0]
        ordinary.append(above(s, eq))
        station.append(above(place(key, r8, stations=[{"name": "new", "reach": 1e6, **at(key, *s.ground.centroid.coords[0])}]), eq))
        streets.append(above(place(key, r8, streets=grid(s.ground, 20)), eq))
    report(4, "a station that reaches a million others triggers both warnings", np.all(station), f"{np.sum(np.all(station, 1))} of {len(station)} places; without it {np.sum(np.any(ordinary, 1))}")
    report(4, "a street every 20 m triggers the one on coverage", np.all(np.array(streets)[:, 1]), f"{np.sum(np.array(streets)[:, 1])} of {len(streets)} places; the one on floors in {np.sum(np.array(streets)[:, 0])}")


def test_5():
    """The junctions counted for a site with today's streets equal those of the model. Entered as a plan, today's streets return the same but for two rules of a drawing:
    lines that cross become a junction, bridges included, and loose ends are joined to a street within 20 m."""
    gap, exact, joined, bridges = [], [], [], []
    ends = lambda g: len({tuple(np.round(c, 2)) for p in shapely.get_parts(g) if p.geom_type == "LineString" for c in (p.coords[0], p.coords[-1])})
    for key, r8 in random_places(np.random.default_rng(5), each=2):
        s, code = place(key, r8), tool.mh.SET_OF[key]
        ids, stored = list(s.ids), s.density
        gap += list(mp.junctions(code, ids) - stored)
        streets = gpd.read_parquet(DATA / f"raw_{code}/overture_roads.parquet", columns=["geometry"]).geometry
        inside = streets.iloc[streets.sindex.query(s.ground, predicate="intersects")].intersection(s.ground).to_numpy()
        drawn = shapely.union_all(inside)
        entered = lambda: mp.junctions(code, ids, s.ground, drawn).mean() / stored.mean() - 1
        if ends(drawn) != ends(inside):
            bridges.append(entered())
            continue
        joined.append(entered())
        rule, mp.JOIN_M = mp.JOIN_M, .01
        exact.append(entered())
        mp.JOIN_M = rule
    report(5, "junctions counted again equal those of the model", np.max(np.abs(gap)) < .1, f"{len(gap)} hexagons in {len(CITIES)} cities, largest gap {np.max(np.abs(gap)):.2f} junctions")
    report(5, "today's streets entered as a plan return the same", np.max(np.abs(exact)) < .001 and np.max(np.abs(joined)) < .05,
           f"{len(exact)} places without bridges, largest change {largest(exact)}, and {largest(joined)} once loose ends within {mp.JOIN_M} m are joined"
           + (f"; {len(bridges)} places with bridges drawn as crossings, {100 * np.min(bridges):+.1f}% to {100 * np.max(bridges):+.1f}%" if bridges else ""))


def test_6():
    """A station entered again by the names of its neighbours gets the reach that the model gives it. The old one stays on the map, so it counts as one more."""
    rng, exact, close = np.random.default_rng(6), [], []
    for code in [c for c in STATIONS if c in SETS]:
        st, links = (pd.read_parquet(DATA / f"out_{code}/stations_{k}.parquet") for k in ("network", "links"))
        named = mp.network(code).latin
        km = np.hypot(st.x.to_numpy()[links.a] - st.x.to_numpy()[links.b], st.y.to_numpy()[links.a] - st.y.to_numpy()[links.b]) / 1000
        track = links[~np.isclose(links.minutes, 1.3 * km / mp.WALK_KMH * 60 + mp.CHANGE_MIN)]
        position = gpd.GeoSeries.from_xy(st.x, st.y, crs=SETS[code]["crs"]).to_crs(4326)
        done = 0
        for i in rng.permutation(np.flatnonzero(st.open)):
            t = pd.concat([track[track.a == i].set_index("b").minutes, track[track.b == i].set_index("a").minutes]).groupby(level=0).min()
            if t.empty or not t.index.isin(named.index).all() or named[t.index].isna().any() or named[t.index].duplicated().any():
                continue
            far = lambda j: np.hypot(st.x[j] - st.x[i], st.y[j] - st.y[i])
            if any(min(named.index[named == named[j]].difference([i]), key=far) != j for j in t.index):
                continue                                             # another station of that name is nearer
            if named[i] in set(named[t.index]):
                continue                                             # a neighbour of the same name: the old station itself would be taken for it
            new = {"name": "again", "lon": position[i].x, "lat": position[i].y}
            reach = lambda links: mp.network(code, [{**new, "links": links}]).reach.iloc[-1] - 1
            exact.append(reach(dict(zip(named[t.index], t))) - st.reach[i])
            close.append((1 + reach(dict.fromkeys(named[t.index]))) / (1 + st.reach[i]) - 1)
            done += 1
            if done == 10:
                break
    close = np.abs(close)
    report(6, "a station entered by its neighbours, with the minutes, gets the reach of the model", not np.any(exact), f"{len(exact)} stations in {len(STATIONS)} city sets, largest gap {np.max(np.abs(exact)):.0f}")
    report(6, "by the names alone it comes close", np.quantile(close, .9) < .06, f"9 in 10 within {100 * np.quantile(close, .9):.1f}%, the largest gap {100 * close.max():.1f}% (on 1 + reach)")


def test_7():
    """The check of the city returns the scores already published for the 24 cities and the two new ones."""
    mh, gaps, signs, held = tool.mh, [], {}, {}
    known = pd.read_csv(DATA / "out/height_validation_cities.csv").query("test == 'unseen cities'").set_index(["city", "outcome", "rule"]).rename(columns={"inside %": "inside"})
    new = pd.read_csv(DATA / "out/two_new_cities_scores.csv").rename(columns={"inside the range %": "inside"})

    def compare(checked, scores):
        for k, q in checked.items():
            t = scores.loc[k]
            gaps.append([q[m] - t["typical error %"][m] for m in (mp.MODEL, mp.ALONE, mp.AVERAGE)] + [q["R2"] - t.R2[mp.MODEL], q["inside"] - t.inside[mp.MODEL], q["sites"] - t.sites[mp.MODEL]])
    middle = lambda key: outline([h3.latlng_to_cell(*SETS[mh.SET_OF[key]]["cities"][key]["centre"][::-1], 9)], SETS[mh.SET_OF[key]]["crs"]).buffer(400)
    for key in known.index.unique("city"):
        s = site(key, middle(key))
        checked, held[key] = s.check(s.equations()[0]), s.marks(s.equations()[0])
        compare(checked, known.loc[key])
        signs[key] = {k for k, q in checked.items() if q["signs"]}
    for key, centres in CENTRES.items():
        if key in SETS:
            s = site(key, middle(key), centres=centres if key == "hyd" else None)
            eq, others = s.equations()
            for q, which in ((eq, "main centres"), *((q, "historic centre") for q in others)):
                compare(s.check(q), new.query("city == @SETS[@key]['cities'][@key]['name'] and centre == @which").set_index(["outcome", "rule"]))
    report(7, "the check of the city returns the published scores", np.max(np.abs(gaps)) < .01, f"{len(signs)} cities and the new ones, {len(gaps)} outcomes, largest gap {np.max(np.abs(gaps)):.4f}")
    fails = {k: sorted(c for c in signs if k in signs[c]) for k in (mh.FLOORS, mh.TALL, mh.COVER, AREA)}
    report(7, "where it fails", True, "; ".join(f"{k} in {len(v)} cities" for k, v in fails.items()))
    held = 100 * pd.DataFrame(held).T.astype(float)
    report(7, "how many places lie below the two marks of similar places", True, f"on average {held.high.mean():.0f} in 100 below the first (75 would be right) and {held.top.mean():.0f} below the second (90 would be right); lowest below the second: "
           + ", ".join(f"{k} {v:.0f}" for k, v in held.top.nsmallest(5).items()))


def test_8():
    """A published centre entered by hand returns the published minutes, and a city without one stops the tool until a centre is entered."""
    gaps = []
    for key in ("london", "dubai"):
        code = tool.mh.SET_OF[key]
        by_hand = mp.minutes_to(code, {r.id: (r.lon, r.lat) for r in mp.published(code, key).itertuples()})
        gaps.append((by_hand - pd.read_parquet(DATA / f"out_{code}/centre_minutes.parquet").set_index("r9").nearest).abs().max())
    report(8, "published centres entered by hand return the published minutes", max(gaps) < .05, f"largest gap {60 * max(gaps):.1f} seconds in London and Dubai")
    key, code = "rome", "rom"
    with tempfile.TemporaryDirectory(dir=DATA) as d:
        lon, lat = SETS[code]["cities"][key]["centre"]
        gpd.GeoSeries([shapely.box(lon - .003, lat - .003, lon + .003, lat + .003)], crs=4326).to_file(Path(d) / "site.geojson", driver="GeoJSON")
        said, file = [], Path(d) / "site.json"
        for centres in (None, {"by hand": [lon, lat]}):
            file.write_text(json.dumps({"title": "Test", "city": "Rome", "boundary": "site.geojson", "centres": centres}))
            try:
                mp.read_site(file)
                said.append("")
            except mp.Stop as e:
                said.append(str(e))
    report(8, "a city without a published centre stops the tool until one is entered", "No published business centre" in said[0] and not said[1], f'it says: "{said[0][:44]}.."')


def test_9():
    """A site file outside data/ is refused, and the page asks nothing from the internet."""
    with tempfile.TemporaryDirectory() as d:
        file = Path(d) / "site.json"
        file.write_text(json.dumps({"title": "Test", "city": "London", "boundary": "site.geojson"}))
        try:
            mp.read_site(file)
            said = ""
        except mp.Stop as e:
            said = str(e)
    report(9, "a site file outside data/ is refused", "Keep site files under" in said, f'it says: "{said[:22]}.."')
    text, asks = page(example()), r"\bsrc\s*=|url\(|@import|<(?:link|script|img|iframe|base|object|embed)\b|xlink:|http-equiv|\bping\s*="
    links = re.findall(r"<(\w+)[^>]*\bhref=", text)
    report(9, "the page asks nothing from the internet", not re.search(asks, text) and set(links) == {"a"}, f"{len(text) // 1000} kB, {len(links)} links that open only on a click")


def test_10():
    """Every notice appears when it should and only then. Tall floors are given only where their check passes."""
    r, wrong, tried = example(), [], 0
    f, main = r["figures"][tool.mh.FLOORS], r["check"][tool.mh.FLOORS]
    beside = lambda gap, signs: {**r, "centres": {**r["centres"], "main": "entered", "entered": ["A"], "beside": [{"name": "historic", tool.mh.FLOORS: f["expected"] * gap, "check": {**r["check"], tool.mh.FLOORS: {**main, "signs": signs}}}]}}
    score = lambda k, x: {**r, "similar": {**r["similar"], "score": {**r["similar"]["score"], k: {"score": x, "limit": .2}}}}
    fails = {**r, "check": {**r["check"], tool.mh.FLOORS: {**main, "signs": ["no better than the city average"]}}}
    city = lambda inside, below, above: {**r, "benchmark": {**r["benchmark"], "own city": {"projects": inside + below + above, "inside": inside, "below": below, "above": above}}}
    centre, unlike = "Much hangs on the choice of centre", "This site is unlike the places we know"
    for q, notice, wanted in [*((beside(g, main["signs"]), centre, w) for g, w in ((.89, True), (.91, False), (1.09, False), (1.11, True))), (beside(1, ["no better than the city average"]), centre, True),
                              (score(tool.mh.FLOORS, .19), unlike, False), (score(tool.mh.FLOORS, .21), unlike, True), (score(tool.mh.COVER, .21), unlike, True), (r, "The model does not work in", False),
                              (fails, "The model does not work in", True), ({**r, "site": {**r["site"], "outside": .04}}, "Part of the site was not measured", False),
                              ({**r, "site": {**r["site"], "outside": .06}}, "Part of the site was not measured", True), ({**r, "new neighbourhood": True}, "The expected floors may be low", True),
                              ({**r, "airport": {"km": 2., "name": "A", "left": 41.}}, "about 41 m above the ground", True), ({**r, "airport": {"km": 2., "name": "A", "left": None}}, "above the ground", False),
                              ({**r, "airport": {"km": 2., "name": "A", "left": None}}, "Check the airport's limits", True), ({**r, "figures": {k: v for k, v in r["figures"].items() if k != tool.mh.TALL}}, "Tall floors cannot be used", True),
                              (r, "there is no benchmark here", False), ({**r, "benchmark": {"covered": .031, "ring": 2, "minutes": 20.}}, "there is no benchmark here", True), (r, "so take more care", False), ({**r, "site": {**r["site"], "area": 9e4}}, "so take more care", True),
                              *((city(*n), said, True) for n, said in (((4, 0, 0), "All 4 projects drawn in London lie inside their bar"), ((0, 0, 5), "All 5 projects drawn in London stand above their bar"), ((0, 1, 0), "The one project drawn in London stands below its bar"), ((1, 1, 3), "Of the 5 projects drawn in London, 1 lies inside, 1 below and 3 above"))),
                              ({**r, "benchmark": {**r["benchmark"], "own city": None}}, "No project was drawn in London", True)]:
        tried += 1
        if (notice in page(q)) != wanted:
            wrong.append(notice)
    report(10, "every notice appears when it should and only then", not wrong, f"{tried} cases" + (f", wrong: {wrong}" if wrong else ""))
    shown = []
    for key, r8 in random_places(np.random.default_rng(10)):
        q = place(key, r8).result()
        shown.append((tool.mh.TALL in q["figures"]) == (not q["check"][tool.mh.TALL]["signs"]) and len(q["similar"]["examples"]) == mp.EXAMPLES)
    report(10, "tall floors only where their check passes, and ten named examples everywhere", all(shown), f"{len(shown)} places in {len(CITIES)} cities")


def test_11():
    """The benchmark: finished projects entered as sites get the floors around them and the ring that they were measured with, and nothing in a plan changes it."""
    results, gaps, rings, bare = pd.read_csv(PIPELINE / "checks/project_results.csv").set_index(["list", "project"]), [], [], 0
    for name, file in (("drawn", "planned_projects"), ("known", "finished_projects")):
        g = gpd.read_file(PIPELINE / f"checks/{file}.geojson").query("city in @CITIES")
        for project, key, shape in zip(g["project"], g.city, g.geometry):
            q, r = site(key, gpd.GeoSeries([shape], crs=4326).to_crs(SETS[tool.mh.SET_OF[key]]["crs"]).iloc[0], steep_land="out").benchmark(), results.loc[(name, project)]
            rings.append(q["ring"] == r.ring)
            gaps += [q["floors"] / r.around - 1] if "floors" in q else []
            bare += "floors" not in q
    report(11, "finished projects entered as sites get the floors around and the ring of their list", np.max(np.abs(gaps)) < .001 and all(rings),
           f"{len(rings)} projects in {len(CITIES)} cities, floors around within {largest(gaps)}, the same ring for {sum(rings)}" + (f", {bare} with too little around them" if bare else ""))
    same = []
    for key, r8 in random_places(np.random.default_rng(11)):
        s = place(key, r8)
        c = s.ground.centroid
        plan = place(key, r8, streets=grid(s.ground, 60), water=c.buffer(200), parks=shapely.affinity.translate(c.buffer(150), 300), stations=[{"name": "new", "reach": 200, **at(key, c.x, c.y)}], centres={"new": tuple(at(key, c.x, c.y).values())})
        same.append(s.benchmark() == plan.benchmark())
    report(11, "nothing in a plan changes the benchmark", all(same), f"{len(same)} places with new streets, water, a park, a station and a centre")


def example():
    """The figures of one random place in London, where the model works on every outcome."""
    global kept
    if kept is None:
        kept = mp.tidy(place(*random_places(np.random.default_rng(9), ["london"])[0]).result())
    return kept


TESTS = [test_1, test_2, test_3, test_4, test_5, test_6, test_7, test_8, test_9, test_10, test_11]

if __name__ == "__main__":
    kept, wanted = None, [int(x) for x in sys.argv[1:]] or range(1, len(TESTS) + 1)
    tool = mp.Tool()                                                 # two_new_cities.py has added Hyderabad and Jakarta to the settings, so they are measured too
    for i in wanted:
        TESTS[i - 1]()
    file, new = DATA / "out/masterplan_checks.csv", pd.DataFrame(rows)
    old = pd.read_csv(file).query("test not in @new.test") if file.exists() else new[:0]
    pd.concat([old, new]).sort_values("test", kind="stable").to_csv(file, index=False)
    sys.exit(0 if all(r["passed"] for r in rows) else 1)
