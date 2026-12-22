"""Blind test: how well are cities predicted before the model has learned anything from them?

Trains on all other cities, then compares (a) copying the density of the surroundings, (b) the blind prediction and (c) the
prediction once the city is in the training data (areas still held out). Each city's total is set to its observed total,
so this tests where floor area sits within the city, not how much there is.

Run (under a minute): python3 checks/new_cities.py sao_paulo nairobi     -> data/out/new_cities.json
"""
import json
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m
import tree_model as tm


def one(test):
    trees = tm.fit(~test)
    return {v: sum(tm.predict(trees, test, v)) for v, _, _ in m.SITES.values()}


if __name__ == "__main__":
    names = sys.argv[1:]
    new, folds = np.isin(m.city, names), m.area_folds()
    assert set(names) <= set(m.city), sorted(set(m.city))
    tests = [new] + [folds == k for k in range(m.FOLDS)]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        done = list(ex.map(one, tests))
    out = {}
    for size, (view, _, _) in m.SITES.items():
        copy = m.b[f"ctx{view}"].to_numpy()
        blind, known = copy.copy(), copy.copy()
        blind[new] = done[0][view]
        for test, p in zip(tests[1:], done[1:]):
            known[test] = p[view]
        out[size] = {how: {k: m.accuracy(p, size)["by_city"][k] for k in names} for how, p in (("copy the surroundings", copy), ("blind", blind), ("in training", known))}
        for how, r in out[size].items():
            print(f"{size:6s} {how:22s}", " | ".join(f"{k} error {v['median_error']:.3f}, R2 {v['r2']:.2f}, {v['n']} sites" for k, v in r.items()))
    (m.OUT / "new_cities.json").write_text(json.dumps(out, indent=1))
