"""The density model: causes first, one equation, every variable with one effect that is the same in all cities.

    log(GFA per ha) = level of the city + causes + what the surroundings show beyond their own causes

Causes (CAUSES)     position in the city: minutes by car to the main centre, jobs within 15 minutes by car, distance to a secondary centre
                    public transport: rail station (by how many stations it reaches), tram stop, stops within 800 m
                    street layout: junctions within 800 m;   being a centre
Surroundings        the built hexagons 0.6-1.4 km away. If they are denser than their own causes explain (rules, land value, history), so is the
                    site, by the share Q of that difference. Their density itself is not a cause, and amenities are not in the equation: both
                    follow density (docs/causes_first.md, docs/right_variables.md)
Why two steps. Neighbours share their position in the city but not their station, so each kind of cause is measured where it varies:
  1  LOCAL causes and "centre": between neighbours, i.e. next to the same causes around the site and the density of the surroundings, which
     hold everything constant that neighbours share (it works like one fixed effect per neighbourhood; docs/interactions_fixed_effects.md)
  2  BROAD causes: across the city, on what step 1 leaves
  3  Q: what a place misses on what its surroundings miss
Each step is ordinary least squares on log density with the average of the city removed (city fixed effects). Each city's predicted total
is set equal to its observed total, so differences show where a city is denser or less dense than its conditions suggest.

A masterplan uses the same equation with its own values, two of them with a rule: a new station is credited with at most what the published
evidence supports (lever_limits.csv), and a plan counts as a centre if it has as many amenities per hectare as the sub-centres of its city
(centre_rule.csv). What a centre is worth is the same in all cities, like every other effect.

Outputs: coefficients.csv, data/out/model_cells.parquet, data/out/model_summary.json
Run (after centres.py): python3 model.py   (about 1 minute). The equation of v1.6 to v2.0 is in model_v20.py, the tree model before it in
tree_model.py.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from base import FOLDERS, OUT, SET_OF, SITES, accuracy, area, area_folds, around, b, cells, city, city_mean, near, to_gfa, y

GROUPS = {"Position in the city": ["minutes to main centre", "jobs within 15 min", "secondary centre"],
          "Public transport": ["rail station", "tram stop", "stops within 800 m"],
          "Street layout": ["street junctions"],
          "Being a centre": ["centre"]}
BROAD, LOCAL = GROUPS["Position in the city"], [*GROUPS["Public transport"], *GROUPS["Street layout"]]
CAUSES, Q = [*LOCAL, "centre", *BROAD], "what the surroundings show beyond their causes"
DENSITY, AROUND = "density", [f"{k}, around" for k in (*CAUSES, "density")]
WALK = 1.3                                          # a walk is 1.3 times the straight line


# ---------------------------------------------------------------- variables

def rail_by_reach():
    """The best open train or metro station around: closeness x log(1 + stations it reaches within 30 minutes by rail). A lone long-distance
    station counts for little, one in a dense network for a lot (station_network.py)."""
    out = np.zeros(len(b))
    for k, folder in FOLDERS.items():
        st = pd.read_parquet(folder / "stations_network.parquet")
        st = st[st.open]
        i = np.flatnonzero(b.city.map(SET_OF) == k)
        d, j = cKDTree(st[["x", "y"]]).query(b.loc[i, ["x", "y"]], k=min(8, len(st)))
        out[i] = (near(WALK * d) * np.log1p(st.reach.to_numpy()[j])).max(axis=1)
    return out


def own_values():
    """The causes of every hexagon. Minutes, jobs, stops and junctions in logs, so that an effect belongs to a change in percent."""
    centre = pd.read_parquet(OUT / "centres.parquet").set_index("r8").centre
    secondary = pd.read_parquet(OUT / "secondary_centres.parquet").set_index("r9").secondary_km
    x = pd.DataFrame({"rail station": rail_by_reach(), "tram stop": near(b.d_tram_m), "stops within 800 m": np.log1p(b.stops_800), "street junctions": np.log1p(b.node_density_800),
                      "centre": b.r8.map(centre).fillna(False).astype(float), "minutes to main centre": np.log(b.t_main),
                      "jobs within 15 min": np.log(b.jobs_15 / city_mean(b.jobs_15) + .05), "secondary centre": np.log1p(b.r9.map(secondary))}, index=b.index)[CAUSES]
    return x.fillna(x.groupby(city).transform("mean")).fillna(0)                    # no road to the centre, no secondary centre: the average


OWN = own_values().assign(**{DENSITY: y})
LEVEL = OWN.groupby(city).transform("mean")


def table(view=0):
    """Causes and density of every hexagon and of its surroundings, all minus the average of the city."""
    a = np.column_stack([around(OWN[k], view) for k in OWN]) - LEVEL.to_numpy()
    return pd.DataFrame(np.column_stack([OWN - LEVEL, a]), columns=[*OWN, *AROUND])


# ---------------------------------------------------------------- estimation

class Sums:
    """Everything least squares needs, per ~36 km2 area of each city: number of hexagons, sums, sums of products. Any choice of areas
    (training areas, one city, areas drawn at random) then takes milliseconds."""

    def __init__(self, x, rows=slice(None)):
        z, key = x.to_numpy()[rows], pd.DataFrame({"city": city, "r6": b.r6})[rows].reset_index(drop=True)
        part = key.groupby(["city", "r6"]).indices
        self.names, self.city, self.r6 = list(x), np.array([k for k, _ in part]), np.array([k for _, k in part])
        self.n = np.array([len(i) for i in part.values()], float)
        self.s = np.stack([z[i].sum(axis=0) for i in part.values()])
        self.zz = np.stack([z[i].T @ z[i] for i in part.values()])

    def within(self, weight=None):
        """Sums of products over the given areas (weight per area), with the averages of the cities removed."""
        w, total = np.ones(len(self.n)) if weight is None else np.asarray(weight, float), 0.
        for k in np.unique(self.city[w > 0]):
            i = (self.city == k) & (w > 0)
            s = w[i] @ self.s[i]
            total = total + np.tensordot(w[i], self.zz[i], 1) - np.outer(s, s) / (w[i] @ self.n[i])
        return pd.DataFrame(total, self.names, self.names)


def least_squares(g, target, names):
    return pd.Series(np.linalg.lstsq(g.loc[names, names].to_numpy(), g.loc[names, target].to_numpy(), rcond=None)[0], names, dtype=float)


def solve(g, leave=()):
    """The three steps, from sums of products. leave: causes to leave out (weight 0). Returns one weight per cause, and Q."""
    has = [k for k in CAUSES if k not in leave and g.loc[k, k] > 1e-6]             # a city without trams has no tram effect
    first = [k for k in has if k not in BROAD]
    w = least_squares(g, DENSITY, [*first, *(f"{k}, around" for k in first if k in LOCAL), f"{DENSITY}, around"])[first].reindex([*CAUSES, DENSITY]).fillna(0)
    w[DENSITY] = -1.                                                                # minus what is left of the density, as one more column
    left = pd.concat([g, (-(g[w.index] @ w)).rename("left")], axis=1)
    broad = [k for k in has if k in BROAD]
    w[broad] = least_squares(left, "left", broad)
    miss, miss_around = -w, (-w).rename(lambda k: f"{k}, around")
    between = lambda u, v: float(u @ g.loc[u.index, v.index] @ v)
    return pd.concat([w[CAUSES], pd.Series({Q: between(miss, miss_around) / between(miss_around, miss_around)})])


def parts(x, w):
    """Log density by part: one per cause, and what the surroundings show beyond their own causes."""
    p = x[CAUSES] * w[CAUSES]
    p[Q] = w[Q] * (x[f"{DENSITY}, around"] - x[AROUND[:-1]].to_numpy() @ w[CAUSES].to_numpy())
    return p


def held_out(x, sums, view=0, folds=None, leave=()):
    """Log density by part, for every hexagon from a model that did not see its fold. x: view -> table(view). Not levelled."""
    folds = area_folds() if folds is None else folds
    of_area = pd.Series(folds).groupby([city, b.r6]).first()                        # a fold is made of whole areas, or of whole cities
    fold_of, out = of_area[list(zip(sums.city, sums.r6))].to_numpy(), []
    for k in np.unique(folds):
        out.append(parts(x[view][folds == k], solve(sums.within(fold_of != k), leave)))
    return pd.concat(out).sort_index()


# ---------------------------------------------------------------- effects

# a change that a masterplan, or a better position, could bring; in the units of own_values()
CHANGE = {"minutes to main centre": ("20 minutes from the main centre instead of 30", np.log(20 / 30)), "jobs within 15 min": ("twice the jobs within 15 minutes by car", np.log(2)),
          "secondary centre": ("2 km from a secondary centre instead of 4", np.log(3 / 5)), "rail station": ("a station at 400 m that reaches 40 others, none before", (near(400) - near(5000)) * np.log(41)),
          "tram stop": ("a stop at 400 m, none before", near(400) - near(5000)), "stops within 800 m": ("8 stops instead of 4", np.log(9 / 5)),
          "street junctions": ("50% more junctions", np.log(1.5)), "centre": ("the site is a centre", 1.), Q: ("surroundings 10% denser than their causes explain", np.log(1.1))}


def effects(sums, draws=500):
    """Weight of every cause and the effect of a typical change on GFA in %. The 95% range redraws whole ~36 km2 areas within each city
    and repeats all three steps, because sites near each other are alike and each step builds on the one before. Overlap with the other
    causes (VIF), and in how many cities, fitted alone, the direction is the same."""
    g, rng = sums.within(), np.random.default_rng(0)
    w, drawn = solve(g), []
    where = [np.flatnonzero(sums.city == k) for k in np.unique(sums.city)]
    for _ in range(draws):
        times = np.zeros(len(sums.n))
        for i in where:
            times[i] = np.bincount(rng.integers(len(i), size=len(i)), minlength=len(i))
        drawn.append(solve(sums.within(times)))
    drawn = pd.DataFrame(drawn)
    alone = pd.DataFrame({k: solve(sums.within(sums.city == k)).replace(0, np.nan) for k in np.unique(sums.city)})
    size, pc = pd.Series({k: v for k, (_, v) in CHANGE.items()})[w.index], lambda v: (100 * np.expm1(v)).round(1)
    low, high = (drawn * size).quantile(.025), (drawn * size).quantile(.975)
    d = np.sqrt(np.diag(g.loc[CAUSES, CAUSES]))
    vif = pd.Series(np.diag(np.linalg.inv(g.loc[CAUSES, CAUSES] / np.outer(d, d))), CAUSES)
    return pd.DataFrame({"measured": ["across the city" if k in BROAD else "between neighbours" if k != Q else "after the causes" for k in w.index], "weight": w.round(4), "standard_error": drawn.std().round(4),
                         "overlap_vif": vif.reindex(w.index).round(2), "change": [CHANGE[k][0] for k in w.index], "effect_pct": pc(w * size), "low_pct": pc(low), "high_pct": pc(high),
                         "cities_same_direction": np.sign(alone).eq(np.sign(w), axis=0).sum(axis=1), "cities": alone.notna().sum(axis=1)}).rename_axis("variable")


# ---------------------------------------------------------------- run

def split(log_parts):
    """GFA per hectare: an average place in the city + one part per group of causes + the surroundings; the parts add up exactly."""
    group = pd.DataFrame({g: log_parts[names].sum(axis=1) for g, names in (GROUPS | {"Surroundings": [Q]}).items()})
    total = group.sum(axis=1).to_numpy()
    pred = to_gfa(total)
    base, some = pred / np.exp(total), np.abs(total) > 1e-9
    part = group.mul(np.where(some, (pred - base) / np.where(some, total, 1), pred), axis=0)
    assert np.allclose(base + part.sum(axis=1), pred, rtol=1e-6)
    return pred, base, part, group


def main():
    x = {v: table(v) for v, _, _ in SITES.values()}
    sums, acc = Sums(x[0]), {}
    for test, folds in {"model": area_folds(), "new city": city}.items():
        for size, (view, _, _) in SITES.items():
            p = held_out(x, sums, view, folds)
            acc.setdefault(test, {})[size] = accuracy(p.sum(axis=1), size)
            acc.setdefault("causes alone" + ("" if test == "model" else ", new city"), {})[size] = accuracy(p[CAUSES].sum(axis=1), size)
    acc["surroundings only"] = {size: accuracy(b[f"ctx{v}"], size) for size, (v, _, _) in SITES.items()}
    for name, sizes in acc.items():
        for size, a in sizes.items():
            m = a["mean"]
            print(f"{name:24s} {size:6s} typical error {m['median_error']:.3f} | R2 {m['r2']:.3f} | within 25% {m['within_25pct']:.2f} | fairness {a['fairness'] or float('nan'):.2f} | sites {a['n']}", flush=True)

    e = effects(sums)
    e.to_csv(Path(__file__).with_name("coefficients.csv"))
    print(e.to_string())

    pred, base, part, group = split(held_out(x, sums))
    b["obs_ha"], b["pred_ha"], b["base_ha"] = b.gfa / area * 1e4, pred, base
    out = cells.merge(pd.concat([b[["r9", "obs_ha", "pred_ha", "base_ha"]], part.add_prefix("part_")], axis=1), on="r9", how="left")
    out.to_parquet(OUT / "model_cells.parquet", index=False)

    share = lambda t: (t.abs().mean() / t.abs().mean().sum()).round(3).to_dict()
    ratio = b.obs_ha / b.pred_ha
    summary = {"cells": len(cells), "built_cells": len(b), "groups": list(group), "accuracy": acc,
               "part_shares": share(group), "part_shares_by_city": {k: share(group[city == k]) for k in sorted(set(city))},
               "per_city": {k: {"built_cells": len(g), "median_obs_ha": float(g.obs_ha.median()), "gfa_mm2": float(g.gfa.sum() / 1e6), "average_place_ha": float(g.base_ha.mean()),
                                "share_below": float((ratio[g.index] < .8).mean()), "share_above": float((ratio[g.index] > 1.25).mean())} for k, g in b.groupby("city")}}
    (OUT / "model_summary.json").write_text(json.dumps(summary, indent=1))
    print("shares of the parts", summary["part_shares"])


if __name__ == "__main__":
    main()
