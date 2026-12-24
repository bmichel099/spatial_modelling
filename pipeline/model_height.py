"""The height model: how tall the buildings of a place are compared with the rest of their city, from its drivers alone.

    log(outcome) = level of the city + drivers in place + the same drivers in the surroundings (0.6-1.4 km) and in the wider area (~36 km2)

Outcomes   average floors (the main one), tall floors (the floors that the tallest tenth of the floor area reaches), coverage of usable land.
           Floor area = average floors x coverage of usable land x usable land; usable land leaves out water and parks
Drivers    a closed list, the same for every outcome. The height or density of a place or its surroundings is never an input
Centres    minutes to the nearest published business centre, or to the present centre of config.py in the six cities without one (main_centres.py)
Read as    only the drivers in place, and only those that pass the rule in docs/height_model.md, section 1. Minutes to the main centre are a
           description, not an effect: closeness can look more important than it is (docs/published_centres.md, section 9). The surroundings and
           the wider area are there to compare a place with its neighbours: the SLX model at two scales (https://doi.org/10.1080/17421772.2018.1468571)
Ranges     cities are the unit: one city left out at a time (CV3, t with G-1) and a restricted wild cluster bootstrap
           (https://doi.org/10.1016/j.jeconom.2022.04.001). The four Dutch cities count as one
Range of a site: the errors in cities the equation has not seen

Outputs: height_coefficients.csv, data/out/height_cells.parquet
Run (after model.py, s11, terrain_airports.py and main_centres.py for every city):  python3 model_height.py      (about a minute)
Checks: checks/height_model.py, checks/height_simulation.py, checks/published_centres.py, checks/centre_simulation.py. The live model is still model.py.
"""
import numpy as np
import pandas as pd
from scipy.stats import t as student

from base import FOLDERS, SET_OF, SITES, around, b, city, near
from config import OUT, ROOT
from main_centres import PRIME
from model import CHANGE as OLD, OWN

NEARBY = ["rail station", "tram stop", "street junctions", "water", "park", "slope"]                  # these differ between neighbours
DRIVERS, JOBS = ["minutes to main centre", *NEARBY], "access to jobs"                                 # access to jobs only as a check, in the place of minutes
CHANGE = {k: OLD[k] for k in DRIVERS[:4]} | {
    "water": ("water at 400 m instead of 2 km", near(400) - near(2000)), "park": ("a park at 400 m instead of 2 km", near(400) - near(2000)),
    "slope": ("a slope of 10% instead of 2%", np.log(11 / 3)), JOBS: ("twice the jobs in reach by car, near ones counting more", np.log(2))}
FLOORS, TALL, COVER = "average floors", "tall floors", "coverage of usable land"
OUTCOMES = {FLOORS: ("gfa", "foot"), TALL: ("tall", "foot"), COVER: ("foot", "usable_m2")}            # one total divided by another
RECORDED = ["amsterdam", "london", "new_york", "prague", "rome", "seoul", "singapore", "houston"]     # at least half of the floor area rests on recorded floors or heights
SHARE, RUNWAY_M, LEAST_M = .8, 4000, 30                                                               # range of a site; warning near runways; height left worth giving

sets = np.array([SET_OF[k] for k in city])
NAMES = np.unique(sets)
within = lambda t: (t - t.groupby(city).transform("mean")).to_numpy()


# ---------------------------------------------------------------- data

def read(name, key):
    return pd.concat([pd.read_parquet(f / name) for f in FOLDERS.values()]).drop_duplicates(key).set_index(key)


