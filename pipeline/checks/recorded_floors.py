"""Is the density model only accurate because part of the observed GFA is itself estimated?

Compares ~70 ha sites whose floor area rests mostly on recorded floors (a count or a height on the map) with sites where
floors are mostly estimated: the third of sites with the highest and the lowest recorded share in each city. The Dutch
cities are left out (official data). Predictions are the out-of-fold ones on the map, summed over each site.

Run: python3 checks/recorded_floors.py     -> data/out/recorded_floors.json
"""
import json
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA, OUT, SAT_SETS

per_hexagon = []
for s in SAT_SETS:
    f = pd.read_parquet(DATA / f"raw_{s}" / "floor_features.parquet", columns=["A", "count", "height", "inside", "r9"])
    f["gfa"] = f.A * pd.read_parquet(DATA / f"raw_{s}" / "storeys.parquet").storeys.to_numpy()
    f["recorded"] = f.gfa * ((f["count"] > 0) | (f.height > 0))
    per_hexagon.append(f[f.inside].groupby("r9")[["gfa", "recorded"]].sum())
g = pd.concat(per_hexagon)
g["site"] = [h3.cell_to_parent(x if isinstance(x, str) else h3.int_to_str(int(x)), 8) for x in g.index]
share = g.groupby("site")[["gfa", "recorded"]].sum()
share = share.recorded / share.gfa

c = pd.read_parquet(OUT / "model_cells.parquet")
c = c[c.built]
ha = c.cell_area_m2 / 1e4
c = c.assign(site=[h3.cell_to_parent(x, 8) for x in c.r9], obs=c.obs_ha * ha, pred=c.pred_ha * ha)
s = c.groupby(["city", "site"]).agg(obs=("obs", "sum"), pred=("pred", "sum"), n=("obs", "size")).reset_index()
s = s[s.n >= 5].assign(share=lambda d: d.site.map(share), error=lambda d: (d.pred / d.obs - 1).abs()).dropna(subset=["share"])
s["rank"] = s.groupby("city").share.rank(method="first", pct=True)

out = {}
for name, pick in (("mostly estimated", s["rank"] <= 1 / 3), ("mostly recorded", s["rank"] > 2 / 3)):
    t = s[pick].groupby("city").agg(recorded_share=("share", "mean"), typical_error=("error", "median"))
    out[name] = {"mean": t.mean().round(3).to_dict(), "by_city": t.round(3).to_dict("index")}
    print(name, out[name]["mean"])
(OUT / "recorded_floors.json").write_text(json.dumps(out, indent=1))
