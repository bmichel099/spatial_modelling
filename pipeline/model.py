"""The density model: one ordinary regression. Every variable has one effect, the same in all cities.

    log(GFA per ha) = level of the city + weight x log(density of the surroundings) + weight x variable + weight x variable ...

The surroundings are the built hexagons 0.6-1.4 km away. Every other variable is how the site differs from them (terms()), so a
site like its surroundings gets their density, times what is usual in its city. Two versions of the same regression:
  MAP          with amenities per hectare: the city map, where they can be counted
  MASTERPLAN   with "is a centre" instead: a plan brings its own amenities, and entering their number would credit it with GFA
               that shops follow rather than bring. For a plan, the weight of a centre is replaced by the premium measured in its
               own city (centre_rule.csv, docs/centre_premium.md)
Fitted by least squares on log density with the city average removed (city fixed effects). Each city's predicted total is set equal
to its observed total, so differences show where a city is denser or less dense than its conditions suggest.

Validation. Every prediction is out of fold: the model never saw the ~36 km2 area (H3 res 6) of the hexagon, or the whole
city in the "new city" test. A masterplan site is empty, so accuracy for ~70 ha (res 8) and ~5 km2 (res 7) sites takes the
surroundings from outside the whole site ("view" 8 and 7; view 0 is the single hexagon on the map).

A more flexible model (decision trees, tree_model.py) was in use until v1.5 and stays as the yardstick: checks/validation.py trees.

Outputs: coefficients.csv, data/out/model_cells.parquet, data/out/model_summary.json
Run (after centres.py): python3 model.py   (about 1 minute)
"""
import json
import warnings
from pathlib import Path

import h3
import numpy as np
import pandas as pd

from config import OUT
from model_table import FOLDERS, RINGS, SET_OF, SITE_DRIVERS, TESTED, built as b, cells

warnings.filterwarnings("ignore")
SURROUNDINGS = "density of surroundings"
SITE = {"train station": "d_rail_m", "metro station": "d_metro_m", "tram stop": "d_tram_m", "stops within 800 m": "stops_800",
        "junction density": "node_density_800", "main road": "d_main_road_m"}
AMENITIES = ["amenities", "amenities around"]
MAP, MASTERPLAN = [SURROUNDINGS, *SITE, *AMENITIES], [SURROUNDINGS, *SITE, "centre"]
GROUPS = {g: [k for k, v in SITE.items() if SITE_DRIVERS[v][1] == g] for g in ("Public transport", "Street layout", "Main roads")} | {"Amenities": AMENITIES}
SITES = {"9 ha": (0, "r9", 1), "70 ha": (8, "r8", 5), "5 km2": (7, "r7", 25)}    # view, unit, fewest built hexagons
FOLDS, SEED = 5, 0

city, area, y = b.city.to_numpy(), b.cell_area_m2.to_numpy(), b.log_fsi


def city_mean(v, rows=slice(None)):
    """Average of v per city over the given rows, returned for every hexagon."""
    return v[rows].groupby(city[rows]).mean().reindex(city).to_numpy()


def over_cities(v):
    """Average of a figure per city, every city counted once; the four Dutch cities are one region and count as one city together."""
    v = pd.Series(v)
    return float(v.groupby(v.index.map(SET_OF)).mean().mean())


# ---------------------------------------------------------------- variables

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
    names = [*SITE_DRIVERS, *TESTED]
    values, dens = b[names + ["am_own"]].to_numpy(float), y.to_numpy()
    empty = np.full(values.shape[1], np.nan)
    key = {id(n): n for n in neighbours}
    mean = {k: (np.nanmean(values[n], axis=0) if len(n) else empty, dens[n].mean() if len(n) else np.nan) for k, n in key.items()}
    m = np.array([mean[id(n)][0] for n in neighbours])
    new = {f"dif{view}_{k}": b[k] - m[:, j] for j, k in enumerate(names)}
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


def near(metres, reach=1.):
    """Closeness: 1 at the door, 0.37 at `reach` km, 0.02 at four times that. A minute more matters less the further away one is."""
    return np.exp(-metres / 1000 / reach)


ROAD_REACH = .5                                    # km; stations reach further than main roads
FORM = {k: (lambda v: near(v, ROAD_REACH)) if k == "main road" else near if v.startswith("d_") else np.log1p for k, v in SITE.items()}