floors_of = read("hex_floors.parquet", "hexagon")                                                     # 10 ha and 70 ha, from the buildings themselves (s11)
terrain = read("terrain_r9.parquet", "r9").reindex(b.r9).reset_index(drop=True)
b["usable_m2"] = (b.cell_area_m2 - b.water_m2 - b.parks_m2).clip(lower=.2 * b.cell_area_m2)
b["tall"] = floors_of.floors_top10.reindex(b.r9).to_numpy() * b.foot
minutes = read("centre_minutes.parquet", "r9").reindex(b.r9).reset_index(drop=True)
OWN = OWN[DRIVERS[:4]].assign(**{"water": near(1000 * b.d_water_km), "park": near(1000 * b.d_park_km), "slope": np.log1p(terrain.slope), JOBS: b.log_cma_car})
OWN, LARGEST, PRESENT = (OWN.assign(**{DRIVERS[0]: np.log(minutes[k])}) for k in ("nearest", "largest", "present"))
COVERED = np.isin(city, list(PRIME))                                                                  # the 18 cities with a published centre
Y = within(pd.DataFrame({k: np.log(b[a] / b[c]) for k, (a, c) in OUTCOMES.items()}))
assert np.isfinite(Y).all() and OWN.notna().all().all()


def design(drivers=DRIVERS, wider=True, own=OWN):
    """The drivers in place, in the surroundings and in the wider area, minus the average of the city."""
    local = [k for k in drivers if k in NEARBY or k not in CHANGE]                                    # a control that is not on the list counts as local
    t = own[drivers].assign(**{f"{k}, surroundings": around(own[k]) for k in local})
    return within(t.assign(**{f"{k}, wider area": own[k].groupby([city, b.r6]).transform("mean") for k in local}) if wider else t)


# ---------------------------------------------------------------- estimation

def sums(X, y, rows=slice(None), equal=False):
    """Sums of products per city: all that least squares needs, so that leaving out a city takes no time. rows: whole cities only."""
    use = np.zeros(len(b), bool)
    use[rows] = True
    part = [np.flatnonzero((sets == k) & use) for k in np.unique(sets[rows])]
    w = [1 / len(i) if equal else 1. for i in part]
    return np.stack([a * X[i].T @ X[i] for a, i in zip(w, part)]), np.stack([a * X[i].T @ y[i] for a, i in zip(w, part)])


solve = lambda xx, xy: np.linalg.pinv(xx) @ xy


def fit(xx, xy):
    """Weights, their CV3 standard errors, and the weights without each city."""
    G, beta = len(xx), solve(xx.sum(0), xy.sum(0))
    without = np.stack([solve(xx.sum(0) - xx[g], xy.sum(0) - xy[g]) for g in range(G)])
    return beta, np.sqrt((G - 1) / G * ((without - beta) ** 2).sum(0)), without


def p_value(xx, xy, j, draws=9999):
    """Restricted wild cluster bootstrap of "driver j has no effect"."""
    G, K = xx.shape[:2]
    rng, keep, null, A = np.random.default_rng(0), np.arange(K) != j, np.zeros(K), np.linalg.pinv(xx.sum(0))
    v = rng.choice([-1., 1.], (draws, G)) if G > 12 else rng.choice([*np.sqrt([.5, 1, 1.5]), *-np.sqrt([.5, 1, 1.5])], (draws, G))      # few cities: six values
    null[keep] = solve(xx.sum(0)[np.ix_(keep, keep)], xy.sum(0)[keep])
    size = lambda shift, score: np.abs(shift) / np.sqrt((score ** 2).sum(-1))
    u, a, beta = xy - xx @ null, xx @ A[j], A @ xy.sum(0)
    move = v @ (u @ A)
    return float((size(move[:, j], v * (u @ A[j]) - move @ a.T) >= size(beta[j], (xy - xx @ beta) @ A[j])).mean())


