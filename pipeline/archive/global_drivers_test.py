"""Do extra worldwide drivers add accuracy? Baseline = v0.7 (15 drivers). Candidates (diagnostics/extra_drivers.py):
main-road density within 800 m, distance to a main road, slope, elevation relative to the city.
Scored as in s11: seen city (2 km spatial-block cross-validation, all cities) and unseen city (leave-city-out,
trained on all other cities), R² of log FSI at H3 res 9 with each city's level removed."""
import sys, numpy as np, pandas as pd, lightgbm as lgb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
ex = pd.concat([pd.read_parquet(o / "extra_hex.parquet") for o, _ in SETS.values() if (o / "extra_hex.parquet").exists()])
ex["r9"] = [h3.cell_to_parent(x, 9) for x in ex.h3]
b = b.merge(ex.drop(columns="h3").groupby("r9").mean(), left_on="r9", right_index=True, how="left")
b["elev_rel_m"] = b.elev_rel_m - b.groupby("city").elev_rel_m.transform("median")
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
rng = np.random.default_rng(0)
fold = b.block.map({k: i % 5 for i, k in enumerate(rng.permutation(b.block.unique()))}).to_numpy()
def score(feats):
    p = np.zeros(len(b))
    for k in range(5):
        tr = fold != k; p[~tr] = lgb.LGBMRegressor(**KW).fit(b.loc[tr, feats], b.y_[tr]).predict(b.loc[~tr, feats])
    out = {}
    for city in sorted(b.city.unique()):
        i = (b.city == city).to_numpy(); y = b.y_[i].to_numpy()
        pu = lgb.LGBMRegressor(**KW).fit(b.loc[~i, feats], b.y_[~i]).predict(b.loc[i, feats])
        out[(city, "seen")] = r2(y - y.mean(), p[i] - p[i].mean()); out[(city, "unseen")] = r2(y - y.mean(), pu - pu.mean())
    return out
cands = {"v0.7 baseline": WORLD, "+ main roads": WORLD + ["main_road_800", "d_main_road_m"],
         "+ terrain": WORLD + ["slope_deg", "elev_rel_m"], "+ main roads + terrain": WORLD + ["main_road_800", "d_main_road_m", "slope_deg", "elev_rel_m"]}
res = pd.DataFrame({k: score(v) for k, v in cands.items()}).T
res.columns = [f"{c}|{s}" for c, s in res.columns]
pd.set_option("display.width", 250)
for s in ("seen", "unseen"):
    t = res[[c for c in res.columns if c.split("|")[1] == s]]; t.columns = [c.split("|")[0] for c in t.columns]
    t["mean"] = t.mean(axis=1); print(f"\nR² ({s} city)\n" + t.round(3).to_string())
res.to_csv(OUT / "global_drivers_test.csv")
