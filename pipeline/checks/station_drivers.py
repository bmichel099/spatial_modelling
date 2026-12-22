"""Does it matter how many stations are around and how many lines meet there, on top of the distance to a station?

Measures from checks/station_network.py, each as its own value and as the difference from the surroundings:
  stations   stations within 1.6 km                    lines   most track directions at one station within 800 m
  both       directions of all stations within 1.6 km  reach   stations reachable within 30 minutes (network closeness)
  between    betweenness of the best station within 800 m

table   what stands around stations with more lines, before and after taking the surroundings and other drivers into account
area    accuracy with each measure added, in areas the model has not seen; city: in cities it has not seen;
        area_no_amenities: the same without amenity density; area_location_only: also without the surroundings
centres how well centres are recognised with each measure added (centres.py)
lever   what the model with "lines + reach" expects from a new metro station on one line, and from one where two lines meet,
        at sites in the outer half of each city without a train or metro station within 2 km

Run (about a minute each): python3 checks/station_drivers.py table|area|city|area_no_amenities|area_location_only|centres|lever [measure ...]
     -> data/out/station_drivers_<part>.json
"""
import json
import multiprocessing as mp
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ |= {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
import h3
import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m
import tree_model as tm

b, city, y = m.b, m.city, m.y
net = pd.concat([pd.read_parquet(f / "station_network_r9.parquet") for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9")
net = net.reindex(b.r9).reset_index(drop=True)
assert net.stations_1600.notna().mean() > .999
within = lambda v: v - v.groupby(city).transform("mean")
NEW = pd.DataFrame({"stations": np.log1p(net.stations_1600), "lines": net.directions_800, "both": np.log1p(net.directions_sum),
                    "reach": within(np.log1p(net.reach_30)), "between": np.sqrt(net.between_800)}).astype(float)
SETS = {"model": [], **{k: [k] for k in NEW}, "lines + reach": ["lines", "reach"], "all": list(NEW)}


def around(view):
    """Average of the new measures over the same surroundings as in model.py."""
    row, values = {x: i for i, x in enumerate(b.r9)}, NEW.to_numpy()
    out = np.full(values.shape, np.nan)
    if view == 0:
        for i, x in enumerate(b.r9):
            n = [row[z] for k in m.RINGS for z in h3.grid_ring(x, k) if z in row]
            out[i] = np.nanmean(values[n], axis=0) if n else np.nan
        return out
    for s, g in b.groupby(f"r{view}").groups.items():
        near = set().union(*(h3.grid_disk(x, max(m.RINGS)) for x in b.r9[g])) - set(h3.cell_to_children(s, 9))
        n = [row[z] for z in near if z in row]
        out[g] = np.nanmean(values[n], axis=0) if n else np.nan
    return out


DIF = {v: NEW - around(v) for v in (0, 8)}


def one(job):
    test, extra, names = job
    train = ~test
    x, t = b.ctx0 - m.city_mean(b.ctx0, train), y - m.city_mean(y, train)
    alone = "ctx" not in names                                         # own values only, nothing about the surroundings
    slope = 0 if alone else (x * t)[train].sum() / (x * x)[train].sum()
    rest = y - slope * b.ctx0
    rest = (rest - m.city_mean(rest, train))[train]
    add = lambda rows, view: pd.concat([tm.inputs(rows, view, names), NEW.loc[rows, extra]]
                                       + ([] if alone else [DIF[view].loc[rows, extra].add_prefix("dif_")]), axis=1)
    X = add(train, 0)
    trees = lgb.LGBMRegressor(**tm.TREES, n_jobs=1, monotone_constraints=[int(k in ("amen", "dif_amen")) for k in X]).fit(X, rest)
    return slope * b.loc[test, "ctx8"].to_numpy() + trees.predict(add(test, 8))


def test(by, chosen):
    names = (list(m.SITE_DRIVERS) if by.endswith("location_only")
             else [k for k in tm.INPUTS if k not in ("amen", "dif_amen")] if by.endswith("no_amenities") else tm.INPUTS)
    folds = city if by.startswith("city") else m.area_folds()
    jobs = [(n, folds == k) for n in chosen for k in sorted(set(folds))]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        done = list(ex.map(one, [(t, SETS[n], names) for n, t in jobs]))
    out = {}
    for n in chosen:
        pred = np.zeros(len(b))
        for (k, t), p in zip(jobs, done):
            if k == n:
                pred[t] = p
        a = m.accuracy(pred, "70 ha")
        out[n] = {k: round(a["mean"][k], 4) for k in ("median_error", "r2")} | {"by_city": {c: round(v["r2"], 3) for c, v in a["by_city"].items()}}
        print(f"{by:18s} {n:14s} typical error {a['mean']['median_error']:.4f} | R2 {a['mean']['r2']:.4f} | cities better than the model: "
              f"{sum(v > out.get('model', out[n])['by_city'][c] for c, v in out[n]['by_city'].items())} of {len(a['by_city'])}", flush=True)
    return out


def table():
    """Hexagons within 800 m of a train or metro station, by the most track directions at one station."""
    X = tm.inputs(slice(None), 0, ["ctx"] + tm.DRIVERS)
    X = X.fillna(X.median())
    d = within(y)
    near = net.directions_800 >= 1
    kind = np.select([net.directions_800 <= 2, net.directions_800 == 3, net.directions_800 == 4], ["1-2 one line", "3 branch", "4 two lines"], "5+ three or more")
    rel = lambda v: np.exp(v[near].groupby(kind[near]).mean() - v[near & (kind == "1-2 one line")].mean()).round(2)
    out = pd.DataFrame({"hexagons": pd.Series(kind[near]).value_counts(), "density": rel(d)})
    for name, cols in {"same surroundings": ["ctx"], "+ all drivers but amenities": ["ctx"] + [k for k in tm.DRIVERS if k != "amen"], "+ amenities": ["ctx"] + tm.DRIVERS}.items():
        Z = X[cols].apply(within).to_numpy()
        out[name] = rel(d - Z @ np.linalg.lstsq(Z, d, rcond=None)[0])
    print(out.to_string())
    Z = pd.concat([X, NEW], axis=1).apply(within)
    Z = (Z / Z.std())
    print("correlation with density / with density of surroundings / with amenities\n",
          pd.DataFrame({"density": Z[list(NEW)].corrwith(d), "surroundings": Z[list(NEW)].corrwith(Z.ctx), "amenities": Z[list(NEW)].corrwith(Z.amen)}).round(2).to_string())
    coef = {}
    for k in NEW:
        q = Z[["ctx"] + tm.DRIVERS + [k]].to_numpy()
        bread = np.linalg.inv(q.T @ q); beta = bread @ (q.T @ d); e = d.to_numpy() - q @ beta
        s = pd.DataFrame(q * e[:, None]).groupby(b.r6.to_numpy()).sum().to_numpy()
        coef[k] = {"effect of 1 sd": round(float(np.expm1(beta[-1])), 4), "t": round(float(beta[-1] / np.sqrt((bread @ s.T @ s @ bread)[-1, -1])), 1)}
    print("added to the regression, everything else equal:", coef)
    return {"by_directions": out.to_dict("index"), "regression": coef}


def centre_fold(job):
    test, extra, target = job
    names = [k for k in tm.INPUTS if k not in ("amen", "dif_amen")]
    add = lambda rows, view: pd.concat([tm.inputs(rows, view, names), NEW.loc[rows, extra], DIF[view].loc[rows, extra].add_prefix("dif_")], axis=1)
    trees = lgb.LGBMClassifier(**{**tm.TREES, "n_estimators": 250}, n_jobs=1).fit(add(~test, 0), target[~test])
    return trees.predict_proba(add(test, 8))[:, 1]


def centre_test(chosen):
    import centres
    s = centres.find_centres()
    target, out = b.r8.map(s.centre).to_numpy(bool), {}
    near = net.directions_800.groupby(b.r8.to_numpy()).max().reindex(s.index)
    kind = np.select([near == 0, near <= 2, near == 3, near == 4], ["0 no station", "1-2 one line", "3 branch", "4 two lines"], "5+ three or more")
    out["share of sites that are centres"] = s[s.n >= 5].groupby(kind[s.n >= 5]).centre.mean().round(3).to_dict()
    for name, folds in {"area": m.area_folds(), "city": city}.items():
        jobs = [(n, folds == k) for n in chosen for k in sorted(set(folds))]
        with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
            done = list(ex.map(centre_fold, [(t, SETS[n], target) for n, t in jobs]))
        for n in chosen:
            p = np.zeros(len(b))
            for (k, t), q in zip(jobs, done):
                if k == n:
                    p[t] = q
            chance = pd.Series(p).groupby(b.r8.to_numpy()).mean().reindex(s.index)
            q = s.n >= 5
            out[f"{name}: {n}"] = round(centres.rank_quality(s.centre[q], chance[q], s.city[q]), 4)
    print(json.dumps(out, indent=1))
    return out


def lever():
    import centres
    extra = SETS["lines + reach"]
    outer = b.rel_d_centre > b.groupby("city").rel_d_centre.transform("median")
    rows = outer & (b.d_rail_m > 2000) & (b.d_metro_m > 2000)
    typical = {k: NEW.reach.where(outer & (net.directions_800 == k)).groupby(city).transform("median")[rows] for k in (2, 4)}
    use = pd.concat(typical.values(), axis=1).notna().all(axis=1)                      # cities with both kinds of station
    cases = {"station on one line": (2, typical[2]), "station where two lines meet": (4, typical[4])}
    target, out = b.r8.map(centres.find_centres().centre).to_numpy(bool), {"sites": int(use.sum()), "cities": int(b.city[rows][use].nunique())}
    no_amen = [k for k in tm.INPUTS if k not in ("amen", "dif_amen")]
    rest = m.y - (slope := tm.fit(np.ones(len(b), bool), jobs=4)[0]) * b.ctx0
    rest = rest - rest.groupby(city).transform("mean")
    for name, names in {"GFA, amenities fixed": tm.INPUTS, "GFA, amenities free": no_amen, "chance of a centre": no_amen}.items():
        X = pd.concat([tm.inputs(slice(None), 0, names), NEW[extra], DIF[0][extra].add_prefix("dif_")], axis=1)
        if name == "chance of a centre":
            trees = lgb.LGBMClassifier(**{**tm.TREES, "n_estimators": 250}, n_jobs=4).fit(X, target)
            f = lambda x: trees.predict_proba(x)[:, 1]
        else:
            trees = lgb.LGBMRegressor(**tm.TREES, n_jobs=4, monotone_constraints=[int(k in ("amen", "dif_amen")) for k in X]).fit(X, rest)
            f = trees.predict
        now = X[rows][use]
        for case, (lines, reach) in cases.items():
            x = now.copy()
            for k, v in {"d_metro_m": 400, "lines": lines, "reach": reach[use]}.items():
                x[f"dif_{k}"] += v - x[k]
                x[k] = v
            d = f(x) - f(now)
            out[f"{case} | {name}"] = round(float(d.mean()), 3) if name == "chance of a centre" else round(float(np.expm1(np.median(d))), 3)
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    part, chosen = sys.argv[1], sys.argv[2:] or list(SETS)
    res = table() if part == "table" else lever() if part == "lever" else centre_test(chosen) if part == "centres" else test(part, chosen)
    (m.OUT / f"station_drivers_{part}.json").write_text(json.dumps(res, indent=1))
