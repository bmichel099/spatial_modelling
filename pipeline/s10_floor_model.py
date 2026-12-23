"""Step 10 – floors of every building: recorded where the map has them, estimated elsewhere.

Order of use: floors of the parts of the building, where it is mapped in parts (building_parts.py); recorded floor count; recorded height
/ metres per floor of that city; this model. LightGBM predicts the mean number of floors (Poisson loss, so that floor area adds up)
from the outline, the outlines around it, the building class (s09) and satellite heights: GHSL (100 m), Google (4 m, where it covers
the city) and Chen et al. (10 m, height_map.py).
Glasshouses, sheds, garages, carports, canopies and barns have one floor unless a count is recorded.

Metres per floor (step "heights", floor_heights.csv), for homes and for workplaces, in every city:
1. Take the buildings with both a counted number of floors and a measured height. Heights that were typed in are left out: whole or
   half metres, and heights that are the same multiple of the floors in more than 3% of buildings (3.00 m per floor in Sao Paulo).
2. The city's own figure is the sum of outline x height divided by the sum of outline x floors (a ratio estimate), so that total
   floor area comes out right, roofs and tall ground floors included. Its uncertainty comes from the spread between ~5 km2 areas.
3. Own figures are combined as in a random-effects meta-analysis (DerSimonian and Laird): a city keeps its own figure as far as it is
   precise, and moves towards the average of all cities as far as it is not. A city without such buildings gets the average.

Exception: cities covered by Google's 4 m heights that have hardly any recorded floors of their own (Nairobi, Cairo). There, Google
height / 4 m replaces the model. With each of the nine Google cities hidden in turn, its typical error for a 70 ha site is 21%,
against 24% for the model. One counted floor is 2.4 m of Google height in Dhaka and 4.4 m in Manila, so the level of a city can be
off by about a quarter; differences within a city are more reliable (checks/floor_model.py google).

What it learns from: 40,000 buildings per city, drawn in proportion to outline area (at most 5,000 m2 each).
- People map the floors of tall, well-known buildings first (Dubai: 4% known, 16% of them above 12 floors), so only ~10 ha
  hexagons count in which at least half of the outline area and half of the buildings are known.
- Heights recorded by Microsoft are themselves estimates from imagery, so the model does not learn from them.
Streets, stations, amenities and main roads are left out on purpose: the density model predicts GFA from them, so using them
here would make its accuracy look better than it is.

One factor per city brings the estimates in line with its own recorded floors (a ratio estimate). Without it, the total of estimated
buildings is 18% too low in Dubai and 28% too high in Sydney (checks/height_map_test.py level). Riyadh has too few recorded floors for one.

Tests: checks/floor_model.py, checks/height_map_test.py. Output: data/floor_models/ (models and factors),
data/raw_<set>/storeys.parquet (storeys, src), same order as buildings_full.parquet
Run: python3 s10_floor_model.py heights (1 minute), learn (3 minutes), then predict sel (for every city, up to 2 minutes)
"""
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from config import DATA, FLOOR_M, GOOGLE_FLOOR_M, SETS, WORK_CLASSES
from height_map import MEASURES as HEIGHT_MAP

NAMES = {k: next(iter(v["cities"].values()))["name"] for k, v in SETS.items()} | {"nl": "Dutch cities"}
ORDER = list(SETS)
OUTLINE = ["la", "ipq", "nv", "short", "long", "rect", "nn", "cls", "ml", "rel100", "rel500"] + [f"{k}{r}" for r in (50, 100, 250, 500) for k in ("n", "cov", "ml", "big")]
SATELLITE = ["gh", "gh3", "gh9", "ghx", "vh", "v3"]
GOOGLE = ["google_h"]
INPUTS = OUTLINE + SATELLITE + GOOGLE + HEIGHT_MAP
SETTINGS = dict(objective="poisson", learning_rate=.08, num_leaves=63, min_data_in_leaf=200, feature_fraction=.7, bagging_fraction=.8,
                bagging_freq=1, lambda_l2=5, max_bin=127, num_threads=4, verbose=-1)