def poisson(X, top, bottom):
    """The same equation for the total itself: total = bottom x exp(level + drivers). Not misled if the scatter differs between places."""
    code, y, base, beta = pd.factorize(city)[0], b[top].to_numpy(), b[bottom].to_numpy(), np.zeros(X.shape[1])
    for _ in range(50):
        mu = base * np.exp(X @ beta)
        mu *= (np.bincount(code, y) / np.bincount(code, mu))[code]
        Z = X - (np.stack([np.bincount(code, mu * c) for c in X.T], 1) / np.bincount(code, mu)[:, None])[code]
        step = solve(Z.T @ (mu[:, None] * Z), Z.T @ (y - mu))
        beta += step
        if np.abs(step).max() < 1e-8:
            return beta


def percent(beta, drivers=DRIVERS):
    return 100 * np.expm1(np.asarray(beta)[..., :len(drivers)] * [CHANGE[k][1] if k in CHANGE else np.nan for k in drivers])


def effects(xx, xy, drivers=DRIVERS, test=False):
    """Effect in % of every driver in place, with its 95% range and how many cities agree on the direction."""
    n, (beta, se, _) = len(drivers), fit(xx, xy)
    reach = student.ppf(.975, len(xx) - 1) * se
    low, high = np.sort([percent(beta - reach, drivers), percent(beta + reach, drivers)], 0)
    has = np.array([np.diag(q)[:n] > 1e-9 for q in xx])                                               # a city without trams has no tram effect
    alone = np.array([solve(q, r)[:n] for q, r in zip(xx, xy)])
    t = pd.DataFrame({"effect": percent(beta, drivers), "low": low, "high": high, "cities": ((np.sign(alone) == np.sign(beta[:n])) & has).sum(0), "of": has.sum(0)}, drivers)
    return t.assign(P=[p_value(xx, xy, j) for j in range(n)]) if test else t


def judge(outcome, drivers=DRIVERS, own=OWN):
    """The rule of docs/height_model.md: effects, the other choices, and the label of every driver. Three choices were added with the published
    centres (docs/published_centres.md); own=PRESENT gives the result with the present centres, by the five choices there were then."""
    y, X, swap = Y[:, list(OUTCOMES).index(outcome)], design(drivers, own=own), [{DRIVERS[0]: JOBS, JOBS: DRIVERS[0]}.get(k, k) for k in drivers]
    get = lambda f, names=drivers: percent(f[0], names)
    t, eight = effects(*sums(X, y), drivers, True), effects(*sums(X, y, np.isin(city, RECORDED)), drivers, True)
    others = pd.DataFrame({"recorded floors": eight.effect.to_numpy(), "every city counts the same": get(fit(*sums(X, y, equal=True))), "Poisson": percent(poisson(X, *OUTCOMES[outcome]), drivers),
                           "without the wider area": get(fit(*sums(design(drivers, False, own), y))), f"{swap[0]} instead": get(fit(*sums(design(swap, own=own), y)), swap)}, drivers)
    if own is OWN:
        others = others.assign(**{"largest centre": get(fit(*sums(design(drivers, own=LARGEST), y))), "present centres": get(fit(*sums(design(drivers, own=PRESENT), y))), "18 covered cities": get(fit(*sums(X, y, COVERED)))})
    t = t.join(eight.add_prefix("eight: "))
    t["eight / all"] = np.log1p(t["eight: effect"] / 100) / np.log1p(t.effect / 100)
    minimum, agree = np.ceil(.75 * t.of), (np.sign(others).T == np.sign(t.effect)).T
    holds = pd.DataFrame({"range includes zero": (t.low > 0) | (t.high < 0), "eight cities point the other way": agree["recorded floors"], "another choice points the other way": agree.drop(columns="recorded floors").all(axis=1)})
    if outcome == TALL:
        holds["less than half the size in the eight cities"] = t["eight / all"] >= .5
    t["label"] = np.where(holds.all(axis=1) & (t.cities > minimum), "passes", np.where(holds.all(axis=1) & (t.cities >= minimum - 1), "borderline", "fails"))
    holds["too few cities agree"] = t.cities >= minimum - 1
    t["because"] = [", ".join(holds.columns[~r]) for r in holds.to_numpy()]
    return t, others


