"""Step 10 – compare driver sets (v1 vs v2 accessibility drivers, planning-era control, constraints).

Two tests, both reporting hexagon R² (log FSI) and district FSI R² (H3 res 8, districts with >= 4 built hexagons):
  seen city   – 5-fold cross-validation on 2 km blocks, all four cities pooled, city given to the model
                (the case of a project in a city we already have data for)
  unseen city – train on three cities, predict the fourth; level set by satellite data (GHSL, bias-corrected with a
                mapping learned in the training cities) – the case of a data-poor city
Medians are converted to expected GFA with Duan's smearing factor.
Output: data/out/compare_drivers.csv
"""
import numpy as np, pandas as pd, lightgbm as lgb, h3
from config import OUT

t = pd.read_parquet(OUT / "model_table.parquet")
fg = pd.read_csv(OUT / "feature_groups.csv", index_col=0)
d = t[t.built].reset_index(drop=True)
d["y"] = np.log(d.fsi); d["era"] = d.year_med.clip(1600, 2025)
d["r8"] = [h3.cell_to_parent(c, 8) for c in d.h3]
d["block"] = (d.x // 2000).astype(int).astype(str) + "_" + (d.y // 2000).astype(int).astype(str)
d["city_c"] = d.city.astype("category")
V1 = list(fg.index[fg.set == "v1"]); V2 = list(fg.index)
INC = {"log_jobs_pt45", "log_pop_pt45", "log_dep_all_800", "rail_dep_1200"}
DEC = {"d_rail_m", "d_metro_m", "d_tram_m", "d_bus_m", "d_intercity_m", "t_centre_pt"}
# regularised settings: shallow trees and large leaves transfer much better between places than the first-pass settings
# (first pass: num_leaves=63, min_child_samples=40, 600 trees -> spatial-block hexagon R2 about 0.0)
KW = dict(learning_rate=0.03, n_estimators=400, num_leaves=15, min_child_samples=300, subsample=0.7, subsample_freq=1,
          colsample_bytree=0.6, reg_lambda=5.0, verbose=-1, n_jobs=4)
CONFIGS = {"v1 drivers": (V1, False), "v2 drivers (+ accessibility)": (V2, False),
           "v2, levers constrained": (V2, True), "v2 + planning era": (V2 + ["era"], False)}

def r2(y, p): return 1 - np.sum((y - p) ** 2) / np.sum((y - np.mean(y)) ** 2)
def fit(X, y, mono):
    m = [1 if f in INC else -1 if f in DEC else 0 for f in X.columns] if mono else None
    return lgb.LGBMRegressor(**KW, **({"monotone_constraints": m} if mono else {})).fit(X, y)
def score(te, p, smear):
    a = te.assign(pg=np.exp(p) * smear * te.cell_area_m2).groupby("r8")[["gfa", "pg", "cell_area_m2"]].sum()
    a = a[a.cell_area_m2 > 4 * 12600]
    return dict(hex_R2=r2(te.y.to_numpy(), p), district_R2=r2(np.log(a.gfa / a.cell_area_m2).to_numpy(), np.log(a.pg / a.cell_area_m2).to_numpy()),
                district_ratio=np.median(a.pg / a.gfa))

rows = []
rng = np.random.default_rng(0)
fold = d.block.map({b: i % 5 for i, b in enumerate(rng.permutation(d.block.unique()))})
for name, (F, mono) in CONFIGS.items():
    # seen city: spatial-block CV, city known
    p = np.zeros(len(d)); Fs = F + ["city_c"]
    for k in range(5):
        tr = (fold != k).to_numpy(); m = fit(d.loc[tr, Fs], d.y[tr], mono and False)  # categorical + constraints: keep simple
        p[~tr] = m.predict(d.loc[~tr, Fs]); smear = np.mean(np.exp(d.y[tr] - m.predict(d.loc[tr, Fs])))
    for c in sorted(d.city.unique()):
        i = (d.city == c).to_numpy()
        rows.append({"test": "seen city", "drivers": name, "city": c, **score(d[i], p[i], smear)})
    # unseen city: leave-city-out, level from bias-corrected satellite data
    for c in sorted(d.city.unique()):
        tr, te = d[d.city != c], d[d.city == c]
        m = fit(tr[F], tr.y, mono); pt = m.predict(te[F]); smear = np.mean(np.exp(tr.y - m.predict(tr[F])))
        ok = tr.ghsl_fsi > 0.01; sb = np.polyfit(np.log(tr.ghsl_fsi[ok]), tr.y[ok], 1)
        level = np.mean(np.polyval(sb, np.log(te.ghsl_fsi.clip(lower=0.01))) - pt)
        rows.append({"test": "unseen city, no level", "drivers": name, "city": c, **score(te, pt, smear)})
        rows.append({"test": "unseen city, satellite level", "drivers": name, "city": c, **score(te, pt + level, smear)})
    print(name, "done", flush=True)

r = pd.DataFrame(rows); r.to_csv(OUT / "compare_drivers.csv", index=False)
pd.set_option("display.width", 200)
print(r.pivot_table(index=["test", "drivers"], columns="city", values="district_R2").round(2).assign(
    mean=lambda x: x.mean(axis=1).round(2)).to_string())
print(r.groupby(["test", "drivers"])[["hex_R2", "district_R2", "district_ratio"]].mean().round(2).to_string())