FOLDS, MODELS = 5, DATA / "floor_models"
PARTS_COVER = .8                     # share of the outline that the parts of a building must cover
PER_CITY, FEWEST, LARGEST_M2, MOST_FLOORS, ONE_FLOOR = 40_000, 1_000, 5_000, 80, 7        # ONE_FLOOR: class of sheds etc.
HEIGHTS, HIGHEST, HOMES, WORK = Path(__file__).with_name("floor_heights.csv"), 170, "homes and unknown", "workplaces"


def raw(s):
    return DATA / f"raw_{s}"


def covered(s):
    """Does the city have Google heights?"""
    return (raw(s) / "google_h.parquet").exists()


def measured(f):
    """Buildings with a counted number of floors and a height that was measured rather than typed in or estimated (Microsoft)."""
    q = f[f.inside & f["count"].between(1, HIGHEST) & (f.height > 2) & (f.ml != 1) & (f.cls != ONE_FLOOR)]
    per_floor, half = (q.height / q["count"]).round(2), q.height * 2
    typed = (half - half.round()).abs() < .004
    return q[per_floor.between(2, 8) & ~typed & (per_floor.map(per_floor.value_counts(normalize=True)) <= .03)]


def own_figure(g):
    """Metres per floor and its standard error, clustered on ~5 km2 areas."""
    n = g.r7.nunique()
    if len(g) < 30 or n < 5:
        return np.nan, np.nan
    per_floor = (g.A * g.height).sum() / (g.A * g["count"]).sum()
    off = (g.A * (g.height - per_floor * g["count"])).groupby(g.r7).sum()
    return per_floor, np.sqrt((off**2).sum() * n / (n - 1)) / (g.A * g["count"]).sum()


def combine(own, se):
    """Random-effects average, and every own figure moved towards it according to its precision."""
    has = own.notna()
    w = 1 / se[has]**2
    q = (w * (own[has] - (w * own[has]).sum() / w.sum())**2).sum()
    between = max(0, (q - has.sum() + 1) / (w.sum() - (w**2).sum() / w.sum()))
    w = 1 / (se[has]**2 + between)
    average, trust = (w * own[has]).sum() / w.sum(), (between / (between + se**2)).fillna(0)
    return trust * own.fillna(0) + (1 - trust) * average


def heights():
    rows = []
    for s in ORDER:
        q = measured(pd.read_parquet(raw(s) / "floor_features.parquet"))
        for use, g in ((HOMES, q[~q.cls.isin(WORK_CLASSES)]), (WORK, q[q.cls.isin(WORK_CLASSES)])):
            rows.append([s, NAMES[s], use, len(g), *own_figure(g)])
    t = pd.DataFrame(rows, columns=["set", "city", "use", "buildings", "own", "se"])
    t["metres_per_floor"] = t.groupby("use", group_keys=False)[["own", "se"]].apply(lambda g: combine(g.own, g.se))
    t.round(3).to_csv(HEIGHTS, index=False)
    print(t.round(2).to_string())


def metres_per_floor(cls, s):
    """Metres per floor of every building in this city, by its class; endless for sheds, which have one floor."""
    t = pd.read_csv(HEIGHTS).query("set == @s").set_index("use").metres_per_floor
    return np.where(cls == ONE_FLOOR, np.inf, np.where(cls.isin(WORK_CLASSES), t[WORK], t[HOMES]))


def recorded(f, s):
    """Recorded floors and their source: the parts of the building, else the count, else height / metres per floor of the city; sheds
    have one floor."""
    per_floor = metres_per_floor(f.cls, s)
    in_parts = f.parts_share >= PARTS_COVER
    known = np.select([in_parts, f["count"] > 0, f.height > 0],
                      [np.maximum(1, f.parts_floors + f.parts_height / per_floor), f["count"], np.maximum(1, f.height / per_floor)], np.nan)
    known[known > HIGHEST] = np.nan
    how = np.select([np.isnan(known), in_parts, f["count"] > 0], ["", "parts", "floors"], "height")
    return known.astype("float32"), how


