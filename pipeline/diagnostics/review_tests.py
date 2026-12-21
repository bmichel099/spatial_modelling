"""Literature-review tests, all at site scale (H3 res 9, ≈9 ha):
1. Full driver set (27) vs a lean, theory-led set (13) using gravity market access (decay 0.07/min, as in the
   IGC Cities Spatial Model defaults) in place of the cumulative 'within X minutes' counts.
2. 'Flow' model for new development: train only on recently built sites (GFA-weighted median construction year >= 1990)
   vs on all stock; both scored on recently built sites of unseen cities (Harrison & Kain 1974: density is set when built).
Scores: site R² (log FSI, res 9) and district R² (res 8), seen city (2 km block CV) and unseen city (leave-city-out).
"""
import sys, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s10_compare.py").read().split("rows = []")[0])
LEAN = ["log_cma_pt", "log_cma_car", "log_fma_pt", "t_centre_pt", "d_centre_km", "log_dep_all_800", "d_rail_m",
        "nach_4800", "integ_800", "node_density_800", "d_water_km", "d_park_km", "d_motorway_km"]
rng = np.random.default_rng(0)
d["r9"] = [h3.cell_to_parent(c, 9) for c in d.h3]
d["yw"] = d.era * d.gfa
cols = sorted(set(V2 + LEAN))
s = d.groupby("r9").agg(gfa=("gfa", "sum"), cell_area_m2=("cell_area_m2", "sum"), city=("city", "first"), block=("block", "first"),
                        r8=("r8", "first"), yw=("yw", "sum"), **{f: (f, "mean") for f in cols})
s = s[s.cell_area_m2 > 3 * 12600].reset_index(); s["y"] = np.log(s.gfa / s.cell_area_m2); s["year"] = s.yw / s.gfa
s["recent"] = s.year >= 1990
KW9 = {**KW, "min_child_samples": 50}
fold = s.block.map({b: i % 5 for i, b in enumerate(rng.permutation(s.block.unique()))}).to_numpy()
def r2(y, p): return 1 - np.sum((y - p) ** 2) / np.sum((y - np.mean(y)) ** 2)
def dist_r2(te, p, sm):
    a = te.assign(pg=np.exp(p) * sm * te.cell_area_m2).groupby("r8")[["gfa", "pg", "cell_area_m2"]].sum()
    a = a[a.cell_area_m2 > 4 * 12600]
    return r2(np.log(a.gfa / a.cell_area_m2).to_numpy(), np.log(a.pg / a.cell_area_m2).to_numpy())

print(f"site-scale units: {len(s)}; recently built (>=1990): {s.recent.sum()}")
for name, F in (("full 27 drivers", V2), ("lean 13, gravity market access", LEAN)):
    p = np.zeros(len(s))
    for k in range(5):
        tr = fold != k; m = lgb.LGBMRegressor(**KW9).fit(s.loc[tr, F], s.y[tr]); p[~tr] = m.predict(s.loc[~tr, F])
    sm = np.mean(np.exp(s.y - p))
    seen_site = np.mean([r2(s.y[s.city == c].to_numpy(), p[(s.city == c).to_numpy()]) for c in sorted(s.city.unique())])
    seen_d = np.mean([dist_r2(s[(s.city == c).to_numpy()], p[(s.city == c).to_numpy()], sm) for c in sorted(s.city.unique())])
    un_site, un_d = [], []
    for c in sorted(s.city.unique()):
        tr, te = s[s.city != c], s[s.city == c]; m = lgb.LGBMRegressor(**KW9).fit(tr[F], tr.y); pt = m.predict(te[F])
        un_site.append(r2(te.y.to_numpy(), pt)); un_d.append(dist_r2(te, pt, np.mean(np.exp(tr.y - m.predict(tr[F])))))
    print(f"1. {name:34s} site R2 seen {seen_site:.2f} / unseen {np.mean(un_site):.2f} | district R2 seen {seen_d:.2f} / unseen {np.mean(un_d):.2f}")

for train_on in ("all stock", "recently built only"):
    out = []
    for c in sorted(s.city.unique()):
        tr = s[(s.city != c) & (s.recent if train_on != "all stock" else True)]
        te = s[(s.city == c) & s.recent]
        m = lgb.LGBMRegressor(**{**KW9, "min_child_samples": 30}).fit(tr[V2], tr.y); pt = m.predict(te[V2])
        out.append((r2(te.y.to_numpy(), pt), np.median(np.exp(pt) * np.mean(np.exp(tr.y - m.predict(tr[V2]))) / np.exp(te.y))))
    print(f"2. trained on {train_on:22s} -> recently built sites in unseen cities: site R2 {np.mean([a for a, b in out]):.2f}, median predicted/actual FSI {np.mean([b for a, b in out]):.2f}")
