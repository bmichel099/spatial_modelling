"""Blind test of the v0.9 model on the cities added in v1.0 (Manila, Rome, Seoul, Singapore): trained on the twelve earlier
cities only, then compared with (a) copying the surroundings and (b) the same city predicted out of fold once it is in the
training data. As on the map, each city's predicted total is set to its observed total, so this tests where GFA sits
within the city, not the city's overall level. Run after s17: python3 diagnostics/blind_test.py  (under a minute)"""
import sys, warnings; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import s17_split_model as m
b = m.b; NEW = ["manila", "rome", "seoul", "singapore"]; new = b.city.isin(NEW).to_numpy(); A_ = b.cell_area_m2.to_numpy()
r2 = lambda y, q: float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
def score(p, unit, idx):               # p: predicted log FSI for rows idx
    d = b.loc[idx]; g = pd.DataFrame({"city": d.city, "s": d[unit], "o": d.gfa, "p": np.exp(p) * A_[idx], "a": A_[idx], "n": 1})
    g["p"] *= g.city.map(g.groupby("city").o.sum() / g.groupby("city").p.sum())
    g = g.groupby(["city", "s"]).sum().reset_index(); g = g[g.n >= {"r9": 1, "r8": 5, "r7": 25}[unit]]; o = {}
    for k, q in g.groupby("city"): e = (q.p / q.o - 1).abs(); o[k] = (r2(np.log(q.o / q.a), np.log(q.p / q.a)), e.median(), (e <= .25).mean(), len(q))
    return o
idx = np.where(new)[0]
_, blind, _ = m.fit_predict((new, (0, 8, 7), False, False, 4)); _, blind0, _ = m.fit_predict((new, (0, 8, 7), False, True, 4))
seen = {r: np.zeros(len(b)) for r in (0, 8, 7)}
for k in range(5):
    te = m.fold == k; _, o, _ = m.fit_predict((te, (0, 8, 7), False, False, 4))
    for r in seen: seen[r][te] = sum(o[r])
rows = []
for r, unit, lab in ((0, "r9", "9 ha"), (8, "r8", "70 ha"), (7, "r7", "5 km2")):
    ctx = b[f"ctx{r}" if r else m.CTX].to_numpy()[idx]
    for tag, p in (("copy the surroundings", ctx), ("blind, no amenities", sum(blind0[r])), ("blind", sum(blind[r])), ("in training", seen[r][idx])):
        for k, v in score(p, unit, idx).items(): rows.append((lab, k, tag, *v))
t = pd.DataFrame(rows, columns=["size", "city", "model", "r2", "error", "within25", "n"]); t.to_csv(m.OUT / "blind_test.csv", index=False)
for c_ in ("r2", "error", "within25"): print(c_); print(t.pivot_table(index=["size", "city"], columns="model", values=c_, sort=False).round(3).to_string())
