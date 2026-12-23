"""Centres: which places are one today, and how likely each place is to be one given its conditions.

Neither is shown on the map. The centres serve to measure how much more GFA goes with being one (model.py), which a masterplan with the
amenities of a centre is credited with (centre_rule.csv, docs/centre_premium.md). The likelihood serves the checks only.

What counts as a centre is set by activity, not by density. Activity of a ~70 ha site = amenities + workplaces (offices,
professional, financial and public services, hotels) per hexagon, from Overture places; they stand in for jobs, for which
there is no worldwide source. A site is a centre if its activity passes one of two published tests:
  sub-centre   significantly above a smooth surface of its city: locally weighted regression of log activity on location, over
               the nearest 50% of sites, residual above 1.64 local standard errors (McMillen 2001,
               https://ideas.repec.org/a/eee/juecon/v50y2001i3p448-473.html; 10% level, as applied to Paris by Garcia-Lopez et al.
               2015, https://doi.org/10.2139/SSRN.2664538)
  city core    above 99% of what ~70 ha would hold if the city's hexagons were shuffled at random (de Bellefon et al.,
               https://scispace.com/papers/delineating-urban-areas-using-building-density-87b1tgoa2a); needed because the smooth
               surface of the first test peaks at the core and hides it
Compared with other methods in checks/centre_methods.py.

The likelihood compares like with like, so it uses every condition that may matter for a centre, also those left out of the
density model (TESTED in model_table.py; except street integration, not measured in every city): public transport, streets, main roads, location and the density of the surroundings. It is
fitted with flexible trees (tree_model.py), as double machine learning asks for. It leaves out amenities and the density of the
site itself, because those are what a centre brings.

The model also uses the distance to the nearest secondary centre: centre sites that touch belong together, and the group nearest to
the centre point of the city (config.py) is the main centre; all other groups are secondary.

Outputs: data/out/centres.parquet, data/out/secondary_centres.parquet (km per hexagon), data/out/centres_summary.json
Run (before model.py): python3 centres.py
"""
import json
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.metrics import roc_auc_score

import base as m
import tree_model as tm
from config import DATA, SETS

WORKPLACES = {"professional_service", "financial_service", "corporate_or_business_office", "real_estate_service", "media_service",
              "design_service", "technical_service", "legal_service", "government_office", "hotel"}
CONDITIONS = [*m.SITE_DRIVERS, *(k for k in m.TESTED if k != "integ_800")]        # street integration is not measured in every city
INPUTS = CONDITIONS + ["ctx"] + [f"dif_{k}" for k in CONDITIONS]
CLOSED = ["permanently_closed", "temporarily_closed"]


def count_places():
    amenities, workplaces = {}, {}
    for key, folder in m.FOLDERS.items():
        t = pd.read_parquet(folder / "amenities_r9.parquet")
        amenities.update(zip(t.r9, t["all"]))
        p = pd.read_parquet(DATA / f"raw_{key}" / "overture_amenities.parquet")
        p = p[(p.conf >= .5) & p.l1.isin(WORKPLACES) & ~p.status.fillna("open").isin(CLOSED)]
        workplaces.update(pd.Series([h3.latlng_to_cell(la, lo, 9) for la, lo in zip(p.lat, p.lon)]).value_counts().to_dict())
    return amenities, workplaces


def smoother(sites, nearest=.5):
    """Weights that turn log activity into its locally weighted regression on location (tricube kernel), and the kernel weights."""
    lat, lon = np.array([h3.cell_to_latlng(x) for x in sites]).T
    xy = np.c_[lat * 111.32, lon * 111.32 * np.cos(np.radians(lat.mean()))]
    n, d = max(int(nearest * len(xy)), 20), np.linalg.norm(xy[:, None] - xy[None], axis=2)
    w = np.clip(1 - (d / np.partition(d, n - 1, axis=1)[:, [n - 1]]) ** 3, 0, None) ** 3
    X = np.concatenate([np.ones((*d.shape, 1)), xy[None] - xy[:, None]], axis=2)
    A = np.linalg.inv(np.einsum("pni,pn,pnj->pij", X, w, X, optimize=True))[:, 0]
    return np.einsum("pi,pni->pn", A, X, optimize=True) * w, w / w.sum(axis=1, keepdims=True)


def above_surface(activity, weights):
    """How far log activity is above the smooth surface of the city, in local standard errors."""
    v, (fit, kernel) = np.log(activity + .5), weights
    r = v - fit @ v
    return r / np.sqrt(kernel @ r ** 2)


