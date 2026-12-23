"""What drives height, and what drives ground coverage?

ln(floor area per ha) = ln(average floors) + ln(coverage): with the same drivers, the effect on floor area is exactly the sum of the two.
One least squares equation with a level per city. Drivers that differ between neighbours also enter as the average of the surroundings
(0.6-1.4 km) and of the wider area (~36 km2), so that a place is compared with its neighbours: the SLX model, at two scales
(https://doi.org/10.1080/17421772.2018.1468571). The density or height of a place or its surroundings is never an input.
Left out: "centre", secondary centres and stops within 800 m, because shops and bus stops are not mapped evenly worldwide.

Inference by city (the four Dutch cities as one): jackknife variance (CV3) with t(G-1), and P-values from the restricted wild cluster
bootstrap, as MacKinnon, Nielsen and Webb recommend (https://doi.org/10.1016/j.jeconom.2022.04.001).

Run from pipeline/, after model.py:  python3 checks/height_drivers.py     -> data/out/height_drivers.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m
from base import OUT, SET_OF, around, b, city, near
from config import ROOT

LOCAL = ["rail station", "tram stop", "street junctions", "water", "park"]                          # these differ between neighbours
MAIN = ["minutes to main centre", "access to jobs", *LOCAL]
CHANGE = {k: m.CHANGE[k] for k in ("minutes to main centre", "jobs within 15 min", *LOCAL[:3])} | {
    "access to jobs": ("twice the jobs in reach by car, near ones counting more", np.log(2)),       # every job counts exp(-0.07 x minutes)
    "water": ("water at 400 m instead of 2 km", near(400) - near(2000)), "park": ("a park at 400 m instead of 2 km", near(400) - near(2000))}
own = m.OWN[["minutes to main centre", "jobs within 15 min", *LOCAL[:3]]].assign(
    **{"access to jobs": b.log_cma_car, "water": near(1000 * b.d_water_km), "park": near(1000 * b.d_park_km)})
sets = np.array([SET_OF[k] for k in city])
share = {k: v["floors"].get("recorded", 0) for k, v in json.loads((ROOT / "web/data/summary.json").read_text())["per_city"].items()}
ALL, RECORDED = np.ones(len(b), bool), np.array([share.get(k, 0) >= .5 for k in city])              # at least half of the floor area recorded
within = lambda t: (t - t.groupby(city).transform("mean")).to_numpy()
Y = {k: within(np.log(v).to_frame())[:, 0] for k, v in {"floor area": b.gfa / b.cell_area_m2, "floors": b.gfa / b.foot, "coverage": b.foot / b.cell_area_m2}.items()}


def design(drivers, wider=True):
    """The drivers in place, their average in the surroundings and their average in the wider area."""
    local = [k for k in drivers if k in LOCAL]
    t = own[drivers].assign(**{f"{k}, around": around(own[k]) for k in local})
    return within(t.assign(**{f"{k}, wider area": own[k].groupby([city, b.r6]).transform("mean") for k in local}) if wider else t)


def fit(X, y, rows=ALL, equal=False, draws=9999):
    names = np.unique(sets[rows])
    part, G, K = [np.flatnonzero(rows & (sets == k)) for k in names], len(names), X.shape[1]
    w = np.array([1 / len(i) if equal else 1. for i in part])
    xx, xy = np.stack([a * X[i].T @ X[i] for a, i in zip(w, part)]), np.stack([a * X[i].T @ y[i] for a, i in zip(w, part)])
    A = np.linalg.pinv(xx.sum(0))
    beta, without = A @ xy.sum(0), np.stack([np.linalg.pinv(xx.sum(0) - xx[g]) @ (xy.sum(0) - xy[g]) for g in range(G)])
    se = np.sqrt((G - 1) / G * ((without - beta) ** 2).sum(0))                                      # CV3
    r2 = np.mean([1 - ((y[i] - X[i] @ without[g]) ** 2).sum() / (y[i] ** 2).sum() for g, i in enumerate(part)])
    # restricted wild cluster bootstrap of "no effect", one driver at a time
    rng, p = np.random.default_rng(0), np.ones(K)
    v = rng.choice([-1., 1.], (draws, G)) if G > 12 else rng.choice([*np.sqrt([.5, 1, 1.5]), *-np.sqrt([.5, 1, 1.5])], (draws, G))
    for j in range(K):
        keep = np.arange(K) != j
        null = np.zeros(K)
        null[keep] = np.linalg.pinv(xx.sum(0)[np.ix_(keep, keep)]) @ xy.sum(0)[keep]
        size = lambda shift, score: np.abs(shift) / np.sqrt((score ** 2).sum(-1))
        u, a = xy - xx @ null, xx @ A[j]
        move = v @ (u @ A)
        p[j] = (size(move[:, j], v * (u @ A[j]) - move @ a.T) >= size(beta[j], (xy - xx @ beta) @ A[j])).mean()
    # how much each city weighs in each effect: the variation of a driver that the other drivers do not explain
    lone = np.stack([np.einsum("ij,jk,ik->i", A, xx[g], A) for g in range(G)]) / np.diag(A)
    alone = np.stack([np.linalg.pinv(xx[g]) @ xy[g] for g in range(G)])
    has = np.stack([np.diag(q) for q in xx]) > 1e-9
    return dict(beta=beta, se=se, p=p, r2=r2, G=G, n=int(rows.sum()), without=without, cities=1 / (lone ** 2).sum(0), same=((np.sign(alone) == np.sign(beta)) & has).sum(0), of=has.sum(0))


def poisson(X, rows=ALL):
    """Floor area = footprint x exp(level of the city + drivers): keeps each city's average number of floors without a scaling factor."""
    code, y, foot, beta = pd.factorize(city[rows])[0], b.gfa[rows].to_numpy(), b.foot[rows].to_numpy(), np.zeros(X.shape[1])
    for _ in range(50):
        mu = foot * np.exp(X[rows] @ beta)
        mu *= (np.bincount(code, y) / np.bincount(code, mu))[code]
        Z = X[rows] - (np.stack([np.bincount(code, mu * c) for c in X[rows].T], 1) / np.bincount(code, mu)[:, None])[code]
        step = np.linalg.pinv(Z.T @ (mu[:, None] * Z)) @ (Z.T @ (y - mu))
        beta += step
        if np.abs(step).max() < 1e-8:
            return beta