def load(s):
    """Measurements of every building of a city set, its recorded floors, the 10 m height map, and the Google height where Google
    covers the city."""
    f = pd.read_parquet(raw(s) / "floor_features.parquet")
    for name in ("height_map", "building_parts"):
        f = f.join(pd.read_parquet(raw(s) / f"{name}.parquet"))
    f["known"], f["how"] = recorded(f, s)
    f["google_h"] = pd.read_parquet(raw(s) / "google_h.parquet").google_h if covered(s) else np.float32(np.nan)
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


def google_floors(f):
    return np.where(f.cls == ONE_FLOOR, 1.0, np.maximum(1, f.google_h / GOOGLE_FLOOR_M))                 # not known where Google sees no building


def area_fold(r7, k=FOLDS):
    """Division of a city into k groups of ~5 km2 areas (H3 res 7)."""
    cells, i = np.unique(r7, return_inverse=True)
    return np.random.default_rng(7).integers(0, k, len(cells))[i]


def learn():
    """Five models, each without a fifth of the areas; and one factor per city: recorded floor area / the same as estimated by the
    model that did not see the area."""
    train, test = [], {}
    for s in ORDER:
        f = load(s)
        f["fold"] = area_fold(f.r7.to_numpy())
        f = usable(f)
        if len(f) >= FEWEST:
            train.append(draw(f).assign(set=s))
            test[s] = f.sample(min(len(f), 100_000), random_state=1)
    train = pd.concat(train, ignore_index=True)
    print("buildings learned from", train.groupby("set", sort=False).size().to_dict(), flush=True)
    MODELS.mkdir(exist_ok=True)
    estimated = {s: np.zeros(len(f)) for s, f in test.items()}
    for k in range(FOLDS):
        model = fit(train[train.fold != k], seed=k)
        model.save_model(MODELS / f"{k}.txt")
        for s, f in test.items():
            estimated[s][f.fold == k] = floors(model, f[f.fold == k])
    factor = {s: float((f.A * f.known).sum() / (f.A * estimated[s]).sum()) for s, f in test.items()}
    (MODELS / "factor.json").write_text(json.dumps(factor, indent=1))
    print("recorded / estimated floor area", {k: round(v, 2) for k, v in factor.items()})


def predict(s):
    models, factor = [lgb.Booster(model_file=MODELS / f"{k}.txt") for k in range(FOLDS)], json.loads((MODELS / "factor.json").read_text())
    f = load(s)
    recorded = f.known.notna()
    estimate, how = np.full(len(f), np.nan), "model"
    ask = f[~recorded]
    estimate[~recorded] = np.where(ask.cls == ONE_FLOOR, 1, np.maximum(1, factor.get(s, 1) * np.mean([floors(m, ask) for m in models], axis=0)))
    if covered(s) and s not in factor:
        estimate, how = np.where(f.google_h.notna(), google_floors(f), estimate), "google"
    out = pd.DataFrame({"storeys": f.known.where(recorded, estimate).astype("float32"), "src": f.how.where(recorded, how)})
    assert out.storeys.ge(1).all()
    out.to_parquet(raw(s) / "storeys.parquet")
    gfa = (f.A * out.storeys)[f.inside]
    print(f"{NAMES[s]:13s} GFA {gfa.sum() / 1e6:5.0f} million m2 | by source", (gfa.groupby(out.src).sum() / gfa.sum()).round(2).to_dict(), flush=True)


if __name__ == "__main__":
    if sys.argv[1] in ("heights", "learn"):
        globals()[sys.argv[1]]()
    for city in sys.argv[2:] if sys.argv[1] == "predict" else ():
        predict(city)