def by_chance(counts, level=.99, runs=30):
    """Activity that ~70 ha of the city would exceed with a chance of 1% if its hexagons were shuffled."""
    rng, v = np.random.default_rng(0), np.asarray(counts, float)
    return np.quantile([rng.permutation(v)[: 7 * (len(v) // 7)].reshape(-1, 7).mean(axis=1) for _ in range(runs)], level)


def find_centres():
    """One row per ~70 ha site: amenities and workplaces per hexagon, and whether it is a centre."""
    amenities, workplaces = count_places()
    inside, rows = set(m.cells.r9), []
    for site, g in m.b.groupby("r8"):
        own = [x for x in h3.cell_to_children(site, 9) if x in inside]
        a, w = np.array([amenities.get(x, 0) for x in own]), np.array([workplaces.get(x, 0) for x in own])
        rows.append((site, g.city.iloc[0], len(g), a.mean(), w.mean(), a + w))
    s = pd.DataFrame(rows, columns=["r8", "city", "n", "amenities", "workplaces", "hexagons"]).set_index("r8")
    s["activity"] = s.amenities + s.workplaces
    for _, g in s.groupby("city"):
        s.loc[g.index, "sub_centre"] = above_surface(g.activity.to_numpy(), smoother(g.index)) > 1.64
        s.loc[g.index, "core"] = g.activity > by_chance(np.concatenate(g.hexagons.to_list()))
    s = s.astype({"sub_centre": bool, "core": bool})
    s["centre"] = s.sub_centre | s.core
    return s.drop(columns="hexagons")


def km_to_secondary(s):
    """Straight-line km from every built hexagon to the nearest secondary centre; none in the city: missing."""
    out = pd.Series(np.nan, index=m.b.index)
    points = {k: c["centre"] for v in SETS.values() for k, c in v["cities"].items()}
    for k, g in s.groupby("city"):
        flat = lambda la, lo: np.c_[np.asarray(la) * 111.32, np.asarray(lo) * 111.32 * np.cos(np.radians(points[k][1]))]
        site = {x: flat(*np.array([h3.cell_to_latlng(x)]).T)[0] for x in g.index[g.centre]}
        group = {}
        for x in site:
            if x not in group:
                stack = [x]
                while stack:
                    q = stack.pop()
                    if q not in group and q in site:
                        group[q] = x
                        stack += h3.grid_ring(q, 1)
        main = group[min(site, key=lambda x: np.hypot(*(site[x] - flat([points[k][1]], [points[k][0]])[0])))]
        second = np.array([xy for x, xy in site.items() if group[x] != main])
        rows = m.b.index[m.b.city == k]
        if len(second):
            out[rows] = cKDTree(second).query(flat(*np.array([h3.cell_to_latlng(x) for x in m.b.r9[rows]]).T))[0]
    return out


def classifier(train, target):
    return lgb.LGBMClassifier(**{**tm.TREES, "n_estimators": 250}, n_jobs=1).fit(tm.inputs(train, 0, INPUTS), target[train])


def _held_out(job):
    test, target = job
    trees = classifier(~test, target)
    return trees.predict_proba(tm.inputs(test, 8, INPUTS))[:, 1]


def likelihood(centre, group):
    """Chance of a centre per site, from models that never saw its area (group = area folds) or its city (group = city)."""
    target = m.b.r8.map(centre).to_numpy(bool)
    tests = [group == k for k in np.unique(group)]
    p = np.zeros(len(m.b))
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        for test, q in zip(tests, ex.map(_held_out, [(t, target) for t in tests])):
            p[test] = q
    return pd.Series(p).groupby(m.b.r8.to_numpy()).mean()


def rank_quality(centre, chance, city):
    """Average over cities of how often a centre is ranked above a non-centre (AUC; 0.5 = guessing)."""
    return m.over_cities({k: roc_auc_score(centre[city == k], chance[city == k]) for k in city.unique()})


if __name__ == "__main__":
    s = find_centres()
    s["chance"], s["chance_new_city"] = likelihood(s.centre, m.area_folds()), likelihood(s.centre, m.city)
    q = s[s.n >= 5]
    summary = {"sites": len(q), "share_centres": float(q.centre.mean()), "auc": rank_quality(q.centre, q.chance, q.city),
               "auc_new_city": rank_quality(q.centre, q.chance_new_city, q.city),
               "auc_outside_core": rank_quality(q.centre[~q.core], q.chance[~q.core], q.city[~q.core])}
    s.reset_index().to_parquet(m.OUT / "centres.parquet")
    pd.DataFrame({"r9": m.b.r9, "secondary_km": km_to_secondary(s)}).to_parquet(m.OUT / "secondary_centres.parquet", index=False)
    (m.OUT / "centres_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
