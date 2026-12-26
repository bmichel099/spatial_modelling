"""Finished projects in the spatial height model (../model_spatial.py): one more term, four tests. Rules, limits and what follows were written before anything was drawn or measured:
docs/planned_projects.md. The projects were drawn by planned_projects.py (planned_projects.geojson).

    ln h = level of the city + b X + t W X + d x sum over the main centres of exp(-distance / k) + P (p0 + p1 minutes + p2 rail station) + u,        u = l W u + e

P          1 for a finished project, 0 elsewhere. minutes: ln of the minutes to the largest main centre, divided by 20
a project  one place with the drivers inside its outline, those of the 900 m around it in the place of its neighbours' drivers, and a spread of its own.
           The sites it covers leave the fit, and it takes their place among the neighbours

made_up    heights made up from known values: does the estimate find them, do the ranges hold, how often does a right model pass the four tests?
heights    average floors of all projects and of the 900 m around them, from the buildings whose middle lies there  -> data/out/project_heights.csv
fit        the coefficients with their ranges                                                                       -> project_coefficients.csv
tests      the four tests, and the 34 known projects beside them                                                    -> project_results.csv
example    the site of checks/spatial_model.py again: as it is, with a new station, with a new centre               -> data/out/project_example.csv

Run from pipeline/ (after model_spatial.py places and fit):  python3 checks/project_model.py heights fit tests example
"""
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from scipy import sparse
from scipy.sparse.linalg import splu

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import model_spatial as ms
from config import DATA, OUT, ROOT, SETS
from model_spatial import BESIDE, CENTRE, CHANGE, DRIVERS, FLOORS, HEXAGONS, KEPT, SimpleNamespace, Spatial, combinations, distances, holding, links, main_centres, quantile, ranges, together
from planned_projects import SET_OF
from spatial_model import BAND_M, BANDS_KM, DRAWS, measured, share_in, verdict

HERE = Path(__file__).resolve().parent
DRAWN, KNOWN = HERE / "planned_projects.geojson", HERE / "finished_projects.geojson"
COEFFICIENTS, RESULTS, HEIGHTS = HERE / "project_coefficients.csv", HERE / "project_results.csv", OUT / "project_heights.csv"
PROJECT = 2                                                                                           # the third kind of place, after ordinary ones and those that hold a main centre
TAKEN, REBUILT = .1, 35                                                                               # a project takes the place of every site of which it covers at least this share; rebuilt land: less than 35% of today's built surface is new since 2000
TERMS = ["a project", "a project, minutes", "a project, rail station"]
OWN = slice(2 * len(DRIVERS), 2 * len(DRIVERS) + len(TERMS))                                          # where the term for projects stands among the coefficients
MIDDLE, INSIDE, RING = (40, 60), (70, 90), (.8, 1.25)                                                 # tests 1 to 3
SEED = 0
MINUTES, STATION = DRIVERS.index("minutes to main centre"), DRIVERS.index("rail station")


# ---------------------------------------------------------------- the projects as places, without their heights

def outline(r, c, h, code):
    """One project as the equation sees it: drivers inside and in the 900 m around, km from its hexagons of about 10 ha to the centres, and the sites it takes the place of."""
    crs = SETS[code]["crs"]
    shape = gpd.GeoSeries([r.geometry], crs=4326).to_crs(crs).iloc[0]
    band = shape.buffer(BAND_M).difference(shape)
    x0, y0, x1, y1 = band.bounds
    q = h[(h.city == r.city) & h.x.between(x0 - 300, x1 + 300) & h.y.between(y0 - 300, y1 + 300)]
    inside, around = (q.usable_m2.to_numpy() * share_in(q.r9, s, crs) for s in (shape, band))
    c = c[c.city == r.city]
    middle = r.geometry.centroid
    sites = h3.grid_disk(h3.latlng_to_cell(middle.y, middle.x, 8), 1 + int(np.hypot(x1 - x0, y1 - y0) / 1000))
    share = share_in(sites, shape, crs)
    return SimpleNamespace(project=r["project"], city=r.city, set=code, shape=shape, band=band, x=shape.centroid.x, y=shape.centroid.y,
                           own=inside @ q[DRIVERS].to_numpy() / inside.sum(), beside=around @ q[DRIVERS].to_numpy() / around.sum(), inside=inside / inside.sum(),
                           km=np.hypot(q.x.to_numpy()[:, None] - c.x.to_numpy(), q.y.to_numpy()[:, None] - c.y.to_numpy()) / 1000,
                           holds=any(shape.contains(p) for p in shapely.points(c.x, c.y)), taken={z for z, s in zip(sites, share) if s >= TAKEN or s == share.max()})


