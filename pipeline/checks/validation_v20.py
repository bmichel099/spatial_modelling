"""The regression of v1.6 to v2.0 (model_v20.py): does the published accuracy hold up, and what does one regression give up? All figures: empty ~70 ha sites, average over cities.

folds    other random divisions into training and test areas
gap      a 1.4 km gap between training and test areas, so no training hexagon has a test hexagon in its surroundings
         (Roberts et al. 2017, https://doi.org/10.1111/ecog.02881)
weights  every city counts equally in training, whatever its size; and the four Dutch cities left out
drivers  the model without one variable or group at a time
trees    the same variables in more flexible models: a sum of curves (one variable per tree) and the tree model of v1.5; for all
         sites and for the densest, the least dense and those much denser than their surroundings
position accuracy near the centre, in between and at the edge of the city
fairness observed against predicted, by how dense the model expects a site to be compared with its surroundings

Run: python3 checks/validation_v20.py [folds|gap|weights|drivers|trees|position|fairness ...]     -> data/out/validation_v20.json
"trees" takes about 2 minutes, the others seconds.
"""
import json
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model_v20 as m
import tree_model as tm

FILE = m.OUT / "validation_v20.json"
SIZE, VIEW = "70 ha", 8
b, city, x = m.b, m.city, {v: m.terms(v) for v in (0, VIEW)}


def report(name, p):
    a = m.accuracy(p, SIZE)
    print(f"{name:52s} typical error {a['mean']['median_error']:.3f} | R2 {a['mean']['r2']:.3f} | fairness {a['fairness']:.2f}", flush=True)
    return {"typical_error": a["mean"]["median_error"], "r2": a["mean"]["r2"], "fairness": a["fairness"]}


def folds():
    return {f"division {s}": report(f"division into areas {s}", m.held_out(x, m.MAP, VIEW, m.area_folds(s))) for s in range(5)}


def gap():
    fold, p = m.area_folds(), np.zeros(len(b))
    for k in np.unique(fold):
        test = fold == k
        ring = set().union(*(h3.grid_disk(c, max(m.RINGS)) for c in b.r9[test]))
        p[test] = x[VIEW].loc[test, m.MAP].to_numpy() @ m.fit(x[0], m.MAP, ~test & ~b.r9.isin(ring).to_numpy())
    return {"published division": report("published division", m.held_out(x, m.MAP, VIEW)), "with a 1.4 km gap": report("with a 1.4 km gap", p)}


def weights():
    fold, region, out = m.area_folds(), pd.Series(city).map(m.SET_OF), {}
    equal = {k: 1 / v.groupby(v).transform("size").to_numpy() for k, v in (("every city", pd.Series(city)), ("every city, the Dutch as one", region))}
    ways = {"every hexagon weighs the same (the tool)": np.ones(len(b)), **{f"{k} weighs the same": v for k, v in equal.items()}, "without the Dutch cities": (region != "nl").to_numpy(float)}
    for version, names in (("map", m.MAP), ("masterplan", m.MASTERPLAN)):
        for how, w in ways.items():
            p = np.zeros(len(b))
            for k in np.unique(fold):
                p[fold == k] = x[VIEW].loc[fold == k, names].to_numpy() @ m.fit(x[0], names, fold != k, w)
            out[f"{version}, {how}"] = report(f"{version}, {how}", p) | {"weights": m.fit(x[0], names, weight=w).round(3).to_dict()}
    print(pd.DataFrame({k: v["weights"] for k, v in out.items() if k.startswith("map")}).round(2).to_string())
    return out


def drivers():
    drop = {"nothing": []} | {k: [k] for k in m.SITE} | {g.lower(): v for g, v in m.GROUPS.items() if len(v) > 1}
    lists = {"map": m.MAP, "masterplan": m.MASTERPLAN}
    return {version: {f"without {k}": report(f"{version}, without {k}", m.held_out(x, [n for n in names if n not in v], VIEW)) for k, v in drop.items() if set(v) <= set(names)}
            for version, names in lists.items()}


def flexible(job):
    """Held-out prediction of the tree model, or of the same with one variable per tree: a sum of curves, no interplay."""
    test, curves = job
    if not curves:
        return sum(tm.predict(tm.fit(~test), test, VIEW))
    slope, _ = tm.fit(~test)
    rest = m.y - slope * b.ctx0
    rest = (rest - m.city_mean(rest, ~test))[~test]
    t = lgb.LGBMRegressor(**tm.TREES | dict(num_leaves=2, n_estimators=1500, learning_rate=.06), n_jobs=1).fit(tm.inputs(~test, 0), rest)
    return slope * b.loc[test, f"ctx{VIEW}"].to_numpy() + t.predict(tm.inputs(test, VIEW))


