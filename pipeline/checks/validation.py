"""Do the published accuracy and the choice of drivers hold up? All figures: empty ~70 ha sites, average over cities.

folds    other random divisions into training and test areas
gap      a 1.4 km gap between training and test areas, so no training hexagon has a test hexagon in its surroundings
         (Roberts et al. 2017, https://doi.org/10.1111/ecog.02881)
weights  every city counts equally in training, whatever its size
linear   an ordinary regression with city effects on the same inputs, as a benchmark; its coefficients come with standard
         errors clustered on the ~36 km2 areas
drivers  the model without one driver or group at a time
shorter  the model without several drivers at once, also for unseen cities
position accuracy near the centre, in between and at the edge of the city, where the practice plans
fairness observed against predicted, by how dense the model expects a site to be compared with its surroundings

Run: python3 checks/validation.py [folds|gap|weights|linear|drivers|shorter|position|fairness ...]     -> data/out/validation.json
"""
import json
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m

FILE = m.OUT / "validation.json"
SIZE, VIEW = "70 ha", 8
b, city = m.b, m.city


def one(job):
    """Fit on the training hexagons of one fold and predict its test hexagons."""
    test, train, names, weight, linear = job
    if not linear:
        return sum(m.predict(m.fit(train, names, weight), test, VIEW))
    x, t = b.ctx0 - m.city_mean(b.ctx0, train), m.y - m.city_mean(m.y, train)
    slope = (x * t)[train].sum() / (x * x)[train].sum()
    rest = m.y - slope * b.ctx0
    rest = (rest - m.city_mean(rest, train))[train]
    X, V = m.inputs(train, 0, names), m.inputs(test, VIEW, names)
    fill, mean, sd = X.median(), X.mean(), X.std()
    add = lambda d: np.c_[np.ones(len(d)), (d.fillna(fill) - mean) / sd]
    return slope * b.loc[test, f"ctx{VIEW}"].to_numpy() + add(V) @ np.linalg.lstsq(add(X), rest, rcond=None)[0]


def out_of_fold(variants):
    """variants: name -> dict(folds, names, gap, weight, linear). Returns name -> accuracy."""
    jobs, where = [], []
    for name, v in variants.items():
        folds = v.get("folds", m.area_folds())
        for k in np.unique(folds):
            test = folds == k
            train = ~test & ~near(test) if v.get("gap") else ~test
            jobs.append((test, train, v.get("names", m.INPUTS), v.get("weight"), v.get("linear", False)))
            where.append((name, test))
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        done = list(ex.map(one, jobs))
    pred = {name: np.zeros(len(b)) for name in variants}
    for (name, test), p in zip(where, done):
        pred[name][test] = p
    out = {}
    for name, p in pred.items():
        a = m.accuracy(p, SIZE)
        out[name] = {"typical_error": a["mean"]["median_error"], "r2": a["mean"]["r2"], "fairness": a["fairness"]}
        print(f"{name:52s} typical error {a['mean']['median_error']:.3f} | R2 {a['mean']['r2']:.3f} | fairness {a['fairness']:.2f}", flush=True)
    return out


def near(test):
    ring = set().union(*(h3.grid_disk(x, max(m.RINGS)) for x in b.r9[test]))
    return b.r9.isin(ring).to_numpy()


def without(*drop):
    return [k for k in m.INPUTS if k.removeprefix("dif_") not in drop]


def folds():
    return out_of_fold({f"division into areas {s}": {"folds": m.area_folds(s)} for s in range(5)})


def gap():
    return out_of_fold({"published division": {}, "with a 1.4 km gap": {"gap": True}})


def weights():
    size = b.groupby("city").r9.transform("size").to_numpy()
    return out_of_fold({"every city weighs the same": {"weight": 1 / size * size.mean()}})