def spread(outcome, drivers=DRIVERS, own=OWN):
    """Each effect in each city alone (errors by areas of ~5 km2), combined by random effects (DerSimonian-Laird): the average, how much the
    effect really differs between cities, and the range to expect in a new city (t with k-2)."""
    y, X, n, alone = Y[:, list(OUTCOMES).index(outcome)], design(drivers, own=own), len(drivers), {}
    for k in NAMES:
        i = np.flatnonzero(sets == k)
        have = np.flatnonzero((X[i] ** 2).sum(0) > 1e-9)
        Z, A = X[i][:, have], np.linalg.pinv(X[i][:, have].T @ X[i][:, have])
        w = A @ (Z.T @ y[i])
        s = pd.DataFrame(Z * (y[i] - Z @ w)[:, None]).groupby(b.r7.to_numpy()[i]).sum().to_numpy()
        V = A @ (s.T @ s) @ A * len(s) / (len(s) - 1)
        alone[k] = pd.DataFrame({"w": w, "v": np.diag(V)}, have).reindex(range(n))
    out = []
    for j, d in enumerate(drivers):
        w, v = (np.array([q[c][j] for q in alone.values()]) for c in "wv")
        w, v = w[~np.isnan(w)], v[~np.isnan(w)]
        a, k = 1 / v, len(w)
        q = (a * (w - (a * w).sum() / a.sum()) ** 2).sum()
        tau2 = max(0, (q - k + 1) / (a.sum() - (a ** 2).sum() / a.sum()))
        a = 1 / (v + tau2)
        mean = (a * w).sum() / a.sum()
        reach = student.ppf(.975, k - 2) * np.sqrt(tau2 + 1 / a.sum())
        low, high = np.sort(100 * np.expm1((mean + np.array([-reach, reach])) * CHANGE[d][1]))
        out.append({"average of cities": 100 * np.expm1(mean * CHANGE[d][1]), "sd between cities": abs(np.sqrt(tau2) * CHANGE[d][1]), "new city: low": low, "new city: high": high})
    each = pd.DataFrame({k: percent(q.w.to_numpy(), drivers) for k, q in alone.items()}, drivers).T
    return pd.DataFrame(out, drivers), each


# ---------------------------------------------------------------- levels and ranges

def places(size, floors, cover, tall):
    """Observed and expected values of every place of the given size. Expected values come in without a level and get the one of their city."""
    unit, fewest = SITES[size][1:]
    foot = cover * b.usable_m2
    t = pd.DataFrame({"city": city, "hexagon": b[unit], "gfa": b.gfa, "foot": b.foot, "usable": b.usable_m2, "p_foot": foot, "p_gfa": floors * foot, "p_tall": tall * floors * foot, "n": 1}).groupby(["city", "hexagon"]).sum().reset_index()
    t = t[t.n >= fewest].reset_index(drop=True)
    o = pd.DataFrame({FLOORS: t.gfa / t.foot, TALL: floors_of.floors_top10.reindex(t.hexagon).to_numpy(), COVER: t.foot / t.usable})
    p = pd.DataFrame({FLOORS: t.p_gfa / t.p_foot, TALL: t.p_tall / t.p_gfa, COVER: t.p_foot / t.usable})
    weight = {FLOORS: t.foot, TALL: t.foot, COVER: t.usable}
    total = lambda v: v.groupby(t.city).transform("sum")
    level = pd.DataFrame({k: total(o[k] * weight[k]) / total(p[k] * weight[k]) for k in OUTCOMES})
    return t[["city", "hexagon"]].assign(set=t.city.map(SET_OF)), o, p * level, level


def expected(X, beta):
    """Average floors, coverage and tall floors of every hexagon, without level. beta: one column per outcome."""
    e = np.exp(X @ beta)
    return e[:, 0], e[:, 2], e[:, 1]


