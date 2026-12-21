"""Does the model improve as cities are added? For each held-out city, train on k of the other cities (k = 1..6,
up to 6 random combinations per k) and score R² (log FSI, res 9, level removed) on the held-out city."""
import sys, itertools, numpy as np, pandas as pd, lightgbm as lgb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
rng = np.random.default_rng(1); cities = sorted(b.city.unique()); rows = []
for target in cities:
    others = [c_ for c_ in cities if c_ != target]; te = b[b.city == target]; y = te.y_.to_numpy()
    for k in range(1, len(others) + 1):
        combos = list(itertools.combinations(others, k)); rng.shuffle(combos)
        for combo in combos[:6]:
            tr = b[b.city.isin(combo)]
            q = lgb.LGBMRegressor(**KW).fit(tr[WORLD], tr.y_).predict(te[WORLD])
            rows.append({"target": target, "k": k, "R2": r2(y - y.mean(), q - q.mean()), "n_train": len(tr),
                         "same_region": any((c_ in ("amsterdam", "rotterdam", "den_haag", "utrecht")) == (target in ("amsterdam", "rotterdam", "den_haag", "utrecht")) for c_ in combo)})
    print(target, "done", flush=True)
r = pd.DataFrame(rows); r.to_csv(OUT / "learning_curve.csv", index=False)
print(r.pivot_table(index="target", columns="k", values="R2", aggfunc="mean").round(2).to_string())
print("mean over targets:", r.groupby("k").R2.mean().round(3).to_dict())
gulf_kl = r[r.target.isin(["dubai", "riyadh", "kuala_lumpur"])]
print("non-Dutch targets, by whether training includes another non-Dutch city:")
print(gulf_kl.assign(other_nonNL=[not s for s in gulf_kl.same_region] ).groupby(["k"]).R2.mean().round(3).to_dict())
