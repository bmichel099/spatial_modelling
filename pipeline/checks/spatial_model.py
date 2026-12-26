"""Does the spatial height model (../model_spatial.py) do what a masterplan needs? Six tests, six checks and one example. The rules, the limits and
how every result is read were written before anything was fitted: docs/spatial_model.md. The city that is tested is always left out.

made_up    heights made up from known values: does the estimate find them, do the ranges hold, and how often would a right model fail a test?
           made_up_test: the same for test 5
tests      1 today   2 what is left over   3 real centres, predicted as if new   4 the same for new neighbourhoods and for stations
centres    5 200 sets of made-up centres
projects   6 finished projects (finished_projects.geojson)
after      looked at after the results: how far the finished projects lie from the model, by size, by city and in the model's own places
checks     without the spatial error, with the heights of the neighbours, other neighbours, size of a centre, local centres, method of moments
example    one site, before and after a new station and a new centre

Run from pipeline/ (after model_spatial.py places and fit, and checks/baseline.py rules):  python3 checks/spatial_model.py tests projects checks example
checks takes about five minutes, centres seven, made_up six, made_up_test up to a quarter of an hour; the others one or two each. Output: data/out/spatial_<part>.csv
"""
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.optimize import minimize_scalar
from scipy.sparse.linalg import splu
from scipy.stats import t as student

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import model_spatial as ms
from config import DATA, ON_THE_MAP, OUT, SETS
from model_spatial import CENTRE, CHANGE, DRIVERS, EIGHT, ERROR, FLOORS, HEXAGONS, KEPT, LAG, NONE, OUTCOMES, TALL, Spatial, Unseen, distances, holding, links, main_centres, rows_to_one, together, variance

SET_OF = {k: key for key, s in SETS.items() for k in s["cities"]}
PROJECTS = Path(__file__).resolve().parent / "finished_projects.geojson"
COPYING, SLACK, LEFT = {"all": 11., "eight": 13.4}, .5, .05                                          # tests 1 and 2
MIDDLE, TOP, FEWEST, GROUPS = (40, 60), (85, 95), 20, 5                                               # tests 3 and 4
SETS_OF_CENTRES, AT_MOST, AROUND_KM = 200, 10, .5                                                     # test 5
BAND_M, CLEAR_M, NEXT_M, WITHIN = 900, 2000, 500, 2 / 3                                               # test 6
SEEN = ["Muang Thong", "Bashundhara", "Başakşehir", "Canary", "Filinvest", "Abdullah"]                # projects with a site in baseline_misses.csv: how far they lie from the height model was known
POINTS, MOST = 1., .75                                                                                # when one equation beats another, as in baseline.py
SEED, DRAWS = 0, 1000


# ---------------------------------------------------------------- the places and how results are averaged

class Places:
    """All places with their neighbours, centres and drivers, but without heights."""

    def __init__(self):
        self.t = pd.read_parquet(ms.TABLE)
        self.c = main_centres()
        self.d, self.holds, self.A, self.eigen = distances(self.t, self.c), holding(self.t, self.c), links(self.t), {}
        self.eight = self.t.city.isin(EIGHT).to_numpy()

    def model(self, y, **changed):
        k = {"d": self.d, "holds": self.holds, "A": self.A, "eigen": self.eigen} | changed
        return Spatial(self.t, y, **k)

    def observed(self, outcome):
        return self.t[outcome].to_numpy(float)


def by_group(v, t, fewest=1):
    """The average of v in every city group with at least this many values."""
    v = pd.Series(np.asarray(v, float)).groupby(t.set.to_numpy()).agg(["mean", "size"])
    return v["mean"][v["size"] >= fewest]


def typical(middle, y, t, rows=slice(None)):
    """Typical error in %: the median of |expected / observed - 1| in every city, averaged over the city groups."""
    miss = pd.Series(100 * np.abs(np.exp(middle - y) - 1))[rows].groupby(t.city[rows]).median()
    return miss.groupby(miss.index.map(SET_OF)).mean()


def levelled(middle, y, t):
    """As in baseline.py: the expected values of a city add up to its observed total."""
    total = lambda v: (np.exp(v) * t.foot).groupby(t.city).transform("sum")
    return middle + np.log(total(y) / total(middle)).to_numpy()


def left_over(U, f=None):
    """e of every place: what is left of u once the share of the neighbours is taken out, in units of its spread."""
    m, e = U.m, np.zeros(len(U.m.y))
    for g, f in U.fits.items():
        v = m.drivers(f)
        u = np.where(m.fitted, m.y - v - m.level(m.y - v), 0.)
        i = U.group == g
        e[i] = ((m.filter(f) @ u if m.form == ERROR else m.y - f.lam * (m.W @ m.y) - np.column_stack([m.X, m.centres(f.kappa)]) @ f.b) / np.where(m.holds, f.ratio, 1))[i]
    return e


def moran(e, m, W=None):
    """Moran's I of e in every city: do neighbours still have something in common?"""
    W, out = m.W if W is None else W, {}
    for k, i in m.at.items():
        i = i[m.fitted[i]]
        x = e[i] - e[i].mean()
        out[k] = x @ (W[i][:, i] @ x) / (x @ x)
    return pd.Series(out)


# ---------------------------------------------------------------- the sites of tests 3 and 4

def stations(t):
    """The reach of the best open station inside every place; none: missing."""
    best = {}
    for code, s in SETS.items():
        path = DATA / f"out_{code}/stations_network.parquet"
        if code in set(t.set) and path.exists():
            st = pd.read_parquet(path).query("open")
            lon, lat = Transformer.from_crs(s["crs"], 4326, always_xy=True).transform(st.x.to_numpy(), st.y.to_numpy())
            for z, r in zip((h3.latlng_to_cell(a, o, 8) for a, o in zip(lat, lon)), st.reach):
                best[z] = max(best.get(z, -1), r)
    return t.hexagon.map(best).to_numpy(float)


def rank(v, t):
    """Where a value stands among the values of its city: 0 the lowest, 1 the highest."""
    return pd.Series(np.asarray(v, float)).groupby(t.city.to_numpy()).rank(pct=True).to_numpy()


CENTRES, NEW, STATIONS, FAIR = "places that hold a main centre", "new neighbourhoods", "well-connected stations in low surroundings", "well-connected stations where the surroundings are expected to be low"
AGAIN = "stations, chosen again"


