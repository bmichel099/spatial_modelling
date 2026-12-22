"""How much does predicted GFA move when a masterplan lever changes?

Test sites: hexagons in the outer half of each city with no train or metro within 2 km. Two models: with amenity density, and
without it, because a station often brings shops: with amenities held fixed only the station's own part shows.

These are patterns between existing places, not proven effects. "limited" keeps each lever within what published studies
support (lever_limits.csv, evidence in docs/lever_evidence_v12.md); a package multiplies its limited parts.
Run: python3 checks/levers.py     -> data/out/levers.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import centres
import model as m

b = m.b
everything = np.ones(len(b), bool)
no_amen = [k for k in m.INPUTS if k not in ("amen", "dif_amen")]
MODELS = {"with amenities": (m.fit(everything, jobs=4)[1], m.INPUTS), "without amenities": (m.fit(everything, no_amen, jobs=4)[1], no_amen)}
outer = b.rel_d_centre > b.groupby("city").rel_d_centre.transform("median")
rows = (outer & (b.d_rail_m > 2000) & (b.d_metro_m > 2000)).to_numpy()
sites = m.inputs(rows)


def quantile(k, q):
    return b.groupby("city")[k].transform(lambda v: v.quantile(q))[rows]


def change(x, new):
    x = x.copy()
    for k, v in new.items():
        x[f"dif_{k}"] += v - x[k]
        x[k] = v
    return x


STREETS = ("integ_800", "node_density_800")
low_roads = {"main_road_800": quantile("main_road_800", .25), "d_main_road_m": quantile("d_main_road_m", .75)}
high_roads = {"main_road_800": quantile("main_road_800", .75), "d_main_road_m": quantile("d_main_road_m", .25)}
mid_streets, good_streets = {k: quantile(k, .25) for k in STREETS}, {k: quantile(k, .75) for k in STREETS}
more_amenities = {"amen": m.relative_amenities(2 * b.am_ha)[rows]}
LEVERS = {
    "metro station at 400 m": ({}, {"d_metro_m": 400}),
    "train station at 400 m": ({}, {"d_rail_m": 400}),
    "tram stop at 400 m": ({}, {"d_tram_m": 400}),
    "main roads, 25th to 75th percentile": (low_roads, high_roads),
    "street layout, 25th to 75th percentile": (mid_streets, good_streets),
    "amenities doubled": ({}, more_amenities),
    "package: metro, streets and amenities": (mid_streets, {"d_metro_m": 400} | good_streets | more_amenities),
}
LIMIT_OF = {"metro station at 400 m": "station", "train station at 400 m": "station", "tram stop at 400 m": "station",
            "main roads, 25th to 75th percentile": "main roads", "street layout, 25th to 75th percentile": "street layout",
            "amenities doubled": "amenities"}
PACKAGE = ("metro station at 400 m", "street layout, 25th to 75th percentile", "amenities doubled")
limits = pd.read_csv(Path(m.__file__).with_name("lever_limits.csv")).set_index("lever")
out, limited = {"sites": int(rows.sum())}, {}
for lever, (before, after) in LEVERS.items():
    out[lever] = {}
    for name, (trees, names) in MODELS.items():
        if "amen" in after and name == "without amenities":
            continue
        d = np.exp(trees.predict(change(sites, after)[names]) - trees.predict(change(sites, before)[names])) - 1
        out[lever][name] = np.quantile(d, [.5, .25, .75]).round(3).tolist()
        if name == "with amenities":
            limited[lever] = d.clip(*limits.loc[LIMIT_OF[lever], ["low", "high"]]) if lever in LIMIT_OF else np.prod([1 + limited[k] for k in PACKAGE], axis=0) - 1
            out[lever]["limited"] = np.quantile(limited[lever], [.5, .25, .75]).round(3).tolist()
    print(f"{lever:40s}", {k: f"{v[0]:+.0%} ({v[1]:+.0%} to {v[2]:+.0%})" for k, v in out[lever].items()})

# the same levers and the chance that the place is a centre (percentage points)
target = b.r8.map(centres.find_centres().centre).to_numpy(bool)
trees = centres.classifier(everything, target)
for lever in ("metro station at 400 m", "train station at 400 m", "street layout, 25th to 75th percentile"):
    before, after = LEVERS[lever]
    d = trees.predict_proba(change(sites, after)[centres.INPUTS])[:, 1] - trees.predict_proba(change(sites, before)[centres.INPUTS])[:, 1]
    out[lever]["centre_likelihood"] = [round(float(d.mean()), 3)]
    if "station" in lever:
        out[lever]["centre_likelihood_limited"] = [round(float(d.clip(*limits.loc["station on centre likelihood", ["low", "high"]]).mean()), 3)]
    print(f"{lever:40s} chance of a centre, points", out[lever]["centre_likelihood"], out[lever].get("centre_likelihood_limited", ""))
(m.OUT / "levers.json").write_text(json.dumps(out, indent=1))
