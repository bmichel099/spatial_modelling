"""Centre potential: how likely a location is to hold a mixed-use centre rather than mostly housing.

What counts as a centre is set by activity, not by density. Activity of a ~70 ha site = amenities + workplaces (offices,
professional, financial and public services, hotels) per hexagon, from Overture places. A centre has at least twice the
activity of its surroundings and is in the top fifth of its city. This is the residual idea of McMillen (2001) as applied to
Paris by Garcia-Lopez et al. 2015 (https://doi.org/10.2139/SSRN.2664538); places stand in for jobs, for which there is no
worldwide source.

The likelihood uses public transport, streets, main roads, location and the density of the surroundings. It leaves out
amenities and the density of the site itself, because those are what a centre brings. It is an association: stations are
often built where centres already are.

Outputs: data/out/centres.parquet, data/out/centres_summary.json      Run (after model.py): python3 centres.py
"""
import json
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import model as m
from config import DATA

WORKPLACES = {"professional_service", "financial_service", "corporate_or_business_office", "real_estate_service", "media_service",
              "design_service", "technical_service", "legal_service", "government_office", "hotel"}
INPUTS = [k for k in m.INPUTS if k not in ("amen", "dif_amen")]
CLASSES, LIMITS = ["low", "some", "strong"], [.06, .2]          # chance of a centre; about .09 on average
CLOSED = ["permanently_closed", "temporarily_closed"]


def count_places():
    amenities, workplaces = {}, {}
    for key, folder in m.FOLDERS.items():
        t = pd.read_parquet(folder / "amenities_r9.parquet")
        amenities.update(zip(t.r9, t["all"]))
        p = pd.read_parquet(DATA / ("raw" if key == "nl" else f"raw_{key}") / "overture_amenities.parquet")
        p = p[(p.conf >= .5) & p.l1.isin(WORKPLACES) & ~p.status.fillna("open").isin(CLOSED)]
        workplaces.update(pd.Series([h3.latlng_to_cell(la, lo, 9) for la, lo in zip(p.lat, p.lon)]).value_counts().to_dict())
    return amenities, workplaces


def find_centres():
    """One row per ~70 ha site: amenities and workplaces per hexagon, and whether it is a centre."""
    amenities, workplaces = count_places()
    inside, rows = set(m.cells.r9), []
    per_hexagon = lambda count, group: sum(count.get(x, 0) for x in group) / max(len(group), 1)
    for site, g in m.b.groupby("r8"):
        own = [x for x in h3.cell_to_children(site, 9) if x in inside]
        near = set().union(*(h3.grid_disk(x, max(m.RINGS)) for x in g.r9)) - set(own)
        near = [x for x in near if x in inside]
        rows.append((site, g.city.iloc[0], len(g), per_hexagon(amenities, own), per_hexagon(workplaces, own),
                     per_hexagon(amenities, near) + per_hexagon(workplaces, near)))
    s = pd.DataFrame(rows, columns=["r8", "city", "n", "amenities", "workplaces", "around"]).set_index("r8")
    s["activity"] = s.amenities + s.workplaces
    top_fifth = s.activity >= s.groupby("city").activity.transform(lambda v: v.quantile(.8))
    s["centre"] = ((s.activity + .5) / (s.around + .5) >= 2) & top_fifth
    return s


def classifier(train, target):
    return lgb.LGBMClassifier(**{**m.TREES, "n_estimators": 250}, n_jobs=1).fit(m.inputs(train, 0, INPUTS), target[train])


def _held_out(job):
    test, target = job
    trees = classifier(~test, target)
    return trees.predict_proba(m.inputs(test, 8, INPUTS))[:, 1]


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
    return float(np.mean([roc_auc_score(centre[city == k], chance[city == k]) for k in city.unique()]))


if __name__ == "__main__":
    s = find_centres()
    s["chance"], s["chance_new_city"] = likelihood(s.centre, m.area_folds()), likelihood(s.centre, m.city)
    s["cls"] = np.digitize(s.chance, LIMITS)
    q = s[s.n >= 5]
    summary = {"sites": len(q), "share_centres": float(q.centre.mean()), "auc": rank_quality(q.centre, q.chance, q.city),
               "auc_new_city": rank_quality(q.centre, q.chance_new_city, q.city),
               "classes": {c: {"share_of_sites": float((q.cls == i).mean()), "are_centres": float(q.centre[q.cls == i].mean())} for i, c in enumerate(CLASSES)}}
    s.reset_index().to_parquet(m.OUT / "centres.parquet")
    (m.OUT / "centres_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
