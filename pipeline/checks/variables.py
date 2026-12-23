"""Which variables determine density, by how much, and do they overlap? The aim is the shortest list that predicts as well.

part "overlap"     how much of each variable the others already say (variance inflation factor, VIF; above 5 is usually called a
                   problem), and the strongest pairs, within cities; for the fourteen variables of v1.4 and for today's list
part "forms"       the fourteen variables entered in fewer ways: own value and difference from the surroundings, or one of the two;
                   with and without the density of the surroundings
part "backward"    start from the fourteen and drop the variable that matters least, one at a time (with both its forms)
part "shortlist"   today's list against the fourteen and against near alternatives; areas not seen (add "city": cities not seen)
part "regression"  the tool's model (model.py): what each group of variables adds, and the effect of every variable
part "additions"   does the list hold for the regression? Each dropped variable added, and street layout measured in other ways
All parts but the last two use the tree model (tree_model.py), in use when the list was cut.
All tests: empty ~70 ha sites in areas the model has not seen, average over cities. A longer list is kept only if it is better by
more than one standard error over the ~36 km2 areas (one-standard-error rule, Breiman et al. 1984).
Run: python3 checks/variables.py overlap | forms | backward | shortlist | shortlist city | regression | additions
Output: data/out/variables_<part>.json. "backward" takes about 9 minutes, "shortlist city" 3, the others 1 to 2.
"""
import json
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model_v20 as m
import tree_model as tm

b, city, folds = m.b, m.city, m.area_folds()
FOURTEEN = [*tm.DRIVERS, *m.TESTED]                                             # v1.4, with the density of the surroundings


def one(job):
    test, names, surroundings = job[0], list(job[1]), job[2]
    if surroundings:
        return sum(tm.predict(tm.fit(~test, names), test, 8))
    import lightgbm as lgb                                                    # no baseline: the drivers alone
    rest = (m.y - m.city_mean(m.y, ~test))[~test]
    trees = lgb.LGBMRegressor(**tm.TREES, n_jobs=1, monotone_constraints=[int("amen" in k) for k in names]).fit(tm.inputs(~test, 0, names), rest)
    return trees.predict(tm.inputs(test, 8, names))


def predictions(variants, folds=folds):
    """variants: name -> (inputs, use the density of the surroundings)"""
    groups = np.unique(folds)
    jobs = [(folds == k, *v) for v in variants.values() for k in groups]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        done = iter(list(ex.map(one, jobs)))
    out = {}
    for name in variants:
        p = np.zeros(len(b))
        for k in groups:
            p[folds == k] = next(done)
        out[name] = p
    return out


_site = b.groupby(["city", "r8"]).ngroup().to_numpy()
_first = pd.Series(range(len(b))).groupby(_site).first().to_numpy()
_enough = np.bincount(_site) >= 5
_city, _block = city[_first][_enough], b.r6.to_numpy()[_first][_enough]
_per_city = pd.Series(_city).groupby(_city).transform("size").to_numpy()
_obs = np.bincount(_site, b.gfa)[_enough]
_land = np.bincount(_site, m.area)[_enough]


def score(p):
    """Typical error, R2 (as in model.accuracy), and the squared log error of every site, each city counting the same."""
    pred = np.bincount(_site, m.to_gfa(p) * m.area / 1e4)[_enough]
    e, o = np.log(pred / _obs), pd.Series(np.log(_obs / _land))
    error = m.over_cities(pd.Series(np.abs(pred / _obs - 1)).groupby(_city).median())
    r2 = m.over_cities(1 - pd.Series(e ** 2).groupby(_city).sum() / ((o - o.groupby(_city).transform("mean")) ** 2).groupby(_city).sum())
    return error, r2, pd.DataFrame({"block": _block, "loss": e ** 2 / _per_city})


