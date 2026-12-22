"""District-scale test on FSI (not GFA totals), with/without transit monotone constraints and land use."""
import numpy as np, pandas as pd, lightgbm as lgb, h3
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from config import OUT
d = pd.read_parquet(OUT / "results_hex.parquet")
F = list(pd.read_csv(OUT / "feature_groups.csv", index_col=0).index)
d["use"] = d.main_use.astype("category")
for r in (9, 8): d[f"r{r}"] = [h3.cell_to_parent(c, r) for c in d.h3]
kw = dict(learning_rate=0.05, n_estimators=600, num_leaves=63, min_child_samples=40, subsample=0.8, subsample_freq=1,
          colsample_bytree=0.8, verbose=-1, n_jobs=4)
def r2(y, p): return 1 - np.sum((y - p)**2) / np.sum((y - y.mean())**2)
MONO = [-1 if f in ("d_rail_m", "d_metro_m", "d_tram_m", "d_bus_m") else 0 for f in F]
rows = []
for name, feats, mono in (("drivers", F, None), ("drivers, transit constrained", F, MONO), ("drivers + land use", F + ["use"], None)):
    for c in sorted(d.city.unique()):
        tr, te = d[d.city != c], d[d.city == c].copy()
        m = lgb.LGBMRegressor(**kw, **({"monotone_constraints": mono + ([0] if len(feats) > len(F) else [])} if mono else {})).fit(tr[feats], tr.y)
        smear = np.mean(np.exp(tr.y - m.predict(tr[feats])))            # Duan smearing: median -> mean
        te["p_gfa"] = np.exp(m.predict(te[feats])) * smear * te.cell_area_m2
        te["bias"] = te.y - m.predict(te[feats])
        row = {"model": name, "city": c, "hex_R2": r2(te.y.to_numpy(), m.predict(te[feats])), "city_level_bias": np.exp(te.bias.mean())}
        for r in (9, 8):
            a = te.groupby(f"r{r}")[["gfa", "p_gfa", "cell_area_m2"]].sum(); a = a[a.cell_area_m2 > 4 * 12600]
            row[f"R2_FSI_res{r}"] = r2(np.log(a.gfa / a.cell_area_m2).to_numpy(), np.log(a.p_gfa / a.cell_area_m2).to_numpy())
            row[f"ratio_res{r}"] = np.median(a.p_gfa / a.gfa)
        rows.append(row)
out = pd.DataFrame(rows)
print(out.round(2).to_string(index=False))
print(out.groupby("model").mean(numeric_only=True).round(2).to_string())
