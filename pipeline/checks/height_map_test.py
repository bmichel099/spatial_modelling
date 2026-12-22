"""Does the open 10 m building-height map (height_map.py) make the estimated floors (step 10) better? With and without it, on
buildings whose floors are recorded, in every city that has enough of them.

    python3 checks/height_map_test.py own    the city's own recorded floors help, but whole ~5 km2 areas are hidden
    python3 checks/height_map_test.py new    the whole city is hidden: what to expect where hardly any floor is recorded (Riyadh)
    python3 checks/height_map_test.py nairobi    against a source that the map cannot have learned from as recorded floors: Google
                                             height / 4 m in Nairobi, by a model that knows neither Nairobi nor Google heights
    python3 checks/height_map_test.py level    should each city's estimates be brought in line with its own recorded floors? By one
                                             factor (in use), or by a level and a slope (floors = a x estimate^b, Poisson)

Output: data/out/height_map_<part>.csv      About 4 minutes for "own" and 7 for "new" with two threads each.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
from config import DATA
from floor_model import FEWEST, score
from s10_floor_model import GOOGLE, HEIGHT_MAP, INPUTS, LARGEST_M2, MOST_FLOORS, ONE_FLOOR, ORDER, SETTINGS, area_fold, draw, fit, floors, google_floors, load, usable

MOST_TESTED = 60_000


def data():
    test, train = {}, []
    for s in ORDER:
        f = load(s)
        f["fold"] = area_fold(f.r7.to_numpy())
        f = usable(f)
        if len(f) < FEWEST:
            continue
        train.append(draw(f).assign(set=s))
        sites = pd.Series(f.r8.unique())
        test[s] = f[f.r8.isin(sites.sample(frac=min(1, MOST_TESTED / len(f)), random_state=1))]
    return test, pd.concat(train, ignore_index=True)


def own(test, train, inputs):
    p = {s: np.zeros(len(f)) for s, f in test.items()}
    for k in range(5):
        model = fit(train[train.fold != k], inputs)
        for s, f in test.items():
            hidden = (f.fold == k).to_numpy()
            p[s][hidden] = floors(model, f[hidden], inputs)
    return p


def new(test, train, inputs):
    return {s: floors(fit(train[train.set != s], inputs), f, inputs) for s, f in test.items()}


def calibration(estimate, known, area):
    """Level a and slope b so that floors = exp(a) x estimate^b fits the recorded floors: Poisson regression, weighted by outline area."""
    X, w, k, z = np.column_stack([np.ones(len(known)), np.log(estimate)]), np.minimum(area, LARGEST_M2), np.minimum(known, MOST_FLOORS), np.array([0., 1.])
    for _ in range(25):
        mu = np.exp(X @ z)
        z = z + np.linalg.solve((X * (w * mu)[:, None]).T @ X, X.T @ (w * (k - mu)))
    return z


def level(test, train, inputs):
    """Estimates as they are, and corrected with the recorded floors of the other areas of the same city."""
    p, out = own(test, train, inputs), {}
    for s, f in test.items():
        fold, area, q = f.fold.to_numpy(), f.A.to_numpy(), {k: np.zeros(len(f)) for k in ("one factor", "level and slope")}
        for k in range(5):
            i, j = fold == k, fold != k
            q["one factor"][i] = p[s][i] * (area[j] * f.known[j]).sum() / (area[j] * p[s][j]).sum()
            a, b = calibration(p[s][j], f.known[j], area[j])
            q["level and slope"][i] = np.exp(a) * p[s][i] ** b
        for how, v in ({"as estimated": p[s]} | q).items():
            v = np.where(f.cls == ONE_FLOOR, 1, np.maximum(1, v))
            out.setdefault(how, {})[s] = v
        print(s, "level and slope, all areas:", np.round(calibration(p[s], f.known, area), 2), flush=True)
    return out


def nairobi(test, train, inputs):
    inputs = [k for k in inputs if k not in GOOGLE]
    return {s: floors(fit(train, inputs), f, inputs) for s, f in test.items()}


if __name__ == "__main__":
    SETTINGS["num_threads"] = 2
    name = sys.argv[1]
    test, train = data()
    rows = []
    if name == "nairobi":
        f = load("nbo")
        f = f[f.inside & f.google_h.notna() & (f.cls != ONE_FLOOR)]
        test = {"nbo": f.assign(known=google_floors(f))}
    if name == "level":
        rows = [score(test[s], v, how, s) for how, p in level(test, train, INPUTS).items() for s, v in p.items()]
    for how, inputs in () if name == "level" else (("without", [k for k in INPUTS if k not in HEIGHT_MAP]), ("with the map", INPUTS)):
        p = globals()[name](test, train, inputs)
        rows += [score(f, p[s], how, s) for s, f in test.items()]
    r = pd.DataFrame(rows).set_index(["city", "how"])
    r.to_csv(DATA / "out" / f"height_map_{name}.csv")
    keep = ["error_r9", "error_r8", "corr_floors_r9", "tall_area_captured", "total"]
    print(name, "\n", r[keep].unstack().round(2).to_string(), "\n", r.groupby("how", sort=False)[keep].mean().round(3).to_string())
