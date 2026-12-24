"""How much do errors in the height data change the effects of the height model (../model_height.py)? The rule and the reading of every result were
written first: docs/height_errors.md. The two values of every building, recorded and estimated, are prepared by height_errors.py.

    corrected effect = effect on estimated floors everywhere + effect on recorded floors - effect on the estimates of the same buildings

The last two are measured on the same places of the eight cities with mostly recorded floors (prediction-powered inference: Lu, Kluger, Bates
and Wang 2025, arXiv:2407.13659v7). Everything is done with and without the 10 m height map among the inputs of the floor model.

example  made-up floors with a known answer: does the calculation find it?
correct  every effect before and after the correction, on average and on tall floors, with the paper's tuned version beside it
carry    does the correction hold in a city that it was not measured in? Each of the eight in turn is treated as if no floor were recorded
others   the correction measured in other ways

Run from pipeline/ (after height_errors.py for every city set):  python3 checks/height_correction.py example correct carry others     (about three minutes)
Output: data/out/height_correction_<part>.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from base import OUT, b, city
from config import SETS
from height_errors import out as prepared
from model_height import DRIVERS, FLOORS, NAMES, RECORDED, TALL, design, effects, fit, percent, sets, solve, sums, within
from published_centres import only, text

KINDS, HALF, n = {"with the map": "map", "without the map": "no_map"}, .5, len(DRIVERS)
EIGHT = np.isin(city, RECORDED)
IN_EIGHT = np.isin(NAMES, np.unique(sets[EIGHT]))
T7, G = student.ppf(.975, IN_EIGHT.sum() - 1), len(NAMES)                                              # only eight cities tell how wrong the estimates are
T20 = student.ppf(.975, G - 1)                                                                        # today's effects rest on all of them


# ---------------------------------------------------------------- data

def read():
    t = pd.concat([pd.read_parquet(prepared(s, "places")) for s in SETS]).drop_duplicates("r9").set_index("r9").reindex(b.r9).reset_index(drop=True)
    assert np.allclose(np.log(t.now / t.foot), np.log(b.gfa / b.foot), atol=1e-6) and np.allclose(t["now, tall"] * b.foot, b.tall, rtol=1e-6)      # today's data, rebuilt
    known = (EIGHT & (t.foot_known >= HALF * t.foot) & (t.n_known >= HALF * t.n)).to_numpy()          # places to compare: the rule by which the floor model learns
    return t, known


def log_floors(t, kind, outcome):
    """Log of average or tall floors of every place. kind "known: ..." counts the buildings with recorded floors only."""
    v = t[f"{kind}, tall"] if outcome == TALL else t[kind] / t["foot_known" if kind.startswith("known") else "foot"]
    return np.log(v.where(v > 0)).to_numpy()


def compared(t, known, outcome, kind):
    """Recorded and estimated floors of the same buildings, in the places to compare; zero elsewhere (those rows are not used)."""
    v = np.column_stack([log_floors(t, "known: recorded", outcome), log_floors(t, f"known: {kind}", outcome)])
    assert np.isfinite(v[known]).all()
    return np.where(known[:, None], v, 0)


# ---------------------------------------------------------------- the correction

def spread_of(value, without):
    """CV3 standard error of any combination of effects, from its values without each city."""
    return np.sqrt((G - 1) / G * ((without - value) ** 2).sum(0))


def ranged(value, without, name, t=T7):
    """Effect in % with its 95% range."""
    reach = t * spread_of(value, without)
    low, high = np.sort([percent(value - reach), percent(value + reach)], 0)
    return {name: percent(value), f"{name}, low": low, f"{name}, high": high}


def tuned(Z, V, e, we, r, wr):
    """The paper's tuned version: recorded + factor x (estimates everywhere - estimates in the places compared). The factor, a matrix, makes the
    range as narrow as possible if places are independent (its Appendix B). Factor 1 is the correction above. Decides nothing."""
    part, estimated = [np.flatnonzero(sets == s) for s in NAMES], V[:, 1] - Z @ r[:, 1]
    D, C12, C22 = (np.stack([(Z[i] * w[i, None]).T @ Z[i] for i in part]) for w in (np.ones(len(Z)), (V[:, 0] - Z @ r[:, 0]) * estimated, estimated ** 2))
    factor = lambda k: np.linalg.pinv(D[k].sum(0)) @ C12[k].sum(0) @ np.linalg.pinv(C22[k].sum(0)) @ D[k].sum(0)
    best, rest = factor(np.arange(G)), [factor(np.arange(G) != g) for g in range(G)]
    return r[:, 0] + best @ (e - r[:, 1]), np.stack([a[:, 0] + f @ (b - a[:, 1]) for f, a, b in zip(rest, wr, we)]), np.diag(best)[:n]


def correct(X, today, mix, everywhere, pair, known):
    """Log floors of all places, minus the city average: today (recorded where they exist, estimates elsewhere), the same mix with the kind of
    estimate that is tested, and estimates everywhere. pair: recorded and estimated floors in the places to compare."""
    (a, _, wa), (m, _, wm), (e, _, we) = (fit(*sums(X, y)) for y in (today, mix, everywhere))
    Z, V = only(known, X, pair)
    zz, zv = sums(Z, V)
    r, _, wr = fit(zz, zv)
    d, wd = r[:, 0] - r[:, 1], wr[..., 0] - wr[..., 1]
    q, wq, factor = tuned(Z, V, e, we, r, wr)
    own = effects(*sums(Z, V[:, 0] - V[:, 1], EIGHT))                                                 # the correction itself: the error, explained by the drivers
    t = pd.DataFrame(ranged(a, wa, "today", T20) | {"recorded": percent(r[:, 0]), "estimated": percent(r[:, 1])}
                     | {"correction": own.effect.to_numpy(), "correction, low": own.low.to_numpy(), "correction, high": own.high.to_numpy(), "cities": own.cities.to_numpy(), "of": own.of.to_numpy()}
                     | {"everywhere": percent(e)} | ranged(e + d, we + wd, "corrected") | ranged(m + d, wm + wd, "as in the brief") | ranged(e + d - a, we + wd - wa, "change")
                     | ranged(q, wq, "tuned") | {"factor": factor}, DRIVERS)
    without = percent(we + wd)[IN_EIGHT]
    return t.assign(**{"part": np.log1p(t.corrected / 100) / np.log1p(t.today / 100), "part, as in the brief": np.log1p(t["as in the brief"] / 100) / np.log1p(t.today / 100),
                       "lowest without one of the eight": without.min(0), "highest": without.max(0)})


def example(draws=40):
    """Known effects; estimates that keep 60% of every difference and add errors of their own; recorded floors in the places of the eight cities
    only. Scatter is shared by places in the same area of ~5 km2, as in real cities."""
    t, known = read()
    X, rng, area = design(), np.random.default_rng(0), pd.factorize(b.r7 + city)[0]
    true, change = np.zeros(X.shape[1]), np.log1p(percent(np.ones(X.shape[1])) / 100)
    true[:n] = np.log1p(np.array([10, 20, 20, 8, -8, 0, -9]) / 100) / change
    noise = lambda size: size * (rng.standard_normal(area.max() + 1)[area] + rng.standard_normal(len(b))) / np.sqrt(2)
    out = []
    for _ in range(draws):
        level = X @ true + noise(.3)
        guess = .6 * level + noise(.15)
        mix = within(pd.Series(np.where(known, level, guess)))
        q = correct(X, mix, mix, within(pd.Series(guess)), np.where(known[:, None], np.column_stack([level, guess]), 0), known)
        out.append(q.assign(inside=(q["corrected, low"] <= percent(true) + 1e-9) & (percent(true) - 1e-9 <= q["corrected, high"])))
    average = sum(q[["everywhere", "today", "corrected", "as in the brief", "tuned", "inside"]].astype(float) for q in out) / draws
    average.insert(0, "true", percent(true))
    average.assign(inside=100 * average.inside).to_csv(OUT / "height_correction_example.csv")
    print(f"\nMADE-UP FLOORS, average of {draws} draws. inside: how often the 95% range holds the truth, %\n" + average.assign(inside=100 * average.inside).round(1).to_string())


def table():
    t, known = read()
    X, rows = design(), []
    print("places to compare, by city:", pd.Series(sets[known]).value_counts().to_dict(), "| of all places there, %:", (100 * pd.Series(known[EIGHT]).groupby(sets[EIGHT]).mean()).round().astype(int).to_dict())
    for outcome in (FLOORS, TALL):
        for name, kind in KINDS.items():
            y = [within(pd.Series(log_floors(t, k, outcome))) for k in ("now", "now" if kind == "map" else "now, no_map", kind)]
            rows.append(correct(X, *y, compared(t, known, outcome, kind), known).assign(outcome=outcome, map=name))
    q = pd.concat(rows).rename_axis("driver").reset_index()
    q.to_csv(OUT / "height_correction_correct.csv", index=False)
    show = lambda name: [text(*r) for r in q[[name, f"{name}, low", f"{name}, high"]].to_numpy()]
    s = q[["outcome", "map", "driver"]].assign(**{k: show(k) for k in ("today", "corrected", "as in the brief", "tuned", "correction", "change")}, recorded=q.recorded.round(1), estimated=q.estimated.round(1), everywhere=q.everywhere.round(1),
                                               agree=q.cities.astype(str) + " of " + q.of.astype(str), part=q.part.round(2), **{"part, brief": q["part, as in the brief"].round(2), "without one": [f"{l:.1f} to {h:.1f}" for l, h in zip(q["lowest without one of the eight"], q.highest)]})
    for (outcome, name), g in s.groupby(["outcome", "map"], sort=False):
        print(f"\n{outcome.upper()}, {name}\n" + g.drop(columns=["outcome", "map"]).set_index("driver").to_string())


def carry():
    """Each of the eight cities as if none of its floors were recorded: its effects on estimates, corrected with the other seven, against its
    effects on recorded floors. "own areas": estimates by a model that knows other areas of the city; "city": by one that knows none of it."""
    t, known = read()
    X, rows = design(), []
    for outcome in (FLOORS, TALL):
        for name, kind in KINDS.items():
            for hidden, k in {"own areas": kind, "city": f"{kind}_city"}.items():
                Z, V = only(known, X, compared(t, known, outcome, k))
                xx, xy = (v[IN_EIGHT] for v in sums(Z, V))
                for g, s in enumerate(NAMES[IN_EIGHT]):
                    rest = np.arange(len(xx)) != g
                    r, e = solve(xx[g], xy[g]).T[:, :n]
                    others = solve(xx[rest].sum(0), xy[rest].sum(0))
                    d = (others[:, 0] - others[:, 1])[:n]
                    has = np.diag(xx[g])[:n] > 1e-9
                    rows.append(pd.DataFrame({"outcome": outcome, "map": name, "hidden": hidden, "set": s, "driver": DRIVERS, "recorded": percent(r), "estimated": percent(e), "corrected": percent(e + d),
                                              "closer": np.abs(e + d - r) < np.abs(e - r)})[has])
    q = pd.concat(rows)
    q.to_csv(OUT / "height_correction_carry.csv", index=False)
    c = q.groupby(["outcome", "map", "hidden", "driver"], sort=False).closer.agg(["sum", "size"])
    c = c.assign(needed=np.ceil(.75 * c["size"]).astype(int)).assign(carries=lambda d: d["sum"] >= d.needed)
    print("\nCITIES IN WHICH THE CORRECTION BRINGS THE EFFECT CLOSER TO THE RECORDED ONE\n" + c.unstack("driver")[["sum", "size"]].to_string())
    for d in DRIVERS[:3]:
        print(f"\n{d}, by city, own areas\n" + q[(q.driver == d) & (q.hidden == "own areas")].pivot(index=["outcome", "map"], columns="set", values=["recorded", "estimated", "corrected"]).round(0).T.to_string())


def others():
    """The corrected effect if the correction is measured in another way. Every line changes one thing."""
    t, known = read()
    X, rows = design(), []
    for outcome in (FLOORS, TALL):
        for name, kind in KINDS.items():
            y = within(pd.Series(log_floors(t, kind, outcome)))
            xx, xy = sums(X, y)
            first = solve(xx.sum(0), xy.sum(0))
            size = np.array([(sets == s).sum() for s in NAMES])

            def difference(where, pair, w=None):
                Z, V = only(where, X, pair)
                zz, zv = sums(Z, V)
                w = np.ones(G) if w is None else np.array([1 / max(1, (where & (sets == s)).sum()) for s in NAMES])
                d = solve((zz * w[:, None, None]).sum(0), (zv * w[:, None, None]).sum(0))
                return d[:, 0] - d[:, 1]

            now = "now" if kind == "map" else "now, no_map"
            whole = np.column_stack([log_floors(t, now, outcome), log_floors(t, kind, outcome)])
            pair, keep = compared(t, known, outcome, kind), ~np.isin(NAMES, ["nbo", "cai"])
            d = difference(known, pair)
            ways = {"main figure": first + d, "estimates that never saw the city": first + difference(known, compared(t, known, outcome, f"{kind}_city")),
                    "every city counts the same": solve((xx / size[:, None, None]).sum(0), (xy / size[:, None]).sum(0)) + difference(known, pair, True),
                    "all places and buildings of the eight cities": first + difference(EIGHT, np.where(EIGHT[:, None], whole, 0)), "without Nairobi and Cairo": solve(xx[keep].sum(0), xy[keep].sum(0)) + d,
                    "the eight cities alone": solve(*(v.sum(0) for v in sums(X, y, EIGHT))) + d}               # added after the results were seen; decides nothing
            rows += [pd.Series(percent(v), DRIVERS, name=(outcome, name, k)) for k, v in ways.items()]
    q = pd.DataFrame(rows)
    q.index = pd.MultiIndex.from_tuples(q.index, names=["outcome", "map", "way"])
    q.to_csv(OUT / "height_correction_others.csv")
    print("\nTHE CORRECTED EFFECT, MEASURED IN OTHER WAYS\n" + q.round(1).to_string())


if __name__ == "__main__":
    for part in sys.argv[1:]:
        {"example": example, "correct": table, "carry": carry, "others": others}[part]()