def projects(path):
    c, h = main_centres(), pd.read_parquet(HEXAGONS)
    g = gpd.read_file(path)
    return g.drop(columns="geometry"), [outline(r, c, h, SET_OF[r.city]) for _, r in g.iterrows()]


class Places:
    """All places of about 70 ha and the finished projects (drawn, or drawn and known) behind them, without heights."""

    def __init__(self, found, gone=()):
        t, c = pd.read_parquet(ms.TABLE), main_centres()
        self.t0, self.found, self.first = t, found, len(t)
        row = {k: i for i, k in enumerate(zip(t.city, t.hexagon))}
        self.sites = [np.array([row[p.city, z] for z in sorted(p.taken) if (p.city, z) in row], int) for p in found]
        use = np.ones(len(t), bool)
        use[np.concatenate([*self.sites, *([row[p.city, z] for z in p.taken if (p.city, z) in row] for p in gone)]).astype(int)] = False
        more = pd.DataFrame([{"city": p.city, "set": p.set, "x": p.x, "y": p.y, **dict(zip(DRIVERS, p.own))} for p in found])
        self.t = pd.concat([t, more], ignore_index=True)
        self.use = np.r_[use, np.ones(len(found), bool)]
        self.kind = np.r_[holding(t, c).astype(int), np.full(len(found), PROJECT)]
        self.is_project = self.kind == PROJECT
        A = links(t)
        d = distances(t, c)
        self.A, self.d, self.eigen = self.join(A, row), np.vstack([d, np.full((len(found), d.shape[1]), np.inf)]), {}
        mean = t[DRIVERS].groupby(t.city).mean()
        X = (t[DRIVERS] - mean.loc[t.city].to_numpy()).to_numpy(float)
        own, beside = (np.array([getattr(p, k) - mean.loc[p.city].to_numpy() for p in found]) for k in ("own", "beside"))
        P = np.zeros((len(self.t), len(TERMS)))
        P[self.first:] = [(1, p.own[MINUTES] - np.log(20), p.own[STATION]) for p in found]
        self.X = np.column_stack([np.vstack([X, own]), np.vstack([ms.rows_to_one(A) @ X, beside]), P])   # the drivers of the neighbours of an ordinary place stay those of the sites around it
        n = [len(p.inside) for p in found]
        self.inside = sparse.csr_matrix((np.concatenate([p.inside for p in found]), (np.repeat(np.arange(len(found)), n), np.arange(sum(n)))))
        self.km = np.full((sum(n), self.d.shape[1]), np.inf)
        for a, p in zip(np.cumsum([0, *n]), found):
            self.km[a:a + len(p.km), :p.km.shape[1]] = p.km

    def join(self, A, row):
        """A project is a neighbour of every place that borders on a site it takes the place of, and of another project if their sites border on each other or are the same."""
        i, j = [], []
        near = [{z for c in p.taken for z in h3.grid_disk(c, 1)} for p in self.found]
        for a, p in enumerate(self.found):
            beside = [row[p.city, z] for z in near[a] - p.taken if (p.city, z) in row] + [self.first + b for b, q in enumerate(self.found) if b != a and q.city == p.city and q.taken & near[a]]
            i, j = i + [self.first + a] * len(beside), j + beside
        n, links_ = len(self.t), sparse.csr_matrix((np.ones(len(i)), (i, j)), shape=(len(self.t), len(self.t)))
        A = sparse.block_diag([A, sparse.csr_matrix((n - self.first, n - self.first))]).tocsr()
        return ((A + links_ + links_.T) > 0).astype(float).tocsr()

    def model(self, y, alike=False):
        """y: ln of the heights of all places, the projects last. alike: every project has the same weight, wherever it stands."""
        return WithProjects(self, y, alike)


class WithProjects(Spatial):
    def __init__(self, places, y, alike=False):
        self.places = places
        super().__init__(places.t, y, places.d, places.kind == 1, places.A, places.use, eigen=places.eigen, kind=places.kind)
        self.share = np.ones(len(self.cities))
        if alike:                                                                                    # the projects together keep the weight that they have
            n = self.n[:, PROJECT]
            self.share = self.size * (n / self.size).sum() / n.sum()
        self.n[:, PROJECT] *= self.share

    def columns(self, A, more):
        return self.places.X, [*DRIVERS, *(k + BESIDE for k in DRIVERS), *TERMS]

    def centres(self, kappa):
        near = np.exp(-self.d / kappa)
        near[self.places.first:] = self.places.inside @ np.exp(-self.places.km / kappa)
        return near.sum(1)[:, None]

    def products(self, kappa):
        P, s = super().products(kappa)
        P[:, PROJECT] *= self.share[:, None, None, None]
        s[:, PROJECT] *= self.share[:, None, None]
        return P, s

    def level(self, v, use=None):
        """The level of a city comes from its ordinary places, never from a project."""
        return super().level(v, ~self.places.is_project if use is None else use & ~self.places.is_project)


