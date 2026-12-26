"""What does an improved height model have to beat? The model (../model_height.py) against copying the neighbours and other simple rules, on sites
of about 70 ha that are treated as empty. The rules, the sets of sites and the reading were written first: docs/baseline.md, sections 1 to 6; the results are in sections 8 to 16.
The height of the neighbours is a rule to compare with. It is never an input of the model, and nothing in the model changes here.

trees    the flexible method: boosted trees with the inputs of the model, without the city group they predict (5 minutes; "trees 0", "trees 1"
         and "trees 2" do one outcome each and can run side by side)                              -> data/out/baseline_trees_<outcome>.npy
rules    every rule on every set of sites                                                         -> data/out/baseline_scores.csv, _cities.csv, _gain.csv
         and every site with what is observed and expected                                        -> data/out/baseline_sites.parquet
sizes    the model for places of 9 ha, 70 ha and 5 km2                                            -> data/out/baseline_sizes.csv
errors   recorded against estimated floors on the same buildings, in the eight cities             -> data/out/baseline_errors.csv, _recorded_only.csv
misses   the largest misses of every city, with the same clues for every site                     -> data/out/baseline_misses.csv
         (docs/baseline_misses.csv adds a likely reason to them, by hand)
beyond   looked at after the results: the surroundings without the blocks that touch the site     -> data/out/baseline_beyond.csv

Run from pipeline/:  python3 checks/baseline.py trees;  then rules;  then sizes, errors, misses and beyond in any order (up to three minutes each, except trees)
The page and the picture are made by baseline_page.py.
"""
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import t as student

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import height_validation as hv
import model_height as mh
from base import OUT, SITES, b, city, r2
from config import DATA, ON_THE_MAP
from height_validation import ALONE, AREA, AVERAGE, ITSELF, MODEL, SHOWN, WIDER, Rule
from model_height import COVER, DRIVERS, FLOORS, NAMES, OUTCOMES, RECORDED, SET_OF, TALL, Y, design, sets, solve, sums
from model_table import cells
from tree_model import TREES

NEXT, AROUND, SIMILAR, PLUS, FLEXIBLE = "next blocks", "surroundings", "similar places", "model plus surroundings", "flexible method"
RULES = [AVERAGE, ALONE, NEXT, AROUND, SIMILAR, MODEL, PLUS, FLEXIBLE]
PLAIN = [f"{k}, followed fully" for k in (NEXT, AROUND, SIMILAR)]                                      # plain copying: shown beside the rules, decides nothing
ALIKE, APART_M, FEWEST, FEW, HALF, SHARE, POINTS = 20, 2000, 20, .25, .5, .75, 1.                     # similar places; sites for a city group to count; built neighbours; the two conditions
EVERY, EIGHT, NEW, LONELY, HALF_BUILT, DIFFER, HIGHER, LOWER = "all sites", "eight cities with recorded floors", "new neighbourhoods", "few built neighbours", "less than half built around", \
    "should differ from their surroundings", "should stand above", "should stand below"
SHOW_SETS = [EIGHT, EVERY, NEW, LONELY, HALF_BUILT, DIFFER, HIGHER, LOWER]


# ---------------------------------------------------------------- the sites and what stands around them

SITE, OBSERVED, _ = Rule([]).sites(ITSELF)                                                            # one row per site; observed outcomes in logs
OBSERVED = OBSERVED[list(OUTCOMES)]
KEY = pd.MultiIndex.from_arrays([SITE.city, SITE.hexagon])
row = {x: i for i, x in enumerate(b.r9)}
MIDDLE = [h3.cell_to_center_child(x, 9) for x in SITE.hexagon]                                        # a site is this hexagon and the six around it
RING = {NEXT: [h3.grid_ring(x, 2) for x in MIDDLE], AROUND: [[z for k in (2, 3, 4) for z in h3.grid_ring(x, k)] for x in MIDDLE]}


def matrix(lists):
    """Sites x built hexagons: 1 where the hexagon belongs to the list of the site."""
    i, j = zip(*((n, row[z]) for n, l in enumerate(lists) for z in l if z in row))
    return sparse.csr_matrix((np.ones(len(i)), (i, j)), shape=(len(lists), len(b)))


