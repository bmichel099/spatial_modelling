"""Do the drivers of density work differently where planning rules bind less?

LIGHT: major cities where published studies find that rules shape what is built less than elsewhere (docs/cities_v20.md, section 1).

effects   every effect in the lightly regulated cities and in the others, and whether the difference is larger than chance (one regression
          in which every weight may differ between the two groups; errors clustered on ~36 km2 areas)
chance    the same comparison with one figure per city: how often would six cities drawn at random differ as much from the rest? Stricter,
          because cities differ for many reasons and only six are in the group (the four Dutch cities count as one)
fit       how much of the density differences within a city the variables explain, and the typical error for 70 ha sites, in both groups
transfer  sites of one group predicted from the cities of the other group only

Run (under a minute): python3 checks/regulation.py     -> data/out/regulation.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model_v20 as m  # noqa: E402

LIGHT = ["houston", "santiago", "istanbul", "bangkok", "cairo", "dhaka"]
b, city, x = m.b, m.city, {v: m.terms(v) for v in (0, 8)}
light = np.isin(city, LIGHT)
VERSIONS = {"map": m.MAP, "masterplan": m.MASTERPLAN}


def effects(names):
    X = m.within(x[0][names])
    Z = np.c_[X, X * light[:, None]]                                    # second half: how much the lightly regulated cities differ
    bread = np.linalg.inv(Z.T @ Z)
    w = bread @ Z.T @ m.within(m.y)
    score = pd.DataFrame(Z * (m.within(m.y) - Z @ w)[:, None]).groupby(b.r6.to_numpy()).sum().to_numpy()
    V = bread @ (score.T @ score) @ bread * len(score) / (len(score) - 1)
    n, out = len(names), {}
    for j, k in enumerate(names):
        size = m.CHANGE.get(k, ("", 1.))[1]
        pc = lambda v: round(100 * float(np.expm1(v * size)), 1)
        both = np.zeros(2 * n)
        both[[j, n + j]] = 1
        se = np.sqrt(both @ V @ both)
        out[k] = {"others %": pc(w[j]), "light %": pc(w[j] + w[n + j]), "light low": pc(w[j] + w[n + j] - 1.96 * se), "light high": pc(w[j] + w[n + j] + 1.96 * se),
                  "difference, t": round(float(w[n + j] / np.sqrt(V[n + j, n + j])), 1)}
    return out


def chance(names, draws=20_000):
    w = {}
    for k in np.unique(city):                                           # every city on its own; a variable it does not have is left out
        r = city == k
        have = [n for n in names if m.within(x[0][n], r).std() > 1e-3]
        w[k] = m.fit(x[0], have, r)
    w = pd.DataFrame(w).T
    w = w.groupby(w.index.map(m.SET_OF)).mean()
    group, rng, out = w.index.isin([m.SET_OF[k] for k in LIGHT]), np.random.default_rng(0), {}
    for n in names:
        v = w[n].dropna()
        g = group[w[n].notna()]
        gap = lambda pick: v.to_numpy() @ (pick / g.sum() - ~pick / (~g).sum()).T
        random = gap(rng.permuted(np.tile(g, (draws, 1)), axis=1))
        size = m.CHANGE.get(n, ("", 1.))[1]
        pc = lambda z: round(100 * float(np.expm1(z * size)), 1)
        out[n] = {"average light %": pc(v[g].mean()), "average others %": pc(v[~g].mean()), "cities": f"{g.sum()} / {(~g).sum()}", "random groups differ as much": round(float((abs(random) >= abs(gap(g))).mean()), 3)}
    return out


def by_group(v):
    v = pd.Series(v)
    return {name: round(m.over_cities(v[pick]), 3) for name, pick in (("light", v.index.isin(LIGHT)), ("others", ~v.index.isin(LIGHT)))}


def fit(names):
    explained = {}
    for k in np.unique(city):                                           # the city on its own
        r = city == k
        have = [n for n in names if m.within(x[0][n], r).std() > 1e-6]
        y, p = m.within(m.y, r), m.within(x[0][have], r) @ m.fit(x[0], have, r).to_numpy()
        explained[k] = 1 - ((y - p) ** 2).sum() / (y ** 2).sum()
    a = m.accuracy(m.held_out(x, names, 8), "70 ha")["by_city"]
    copy = m.accuracy(b["ctx8"], "70 ha")["by_city"]
    return {"explained within the city, 9 ha": by_group(explained), "typical error, 70 ha": by_group({k: v["median_error"] for k, v in a.items()}),
            "R2, 70 ha": by_group({k: v["r2"] for k, v in a.items()}), "typical error of copying the surroundings": by_group({k: v["median_error"] for k, v in copy.items()})}


def transfer(names):
    p = np.where(light, x[8][names] @ m.fit(x[0], names, ~light), x[8][names] @ m.fit(x[0], names, light))
    return {"typical error, 70 ha, learned from the other group": by_group({k: v["median_error"] for k, v in m.accuracy(p, "70 ha")["by_city"].items()})}


if __name__ == "__main__":
    out = {}
    for version, names in VERSIONS.items():
        e = effects(names)
        c = chance(names)
        out[version] = {"effects": e, "chance": c, **fit(names), **transfer(names)}
        print(f"\n{version}\n{pd.DataFrame(e).T.to_string()}\n\n{pd.DataFrame(c).T.to_string()}")
        for k, v in out[version].items():
            if k not in ("effects", "chance"):
                print(f"{k:60s} {v}")
    (m.OUT / "regulation.json").write_text(json.dumps(out, indent=1, default=float))
