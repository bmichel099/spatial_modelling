"""All 27 drivers fitted at site scale (H3 res 9, ≈9 ha), scored like complexity_test.py."""
import sys, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s10_compare.py").read().split("rows = []")[0])
rng = np.random.default_rng(0)
d["r9"] = [h3.cell_to_parent(c, 9) for c in d.h3]
agg = d.groupby("r9").agg(gfa=("gfa", "sum"), cell_area_m2=("cell_area_m2", "sum"), city=("city", "first"), block=("block", "first"),
                          r8=("r8", "first"), **{f: (f, "mean") for f in V2})
agg = agg[agg.cell_area_m2 > 3 * 12600].reset_index(); agg["y"] = np.log(agg.gfa / agg.cell_area_m2)
print("site-scale units:", len(agg))
f9 = agg.block.map({b: i % 5 for i, b in enumerate(rng.permutation(agg.block.unique()))}).to_numpy()
for mcs in (50, 100):
    KW9 = {**KW, "min_child_samples": mcs}; p = np.zeros(len(agg))
    for k in range(5):
        tr = f9 != k; m = lgb.LGBMRegressor(**KW9).fit(agg.loc[tr, V2], agg.y[tr]); p[~tr] = m.predict(agg.loc[~tr, V2])
    sm = np.mean(np.exp(agg.y - p))
    seen = np.mean([score(agg[(agg.city == c).to_numpy()], p[(agg.city == c).to_numpy()], sm)["district_R2"] for c in sorted(agg.city.unique())])
    un = []
    for c in sorted(agg.city.unique()):
        tr, te = agg[agg.city != c], agg[agg.city == c]; m = lgb.LGBMRegressor(**KW9).fit(tr[V2], tr.y)
        un.append(score(te, m.predict(te[V2]), np.mean(np.exp(tr.y - m.predict(tr[V2]))))["district_R2"])
    print(f"F. LightGBM, all 27 drivers, site scale (res 9), min leaf {mcs}: seen city {seen:.2f} | unseen city {np.mean(un):.2f}")
