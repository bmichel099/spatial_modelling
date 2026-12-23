"""The regression in use from v1.6 to v2.0, kept for comparison: the checks behind the documents of those versions were run with it.

The site was judged against its surroundings: log density = city + weight x density of the surroundings + weight x (site variable minus its
average in the surroundings) + ... Replaced by model.py, because that hides causes a site shares with its surroundings: distance to
the centre, and a station that serves both (docs/causes_first.md).
  MAP          with amenities per hectare (the city map)
  MASTERPLAN   with "is a centre" instead
Its last coefficients: git show 0bd2b9d:pipeline/coefficients.csv
"""
from base import *                                  # noqa: F403
from base import OUT, SITE_DRIVERS, area_folds, b, city, near, np, pd, within, y

SITE = {"train station": "d_rail_m", "metro station": "d_metro_m", "tram stop": "d_tram_m", "stops within 800 m": "stops_800",
        "junction density": "node_density_800", "main road": "d_main_road_m"}
AMENITIES = ["amenities", "amenities around"]
MAP, MASTERPLAN = [SURROUNDINGS, *SITE, *AMENITIES], [SURROUNDINGS, *SITE, "centre"]
GROUPS = {g: [k for k, v in SITE.items() if SITE_DRIVERS[v][1] == g] for g in ("Public transport", "Street layout", "Main roads")} | {"Amenities": AMENITIES}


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


def fit(x, names=MAP, rows=slice(None), weight=None):
    """One weight per variable, from the given hexagons only."""
    w = 1. if weight is None else np.sqrt(weight[rows])[:, None]
    return pd.Series(np.linalg.lstsq(within(x[names], rows) * w, within(y, rows) * np.ravel(w), rcond=None)[0], names)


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
