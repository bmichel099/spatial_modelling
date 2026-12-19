"""Does city calibration fix The Hague, and how much does building era explain?"""
import numpy as np, pandas as pd, lightgbm as lgb, h3
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from config import OUT
d = pd.read_parquet(OUT / "results_hex.parquet")
F = list(pd.read_csv(OUT / "feature_groups.csv", index_col=0).index)
d["r8"] = [h3.cell_to_parent(c, 8) for c in d.h3]
d["era"] = d.year_med.clip(1600, 2025)
kw = dict(learning_rate=0.05, n_estimators=600, num_leaves=63, min_child_samples=40, subsample=0.8, subsample_freq=1,
          colsample_bytree=0.8, verbose=-1, n_jobs=4)
def r2(y, p): return 1 - np.sum((y - p)**2) / np.sum((y - y.mean())**2)
rng = np.random.default_rng(0); rows = []
for name, feats in (("drivers", F), ("drivers + building era", F + ["era"])):
    for c in sorted(d.city.unique()):
        tr, te = d[d.city != c], d[d.city == c].copy()
        m = lgb.LGBMRegressor(**kw).fit(tr[feats], tr.y); p = m.predict(te[feats])
        smear = np.mean(np.exp(tr.y - m.predict(tr[feats])))
        bl = te.block.unique(); rng.shuffle(bl); cal = te.block.isin(set(bl[: len(bl) // 2])).to_numpy()
        for calib in (False, True):
            pp = p + ((te.y.to_numpy() - p)[cal].mean() if calib else 0)   # level calibration on half the blocks
            t2 = te[~cal].assign(p_gfa=np.exp(pp[~cal]) * smear * te.cell_area_m2[~cal])
            a = t2.groupby("r8")[["gfa", "p_gfa", "cell_area_m2"]].sum(); a = a[a.cell_area_m2 > 4 * 12600]
            rows.append({"model": name, "calibrated": calib, "city": c, "hex_R2": r2(t2.y.to_numpy(), pp[~cal]),
                         "district_FSI_R2": r2(np.log(a.gfa / a.cell_area_m2).to_numpy(), np.log(a.p_gfa / a.cell_area_m2).to_numpy()),
                         "district_ratio": np.median(a.p_gfa / a.gfa)})
o = pd.DataFrame(rows)
print(o.pivot_table(index=["model", "calibrated"], columns="city", values="district_FSI_R2").round(2).to_string())
print(o.groupby(["model", "calibrated"]).mean(numeric_only=True).round(2).to_string())