own = pd.Series(range(len(SITE)), KEY).reindex(pd.MultiIndex.from_arrays([city, b.r8])).to_numpy()    # the site of every hexagon; none where too little is built
INSIDE = sparse.csr_matrix((np.ones((own >= 0).sum()), (own[own >= 0].astype(int), np.flatnonzero(own >= 0))), shape=(len(SITE), len(b)))
OUTSIDE = {k: matrix(v) for k, v in RING.items()}
assert (np.asarray(OUTSIDE[NEXT].sum(1)) > 0).all() and OUTSIDE[AROUND].multiply(INSIDE).nnz == 0     # every site has a built neighbour, and none of its own hexagons is among them
usable = b.usable_m2.to_numpy()


def as_one(S, floors, cover, tall):
    """Hexagons taken together as one place, in logs: average floors, tall floors, coverage."""
    foot = cover * usable
    F, G, T, U = (S @ v for v in (foot, floors * foot, tall * floors * foot, usable))
    return np.log(np.column_stack([G / F, T / G, F / U]))


COPIED = {k: as_one(S, (b.gfa / b.foot).to_numpy(), (b.foot / b.usable_m2).to_numpy(), (b.tall / b.foot).to_numpy()) for k, S in OUTSIDE.items()}
WEIGHT = np.column_stack([INSIDE @ b.foot.to_numpy(), INSIDE @ b.foot.to_numpy(), INSIDE @ usable])   # what counts when the level of a city is set
town, group = pd.factorize(SITE.city)[0], pd.Categorical(SITE.set, NAMES).codes
of_town = lambda v: np.stack([np.bincount(town, c) for c in np.asarray(v, float).T], 1)
centred = lambda v: v - (of_town(v) / np.bincount(town)[:, None])[town]                               # minus the average of the city


def levelled(p):
    """Every rule is told the average of the city: the expected values of its sites, in logs, get the level that makes them add up to it. Floor area = floors x coverage."""
    p = p + np.log(of_town(np.exp(OBSERVED.to_numpy()) * WEIGHT) / of_town(np.exp(p) * WEIGHT))[town]
    p = pd.DataFrame(p, columns=list(OUTCOMES)).assign(**{AREA: lambda d: d[FLOORS] + d[COVER]})
    rank = p[FLOORS].groupby(SITE.city).rank(pct=True)
    return SITE[["city", "hexagon", "set"]].assign(group=np.ceil(3 * rank).clip(1, 3).astype(int), tenth=rank > .9), OBSERVED.assign(**{AREA: OBSERVED[FLOORS] + OBSERVED[COVER]}), p


# ---------------------------------------------------------------- the model, seen from the sites and from their surroundings

class Model:
    """The equation of the height model without any choice of city groups: what it expects on the sites of a group and in their surroundings, without a level."""

    def __init__(self):
        self.X = design()
        self.xx, self.xy = sums(self.X, Y)
        self.part = [np.flatnonzero(sets == k) for k in NAMES]
        self.at = [np.flatnonzero(group == g) for g in range(len(NAMES))]
        cut = lambda S: [S[i][:, j] for i, j in zip(self.at, self.part)]
        self.S = list(zip(cut(INSIDE), cut(OUTSIDE[AROUND])))
        self.weights = lru_cache(None)(self.weights)
        self.follow = lru_cache(None)(self.follow)

    def weights(self, without):
        keep = [g for g in range(len(NAMES)) if g not in without]
        return solve(self.xx[keep].sum(0), self.xy[keep].sum(0))

    def expected(self, g, without):
        j = self.part[g]
        floors, tall, cover = np.exp(self.X[j] @ self.weights(without)).T
        foot, land, out = cover * usable[j], usable[j], []
        for S in self.S[g]:
            F, G, T, U = (S @ v for v in (foot, floors * foot, tall * floors * foot, land))
            out.append(np.log(np.column_stack([G / F, T / G, F / U])))
        return out

    def gap(self, g, without):
        """How far sites and surroundings are from what the equation expects of them, minus the average of the city."""
        i, (site, ring) = self.at[g], self.expected(g, without)
        o, r = np.full((2, len(SITE), len(OUTCOMES)), 0.)
        o[i], r[i] = OBSERVED.to_numpy()[i] - site, COPIED[AROUND][i] - ring
        return centred(o)[i], centred(r)[i]

    def follow(self, without):
        """How closely sites follow what is unusual about their surroundings: learned in all groups but these, each judged by an equation that has not seen it either."""
        xy, xx = np.zeros((2, len(OUTCOMES)))
        for g in set(range(len(NAMES))) - without:
            o, r = self.gap(g, without | {g})
            xy, xx = xy + (r * o).mean(0), xx + (r * r).mean(0)
        return xy / xx


