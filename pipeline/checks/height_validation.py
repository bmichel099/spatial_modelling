"""How well does the height model (../model_height.py) work in places it has not seen? Five tests, for the model and for two simple rules.
What is tested and how every result is read was written first: docs/height_validation.md, sections 1 to 4. Nothing in the model changes here.

tests    typical error, R2, slope of observed on expected and share of sites inside the 80% range, for sites of about 70 ha:
           unseen cities         every city set from an equation without it
           unseen regions        every world region from an equation without it
           recorded floors       the first test, only the eight cities with mostly recorded floors
           recorded floors only  the same eight cities, from an equation of the other seven
           new neighbourhoods    the first test, only sites mostly unbuilt in 2000
         -> data/out/height_validation.csv, and by city height_validation_cities.csv
ranges   the 80% range of a site for the masterplan tool, in three groups by expected floors, measured in all cities and in the eight with
         recorded floors. The wider of the two counts                                                             -> pipeline/height_ranges.csv
why      looked at after the result, so it decides nothing: what the cities where the model fails have in common, and
         what the other six drivers are for                                                                       -> data/out/height_validation_why.csv

A range is always checked in cities it does not come from: for every city (or region) it is worked out again from the others, by equations that
have seen neither.
Run from pipeline/:  python3 checks/height_validation.py tests | ranges | why      (about a minute each)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import model_height as mh
from base import OUT, b, city, over_cities, r2
from config import ROOT
from model_height import COVER, DRIVERS, FLOORS, NAMES, NEARBY, OUTCOMES, RECORDED, TALL, Y, design, places, sets, site_range, solve, sums
from s10_floor_model import NAMES as LABEL

# the seven regions of the World Bank, from the R package countrycode 1.9.0 (https://cran.r-project.org/package=countrycode)
REGIONS = {"East Asia and Pacific": ["bkk", "kl", "mnl", "sel", "sgp", "syd", "tyo"], "Europe and Central Asia": ["nl", "ldn", "prg", "rom", "ist"],
           "Middle East, North Africa, Afghanistan and Pakistan": ["cai", "dxb", "ruh"], "Latin America and Caribbean": ["scl", "sao"],
           "North America": ["nyc", "hou"], "South Asia": ["dac"], "Sub-Saharan Africa": ["nbo"]}
REGION, ITSELF = {k: r for r, v in REGIONS.items() for k in v}, {k: k for k in NAMES}
AREA = "floor area per usable land"                                                                   # average floors x coverage, as the tool will show it
SHOWN = [*OUTCOMES, AREA]
MODEL, ALONE, AVERAGE = "height model", "distance alone", "city average"
RULES = {MODEL: DRIVERS, ALONE: DRIVERS[:1], AVERAGE: []}
GROUPS = {1: "low", 2: "middle", 3: "high"}                                                           # thirds of the sites of a city, by expected average floors
ONE, ALL, EIGHT, WIDER = "one range", "three groups, all cities", "three groups, eight cities", "three groups, the wider"
UNBUILT, FEWEST = .35, 20                                                                             # new neighbourhood; fewest of them for a city to count
assert sorted(REGION) == sorted(NAMES)


# ---------------------------------------------------------------- predictions and ranges

class Rule:
    """One way to predict: the model, distance alone, or the average of the city (no driver). rows: the cities its equations may use."""

    def __init__(self, drivers, rows=slice(None)):
        self.names = np.unique(sets[rows])
        self.X = design(drivers) if drivers else np.zeros((len(b), 1))
        self.xx, self.xy = sums(self.X, Y, rows)

    def sites(self, block, leave=None, size="70 ha"):
        """Every site from an equation that has seen neither its own block (city set or region) nor the block "leave".
        Returns the sites, log observed and log expected."""
        e, blocks = np.zeros((len(b), len(OUTCOMES))), np.array([block[k] for k in self.names])
        for k in self.names:
            i, keep = sets == k, (blocks != block[k]) & (blocks != leave)
            e[i] = self.X[i] @ solve(self.xx[keep].sum(0), self.xy[keep].sum(0))
        t, o, p, _ = places(size, *np.exp(e[:, [0, 2, 1]].T))
        o[AREA], p[AREA] = o[FLOORS] * o[COVER], p[FLOORS] * p[COVER]
        rank = p[FLOORS].groupby(t.city).rank(pct=True)
        return t.assign(group=np.ceil(3 * rank).clip(1, 3).astype(int), tenth=rank > .9), np.log(o), np.log(p)


def ranges(t, error, use):
    """Lowest and highest tenth of log(observed / expected) by group and outcome, from the sites marked in "use", every city set counting the same."""
    return {(g, k): site_range(error.loc[i, k].to_numpy(), t.set[i]) for g in t.group.unique() for i in [use & (t.group == g)] for k in SHOWN}


wider = lambda a, z: {k: max(a[k], z[k], key=lambda r: r[1] - r[0]) for k in a}


def check(rule, block, inside_of=None):
    """Sites of a test with observed and expected values, and whether they lie inside each kind of range. The ranges of a block come from the others."""
    t, o, p = rule.sites(block)
    use = t.set.isin(rule.names) & (t.city.isin(inside_of) if inside_of else True)
    t = t.assign(**{f"{w}: {k}": np.nan for w in (ONE, ALL, EIGHT, WIDER, "width") for k in SHOWN})
    for g in sorted({block[k] for k in rule.names}):
        s, a, q = rule.sites(block, g)
        e, other = a - q, (s.set.map(block) != g) & use
        kinds = {ONE: ranges(s.assign(group=1), e, other), ALL: ranges(s, e, other), EIGHT: ranges(s, e, other & s.city.isin(RECORDED))}
        kinds[WIDER] = wider(kinds[ALL], kinds[EIGHT])
        here = use & (t.set.map(block) == g)
        for kind, r in kinds.items():
            for v in t.group[here].unique():
                i = here & (t.group == v)
                for k in SHOWN:
                    low, high = r[1 if kind == ONE else v, k]
                    t.loc[i, f"{kind}: {k}"] = (o - p).loc[i, k].between(low, high).astype(float)
                    if kind == WIDER:
                        t.loc[i, f"width: {k}"] = high - low
    return t[use].reset_index(drop=True), o[use].reset_index(drop=True), p[use].reset_index(drop=True)


# ---------------------------------------------------------------- scores

by_set = lambda v, t: v.groupby(t.set).mean()


def slope(t, o, p):
    """Observed on expected inside cities, every city set counting the same, with a 95% range from leaving out one set at a time."""
    x, y = (v - v.groupby(t.city).transform("mean") for v in (p, o))
    if x.abs().max() < 1e-9:
        return [np.nan] * 3
    w = 1 / t.set.map(t.set.value_counts())
    s = pd.DataFrame({"xy": w * x * y, "xx": w * x * x}).groupby(t.set).sum()
    full, left, G = s.xy.sum() / s.xx.sum(), (s.xy.sum() - s.xy) / (s.xx.sum() - s.xx), len(s)
    reach = student.ppf(.975, G - 1) * np.sqrt((G - 1) / G * ((left - full) ** 2).sum())
    return full, full - reach, full + reach


def scores(t, o, p):
    """The four scores of every outcome, and typical error and R2 by city."""
    out, cities = [], []
    for k in SHOWN:
        miss, at = (np.exp(p[k] - o[k]) - 1).abs(), t.groupby("city").groups
        error, r = {c: 100 * miss[i].median() for c, i in at.items()}, {c: r2(o[k][i], p[k][i]) for c, i in at.items()}
        s, low, high = slope(t, o[k], p[k])
        above = by_set((o[k] - p[k]).groupby(t.city).transform("mean"), t)
        reach = student.ppf(.975, len(above) - 1) * above.std() / np.sqrt(len(above))
        out.append({"outcome": k, "typical error %": over_cities(error), "R2": over_cities(r), "slope": s, "slope low": low, "slope high": high,
                    **{f"inside %, {w}": 100 * by_set(t[f"{w}: {k}"], t).mean() for w in (ONE, ALL, EIGHT, WIDER)}, "top / bottom of the range": np.exp(by_set(t[f"width: {k}"], t).mean()),
                    "observed / expected": np.exp(above.mean()), "observed / expected, low": np.exp(above.mean() - reach), "observed / expected, high": np.exp(above.mean() + reach),
                    "R2, all sites together": r2((o[k] - o[k].groupby(t.city).transform("mean")), p[k] - o[k].groupby(t.city).transform("mean")), "sites": len(t), "city sets": t.set.nunique()})
        cities.append(pd.DataFrame({"typical error %": error, "R2": r, "inside %": 100 * t[f"{WIDER}: {k}"].groupby(t.city).mean(), "inside %, one range": 100 * t[f"{ONE}: {k}"].groupby(t.city).mean(), "sites": t.city.value_counts()}).assign(outcome=k))
    return pd.DataFrame(out), pd.concat(cities).rename_axis("city").reset_index()


def new_sites():
    """Sites where less than 35% of the ground covered by buildings in 2020 was already covered in 2000: the rule of transformation.py."""
    land = mh.read("causes_r9.parquet", "r9").reindex(b.r9)[["built_2000", "built_2020"]].groupby(b.r8.to_numpy()).sum()
    return set(land.index[(land.built_2000 < UNBUILT * land.built_2020) & (land.built_2020 > 0)])


def tests():
    young, out, cities, parts = new_sites(), [], [], []
    for name, drivers in RULES.items():
        rule = Rule(drivers)
        seen = {"unseen cities": check(rule, ITSELF), "unseen regions": check(rule, REGION), "recorded floors only": check(Rule(drivers, np.isin(city, RECORDED)), ITSELF, RECORDED)}
        t, o, p = seen["unseen cities"]
        eight, new = t.city.isin(RECORDED), t.hexagon.isin(young)
        new &= t.set.map(new.groupby(t.set).sum()) >= FEWEST
        cut = lambda i: tuple(v[i].reset_index(drop=True) for v in (t, o, p))
        seen |= {"recorded floors": cut(eight), "new neighbourhoods": cut(new)}
        for test in ("unseen cities", "unseen regions", "recorded floors", "recorded floors only", "new neighbourhoods"):
            a, z = scores(*seen[test])
            out.append(a.assign(test=test, rule=name))
            cities.append(z.assign(test=test, rule=name))
        if name == MODEL:                                                                             # where in a city does each kind of range hold?
            others = {"all cities": t.city == t.city, "eight cities": eight, "the others": ~eight, **{f"{v} expected floors": t.group == g for g, v in GROUPS.items()}, "highest tenth": t.tenth, "eight cities, high expected floors": eight & (t.group == 3)}
            parts = pd.DataFrame([{"outcome": k, "sites": n, **{w: 100 * by_set(t[f"{w}: {k}"][i], t[i]).mean() for w in (ONE, ALL, EIGHT, WIDER)},
                                   "above the range %": 100 * by_set((t[f"{WIDER}: {k}"][i] == 0) & (o[k] > p[k])[i], t[i]).mean()} for k in SHOWN for n, i in others.items()])
    out, cities = pd.concat(out, ignore_index=True), pd.concat(cities, ignore_index=True)
    show = out.assign(slope=[f"{s:.2f} ({l:.2f}-{h:.2f})" if s == s else "-" for s, l, h in zip(out.slope, out["slope low"], out["slope high"])], obs=[f"{s:.2f} ({l:.2f}-{h:.2f})" for s, l, h in zip(*(out[f"observed / expected{x}"] for x in ("", ", low", ", high")))])
    for k in SHOWN:
        print(f"\n{k.upper()}\n" + show[show.outcome == k][["test", "rule", "typical error %", "R2", "slope", f"inside %, {WIDER}", "top / bottom of the range", f"inside %, {ONE}", "obs", "R2, all sites together", "sites", "city sets"]].round(2).to_string(index=False), flush=True)
    print("\nWHERE EACH KIND OF RANGE HOLDS, unseen cities, % of sites inside\n" + parts.round(1).to_string(index=False))
    compare(cities)
    out.to_csv(OUT / "height_validation.csv", index=False)
    cities.to_csv(OUT / "height_validation_cities.csv", index=False)
    parts.to_csv(OUT / "height_validation_parts.csv", index=False)


def compare(cities):
    """How the rules of section 4 come out: is the model better than each simple rule, and in how many city sets? In which cities does it fail?"""
    e = cities.assign(set=cities.city.map(mh.SET_OF)).groupby(["outcome", "test", "rule", "set"])["typical error %"].mean().unstack("rule")
    rows = []
    for (k, test), q in e.groupby(level=[0, 1], sort=False):
        for simple in (AVERAGE, ALONE):
            gain, n = q[simple] - q[MODEL], len(q)
            reach = student.ppf(.975, n - 1) * gain.std() / np.sqrt(n)
            rows.append({"outcome": k, "test": test, "against": simple, "gain, points": gain.mean(), "low": gain.mean() - reach, "high": gain.mean() + reach, "better in": int((gain > 0).sum()), "of": n, "needed": int(np.ceil(.75 * n)), "beats it": gain.mean() > 0 and (gain > 0).sum() >= .75 * n})
    rows = pd.DataFrame(rows)
    print("\nDOES THE MODEL BEAT A SIMPLE RULE? gain in typical error\n" + rows.round(1).to_string(index=False))
    rows.to_csv(OUT / "height_validation_gain.csv", index=False)
    t = cities[(cities.test == "unseen cities") & (cities.outcome == FLOORS)].pivot(index="city", columns="rule", values=["typical error %", "R2", "inside %", "inside %, one range"])
    t = pd.DataFrame({"error": t["typical error %", MODEL], "error, average": t["typical error %", AVERAGE], "error, distance": t["typical error %", ALONE], "R2": t["R2", MODEL], "inside": t["inside %", MODEL], "inside, one range": t["inside %, one range", MODEL]})
    t["fails"] = [", ".join(w for w, bad in {"no better than the average": r.error >= r["error, average"], "explains under 10%": r.R2 < .1, "range too narrow": r.inside < 65}.items() if bad) for _, r in t.iterrows()]
    print("\nBY CITY, average floors, unseen cities\n" + t.sort_values("R2").round(2).to_string())


def tool():
    out = []
    for size in ("70 ha", "9 ha"):
        t, o, p = Rule(DRIVERS).sites(ITSELF, size=size)
        e, every = o - p, pd.Series(True, t.index)
        kinds = {"all cities": ranges(t, e, every), "eight cities": ranges(t, e, t.city.isin(RECORDED))}
        best = wider(*kinds.values())
        out += [{"outcome": k, "size": size, "expected floors": GROUPS[g], "from": kind, "low": np.exp(r[g, k][0]), "high": np.exp(r[g, k][1]), "used": r[g, k] == best[g, k]} for kind, r in kinds.items() for k in SHOWN for g in GROUPS]
    out = pd.DataFrame(out)
    out["top / bottom"] = out.high / out.low
    print("\nTHE 80% RANGE OF A SITE, times the expected value\n" + out[out["size"] == "70 ha"].drop(columns="size").round(2).to_string(index=False))
    out.to_csv(ROOT / "pipeline/height_ranges.csv", index=False, float_format="%.6g")


def why():
    """Looked at after the result, so it decides nothing: what do the cities where the model fails have in common, and which new neighbourhoods are off?"""
    t, o, p = Rule(DRIVERS).sites(ITSELF)
    minutes = mh.OWN[DRIVERS[0]].groupby([city, b.r8.to_numpy()]).mean()                              # in logs
    x, y, off = pd.Series([minutes[k] for k in zip(t.city, t.hexagon)], t.index), o[FLOORS], o - p
    tall, new = y.groupby(t.city).rank(pct=True) > .9, t.hexagon.isin(new_sites())
    rows = {k: {"R2 of the model": r2(y[i], p[FLOORS][i]), "R2 of minutes alone, fitted in the city %": 100 * np.corrcoef(x[i], y[i])[0, 1] ** 2, "minutes, tallest tenth": np.exp(x[i][tall[i]].median()), "minutes, all sites": np.exp(x[i].median()),
                "new neighbourhoods": int(new[i].sum()), **{f"observed / expected there, {n}": np.exp(off[n][i][new[i]].mean()) for n in (FLOORS, COVER, AREA)}} for k, i in t.groupby("city").groups.items()}
    rows = pd.DataFrame(rows).T.sort_values("R2 of the model")
    print("\nLOOKED AT AFTER THE RESULT\n" + rows.round(2).to_string())
    n = new & (t.set.map(new.groupby(t.set).sum()) >= FEWEST)
    q, z = (v[n] - v[n].groupby(t.city[n]).transform("mean") for v in (y, p[FLOORS]))
    print("among the new neighbourhoods of a city, once their average is known, the model explains", round(100 * np.mean([np.corrcoef(q[i], z[i])[0, 1] ** 2 for i in t[n].groupby("set").groups.values()])), "% of the differences")
    rows.rename_axis("city").to_csv(OUT / "height_validation_why.csv", float_format="%.6g")
    # new neighbourhoods against the other sites of the same cities, because the usual site lies a little below its expected value
    gap = pd.DataFrame({k: off[k][n].groupby(t.set[n]).mean() - off[k][~new].groupby(t.set[~new]).mean() for k in SHOWN}).dropna()
    half = student.ppf(.975, len(gap) - 1) * gap.std() / np.sqrt(len(gap))
    print("\nNEW NEIGHBOURHOODS AGAINST THE OTHER SITES of the same cities, observed / expected, %\n" + (100 * np.expm1(pd.DataFrame({"average": gap.mean(), "low": gap.mean() - half, "high": gap.mean() + half}))).assign(**{"city sets above": (gap > 0).sum(), "of": len(gap)}).round(1).to_string())
    # what the other six drivers are for: observed against expected in the fifth of the sites of a city with most of each driver, against its average site
    alone = o - Rule(DRIVERS[:1]).sites(ITSELF)[2]
    own = mh.OWN[NEARBY].groupby([city, b.r8.to_numpy()]).mean().loc[pd.MultiIndex.from_arrays([t.city, t.hexagon])].set_index(t.index)
    most = own.groupby(t.city).rank(pct=True) > .8
    miss = lambda v, i: 100 * np.expm1((v - v.groupby(t.city).transform("mean"))[i].groupby(t.set[i]).mean().mean())
    print("\nOBSERVED AGAINST EXPECTED, %, in the fifth of sites with most of a driver, against the average site of the city\n" + pd.DataFrame(
        {(k, w): {d: miss(v[k], most[d]) for d in NEARBY} for k in SHOWN for w, v in ((ALONE, alone), (MODEL, off))}).round(1).to_string())


if __name__ == "__main__":
    for part in sys.argv[1:] or ["tests", "ranges"]:
        {"tests": tests, "ranges": tool, "why": why}[part]()