def kinds(P, U, floors_around=None):
    """The sites of tests 3 and 4. A station is well connected if it reaches more stations than the median place with a station in its city; surroundings are low if they are in the lowest third of
    the city: by their height (average floors 0.6 to 1.4 km from the middle, from baseline.py), or by what a fit without the city expects of the six neighbours, where no height is used."""
    s = pd.read_parquet(OUT / "baseline_sites.parquet", columns=["city", "hexagon", NEW, "average floors, surroundings, followed fully"]).set_index(["city", "hexagon"])
    s = s.loc[pd.MultiIndex.from_frame(P.t[["city", "hexagon"]])]
    around = s.iloc[:, 1].to_numpy() if floors_around is None else floors_around
    low = lambda v: (rank(stations(P.t), P.t) > .5) & (rank(v, P.t) <= 1 / 3)
    return {CENTRES: P.holds, NEW: s[NEW].to_numpy(bool), STATIONS: low(around), FAIR: low(rows_to_one(P.A) @ np.exp(U.middle))}


def shares(low, t, rows, pooled):
    """Share of the chosen places for which something holds, in %: all of them together, or the average of the city groups with at least 20."""
    v = by_group(low[rows], t[rows], 1 if pooled else FEWEST)
    return 100 * (low[rows].mean() if pooled else v.mean())


def ratio(gap, t, rows, pooled):
    """Observed over expected at the chosen places, from the gaps in logs: all of them together, or the average of the city groups with at least 20."""
    return np.exp(gap[rows].mean() if pooled else by_group(gap[rows], t[rows], FEWEST).mean())


def pooled(rows, t):
    """All sites together where fewer than five city groups have 20 of them."""
    return (t.set[rows].value_counts() >= FEWEST).sum() < GROUPS


