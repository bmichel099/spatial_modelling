"""The spatial height model: a spatial Durbin error model on places of about 70 ha. It stands beside the height model (model_height.py), which stays as it is.

    ln h = level of the city + b X + t W X + d x sum over the main centres of exp(-distance / k) + u,        u = l W u + e

h          average floors (the main outcome) or tall floors
X          the seven drivers of model_height.py, averaged over the place by usable land; the minutes are those to the largest main centre
W          places that share a border, every row adding up to one. W X holds the drivers of the neighbours, never their heights
centres    main_centres.csv: the published prime locations, and the present centre in six cities; straight-line km from the middle of a place
u          the local component: what a place shares with its neighbours beyond their drivers
e          two spreads: one for places that hold a main centre, one for all others
Estimated  by maximum likelihood with the exact determinant (Ord 1975); every city group has the same weight; k is one of the parameters
Ranges     one city group left out at a time (CV3, t with G-1), as in model_height.py

Two predictions from the same equation
  today            the drivers, and u as the leftovers of all other places of the city predict it (best linear prediction)
  after a project  new drivers for the place and its neighbours, a new centre if there is one, and u = 0; also with half of today's u
Rules and tests were written before anything was fitted: docs/spatial_model.md. Tests and checks: checks/spatial_model.py

Run:  python3 model_spatial.py places      opens the data of all cities (a minute)     -> data/out/spatial_places.parquet
      python3 model_spatial.py fit         both outcomes with their ranges (a minute)  -> spatial_coefficients.csv
"""
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from types import SimpleNamespace

import h3
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize
from scipy.sparse.linalg import splu
from scipy.stats import t as student
from threadpoolctl import threadpool_limits

from config import OUT, ROOT, SETS

TABLE, HEXAGONS, COEFFICIENTS = OUT / "spatial_places.parquet", OUT / "spatial_hexagons.parquet", ROOT / "pipeline/spatial_coefficients.csv"
DRIVERS = ["minutes to main centre", "rail station", "tram stop", "street junctions", "water", "park", "slope"]
FLOORS, TALL = OUTCOMES = "average floors", "tall floors"
EIGHT = ["amsterdam", "london", "new_york", "prague", "rome", "seoul", "singapore", "houston"]         # mostly recorded floors, as in model_height.py
CENTRE, BESIDE = "main centres", ", neighbours"
ERROR, LAG, NONE = "spatial error", "neighbours' heights", "no spatial error"                          # the model, and the two forms it is compared with
KM, TRIES = (.2, 20.), (.7, 2., 6.)                                                                   # k is looked for between these limits, starting from three values
KEPT, TENTHS, NORMAL = np.array([0., .5, 1.]), (.1, .9), 1.2815515655                                 # share of today's u that stays: a new place, half of it, today. The lowest and the top tenth; in a normal distribution they start 1.28 spreads from the middle
nearness = lambda m: np.exp(-m / 1000)
CHANGE = {"minutes to main centre": ("20 minutes from the main centre instead of 30", np.log(20 / 30)), "rail station": ("a station at 400 m that reaches 40 others, none before", (nearness(400) - nearness(5000)) * np.log(41)),
          "tram stop": ("a stop at 400 m, none before", nearness(400) - nearness(5000)), "street junctions": ("50% more junctions", np.log(1.5)), "water": ("water at 400 m instead of 2 km", nearness(400) - nearness(2000)),
          "park": ("a park at 400 m instead of 2 km", nearness(400) - nearness(2000)), "slope": ("a slope of 10% instead of 2%", np.log(11 / 3))}      # the same as in height_coefficients.csv
logit, back = lambda v: np.log(v / (1 - v)), lambda v: 1 / (1 + np.exp(-v))


# ---------------------------------------------------------------- places, neighbours, centres