class Plus:
    """The model, corrected by what its equation does not explain in the surroundings."""
    names = NAMES

    def __init__(self, model):
        self.model = model

    def sites(self, block=ITSELF, leave=None):
        p, slope = np.zeros((len(SITE), len(OUTCOMES))), {}
        for g, k in enumerate(NAMES):
            without = frozenset({g} | ({NAMES.tolist().index(leave)} if leave else set()))
            site, ring = self.model.expected(g, without)
            slope[k] = self.model.follow(without)
            p[self.model.at[g]] = site + slope[k] * (COPIED[AROUND][self.model.at[g]] - ring)
        self.slope = pd.DataFrame(slope, list(OUTCOMES)).T
        return levelled(p)


# ---------------------------------------------------------------- the rules that follow other places

class Follow:
    """Follow other places: x holds their outcomes in logs. How closely is one number per outcome, learned in the other city groups; plain copying uses 1."""
    names = NAMES

    def __init__(self, x, fully=False):
        self.x, self.fully = x, fully

    def sites(self, block=ITSELF, leave=None):
        x, y = centred(self.x(leave) if callable(self.x) else self.x), centred(OBSERVED.to_numpy())
        by = lambda v: np.stack([np.bincount(group, c) for c in v.T], 1) / np.bincount(group)[:, None]
        xy, xx, slope = by(x * y), by(x * x), np.ones((len(NAMES), len(OUTCOMES)))
        if not self.fully:
            for g, k in enumerate(NAMES):
                keep = (np.arange(len(NAMES)) != g) & (NAMES != leave)
                slope[g] = xy[keep].sum(0) / xx[keep].sum(0)
        self.slope = pd.DataFrame(slope, NAMES, list(OUTCOMES))
        return levelled(slope[group] * x)


def alike(job):
    """For the sites of one city: the average outcome (in logs) of the 20 sites with the closest drivers, at least 2 km away. One result per city group left out as well."""
    here, z, xy, weights = job
    far, y = ((xy[:, None] - xy[None]) ** 2).sum(2) >= APART_M ** 2, OBSERVED.to_numpy()[here]
    gaps = np.stack([(c[:, None] - c[None]) ** 2 for c in z.T.astype("float32")])
    out = np.zeros((len(weights), len(here), len(OUTCOMES)))
    for w, beta in enumerate(weights):
        for j in range(len(OUTCOMES)):
            d = np.tensordot(beta[:, j].astype("float32") ** 2, gaps, 1)
            d[~far] = np.inf
            out[w, :, j] = y[np.argpartition(d, ALIKE, axis=1)[:, :ALIKE], j].mean(1)
    return here, out


def similar(model):
    """The outcome of similar places, by the city group that is left out besides the city's own (or none). Every driver counts by its effect on the outcome."""
    n = len(DRIVERS)
    z = np.stack([INSIDE @ (model.X[:, j] * usable) for j in range(n)], 1) / (INSIDE @ usable)[:, None]
    xy = np.stack([INSIDE @ b[c].to_numpy() for c in ("x", "y")], 1) / np.asarray(INSIDE.sum(1))
    jobs = []
    for k in np.unique(town):
        here = np.flatnonzero(town == k)
        g = int(group[here[0]])
        jobs.append((here, z[here], xy[here], [model.weights(frozenset({g} | extra))[:n] for extra in [set(), *({e} for e in range(len(NAMES)))]]))
    x = np.zeros((len(NAMES) + 1, len(SITE), len(OUTCOMES)))
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool:
        for here, values in pool.map(alike, sorted(jobs, key=lambda q: -len(q[0]))):
            x[:, here] = values
    return lambda leave=None: x[0 if leave is None else 1 + NAMES.tolist().index(leave)]


# ---------------------------------------------------------------- the flexible method

