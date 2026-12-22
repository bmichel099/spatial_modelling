"""What does main-road density add? Per city, R² of log FSI at res 9 (city level removed) with the v0.8 drivers and
without the two main-road measures. Seen = 2 km spatial-block cross-validation (same folds as s11); unseen = trained on
all other cities. Output: data/out/main_roads_effect.csv"""
import sys, numpy as np, pandas as pd, lightgbm as lgb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
MAIN = ["main_road_800", "d_main_road_m"]
rng = np.random.default_rng(0)
fold = b.block.map({k: i % 5 for i, k in enumerate(rng.permutation(b.block.unique()))}).to_numpy()
rows = []
for name, cols in (("v0.8", WORLD), ("without main roads", [c for c in WORLD if c not in MAIN])):
    p = np.zeros(len(b))
    for k in range(5):
        tr = fold != k; p[~tr] = lgb.LGBMRegressor(**KW).fit(b.loc[tr, cols], b.y_[tr]).predict(b.loc[~tr, cols])
    for city in sorted(b.city.unique()):
        i = (b.city == city).to_numpy(); y = b.y_[i].to_numpy()
        pa = lgb.LGBMRegressor(**KW).fit(b.loc[~i, cols], b.y_[~i]).predict(b.loc[i, cols])
        rows.append({"drivers": name, "city": city, "seen": r2(y - y.mean(), p[i] - p[i].mean()),
                     "unseen": r2(y - y.mean(), pa - pa.mean())})
    print(name, "done", flush=True)
r = pd.DataFrame(rows); r.to_csv(OUT / "main_roads_effect.csv", index=False)
w = r.pivot(index="city", columns="drivers", values=["seen", "unseen"]).round(3)
print(w.to_string()); print(r.groupby("drivers")[["seen", "unseen"]].mean().round(3).to_string())
d = r[r.drivers == "v0.8"].set_index("city")[["seen", "unseen"]] - r[r.drivers != "v0.8"].set_index("city")[["seen", "unseen"]]
print("cities improved (seen, unseen):", int((d.seen > 0).sum()), int((d.unseen > 0).sum()), "of", len(d))
