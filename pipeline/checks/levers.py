"""How much does predicted GFA move when a masterplan lever changes?

Test sites: hexagons in the outer half of each city with no train or metro within 2 km. Two models: with amenity density, and
without it, because a station often brings shops: with amenities held fixed only the station's own part shows. These are
patterns between existing places, not proven effects. Run: python3 checks/levers.py     -> data/out/levers.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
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
LEVERS = {
    "metro station at 400 m": ({}, {"d_metro_m": 400}),
    "train station at 400 m": ({}, {"d_rail_m": 400}),
    "tram stop at 400 m": ({}, {"d_tram_m": 400}),
    "main roads, 25th to 75th percentile": (low_roads, high_roads),
    "street layout, 25th to 75th percentile": ({k: quantile(k, .25) for k in STREETS}, {k: quantile(k, .75) for k in STREETS}),
    "amenities doubled": ({}, {"amen": m.relative_amenities(2 * b.am_ha)[rows]}),
}
out = {"sites": int(rows.sum())}
for lever, (before, after) in LEVERS.items():
    out[lever] = {}
    for name, (trees, names) in MODELS.items():
        if "amen" in after and name == "without amenities":
            continue
        d = np.exp(trees.predict(change(sites, after)[names]) - trees.predict(change(sites, before)[names])) - 1
        out[lever][name] = np.quantile(d, [.5, .25, .75]).round(3).tolist()
    print(f"{lever:40s}", {k: f"{v[0]:+.0%} ({v[1]:+.0%} to {v[2]:+.0%})" for k, v in out[lever].items()})
(m.OUT / "levers.json").write_text(json.dumps(out, indent=1))
