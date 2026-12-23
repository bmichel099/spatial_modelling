"""Does a gap between observed and predicted density say anything about later building? Nairobi, 2004 to 2015.

Built volume per 150 m cell in both years: Henderson, Regan and Venables (https://zenodo.org/records/3948449, CC BY 4.0).
For every ~10 ha hexagon that was built up in 2004, the model (trained on the other cities, without amenities because
today's shops may follow the growth) predicts the density of 2004 from the density of the surroundings in 2004 and from
streets, stations and roads. Those are today's maps, so new roads can still leak into the test.

Growth is regressed on the hexagon's own density in 2004 and on the prediction. Dense places grow less for purely
statistical reasons (measurement error), so only the coefficient of the prediction is evidence: above zero means that,
among places equally dense in 2004, those expected to be denser grew more. Standard errors clustered on ~5 km2 areas.
Run: python3 checks/later_growth.py     -> data/out/later_growth.json
"""
import json
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model_v20 as m
import tree_model as tm
from config import DATA

CELL_M2, FLOOR_M = 150 ** 2, 3.0
cols = ["xdd", "ydd", "vol15", "cov15", "vol04", "cov04"]
g = pd.read_stata(DATA / "raw_nbo" / "restud" / "x" / "prepped_grid.dta", columns=cols, convert_categoricals=False).dropna(subset=["xdd", "ydd", "vol15", "cov04"])
g["r9"] = [h3.latlng_to_cell(y, x, 9) for x, y in zip(g.xdd, g.ydd)]
g["unknown"] = g.cov04.where(g.vol04.isna(), 0)                          # built in 2004, height not measured
u = g.groupby("r9").agg(cells=("vol15", "size"), v15=("vol15", "sum"), v04=("vol04", "sum"), c04=("cov04", "sum"), unknown=("unknown", "sum"))
land = u.cells * CELL_M2
u = u[(u.cells >= 3) & (u.c04 / land > .05) & (u.unknown < .1 * u.c04) & (u.v04 > 0)]
u["own04"], u["growth"] = np.log(u.v04 / FLOOR_M / (u.cells * CELL_M2)), np.log(u.v15 / u.v04)

names = [k for k in tm.INPUTS if k not in ("amen", "dif_amen")]
slope, trees = tm.fit(m.city != "nairobi", names, jobs=4)
own = u.own04.to_dict()
b = m.b[(m.city == "nairobi") & m.b.r9.isin(u.index)].copy()
b["around04"] = [np.mean(v) if (v := [own[z] for k in m.RINGS for z in h3.grid_ring(x, k) if z in own]) else np.nan for x in b.r9]
b = b.dropna(subset="around04")
x = tm.inputs(b.index, 0, names)
x["ctx"] = b.around04
b["pred04"] = slope * b.around04 + trees.predict(x)
d = b.join(u, on="r9")

z = lambda v: (v - v.mean()) / v.std()
X = np.c_[np.ones(len(d)), d.own04, d.pred04, z(d.d_centre_km)]
xx = np.linalg.inv(X.T @ X)
beta = xx @ X.T @ d.growth.to_numpy()
e = d.growth.to_numpy() - X @ beta
score = pd.DataFrame(X * e[:, None]).groupby(d.r7.to_numpy()).sum().to_numpy()
clusters = len(score)
se = np.sqrt(np.diag(xx @ score.T @ score @ xx) * clusters / (clusters - 1))
gap = d.own04 - d.pred04
gap -= gap.median()
third = pd.qcut(d.own04, 3, labels=["low", "middle", "high"])
table = {k: {side: {"growth": round(float(np.exp(q.growth.median()) - 1), 3), "n": len(q)} for side, q in (("below prediction", d[(third == k) & (gap < 0)]), ("above prediction", d[(third == k) & (gap >= 0)]))}
         for k in ("low", "middle", "high")}
out = {"hexagons": len(d), "clusters": clusters, "own density 2004": [round(float(beta[1]), 3), round(float(se[1]), 3)],
       "prediction 2004": [round(float(beta[2]), 3), round(float(se[2]), 3)], "distance to centre": [round(float(beta[3]), 3), round(float(se[3]), 3)],
       "growth by density in 2004": table}
(m.OUT / "later_growth.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
