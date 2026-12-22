"""Which variables determine density, by how much, and do they overlap? The aim is the shortest list that predicts as well.

part "overlap"     how much of each variable the others already say (variance inflation factor, VIF; above 5 is usually called a
                   problem), and the strongest pairs, within cities; for the fourteen variables of v1.4 and for today's list
part "forms"       the fourteen variables entered in fewer ways: own value and difference from the surroundings, or one of the two;
                   with and without the density of the surroundings
part "backward"    start from the fourteen and drop the variable that matters least, one at a time (with both its forms)
part "shortlist"   today's list against the fourteen and against near alternatives; areas not seen (add "city": cities not seen)
part "regression"  the short list in an ordinary regression: one coefficient per variable, its uncertainty, the number of cities
                   that agree on the sign, and what a change that a masterplan can make goes with. With amenities (the map) and
                   with "is a centre" instead (a masterplan, docs/centre_premium.md)
All tests: empty ~70 ha sites in areas the model has not seen, average over cities. A longer list is kept only if it is better by
more than one standard error over the ~36 km2 areas (one-standard-error rule, Breiman et al. 1984).
Run: python3 checks/variables.py overlap | forms | backward | shortlist | shortlist city | regression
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
import model as m

b, city, folds = m.b, m.city, m.area_folds()
FOURTEEN = [*m.DRIVERS, *m.TESTED]                                             # v1.4, with the density of the surroundings


def one(job):
    test, names, surroundings = job[0], list(job[1]), job[2]
    if surroundings:
        return sum(m.predict(m.fit(~test, names), test, 8))
    import lightgbm as lgb                                                    # no baseline: the drivers alone
    rest = (m.y - m.city_mean(m.y, ~test))[~test]
    trees = lgb.LGBMRegressor(**m.TREES, n_jobs=1, monotone_constraints=[int("amen" in k) for k in names]).fit(m.inputs(~test, 0, names), rest)
    return trees.predict(m.inputs(test, 8, names))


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
    error = pd.Series(np.abs(pred / _obs - 1)).groupby(_city).median().mean()
    r2 = (1 - pd.Series(e ** 2).groupby(_city).sum() / ((o - o.groupby(_city).transform("mean")) ** 2).groupby(_city).sum()).mean()
    return error, r2, pd.DataFrame({"block": _block, "loss": e ** 2 / _per_city})


def worse(new, old):
    """Rise in error of the new list, in % of the error, and its standard error over areas."""
    d = (new.loss - old.loss).groupby(new.block).sum()
    return 100 * d.sum() / old.loss.sum(), 100 * np.sqrt(len(d)) * d.std() / old.loss.sum()


def overlap():
    out = {}
    for name, names in {"fourteen variables (v1.4)": ["ctx"] + FOURTEEN, "today": ["ctx"] + m.DRIVERS}.items():
        X = m.inputs(slice(None), 0, names)
        X = X.fillna(X.median())
        c = (X - X.groupby(city).transform("mean")).corr()
        vif = pd.Series(np.diag(np.linalg.inv(c.to_numpy())), [m.LABEL[k] for k in names]).round(2)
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
    swap = lambda old, new: [k for k in m.DRIVERS if k != old] + new
    lists = {"fourteen variables (v1.4)": FOURTEEN, "today": m.DRIVERS, "main-road density instead of distance": swap("d_main_road_m", ["main_road_800"]),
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


CLOSE_KM = {"d_main_road_m": .5}                                              # how far "near" reaches; 1 km for stations
SHORT = {"train station": "d_rail_m", "metro station": "d_metro_m", "tram stop": "d_tram_m", "stops within 800 m": "stops_800",
         "junction density": "node_density_800", "main road": "d_main_road_m"}
near = lambda metres, km: np.exp(-metres / 1000 / km)


def terms(view):
    """One number per variable: how the site differs from its surroundings. Stations and main roads: closeness, exp(-distance / 1 km
    or 0.5 km); stops and junctions: log. Plus the density of the surroundings, amenities, and whether the site is a centre."""
    x = {"density of surroundings": b[f"ctx{view}"]}
    for name, k in SHORT.items():
        f = (lambda v: near(v, CLOSE_KM.get(k, 1.))) if k.startswith("d_") else np.log1p
        x[name] = f(b[k]) - f((b[k] - b[f"dif{view}_{k}"]).clip(lower=0))
    x["amenities"], x["amenities around"] = b.amen, b.amen - b[f"dif{view}_amen"]
    x["centre"] = b.r8.map(pd.read_parquet(m.OUT / "centres.parquet").set_index("r8").centre).fillna(False).astype(float)
    return pd.DataFrame(x).fillna(0)


def within(v, rows=slice(None)):
    return (v[rows] - v[rows].groupby(city[rows]).transform("mean")).to_numpy()


def cross_validated(names, x, view=8, folds=folds):
    p = np.zeros(len(b))
    for k in np.unique(folds):
        test, train = folds == k, folds != k
        p[test] = x[view].loc[test, names].to_numpy() @ np.linalg.lstsq(within(x[0][names], train), within(m.y, train), rcond=None)[0]
    return p


def ols(names, x, rows=slice(None)):
    """Coefficients within cities, standard errors clustered on ~36 km2 areas, overlap (VIF)."""
    X, t = within(x[names], rows), within(m.y, rows)
    bread = np.linalg.inv(X.T @ X)
    beta = bread @ (X.T @ t)
    score = pd.DataFrame(X * (t - X @ beta)[:, None]).groupby(b.r6[rows].to_numpy()).sum().to_numpy()
    g = len(score)
    return pd.DataFrame({"coefficient": beta, "se": np.sqrt(np.diag(bread @ (score.T @ score) @ bread * g / (g - 1))), "overlap (VIF)": np.diag(np.linalg.inv(np.corrcoef(X.T))) if len(names) > 1 else 1.}, index=names)


# a change that a masterplan could make to the site itself, in the units of terms()
station = near(400, 1) - near(1050, 1)                                         # 400 m from the site, about 1 km from the surroundings
CHANGE = {"density of surroundings": ("surroundings 10% denser", np.log(1.1)), "train station": ("station at 400 m, none before", station),
          "metro station": ("station at 400 m, none before", station), "tram stop": ("stop at 400 m, none before", station),
          "stops within 800 m": ("8 stops instead of 4", np.log(9 / 5)), "junction density": ("50% more junctions than around", np.log(1.5)),
          "main road": ("a main road at 100 m instead of 500 m", near(100, .5) - near(500, .5)), "centre": ("the site is a centre", 1.),
          "amenities": ("twice the amenities", np.log(2))}


def regression():
    x, ctx, site, out = {v: terms(v) for v in (0, 8)}, ["density of surroundings"], list(SHORT), {}
    lists = {"surroundings": ctx, "+ stations, stops, junctions, main road": ctx + site, "+ centre (masterplan)": ctx + site + ["centre"],
             "+ amenities (city map)": ctx + site + ["amenities", "amenities around"]}
    for name, names in lists.items():
        r = {where: dict(zip(("typical error", "r2"), score(cross_validated(names, x, 8, f)))) for where, f in {"areas": folds, "new city": city}.items()}
        r["9 ha"] = m.accuracy(cross_validated(names, x, 0), "9 ha")["mean"]["median_error"]
        out[name] = r
        print(f"{name:42s} areas {r['areas']['typical error']:.3f} R2 {r['areas']['r2']:.3f} | new city {r['new city']['typical error']:.3f} R2 {r['new city']['r2']:.3f} | 9 ha {r['9 ha']:.3f}", flush=True)
    for name in ("+ centre (masterplan)", "+ amenities (city map)"):
        names, t = lists[name], ols(lists[name], x[0])
        own = {k: city == k for k in np.unique(city)}                               # a city without trams has no tram coefficient
        by = pd.DataFrame({k: ols([n for n in names if within(x[0][n], i).std() > 1e-6], x[0], i).coefficient for k, i in own.items()}).reindex(names)
        t["change"] = [CHANGE.get(k, ("", np.nan))[0] for k in names]
        size = np.array([CHANGE.get(k, ("", np.nan))[1] for k in names])
        pc = lambda v: (100 * np.expm1(v * size)).round(1)
        t["effect %"], t["low"], t["high"] = pc(t.coefficient), pc(t.coefficient - 1.96 * t.se), pc(t.coefficient + 1.96 * t.se)
        t["same sign"], t["cities"] = np.sign(by).eq(np.sign(t.coefficient), axis=0).sum(axis=1), by.notna().sum(axis=1)
        out[f"coefficients {name}"] = t.round(4).to_dict("index")
        print(f"\n{name}\n{t.round(3).to_string()}", flush=True)
    return out


if __name__ == "__main__":
    part, *how = sys.argv[1:]
    res = globals()[part](*how)
    (m.OUT / f"variables_{'_'.join([part, *how])}.json").write_text(json.dumps(res, indent=1))
