"""Quick diagnostics (central L2 model only): what limits hexagon-level accuracy?"""
import numpy as np, pandas as pd, lightgbm as lgb, h3
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from config import OUT
d = pd.read_parquet(OUT / "results_hex.parquet")
F = list(pd.read_csv(OUT / "feature_groups.csv", index_col=0).index)
kw = dict(learning_rate=0.05, n_estimators=600, num_leaves=63, min_child_samples=40, subsample=0.8, subsample_freq=1,
          colsample_bytree=0.8, verbose=-1, n_jobs=4)
def r2(y, p): return 1 - np.sum((y - p)**2) / np.sum((y - y.mean())**2)
# neighbourhood target: FSI over the hexagon and its 6 neighbours (about 9 ha)
fsi = dict(zip(d.h3, d.fsi * d.cell_area_m2)); area = dict(zip(d.h3, d.cell_area_m2))
def ring(c):
    cs = [k for k in h3.grid_disk(c, 1) if k in fsi]; return np.log(sum(fsi[k] for k in cs) / sum(area[k] for k in cs))
d["y_nb"] = [ring(c) for c in d.h3]
d["use"] = d.main_use.astype("category")
print("seen-city OOF R2 (results_hex, calibrated):", round(r2(d.y, np.log(d.exp_p50)), 3))
for name, feats, target in (("drivers only, hexagon", F, "y"), ("drivers + main land use, hexagon", F + ["use"], "y"),
                            ("drivers only, neighbourhood (7 hexagons)", F, "y_nb"), ("drivers + land use, neighbourhood", F + ["use"], "y_nb")):
    out = []
    for c in sorted(d.city.unique()):
        tr, te = d[d.city != c], d[d.city == c]
        m = lgb.LGBMRegressor(**kw).fit(tr[feats], tr[target])
        out.append(r2(te[target].to_numpy(), m.predict(te[feats])))
    print(f"leave-city-out R2, {name}: " + ", ".join(f"{x:.2f}" for x in out), f"| mean {np.mean(out):.2f}")
