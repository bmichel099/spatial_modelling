"""WorldPop Global 2 (R2025A, constrained, 100 m, residents 2020, CC BY 4.0) per res-9 hexagon, compared with GHS-POP:
does either say something about observed GFA that the model does not already know?
Run: SKIP_SETS=mnl,sel python3 diagnostics/worldpop_check.py   (about a minute after the first download)"""
import sys, warnings; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); warnings.filterwarnings("ignore")
import subprocess, numpy as np, pandas as pd, geopandas as gpd, rasterio, h3, lightgbm as lgb
from rasterio.windows import from_bounds; from concurrent.futures import ThreadPoolExecutor
from config import DATA
ISO = {"nl": "NLD", "kl": "MYS", "dxb": "ARE", "ruh": "SAU", "ldn": "GBR", "syd": "AUS", "tyo": "JPN", "nyc": "USA", "prg": "CZE", "rom": "ITA", "sgp": "SGP", "sel": "KOR", "mnl": "PHL"}
OUT = {k: DATA / ("out" if k == "nl" else f"out_{k}") for k in ISO}; F = DATA / "out" / "pop_r9_worldpop.parquet"
W = DATA / "raw_worldpop"; W.mkdir(exist_ok=True)
def read(k):                                      # the server has no partial reads: whole-country files (USA 1.5 GB left out)
    i = ISO[k]; f = W / f"{i}.tif"; u = f"https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/{i}/v1/100m/constrained/{i.lower()}_pop_2020_CN_100m_R2025A_v1.tif"; w = []
    if not f.exists():
        if subprocess.run(["curl", "-sf", "-m", "240", "--retry", "3", "-o", f"{f}.part", u]).returncode: print(k, "download failed", flush=True); return pd.Series(dtype=float, name="pop")
        Path(f"{f}.part").rename(f)
    with rasterio.open(f) as src:
        for g in gpd.read_file(OUT[k] / "study_areas.gpkg", layer="urban_centre").to_crs(src.crs).geometry:
            q = from_bounds(*g.bounds, src.transform).round_offsets().round_lengths(); v = src.read(1, window=q); r, c = np.where(v > 0); xs, ys = rasterio.transform.xy(src.window_transform(q), r, c)
            w.append(pd.DataFrame({"r9": [h3.latlng_to_cell(a, o, 9) for a, o in zip(np.asarray(ys), np.asarray(xs))], "x": np.asarray(xs), "y": np.asarray(ys), "pop": v[r, c]}))
    d = pd.concat(w).drop_duplicates(["x", "y"]); return d.groupby("r9")["pop"].sum()
if not F.exists():
    with ThreadPoolExecutor(6) as ex: pd.concat(ex.map(read, [k for k in ISO if k != "nyc"])).groupby(level=0).sum().rename_axis("r9").to_frame("pop").to_parquet(F)
import s17_split_model as m; from sklearn.metrics import roc_auc_score
b = m.b; NJ = m.KW["n_jobs"]; y = b.y_.to_numpy(); code = b.city.to_numpy(); own = lambda v: pd.Series(v).groupby(code).transform("mean").to_numpy()
P = {"WorldPop": pd.read_parquet(F)["pop"], "GHS-POP": pd.read_parquet(DATA / "out/pop_r9_ghs.parquet")["pop"]}; den = {}
for n, s in P.items(): b[n] = b.r9.map(s).fillna(0).to_numpy(); den[n] = np.log(b[n] / b.cell_area_m2 * 1e4 + 1)
t = pd.DataFrame({n: {c: np.corrcoef(d[code == c], y[code == c])[0, 1] for c in np.unique(code)} for n, d in den.items()})
t["residents WorldPop (M)"] = b.groupby("city").WorldPop.sum() / 1e6; t["residents GHS-POP (M)"] = b.groupby("city")["GHS-POP"].sum() / 1e6
t["m2 per resident, WorldPop"] = b.groupby("city").gfa.sum() / b.groupby("city").WorldPop.sum(); print("correlation of log residents/ha with observed log GFA/ha, 9 ha"); print(t.round(2).to_string()); print(t[t.index != "new_york"].iloc[:, :2].mean().round(3).to_dict())
keep = code != "new_york"; ringp = {x: [z for q in (2, 3, 4) for z in h3.grid_ring(x, q)] for x in b.r9}
for n, s in P.items(): g = s.to_dict(); b["ring_" + n] = np.log(np.array([np.mean([g.get(z, 0) for z in ringp[x]]) for x in b.r9]) / b.cell_area_m2 * 1e4 + 1); b["own_" + n] = den[n]
A_ = b.cell_area_m2.to_numpy(); r2 = lambda o, p: float(1 - np.sum((o - p) ** 2) / np.sum((o - o.mean()) ** 2))
def run(extra, r_):
    p = np.zeros(len(b))
    for k in range(5):
        te = m.fold == k; tr = ~te & keep; be = m.slope(tr); yy = b.y_ - be * b[m.CTX]; yy = yy - m.own_mean(yy); cols = m.COLS + extra; X = m.view(te, r_)
        for e in extra: X[e] = b.loc[te, e]
        p[te] = be * X[m.CTX] + lgb.LGBMRegressor(**m.KW).fit(b.loc[tr, cols], yy[tr]).predict(X[cols])
    g = pd.DataFrame({"c": code, "s": b["r8" if r_ else "r9"], "o": b.gfa, "p": np.exp(p) * A_, "a": A_, "n": 1})[keep]; g["p"] *= g.c.map(g.groupby("c").o.sum() / g.groupby("c").p.sum()); g = g.groupby(["c", "s"]).sum().reset_index(); g = g[g.n >= (5 if r_ else 1)]
    return np.mean([(r2(np.log(q.o / q.a), np.log(q.p / q.a)), (q.p / q.o - 1).abs().median()) for _, q in g.groupby("c")], axis=0)
print("effect on the model (13 cities): R2, median error"); 
for lab, ex in (("current model", []), ("+ residents of the surroundings, WorldPop", ["ring_WorldPop"]), ("+ residents of the surroundings, GHS-POP", ["ring_GHS-POP"]), ("+ residents on the site itself, WorldPop (circular)", ["own_WorldPop"])): print(f"{lab:52s}", "9 ha", run(ex, 0).round(3), "| 70 ha", run(ex, 8).round(3), flush=True)
n = b[b.city.isin(["amsterdam", "rotterdam", "den_haag", "utrecht"]) & (b.gfa_known > 2000)]; yb = (n.gfa_res / n.gfa_known < .5).astype(int)
for k in P: v = np.log((n.gfa + 1) / (n[k] + 1)); print(f"land use, Dutch cities: GFA per resident ({k}) separates mostly non-residential from mostly residential, AUC", round(roc_auc_score(yb, v), 3), "medians m2/resident", round(float(np.exp(v[yb == 1].median()))), round(float(np.exp(v[yb == 0].median()))))
