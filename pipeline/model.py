"""The density model: predicted GFA = baseline from the surroundings x uplift from the site's own conditions.

1. Baseline: density of the built hexagons 0.6-1.4 km away, with one slope for all cities.
2. Uplift: gradient-boosted trees (LightGBM) on what the baseline leaves unexplained. Inputs are public transport, street
   layout, main roads, location and amenity density, each as its own value and as the difference from the surroundings.
   More amenities can never lower the prediction.
3. Level: each city's predicted total equals its observed total, so differences show where a city is denser or less dense
   than its conditions suggest.

Both steps work on log density with the city average removed (city fixed effects).

Validation. Every prediction is out of fold: the model never saw the ~36 km2 area (H3 res 6) of the hexagon, or the whole
city in the "new city" test. A masterplan site is empty, so accuracy for ~70 ha (res 8) and ~5 km2 (res 7) sites takes the
surroundings from outside the whole site ("view" 8 and 7; view 0 is the single hexagon on the map).

Outputs: data/out/model_cells.parquet, data/out/model_summary.json      Run: python3 model.py   (about 2 minutes)
"""
import json
import multiprocessing as mp
import warnings
from concurrent.futures import ProcessPoolExecutor

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd

from config import OUT
from model_table import FOLDERS, RINGS, SITE_DRIVERS, built as b, cells

warnings.filterwarnings("ignore")
DRIVERS = list(SITE_DRIVERS) + ["amen"]
LABEL = {k: v[0] for k, v in SITE_DRIVERS.items()} | {"amen": "amenities per hectare", "ctx": "density of surroundings"}
GROUPS = {g: [k for k, v in SITE_DRIVERS.items() if v[1] == g] for g in ("Public transport", "Street layout", "Main roads")}
GROUPS |= {"Amenities": ["amen"], "Location": [k for k, v in SITE_DRIVERS.items() if v[1] == "Location"]}
INPUTS = DRIVERS + ["ctx"] + [f"dif_{k}" for k in DRIVERS]          # own values, density of surroundings, differences
TREES = dict(learning_rate=0.03, n_estimators=400, num_leaves=15, min_child_samples=50, subsample=0.7, subsample_freq=1,
             colsample_bytree=0.6, reg_lambda=5.0, verbose=-1)
SITES = {"9 ha": (0, "r9", 1), "70 ha": (8, "r8", 5), "5 km2": (7, "r7", 25)}    # view, unit, fewest built hexagons
FOLDS, SEED = 5, 0

city, area, y = b.city.to_numpy(), b.cell_area_m2.to_numpy(), b.log_fsi


def city_mean(v, rows=slice(None)):
    """Average of v per city over the given rows, returned for every hexagon."""
    return v[rows].groupby(city[rows]).mean().reindex(city).to_numpy()


# ---------------------------------------------------------------- inputs

def add_amenities():
    """Amenities per hectare: own hexagon, and own plus first ring (~70 ha), relative to the city average."""
    count = pd.concat([pd.read_parquet(f / "amenities_r9.parquet") for f in FOLDERS.values()]).drop_duplicates("r9").set_index("r9")["all"].to_dict()
    ha = np.array([h3.cell_area(x, "m^2") / 1e4 for x in b.r9])
    b["am_own"] = [count.get(x, 0) for x in b.r9] / ha
    b["am_ha"] = [sum(count.get(z, 0) for z in h3.grid_disk(x, 1)) for x in b.r9] / (7 * ha)
    b["amen"] = relative_amenities(b.am_ha)


def relative_amenities(per_ha):
    return np.log(per_ha / b.groupby("city").am_own.transform("mean") + .05)      # map coverage differs by country


def add_surroundings(view, neighbours):
    """neighbours: for every hexagon, the row numbers of its surroundings. Adds their density and the differences."""
    values, dens = b[list(SITE_DRIVERS) + ["am_own"]].to_numpy(float), y.to_numpy()
    empty = np.full(values.shape[1], np.nan)
    key = {id(n): n for n in neighbours}
    mean = {k: (np.nanmean(values[n], axis=0) if len(n) else empty, dens[n].mean() if len(n) else np.nan) for k, n in key.items()}
    m = np.array([mean[id(n)][0] for n in neighbours])
    new = {f"dif{view}_{k}": b[k] - m[:, j] for j, k in enumerate(SITE_DRIVERS)}
    new[f"dif{view}_amen"] = b.amen - relative_amenities(pd.Series(m[:, -1], index=b.index))
    new[f"ctx{view}"] = pd.Series([mean[id(n)][1] for n in neighbours], index=b.index).fillna(pd.Series(city_mean(y), index=b.index))
    return pd.concat([b, pd.DataFrame(new)], axis=1)