# ---------------------------------------------------------------- predictions for projects, by fits that have not seen their city

def variances(m, f, rows):
    """The variance of u of some places about which nothing is known but their position (as model_spatial.variance, for many places at once). A place without neighbours gets the average of the others."""
    unit = np.zeros((len(m.y), len(rows)))
    unit[rows, np.arange(len(rows))] = 1
    v = f.sigma ** 2 * (m.scale(f)[:, None] ** 2 * splu(m.filter(f).T.tocsc()).solve(unit) ** 2).sum(0)
    return np.where(m.fitted[rows], v, v[m.fitted[rows]].mean())


def says(m, f, rows):
    """What a fit expects of some projects: ln of the middle if u is zero, today's u, and the spread for every share of u in KEPT."""
    v = m.drivers(f)
    middle = v + m.level(m.y - v)
    u, today = (a[rows] for a in m.local(f, m.y - middle))
    new = variances(m, f, rows)
    known = new - np.where(np.isnan(today), new, today)                                               # the part of the variance that the other places predict
    return middle[rows], u, np.sqrt(new[:, None] - KEPT ** 2 * known[:, None])


def unseen(m, start=None, pairs=True, only=None):
    """Fits that have not seen one city group, or two, and what each of them expects of the projects there. all: the fit with every group. pairs=False saves time with made-up heights; only: just the pairs with
    this group, enough for a project there."""
    f, group = m.fit(start=start), m.t.set.to_numpy()
    rows = {g: np.flatnonzero(m.places.is_project & (group == g)) for g in m.groups}

    def work(without):
        k = m.fit(without, start=f)
        return k, {g: says(m, k, rows[g]) for g in without}
    jobs = [(g,) for g in m.groups] + [j for j in combinations(m.groups, 2) if pairs and (only is None or only in j)]
    return SimpleNamespace(m=m, all=f, rows=rows, of=dict(zip(jobs, together(work, jobs))))


def leftovers(U, without, g):
    """How far the projects of a city group lie from what a fit expects of them, in units of the spread: one column for every share of u in KEPT."""
    middle, u, spread = U.of[without][1][g]
    return ((U.m.y[U.rows[g]] - middle)[:, None] - KEPT * u[:, None]) / spread


def expected(U, m=None):
    """What the equation expects of every project, by the fit that has not seen its city group. The lowest and the top tenth come from the projects in the other city groups, by fits that have seen neither
    them nor the city in question; every project counts the same. m: the places with other projects than those of the fits (the known ones beside the drawn ones)."""
    here = m or U.m
    rows = np.flatnonzero(here.places.is_project)
    q = SimpleNamespace(set=here.t.set.to_numpy()[rows], middle=np.zeros(len(rows)), term=np.zeros(len(rows)), u=np.zeros(len(rows)), spread=np.zeros((len(rows), len(KEPT))), tenths=np.zeros((len(rows), len(KEPT), 2)))
    for g in np.unique(q.set):
        i, pair = q.set == g, lambda h: tuple(sorted((g, h)))
        q.middle[i], q.u[i], q.spread[i] = says(here, U.of[g,][0], rows[i]) if m else U.of[g,][1][g]
        q.term[i] = here.X[rows[i]][:, OWN] @ U.of[g,][0].b[OWN]                                      # the part of the middle that stands for being a project
        z = np.concatenate([leftovers(U, pair(h) if pair(h) in U.of else (h,), h) for h in U.m.groups if h != g])
        q.tenths[i] = [quantile(v, np.ones(len(v)), ms.TENTHS) for v in z.T]
    return q


def range_of(q, kept=0.):
    """ln of the lowest tenth, the middle and the top tenth of every project, with this share of today's u."""
    k = int(np.flatnonzero(KEPT == kept)[0])
    middle = q.middle + kept * q.u
    return middle + q.tenths[:, k, 0] * q.spread[:, k], middle, middle + q.tenths[:, k, 1] * q.spread[:, k]


def simple_rule(y, around, group):
    """ln of the floors around, plus the average of ln(observed / around) over the projects in the other city groups."""
    gap = y - around
    return around + np.array([gap[group != g].mean() for g in group])


def miss(guess, y):
    """Typical miss, %: the median of |expected / observed - 1|."""
    return 100 * np.median(np.abs(np.exp(guess - y) - 1))