def measure():
    """One row per place of about 70 ha with at least five built hexagons: position, drivers and observed heights (in logs)."""
    import model_height as mh
    from base import b, city
    t, o, _, _ = mh.places("70 ha", *np.ones((3, len(b))))
    key, land = [city, b.r8.to_numpy()], b.usable_m2
    own = mh.LARGEST[DRIVERS].mul(land, axis=0).groupby(key).sum().div(land.groupby(key).sum(), axis=0)
    more = b[["x", "y"]].groupby(key).mean().assign(usable=land.groupby(key).sum(), foot=b.foot.groupby(key).sum())
    at = pd.MultiIndex.from_frame(t[["city", "hexagon"]])
    t = pd.concat([t, own.join(more).loc[at].reset_index(drop=True), np.log(o[[FLOORS, TALL]])], axis=1)
    assert t.notna().all().all() and list(OUTCOMES) == [mh.FLOORS, mh.TALL] and DRIVERS == mh.DRIVERS and EIGHT == mh.RECORDED and all(np.isclose(CHANGE[k][1], mh.CHANGE[k][1]) for k in DRIVERS)
    t.sort_values(["city", "hexagon"], ignore_index=True).to_parquet(TABLE, index=False)
    b[["r9", "r8", "x", "y", "usable_m2"]].assign(city=city, **mh.LARGEST[DRIVERS]).to_parquet(HEXAGONS, index=False)      # the drivers of every built hexagon of about 10 ha, for sites with an outline of their own
    print(len(t), "places in", t.city.nunique(), "cities")


def main_centres():
    """The main centres in use, in the coordinates of their city; the first of each city is the largest."""
    from pyproj import Transformer
    c = pd.read_csv(ROOT / "pipeline/main_centres.csv")
    c = c[c.used].sort_values(["lies_in", "rank"], ignore_index=True)
    code = {k: v["crs"] for v in SETS.values() for k in v["cities"]}
    xy = np.array([Transformer.from_crs(4326, code[k], always_xy=True).transform(lon, lat) for k, lon, lat in zip(c.lies_in, c.lon, c.lat)])
    size = c.share_of_jobs / c.groupby("lies_in").share_of_jobs.transform("max")
    return pd.DataFrame({"city": c.lies_in, "id": c.id, "x": xy[:, 0], "y": xy[:, 1], "size": size.fillna(1.), "cell": [h3.latlng_to_cell(a, o, 8) for o, a in zip(c.lon, c.lat)]})


def distances(t, c):
    """Straight-line km from every place (row) to every centre of its city (columns, the largest first); infinite where a city has fewer centres."""
    n = c.groupby("city").cumcount().to_numpy()
    d, at, x, y = np.full((len(t), n.max() + 1), np.inf), t.groupby("city").indices, t.x.to_numpy(), t.y.to_numpy()
    for k, a, o, j in zip(c.city, c.x, c.y, n):
        d[at[k], j] = np.hypot(x[at[k]] - a, y[at[k]] - o) / 1000
    return d


def holding(t, c):
    """Places in which a main centre stands."""
    cells = set(zip(c.city, c.cell))
    return np.array([k in cells for k in zip(t.city, t.hexagon)])


def links(t, rings=1, near=False):
    """Which places of a city are neighbours: those up to this many rings of hexagons away, all alike or (near) the closer the more."""
    row = {k: i for i, k in enumerate(zip(t.city, t.hexagon))}
    i, j, v = zip(*((a, row[k, z], 1 / r if near else 1.) for (k, x), a in row.items() for r in range(1, rings + 1) for z in h3.grid_ring(x, r) if (k, z) in row))
    return sparse.csr_matrix((v, (i, j)), shape=(len(t), len(t)))


def rows_to_one(A):
    s = np.asarray(A.sum(1)).ravel()
    return (sparse.diags(np.divide(1, s, out=np.zeros(len(s)), where=s > 0)) @ A).tocsr()


# ---------------------------------------------------------------- the equation and its estimation