def trees(*outcomes):
    """Boosted trees on exactly the inputs of the equation, for every city group from the others."""
    X, names = design(), list(OUTCOMES)
    for j in map(int, outcomes or range(len(names))):
        e = np.zeros(len(b))
        for k in NAMES:
            test = sets == k
            e[test] = lgb.LGBMRegressor(**TREES, n_jobs=1 if outcomes else 4, random_state=0).fit(X[~test], Y[~test, j]).predict(X[test])
            print(names[j], k, "done", flush=True)
        np.save(OUT / f"baseline_trees_{names[j].split()[0]}.npy", e.astype("float32"))


class Flexible:
    """The ranges use the same predictions: the trees behind the errors of the other cities have seen the city that is checked."""
    names = NAMES

    def __init__(self):
        e = np.exp([np.load(OUT / f"baseline_trees_{k.split()[0]}.npy").astype(float) for k in OUTCOMES])
        self.p = as_one(INSIDE, e[0], e[2], e[1])

    def sites(self, block=ITSELF, leave=None):
        return levelled(self.p)


# ---------------------------------------------------------------- the five sets of sites

def five_sets(model):
    """Chosen without looking at the height of a site. Returns one column of true and false per set."""
    known, built = set(cells.r9), set(b.r9)
    share = np.array([sum(z in built for z in l) / max(1, sum(z in known for z in l)) for l in RING[AROUND]])
    lift = np.zeros(len(SITE))
    for g, i in enumerate(model.at):
        site, ring = model.expected(g, frozenset({g}))
        lift[i] = site[:, 0] - ring[:, 0]
    rank = pd.Series(lift).groupby(SITE.city).rank(pct=True, method="first")
    t = pd.DataFrame({EVERY: True, EIGHT: SITE.city.isin(RECORDED), NEW: SITE.hexagon.isin(hv.new_sites()), LONELY: share < FEW, HALF_BUILT: share < HALF, HIGHER: rank > .9, LOWER: rank <= .1})
    return t.assign(**{DIFFER: t[HIGHER] | t[LOWER]})[SHOW_SETS], share, lift


# ---------------------------------------------------------------- scores and reading

USE = {}                                                                                              # every rule, ready to be asked for its sites


def judged(name):
    """One rule: every site with its expected values, and whether it lies inside the range that other cities give."""
    t, o, p = hv.check(USE[name], ITSELF)
    return name, t, o, p, getattr(USE[name], "slope", None)


def rules():
    model = Model()
    picked, share, lift = five_sets(model)
    x = similar(model)
    USE.update({AVERAGE: Rule([]), ALONE: Rule(DRIVERS[:1]), NEXT: Follow(COPIED[NEXT]), AROUND: Follow(COPIED[AROUND]), SIMILAR: Follow(x), MODEL: Rule(DRIVERS), PLUS: Plus(model), FLEXIBLE: Flexible(),
                **{k: Follow(v, True) for k, v in zip(PLAIN, (COPIED[NEXT], COPIED[AROUND], x))}})
    keep, out, by_city, slopes = SITE[["city", "hexagon", "set"]].copy(), [], [], {}
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool:
        for name, t, o, p, slope in pool.map(judged, USE):
            assert (t.hexagon.to_numpy() == SITE.hexagon.to_numpy()).all()
            keep = keep.assign(**{f"{k}, {name}": np.exp(p[k]) for k in SHOWN}, **{f"observed {k}": np.exp(o[k]) for k in SHOWN})
            slopes[name] = slope
            for s in SHOW_SETS:
                i = picked[s].to_numpy()
                if s != LONELY:                                                                       # a city group counts with at least 20 sites; the 39 sites stay as they are
                    i = i & (SITE.set.map(pd.Series(i).groupby(SITE.set).sum()) >= FEWEST).to_numpy()
                a, z = hv.scores(*(v[i].reset_index(drop=True) for v in (t, o, p)))
                if s == LONELY:                                                                       # one to a few sites per city: only the error of all of them together says something
                    a = a[["outcome", "sites", "city sets"]].assign(**{"typical error %": [100 * (np.exp(p[k][i] - o[k][i]) - 1).abs().median() for k in a.outcome]})
                out.append(a.assign(sites_chosen=s, rule=name))
                by_city.append(z.assign(sites_chosen=s, rule=name))
    out, by_city = pd.concat(out, ignore_index=True), pd.concat(by_city, ignore_index=True)
    out.to_csv(OUT / "baseline_scores.csv", index=False)
    by_city.to_csv(OUT / "baseline_cities.csv", index=False)
    keep.join(picked).assign(share_built_around=share, expected_lift=lift).to_parquet(OUT / "baseline_sites.parquet", index=False)
    print("HOW CLOSELY OTHER PLACES ARE FOLLOWED (average over the groups left out)\n" + pd.DataFrame({k: v.mean() for k, v in slopes.items() if v is not None and k not in PLAIN}).round(2).to_string())
    for k in SHOWN:
        print(f"\n{k.upper()}")
        for s in SHOW_SETS:
            q = out[(out.outcome == k) & (out.sites_chosen == s)].set_index("rule")
            print(f"{s}: {q.sites.iloc[0]} sites, {q['city sets'].iloc[0]} city groups\n" + q[["typical error %", "R2", "slope", f"inside %, {WIDER}", "observed / expected"]].round(2).to_string(), flush=True)
    compare(by_city)