def worse(new, old):
    """Rise in error of the new list, in % of the error, and its standard error over areas."""
    d = (new.loss - old.loss).groupby(new.block).sum()
    return 100 * d.sum() / old.loss.sum(), 100 * np.sqrt(len(d)) * d.std() / old.loss.sum()


def overlap():
    out = {}
    for name, names in {"fourteen variables (v1.4)": ["ctx"] + FOURTEEN, "today": ["ctx"] + tm.DRIVERS}.items():
        X = tm.inputs(slice(None), 0, names)
        X = X.fillna(X.median())
        c = (X - X.groupby(city).transform("mean")).corr()
        vif = pd.Series(np.diag(np.linalg.inv(c.to_numpy())), [tm.LABEL[k] for k in names]).round(2)
        pairs = c.where(np.triu(np.ones(c.shape), 1).astype(bool)).stack()
        pairs = pairs.reindex(pairs.abs().sort_values(ascending=False).index)[:6].round(2)
        print(f"\n{name}\n{vif.to_string()}\n{pairs.to_string()}")
        out[name] = {"vif": vif.to_dict(), "pairs": {f"{i} ~ {j}": v for (i, j), v in pairs.items()}}
    return out


def compare(lists, folds=folds, first=None):
    """Score every list and compare it with the first (or with the one named by first(list))."""
    s, out = {k: score(p) for k, p in predictions(lists, folds).items()}, {}
    for k, (e, r, loss) in s.items():
        w = worse(loss, s[first(k) if first else next(iter(s))][2])
        out[k] = {"inputs": len(lists[k][0]), "typical error": e, "r2": r, "worse by %": w[0], "standard error": w[1]}
        print(f"{k:58s} {len(lists[k][0]):3d} inputs | typical error {e:.3f} | R2 {r:.3f} | squared error {w[0]:+.1f}% (se {w[1]:.1f})", flush=True)
    return out


def forms():
    dif = [f"dif_{k}" for k in FOURTEEN]
    return compare({"own value and difference": (both(FOURTEEN), True), "own value only": (["ctx"] + FOURTEEN, True), "difference only": (["ctx"] + dif, True),
                    "own value only, without density of the surroundings": (FOURTEEN, False)})


def shortlist(where="areas"):
    swap = lambda old, new: [k for k in tm.DRIVERS if k != old] + new
    lists = {"fourteen variables (v1.4)": FOURTEEN, "today": tm.DRIVERS, "main-road density instead of distance": swap("d_main_road_m", ["main_road_800"]),
             "street integration instead of junctions": swap("node_density_800", ["integ_800"]), "no main roads": swap("d_main_road_m", []),
             "only surroundings and amenities": ["amen"], "without amenities: fourteen": swap("amen", list(m.TESTED)), "without amenities: today": swap("amen", [])}
    return compare({k: (both(v), True) for k, v in lists.items()}, folds if where == "areas" else city,
                   lambda k: "without amenities: fourteen" if k.startswith("without") else "fourteen variables (v1.4)")


def both(names):
    names = list(names)
    return ["ctx"] + names + [f"dif_{k}" for k in names]


def backward():
    left, out = list(FOURTEEN), []
    first = now = score(predictions({"all": (both(left), True)})["all"])
    print(f"{len(left)} drivers | typical error {now[0]:.3f} | R2 {now[1]:.3f}", flush=True)
    while len(left) > 2:
        s = {k: score(p) for k, p in predictions({k: (both(x for x in left if x != k), True) for k in left}).items()}
        k = min(s, key=lambda x: s[x][2].loss.sum())
        step, total = worse(s[k][2], now[2]), worse(s[k][2], first[2])
        left.remove(k)
        now = s[k]
        out.append({"dropped": k, "left": len(left), "typical error": now[0], "r2": now[1], "step %": step[0], "step se": step[1], "total %": total[0], "total se": total[1]})
        print(f"- {k:18s} {len(left):2d} left | typical error {now[0]:.3f} | R2 {now[1]:.3f} | this step {step[0]:+.1f}% (se {step[1]:.1f}) | in all {total[0]:+.1f}% (se {total[1]:.1f})", flush=True)
    return out