def linear():
    out = out_of_fold({"ordinary regression, same inputs": {"linear": True}})
    names = ["ctx"] + m.DRIVERS
    X = m.inputs(slice(None), 0, names)
    X = X.fillna(X.median())
    X = X.apply(lambda v: v - v.groupby(city).transform("mean"))
    X, t = (X / X.std()).to_numpy(), (m.y - m.city_mean(m.y)).to_numpy()
    bread = np.linalg.inv(X.T @ X)
    beta = bread @ (X.T @ t)
    e = t - X @ beta
    score = pd.DataFrame(X * e[:, None]).groupby(b.r6.to_numpy()).sum().to_numpy()
    g = len(score)
    se = np.sqrt(np.diag(bread @ (score.T @ score) @ bread * g / (g - 1)))
    vif = np.diag(np.linalg.inv(np.corrcoef(X.T)))
    T = pd.DataFrame({"effect of 1 sd": np.expm1(beta), "t": beta / se, "overlap (VIF)": vif}, index=[m.LABEL[k] for k in names])
    print(f"\n{g} clusters, R2 within cities {1 - (e**2).sum() / (t**2).sum():.2f}\n{T.round(2).to_string()}")
    return out | {"coefficients": T.round(4).to_dict("index")}


def drivers():
    v = {"all drivers": {}}
    v |= {f"without {m.LABEL[k]}": {"names": without(k)} for k in m.DRIVERS}
    v |= {f"without group {g.lower()}": {"names": without(*names)} for g, names in m.GROUPS.items() if len(names) > 1}
    return out_of_fold(v)


def shorter():
    """Would an even shorter list do? Two divisions into areas, and cities the model has never seen."""
    drop = {"all drivers": [], "without water and parks": ["d_water_km", "d_park_km"], "without main roads within 800 m": ["main_road_800"],
            "only surroundings and amenities": list(m.SITE_DRIVERS)}
    tests = {"areas 0": m.area_folds(0), "areas 1": m.area_folds(1), "new city": city}
    return out_of_fold({f"{d}, {t}": {"names": without(*names), "folds": f} for d, names in drop.items() for t, f in tests.items()})


def predicted(folds):
    """Prediction for every hexagon by a model that did not see its fold."""
    jobs = [(folds == k, folds != k, m.INPUTS, None, False) for k in np.unique(folds)]
    pred = np.zeros(len(b))
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        for (test, *_), p in zip(jobs, ex.map(one, jobs)):
            pred[test] = p
    return pred


def position():
    """Thirds of each city's sites by distance to the centre."""
    out = {}
    for name, pred in (("area not seen", predicted(m.area_folds())), ("city not seen", predicted(city)), ("surroundings only", b[f"ctx{VIEW}"].to_numpy())):
        s = m.sites(pred, SIZE)
        s["d"] = s.site.map(b.groupby("r8").rel_d_centre.mean())
        s["where"] = pd.cut(s.groupby("city").d.rank(pct=True), [0, 1 / 3, 2 / 3, 1], labels=["centre", "between", "edge"])
        s["error"], s["o"], s["p"] = (s.pred / s.obs - 1).abs(), np.log(s.obs / s.area), np.log(s.pred / s.area)
        by = s.groupby(["city", "where"], observed=True)
        t = pd.DataFrame({"typical_error": by.error.median(), "level": by.pred.sum() / by.obs.sum(), "r2": by.apply(lambda g: m.r2(g.o, g.p))})
        mean = t.groupby("where", observed=True).mean().round(3)
        out[name] = mean.to_dict("index") | {"edge_by_city": t.xs("edge", level="where").round(3).to_dict("index")}
        print(f"{name}\n{mean.to_string()}")
    return out


def fairness():
    cut = [0, .1, .25, .5, .75, .9, .95, .99, 1]
    s = m.sites(predicted(m.area_folds()), SIZE)
    s["p"], s["o"] = np.log(s.pred / s.area) - s.ctx, np.log(s.obs / s.area) - s.ctx
    t = s.groupby(pd.qcut(s.p, cut)).agg(sites=("n", "size"), obs=("obs", "sum"), pred=("pred", "sum"), p=("p", "median"), o=("o", "median"))
    T = pd.DataFrame({"sites": t.sites, "predicted x surroundings": np.exp(t.p), "observed x surroundings": np.exp(t.o), "observed / predicted GFA": t.obs / t.pred}).round(2)
    picked = float((s.pred / s.obs)[s.o > np.log(2)].median())
    print(T.to_string(), f"\npicked on the outcome (at least 2x the surroundings): predicted / observed {picked:.2f}")
    return {"bins": T.reset_index(drop=True).to_dict("records"), "picked_on_outcome": picked}


if __name__ == "__main__":
    out = json.loads(FILE.read_text()) if FILE.exists() else {}
    for name in sys.argv[1:] or ("folds", "gap", "weights", "linear", "drivers", "shorter", "position", "fairness"):
        out[name] = globals()[name]()
        FILE.write_text(json.dumps(out, indent=1))