def compare(by_city):
    """The questions of docs/baseline.md, section 5: a rule beats another if its typical error is lower in three quarters of the city groups and by a point on average."""
    e = by_city.assign(set=by_city.city.map(SET_OF)).groupby(["outcome", "sites_chosen", "rule", "set"])["typical error %"].mean().unstack("rule")
    rows = []
    for (k, s), q in e.groupby(level=[0, 1], sort=False):
        for a, z in ((PLUS, AROUND), (PLUS, NEXT), (MODEL, AROUND), (MODEL, NEXT), (FLEXIBLE, MODEL), (MODEL, ALONE), (MODEL, SIMILAR), (AROUND, NEXT)):
            gain, n = (q[z] - q[a]).to_numpy(), len(q)
            half = student.ppf(.975, n - 1) * gain.std(ddof=1) / np.sqrt(n)
            need = int(np.ceil(SHARE * n))
            wins = [int((v * gain > 0).sum()) >= need and v * gain.mean() >= POINTS for v in (1, -1)]
            rows.append({"outcome": k, "sites": s, "rule": a, "against": z, "error": q[a].mean(), "error, other": q[z].mean(), "gain": gain.mean(), "low": gain.mean() - half, "high": gain.mean() + half,
                         "lower in": int((gain > 0).sum()), "of": n, "needed": need, "better": "too few" if s == LONELY else a if wins[0] else z if wins[1] else "no clear winner"})
    rows = pd.DataFrame(rows)
    rows.to_csv(OUT / "baseline_gain.csv", index=False)
    print("\nWHO WINS? gain = points of typical error\n" + rows[rows.outcome == FLOORS].drop(columns="outcome").round(1).to_string(index=False))
    print("\nTHE OTHER OUTCOMES\n" + rows[(rows.outcome != FLOORS) & rows.rule.isin([PLUS, MODEL]) & rows.against.isin([AROUND, NEXT])][["outcome", "sites", "rule", "against", "gain", "lower in", "of", "better"]].round(1).to_string(index=False))


def beyond():
    """Looked at after the results. Do the neighbours win only because they touch the site? The surroundings without the first ring, about 0.9 to 1.4 km from the middle."""
    OUTSIDE[AROUND] = matrix([[z for k in (3, 4) for z in h3.grid_ring(x, k)] for x in MIDDLE])
    assert (np.asarray(OUTSIDE[AROUND].sum(1)) > 0).all()
    COPIED[AROUND] = as_one(OUTSIDE[AROUND], (b.gfa / b.foot).to_numpy(), (b.foot / b.usable_m2).to_numpy(), (b.tall / b.foot).to_numpy())
    e = {}
    for name, rule in ((AROUND, Follow(COPIED[AROUND])), (PLUS, Plus(Model()))):
        t, o, p = rule.sites()
        miss = pd.DataFrame({k: 100 * (np.exp(p[k] - o[k]) - 1).abs() for k in SHOWN}).groupby(t.city).median()
        e[name] = miss.groupby(miss.index.map(SET_OF)).mean()
    e = pd.concat(e, names=["rule", "set"]).stack().rename("typical error %").rename_axis(["rule", "set", "outcome"])
    e.reset_index().to_csv(OUT / "baseline_beyond.csv", index=False)
    e = e.unstack("rule")
    gain = e[AROUND] - e[PLUS]
    print(e.groupby("outcome").mean().assign(gain=gain.groupby("outcome").mean(), lower_in=(gain > 0).groupby("outcome").sum()).round(2).to_string())