def chance(m, f, ring):
    """What a right equation gives for the same projects, from 1,000 sets of heights drawn from the fit: share below the middle, share in the range, and observed / middle per ring."""
    rows, lu, scale = m.places.is_project, splu(m.filter(f).tocsc()), f.sigma * m.scale(f)
    usual = np.sqrt(variances(m, f, np.flatnonzero(rows)))
    scale[~m.fitted & rows] = usual[~m.fitted[rows]]                                                  # a project without neighbours: all of u is its own
    rng, out = np.random.default_rng(SEED), []
    for _ in range(DRAWS):
        u = lu.solve(rng.normal(size=len(m.y)) * scale)
        u = (u - m.level(u))[rows]
        z = u / usual
        out.append([100 * (z < 0).mean(), 100 * (np.abs(z) < ms.NORMAL).mean(), *(np.exp(u[ring == r].mean()) for r in (1, 2, 3))])
    return np.percentile(out, [2.5, 50, 97.5], axis=0)


def judge(y, ends, rule, ring, luck):
    """The four figures, their limits, and whether each test passes."""
    low, middle, top = ends
    limits = [(min(a, x), max(z, w)) for (a, z), x, w in zip((MIDDLE, INSIDE), luck[0], luck[2])]     # the limits of the rule, or the range of chance where that is wider
    v = [100 * (y < middle).mean(), 100 * ((y >= low) & (y <= top)).mean()]
    rings = [np.exp((y - middle)[ring == r].mean()) for r in (1, 2, 3)]
    a, b = miss(middle, y), miss(rule, y)
    return SimpleNamespace(below=v[0], inside=v[1], rings=rings, miss=a, rule=b, limits=limits, passes=[limits[0][0] <= v[0] <= limits[0][1], limits[1][0] <= v[1] <= limits[1][1], all(RING[0] <= x <= RING[1] for x in rings), a < b])


# ---------------------------------------------------------------- heights made up from known values

TRUE = {"b": np.r_[-.25, .05, .25, 0, .15, .05, -.05, -.05, .02, .1, -.1, 0, .05, 0, .4, -.2, .1, .4], "lam": .7, "kappa": 1.2, "ratio": np.array([2., 1.6]), "sigma": .2}


def world(P, rng, differ=.5):
    """Heights that follow the equation. Every city group has its own effects (spread: half their size), its own l and its own spread of e, around the values in TRUE."""
    m = P.model(np.zeros(len(P.t)))
    e, y = rng.normal(size=len(P.t)) * m.scale(SimpleNamespace(ratio=TRUE["ratio"])), np.zeros(len(P.t))
    Z = np.column_stack([m.X, m.centres(TRUE["kappa"])])
    for g in m.groups:
        b, i = TRUE["b"] * (1 + differ * rng.normal(size=len(TRUE["b"]))), np.flatnonzero(P.t.set == g)
        f = SimpleNamespace(lam=ms.back(ms.logit(TRUE["lam"]) + .3 * rng.normal()))
        y[i] = Z[i] @ b + splu(m.filter(f)[i][:, i].tocsc()).solve(e[i] * TRUE["sigma"] * np.exp(.2 * rng.normal()))
    return y + pd.Series(rng.normal(.9, .3, len(m.cities)), index=m.cities)[m.city].to_numpy()


def effects(f):
    """In logs: what goes with a project 20 minutes from the centre without a station, with 20 minutes instead of 30, and with a station; the last two beyond what goes with them anywhere, and in all."""
    n, p = len(DRIVERS), f.b[2 * len(DRIVERS):][:3] * [1, CHANGE["minutes to main centre"][1], CHANGE["rail station"][1]]
    whole = (f.b[:n] + f.b[n:2 * n]) * [CHANGE[k][1] for k in DRIVERS]
    return np.r_[p, whole, whole[[MINUTES, STATION]] + p[1:], f.b[-1]]


NAMES = [*TERMS, *DRIVERS, "minutes to main centre, for a project", "rail station, for a project", CENTRE]