pc = lambda beta, drivers=MAIN: 100 * np.expm1(np.asarray(beta)[..., :len(drivers)] * [CHANGE[k][1] for k in drivers])      # log effect to %
X, out = design(MAIN), []
for sample, rows in {"all cities": ALL, "mostly recorded floors": RECORDED}.items():
    for outcome, y in Y.items():
        f = fit(X, y, rows)
        reach, n = student.ppf(.975, f["G"] - 1) * f["se"], len(MAIN)
        (low, high), left_out = np.sort([pc(f["beta"] - reach), pc(f["beta"] + reach)], 0), pc(f["without"])
        t = pd.DataFrame({"effect %": pc(f["beta"]), "low": low, "high": high, "P": f["p"][:n], "lowest without one city": left_out.min(0),
                          "highest": left_out.max(0), "effective cities": f["cities"][:n],
                          "same sign": [f"{i} of {j}" for i, j in zip(f["same"][:n], f["of"][:n])]}, index=[CHANGE[d][0] for d in MAIN])
        if outcome == "floors":
            print(f"\nFLOORS, {sample}: {f['G']} city sets, {f['n']:,} hexagons, R2 in cities not seen {f['r2']:.2f}\n{t.round(2).to_string()}")
        out.append(t.assign(sample=sample, outcome=outcome, driver=MAIN, r2_unseen=f["r2"]))
out = pd.concat(out)
print("\nFLOOR AREA = FLOORS + COVERAGE, all cities, effect in %\n" + out[out["sample"] == "all cities"].pivot(index="driver", columns="outcome", values="effect %").loc[MAIN].round(1).to_string())

swap = ["jobs within 15 min" if k == "access to jobs" else k for k in MAIN]
f = {"main equation": fit(X, Y["floors"]), "without the wider area": fit(design(MAIN, False), Y["floors"]), "every city counts the same": fit(X, Y["floors"], equal=True), "mostly recorded floors": fit(X, Y["floors"], RECORDED)}
other = pd.DataFrame({k: pc(v["beta"]) for k, v in f.items()} | {"Poisson": pc(poisson(X))}, index=MAIN)
g = fit(design(swap), Y["floors"])
other["jobs within 15 min instead"] = pc(g["beta"], swap)
print("\nFLOORS, OTHER CHOICES, effect in %\n" + other.round(1).to_string())
print("\nR2 for floors in cities not seen: " + ", ".join(f"{k} {v['r2']:.3f}" for k, v in (f | {"jobs within 15 min instead": g, "minutes to main centre alone": fit(design(MAIN[:1]), Y["floors"])}).items()))
out.to_csv(OUT / "height_drivers.csv", index=False)