# ---------------------------------------------------------------- the model for other sizes

class Sized(Rule):
    def __init__(self, drivers, size):
        super().__init__(drivers)
        self.size = size

    def sites(self, block, leave=None):
        return super().sites(block, leave, self.size)


def sizes():
    out = []
    for size in SITES:
        for name, drivers in {AVERAGE: [], ALONE: DRIVERS[:1], MODEL: DRIVERS}.items():
            out.append(hv.scores(*hv.check(Sized(drivers, size), ITSELF))[0].assign(size=size, rule=name))
            print(size, name, "done", flush=True)
    out = pd.concat(out, ignore_index=True)
    out = out[~((out.outcome == TALL) & (out["size"] == "5 km2"))]                                    # tall floors were never measured for places of 5 km2
    out.to_csv(OUT / "baseline_sizes.csv", index=False)
    print(out[["outcome", "size", "rule", "typical error %", "R2", "slope", f"inside %, {WIDER}", "sites"]].sort_values(["outcome", "size"], kind="stable").round(2).to_string(index=False))


# ---------------------------------------------------------------- recorded against estimated floors

def errors():
    """In the eight cities, on sites where at least half of the building outlines have recorded floors: the same buildings with recorded floors and with the estimate
    of a floor model that did not see their area ("map") or their city ("map_city"). How far is the estimate off, and how far is the model off from each of them?"""
    keep = ["r9", "foot", "foot_known", "known: recorded", "known: map", "known: map_city"]
    q = pd.concat([pd.read_parquet(DATA / f"out_{k}/height_errors_places.parquet", columns=keep) for k in sorted({SET_OF[c] for c in RECORDED})]).drop_duplicates("r9").set_index("r9").reindex(b.r9).fillna(0)
    add = lambda S: pd.DataFrame(S @ q.to_numpy(), columns=q.columns)
    site, near, far = add(INSIDE), add(OUTSIDE[NEXT]), add(OUTSIDE[AROUND])
    sites = pd.read_parquet(OUT / "baseline_sites.parquet")
    half = lambda d: d.foot_known >= HALF * d.foot
    use = (sites.city.isin(RECORDED) & half(site)).to_numpy()
    floors = lambda d, k: np.log(d[k] / d.foot_known.where(d.foot_known > 0))
    t = pd.DataFrame({"city": sites.city, "set": sites.set, "recorded": floors(site, "known: recorded"), "estimated": floors(site, "known: map"), "estimated, city unseen": floors(site, "known: map_city"),
                      "expected": np.log(sites[f"{FLOORS}, {MODEL}"]), "next": floors(near, "known: recorded").where(half(near)), "around": floors(far, "known: recorded").where(half(far))})[use]
    inside = t.drop(columns=["city", "set"]).apply(lambda v: v - v.groupby(t.city).transform("mean"))  # the average of the city is known to every rule
    rows = []
    for k, i in {**t.groupby("city").groups, "average of the cities": None}.items():
        if i is None:
            break
        r, e, u, p = (inside.loc[i, c] for c in ("recorded", "estimated", "estimated, city unseen", "expected"))
        off = lambda a, z: 100 * (np.exp(a - z) - 1).abs().median()
        rows.append({"city": k, "sites": len(i), "all sites": int((sites.city == k).sum()), "estimates against recorded, %": off(e, r), "model against recorded, %": off(p, r), "model against estimates, %": off(p, e),
                     "spread of recorded": r.std(), "spread of estimates": e.std(), "miss, recorded": (r - p).var(), "miss, estimates": (e - p).var(), "error of the estimates": (e - r).var(), "error, city unseen": (u - r).var(),
                     "R2 of the model, recorded": r2(r, p), "R2 of the model, estimates": r2(e, p)})
    rows = pd.DataFrame(rows).set_index("city")
    rows.loc["average"] = rows.mean()
    for name, k in (("share", "error of the estimates"), ("share, city unseen", "error, city unseen")):
        rows[f"{name}, %"] = 100 * rows[k] / rows["miss, estimates"]
    rows.rename_axis("city").to_csv(OUT / "baseline_errors.csv")
    print(rows.round(3).T.to_string())
    # looked at after the results: copying when neither the site nor its neighbours hold an estimated floor
    i = inside[["next", "around"]].notna().all(axis=1)
    i &= t.city.map(i.groupby(t.city).sum()) >= FEWEST
    a = inside[i]
    a = a - a.groupby(t.city[i]).transform("mean")
    e = pd.DataFrame({name: 100 * (np.exp(a[c] - a.recorded) - 1).abs().groupby(t.city[i]).median() for name, c in ((NEXT, "next"), (AROUND, "around"), (MODEL, "expected"))}).assign(sites=i.groupby(t.city).sum())
    e.loc["average"] = e.mean()
    print("\nLOOKED AT AFTER THE RESULTS: typical error where site and neighbours are measured on recorded floors only, followed fully\n" + e.round(1).to_string())
    e.rename_axis("city").to_csv(OUT / "baseline_recorded_only.csv")