def chance(U, P, sites):
    """What a right model would give for the same sites, from 1,000 sets of heights drawn from the fit: the share below the middle, the share below the top tenth, and observed / middle.
    For the stations also if the low surroundings are chosen again from the drawn heights."""
    m, t, f = U.m, P.t, U.all
    spread, connected, beside = np.sqrt(U.new(f)), rank(stations(t), t) > .5, rows_to_one(P.A)
    lu, scale = splu(m.filter(f).tocsc()), f.sigma * np.where(m.holds, f.ratio, 1)

    def some(part):
        rng, out = np.random.default_rng([SEED, part]), []
        for _ in range(DRAWS // 40):
            u = lu.solve(rng.normal(size=len(t)) * scale)
            u, z = u - m.level(u), (u - m.level(u)) / spread
            again = connected & (rank(beside @ np.exp(U.middle + u), t) <= 1 / 3)
            out.append([[shares(z < 0, t, r, q), shares(z < ms.NORMAL, t, r, q), ratio(u, t, r, q)] for r, q in ((r, pooled(r, t)) for r in (*sites.values(), again))])
        return out
    return dict(zip((*sites, AGAIN), np.concatenate(together(some, list(range(40)))).transpose(1, 0, 2)))


# ---------------------------------------------------------------- tests 1 to 4

def verdict(ok):
    return "PASSES" if ok else "FAILS"


def errors(U, P):
    """Typical error with the level of the baseline: for places as they are, and as if they were new (u = 0)."""
    y = U.m.y
    return {f"{k}, {where}": typical(levelled(U.expected(u)[1], y, P.t), y, P.t, rows).mean() for k, u in (("today", 1.), ("as if new", 0.)) for where, rows in (("all sites", slice(None)), ("the eight cities", P.eight))}


def test_today(e):
    a, b = e["today, all sites"], e["today, the eight cities"]
    print(f"\n1 TODAY, typical error: all sites {a:.1f}% (at most {COPYING['all'] + SLACK:.1f}), the eight cities {b:.1f}% (at most {COPYING['eight'] + SLACK:.1f}): "
          f"{verdict(a <= COPYING['all'] + SLACK and b <= COPYING['eight'] + SLACK)} | beside it, u = 0: {e['as if new, all sites']:.1f}% and {e['as if new, the eight cities']:.1f}%")


def test_left_over(U, P):
    by = moran(left_over(U), U.m)
    v = by.groupby(by.index.map(SET_OF)).mean().mean()
    print(f"\n2 WHAT IS LEFT OVER, Moran's I: {v:.3f} on average over the city groups (between -{LEFT} and {LEFT}): {verdict(abs(v) <= LEFT)} | plain average of 24 cities {by.mean():.3f}, from {by.min():.3f} ({by.idxmin()}) to {by.max():.3f} ({by.idxmax()})")
    print("  " + ", ".join(f"{k} {x:.2f}" for k, x in by.sort_values().items()))
    return v


def as_new(U, P, sites, luck):
    """Tests 3 and 4: the shares below the middle and below the top tenth, for u = 0, half of it and today."""
    y, t, out = U.m.y, P.t, []
    for number, (k, rows) in zip((3, 4, 4, "beside 4:"), sites.items()):
        q = pooled(rows, t)
        low, high = np.percentile(luck[k], [2.5, 97.5], axis=0)
        limits = [(min(a, x), max(z, w)) for (a, z), x, w in zip((MIDDLE, TOP), low, high)]                        # the limits that were asked for, or the range of chance where that is wider
        for kept in KEPT:
            lowest, middle, top = U.expected(kept)
            v = [shares(y < middle, t, rows, q), shares(y < top, t, rows, q), shares(y < lowest, t, rows, q)]
            ok = all(a <= x <= z for x, (a, z) in zip(v, limits))
            out.append({"test": number, "sites": k, "n": int(rows.sum()), "groups": t.set[rows].nunique() if q else int((t.set[rows].value_counts() >= FEWEST).sum()), "all together": q, "u kept": kept, "below the middle": v[0], "below the top tenth": v[1],
                        "below the lowest tenth": v[2], "middle, limits": limits[0], "top, limits": limits[1], "observed / middle": ratio(y - middle, t, rows, q), "observed / middle, by chance": (low[2], high[2]) if kept == 0 else "", "verdict": verdict(ok) if kept == 0 else ""})
    out = pd.DataFrame(out)
    for k, r in out[out["u kept"] == 0].groupby("sites", sort=False):
        r = r.iloc[0]
        print(f"\n{r.test} {k.upper()}, predicted as if new: {r.n} sites, {'all together' if r['all together'] else str(r.groups) + ' city groups'} | below the middle {r['below the middle']:.0f}% (limits {r['middle, limits'][0]:.0f} to {r['middle, limits'][1]:.0f}), "
              f"below the top tenth {r['below the top tenth']:.0f}% ({r['top, limits'][0]:.0f} to {r['top, limits'][1]:.0f}): {r.verdict} | below the lowest tenth {r['below the lowest tenth']:.0f}% | observed / middle {r['observed / middle']:.2f} (by chance {r['observed / middle, by chance'][0]:.2f} to {r['observed / middle, by chance'][1]:.2f})")
        for _, x in out[(out.sites == k) & (out["u kept"] > 0)].iterrows():
            print(f"    with {'half of' if x['u kept'] == .5 else 'all of'} today's u: below the middle {x['below the middle']:.0f}%, below the top tenth {x['below the top tenth']:.0f}%, observed / middle {x['observed / middle']:.2f}")
    v, (low, high) = luck[AGAIN].mean(0), np.percentile(luck[AGAIN][:, 2], [2.5, 97.5])
    print(f"    predicted as if new, a right model would give {v[0]:.0f}% and {v[1]:.0f}% at the stations in low surroundings, and observed / middle {v[2]:.2f} ({low:.2f} to {high:.2f}), because they were chosen for their low surroundings and share a low u with them")
    r = out.set_index(["sites", "u kept"])
    today, gap = r.loc[(STATIONS, 1.)], r.loc[(STATIONS, 0.), "observed / middle"]
    fair = {"the same places with today's u": all(a <= x <= z for x, (a, z) in zip((today["below the middle"], today["below the top tenth"]), (MIDDLE, TOP))), "stations with surroundings expected to be low": r.loc[(FAIR, 0.), "verdict"] == "PASSES", "distance from the middle": low <= gap <= high}
    print("    the three fair figures (docs/spatial_model.md, section 6):", ", ".join(f"{k} {'HOLDS' if v else 'DOES NOT HOLD'}" for k, v in fair.items()))
    return out


def tests():
    P, sites = Places(), None
    for outcome in OUTCOMES:
        U = Unseen(P.model(P.observed(outcome)))
        sites = sites or kinds(P, U)                                                                  # chosen once, by average floors
        print(f"\n==== {outcome.upper()} ====")
        e = errors(U, P)
        if outcome == FLOORS:
            test_today(e)
        else:
            print("typical error (no limit was set):", ", ".join(f"{k} {v:.1f}%" for k, v in e.items()))
        pd.Series({**e, "Moran's I": test_left_over(U, P)}, name=outcome).to_csv(OUT / f"spatial_today_{outcome.split()[0]}.csv")
        out = as_new(U, P, sites, chance(U, P, sites))
        out.to_csv(OUT / f"spatial_tests_{outcome.split()[0]}.csv", index=False)
        lowest, middle, top = U.expected(0.)
        now = U.expected(1.)
        P.t[["city", "hexagon", "set", "x", "y"]].assign(observed=np.exp(U.m.y), today=np.exp(now[1]), today_top=np.exp(now[2]), new_low=np.exp(lowest), new=np.exp(middle), new_top=np.exp(top), **sites).to_parquet(OUT / f"spatial_sites_{outcome.split()[0]}.parquet", index=False)


# ---------------------------------------------------------------- test 5: made-up centres

def move(P, rng):
    """Every second or further centre of a city goes to another place of that city, as far from the largest centre as the real one (within 10%, or half a km), and as far from the middle
    of its place. Places that hold a real centre are left out."""
    t, c = P.t, P.c.copy()
    row = {k: i for i, k in enumerate(zip(t.city, t.hexagon))}
    taken = P.holds.copy()
    for k, g in P.c.groupby("city"):
        x0, y0 = g[["x", "y"]].iloc[0]
        far = np.where(t.city == k, np.hypot(t.x - x0, t.y - y0) / 1000, np.inf)
        for j in g.index[1:]:
            i, km = row[k, c.cell[j]], np.hypot(c.x[j] - x0, c.y[j] - y0) / 1000
            choice = np.flatnonzero((np.abs(far - km) <= max(AROUND_KM, .1 * km)) & ~taken)
            n = rng.choice(choice)
            taken[n] = True
            c.loc[j, ["x", "y"]] = c.x[j] - t.x[i] + t.x[n], c.y[j] - t.y[i] + t.y[n]
            c.loc[j, "cell"] = t.hexagon[n]
    return c


FURTHER = "further centres"


def lift(m, f, name):
    """How much taller, in logs, a further centre makes the place it stands in: d x exp(-distance to the middle of the place / k), averaged over these centres."""
    d = m.d[:, 1:][m.holds]
    return f.b[m.names.index(name)] * np.exp(-d[d < .8] / f.kappa).mean()                             # the middle of a place is never 800 m from a centre that stands in it


def with_centres(P, y, c, start, apart=False):
    """The whole estimation with these centres. apart: the further centres have an effect of their own."""
    d = distances(P.t, c)
    first = np.arange(d.shape[1]) == 0
    m = P.model(y, d=d, holds=holding(P.t, c), terms={CENTRE: first * 1., FURTHER: ~first * 1.} if apart else None)
    f = m.fit(start=start, tries=ms.TRIES)
    return lift(m, f, FURTHER if apart else CENTRE), f


def made_up_centres(P, y, n, outcome="", seed=SEED):
    """Test 5, and beside it the same with an effect of their own for the further centres."""
    start = P.model(y).fit()
    rows = []
    for apart in (False, True):
        real, f = with_centres(P, y, P.c, start, apart)
        rng = np.random.default_rng(seed)
        sets = [move(P, rng) for _ in range(n)]
        fake = together(lambda i: (lambda v, g: (v, g.kappa, g.b[-1], g.lam))(*with_centres(P, y, sets[i], start, apart)), list(range(n)))
        rows.append(pd.DataFrame(fake, columns=["effect", "kappa", "delta", "lambda"]).assign(real=real, real_kappa=f.kappa, apart=apart, outcome=outcome))
    return pd.concat(rows, ignore_index=True)


def centres():
    P, out = Places(), []
    for outcome in OUTCOMES:
        r = made_up_centres(P, P.observed(outcome), SETS_OF_CENTRES, outcome)
        out.append(r)
        for apart, q in r.groupby("apart"):
            as_large = int((q.effect >= q.real).sum())
            print(f"5 MADE-UP CENTRES, {outcome}, {'further centres with an effect of their own (beside the test)' if apart else 'the model'}: the real ones make their place {100 * (np.exp(q.real.iloc[0]) - 1):+.0f}% taller (k {q.real_kappa.iloc[0]:.1f} km), "
                  f"made-up ones {100 * (np.exp(q.effect.median()) - 1):+.0f}% in the middle and {100 * (np.exp(q.effect.quantile(.95)) - 1):+.0f}% for one set in twenty | as large as the real one: {as_large} of {len(q)}" + ("" if apart else f" (at most {AT_MOST}): {verdict(as_large <= AT_MOST)}"), flush=True)
    pd.concat(out).to_csv(OUT / "spatial_made_up_centres.csv", index=False)


# ---------------------------------------------------------------- test 6: finished projects

def share_in(hexagons, shape, crs):
    """The share of every hexagon that lies in a shape."""
    cells = gpd.GeoSeries([shapely.Polygon([(o, a) for a, o in h3.cell_to_boundary(z)]) for z in hexagons], crs=4326).to_crs(crs).to_numpy()
    return shapely.area(shapely.intersection(cells, shape)) / shapely.area(cells)


def outlines(P):
    """The finished projects as the model sees them: drivers inside and in the 900 m around, km to the centres, the places they stand in and those within 2 km. No heights."""
    h, out = pd.read_parquet(HEXAGONS), []
    for _, r in gpd.read_file(PROJECTS).iterrows():
        code = SET_OF[r.city]
        crs = SETS[code]["crs"]
        shape = gpd.GeoSeries([r.geometry], crs=4326).to_crs(crs).iloc[0]
        band = shape.buffer(BAND_M).difference(shape)
        x0, y0, x1, y1 = shape.buffer(CLEAR_M).bounds
        q = h[(h.city == r.city) & h.x.between(x0, x1) & h.y.between(y0, y1)]
        inside, around = (q.usable_m2.to_numpy() * share_in(q.r9, s, crs) for s in (shape, band))
        c = P.c[P.c.city == r.city]
        places = pd.Series(inside).groupby(q.r8.to_numpy()).sum()
        a = P.t.hexagon.map(places).where(P.t.city == r.city).fillna(0).to_numpy()
        t = P.t[(P.t.set == code) & P.t.x.between(x0 - 1500, x1 + 1500) & P.t.y.between(y0 - 1500, y1 + 1500)]
        out.append(ms.SimpleNamespace(project=r.project, city=r.city, set=code, hectares=r.hectares, disappointed=pd.notna(r["disappointed because"]), shape=shape, band=band, inside=inside / inside.sum(),
                                      own=(inside @ q[DRIVERS].to_numpy()) / inside.sum(), beside=(around @ q[DRIVERS].to_numpy()) / around.sum(),
                                      km=np.hypot(q.x.to_numpy()[:, None] - c.x.to_numpy(), q.y.to_numpy()[:, None] - c.y.to_numpy()) / 1000,
                                      close=[j for j, z in enumerate(shapely.points(c.x, c.y)) if shape.distance(z) <= NEXT_M],                    # main centres in the project or within 500 m of it; 0 is the largest of the city
                                      places=a / a.sum(), near=t.index[share_in(t.hexagon, shape.buffer(CLEAR_M), crs) > 0].to_numpy()))
    return out


def measured(p):
    """The height of a finished project and of the 900 m around it, from the buildings whose middle lies there, and how much of its floor area is recorded."""
    from s11_observed_gfa import floors_of_tallest, with_parts
    f = pd.read_parquet(DATA / f"raw_{p.set}/floor_features.parquet", columns=["A", "x", "y"])
    s = pd.read_parquet(DATA / f"raw_{p.set}/storeys.parquet")
    gfa, out = f.A.to_numpy() * s.storeys.to_numpy(float), {}
    for name, shape in (("project", p.shape), ("around", p.band)):
        j = np.flatnonzero(shapely.contains_xy(shape, f.x.to_numpy(), f.y.to_numpy()))
        part = pd.DataFrame({"i": 0, "j": j, "foot": f.A.to_numpy()[j], "src": s.src.to_numpy()[j], "gfa": gfa[j]})
        tall = with_parts(part, s, p.set)
        out[name] = {FLOORS: part.gfa.sum() / part.foot.sum(), TALL: floors_of_tallest(tall.i, tall.floors.to_numpy(), tall.gfa.to_numpy()).iloc[0], "buildings": len(j), "recorded": part.gfa[part.src.isin(ON_THE_MAP)].sum() / part.gfa.sum()}
    return out


def component(full, f, u, a):
    """Today's u of an outline, as the leftovers of all places outside it predict it."""
    own, Q = np.flatnonzero((a > 0) & full.fitted), full.precision(f)
    if not len(own):
        return 0.
    outside = np.where((a > 0) | ~full.fitted, 0., u)
    return a[own] @ np.linalg.solve(Q[own][:, own].toarray(), -(Q[own] @ outside))


def judged(P, y, found, heights, around):
    """Every finished project, predicted as if new by a fit that has seen neither its city group nor any project or the 2 km around it."""
    away = np.ones(len(P.t), bool)
    for p in found:
        away[p.near] = False
    U, full, out = Unseen(P.model(y, use=away, eigen={})), P.model(y), []
    m = U.m
    for p, h, z in zip(found, heights, around):
        f = U.fits[p.set]
        v = m.drivers(f)
        level = m.level(y - v)
        i = m.at[p.city][0]
        mean, n = m.mean.loc[p.city].to_numpy(), len(DRIVERS)
        centre = f.b[-1] * (p.inside @ np.exp(-p.km / f.kappa))
        middle = level[i] + (p.own - mean) @ f.b[:n] + (p.beside - mean) @ f.b[n:2 * n] + centre.sum()
        s, (low, top), (z_others, weight) = np.sqrt(variance(full, f, p.places)), U.tenths[p.set][0], U.others[p.set]
        u = component(full, f, y - v - level, p.places)
        out.append({"project": p.project, "city": p.city, "hectares": p.hectares, "disappointed": p.disappointed, "observed": h, "lowest tenth": np.exp(middle + low * s), "middle": np.exp(middle), "top tenth": np.exp(middle + top * s),
                    "around it": z, "with half of u": np.exp(middle + u / 2), "with all of u": np.exp(middle + u), "ordinary places that are lower, %": 100 * weight[z_others[:, 0] < (np.log(h) - middle) / s].sum(), "at a centre": "the largest" if 0 in p.close else "yes" if p.close else "", "without that centre": np.exp(middle - centre[p.close].sum()) if p.close else np.nan})
    out = pd.DataFrame(out)
    out["inside"] = out.observed.between(out["lowest tenth"], out["top tenth"])
    return out.assign(**{f"miss, {k}": 100 * (out[k] / out.observed - 1).abs() for k in ("middle", "around it", "with half of u", "with all of u")}), (~away).sum()


def projects():
    P = Places()
    found = outlines(P)
    seen = together(lambda i: measured(found[i]), list(range(len(found))))
    for outcome in OUTCOMES:
        r, gone = judged(P, P.observed(outcome), found, [h["project"][outcome] for h in seen], [h["around"][outcome] for h in seen])
        r = r.assign(recorded=[h["project"]["recorded"] for h in seen], buildings=[h["project"]["buildings"] for h in seen])
        r.to_csv(OUT / f"spatial_projects_{outcome.split()[0]}.csv", index=False)
        inside, a, z = r.inside.mean(), r["miss, middle"].median(), r["miss, around it"].median()
        print(f"\n==== {outcome.upper()} ====\n6 FINISHED PROJECTS: {len(r)}; {gone} places in or within 2 km of them were left out of the fit\n" + r.sort_values("observed", ascending=False).drop(columns=["hectares", "buildings"]).round(2).to_string(index=False))
        print(f"between the lowest and the top tenth: {r.inside.sum()} of {len(r)} = {100 * inside:.0f}% (at least {100 * WITHIN:.0f}%): {verdict(inside >= WITHIN)} | above the top tenth {(r.observed > r['top tenth']).sum()}, below the lowest {(r.observed < r['lowest tenth']).sum()} | above the middle {(r.observed > r.middle).sum()}")
        print(f"typical miss of the middle {a:.0f}%, of copying the 900 m around {z:.0f}% (must be higher): {verdict(a < z)} | closer than copying in {(r['miss, middle'] < r['miss, around it']).sum()} of {len(r)} | with half of u {r['miss, with half of u'].median():.0f}%, with all of it {r['miss, with all of u'].median():.0f}%")
        rest = r[~r.project.str.contains("|".join(SEEN))]
        print(f"  without the {len(r) - len(rest)} projects that hold a site in the list of largest misses of the height model: {rest.inside.sum()} of {len(rest)} inside, typical miss of the middle {rest['miss, middle'].median():.0f}%, of copying {rest['miss, around it'].median():.0f}%")
        print("  disappointed:", r[r.disappointed][["inside"]].mean().round(2).to_dict(), "| others:", r[~r.disappointed][["inside"]].mean().round(2).to_dict(), "| at least half recorded:", len(r[r.recorded >= .5]), "projects,", int(r[r.recorded >= .5].inside.sum()), "inside", flush=True)


def after():
    """Looked at after the results, so not part of any test: how far the finished projects lie from the model, by size and by city, in the model's own places (also with the rules of baseline.py), and every city on its own."""
    P = Places()
    rules = pd.read_parquet(OUT / "baseline_sites.parquet").set_index(["city", "hexagon"]).loc[pd.MultiIndex.from_frame(P.t[["city", "hexagon"]])].reset_index()
    found, in_places = gpd.read_file(PROJECTS), []
    for n, r in found.iterrows():
        shape = gpd.GeoSeries([r.geometry], crs=4326).to_crs(SETS[SET_OF[r.city]]["crs"]).iloc[0]
        x0, y0, x1, y1 = shape.buffer(1000).bounds
        i = np.flatnonzero((P.t.city == r.city) & P.t.x.between(x0, x1) & P.t.y.between(y0, y1))
        in_places += [(r["project"], j) for j in i[share_in(P.t.hexagon[i], shape, SETS[SET_OF[r.city]]["crs"]) >= .5]]
    names, rows = map(list, zip(*in_places))
    for outcome in OUTCOMES:
        s, r = (f(OUT / f"spatial_{k}_{outcome.split()[0]}.{e}") for f, k, e in ((pd.read_parquet, "sites", "parquet"), (pd.read_csv, "projects", "csv")))
        gap, mean = np.log(r.observed / r.middle), lambda v: np.exp(v.mean())
        city = gap.groupby(r.city).mean()
        half = student.ppf(.975, len(city) - 1) * city.std() / np.sqrt(len(city))
        print(f"\n==== {outcome.upper()}, looked at afterwards ====\nfinished projects, observed / middle: {mean(gap):.2f} (one in ten below {np.exp(gap.quantile(.1)):.2f}, half below {np.exp(gap.median()):.2f}, one in ten above {np.exp(gap.quantile(.9)):.2f}); average of {len(city)} cities {mean(city):.2f} ({np.exp(city.mean() - half):.2f} to {np.exp(city.mean() + half):.2f})")
        print("  by size:", ", ".join(f"{k} {mean(gap[q]):.2f} ({q.sum()})" for k, q in (("under 40 ha", r.hectares < 40), ("40 to 100 ha", r.hectares.between(40, 99.9)), ("100 ha and more", r.hectares >= 100))), "| disappointed", round(mean(gap[r.disappointed]), 2), "| others", round(mean(gap[~r.disappointed]), 2), "| at least half recorded", round(mean(gap[r.recorded >= .5]), 2))
        q = r["ordinary places that are lower, %"]
        print(f"  half of them stand above {q.median():.1f}% of ordinary places with the same conditions; {(q > 95).sum()} of {len(q)} above 95%, {(q > 99).sum()} above 99% | observed / 900 m around: {mean(np.log(r.observed / r['around it'])):.2f}")
        a = s.iloc[rows]
        print(f"  the {len(a)} places of the model that lie at least half inside one of {len(set(names))} projects: observed / middle {mean(np.log(a.observed / a.new)):.2f}, above the middle {100 * (a.observed > a.new).mean():.0f}%, inside the range {100 * a.observed.between(a.new_low, a.new_top).mean():.0f}% | observed / expected of the "
              + ", ".join(f"{k} {mean(np.log(a.observed / rules.loc[rows, f'{outcome}, {k}'])):.2f}" for k in ("height model", "surroundings", "next blocks")))
        print("  all places, average of the city groups:", ", ".join(f"{k} {100 * by_group(s.observed < s[c], s).mean():.1f}%" for k, c in (("below the lowest tenth", "new_low"), ("below the middle", "new"), ("below the top tenth", "new_top"))))
        y = np.log(s.observed)
        miss = lambda v: pd.Series(100 * np.abs(v / s.observed - 1)).groupby(s.city).median()
        each = pd.DataFrame({"sites": s.groupby("city").size(), "today": miss(np.exp(levelled(np.log(s.today), y, P.t))), "copying the surroundings": miss(rules[f"{outcome}, surroundings"]), "as if new": miss(np.exp(levelled(np.log(s.new), y, P.t)))})
        each.round(4).to_csv(OUT / f"spatial_cities_{outcome.split()[0]}.csv")
        groups = each.groupby(each.index.map(SET_OF)).mean()
        print("typical error of every city, %\n" + each.round(1).sort_values("today").to_string() + f"\n  average of the city groups: {groups.mean().round(1).to_dict()} | today lower than copying in {(groups.today < groups['copying the surroundings']).sum()} of {len(groups)}", flush=True)


# ---------------------------------------------------------------- checks: the same equation with other choices

SLX, SDM, TWO, THREE, SIZE, LOCAL = "without the spatial error", "with the heights of the neighbours", "neighbours up to two hexagons away", "up to three, the closer the more", "centres count by their size", "with distance to a smaller centre"
MODEL = "the model"


def other_choices(P):
    """Everything that is changed one at a time. All of them use the same places."""
    size = np.zeros_like(P.d)
    for k, g in P.c.groupby("city"):
        size[np.ix_(P.t.city == k, range(len(g)))] = g["size"].to_numpy()
    km = pd.read_parquet(OUT / "smaller_centres.parquet").set_index("r9").km
    h = pd.read_parquet(HEXAGONS)
    far = np.log1p(h.r9.map(km))                                                                      # as in smaller_centres.py, averaged over the place like every driver
    far = (far * h.usable_m2).groupby([h.city, h.r8]).sum() / h.usable_m2.groupby([h.city, h.r8]).sum()
    local = pd.DataFrame({"smaller centre": far.loc[pd.MultiIndex.from_frame(P.t[["city", "hexagon"]])].to_numpy()})
    used = P.model(np.zeros(len(P.t))).fitted
    return {MODEL: {}, SLX: {"form": NONE}, SDM: {"form": LAG}, TWO: {"A": links(P.t, 2), "use": used, "eigen": {}}, THREE: {"A": links(P.t, 3, True), "use": used, "eigen": {}}, SIZE: {"terms": {CENTRE: size}}, LOCAL: {"more": local}}


def whole_effect(m, f):
    """What goes with the usual change of a driver in a place and all around it, and with the main centres where they stand, in %."""
    n, echo = len(DRIVERS), 1 / (1 - f.lam) if m.form == LAG else 1.
    out = {k: 100 * (np.exp((f.b[i] + f.b[n + i]) * CHANGE[k][1] * echo) - 1) for i, k in enumerate(DRIVERS)}
    only = m.centres(f.kappa) @ f.b[-len(m.terms):]
    only = splu(m.filter(f).tocsc()).solve(only) if m.form == LAG else only
    out[CENTRE] = 100 * (np.exp(only[m.holds].mean()) - 1)
    if "smaller centre" in m.names:
        out["smaller centre, 2 km instead of 4"] = 100 * (np.exp(f.b[m.names.index("smaller centre")] * np.log(3 / 5)) - 1)
    return out


def moments(m, start, rounds=30):
    """Another way to estimate l (Kelejian and Prucha 2010): the two moments hold whatever the spread of e is, place by place. k stays at the value of the fit."""
    w, W, lam = np.zeros(len(m.y)), m.W, start.lam
    for (k, i), v in zip(m.at.items(), m.weight(np.ones(len(m.cities), bool))):
        w[i] = v
    w = np.where(m.fitted, w, 0)
    diagonal = np.asarray(W.multiply(W).sum(0)).ravel()                                               # of W'W
    X = np.column_stack([m.X, m.centres(start.kappa)])
    P, s = m.products(start.kappa)
    for _ in range(rounds):
        b, _ = m.solve((m.weight(np.ones(len(m.cities), bool))[:, None, None] * m.equations(P, s, lam, 1.)).sum(0))
        u = m.y - X @ b
        u = np.where(m.fitted, u - pd.Series(np.where(m.fitted, u, np.nan)).groupby(m.city).transform("mean").to_numpy(), 0.)
        a, z = W @ u, W @ (W @ u)

        def gap(l):
            e, we = u - l * a, a - l * z
            return ((w * (we ** 2 - diagonal * e ** 2)).sum() / (w * e ** 2).sum()) ** 2 + ((w * e * we).sum() / (w * e ** 2).sum()) ** 2
        new = minimize_scalar(gap, bounds=(0, .999), method="bounded", options={"xatol": 1e-10}).x
        if abs(new - lam) < 1e-8:
            break
        lam = new
    return ms.SimpleNamespace(b=b, lam=lam, kappa=start.kappa)


def checks():
    P = Places()
    choices = other_choices(P)
    for outcome in OUTCOMES:
        y, rows, errors = P.observed(outcome), {}, {}
        for name, change in choices.items():
            U = Unseen(P.model(y, **change), tenths=False)
            m, f = U.m, U.all
            errors[name] = {"today": typical(levelled(U.expected_middle(1.), y, P.t), y, P.t), "as if new": typical(levelled(U.middle, y, P.t), y, P.t)}
            i = moran(left_over(U), m, rows_to_one(m.A if name in (TWO, THREE) else P.A))
            rows[name] = {"l": f.lam, "k": f.kappa, "fit": 1000 * (f.value - (rows[MODEL]["value"] if rows else f.value)) / len(m.groups), "value": f.value, "today %": errors[name]["today"].mean(), "as if new %": errors[name]["as if new"].mean(),
                          "Moran's I": i.groupby(i.index.map(SET_OF)).mean().mean(), **whole_effect(m, f)}
            low, high = ms.ranges(np.array(list(whole_effect(m, f).values())), [list(whole_effect(m, g).values()) for g in U.fits.values()])
            rows[name] |= {f"{k}, low": v for k, v in zip(whole_effect(m, f), low)} | {f"{k}, high": v for k, v in zip(whole_effect(m, f), high)}
            if name == MODEL:
                g = moments(m, f)
                rows["method of moments"] = {"l": g.lam, "k": g.kappa, **whole_effect(m, g)}
        r = pd.DataFrame(rows).T
        r.drop(columns="value").to_csv(OUT / f"spatial_checks_{outcome.split()[0]}.csv")
        print(f"\n==== {outcome.upper()} ====  fit: log-likelihood per 1,000 places against the model\n" + r[[c for c in r if not c.endswith(("low", "high")) and c != "value"]].astype(float).round(2).T.to_string())
        for name in choices:
            for kind in ("today", "as if new"):
                gain = errors[MODEL][kind] - errors[name][kind]
                if name != MODEL:
                    better = (gain.mean() >= POINTS and (gain > 0).mean() >= MOST) or None
                    worse = (gain.mean() <= -POINTS and (gain < 0).mean() >= MOST) or None
                    print(f"{name}, {kind}: {gain.mean():+.1f} points lower error, lower in {(gain > 0).sum()} of {len(gain)} city groups: {'BETTER than the model' if better else 'worse than the model' if worse else 'no clear difference'}")
        if LOCAL in rows:
            k = "smaller centre, 2 km instead of 4"
            print(f"{k}: {rows[LOCAL][k]:+.1f}% ({rows[LOCAL][k + ', low']:+.1f} to {rows[LOCAL][k + ', high']:+.1f})", flush=True)


# ---------------------------------------------------------------- one site, before and after

BANDS_KM = [0, .01, 1.2, 2, 3, 5]                                                                     # the site, its neighbours, and rings around it


def example():
    """The city with the 12th lowest error of 24 for today (the next one if it has no such site); there, the site without an open station within 2 km and with all six neighbours whose distance to the
    largest centre is closest to the median of such sites. The new station and the new centre stand in its middle; the station reaches as many others as the median open station of the city."""
    P = Places()
    t, h, y = P.t, pd.read_parquet(HEXAGONS), P.observed(FLOORS)
    U = {k: Unseen(P.model(P.observed(k))) for k in OUTCOMES}
    miss = pd.Series(100 * np.abs(np.exp(levelled(U[FLOORS].expected(1.)[1], y, t) - y) - 1)).groupby(t.city).median().sort_values()
    for city in miss.index[11:]:
        code, here = SET_OF[city], np.flatnonzero(t.city == city)
        st = pd.read_parquet(DATA / f"out_{code}/stations_network.parquet").query("open")
        if not len(st):
            continue
        km = np.hypot(t.x.to_numpy()[here][:, None] - st.x.to_numpy(), t.y.to_numpy()[here][:, None] - st.y.to_numpy()).min(1) / 1000
        free = here[(km > 2) & (np.asarray(P.A.sum(1)).ravel()[here] == 6) & ~P.holds[here]]
        if len(free):
            break
    site, reach = free[np.argmin(np.abs(P.d[free, 0] - np.median(P.d[free, 0])))], st.reach.median()
    x0, y0 = t.x[site], t.y[site]
    q = h[h.city == city]
    old = q["rail station"].to_numpy()
    new = np.maximum(old, ms.nearness(1.3 * np.hypot(q.x - x0, q.y - y0)) * np.log1p(reach))
    gain = (pd.Series((new - old) * q.usable_m2.to_numpy()).groupby(q.r8.to_numpy()).sum() / q.usable_m2.groupby(q.r8.to_numpy()).sum())
    dx = np.where(t.city == city, t.hexagon.map(gain).fillna(0), 0.)
    away, j = np.hypot(t.x - x0, t.y - y0).to_numpy() / 1000, DRIVERS.index("rail station")
    band = pd.cut(away[here], BANDS_KM, right=False, labels=["the site", "next to it", "1.2 to 2 km", "2 to 3 km", "3 to 5 km"])
    holds = P.holds.copy()
    holds[site] = True
    lon, lat = Transformer.from_crs(SETS[code]["crs"], 4326, always_xy=True).transform(x0, y0)
    print(f"{city} (typical error today {miss[city]:.1f}%), site {t.hexagon[site]} at {lat:.4f}, {lon:.4f}, {P.d[site, 0]:.1f} km from the largest centre, nearest open station {km[here == site][0]:.1f} km | the new station reaches {reach:.0f} others")
    rows, around = [], {}
    for outcome, V in U.items():
        m, f = V.m, V.fits[code]
        plus = {"as it is": np.zeros(len(t)), "new station": f.b[j] * dx + f.b[len(DRIVERS) + j] * (rows_to_one(P.A) @ dx), "new centre": f.b[-1] * np.where(t.city == city, np.exp(-away / f.kappa), 0.)}
        plus["both"] = plus["new station"] + plus["new centre"]
        with_centre = P.model(P.observed(outcome), holds=holds)
        for name, v in plus.items():
            alone, known = variance(with_centre if name in ("new centre", "both") else m, f, np.arange(len(t)) == site), V.spread[site, 0] ** 2 - V.spread[site, 2] ** 2      # a place that holds a centre has a spread of its own
            for kept, u in enumerate(KEPT):
                low, top = V.tenths[code][kept]
                s, middle = np.sqrt(alone - u ** 2 * known), V.middle[site] + u * V.u[site] + v[site]
                rows.append({"outcome": outcome, "change": name, "u kept": u, "lowest tenth": np.exp(middle + low * s), "middle": np.exp(middle), "top tenth": np.exp(middle + top * s), "observed today": np.exp(P.observed(outcome)[site])})
            around[outcome, name] = 100 * (np.exp(pd.Series(v[here]).groupby(band, observed=False).mean()) - 1)
        print(f"{outcome}: observed {np.exp(P.observed(outcome)[site]):.1f}")
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "spatial_example.csv", index=False)
    a = pd.DataFrame(around).drop(columns="as it is", level=1)
    a.to_csv(OUT / "spatial_example_around.csv")
    print(r.pivot_table(index=["outcome", "change"], columns="u kept", values=["lowest tenth", "middle", "top tenth"], sort=False).round(1).to_string())
    print("change in the middle, %, by distance from the middle of the site\n" + a.round(1).to_string())


