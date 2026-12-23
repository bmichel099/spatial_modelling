"""Blind test: how well are cities predicted before the model has learned anything from them?

Trains on all other cities, then compares (a) copying the density of the surroundings, (b) the blind prediction and (c) the
prediction once the city is in the training data (areas still held out). Each city's total is set to its observed total,
so this tests where floor area sits within the city, not how much there is.

Run (under a minute): python3 checks/new_cities.py houston santiago     -> data/out/new_cities.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m  # noqa: E402
from base import OUT, SITES, accuracy, b, city  # noqa: E402

if __name__ == "__main__":
    names = sys.argv[1:]
    assert set(names) <= set(city), sorted(set(city))
    x, out = {v: m.table(v) for v, _, _ in SITES.values()}, {}
    sums = m.Sums(x[0])
    w = m.solve(sums.within(~np.isin(sums.city, names)))
    for size, (view, _, _) in SITES.items():
        blind = m.parts(x[view], w)
        ways = {"copy the surroundings": b[f"ctx{view}"], "blind": blind.sum(axis=1), "blind, causes alone": blind[m.CAUSES].sum(axis=1), "in training": m.held_out(x, sums, view).sum(axis=1)}
        for how, p in ways.items():
            out[f"{size}, {how}"] = {k: v for k, v in accuracy(p, size)["by_city"].items() if k in names}
    t = pd.DataFrame({k: {c: v["median_error"] for c, v in r.items()} for k, r in out.items()}).T
    print(t.assign(average=t.mean(axis=1)).round(3).to_string())
    (OUT / "new_cities.json").write_text(json.dumps(out, indent=1))