def quantile(v, w, q):
    i = np.argsort(v)
    c = np.cumsum(w[i])
    return np.interp(q * c[-1], c - w[i] / 2, v[i])


def site_range(error, group):
    """Lowest and highest tenth of log(observed / expected), every city counting the same."""
    w = 1 / pd.Series(group).map(pd.Series(group).value_counts()).to_numpy()
    return [quantile(error, w, q) for q in ((1 - SHARE) / 2, (1 + SHARE) / 2)]


def unseen(X, xx, xy, leave=()):
    """Weights for every city from the other cities (and without "leave"), as one prediction for all hexagons."""
    e = np.empty((len(b), len(OUTCOMES)))
    use = ~np.isin(NAMES, leave)
    for g, k in enumerate(NAMES):
        i = sets == k
        keep = use & (NAMES != k)
        e[i] = np.exp(X[i] @ solve(xx[keep].sum(0), xy[keep].sum(0)))
    return e[:, 0], e[:, 2], e[:, 1]


def main():
    X = design()
    xx, xy = sums(X, Y)
    beta, columns = fit(xx, xy)[0], [(k, w) for w, names in (("in place", DRIVERS), ("surroundings", NEARBY), ("wider area", NEARBY)) for k in names]
    rows = []
    for j, outcome in enumerate(OUTCOMES):
        t, others = judge(outcome)
        t["read as"] = np.where(t.label != "passes", "", np.where(t.index == DRIVERS[0], "description", "effect"))
        t = t.join(spread(outcome)[0]).join(others.add_prefix("other: "))
        t.insert(0, "change", [CHANGE[k][0] for k in DRIVERS])
        print(f"\n{outcome.upper()}\n" + t[["effect", "low", "high", "P", "cities", "of", "eight: effect", "eight: low", "eight: high", "eight / all", "new city: low", "new city: high", "label", "read as", "because"]].round(3).to_string(), flush=True)
        r = pd.DataFrame(columns, columns=["driver", "where"]).assign(outcome=outcome, coefficient=beta[:, j])
        rows.append(r.merge(t.rename_axis("driver").reset_index().assign(where="in place"), how="left", on=["driver", "where"]))
    cells = []
    for size in ("9 ha", "70 ha"):
        t, o, p, level = places(size, *expected(X, beta))
        _, _, q, _ = places(size, *unseen(X, xx, xy))
        for k in OUTCOMES:
            short = k.split(" of ")[0]
            low, high = site_range(np.log(o[k] / q[k]).to_numpy(), t.set)
            t = t.assign(**{short: o[k], f"{short}, expected": p[k], f"{short}, expected from other cities": q[k], f"{short}, low": p[k] * np.exp(low), f"{short}, high": p[k] * np.exp(high), f"{short}, level": level[k]})
            rows.append(pd.DataFrame([{"outcome": k, "driver": f"{SHARE:.0%} range of a place of {size}, times the expected value", "low": np.exp(low), "high": np.exp(high)}]))
        unit = SITES[size][1]
        near_runway = terrain.groupby(b[unit].to_numpy()).agg(runway=("runway_m", "min"), left=("limit_m", "min")).reindex(t.hexagon)
        warn = near_runway.runway.to_numpy() <= RUNWAY_M
        cells.append(t.assign(size=size, airport_warning=warn, airport_height_left_m=np.where(warn & (near_runway.left >= LEAST_M), near_runway.left, np.nan)))
    pd.concat(rows).to_csv(ROOT / "pipeline/height_coefficients.csv", index=False, float_format="%.6g")
    cells = pd.concat(cells, ignore_index=True)
    cells.to_parquet(OUT / "height_cells.parquet")
    print("\nplaces", cells.groupby("size").size().to_dict(), "| with an airport warning", int(cells.airport_warning.sum()), "| of them with a height left", int(cells.airport_height_left_m.notna().sum()))


if __name__ == "__main__":
    main()