# ---------------------------------------------------------------- heights made up from known values

TRUE = {"b": np.r_[-.25, .05, .25, 0, .15, .05, -.05, -.05, .02, .1, -.1, 0, .05, 0, .3], "lam": .9, "kappa": 2., "ratio": 1.4, "sigma": .12}


def world(P, rng, further=.3, differ=.5):
    """Heights that follow the equation. Every city group has its own effects (spread: half their size), its own l and its own spread of e, around the values in TRUE. further: the effect of the further centres."""
    m, near = P.model(np.zeros(len(P.t))), np.exp(-P.d / TRUE["kappa"])
    e, y = rng.normal(size=len(P.t)) * np.where(P.holds, TRUE["ratio"], 1), np.zeros(len(P.t))
    for g in m.groups:
        b = TRUE["b"] * (1 + differ * rng.normal(size=len(TRUE["b"])))
        i = np.flatnonzero(P.t.set == g)
        f = ms.SimpleNamespace(lam=ms.back(ms.logit(TRUE["lam"]) + .3 * rng.normal()))
        u = splu(m.filter(f)[i][:, i].tocsc()).solve(e[i] * TRUE["sigma"] * np.exp(.2 * rng.normal()))
        y[i] = m.X[i] @ b[:-1] + b[-1] * (near[i, 0] + further / TRUE["b"][-1] * near[i, 1:].sum(1)) + u
    return y + pd.Series(rng.normal(1.3, .4, len(m.cities)), index=m.cities)[m.city].to_numpy()