def terms(view=0):
    """The variables of the regression. Stations and main roads: closeness; stops, junctions and amenities: logarithm; each site
    variable minus its average in the surroundings (0 = like the surroundings)."""
    x = {SURROUNDINGS: b[f"ctx{view}"]}
    for name, k in SITE.items():
        x[name] = FORM[name](b[k]) - FORM[name]((b[k] - b[f"dif{view}_{k}"]).clip(lower=0))
    x["amenities"], x["amenities around"] = b.amen, b.amen - b[f"dif{view}_amen"]
    x["centre"] = b.r8.map(pd.read_parquet(OUT / "centres.parquet").set_index("r8").centre).fillna(False).astype(float)
    return pd.DataFrame(x).fillna(0)


# ---------------------------------------------------------------- model

def within(v, rows=slice(None)):
    """v minus the average of its city."""
    return (v[rows] - v[rows].groupby(city[rows]).transform("mean")).to_numpy()


def fit(x, names=MAP, rows=slice(None), weight=None):
    """One weight per variable, from the given hexagons only."""
    w = 1. if weight is None else np.sqrt(weight[rows])[:, None]
    return pd.Series(np.linalg.lstsq(within(x[names], rows) * w, within(y, rows) * np.ravel(w), rcond=None)[0], names)


def area_folds(seed=SEED):
    blocks = b.r6.unique()
    order = np.random.default_rng(seed).permutation(blocks)
    return b.r6.map({k: i % FOLDS for i, k in enumerate(order)}).to_numpy()


def held_out(x, names=MAP, view=0, folds=None, weights=None):
    """Log density of every hexagon before levelling, by a model that did not see its fold. x: view -> terms(view)."""
    folds = area_folds() if folds is None else folds
    p = np.zeros(len(b))
    for k in np.unique(folds):
        w = fit(x[0], names, folds != k)
        p[folds == k] = x[view].loc[folds == k, names].to_numpy() @ w
        if weights is not None:
            weights[k] = w
    return p


def to_gfa(log_density):
    """GFA in m2 per hectare, each city scaled to its observed total."""
    d = np.exp(np.asarray(log_density))
    scale = b.gfa.groupby(city).sum() / pd.Series(d * area).groupby(city).sum()
    return d * pd.Series(city).map(scale).to_numpy() * 1e4


# ---------------------------------------------------------------- effects

# a change that a masterplan could make to the site itself, in the units of terms()
station = near(400) - near(1050)                   # 400 m from the site, about 1 km from the surroundings
CHANGE = {SURROUNDINGS: ("surroundings 10% denser", np.log(1.1)), "train station": ("station at 400 m, none before", station),
          "metro station": ("station at 400 m, none before", station), "tram stop": ("stop at 400 m, none before", station),
          "stops within 800 m": ("8 stops instead of 4", np.log(9 / 5)), "junction density": ("50% more junctions than around", np.log(1.5)),
          "main road": ("a main road at 100 m instead of 500 m", near(100, ROAD_REACH) - near(500, ROAD_REACH)),
          "centre": ("the site is a centre", 1.), "amenities": ("twice the amenities, same surroundings", np.log(2))}


def effects(x, names):
    """Weight of every variable; standard error clustered on ~36 km2 areas (sites near each other are alike); overlap with the
    others (VIF); the effect of a typical change on GFA in % with its 95% range; and in how many cities, fitted alone, the
    direction is the same."""
    X = within(x[names])
    w = fit(x, names)
    bread = np.linalg.inv(X.T @ X)
    score = pd.DataFrame(X * (within(y) - X @ w)[:, None]).groupby(b.r6.to_numpy()).sum().to_numpy()
    se = np.sqrt(np.diag(bread @ (score.T @ score) @ bread) * len(score) / (len(score) - 1))
    alone = {}
    for k in np.unique(city):                       # a city without trams has no tram effect
        has = [n for n in names if within(x[n], city == k).std() > 1e-6]
        alone[k] = fit(x, has, city == k)
    alone = pd.DataFrame(alone).reindex(names)
    size = np.array([CHANGE.get(k, ("", np.nan))[1] for k in names])
    pc = lambda v: (100 * np.expm1(v * size)).round(1)
    return pd.DataFrame({"weight": w.round(4), "standard_error": se.round(4), "overlap_vif": np.diag(np.linalg.inv(np.corrcoef(X.T))).round(2),
                         "change": [CHANGE.get(k, ("",))[0] for k in names], "effect_pct": pc(w), "low_pct": pc(w - 1.96 * se), "high_pct": pc(w + 1.96 * se),
                         "cities_same_direction": np.sign(alone).eq(np.sign(w), axis=0).sum(axis=1), "cities": alone.notna().sum(axis=1)}).rename_axis("variable")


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
    return {"mean": {k: over_cities({c: z[k] for c, z in by.items()}) for k in ("r2", "median_error", "within_25pct")}, "by_city": by,
            "uplift_r2": r2(o, p), "fairness": float((p * o).sum() / (p * p).sum()) if (p * p).sum() > 1e-9 else None, "n": len(s)}


