"""What every version of the density model shares: the hexagons with their surroundings, the areas and cities held back for testing, and
the way accuracy is measured.

The surroundings of a hexagon are the built hexagons 0.6-1.4 km away. A masterplan site is empty, so for ~70 ha (H3 res 8) and ~5 km2 (res 7)
sites they are taken from outside the whole site ("view" 8 and 7; view 0 is the single hexagon on the map).

Validation. Every prediction is out of fold: the model never saw the ~36 km2 area (H3 res 6) of the hexagon, or the whole city in the
"new city" test. Averages count every city once, the four Dutch cities together as one.

Used by model.py (the tool), centres.py, and by the two earlier models kept for comparison: tree_model.py and model_v20.py.
"""
import warnings

import h3
import numpy as np
import pandas as pd
from scipy import sparse

from config import OUT
from model_table import FOLDERS, RINGS, SET_OF, SITE_DRIVERS, TESTED, built as b, cells

warnings.filterwarnings("ignore")
SURROUNDINGS = "density of surroundings"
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


SETS_OF_NEIGHBOURS = {}                             # view -> (matrix averaging over each different set of neighbours, which set a hexagon has)


def add_surroundings(view, neighbours):
    """neighbours: for every hexagon, the row numbers of its surroundings. Adds their density and the differences."""
    names = [*SITE_DRIVERS, *TESTED]
    values, dens = b[names + ["am_own"]].to_numpy(float), y.to_numpy()
    empty = np.full(values.shape[1], np.nan)
    key = {id(n): n for n in neighbours}
    mean = {k: (np.nanmean(values[n], axis=0) if len(n) else empty, dens[n].mean() if len(n) else np.nan) for k, n in key.items()}
    size, which = np.array([len(n) for n in key.values()]), {k: i for i, k in enumerate(key)}
    SETS_OF_NEIGHBOURS[view] = (sparse.csr_matrix((np.repeat(1 / np.maximum(size, 1), size), np.concatenate([np.asarray(n, int) for n in key.values()]), np.r_[0, size.cumsum()]), shape=(len(key), len(b))),
                                np.array([which[id(n)] for n in neighbours]))
    m = np.array([mean[id(n)][0] for n in neighbours])
    new = {f"dif{view}_{k}": b[k] - m[:, j] for j, k in enumerate(names)}
    new[f"dif{view}_amen"] = b.amen - relative_amenities(pd.Series(m[:, -1], index=b.index))
    new[f"ctx{view}"] = pd.Series([mean[id(n)][1] for n in neighbours], index=b.index).fillna(pd.Series(city_mean(y), index=b.index))
    return pd.concat([b, pd.DataFrame(new)], axis=1)


row = {x: i for i, x in enumerate(b.r9)}
add_amenities()
b = add_surroundings(0, [[row[z] for k in RINGS for z in h3.grid_ring(x, k) if z in row] for x in b.r9])
for r in (8, 7):                                    # empty site: everything within ~1.4 km of the site, but outside it
    ring = {s: set().union(*(h3.grid_disk(x, max(RINGS)) for x in g)) - set(h3.cell_to_children(s, 9)) for s, g in b.groupby(f"r{r}").r9}
    ring = {s: [row[z] for z in v if z in row] for s, v in ring.items()}
    b = add_surroundings(r, [ring[s] for s in b[f"r{r}"]])
b = b.copy()


def around(v, view=0):
    """Average of v over the surroundings; the average of the city where nothing is built around."""
    matrix, which = SETS_OF_NEIGHBOURS[view]
    some = np.diff(matrix.indptr)[which] > 0
    return np.where(some, (matrix @ np.asarray(v, float))[which], city_mean(pd.Series(np.asarray(v, float))))


def near(metres, reach=1.):
    """Closeness: 1 at the door, 0.37 at `reach` km, 0.02 at four times that. A minute more matters less the further away one is."""
    return np.exp(-metres / 1000 / reach)


def within(v, rows=slice(None)):
    """v minus the average of its city."""
    return (v[rows] - v[rows].groupby(city[rows]).transform("mean")).to_numpy()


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
    return {"mean": {k: over_cities({c: z[k] for c, z in by.items()}) for k in ("r2", "median_error", "within_25pct")}, "by_city": by,
            "uplift_r2": r2(o, p), "fairness": float((p * o).sum() / (p * p).sum()) if (p * p).sum() > 1e-9 else None, "n": len(s)}