def made_up(worlds=20, sets=39):
    P, rng = Places(), np.random.default_rng(SEED + 1)
    P.t = P.t.drop(columns=list(OUTCOMES))
    n, rows, luck = len(DRIVERS), [], None
    at = lambda b, k: b[-1] * np.exp(-P.d[:, 1:][P.holds & (P.d[:, 1:].min(1) < .8), :].min(1) / k).mean()      # a further centre at its own place
    totals = lambda b, k: np.r_[(b[:n] + b[n:2 * n]) * [CHANGE[j][1] for j in DRIVERS], at(b, k)]
    truth, names = totals(TRUE["b"], TRUE["kappa"]), [*DRIVERS, CENTRE]
    for w in range(int(worlds)):
        y = world(P, rng)
        U = Unseen(P.model(y), tenths=False)
        value, without = totals(U.all.b, U.all.kappa), np.array([totals(f.b, f.kappa) for f in U.fits.values()])
        low, high = ms.ranges(value, without)
        sites = kinds(P, U, rows_to_one(P.A) @ np.exp(y))
        luck = luck or chance(U, P, sites)
        i = moran(left_over(U), U.m)
        r = {"l": U.all.lam, "k": U.all.kappa, "ratio": U.all.ratio, "Moran's I": i.groupby(i.index.map(SET_OF)).mean().mean(), "today %": typical(levelled(U.expected(1.)[1], y, P.t), y, P.t).mean(), "as if new %": typical(levelled(U.middle, y, P.t), y, P.t).mean()}
        for name, kept in (("", 0.), (", with today's u", 1.)):
            _, middle, top = U.expected(kept)
            for k, v in sites.items():
                q = pooled(v, P.t)
                r[f"{k}{name}: below the middle"], r[f"{k}{name}: below the top tenth"] = shares(y < middle, P.t, v, q), shares(y < top, P.t, v, q)
        rows.append(r | {f"{k}, found": v for k, v in zip(names, value)} | {f"{k}, in range": float(a <= t <= z) for k, a, t, z in zip(names, low, truth, high)})
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "spatial_made_up.csv", index=False)
    print(pd.DataFrame({"true": truth, "found, average": [r[f"{k}, found"].mean() for k in names], "spread": [r[f"{k}, found"].std() for k in names], "true value in the 95% range, %": [100 * r[f"{k}, in range"].mean() for k in names]}, index=names).round(3).to_string())
    print(r[[c for c in r if ":" in c or c in ("l", "k", "ratio", "Moran's I", "today %", "as if new %")]].describe(percentiles=[.05, .5, .95]).T[["mean", "5%", "50%", "95%"]].round(2).to_string())
    print("range of chance for the same sites (below the middle, below the top tenth, observed / middle):\n" + "\n".join(f"  {k}: " + " | ".join(str(np.percentile(v, q, axis=0).round(2).tolist()) for q in (2.5, 50, 97.5)) for k, v in luck.items()))
    ok = lambda k: sum(all(min(a, np.percentile(luck[k][:, j], 2.5)) <= x <= max(z, np.percentile(luck[k][:, j], 97.5)) for j, (x, (a, z)) in enumerate(zip(v, (MIDDLE, TOP)))) for v in r[[f"{k}: below the middle", f"{k}: below the top tenth"]].to_numpy())
    print("a right model passes:", ", ".join(f"{k} {ok(k)} of {len(r)}" for k in sites))


