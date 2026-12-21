"""Does the model improve as cities are added? For each held-out city, train on k of the other cities and score R²
(log FSI, res 9, level removed) on the held-out city. KS (default 1..n-1) and COMBOS (default 6) set how many cities
and random combinations per k are tried. Also compares, for each city, a model trained on all other cities with one
trained on all other cities outside its region (does a same-region training city matter?)."""
import os, sys, itertools, numpy as np, pandas as pd, lightgbm as lgb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
REGION = {"amsterdam": "Europe", "rotterdam": "Europe", "den_haag": "Europe", "utrecht": "Europe", "london": "Europe",
          "prague": "Europe", "dubai": "Gulf", "riyadh": "Gulf", "kuala_lumpur": "Asia", "tokyo": "Asia",
          "new_york": "North America", "sydney": "Australia"}
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
def score(train_cities, te):
    tr = b[b.city.isin(train_cities)]; y = te.y_.to_numpy()
    q = lgb.LGBMRegressor(**KW).fit(tr[WORLD], tr.y_).predict(te[WORLD])
    return r2(y - y.mean(), q - q.mean())

rng = np.random.default_rng(1); cities = sorted(b.city.unique())
KS = [int(k) for k in os.environ.get("KS", ",".join(str(k) for k in range(1, len(cities)))).split(",")]
COMBOS = int(os.environ.get("COMBOS", 6))
rows, reg = [], []
for target in cities:
    others = [c_ for c_ in cities if c_ != target]; te = b[b.city == target]
    for k in [k for k in KS if k <= len(others)]:
        combos = list(itertools.combinations(others, k)) if k < 4 or k > len(others) - 4 else None
        if combos is None:   # too many to list: draw random combinations
            combos = list({tuple(sorted(rng.choice(others, k, replace=False))) for _ in range(COMBOS * 4)})
        rng.shuffle(combos)
        for combo in combos[:COMBOS]:
            rows.append({"target": target, "k": k, "R2": score(combo, te), "n_train": int(b.city.isin(combo).sum()),
                         "same_region": any(REGION[c_] == REGION[target] for c_ in combo)})
    out_region = [c_ for c_ in others if REGION[c_] != REGION[target]]
    reg.append({"target": target, "region": REGION[target], "all_others": score(others, te),
                "outside_region_only": score(out_region, te) if len(out_region) < len(others) else np.nan})
    print(target, "done", flush=True)
r = pd.DataFrame(rows); r.to_csv(OUT / "learning_curve.csv", index=False)
g = pd.DataFrame(reg); g.to_csv(OUT / "region_effect.csv", index=False)
print(r.pivot_table(index="target", columns="k", values="R2", aggfunc="mean").round(2).to_string())
print("mean over targets:", r.groupby("k").R2.mean().round(3).to_dict())
print("by whether training includes a same-region city:")
print(r.pivot_table(index="same_region", columns="k", values="R2", aggfunc="mean").round(3).to_string())
print(g.round(3).to_string())