class Spatial:
    """The equation for one outcome. All sums that the likelihood needs are kept by city, so leaving out a city costs nothing.

    t, y     the places, and ln of the outcome
    d        km to the centres (distances), holds: places that hold a main centre
    A        which places are neighbours (links); use: places whose height may be used. All others keep their drivers, but their height does not exist for the model
    terms    the centre terms: name -> weight of every centre. One term with weight one is the model
    more     further columns beside the drivers, not shared with the neighbours
    form     ERROR is the model; NONE leaves out the spatial error; LAG has the heights of the neighbours instead of it
    eigen    a dictionary that keeps the eigenvalues of the links between calls with the same places
    kind     every kind of place has its own spread of e: 0 ordinary, 1 holds a main centre. checks/project_model.py adds 2, finished projects"""

    def __init__(self, t, y, d, holds, A=None, use=None, terms=None, more=None, form=ERROR, eigen=None, kind=None):
        self.t, self.form, self.d, self.y, self.holds = t, form, d, np.asarray(y, float), np.asarray(holds, bool)
        self.kind = self.holds.astype(int) if kind is None else np.asarray(kind)
        self.kinds = max(1, self.kind.max()) + 1
        self.city, self.at = t.city.to_numpy(), {k: np.sort(i) for k, i in t.groupby("city").indices.items()}
        self.terms = {CENTRE: 1.} if terms is None else terms
        A = links(t) if A is None else A
        self.X, names = self.columns(A, more)
        self.names = [*names, *self.terms]
        self.use = np.ones(len(t), bool) if use is None else np.asarray(use, bool)
        self.A = (sparse.diags(self.use * 1.) @ A @ sparse.diags(self.use * 1.)).tocsr()
        self.W = rows_to_one(self.A)
        self.fitted = self.use & (np.asarray(self.A.sum(1)).ravel() > 0)                              # a place without neighbours says nothing about l, and would weigh far too much on the level
        self.cities, self.set = list(self.at), t.groupby("city").set.first().loc[list(self.at)].to_numpy()
        self.groups = np.unique(self.set)
        self.logdet = self.determinant(eigen)
        self.sums()

    def columns(self, A, more):
        """The drivers of every place and of its neighbours, both as differences from the average of the city, and any further columns; with their names."""
        t, more = self.t, pd.DataFrame(index=self.t.index) if more is None else more
        centred = lambda v: (v - v.groupby(self.city).transform("mean")).to_numpy(float)
        self.mean = t[DRIVERS].groupby(self.city).mean()
        X = centred(t[DRIVERS])                                                                       # so that a place without neighbours counts as one with average neighbours
        return np.column_stack([X, rows_to_one(A) @ X, centred(more)]), [*DRIVERS, *(k + BESIDE for k in DRIVERS), *more]

    def determinant(self, eigen):
        """ln|I - l W| of every city from the eigenvalues of its links (Ord 1975): a smooth curve through 200 values of l."""
        grid, out = 1 - np.geomspace(1, 2e-4, 200), []
        for k, i in self.at.items():
            i = i[self.fitted[i]]
            if eigen is not None and k in eigen and len(eigen[k]) == len(i):
                e = eigen[k]
            else:
                B = self.A[i][:, i].toarray()
                r = 1 / np.sqrt(B.sum(1))
                e = np.linalg.eigvalsh(r[:, None] * B * r[None])                                      # the same eigenvalues as those of W
                if eigen is not None:
                    eigen[k] = e
            out.append(np.log1p(-grid[:, None] * e[None]).sum(1))
        return CubicSpline(grid, np.array(out).T)

    def sums(self):
        """Products of all columns, with and without W, by city and by kind of place. The centre terms are filled in for a given k."""
        q = len(self.terms)
        self.Z = np.column_stack([self.X, np.zeros((len(self.y), q)), self.y])
        self.WZ = self.W @ self.Z
        self.own = np.arange(self.X.shape[1], self.X.shape[1] + q)
        p, C, K = self.Z.shape[1], len(self.cities), self.kinds
        self.parts = [(c, m, j, self.Z[j], self.WZ[j]) for c, i in enumerate(self.at.values()) for m in range(K) if len(j := i[self.fitted[i] & (self.kind[i] == m)])]
        self.P, self.s, self.n = np.zeros((C, K, 3, p, p)), np.zeros((C, K, 2, p)), np.zeros((C, K))
        for c, m, i, a, w in self.parts:
            self.P[c, m], self.s[c, m], self.n[c, m] = (a.T @ a, a.T @ w, w.T @ w), (a.sum(0), w.sum(0)), len(i)
        self.size = pd.Series(self.n.sum(1)).groupby(self.set).transform("sum").to_numpy()
        return self

    def centres(self, kappa):
        near = np.exp(-self.d / kappa)
        return np.column_stack([(near * w).sum(1) for w in self.terms.values()])

    def products(self, kappa):
        P, s, j = self.P.copy(), self.s.copy(), self.own
        v = self.centres(kappa)
        w = self.W @ v
        for c, m, i, a, wa in self.parts:
            x, y = v[i], w[i]
            aa, aw, wa_x, ww = a.T @ x, a.T @ y, wa.T @ x, wa.T @ y
            aa[j], aw[j], wa_x[j], ww[j] = x.T @ x, x.T @ y, y.T @ x, y.T @ y
            Q = P[c, m]
            Q[0][:, j], Q[0][j], Q[1][:, j], Q[1][j], Q[2][:, j], Q[2][j] = aa, aa.T, aw, wa_x.T, ww, ww.T
            s[c, m, 0, j], s[c, m, 1, j] = x.sum(0), y.sum(0)
        return P, s

    def weight(self, keep):
        """Every city group counts the same: each of its places by one over their number."""
        return keep / self.size

    def equations(self, P, s, lam, ratio):
        """The normal equations of every city (last row and column: the outcome), its own level taken out. ratio: spread of e at centres over the spread elsewhere; with more kinds of places, one figure for each."""
        L = np.full(P.shape[-1], lam if self.form == ERROR else 0.)
        L[-1] = lam
        h = np.array([1., *(r ** -2. for r in np.atleast_1d(ratio))])
        S = P[:, :, 0] - P[:, :, 1] * L - np.swapaxes(P[:, :, 1], -1, -2) * L[:, None] + P[:, :, 2] * L * L[:, None]
        r = s[:, :, 0] - s[:, :, 1] * L
        S, r, n = (S * h[None, :, None, None]).sum(1), (r * h[None, :, None]).sum(1), self.n @ h
        return S - r[:, :, None] * r[:, None, :] / np.maximum(n, 1)[:, None, None]

    @staticmethod
    def solve(S):
        some = np.diag(S)[:-1] > 1e-9
        b = np.zeros(len(S) - 1)
        b[some] = np.linalg.solve(S[:-1, :-1][np.ix_(some, some)], S[:-1, -1][some])
        return b, S[-1, -1] - b @ S[:-1, -1]

    def value(self, lam, kappa, ratio, keep):
        """The likelihood at these three values, with the best coefficients and spread for them."""
        w = self.weight(keep)
        b, rest = self.solve((w[:, None, None] * self.equations(*self.products(kappa), lam, ratio)).sum(0))
        G = len(np.unique(self.set[keep]))
        return w @ self.logdet(lam) - G / 2 * np.log(rest / G) - sum(w @ n * np.log(r) for n, r in zip(self.n.T[1:], np.atleast_1d(ratio))), b, np.sqrt(rest / G)

    def fit(self, without=(), start=None, tries=None):
        """Maximum likelihood without some city groups. start: a fit to begin from. tries: values of k to begin from, else that of the start, or three if there is none."""
        keep = ~np.isin(self.set, without)
        K = self.kinds
        unpack = lambda x: (0. if self.form == NONE else back(x[0]), np.exp(x[1]), np.exp(x[2]) if K == 2 else np.exp(x[2:]))
        limits = [(0., 0.) if self.form == NONE else (-4., 8.), tuple(np.log(KM)), *[(-2., 2.)] * (K - 1)]
        lam, ratio = (start.lam, start.ratio) if start else (.8, np.ones(K - 1))
        begin = [[logit(lam) if lam and self.form != NONE else 0., np.log(k), *np.log(np.atleast_1d(ratio))] for k in tries or ((start.kappa,) if start else TRIES)]
        best = min((minimize(lambda x: -self.value(*unpack(x), keep)[0], x, method="L-BFGS-B", bounds=limits, options={"ftol": 1e-13, "gtol": 1e-7}) for x in begin), key=lambda r: r.fun)
        lam, kappa, ratio = unpack(best.x)
        value, b, sigma = self.value(lam, kappa, ratio, keep)
        return SimpleNamespace(b=b, lam=lam, kappa=kappa, ratio=ratio, sigma=sigma, value=value, without=tuple(without))

    def by_city(self, f):
        """The coefficients of every city group on its own, with l, k and the two spreads of the fit."""
        S = self.equations(*self.products(f.kappa), f.lam, f.ratio)
        return pd.DataFrame({g: self.solve(S[self.set == g].sum(0))[0] for g in self.groups}, index=self.names)

    # ------------------------------------------------------------ what a fit says about places

    def drivers(self, f):
        """What the drivers and centres of every place add up to, without the level of the city. With the heights of the neighbours in the equation, this includes what comes back from them."""
        v = np.column_stack([self.X, self.centres(f.kappa)]) @ f.b
        return splu(self.filter(f).tocsc()).solve(v) if self.form == LAG else v

    def filter(self, f):
        """I - l W: turns u into e."""
        return sparse.identity(len(self.y), format="csr") - f.lam * self.W

    def scale(self, f):
        """The spread of e of every place, in units of that of an ordinary one."""
        return np.r_[1., f.ratio][self.kind]

    def level(self, v, use=None):
        """The average of v in the city of every place, over the places whose height may be used (use: fewer still)."""
        use = self.use if use is None else self.use & use
        return pd.Series(np.where(use, v, np.nan)).groupby(self.city).transform("mean").to_numpy()

    def precision(self, f):
        """The inverse of the covariance of u, in units of sigma^2: (I - l W)' V^-1 (I - l W)."""
        B = self.filter(f)
        return (B.T @ sparse.diags(self.scale(f) ** -2.) @ B).tocsr()

    def local(self, f, u):
        """u of every place as the u of all other places of its city predict it, and the variance of what that misses. A place without neighbours gets zero and nan."""
        Q = self.precision(f)
        q = Q.diagonal()
        return np.where(self.fitted, u - (Q @ np.where(self.fitted, u, 0.)) / q, 0.), np.where(self.fitted, f.sigma ** 2 / q, np.nan)


