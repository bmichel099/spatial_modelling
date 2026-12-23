"""Would a more modern algorithm predict better from the same inputs?

honest   Same inputs, same test (empty ~70 ha sites, areas the model has not seen), different algorithms:
         linear      ordinary regression                      forest   random forest
         model       the tool's gradient-boosted trees        big      the same with 20 times the capacity
         network     neural network (two hidden layers)
context  More spatial detail than the model gets: drivers and densities ring by ring up to ~3 km around the hexagon, the site
         itself excluded. "network" on these inputs is a simplified graph neural network (SIGN, Frasca et al. 2020,
         https://scispace.com/papers/sign-scalable-inception-graph-neural-networks-39fliqk8xf): neighbourhood averages first, neural network second.
rings    Which part of that detail helps, in areas and in cities not seen: the densities next door, or the drivers around
lenient  Why published scores are often higher: single hexagons, coordinates as inputs, and a random split, so that every
         test hexagon has training hexagons next door. The same algorithms are then scored on unseen areas.

Run (about a minute each): python3 checks/algorithms.py honest|context|rings|lenient     -> data/out/algorithms_<part>.json
"""
import json
import multiprocessing as mp
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ |= {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}     # one thread per process: four processes share the cores

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model_v20 as m
import tree_model as tm

warnings.filterwarnings("ignore")
b, y = m.b, m.y
BIG = tm.TREES | dict(n_estimators=2000, num_leaves=63, min_child_samples=20, reg_lambda=1.0)
RINGS = ((1, 1), (2, 2), (3, 3), (4, 4), (5, 6), (7, 9))              # hexagon rings of ~350 m: next door to ~3 km away
ALGORITHMS = {
    "linear": None,
    "model": lambda: lgb.LGBMRegressor(**tm.TREES, n_jobs=1),
    "big": lambda: lgb.LGBMRegressor(**BIG, n_jobs=1),
    "forest": lambda: RandomForestRegressor(150, min_samples_leaf=10, max_features=.33, max_samples=.3, n_jobs=1, random_state=0),
    "network": lambda: MLPRegressor(hidden_layer_sizes=(64, 32), alpha=.01, batch_size=512, max_iter=12, random_state=0),
}


def ring_inputs():
    """Average drivers and density per ring of hexagons, without the hexagon's own ~70 ha site.

    Densities are relative to ctx8, the surroundings outside the site. Relative to ctx0, which includes the rest of the site,
    they would give away the density of the site that is being predicted.
    """
    row, r8 = {x: i for i, x in enumerate(b.r9)}, b.r8.to_numpy()
    values = np.c_[b[tm.DRIVERS].to_numpy(float), y]
    known, filled, out = (~np.isnan(values)).astype(float), np.nan_to_num(values), {}
    for lo, hi in RINGS:
        pairs = np.array([(i, j) for i, x in enumerate(b.r9) for k in range(lo, hi + 1) for z in h3.grid_ring(x, k)
                          if (j := row.get(z)) is not None and r8[j] != r8[i]])
        near = csr_matrix((np.ones(len(pairs)), pairs.T), shape=(len(b), len(b)))
        with np.errstate(invalid="ignore"):
            t = (near @ filled) / (near @ known)
        t[:, :-1] -= values[:, :-1]                                   # drivers as differences from the hexagon's own
        t[:, -1] -= b.ctx8
        out |= {f"ring{hi}_{k}": t[:, j] for j, k in enumerate(tm.DRIVERS + ["density"])}
    return pd.DataFrame(out, index=b.index).astype("float32")


def one(job):
    name, test, view, extra = job
    train = ~test
    x, t = b.ctx0 - m.city_mean(b.ctx0, train), y - m.city_mean(y, train)
    slope = (x * t)[train].sum() / (x * x)[train].sum()
    rest = y - slope * b.ctx0
    rest = (rest - m.city_mean(rest, train))[train]
    X, V = tm.inputs(train), tm.inputs(test, view)
    if extra is not None:
        X, V = pd.concat([X, extra[train]], axis=1), pd.concat([V, extra[test]], axis=1)
    if name in ("linear", "network", "forest"):
        fill, mean, sd = X.median(), X.mean(), X.std()
        X, V = (((d.fillna(fill) - mean) / sd).clip(-5, 5).to_numpy("float32") for d in (X, V))
    if name == "linear":
        X, V = np.c_[np.ones(len(X)), X], np.c_[np.ones(len(V)), V]
        p = V @ np.linalg.lstsq(X, rest, rcond=None)[0]
    else:
        algorithm = ALGORITHMS[name]()
        if name in ("model", "big"):                                  # as in model.py: more amenities never lower density
            algorithm.set_params(monotone_constraints=[int(k in ("amen", "dif_amen")) for k in X])
        p = algorithm.fit(X, rest).predict(V)
    return slope * b.loc[test, f"ctx{view}"].to_numpy() + p


def score(names, folds, size, extra=None):
    view = m.SITES[size][0]
    jobs = [(n, folds == k, view, extra) for n in names for k in np.unique(folds)]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        done = list(ex.map(one, jobs))
    out = {}
    for n in names:
        pred = np.zeros(len(b))
        for (k, test, *_), p in zip(jobs, done):
            if k == n:
                pred[test] = p
        a = m.accuracy(pred, size)["mean"]
        out[n] = {k: round(a[k], 4) for k in ("median_error", "r2")}
        print(f"{n:10s} {size} typical error {a['median_error']:.3f} | R2 {a['r2']:.3f}", flush=True)
    return out


if __name__ == "__main__":
    part = sys.argv[1]
    names = sys.argv[2:] or list(ALGORITHMS)
    if part == "honest":
        out = score(names, m.area_folds(), "70 ha")
    elif part == "context":
        out = score(names, m.area_folds(), "70 ha", ring_inputs())
    elif part == "rings":
        rings, out = ring_inputs(), {}
        density = [k for k in rings if k.endswith("_density")]
        choices = {"no rings": None, "density next door": rings[["ring1_density"]], "all ring densities": rings[density],
                   "drivers around": rings.drop(columns=density), "everything": rings}
        for test, folds in {"areas not seen": m.area_folds(), "cities not seen": b.city.to_numpy()}.items():
            for choice, extra in choices.items():
                print(f"{test} | {choice}: ", end="")
                out[f"{test} | {choice}"] = score(["model"], folds, "70 ha", extra)["model"]
    else:
        place = pd.DataFrame({"x": b.x, "y": b.y, "city_code": b.city.astype("category").cat.codes}, index=b.index).astype("float32")
        print("random split"); out = {"random split": score(names, np.random.default_rng(0).integers(0, m.FOLDS, len(b)), "9 ha", place)}
        print("areas not seen"); out["areas not seen"] = score(names, m.area_folds(), "9 ha", place)
    f = m.OUT / f"algorithms_{part}.json"
    old = json.loads(f.read_text()) if f.exists() and part != "lenient" else {}
    f.write_text(json.dumps(old | out, indent=1))
