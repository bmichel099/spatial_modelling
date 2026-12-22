"""How much can accuracy be raised? (Dutch cities + Kuala Lumpur, H3 res 9)
Variants: base (14 worldwide drivers, v0.6.1) / + prime locations (distance to nearest prime cell ÷ city radius,
tradable businesses 1–3 km) / + neighbourhood context (mean log FSI of built cells 2–4 rings away, ≈0.6–1.4 km,
the site and its neighbours excluded) / + both.
Scores: seen-city R² (2 km block CV, city level removed), unseen-city R² (leave-city-out, level removed);
site-size accuracy: median absolute % error of GFA totals for res 9 (≈10 ha), res 8 (≈70 ha), res 7 (≈5 km²) sites;
noise ceiling: correlation of two satellite/official measures at res 9."""
import sys, numpy as np, pandas as pd, lightgbm as lgb, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
exec(open(Path(__file__).resolve().parents[1] / "s11_v06.py").read().split("# ---- out-of-fold predictions")[0])
def r2(y, q): return float(1 - np.sum((y - q) ** 2) / np.sum((y - np.mean(y)) ** 2))
ctx = pd.concat([pd.read_parquet(o / "context_r9.parquet") for o, _ in SETS.values() if (o / "context_r9.parquet").exists()])
b = b.merge(ctx[["r9", "rel_d_prime", "log_tradable_1_3km"]], on="r9", how="left")
ly = dict(zip(b.r9, b.y_))
def ring_mean(cell):
    v = [ly[x] for k in (2, 3, 4) for x in h3.grid_ring(cell, k) if x in ly]
    return np.mean(v) if v else np.nan
b["ctx_logfsi"] = [ring_mean(x) for x in b.r9]
rng = np.random.default_rng(0)
fold = b.block.map({k: i % 5 for i, k in enumerate(rng.permutation(b.block.unique()))}).to_numpy()
cities = sorted(b.city.unique())
VAR = {"base (v0.6.1)": WORLD, "+ prime locations": WORLD + ["rel_d_prime", "log_tradable_1_3km"],
       "+ neighbourhood context": WORLD + ["ctx_logfsi"], "+ both": WORLD + ["rel_d_prime", "log_tradable_1_3km", "ctx_logfsi"]}
preds = {}
for name, F in VAR.items():
    p = np.zeros(len(b))
    for k in range(5):
        tr = fold != k; p[~tr] = lgb.LGBMRegressor(**KW).fit(b.loc[tr, F], b.y_[tr]).predict(b.loc[~tr, F])
    for c_ in cities:                                    # level per city from the city's own data (as in v0.6.1 for satellite cities)
        i = (b.city == c_).to_numpy(); p[i] += np.mean(b.y_[i] - p[i])
    preds[name] = p
    seen = {c_: r2(b.y_[(b.city == c_).to_numpy()].to_numpy(), p[(b.city == c_).to_numpy()]) for c_ in cities}
    un = {}
    for c_ in cities:
        i = (b.city == c_).to_numpy(); tr = b[~i & (b.truth == "official").to_numpy()]      # unseen: official-data cities only
        q = lgb.LGBMRegressor(**KW).fit(tr[F], tr.y_).predict(b.loc[i, F]); y = b.y_[i].to_numpy(); un[c_] = r2(y - y.mean(), q - q.mean())
    print(f"{name:26s} seen R2 " + " ".join(f"{c_[:4]} {v:.2f}" for c_, v in seen.items()) + " | unseen R2 " + " ".join(f"{c_[:4]} {v:.2f}" for c_, v in un.items()), flush=True)

print("\nSite-size accuracy (seen city, median absolute % error of GFA total | share within ±25%):")
for name in ("base (v0.6.1)", "+ both"):
    p = preds[name]; sm = np.exp(np.var(b.y_ - p) / 2)
    out = []
    for res, label in ((9, "≈10 ha"), (8, "≈70 ha"), (7, "≈5 km²")):
        g = b.assign(pg=np.exp(p) * sm * b.cell_area_m2, s=[h3.cell_to_parent(x, res) for x in b.r9]).groupby(["city", "s"])[["gfa", "pg", "cell_area_m2"]].sum()
        g = g[g.cell_area_m2 > 0.5 * h3.average_hexagon_area(res, unit="m^2")]
        for grp, gg in g.groupby(level=0):
            e = np.abs(gg.pg / gg.gfa - 1); out.append((label, "Dutch cities" if grp in ("amsterdam", "rotterdam", "den_haag", "utrecht") else grp, np.median(e), np.mean(e <= .25)))
    o = pd.DataFrame(out, columns=["site", "region", "mdape", "within25"]).groupby(["site", "region"]).mean()
    print(name); print(o.round(2).to_string())

print("\nNoise ceiling at res 9 (correlation of log FSI between two measurements):")
for grp, mask in (("Dutch cities (official vs GHSL)", (b.truth == "official")), ("Kuala Lumpur (Google vs GHSL)", b.city == "kuala_lumpur"),
                  ("Dubai (footprints vs GHSL)", b.city == "dubai"), ("Riyadh (footprints vs GHSL)", b.city == "riyadh")):
    ok = (mask & (b.ghsl_fsi > .01)).to_numpy()
    if ok.sum() > 50:
        r = np.corrcoef(b.y_[ok], np.log(b.ghsl_fsi[ok]))[0, 1]; print(f"  {grp:34s} r = {r:.2f}  (r² {r*r:.2f})")