def regression():
    """What each group of variables adds to the regression, and its effects with and without the ones that overlap most."""
    x, site, out = {v: m.terms(v) for v in (0, 8)}, list(m.SITE), {}
    lists = {"surroundings": [m.SURROUNDINGS], "+ stations, stops, junctions, main road": [m.SURROUNDINGS, *site], "+ centre (masterplan)": m.MASTERPLAN, "+ amenities (city map)": m.MAP}
    for name, names in lists.items():
        r = {where: dict(zip(("typical error", "r2"), score(m.held_out(x, names, 8, f)))) for where, f in {"areas": folds, "new city": city}.items()}
        out[name] = r
        print(f"{name:42s} areas {r['areas']['typical error']:.3f} R2 {r['areas']['r2']:.3f} | new city {r['new city']['typical error']:.3f} R2 {r['new city']['r2']:.3f}", flush=True)
    for name in ("+ centre (masterplan)", "+ amenities (city map)"):
        t = m.effects(x[0], lists[name])
        out[f"coefficients {name}"] = t.to_dict("index")
        print(f"\n{name}\n{t.to_string()}", flush=True)
    return out


def additions():
    """The list was cut with the tree model. Does it hold for the regression? Each dropped variable added, and the street layout
    measured in other ways; every variable as its difference from the surroundings."""
    x, out = {k: m.terms(k) for k in (0, 8)}, {}
    for k in x:
        for c in m.TESTED:
            f = np.log1p if b[c].min() >= 0 and c != "integ_800" else lambda v: v
            x[k][c] = (f(b[c]) - f((b[c] - b[f"dif{k}_{c}"]).clip(lower=0) if f is np.log1p else b[c] - b[f"dif{k}_{c}"])).fillna(0)
    streets = "junction density"
    for version, base in {"map": m.MAP, "masterplan": m.MASTERPLAN}.items():
        lists = {"the tool": base, "no street layout": [k for k in base if k != streets], "integration instead of junctions": [k for k in base if k != streets] + ["integ_800"]}
        lists |= {f"+ {tm.LABEL[c]}": base + [c] for c in m.TESTED}
        first = {}
        for name, names in lists.items():
            r = {"inputs": len(names)}
            for where, f in {"areas": folds, "new city": city}.items():
                e, r2, loss = score(m.held_out(x, names, 8, f))
                first.setdefault(where, loss)
                r[where] = {"typical error": e, "r2": r2, "worse by %": worse(loss, first[where])[0], "standard error": worse(loss, first[where])[1]}
            new = [k for k in names if k not in base] or [streets] * (streets in names)
            if new:                                                               # effect of moving from the 25th to the 75th percentile
                t, (lo, hi) = m.effects(x[0], names).loc[new[0]], x[0][new[0]].quantile([.25, .75])
                r |= {"effect, 25th to 75th percentile, %": float(100 * np.expm1(t.weight * (hi - lo))), "same direction": f"{t.cities_same_direction}/{t.cities}"}
            out[f"{version}: {name}"] = r
            a, c = r["areas"], r["new city"]
            print(f"{version:10s} {name:36s} error {a['typical error']:.3f} R2 {a['r2']:.3f} | squared error, areas {a['worse by %']:+.1f}% ({a['standard error']:.1f}), new city {c['worse by %']:+.1f}% ({c['standard error']:.1f})"
                  + (f" | effect {r['effect, 25th to 75th percentile, %']:+.1f}%, {r['same direction']} cities" if new else ""), flush=True)
    return out


if __name__ == "__main__":
    part, *how = sys.argv[1:]
    res = globals()[part](*how)
    (m.OUT / f"variables_{'_'.join([part, *how])}.json").write_text(json.dumps(res, indent=1))