def made_up(worlds=20):
    """How a right equation does with 101 projects at these places. The floors around a project are those of the six ordinary places closest to it."""
    info, found = projects(DRAWN)
    P, rng, rows, ring, luck, truth = Places(found, projects(KNOWN)[1]), np.random.default_rng(SEED + 1), [], info.ring.to_numpy(), None, effects(SimpleNamespace(b=TRUE["b"]))
    ordinary = P.use & ~P.is_project
    near = [np.flatnonzero(ordinary & (P.t.city == p.city))[np.argsort(np.hypot(P.t.x - p.x, P.t.y - p.y)[ordinary & (P.t.city == p.city)].to_numpy())[:6]] for p in found]
    for w in range(int(worlds)):
        y = world(P, rng)
        U = unseen(P.model(y), SimpleNamespace(**TRUE), pairs=False)
        value, without = effects(U.all), [effects(f) for f, _ in U.of.values()]
        low, high = ranges(value, without)
        luck = chance(U.m, U.all, ring) if luck is None else luck
        q, own = expected(U), y[P.is_project]
        r = judge(own, range_of(q), simple_rule(own, np.log([np.exp(y[i]).mean() for i in near]), q.set), ring, luck)
        rows.append({"l": U.all.lam, "k": U.all.kappa, "spread, centres": U.all.ratio[0], "spread, projects": U.all.ratio[1], "below the middle": r.below, "inside": r.inside, **{f"ring {i + 1}": v for i, v in enumerate(r.rings)}, "miss": r.miss, "miss of the simple rule": r.rule, "miss with half of today's u": miss(range_of(q, .5)[1], own), "miss with all of today's u": miss(range_of(q, 1.)[1], own)}
                    | {f"test {i + 1}": float(v) for i, v in enumerate(r.passes)} | {f"{k}, found": v for k, v in zip(NAMES, value)} | {f"{k}, in range": float(a <= t <= z) for k, a, t, z in zip(NAMES, low, truth, high)})
        print(w + 1, {k: round(float(v), 2) for k, v in rows[-1].items() if "," not in k}, flush=True)
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "project_made_up.csv", index=False)
    print(pd.DataFrame({"true": truth, "found, average": [r[f"{k}, found"].mean() for k in NAMES], "spread": [r[f"{k}, found"].std() for k in NAMES], "true value in the 95% range, %": [100 * r[f"{k}, in range"].mean() for k in NAMES]}, index=NAMES).round(3).to_string())
    print(r[[c for c in r if ", found" not in c and ", in range" not in c]].describe(percentiles=[.05, .5, .95]).T[["mean", "5%", "50%", "95%"]].round(2).to_string())
    print("with today's u the equation misses by less than the simple rule in", int((r["miss with all of today's u"] < r["miss of the simple rule"]).sum()), "of", len(r))
    print("range of chance for the same projects (below the middle, inside, observed / middle by ring):", luck.round(2).tolist(), f"\nall four pass in {int(r[[f'test {i}' for i in (1, 2, 3, 4)]].all(axis=1).sum())} of {len(r)}")


# ---------------------------------------------------------------- the real heights

def heights():
    """Average floors inside every outline and in the 900 m around it, from the buildings whose middle lies there; and how much of the floor area is recorded rather than estimated."""
    rows = []
    for path, name in ((DRAWN, "drawn"), (KNOWN, "known")):
        _, found = projects(path)
        for p, h in zip(found, together(lambda i: measured(found[i]), list(range(len(found))))):
            rows.append({"list": name, "project": p.project, "city": p.city, "observed": h["project"][FLOORS], "around": h["around"][FLOORS], "buildings": h["project"]["buildings"], "recorded, %": 100 * h["project"]["recorded"], "recorded around, %": 100 * h["around"]["recorded"]})
    pd.DataFrame(rows).to_csv(HEIGHTS, index=False)
    print(len(rows), "projects measured ->", HEIGHTS.name)


def everything():
    """The projects of both lists with what is known of them, the places, and ln of the heights of all of them."""
    (a, drawn), (b, known) = projects(DRAWN), projects(KNOWN)
    P, both = Places(drawn, known), Places(drawn + known)
    info = pd.concat([a.assign(list="drawn"), b.assign(list="known")], ignore_index=True)
    found, seen = drawn + known, pd.read_csv(HEIGHTS)
    assert (seen["project"] == info["project"]).all() and (seen.city == info.city).all()
    minutes = np.exp([p.own[MINUTES] for p in found])
    limits = np.exp(P.t0.groupby("city")["minutes to main centre"].quantile([1 / 3, 2 / 3]).unstack())
    misses = pd.read_csv(ROOT / "docs/baseline_misses.csv")
    misses = set(zip(misses.city, misses.hexagon))
    info = info.assign(minutes=minutes, ring=1 + (minutes[:, None] > limits.loc[info.city].to_numpy()).sum(1), **{"rail station": [p.own[STATION] for p in found], "set": [p.set for p in found], "among the largest misses": [any((p.city, z) in misses for z in p.taken) for p in found]},
                       **{k: seen[k].to_numpy() for k in ("observed", "around", "buildings", "recorded, %")})
    assert (info.ring[:len(a)] == a.ring).all()
    y = P.t0[FLOORS].to_numpy(float)
    return info, P, both, np.r_[y, np.log(info.observed[:len(a)])], np.r_[y, np.log(info.observed)]


# ---------------------------------------------------------------- the coefficients

