"""One multiplier per driver for all cities: how much do cities really differ, and would their own multipliers predict better?

spread    the regression in every city alone; how much of the difference between cities is real and how much is chance
          (random-effects meta-analysis: DerSimonian and Laird 1986, https://doi.org/10.1016/0197-2456(86)90046-2), and the range to
          expect in a city that is not in the data (Higgins et al. 2009, https://doi.org/10.1111/j.1467-985X.2008.00552.x)
accuracy  empty ~70 ha sites in areas the model has not seen, with: one multiplier for all cities (in use), each city's own, a
          mix that trusts a city's own data more the more it has (partial pooling), and one per world region
plan      what the choice means for an example masterplan in each city

Run: python3 checks/city_multipliers.py [spread|accuracy|plan ...]     -> data/out/city_multipliers_<part>.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model_v20 as m

VERSIONS = {"map": m.MAP, "masterplan": m.MASTERPLAN}
REGION = {"Europe": ["amsterdam", "rotterdam", "den_haag", "utrecht", "london", "prague", "rome"], "Middle East": ["dubai", "riyadh", "cairo", "istanbul"],
          "Asia": ["kuala_lumpur", "manila", "singapore", "seoul", "tokyo", "bangkok", "dhaka"], "Americas": ["new_york", "houston", "sao_paulo", "santiago"],
          "other": ["sydney", "nairobi"]}
region_of = {c: r for r, cs in REGION.items() for c in cs}
b, city, x = m.b, m.city, {v: m.terms(v) for v in (0, 8)}
CITIES = sorted(set(city))


def alone(names, k, rows):
    """Weights of one city from its own hexagons, with their covariance clustered on ~5 km2 areas. A city without trams has no tram weight."""
    r = rows & (city == k)
    have = [n for n in names if m.within(x[0][n], r).std() > 1e-3]
    X, w = m.within(x[0][have], r), m.fit(x[0], have, r)
    s = pd.DataFrame(X * (m.within(m.y, r) - X @ w.to_numpy())[:, None]).groupby(b.r7.to_numpy()[r]).sum().to_numpy()
    bread = np.linalg.inv(X.T @ X)
    return w, pd.DataFrame(bread @ (s.T @ s) @ bread * len(s) / (len(s) - 1), have, have)


def meta(w, v):
    """DerSimonian-Laird: average over cities, its standard error, real spread between cities (sd) and share of the spread that is real."""
    a = 1 / v
    fixed, k = (a * w).sum() / a.sum(), len(w)
    q = (a * (w - fixed) ** 2).sum()
    tau2 = max(0, (q - (k - 1)) / (a.sum() - (a ** 2).sum() / a.sum()))
    a = 1 / (v + tau2)
    return (a * w).sum() / a.sum(), a.sum() ** -.5, tau2 ** .5, max(0, 1 - (k - 1) / q) if q else 0


def cities_alone(names, rows):
    own = {k: alone(names, k, rows) for k in CITIES}
    t = {n: meta(np.array([w[n] for w, _ in own.values() if n in w]), np.array([v.loc[n, n] for w, v in own.values() if n in w])) for n in names}
    return own, pd.DataFrame(t, index=["average", "se", "spread", "real_share"]).T


def mixed(own, t, names):
    """Partial pooling: each city's weights drawn towards the average of all cities, more so where its own data say little."""
    out = {}
    for k, (w, V) in own.items():
        have, full = list(w.index), t.average.copy()
        T = np.diag(t.spread[have] ** 2)
        full[have] += T @ np.linalg.solve(T + V.to_numpy(), (w - t.average[have]).to_numpy())
        out[k] = full
    return out


def percent(names, w):
    return 100 * np.expm1(w * pd.Series({n: m.CHANGE[n][1] if n in m.CHANGE else np.nan for n in names}))


