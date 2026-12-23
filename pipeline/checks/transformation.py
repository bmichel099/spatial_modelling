"""Does the model copy local density, and what would it take to predict a place that breaks away from its surroundings?

All tests use ~70 ha sites treated as empty (surroundings from outside the site) in areas the model never saw.

part "who"      which sites are well above their surroundings, and what each model predicts for them:
                surroundings only | next door only | today's model | today's model + next door |
                no surrounding density ("conditions"): same drivers, amenities and location, but no density around as an input
part "fair"     sites picked by their conditions, not by their density: the fair version of "who", because picking sites by
                their density makes every honest prediction look too low at the top
part "new"      sites that were mostly unbuilt in 2000 (GHSL built surface) against older ones
part "levers"   from today's conditions to those of the city's existing centres, for sites across the whole city
"who" fits the models and saves the sites (2 minutes); "fair" and "new" read them. Parts can run side by side.
Run: python3 checks/transformation.py [who|fair|new|levers ...]     -> data/out/transformation.json
"""
import json
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import centres
import model_v20 as m
import tree_model as tm
from config import GHSL

b, y, city = m.b, m.y, m.city
CONDITIONS = [k for k in tm.INPUTS if k != "ctx"]
NO_AMEN = [k for k in CONDITIONS if k not in ("amen", "dif_amen")]
OUT = m.OUT / "transformation.json"


def next_door():
    """Log density of the hexagons touching the site (view 8: from outside the whole site; view 0: around one hexagon)."""
    row, dens = {x: i for i, x in enumerate(b.r9)}, y.to_numpy()
    one = [[row[z] for z in h3.grid_ring(x, 1) if z in row] for x in b.r9]
    b["next0"] = [dens[n].mean() if n else np.nan for n in one]
    b["next8"] = np.nan
    for s, g in b.groupby("r8").r9:
        own = set(h3.cell_to_children(s, 9))
        n = [row[z] for z in set().union(*(h3.grid_ring(x, 1) for x in g)) - own if z in row]
        b.loc[g.index, "next8"] = dens[n].mean() if n else np.nan
    for v in (0, 8):
        b[f"next{v}"] = b[f"next{v}"].fillna(b[f"ctx{v}"])


def one_fold(job):
    """Every model fitted without the test areas, then predicting them as empty sites."""
    test = job
    train = ~test
    out = {"surroundings only": b.loc[test, "ctx8"].to_numpy(), "next door only": b.loc[test, "next8"].to_numpy()}
    out["today's model"] = sum(tm.predict(tm.fit(train), test, 8))
    # today's model plus next door, relative to the surroundings
    slope, _ = tm.fit(train)
    rest = y - slope * b.ctx0
    rest = (rest - m.city_mean(rest, train))[train]
    x0 = tm.inputs(train, 0).assign(nxt=(b.next0 - b.ctx0)[train])
    x8 = tm.inputs(test, 8).assign(nxt=(b.next8 - b.ctx8)[test])
    t = lgb.LGBMRegressor(**tm.TREES, n_jobs=1).fit(x0, rest)
    out["today's model + next door"] = slope * b.loc[test, "ctx8"].to_numpy() + t.predict(x8)
    # no density around the site at all: what do the conditions themselves support?
    within = (y - m.city_mean(y, train))[train]
    for name, names in {"conditions": CONDITIONS, "conditions without amenities": NO_AMEN}.items():
        t = lgb.LGBMRegressor(**tm.TREES, n_jobs=1, monotone_constraints=[int(k in ("amen", "dif_amen")) for k in names])
        out[name] = t.fit(tm.inputs(train, 0, names), within).predict(tm.inputs(test, 8, names)) + m.city_mean(y, train)[test]
    return out


def predictions():
    next_door()
    folds = m.area_folds()
    tests = [folds == k for k in range(m.FOLDS)]
    pred = {}
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        for test, out in zip(tests, ex.map(one_fold, tests)):
            for k, v in out.items():
                pred.setdefault(k, np.zeros(len(b)))[test] = v
    return pred


def table(pred):
    """One row per site: observed GFA and every prediction, with its break from the surroundings."""
    t = None
    for k, v in pred.items():
        s = m.sites(v, "70 ha")
        t = s[["city", "site", "obs", "area", "ctx"]].copy() if t is None else t
        t[k] = s.pred
    mean = lambda v: v - v.groupby(t.city).transform("mean")
    t["break"] = np.exp(mean(np.log(t.obs / t.area)) - mean(t.ctx))       # density against surroundings, 1 = typical for the city
    t["centre"] = t.site.map(centres.find_centres().centre).fillna(False).astype(bool)
    return t