def fit():
    info, P, _, y, _ = everything()
    m, pct = P.model(y), lambda v: 100 * (np.exp(v) - 1)
    f = m.fit()
    fits = together(lambda g: m.fit([g], start=f), list(m.groups))
    whole = lambda f: np.r_[effects(f)[:-1], f.b[-1] * np.exp(-np.array(ms.AT_KM) / f.kappa)]
    low, high = ranges(whole(f), [whole(g) for g in fits])
    before = pd.read_csv(ms.COEFFICIENTS).query("outcome == @FLOORS and places == 'all cities'")
    before = before[before["where"].eq("both together") | before.term.isin([CENTRE, "l", "k", "ratio", "sigma"])].set_index(["term", "where"])
    said = {k: before.loc[(k, "both together")] for k in DRIVERS} | {(CENTRE, km): before.loc[(CENTRE, f"{km} km away")] for km in ms.AT_KM}
    what = [("a project", "20 minutes from the main centre, without a station"), ("a project, minutes", "20 minutes from the main centre instead of 30: beyond what goes with it anywhere"), ("a project, rail station", "a station at 400 m that reaches 40 others: beyond what goes with it anywhere"),
            *((k, CHANGE[k][0]) for k in DRIVERS), ("minutes, for a project", CHANGE[DRIVERS[MINUTES]][0]), ("rail station, for a project", CHANGE[DRIVERS[STATION]][0]), *((CENTRE, f"a main centre, {km} km away") for km in ms.AT_KM)]
    out = pd.DataFrame(what, columns=["term", "change"]).assign(effect=pct(whole(f)), low=pct(low), high=pct(high))
    old = [None] * 3 + [said[k] for k in DRIVERS] + [None] * 2 + [said[CENTRE, km] for km in ms.AT_KM]
    out = out.assign(**{f"task 7e, {k}": [np.nan if v is None else v[k] for v in old] for k in ("effect", "low", "high")})
    numbers = lambda f: np.array([ms.logit(f.lam), np.log(f.kappa), *np.log(f.ratio), np.log(f.sigma)])
    plain = lambda v: np.r_[ms.back(v[0]), np.exp(v[1:])]
    low, high = ranges(numbers(f), [numbers(g) for g in fits])
    names = [("l", "share of u that the neighbours have in common"), ("k", "km over which the effect of a centre falls to 37%"), ("ratio", "spread of e in places that hold a main centre over the spread elsewhere"), ("ratio, projects", "spread of e of projects over the spread elsewhere"), ("sigma", "spread of e")]
    old = [before.loc[(k, slice(None))].iloc[0] if k in before.index.get_level_values(0) else None for k, _ in names]
    more = pd.DataFrame(names, columns=["term", "change"]).assign(coefficient=plain(numbers(f)), low=plain(low), high=plain(high), **{f"task 7e, {k}": [np.nan if v is None else v[k] for v in old] for k in ("coefficient", "low", "high")})
    out = pd.concat([out, more], ignore_index=True)
    out.round(5).to_csv(COEFFICIENTS, index=False)
    print(f"{int(m.fitted.sum())} places in the fit, {int((m.fitted & P.is_project).sum())} of them projects, {len(m.groups)} city groups\n" + out.round(2).to_string(index=False))
    a = P.model(y, alike=True)
    g = a.fit(start=f)
    low, high = ranges(effects(g), [effects(v) for v in together(lambda k: a.fit([k], start=g), list(a.groups))])
    print("the same weight for every project:", ", ".join(f"{k} {pct(v):+.0f}% ({pct(x):+.0f} to {pct(z):+.0f})" for k, v, x, z in zip(NAMES[:3], effects(g), low, high)))


# ---------------------------------------------------------------- the four tests

def figures(y, ends, rule, ring):
    """What the tests look at, for some of the projects."""
    low, middle, top = ends
    gap = y - middle
    return {"projects": len(y), "below the middle, %": 100 * (gap < 0).mean(), "inside the range, %": 100 * ((y >= low) & (y <= top)).mean(), "above the top tenth": int((y > top).sum()), "below the lowest tenth": int((y < low).sum()), "observed / middle": np.exp(gap.mean()),
            **{f"ring {r}": np.exp(gap[ring == r].mean()) if (ring == r).any() else np.nan for r in (1, 2, 3)}, "plain average": np.exp(gap).mean(), "typical miss, %": miss(middle, y), "typical miss of the simple rule, %": miss(rule, y)}


