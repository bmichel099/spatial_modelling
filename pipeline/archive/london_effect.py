"""Does adding London to training improve predictions for the other cities? For each other city, train on all
remaining cities with and without London; R² of log FSI at res 9 with the city's level removed."""
import sys, numpy as np, pandas as pd, lightgbm as lgb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
rows = []
for target in sorted(set(b.city) - {"london"}):
    te = b[b.city == target]; y = te.y_.to_numpy()
    for with_ldn in (False, True):
        tr = b[(b.city != target) & ((b.city != "london") | with_ldn)]
        q = lgb.LGBMRegressor(**KW).fit(tr[WORLD], tr.y_).predict(te[WORLD])
        rows.append({"target": target, "with_london": with_ldn, "R2": r2(y - y.mean(), q - q.mean())})
r = pd.DataFrame(rows).pivot(index="target", columns="with_london", values="R2").round(3)
r.columns = ["without London", "with London"]; r["change"] = r["with London"] - r["without London"]
print(r.to_string()); print("mean", r.mean().round(3).to_dict())
r.to_csv(OUT / "london_effect.csv")