def who(t, names, out):
    groups = {"all sites": t.obs > 0, "half or less of surroundings": t["break"] < .5, "0.5-0.8": t["break"].between(.5, .8), "0.8-1.25": t["break"].between(.8, 1.25),
              "1.25-1.5": t["break"].between(1.25, 1.5), "1.5-2": t["break"].between(1.5, 2), "2x or more": t["break"] >= 2,
              "centres": t.centre, "centres 1.5x or more": t.centre & (t["break"] >= 1.5), "not centres 1.5x or more": ~t.centre & (t["break"] >= 1.5)}
    print(f"{'share of observed GFA that each model predicts (median site)':62s}" + "".join(f"{k[:19]:>21s}" for k in names))
    for g, i in groups.items():
        out[g] = {"n": int(i.sum()), "share": float(i.mean())} | {k: float((t[k] / t.obs)[i].median()) for k in names}
        print(f"{g:40s}{int(i.sum()):7d} sites {i.mean():6.1%} " + "".join(f"{out[g][k]:21.2f}" for k in names))
    acc = {k: (m.over_cities((t[k] / t.obs - 1).abs().groupby(t.city).median()),
               m.over_cities({c: m.r2(np.log(g.obs / g.area), np.log(g[k] / g.area)) for c, g in t.groupby("city")})) for k in names}
    out["accuracy"] = acc
    print("typical error / R2:", {k: f"{e:.1%} / {r:.3f}" for k, (e, r) in acc.items()})


def compare(t, groups, names, out):
    """Average of predicted over observed GFA (geometric) per group of sites, and how far they stand above the surroundings."""
    for g, i in groups.items():
        out[g] = {"n": int(i.sum()), "break": t["break"][i].quantile([.1, .5, .9]).round(2).tolist()} | {k: float(np.exp(np.log(t[k] / t.obs)[i].mean())) for k in names}
        print(f"{g:52s}{int(i.sum()):6d} density/surroundings {out[g]['break']} | " + " | ".join(f"{k}: {out[g][k]:.2f}" for k in names))


def conditions_of(t):
    s = b.groupby("r8").agg(rail=("d_rail_m", "min"), metro=("d_metro_m", "min"), dam=("dif8_amen", "mean"))
    t = t.merge(s, left_on="site", right_index=True)
    rank = t.groupby("city")[["dam", "ctx"]].rank(pct=True)
    return t, t[["rail", "metro"]].min(axis=1) < 800, rank.dam > .8, rank.ctx <= .5, rank.dam <= .2


def fair(t, names, out):
    t, station, lively, low, quiet = conditions_of(t)
    compare(t, {"all sites": t.obs > 0, "amenities in top fifth against surroundings": lively, "same, with a station within 800 m": lively & station,
                "same, in low-density surroundings": lively & station & low, "few amenities, dense surroundings": quiet & ~low}, names, out)


def built_surface(year):
    """Share of the ground covered by buildings in a year, 300 m around each hexagon centre (GHSL, 100 m pixels)."""
    import rasterio
    from pyproj import Transformer
    from rasterio.windows import from_bounds
    from scipy.ndimage import uniform_filter
    url = f"/vsicurl/{GHSL}/ghs-built-s/r2023a/54009/100m/{year}/GHS_BUILT_S_E{year}_GLOBE_R2023A_54009_100_V1_0.tif"
    out = np.zeros(len(b))
    lat, lon = np.array([h3.cell_to_latlng(x) for x in b.r9]).T
    with rasterio.open(url) as src:
        x, y_ = Transformer.from_crs(4326, src.crs, always_xy=True).transform(lon, lat)
        for k in np.unique(city):
            i = np.flatnonzero(city == k)
            w = from_bounds(x[i].min() - 500, y_[i].min() - 500, x[i].max() + 500, y_[i].max() + 500, src.transform).round_offsets().round_lengths()
            a = uniform_filter(src.read(1, window=w).astype(float), 3)
            t = src.window_transform(w)
            out[i] = a[((y_[i] - t.f) / t.e).astype(int), ((x[i] - t.c) / t.a).astype(int)] / 1e4
    return out


def new_sites(t, names, out):
    with ProcessPoolExecutor(3) as ex:
        s90, s00, s20 = ex.map(built_surface, (1990, 2000, 2020))
    s = pd.DataFrame({"r8": b.r8, "s90": s90, "s00": s00, "s20": s20}).groupby("r8").sum()
    t, station, lively, low, _ = conditions_of(t.merge(s, left_on="site", right_index=True))
    new, old = (t.s00 < .35 * t.s20) & (t.s20 > 0), t.s90 > .8 * t.s20
    print("new sites by city", t.city[new].value_counts().to_dict())
    compare(t, {"mostly built before 1990": old, "mostly built after 2000": new, "after 2000, amenities in top fifth": new & lively,
                "after 2000, others": new & ~lively, "after 2000, centres": new & t.centre, "before 1990, centres": old & t.centre}, names, out)
    out["by_city"] = t.city[new].value_counts().to_dict()
    away = t["break"] >= 1.5
    s = b.groupby("r8")[["integ_800", "main_road_800", "rel_cma_car", "rel_d_centre", "d_water_km", "am_ha"]].mean()
    s = t.merge(s, left_on="site", right_index=True)
    s["station within 800 m"] = station
    s["centre"] = s.centre.astype(float)
    ranks = s.groupby("city")[["integ_800", "main_road_800", "rel_cma_car", "rel_d_centre", "d_water_km", "am_ha"]].rank(pct=True)      # against all sites of the city
    s[ranks.columns] = ranks
    out["share 1.5x or more above surroundings"] = {"after 2000": float(away[new].mean()), "before 1990": float(away[old].mean())}
    out["share centres"] = {"after 2000": float(t.centre[new].mean()), "before 1990": float(t.centre[old].mean())}
    cols = ["station within 800 m", "centre", *ranks.columns]
    out["new sites that broke away against the rest"] = {c: [float(s[c][new & away].mean()), float(s[c][new & ~away].mean())] for c in cols}
    print(out["share 1.5x or more above surroundings"], out["share centres"])
    print("broke away against the rest (shares, then average rank in the city):", {k: [round(z, 2) for z in v] for k, v in out["new sites that broke away against the rest"].items()})
    for g, i in {"before 1990": old, "after 2000": new}.items():
        w = lambda v: v[i] - v[i].groupby(t.city[i]).transform("mean")
        x, o = w(t.ctx), w(np.log(t.obs / t.area))
        out[f"follows surroundings, {g}"] = {"slope": float((x * o).sum() / (x * x).sum()), "r2": float((x * o).sum() ** 2 / (x * x).sum() / (o * o).sum())}
        print(g, "slope on surroundings and R2", out[f"follows surroundings, {g}"])