def tests():
    info, P, both, y, y_all = everything()
    n, drawn = len(P.found), (info.list == "drawn").to_numpy()
    U, luck_ring = unseen(P.model(y)), info.ring[drawn].to_numpy()
    q, q_all = expected(U), expected(U, both.model(y_all))
    own, around = np.log(info.observed.to_numpy()), np.log(info.around.to_numpy())
    factor = np.array([(own - around)[drawn & (info.set != g)].mean() for g in info.set])
    rule = around + factor                                                                            # the factor always comes from the drawn projects in the other city groups
    ends = {k: [np.r_[a, b[n:]] for a, b in zip(range_of(q, k), range_of(q_all, k))] for k in KEPT}   # the drawn ones in the places of the fit, the known ones in those that hold both
    luck = chance(U.m, U.all, luck_ring)
    r = judge(own[drawn], [v[drawn] for v in ends[0.]], rule[drawn], luck_ring, luck)
    print(f"{n} projects drawn by the rule, average floors, u = 0")
    print(f"1 THE MIDDLE: {r.below:.1f}% are lower ({r.limits[0][0]:.1f} to {r.limits[0][1]:.1f}): {verdict(r.passes[0])}")
    print(f"2 THE RANGE: {r.inside:.1f}% between the lowest and the top tenth ({r.limits[1][0]:.0f} to {r.limits[1][1]:.0f}): {verdict(r.passes[1])}")
    print(f"3 THE RINGS: observed / middle {', '.join(f'{v:.2f}' for v in r.rings)} ({RING[0]} to {RING[1]} in each): {verdict(r.passes[2])}")
    print(f"4 THE SIMPLE RULE: typical miss {r.miss:.1f}%, of the simple rule {r.rule:.1f}% (must be higher): {verdict(r.passes[3])}")
    print("range of chance, 2.5%, middle, 97.5% (below the middle, inside, observed / middle by ring):", luck.round(2).tolist())

    alike = [np.r_[a, np.full(len(own) - n, np.nan)] for a in range_of(expected(unseen(P.model(y, alike=True), U.all)))]
    pick = lambda e, i: figures(own[i], [v[i] for v in e], rule[i], info.ring.to_numpy()[i])
    over = info["built over in 2000, %"].to_numpy(float)
    rows = {"all drawn": pick(ends[0.], drawn), "with half of today's u": pick(ends[.5], drawn), "with all of today's u": pick(ends[1.], drawn), "the same weight for every project": pick(alike, drawn), "on rebuilt land": pick(ends[0.], drawn & (over > 100 - REBUILT)), "on new land": pick(ends[0.], drawn & (over < REBUILT)),
            "in between": pick(ends[0.], drawn & (over >= REBUILT) & (over <= 100 - REBUILT)), "at least half recorded": pick(ends[0.], drawn & (info["recorded, %"] >= 50).to_numpy()), "none among the largest misses": pick(ends[0.], drawn & ~info["among the largest misses"].to_numpy()), "the 34 known projects": pick(ends[0.], ~drawn)}
    by, ratio = pd.DataFrame([pick(ends[0.], drawn & (info.set == g).to_numpy()) for g in U.m.groups]), ["observed / middle", "ring 1", "ring 2", "ring 3"]
    rows["average of the city groups"] = by.mean().to_dict() | np.exp(np.log(by[ratio]).mean()).to_dict() | {"projects": len(U.m.groups)}      # ratios on the log scale, as everywhere
    print("\n" + pd.DataFrame(rows).T.astype(float).round(2).to_string())
    low, middle, top = ends[0.]
    usual = middle - np.r_[q.term, q_all.term[n:]]
    for name, i in (("drawn", drawn), ("known", ~drawn)):
        gap, ring = (own - usual)[i], info.ring.to_numpy()[i]
        print(f"observed / an ordinary place with the same drivers (the middle without the term for a project), {name}: {np.exp(gap.mean()):.2f}, by ring", *(f"{np.exp(gap[ring == r].mean()):.2f}" for r in (1, 2, 3)), f"| taller: {(gap > 0).sum()} of {len(gap)}")
    out = info.assign(**{"lowest tenth": np.exp(low), "middle": np.exp(middle), "top tenth": np.exp(top), "an ordinary place": np.exp(usual), "inside": (own >= low) & (own <= top), "observed / middle": np.exp(own - middle), "simple rule": np.exp(rule), "with half of u": np.exp(ends[.5][1]), "with all of u": np.exp(ends[1.][1])})
    out = out.assign(**{"in English": out["in English"].fillna(out["project"])})
    out[["list", "project", "in English", "city", "ring", "hectares", "minutes", "rail station", "built over in 2000, %", "observed", "lowest tenth", "middle", "top tenth", "inside", "observed / middle", "an ordinary place", "around", "simple rule", "with half of u", "with all of u", "buildings", "recorded, %", "among the largest misses"]].round(3).to_csv(RESULTS, index=False)
    pd.DataFrame(rows).T.to_csv(OUT / "project_tests.csv")
    print(f"simple rule: {np.exp((own - around)[drawn].mean()):.2f} times the floors around, from {np.exp(factor.min()):.2f} to {np.exp(factor.max()):.2f} with one city group left out | stand taller than the middle in {(pd.Series((own - middle)[drawn]).groupby(info.city[drawn].to_numpy()).mean() > 0).sum()} of {info.city[drawn].nunique()} cities")


