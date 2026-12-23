"""What does each change that a masterplan can make go with, and how does that compare with published before-and-after studies?

The effects are those of the regression (coefficients.csv, written by model.py): patterns between existing places, not proven
effects. "credited" is what a masterplan gets: a station and the street layout are kept within what the evidence supports
(lever_limits.csv, docs/chicken_and_egg.md, docs/lever_evidence_v12.md); tram stops, stops within 800 m and "is a centre" have no such range
and stay as they are, so they are the upper end. A centre gets the premium of its own city (centre_rule.csv); the figure here is the
average. A package multiplies its parts.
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

t = pd.read_csv(ROOT / "pipeline" / "coefficients.csv", index_col="variable").loc[OF_A_PLAN, ["change", "effect_pct", "low_pct", "high_pct"]]
limits = pd.read_csv(ROOT / "pipeline" / "lever_limits.csv").set_index("lever")
bounds = [100 * limits.loc[LIMIT[k], ["low", "high"]].astype(float) if k in LIMIT else (-100, 1e9) for k in t.index]
t["credited_pct"] = [round(float(min(max(v, lo), hi)), 1) for v, (lo, hi) in zip(t.effect_pct, bounds)]
both = {k: round(float(100 * ((1 + t.loc[PACKAGE, k] / 100).prod() - 1)), 1) for k in ("effect_pct", "credited_pct")}
print(f"{t.to_string()}\npackage of {', '.join(PACKAGE)}: {both}")
(OUT / "levers.json").write_text(json.dumps(t.to_dict("index") | {"package: " + ", ".join(PACKAGE): both}, indent=1))