def levers(out):
    """Every hexagon without a train or metro within 1 km: what changes if it gets the conditions of the city's centres?"""
    everything = np.ones(len(b), bool)
    centre = b.r8.map(centres.find_centres().centre).to_numpy(bool)
    rows = ((b.d_rail_m > 1000) & (b.d_metro_m > 1000) & ~centre).to_numpy()
    typical = lambda k: b[k].where(centre).groupby(city).transform("median")[rows]
    new = {"metro at 400 m": {"d_metro_m": 400}, "streets of a centre": {k: typical(k) for k in ("node_density_800",)},
           "main roads of a centre": {k: typical(k) for k in ("d_main_road_m",)}, "amenities of a centre": {"amen": typical("amen")}}
    new["all four"] = {k: v for d in new.values() for k, v in d.items()}
    slope, today = tm.fit(everything, jobs=2)
    t = lgb.LGBMRegressor(**tm.TREES, n_jobs=2, monotone_constraints=[int(k in ("amen", "dif_amen")) for k in CONDITIONS])
    alone = t.fit(tm.inputs(everything, 0, CONDITIONS), y - m.city_mean(y))
    x = tm.inputs(rows)
    out["sites"], out["amenities per ha, now and in centres"] = int(rows.sum()), [float(b.am_ha[rows].median()), float(b.am_ha[centre].median())]
    limits, part = pd.read_csv(Path(m.__file__).with_name("lever_limits.csv")).set_index("lever"), {}
    limit_of = dict(zip(new, ("station", "street layout", "main roads", "amenities")))
    print(out)
    above = lambda z: np.quantile(np.exp(today.predict(z) + (slope - 1) * (b.ctx0 - m.city_mean(b.ctx0))[rows]), [.5, .1, .9]).round(2).tolist()
    out["predicted density against surroundings, now"] = above(x)
    for name, change in new.items():
        z = x.copy()
        for k, v in change.items():
            z[f"dif_{k}"] += v - z[k]
            z[k] = v
        out["predicted density against surroundings, as a centre"] = above(z)                 # the last change is all four
        d = {"today's model": np.exp(today.predict(z) - today.predict(x)) - 1, "conditions": np.exp(alone.predict(z[CONDITIONS]) - alone.predict(x[CONDITIONS])) - 1}
        if name in limit_of:
            part[name] = d["today's model"].clip(*limits.loc[limit_of[name], ["low", "high"]])
        d["today's model, limited"] = part[name] if name in part else np.prod([1 + v for v in part.values()], axis=0) - 1
        out[name] = {k: np.quantile(v, [.5, .25, .75]).round(3).tolist() for k, v in d.items()}
        print(f"{name:26s}", {k: f"{v[0]:+.0%} ({v[1]:+.0%} to {v[2]:+.0%})" for k, v in out[name].items()})
    print({k: v for k, v in out.items() if k.startswith("predicted")})


if __name__ == "__main__":
    parts = sys.argv[1:] or ["who", "fair", "new", "levers"]
    out = {}
    if "who" in parts:
        pred = predictions()
        t = table(pred)
        t.to_parquet(m.OUT / "transformation_sites.parquet")
        who(t, list(pred), out.setdefault("who", {}))
    if {"fair", "new"} & set(parts):
        t = pd.read_parquet(m.OUT / "transformation_sites.parquet")
        names = ["surroundings only", "today's model", "today's model + next door", "conditions"]
        for part, run in (("fair", fair), ("new", new_sites)):
            if part in parts:
                run(t, names, out.setdefault(part, {}))
    if "levers" in parts:
        levers(out.setdefault("levers", {}))
    OUT.write_text(json.dumps((json.loads(OUT.read_text()) if OUT.exists() else {}) | out, indent=1))    # parts can run side by side