def spreads(model, lams):
    """The variance of u of a place whose u is not known, in units of sigma^2: for each l, the part that comes from every kind of place.
    A place outside the fit gets the average of its city."""
    out = np.zeros((len(model.y), len(lams), model.kinds))
    for i in model.at.values():
        j = i[model.fitted[i]]
        W, kind = model.W[j][:, j].toarray(), model.kind[j]
        for n, lam in enumerate(lams):
            M = np.linalg.inv(np.eye(len(j)) - lam * W) ** 2
            out[j, n] = np.column_stack([M[:, kind == k].sum(1) for k in range(model.kinds)])
        out[np.setdiff1d(i, j)] = out[j].mean(0)
    return out


# ---------------------------------------------------------------- what the equation says about cities it has not seen

def together(work, jobs):
    """Independent jobs on four cores. They share what is in memory."""
    global WORK
    WORK = work
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool:
        return list(pool.map(run_one, jobs, chunksize=max(1, len(jobs) // 40)))


def run_one(job):
    with threadpool_limits(1):                                                                        # four processes with one thread each; with more they get in each other's way
        return WORK(job)


def quantile(v, weight, share):
    order = np.argsort(v)
    w = np.cumsum(weight[order])
    return np.interp(share, (w - weight[order] / 2) / w[-1], v[order])


class Unseen:
    """Both predictions for every place, always from fits that have not seen its city group.

    middle   ln of the expected height if u is zero: level of the city + drivers + centres
    u        today's local component, as the leftovers of all other places of the city predict it
    spread   how far a place lies from its prediction (standard deviation in logs), one column for every share of u in KEPT
    tenths   by group: the leftovers, in units of the spread, that one in ten places of the other groups stay below and exceed. Both the fits and the spreads behind them have seen neither group
    fits     by group left out; all: the fit with every group"""

    def __init__(self, model, tenths=True):
        m = self.m = model
        self.all = m.fit()
        self.lam = back(logit(self.all.lam) + np.linspace(-1, 1, 9)) if self.all.lam else np.zeros(1)
        self.var = np.concatenate(together(lambda v: spreads(m, [v]), list(self.lam)), 1)
        jobs = [(g,) for g in m.groups] + (list(combinations(m.groups, 2)) if tenths else [])
        seen = dict(zip(jobs, together(self.leftovers, jobs)))
        self.fits = {g: seen[g,][0] for g in m.groups}
        self.middle, self.u, self.spread = np.zeros(len(m.y)), np.zeros(len(m.y)), np.zeros((len(m.y), len(KEPT)))
        self.group = m.set[np.unique(m.city, return_inverse=True)[1]]
        for g, f in self.fits.items():
            i = self.group == g
            self.middle[i], self.u[i], self.spread[i] = (v[i] for v in self.says(f))
        self.tenths, self.others = {}, {}                                                             # others: the leftovers behind the tenths, and their weights
        for g in m.groups if tenths else ():
            others = [seen[tuple(sorted((g, h)))][1][h] for h in m.groups if h != g]
            weight = np.concatenate([np.full(len(z), 1 / len(z)) for z in others])
            self.others[g] = np.concatenate(others), weight / weight.sum()
            self.tenths[g] = np.array([quantile(z, weight, TENTHS) for z in self.others[g][0].T])

    def new(self, f):
        """The variance of u of a place about which nothing is known but its position."""
        v = CubicSpline(logit(self.lam), self.var, axis=1)(logit(f.lam)) if len(self.lam) > 1 else self.var[:, 0]
        assert len(self.lam) == 1 or self.lam[0] <= f.lam <= self.lam[-1]
        return f.sigma ** 2 * (v @ np.r_[1., f.ratio] ** 2)

    def says(self, f):
        m = self.m
        v = m.drivers(f)
        middle = v + m.level(m.y - v)
        u, today = m.local(f, m.y - middle)
        new = self.new(f)
        known = new - np.where(np.isnan(today), new, today)                                           # the part of the variance that the other places predict
        return middle, u, np.sqrt(new[:, None] - KEPT ** 2 * known[:, None])

    def leftovers(self, without):
        """A fit without these groups, and how far their places lie from its predictions, in units of the spread."""
        f = self.m.fit(without, start=self.all)
        middle, u, spread = self.says(f)
        z = ((self.m.y - middle)[:, None] - KEPT * u[:, None]) / spread
        group = self.m.set[np.unique(self.m.city, return_inverse=True)[1]]
        return f, {g: z[(group == g) & self.m.use] for g in without}

    def expected_middle(self, kept):
        return self.middle + kept * self.u

    def expected(self, kept=0.):
        """ln of the lowest tenth, the middle and the top tenth of every place, with this share of today's u."""
        k, middle = int(np.flatnonzero(KEPT == kept)[0]), self.expected_middle(kept)
        ends = np.array([self.tenths[g][k] for g in self.group]) if self.tenths else np.array([[-NORMAL, NORMAL]])
        return middle + ends[:, 0] * self.spread[:, k], middle, middle + ends[:, 1] * self.spread[:, k]


def variance(model, f, a):
    """The variance of u for the average of several places (a: their weights) about which nothing is known but their position."""
    x = splu(model.filter(f).T.tocsc()).solve(np.asarray(a, float))
    return f.sigma ** 2 * (model.scale(f) ** 2 * x ** 2).sum()


# ---------------------------------------------------------------- coefficients and their ranges

def ranges(value, without):
    """95% range from leaving out one city group at a time (CV3, t with G-1)."""
    without, G = np.asarray(without), len(without)
    half = student.ppf(.975, G - 1) * np.sqrt((G - 1) / G * ((without - value) ** 2).sum(0))
    return value - half, value + half


AT_KM = [0, 1, 2, 5, 10]                                                                              # distances at which the effect of a centre is shown


def effects(b, kappa):
    """In logs: what goes with the usual change of a driver in the place itself, in all its neighbours, and in both; then with a main centre at the distances AT_KM."""
    n = len(DRIVERS)
    own, beside = (b[a:a + n] * [CHANGE[k][1] for k in DRIVERS] for a in (0, n))
    return np.r_[own, beside, own + beside, b[2 * n] * np.exp(-np.array(AT_KM) / kappa)]


def estimate():
    """Both outcomes with their ranges, for all cities and for the eight with mostly recorded floors."""
    table, c, out = pd.read_parquet(TABLE), main_centres(), []
    for places, rows in (("all cities", slice(None)), ("the eight cities with mostly recorded floors", table.city.isin(EIGHT))):
        t = table[rows].reset_index(drop=True)
        d, holds, A, eigen = distances(t, c[c.city.isin(t.city)]), holding(t, c), links(t), {}
        for outcome in OUTCOMES:
            m = Spatial(t, t[outcome], d, holds, A, eigen=eigen)
            f = m.fit()
            fits = together(lambda g: m.fit([g], start=f), list(m.groups))
            alone = m.by_city(f)
            alone = np.array([np.where(np.abs(e) > 1e-12, np.sign(e), np.nan) for e in (effects(alone[g].to_numpy(), f.kappa) for g in m.groups)])      # nan: a city group without this driver
            value, without = effects(f.b, f.kappa), np.array([effects(g.b, g.kappa) for g in fits])
            low, high = ranges(value, without)
            pct = lambda v: 100 * (np.exp(v) - 1)
            what = [(k, part, CHANGE[k][0]) for part in ("the place itself", "its neighbours", "both together") for k in DRIVERS] + [(CENTRE, f"{km} km away", "a main centre, none before") for km in AT_KM]
            out.append(pd.DataFrame(what, columns=["term", "where", "change"]).assign(places=places, outcome=outcome, coefficient=np.r_[f.b[:14], f.b[:7] + f.b[7:14], [f.b[14]] * len(AT_KM)], effect=pct(value), low=pct(low), high=pct(high),
                                                                                       agree=np.nansum(alone == np.sign(value), axis=0), city_groups=np.isfinite(alone).sum(0)))
            numbers = lambda f: np.array([logit(f.lam), np.log(f.kappa), np.log(f.ratio), np.log(f.sigma)])                                        # their ranges are measured on these scales, and shown as plain numbers
            low, high = ranges(numbers(f), np.array([numbers(g) for g in fits]))
            plain = lambda v: np.r_[back(v[0]), np.exp(v[1:])]
            out.append(pd.DataFrame({"term": ["l", "k", "ratio", "sigma"], "where": ["share of u that the neighbours have in common", "km over which the effect of a centre falls to 37%", "spread of e in places that hold a main centre over the spread elsewhere", "spread of e"],
                                     "places": places, "outcome": outcome, "coefficient": plain(numbers(f)), "low": plain(low), "high": plain(high)}))
            print(f"\n{outcome}, {places}: {m.fitted.sum()} places, {len(m.groups)} city groups\n" + pd.concat(out[-2:])[["term", "where", "coefficient", "effect", "low", "high", "agree", "city_groups"]].round(3).to_string(index=False), flush=True)
    pd.concat(out)[["outcome", "places", "term", "where", "change", "coefficient", "effect", "low", "high", "agree", "city_groups"]].round(5).to_csv(COEFFICIENTS, index=False)


if __name__ == "__main__":
    {"places": measure, "fit": estimate}[sys.argv[1]]()