# ---------------------------------------------------------------- run

def split(log_density, x, weights, folds):
    """GFA per hectare as baseline (the surroundings) + one part per group of variables; the parts add up exactly."""
    w = pd.DataFrame(weights).T.loc[folds].to_numpy()                                     # the weights each hexagon was predicted with
    effect = pd.DataFrame(x[MAP].to_numpy() * w, columns=MAP, index=b.index)
    group = pd.DataFrame({g: effect[names].sum(axis=1) for g, names in GROUPS.items()})
    pred, total = to_gfa(log_density), group.sum(axis=1).to_numpy()
    base = pred / np.exp(total)
    some = np.abs(total) > 1e-9
    parts = group.mul(np.where(some, (pred - base) / np.where(some, total, 1), pred), axis=0)
    assert np.allclose(base + parts.sum(axis=1), pred, rtol=1e-6)
    return pred, base, parts, group


def main():
    folds, weights = area_folds(), {}
    x = {v: terms(v) for v, _, _ in SITES.values()}
    versions = {"model": MAP, "without amenities": [SURROUNDINGS, *SITE], "masterplan": MASTERPLAN}
    acc = {name: {size: accuracy(held_out(x, names, v[0], folds), size) for size, v in SITES.items()} for name, names in versions.items()}
    acc |= {"new city" + ("" if name == "model" else f", {name}"): {size: accuracy(held_out(x, names, v[0], city), size) for size, v in SITES.items()} for name, names in versions.items()}
    acc["surroundings only"] = {size: accuracy(b[f"ctx{v[0]}"], size) for size, v in SITES.items()}
    for name, sizes in acc.items():
        for size, a in sizes.items():
            m = a["mean"]
            print(f"{name:28s} {size:6s} typical error {m['median_error']:.3f} | R2 {m['r2']:.3f} | within 25% {m['within_25pct']:.2f} | fairness {a['fairness'] or float('nan'):.2f} | sites {a['n']}")

    table = pd.concat({"map": effects(x[0], MAP), "masterplan": effects(x[0], MASTERPLAN)}, names=["version"])
    table.to_csv(Path(__file__).with_name("coefficients.csv"))
    print(table.to_string())

    pred, base, parts, group = split(held_out(x, MAP, 0, folds, weights), x[0], weights, folds)
    b["obs_ha"], b["pred_ha"], b["base_ha"] = b.gfa / area * 1e4, pred, base
    out = cells.merge(pd.concat([b[["r9", "obs_ha", "pred_ha", "base_ha", "am_ha", "am_own"]], parts.add_prefix("part_")], axis=1), on="r9", how="left")
    out.to_parquet(OUT / "model_cells.parquet", index=False)

    share = lambda t: (t.abs().mean() / t.abs().mean().sum()).round(3).to_dict()
    ratio = b.obs_ha / b.pred_ha
    summary = {"cells": len(cells), "built_cells": len(b), "groups": list(GROUPS), "accuracy": acc,
               "uplift_shares": share(group), "uplift_shares_by_city": {k: share(group[city == k]) for k in sorted(set(city))},
               "per_city": {k: {"built_cells": len(g), "median_obs_ha": float(g.obs_ha.median()), "gfa_mm2": float(g.gfa.sum() / 1e6),
                                "amenities_ha": float(g.am_own.mean()), "share_below": float((ratio[g.index] < .8).mean()),
                                "share_above": float((ratio[g.index] > 1.25).mean())} for k, g in b.groupby("city")}}
    (OUT / "model_summary.json").write_text(json.dumps(summary, indent=1))
    print("shares of the adjustments", summary["uplift_shares"])


if __name__ == "__main__":
    main()
