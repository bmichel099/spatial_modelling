"""What does each change that a masterplan can make go with, and what is a masterplan credited with?

The effects are those of the regression (coefficients.csv, written by model.py): patterns between existing places, not proven
effects. "credited" is what a masterplan gets. A new station gets the range and the central figure of lever_limits.csv; the street
layout keeps its estimate within the limits given there (docs/height_timing.md, docs/note_corrections.md, docs/lever_evidence_v12.md).
Tram stops, stops within 800 m and "is a centre" have no such range and stay as they are, so they are the upper end.
A package multiplies its parts. The model overstates how far a site differs from its surroundings, so the difference is then reduced
by about a fifth. The result without the station always stands next to the one with it.
Run: python3 checks/levers.py     -> data/out/levers.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import OUT, ROOT

LIMIT = {"rail station": "station", "street junctions": "street layout"}
OF_A_PLAN = ["rail station", "tram stop", "stops within 800 m", "street junctions", "centre"]          # the position in the city is given
PACKAGE = ["rail station", "street junctions", "centre"]
FAIR = .79                                                      # observed on predicted differences, sites of ~70 ha (checks/note_corrections.py range)
SITES = .666, 1.366                                             # observed / predicted, eight in ten sites, after the reduction (the same check)

t = pd.read_csv(ROOT / "pipeline" / "coefficients.csv", index_col="variable").loc[OF_A_PLAN, ["change", "effect_pct", "low_pct", "high_pct"]]
limits = pd.read_csv(ROOT / "pipeline" / "lever_limits.csv").set_index("lever")[["low", "central", "high"]] * 100
CASES = {"without the station": "low", "central figure": "central", "top of the station's range": "high"}


def credited(lever, estimate, case):
    """The estimate, within the limits; a lever with a central figure of its own has a low, a central and a high case."""
    if lever not in LIMIT:
        return estimate
    limit = limits.loc[LIMIT[lever]]
    return limit[case] if limit.notna().central else min(max(estimate, limit.low), limit.high)


for name, case in CASES.items():
    t[f"credited_{case}_pct"] = [round(float(credited(k, v, case)), 1) for k, v in t.effect_pct.items()]
product = lambda column: float((1 + t.loc[PACKAGE, column] / 100).prod())
pct = lambda x: round(100 * (x - 1), 1)
package = {"as estimated": {"product_pct": pct(product("effect_pct"))}}
for name, case in CASES.items():
    p = product(f"credited_{case}_pct")
    package[name] = {"product_pct": pct(p), "reduced_pct": pct(p ** FAIR), "eight_in_ten_sites_pct": [pct(p ** FAIR * s) for s in SITES]}
print(t.to_string(), f"\n\npackage of {', '.join(PACKAGE)}:", *(f"  {k}: {v}" for k, v in package.items()), sep="\n")
(OUT / "levers.json").write_text(json.dumps(t.to_dict("index") | {"package: " + ", ".join(PACKAGE): package}, indent=1))