# ---------------------------------------------------------------- one site, before and after

SITE = "cairo", (30.0676, 31.3722)                                                                    # the site that checks/spatial_model.py chose by its rule


def example():
    """The site of the last task once more, now as a finished project that takes the place of the whole site: as it is, with a station in its middle that reaches as many others as the median open station of the
    city, with a new main centre there, and with both. The other places keep today's drivers, because their heights are those of today."""
    info, P, both, y, _ = everything()
    (city, at), n = SITE, len(P.found)
    code, site = SET_OF[city], h3.latlng_to_cell(*at, 8)
    U, known = unseen(P.model(y), only=code), both.found[n:]
    f, t, c, h = U.of[code,][0], P.t0, main_centres(), pd.read_parquet(HEXAGONS)
    x0, y0 = t.loc[t.hexagon == site, ["x", "y"]].iloc[0]
    reach = pd.read_parquet(DATA / f"out_{code}/stations_network.parquet").query("open").reach.median()
    station = h.assign(**{"rail station": np.where(h.city == city, np.maximum(h["rail station"], ms.nearness(1.3 * np.hypot(h.x - x0, h.y - y0)) * np.log1p(reach)), h["rail station"])})
    centre = pd.concat([c, c[c.city == city].head(1).assign(x=x0, y=y0)])
    plan = pd.Series({"project": "the site", "city": city, "geometry": shapely.Polygon([(o, a) for a, o in h3.cell_to_boundary(site)])})
    floors, rows = measured(outline(plan, c, h, code)), []
    drawn = np.log(info.observed / info.around)[(info.list == "drawn") & (info.set != code)].mean()
    print(f"{city}, site {site}: {floors['project'][FLOORS]:.1f} floors today, {floors['around'][FLOORS]:.1f} in the 900 m around | the simple rule: {floors['around'][FLOORS] * np.exp(drawn):.1f} | the new station reaches {reach:.0f} others")
    for name, centres, hexagons in (("as it is", c, h), ("new station", c, station), ("new centre", centre, h), ("both", centre, station)):
        p = outline(plan, centres, hexagons, code)
        q = expected(U, Places(P.found + [p], known).model(np.r_[y, np.log(floors["project"][FLOORS])]))
        term = p.own[[MINUTES, STATION]] - [np.log(20), 0]
        for kept in KEPT:
            low, middle, top = (np.exp(v[-1]) for v in range_of(q, kept))
            rows.append({"change": name, "u kept": kept, "lowest tenth": low, "middle": middle, "top tenth": top, "of it, a project, %": 100 * (np.exp(f.b[OWN] @ np.r_[1, term]) - 1)})
    r = pd.DataFrame(rows).assign(**{"observed today": floors["project"][FLOORS], "around it today": floors["around"][FLOORS], "simple rule": floors["around"][FLOORS] * np.exp(drawn)})
    r.to_csv(OUT / "project_example.csv", index=False)
    print(r.pivot_table(index="change", columns="u kept", values=["lowest tenth", "middle", "top tenth", "of it, a project, %"], sort=False).round(2).to_string())
    away = np.hypot(t.x - x0, t.y - y0).to_numpy() / 1000
    dx = (station["rail station"] - h["rail station"]) * h.usable_m2
    dx = t.hexagon.map(dx.groupby(h.r8).sum() / h.usable_m2.groupby(h.r8).sum()).to_numpy() * (t.city == city)
    around = {"new station": f.b[STATION] * dx + f.b[len(DRIVERS) + STATION] * (ms.rows_to_one(links(t)) @ dx), "new centre": f.b[-1] * np.exp(-away / f.kappa)}
    band = pd.cut(np.where(t.city == city, away, np.nan), BANDS_KM[1:], right=False, labels=["next to it", "1.2 to 2 km", "2 to 3 km", "3 to 5 km"])
    far = 100 * (np.exp(pd.DataFrame(around).assign(both=lambda d: d.sum(axis=1)).groupby(band, observed=True).mean()) - 1)
    far.to_csv(OUT / "project_example_around.csv")
    print("change around it, %\n" + far.round(1).to_string())


if __name__ == "__main__":
    for part in sys.argv[1:]:
        name, _, given = part.partition("=")
        {"made_up": made_up, "heights": heights, "fit": fit, "tests": tests, "example": example}[name](*filter(None, given.split(",")))
