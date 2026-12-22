"""Do city-relative versions of the city-scale drivers transfer better between countries?
relative: log market access minus the city's median; car time to centre / city median; distance to centre / city radius
(radius = sqrt(urban-centre area / pi)). Local drivers (stops, stations, street network, water, parks) unchanged.
Tests at H3 res 9: Dutch-only model -> Kuala Lumpur (transfer), and joint model with 2 km block CV (seen city)."""
import sys, numpy as np, pandas as pd, lightgbm as lgb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
src = open(Path(__file__).resolve().parents[1] / "s11_v06.py").read()
exec(src.split("# ---- out-of-fold predictions")[0])
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
med = b.groupby("city")[["log_cma_car", "log_fma_car", "t_centre_car"]].transform("median")
b["rel_cma_car"] = b.log_cma_car - med.log_cma_car; b["rel_fma_car"] = b.log_fma_car - med.log_fma_car
b["rel_t_centre_car"] = b.t_centre_car / med.t_centre_car
radius = c.groupby("city").cell_area_m2.sum().pipe(lambda a: np.sqrt(a / np.pi) / 1000)
b["rel_d_centre"] = b.d_centre_km / b.city.map(radius)
REL = [f for f in WORLD if f not in ("log_cma_car", "log_fma_car", "t_centre_car", "d_centre_km")] + ["rel_cma_car", "rel_fma_car", "rel_t_centre_car", "rel_d_centre"]
rng = np.random.default_rng(0)
fold = b.block.map({k: i % 5 for i, k in enumerate(rng.permutation(b.block.unique()))}).to_numpy()
nl, kl = (b.truth == "official").to_numpy(), (b.city == "kuala_lumpur").to_numpy()
for name, F in (("absolute drivers (v0.6)", WORLD), ("city-relative city-scale drivers", REL)):
    m = lgb.LGBMRegressor(**KW).fit(b.loc[nl, F], b.y_[nl]); pk = m.predict(b.loc[kl, F]); yk = b.y_[kl].to_numpy()
    p = np.zeros(len(b))
    for k in range(5):
        tr = fold != k; p[~tr] = lgb.LGBMRegressor(**KW).fit(b.loc[tr, F], b.y_[tr]).predict(b.loc[~tr, F])
    seen = {c_: round(r2(b.y_[(b.city == c_).to_numpy()].to_numpy(), p[(b.city == c_).to_numpy()] + np.mean(b.y_[(b.city == c_).to_numpy()] - p[(b.city == c_).to_numpy()])), 2) for c_ in sorted(b.city.unique())}
    lo_, hi_ = b.loc[nl, F].quantile(.01), b.loc[nl, F].quantile(.99)
    outside = float(((b.loc[kl, F] < lo_) | (b.loc[kl, F] > hi_)).any(axis=1).mean())
    print(f"{name}: transfer NL->KL R2 (level removed) {r2(yk - yk.mean(), pk - pk.mean()):.2f} | seen-city R2 (level removed) {seen} | KL sites outside Dutch range {outside:.0%}")