row = {x: i for i, x in enumerate(b.r9)}
add_amenities()
b = add_surroundings(0, [[row[z] for k in RINGS for z in h3.grid_ring(x, k) if z in row] for x in b.r9])
for r in (8, 7):                                    # empty site: everything within ~1.4 km of the site, but outside it
    around = {}
    for s, g in b.groupby(f"r{r}").r9:
        near = set().union(*(h3.grid_disk(x, max(RINGS)) for x in g)) - set(h3.cell_to_children(s, 9))
        around[s] = [row[z] for z in near if z in row]
    b = add_surroundings(r, [around[s] for s in b[f"r{r}"]])
b = b.copy()


def inputs(rows, view=0, names=INPUTS):
    """Model inputs for the given hexagons, with the surroundings taken from the given view."""
    source = [k if k in DRIVERS else f"ctx{view}" if k == "ctx" else k.replace("dif_", f"dif{view}_") for k in names]
    return b.loc[rows, source].set_axis(names, axis=1)


# ---------------------------------------------------------------- model

def fit(train, names=INPUTS, weight=None, jobs=1):
    """Baseline slope (within cities) and the uplift trees, from the training hexagons only."""
    x, t = b.ctx0 - city_mean(b.ctx0, train), y - city_mean(y, train)
    slope = float((x * t)[train].sum() / (x * x)[train].sum())
    rest = y - slope * b.ctx0
    rest = (rest - city_mean(rest, train))[train]
    trees = lgb.LGBMRegressor(**TREES, n_jobs=jobs, monotone_constraints=[int(k in ("amen", "dif_amen")) for k in names])
    return slope, trees.fit(inputs(train, 0, names), rest, sample_weight=None if weight is None else weight[train])


def predict(model, rows, view=0):
    """Log density before levelling: baseline and uplift."""
    slope, trees = model
    x = inputs(rows, view, trees.feature_name_)
    return slope * b.loc[rows, f"ctx{view}"].to_numpy(), trees.predict(x)


def held_out(job):
    """One validation job: fit without the test hexagons, predict them for each view."""
    test, names, views, explain = job
    m = fit(~test, names)
    parts = m[1].predict(inputs(test, 0, names), pred_contrib=True) if explain else None
    return m[0], {v: predict(m, test, v) for v in views}, parts


def area_folds(seed=SEED):
    blocks = b.r6.unique()
    order = np.random.default_rng(seed).permutation(blocks)
    return b.r6.map({k: i % FOLDS for i, k in enumerate(order)}).to_numpy()


def to_gfa(log_density):
    """GFA in m2 per hectare, each city scaled to its observed total."""
    d = np.exp(np.asarray(log_density))
    scale = b.gfa.groupby(city).sum() / pd.Series(d * area).groupby(city).sum()
    return d * pd.Series(city).map(scale).to_numpy() * 1e4


# ---------------------------------------------------------------- accuracy

def r2(obs, pred):
    return float(1 - ((obs - pred) ** 2).sum() / ((obs - obs.mean()) ** 2).sum())


def sites(log_density, size):
    """Observed and predicted GFA per site of the given size, with the density of its surroundings."""
    view, unit, fewest = SITES[size]
    t = pd.DataFrame({"city": city, "site": b[unit], "block": b.r6, "obs": b.gfa, "pred": to_gfa(log_density) * area / 1e4, "area": area, "ctx": b[f"ctx{view}"], "n": 1})
    s = t.groupby(["city", "site"]).agg(obs=("obs", "sum"), pred=("pred", "sum"), area=("area", "sum"), n=("n", "sum"), ctx=("ctx", "mean"), block=("block", "first")).reset_index()
    return s[s.n >= fewest]


def accuracy(log_density, size):
    """Typical (median) error and R2 of log density per city, and whether predicted differences are fair.

    fairness: slope of the observed on the predicted uplift over the surroundings, within cities; 1 = fair, below 1 = the
    model exaggerates differences, above 1 = it understates them (Mincer & Zarnowitz 1969).
    """
    s = sites(log_density, size)
    err, lo, lp = (s.pred / s.obs - 1).abs(), np.log(s.obs / s.area), np.log(s.pred / s.area)
    by = {k: {"r2": r2(lo[i], lp[i]), "median_error": float(err[i].median()), "within_25pct": float((err[i] <= .25).mean()), "n": len(i)}
          for k, i in s.groupby("city").groups.items()}
    within = lambda v: v - v.groupby(s.city).transform("mean")
    p, o = within(lp - s.ctx), within(lo - s.ctx)
    return {"mean": {k: float(np.mean([z[k] for z in by.values()])) for k in ("r2", "median_error", "within_25pct")}, "by_city": by,
            "uplift_r2": r2(o, p), "fairness": float((p * o).sum() / (p * p).sum()) if (p * p).sum() > 1e-9 else None, "n": len(s)}