def trees():
    out, fold = {}, m.area_folds()
    p = {"one regression (the tool)": m.held_out(x, m.MAP, VIEW), "a sum of curves": np.zeros(len(b)), "decision trees (v1.5)": np.zeros(len(b))}
    jobs = [(fold == k, c) for c in (True, False) for k in np.unique(fold)]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        for (test, curves), q in zip(jobs, ex.map(flexible, jobs)):
            p["a sum of curves" if curves else "decision trees (v1.5)"][test] = q
    for name, q in p.items():
        s = m.sites(q, SIZE)
        dens, ratio = s.obs / s.area, s.pred / s.obs
        rank = dens.groupby(s.city).rank(pct=True)
        kinds = {"densest tenth": rank > .9, "least dense tenth": rank <= .1, "1.5 times denser than the surroundings, or more": dens / np.exp(s.ctx) > 1.5}
        out[name] = report(name, q) | {k: {"predicted / observed": float(ratio[i].median()), "typical error": float((ratio - 1).abs()[i].median()), "sites": int(i.sum())} for k, i in kinds.items()}
        out[name]["by city"] = (ratio - 1).abs().groupby(s.city).median().round(3).to_dict()
        print("   ", {k: round(out[name][k]["predicted / observed"], 2) for k in kinds}, out[name]["by city"])
    best, base = out["decision trees (v1.5)"]["r2"], m.accuracy(b[f"ctx{VIEW}"], SIZE)["mean"]["r2"]
    r = out["one regression (the tool)"]["r2"]
    out["share of what the trees capture"] = {"of all variation": r / best, "of the gain on copying the surroundings": (r - base) / (best - base)}
    print(out["share of what the trees capture"])
    return out


def position():
    """Thirds of each city's sites by distance to the centre."""
    out = {}
    for name, p in (("area not seen", m.held_out(x, m.MAP, VIEW)), ("city not seen", m.held_out(x, m.MAP, VIEW, city)), ("surroundings only", b[f"ctx{VIEW}"].to_numpy())):
        s = m.sites(p, SIZE)
        s["d"] = s.site.map(b.groupby("r8").rel_d_centre.mean())
        s["where"] = pd.cut(s.groupby("city").d.rank(pct=True), [0, 1 / 3, 2 / 3, 1], labels=["centre", "between", "edge"])
        s["error"], s["o"], s["p"] = (s.pred / s.obs - 1).abs(), np.log(s.obs / s.area), np.log(s.pred / s.area)
        by = s.groupby(["city", "where"], observed=True)
        t = pd.DataFrame({"typical_error": by.error.median(), "level": by.pred.sum() / by.obs.sum(), "r2": by.apply(lambda g: m.r2(g.o, g.p))})
        mean = t.groupby("where", observed=True).agg(lambda v: m.over_cities(v.droplevel("where"))).round(3)
        out[name] = mean.to_dict("index") | {"edge_by_city": t.xs("edge", level="where").round(3).to_dict("index")}
        print(f"{name}\n{mean.to_string()}")
    return out


def fairness():
    cut = [0, .1, .25, .5, .75, .9, .95, .99, 1]
    s = m.sites(m.held_out(x, m.MAP, VIEW), SIZE)
    s["p"], s["o"] = np.log(s.pred / s.area) - s.ctx, np.log(s.obs / s.area) - s.ctx
    t = s.groupby(pd.qcut(s.p, cut)).agg(sites=("n", "size"), obs=("obs", "sum"), pred=("pred", "sum"), p=("p", "median"), o=("o", "median"))
    T = pd.DataFrame({"sites": t.sites, "predicted x surroundings": np.exp(t.p), "observed x surroundings": np.exp(t.o), "observed / predicted GFA": t.obs / t.pred}).round(2)
    print(T.to_string())
    return {"bins": T.reset_index(drop=True).to_dict("records")}


if __name__ == "__main__":
    out = {}
    for name in sys.argv[1:] or ("folds", "gap", "weights", "drivers", "trees", "position", "fairness"):
        out[name] = globals()[name]()
        FILE.write_text(json.dumps((json.loads(FILE.read_text()) if FILE.exists() else {}) | out, indent=1))