def spread():
    from scipy.stats import t as student
    out = {}
    for name, names in VERSIONS.items():
        own, t = cities_alone(names, np.ones(len(b), bool))
        n = pd.Series({v: sum(v in w for w, _ in own.values()) for v in names})
        half = np.array([student.ppf(.9, max(k - 2, 1)) for k in n]) * np.hypot(t.spread, t.se)
        shown = [v for v in names if v in m.CHANGE]
        r = pd.DataFrame({"one for all, %": percent(names, m.fit(x[0], names)), "average city, %": percent(names, t.average), "8 of 10 new cities from": percent(names, t.average - half),
                          "to": percent(names, t.average + half), "share of the spread that is real, %": 100 * t.real_share, "cities": n}).loc[shown]
        by = pd.DataFrame({k: percent(names, w.reindex(names)) for k, w in {k: w for k, (w, _) in own.items()}.items()}).loc[shown]
        print("\n" + name, "\n", r.round(1).to_string(), "\n", by.round(0).T.to_string())
        out[name] = {"summary": r.round(2).to_dict("index"), "by city, own data only": by.round(1).to_dict()}
    return out


def accuracy():
    out, folds, sites = {}, m.area_folds(), None
    for name, names in VERSIONS.items():
        p = {k: np.zeros(len(b)) for k in ("one for all cities (in use)", "each city its own", "partial pooling", "one per world region")}
        for f in range(m.FOLDS):
            train, test = folds != f, folds == f
            common = m.fit(x[0], names, train)
            own, t = cities_alone(names, train)
            mix = mixed(own, t, names)
            for k in CITIES:
                r = test & (city == k)
                X = x[8].loc[r, names].to_numpy()
                region = np.isin(city, REGION[region_of[k]])
                p["one for all cities (in use)"][r] = X @ common
                p["each city its own"][r] = X @ own[k][0].reindex(names).fillna(common)
                p["partial pooling"][r] = X @ mix[k]
                p["one per world region"][r] = X @ m.fit(x[0], names, train & region)
        first = None
        for label, q in p.items():
            s = m.sites(q, "70 ha")
            e = np.log(s.pred / s.obs)
            loss = pd.DataFrame({"block": s.block, "loss": e ** 2 / e.groupby(s.city).transform("size")})
            first = loss if first is None else first
            d = (loss.loss - first.loss).groupby(loss.block).sum()
            a = m.accuracy(q, "70 ha")
            by = {k: round(v["median_error"], 3) for k, v in a["by_city"].items()}
            out[f"{name}, {label}"] = r = {"typical error": a["mean"]["median_error"], "r2": a["mean"]["r2"], "squared error, change %": float(100 * d.sum() / first.loss.sum()),
                                           "standard error": float(100 * np.sqrt(len(d)) * d.std() / first.loss.sum()), "by city": by, "r2 by city": {k: round(v["r2"], 3) for k, v in a["by_city"].items()}}
            print(f"{name:11s} {label:30s} typical error {r['typical error']:.3f} | R2 {r['r2']:.3f} | squared error {r['squared error, change %']:+.1f}% (se {r['standard error']:.1f})", flush=True)
        a = pd.DataFrame({l: out[f"{name}, {l}"]["r2 by city"] for l in p})
        print(a.to_string(), "\n better with their own:", int((a["each city its own"] > a["one for all cities (in use)"] + .001).sum()), "| with partial pooling:", int((a["partial pooling"] > a["one for all cities (in use)"] + .001).sum()))
    return out


def plan():
    """A masterplan with a metro station at 400 m, 50% more junctions, 8 stops instead of 4 and a centre."""
    names = m.MASTERPLAN
    own, t = cities_alone(names, np.ones(len(b), bool))
    levers = ["metro station", "junction density", "stops within 800 m", "centre"]
    size = pd.Series({n: m.CHANGE[n][1] for n in levers})
    gain = np.log1p(pd.read_csv(Path(__file__).with_name("centre_premium_by_city.csv"), index_col=0).extra_gfa)
    common, mix = m.fit(x[0], names), mixed(own, t, names)
    times = lambda w: float(np.exp((w[levers] * size).sum()))
    r = pd.DataFrame({k: {"one for all": times(common), "as in use: centre by city": times(pd.concat([common.drop("centre"), pd.Series({"centre": gain[k]})])),
                          "partial pooling": times(mix[k]), "own data only": times(own[k][0].reindex(names).fillna(common))} for k in CITIES}).T
    print(r.round(2).to_string(), "\n", r.describe().round(2).to_string())
    return r.round(3).to_dict("index")


if __name__ == "__main__":
    for part in sys.argv[1:] or ("spread", "accuracy", "plan"):
        (m.OUT / f"city_multipliers_{part}.json").write_text(json.dumps(globals()[part](), indent=1))
