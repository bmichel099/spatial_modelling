"""Is the approach more complex than it needs to be?

Compares, with the same seen-city (2 km block CV) and unseen-city (leave-city-out) tests and district FSI R² (res 8):
  A. LightGBM, all 27 drivers (current)
  B. LightGBM, compact theory-led set (11 drivers: market access, centrality, transit service, street network, amenities)
  C. Linear model (OLS on log FSI, logged distances), compact set, city intercepts (seen) / no city term (unseen)
  D. Linear model, monocentric only (distance to centre)
  E. LightGBM, compact set, fitted at site scale (H3 res 9, ≈9 ha: GFA and drivers aggregated) instead of hexagons
"""
import sys, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s10_compare.py").read().split("rows = []")[0])
COMPACT = ["log_jobs_pt45", "log_jobs_car30", "d_centre_km", "log_dep_all_800", "d_rail_m", "nach_4800", "integ_800",
           "node_density_800", "d_water_km", "d_park_km", "d_motorway_km"]
LOGS = {"d_centre_km", "d_rail_m", "d_water_km", "d_park_km", "d_motorway_km"}
def design(df, F):
    X = pd.DataFrame({f: (np.log(df[f] + (0.1 if f.endswith("km") else 100)) if f in LOGS else df[f]) for f in F}, index=df.index)
    return X.fillna(X.median())
class Linear:
    def __init__(self, F, city): self.F, self.city = F, city
    def fit(self, df, y):
        X = design(df, self.F); self.mu, self.sd = X.mean(), X.std()
        Z = ((X - self.mu) / self.sd).to_numpy()
        C = pd.get_dummies(df.city).astype(float) if self.city else pd.DataFrame(np.ones((len(df), 1)), index=df.index)
        self.cols = C.columns; A = np.column_stack([Z, C.to_numpy()])
        self.b = np.linalg.lstsq(A, y.to_numpy(), rcond=None)[0]; return self
    def predict(self, df):
        Z = ((design(df, self.F) - self.mu) / self.sd).to_numpy(); k = Z.shape[1]
        if self.city:
            C = pd.get_dummies(df.city).reindex(columns=self.cols, fill_value=0).astype(float).to_numpy()
            off = C @ self.b[k:] + (C.sum(1) == 0) * self.b[k:].mean()
        else: off = self.b[k]
        return Z @ self.b[:k] + off

rng = np.random.default_rng(0)
fold = d.block.map({b: i % 5 for i, b in enumerate(rng.permutation(d.block.unique()))}).to_numpy()
d["r9"] = [h3.cell_to_parent(c, 9) for c in d.h3]

def run(name, make, F, seen_city_feature):
    p = np.zeros(len(d))
    for k in range(5):
        tr = fold != k; m = make(True).fit(d.loc[tr, F + (["city_c"] if seen_city_feature else [])] if not isinstance(make(True), Linear) else d[tr], d.y[tr])
        Xte = d.loc[~tr, F + (["city_c"] if seen_city_feature else [])] if not isinstance(m, Linear) else d[~tr]
        Xtr = d.loc[tr, F + (["city_c"] if seen_city_feature else [])] if not isinstance(m, Linear) else d[tr]
        p[~tr] = m.predict(Xte); sm = np.mean(np.exp(d.y[tr] - m.predict(Xtr)))
    seen = np.mean([score(d[(d.city == c).to_numpy()], p[(d.city == c).to_numpy()], sm)["district_R2"] for c in sorted(d.city.unique())])
    un = []
    for c in sorted(d.city.unique()):
        tr, te = d[d.city != c], d[d.city == c]; m = make(False)
        if isinstance(m, Linear): m.fit(tr, tr.y); pt, ptr = m.predict(te), m.predict(tr)
        else: m.fit(tr[F], tr.y); pt, ptr = m.predict(te[F]), m.predict(tr[F])
        un.append(score(te, pt, np.mean(np.exp(tr.y - ptr)))["district_R2"])
    print(f"{name:58s} seen city {seen:.2f} | unseen city {np.mean(un):.2f}", flush=True)

gbm = lambda _: lgb.LGBMRegressor(**KW)
run("A. LightGBM, all 27 drivers", gbm, V2, True)
run("B. LightGBM, compact 11 drivers", gbm, COMPACT, True)
run("C. Linear, compact 11 drivers (+ city intercepts when seen)", lambda seen: Linear(COMPACT, seen), COMPACT, False)
run("D. Linear, distance to centre only (+ city intercepts)", lambda seen: Linear(["d_centre_km"], seen), ["d_centre_km"], False)

# E. site scale: aggregate hexagons to res 9, fit there, score at res 8 like the others
agg = d.groupby("r9").agg(gfa=("gfa", "sum"), cell_area_m2=("cell_area_m2", "sum"), city=("city", "first"), block=("block", "first"),
                          r8=("r8", "first"), **{f: (f, "mean") for f in COMPACT})
agg = agg[agg.cell_area_m2 > 3 * 12600].reset_index(); agg["y"] = np.log(agg.gfa / agg.cell_area_m2)
f9 = agg.block.map({b: i % 5 for i, b in enumerate(rng.permutation(agg.block.unique()))}).to_numpy()
KW9 = {**KW, "min_child_samples": 50}
p = np.zeros(len(agg))
for k in range(5):
    tr = f9 != k; m = lgb.LGBMRegressor(**KW9).fit(agg.loc[tr, COMPACT], agg.y[tr]); p[~tr] = m.predict(agg.loc[~tr, COMPACT])
sm = np.mean(np.exp(agg.y - p))
seen = np.mean([score(agg[(agg.city == c).to_numpy()], p[(agg.city == c).to_numpy()], sm)["district_R2"] for c in sorted(agg.city.unique())])
un = []
for c in sorted(agg.city.unique()):
    tr, te = agg[agg.city != c], agg[agg.city == c]; m = lgb.LGBMRegressor(**KW9).fit(tr[COMPACT], tr.y)
    un.append(score(te, m.predict(te[COMPACT]), np.mean(np.exp(tr.y - m.predict(tr[COMPACT]))))["district_R2"])
print(f"{'E. LightGBM, compact 11 drivers, fitted at site scale (res 9)':58s} seen city {seen:.2f} | unseen city {np.mean(un):.2f}")