# ---------------------------------------------------------------- run

def split(log_base, log_uplift, contributions):
    """Turn log contributions into GFA per hectare that add up exactly: baseline + groups = prediction."""
    pred = to_gfa(log_base + log_uplift)
    group = pd.DataFrame({g: contributions[:, [INPUTS.index(p + k) for k in names for p in ("", "dif_")]].sum(axis=1) for g, names in GROUPS.items()}, index=b.index)
    total = group.sum(axis=1).to_numpy()                       # the rest of the uplift (constant, density of surroundings) stays in the baseline
    base = pred / np.exp(total)
    weight = np.where(np.abs(total) > 1e-9, (pred - base) / np.where(np.abs(total) > 1e-9, total, 1), pred)
    parts = group.mul(weight, axis=0)
    assert np.allclose(base + parts.sum(axis=1), pred, rtol=1e-6)
    return pred, base, parts, group


def main():
    folds, cities = area_folds(), sorted(set(city))
    no_amen = [k for k in INPUTS if k not in ("amen", "dif_amen")]
    runs = {"model": [(folds == k, INPUTS, (0, 8, 7), True) for k in range(FOLDS)],
            "without amenities": [(folds == k, no_amen, (0, 8, 7), False) for k in range(FOLDS)],
            "new city": [(city == k, INPUTS, (0, 8), False) for k in cities],
            "new city, without amenities": [(city == k, no_amen, (0, 8), False) for k in cities]}
    jobs = [j for js in runs.values() for j in js]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        done = iter(list(ex.map(held_out, jobs)))
    results = {k: [next(done) for _ in js] for k, js in runs.items()}

    def gather(name, view):
        base, up = np.zeros(len(b)), np.zeros(len(b))
        for (test, *_), (_, out, _) in zip(runs[name], results[name]):
            base[test], up[test] = out[view]
        return base, up

    acc = {name: {size: accuracy(sum(gather(name, v[0])), size) for size, v in SITES.items() if v[0] in runs[name][0][2]} for name in runs}
    acc["surroundings only"] = {size: accuracy(b[f"ctx{v[0]}"], size) for size, v in SITES.items()}
    for name, sizes in acc.items():
        for size, a in sizes.items():
            m = a["mean"]
            print(f"{name:28s} {size:6s} typical error {m['median_error']:.3f} | R2 {m['r2']:.3f} | within 25% {m['within_25pct']:.2f} | fairness {a['fairness'] or float('nan'):.2f} | sites {a['n']}")

    contributions = np.zeros((len(b), len(INPUTS) + 1))
    for (test, *_), (_, _, parts) in zip(runs["model"], results["model"]):
        contributions[test] = parts
    pred, base, parts, group = split(*gather("model", 0), contributions)
    b["obs_ha"], b["pred_ha"], b["base_ha"] = b.gfa / area * 1e4, pred, base
    parts = parts.add_prefix("part_")
    out = cells.merge(pd.concat([b[["r9", "obs_ha", "pred_ha", "base_ha", "am_ha", "am_own"]], parts], axis=1), on="r9", how="left")
    out.to_parquet(OUT / "model_cells.parquet", index=False)

    share = lambda t: (t.abs().mean() / t.abs().mean().sum()).round(3).to_dict()
    ratio = b.obs_ha / b.pred_ha
    summary = {"cells": len(cells), "built_cells": len(b), "groups": list(GROUPS), "accuracy": acc,
               "uplift_shares": share(group), "uplift_shares_by_city": {k: share(group[city == k]) for k in cities},
               "slope": float(np.mean([r[0] for r in results["model"]])),
               "per_city": {k: {"built_cells": len(g), "median_obs_ha": float(g.obs_ha.median()), "gfa_mm2": float(g.gfa.sum() / 1e6),
                                "amenities_ha": float(g.am_own.mean()), "share_below": float((ratio[g.index] < .8).mean()),
                                "share_above": float((ratio[g.index] > 1.25).mean())} for k, g in b.groupby("city")}}
    (OUT / "model_summary.json").write_text(json.dumps(summary, indent=1))
    print("slope", round(summary["slope"], 3), "| uplift shares", summary["uplift_shares"])


if __name__ == "__main__":
    main()