def made_up_test(worlds=8, sets=39):
    """Test 5 on made-up heights: how often does it call the further centres real when they are (+35%), and when they are not?"""
    P, rng, rows = Places(), np.random.default_rng(SEED + 2), []
    P.t = P.t.drop(columns=list(OUTCOMES))
    for further in (0., .3):
        for w in range(int(worlds)):
            r = made_up_centres(P, world(P, rng, further), int(sets), seed=w)
            for apart, q in r.groupby("apart"):
                rows.append({"true effect of further centres": further, "apart": apart, "real": q.real.iloc[0], "made-up, middle": q.effect.median(), "as large": int((q.effect >= q.real).sum())})
            print(rows[-2:], flush=True)
    r = pd.DataFrame(rows).assign(passes=lambda d: d["as large"] <= .05 * (int(sets) + 1) - 1 + 1e-9)
    r.to_csv(OUT / "spatial_made_up_test.csv", index=False)
    print(r.groupby(["true effect of further centres", "apart"]).agg({"real": "mean", "made-up, middle": "mean", "as large": "median", "passes": "mean"}).round(2).to_string())


if __name__ == "__main__":
    for part in sys.argv[1:]:
        name, _, given = part.partition("=")
        {"tests": tests, "centres": centres, "projects": projects, "after": after, "checks": checks, "example": example, "made_up": made_up, "made_up_test": made_up_test}[name](*filter(None, given.split(",")))