# ---------------------------------------------------------------- the largest misses

LISTED, BETWEEN_M = 5, 2000                                                                          # five in each direction, at least 2 km apart


def misses():
    """The sites of every city that stand furthest above and furthest below their expected floors, with the same clues for every site. The likely reason is
    added by hand (docs/baseline_misses.csv) and is a reading, not a finding."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))                                      # checks/ has a masterplan.py too
    import masterplan
    d = pd.read_parquet(OUT / "baseline_sites.parquet")
    d["ratio"] = d[f"observed {FLOORS}"] / d[f"{FLOORS}, {MODEL}"]
    d[["x", "y"]] = np.stack([INSIDE @ b[c].to_numpy() for c in ("x", "y")], 1) / np.asarray(INSIDE.sum(1))
    chosen = []
    for town_, t in d.groupby("city"):
        for side, order in (("above", t.sort_values("ratio", ascending=False)), ("below", t.sort_values("ratio"))):
            kept = []
            for r in order.itertuples():
                if all(np.hypot(r.x - q.x, r.y - q.y) >= BETWEEN_M for q in kept):
                    kept.append(r)
                    if len(kept) == LISTED:
                        break
            chosen += [{"city": town_, "set": r.set, "side": side, "rank": n + 1, "hexagon": r.hexagon, "x": r.x, "y": r.y, "observed": np.exp(OBSERVED[FLOORS][r.Index]), "expected": getattr(d.loc[r.Index], f"{FLOORS}, {MODEL}"), "ratio": r.ratio} for n, r in enumerate(kept)]
    q = pd.DataFrame(chosen)
    q[["lat", "lon"]] = [h3.cell_to_latlng(x) for x in q.hexagon]
    land = mh.read("causes_r9.parquet", "r9").reindex(b.r9)[["built_1975", "built_2000", "built_2020"]].groupby(b.r8.to_numpy()).sum()
    parts = []
    for k, t in q.groupby("set"):
        named = masterplan.names(k, "place")
        far = np.hypot(named.x.to_numpy()[None] - t.x.to_numpy()[:, None], named.y.to_numpy()[None] - t.y.to_numpy()[:, None])
        i = far.argmin(1)
        a = pd.read_parquet(DATA / f"raw_{k}/floor_features.parquet", columns=["A", "r8"]).join(pd.read_parquet(DATA / f"raw_{k}/storeys.parquet"))
        a = a[a.r8.isin(t.hexagon)].assign(gfa=lambda v: v.A * v.storeys)
        by = a.groupby("r8")
        big = a.loc[by.gfa.idxmax()].set_index("r8")
        clue = pd.DataFrame({"recorded %": 100 * a.gfa.where(a.src.isin(ON_THE_MAP), 0).groupby(a.r8).sum() / by.gfa.sum(), "buildings": by.size(), "largest building, % of floor area": 100 * big.gfa / by.gfa.sum(), "its floors": big.storeys, "its outline, m2": big.A})
        parts.append(t.assign(name=named.name.to_numpy()[i], name_km=far.min(1) / 1000).join(clue, on="hexagon"))
    q = pd.concat(parts).join(pd.DataFrame({"built since 2000 %": 100 * (1 - land.built_2000 / land.built_2020), "built since 1975 %": 100 * (1 - land.built_1975 / land.built_2020)}), on="hexagon")
    q.sort_values(["city", "side", "rank"]).to_csv(OUT / "baseline_misses.csv", index=False, float_format="%.6g")
    print(q.groupby("side")[["ratio", "recorded %", "largest building, % of floor area", "built since 2000 %"]].median().round(2).to_string())


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
