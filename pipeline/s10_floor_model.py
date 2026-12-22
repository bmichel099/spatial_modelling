"""Step 10 – floors of every building: recorded where the map has them, estimated elsewhere.

Order of use: recorded floor count; recorded height / 3 m; this model. One LightGBM model for all cities predicts the mean
number of floors (Poisson loss, so that floor area adds up) from the outline, the outlines around it, the building class and
satellite heights (s09). Glasshouses, sheds, garages, carports, canopies and barns have one floor unless a count is recorded.

What it learns from: 40,000 buildings per city, drawn in proportion to outline area (at most 5,000 m2 each).
- People map the floors of tall, well-known buildings first (Dubai: 4% known, 16% of them above 12 floors), so only ~10 ha
  hexagons count in which at least half of the outline area and half of the buildings are known.
- Heights recorded by Microsoft are themselves estimates from imagery, so the model does not learn from them.
Streets, stations, amenities and main roads are left out on purpose: the density model predicts GFA from them, so using them
here would make its accuracy look better than it is.

Tests: checks/floor_model.py. Output: data/raw_<set>/storeys.parquet (storeys, src), same order as buildings_full.parquet
Run (all cities at once, about 3 minutes): python3 s10_floor_model.py predict
"""
import sys

import lightgbm as lgb
import numpy as np
import pandas as pd

from config import DATA, SAT_SETS

NAMES = {"nl": "Dutch cities"} | {k: next(iter(v["cities"].values()))["name"] for k, v in SAT_SETS.items()}
ORDER = ["nl", "prg", "rom", "ldn", "nyc", "syd", "sel", "tyo", "sgp", "kl", "mnl", "dxb", "ruh"]
OUTLINE = ["la", "ipq", "nv", "short", "long", "rect", "nn", "cls", "ml", "rel100", "rel500"] + [f"{k}{r}" for r in (50, 100, 250, 500) for k in ("n", "cov", "ml", "big")]
SATELLITE = ["gh", "gh3", "gh9", "ghx", "vh", "v3"]
GOOGLE = ["google_h"]
INPUTS = OUTLINE + SATELLITE + GOOGLE
SETTINGS = dict(objective="poisson", learning_rate=.08, num_leaves=63, min_data_in_leaf=200, feature_fraction=.7, bagging_fraction=.8,
                bagging_freq=1, lambda_l2=5, max_bin=127, num_threads=4, verbose=-1)
PER_CITY, FEWEST, LARGEST_M2, MOST_FLOORS, ONE_FLOOR = 40_000, 1_000, 5_000, 80, 7        # ONE_FLOOR: class of sheds etc.
FLOOR_M = 3.0


def raw(s):
    return DATA / ("raw" if s == "nl" else f"raw_{s}")


def load(s):
    """Measurements of every building of a city set, with the Google height where Google covers the city."""
    f = pd.read_parquet(raw(s) / "floor_features.parquet")
    google = raw(s) / "google_h.parquet"
    f["google_h"] = pd.read_parquet(google).google_h if google.exists() else np.float32(np.nan)
    return f


def well_covered(f, known):
    """Buildings in hexagons where at least half of the outline area and half of the buildings are known."""
    g = pd.DataFrame({"r9": f.r9, "area": f.A, "known_area": f.A * known, "n": 1, "known": known}).groupby("r9").sum()
    return f.r9.isin(g.index[(g.known_area / g.area >= .5) & (g.known / g.n >= .5)])


def usable(f):
    """Buildings to learn from and test on: floors known from a count or a real measurement, in a well-covered hexagon."""
    f = f.copy()
    f.loc[(f.how == "height") & (f.ml == 1), "known"] = np.nan
    f.loc[f.cls == ONE_FLOOR, "gh"] = FLOOR_M
    return f[well_covered(f, f.known.notna()) & f.known.notna() & f.inside]


def draw(f, n=PER_CITY, seed=7):
    p = np.minimum(f.A, LARGEST_M2).to_numpy(float)
    return f.iloc[np.random.default_rng(seed).choice(len(f), min(n, len(f)), replace=False, p=p / p.sum())]


def fit(d, inputs=INPUTS, seed=0):
    data = lgb.Dataset(d[inputs], np.minimum(d.known, MOST_FLOORS), categorical_feature=["cls"])
    return lgb.train(SETTINGS | {"seed": seed}, data, 300)


def floors(model, f, inputs=INPUTS):
    return np.where(f.cls == ONE_FLOOR, 1.0, np.maximum(1, model.predict(f[inputs])))


def predict():
    known = [(s, usable(load(s))) for s in ORDER]
    train = pd.concat([draw(k).assign(set=s) for s, k in known if len(k) >= FEWEST], ignore_index=True)
    print("buildings learned from", train.groupby("set", sort=False).size().to_dict(), flush=True)
    models = [fit(train, seed=i) for i in range(3)]
    for s in ORDER[1:]:                                                    # the Dutch cities use official data
        f = load(s)
        recorded = f.known.notna()
        out = pd.DataFrame({"storeys": f.known.where(recorded, np.mean([floors(m, f) for m in models], axis=0)).astype("float32"),
                            "src": f.how.where(recorded, "model")})
        out.to_parquet(raw(s) / "storeys.parquet")
        gfa = (f.A * out.storeys)[f.inside]
        print(f"{NAMES[s]:13s} GFA {gfa.sum() / 1e6:5.0f} million m2 | by source", (gfa.groupby(out.src).sum() / gfa.sum()).round(2).to_dict(), flush=True)


if __name__ == "__main__" and sys.argv[1:] == ["predict"]:
    predict()
