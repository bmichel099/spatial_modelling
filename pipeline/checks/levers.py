"""What does each change that a masterplan can make go with, and how does that compare with published before-and-after studies?

The effects are those of the regression (coefficients.csv, written by model.py): patterns between existing places, not proven
effects. "limited" keeps each one within what published studies support (lever_limits.csv, evidence in
docs/lever_evidence_v12.md); stops within 800 m and "is a centre" have no published range and stay as they are. A package multiplies
its parts.
Run: python3 checks/levers.py     -> data/out/levers.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import OUT, ROOT

LIMIT = {"train station": "station", "metro station": "station", "tram stop": "station",
         "junction density": "street layout", "main road": "main roads", "amenities": "amenities"}
PACKAGE = {"masterplan": ["metro station", "junction density", "centre"], "map": ["metro station", "junction density", "amenities"]}

effects = pd.read_csv(ROOT / "pipeline" / "coefficients.csv").set_index(["version", "variable"])
limits = pd.read_csv(ROOT / "pipeline" / "lever_limits.csv").set_index("lever")
out = {}
for version, package in PACKAGE.items():
    t = effects.loc[version].dropna(subset="effect_pct").drop(index="density of surroundings")[["change", "effect_pct", "low_pct", "high_pct"]]
    bounds = [100 * limits.loc[LIMIT[k], ["low", "high"]].astype(float) if k in LIMIT else (-100, 1e9) for k in t.index]
    t["limited_pct"] = [min(max(v, lo), hi) for v, (lo, hi) in zip(t.effect_pct, bounds)]
    both = {k: round(float(100 * ((1 + t.loc[package, k] / 100).prod() - 1)), 1) for k in ("effect_pct", "limited_pct")}
    out[version] = t.to_dict("index") | {"package: " + ", ".join(package): both}
    print(f"\n{version}\n{t.to_string()}\npackage of {', '.join(package)}: {both}")
(OUT / "levers.json").write_text(json.dumps(out, indent=1))
