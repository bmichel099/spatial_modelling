"""Method checks: (A) skewed densities - log target against raw and count-type targets; (B) spatial autocorrelation left in
the residuals; (C) geographically weighted regression (GWR) against one global regression and the current model.
All predictions are out of fold on ~36 km2 areas and each city's predicted total equals its observed total, as in s17.
(D) regression-kriging: drivers first, then the residual of the surroundings; (E) resident population as a driver and as a
land-use signal. Run: SKIP_SETS=mnl,sel N_JOBS=2 python3 diagnostics/method_checks.py A|B|C|D|E   (about a minute each)"""
import sys, os, warnings; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, lightgbm as lgb, h3
import s17_split_model as m
b = m.b; A_ = b.cell_area_m2.to_numpy(); code = b.city.to_numpy(); y = b.y_.to_numpy(); fsi = np.exp(y); NJ = int(os.environ.get("N_JOBS", 2))
KW = {**m.KW, "n_jobs": NJ}; COLS = m.COLS; own = lambda v: pd.Series(v).groupby(code).transform("mean").to_numpy()
r2 = lambda o, p: float(1 - np.sum((o - p) ** 2) / np.sum((o - o.mean()) ** 2))
def score(d, unit="r9"):                          # d: predicted FSI (any scale) -> mean over cities after levelling
    g = pd.DataFrame({"city": code, "s": b[unit], "o": b.gfa, "p": np.maximum(d, 1e-3) * A_, "a": A_, "n": 1})
    g["p"] *= g.city.map(g.groupby("city").o.sum() / g.groupby("city").p.sum()); g = g.groupby(["city", "s"]).sum().reset_index()
    g = g[g.n >= {"r9": 1, "r8": 5}[unit]]; o = []
    for _, q in g.groupby("city"):
        e = (q.p / q.o - 1).abs(); top = q[q.o / q.a >= (q.o / q.a).quantile(.9)]
        o.append((r2(np.log(q.o / q.a), np.log(q.p / q.a)), r2(q.o / q.a, q.p / q.a), e.median(), (q.p - q.o).abs().sum() / q.o.sum(), top.p.sum() / top.o.sum()))
    return np.mean(o, axis=0)
def table(res):
    print(f"{'':34s}{'R2 log':>8s}{'R2 raw':>8s}{'median err':>11s}{'GFA misplaced':>14s}{'densest 10% pred/obs':>21s}")
    for k, d in res.items():
        for u in ("r9", "r8"): print(f"{k+' '+{'r9':'9 ha','r8':'70 ha'}[u]:34s}" + "".join(f"{v:{w}.3f}" for v, w in zip(score(d, u), (8, 8, 11, 14, 21))), flush=True)
def oof(fit):                                     # fit(tr, te) -> predicted FSI for te
    p = np.zeros(len(b))
    for k in range(5): te = m.fold == k; p[te] = fit(~te, te)
    return p
def current(tr, te):
    be, o, _ = m.fit_predict((te, (0,), False, False, NJ)); return np.exp(sum(o[0]))
def moran(e, cities=None):                        # Moran's I with the six touching hexagons, per city, averaged
    pos = {x: i for i, x in enumerate(b.r9)}; i_, j_ = zip(*[(i, pos[z]) for i, x in enumerate(b.r9) for z in h3.grid_ring(x, 1) if z in pos]); i_, j_ = np.array(i_), np.array(j_)
    z = e - own(e); k = code[i_] == code[j_]; i_, j_ = i_[k], j_[k]
    num = pd.Series(z[i_] * z[j_]).groupby(code[i_]).mean(); den = pd.Series(z ** 2).groupby(code).mean(); return num / den
which = sys.argv[1]
if which == "A":
    s = b.groupby("city").fsi.agg(["skew", "median", "mean", "max"]); s["skew_log"] = b.groupby("city").y_.skew(); print(s.round(2).to_string()); print("mean", s.mean().round(2).to_dict())
    rel = fsi / own(fsi); lc = b[m.CTX].to_numpy()          # targets that keep raw units: density relative to the city mean
    def direct(obj, target):
        return lambda tr, te: (lambda q: np.exp(q) if target == "log" else q)(lgb.LGBMRegressor(**{**KW, "objective": obj}).fit(b.loc[tr, COLS], (y - own(y))[tr] if target == "log" else rel[tr]).predict(b.loc[te, COLS]))
    table({"current model (log)": oof(current), "one step, log": oof(direct("l2", "log")), "one step, raw FSI": oof(direct("l2", "raw")),
           "one step, Poisson": oof(direct("poisson", "raw")), "one step, gamma": oof(direct("gamma", "raw"))})
if which == "B":
    full = np.log(oof(current)); noctx = [c for c in COLS if c != m.CTX and not c.startswith("dif_")]
    def nosur(tr, te): return np.exp(lgb.LGBMRegressor(**KW).fit(b.loc[tr, noctx], (y - own(y))[tr]).predict(b.loc[te, noctx]))
    ns = np.log(oof(nosur)); t = pd.DataFrame({"observed log density": moran(y), "residual, no surroundings": moran(y - ns), "residual, current model": moran(y - full)}); print(t.round(2).to_string()); print(t.mean().round(3).to_dict())
    # could the leftover correlation be used? mean residual of rings 2-4 from areas outside the fold
    e = y - full; e = e - own(e); pos = {x: i for i, x in enumerate(b.r9)}
    nb = np.array([np.mean([e[pos[z]] for q in (2, 3, 4) for z in h3.grid_ring(x, q) if z in pos] or [0]) for x in b.r9]); print("correlation of residual with mean residual 0.6-1.4 km away", round(np.corrcoef(e, nb)[0, 1], 3))
if which == "C":
    F = [m.CTX] + m.FEAT; X = b[F].to_numpy(float).copy(); X = np.where(np.isnan(X), np.nanmedian(X, axis=0), X); X = X - np.stack([own(X[:, j]) for j in range(X.shape[1])], 1); X = X / X.std(axis=0); X = np.clip(X, -4, 4); X1 = np.c_[np.ones(len(X)), X]
    yc = y - own(y); xy = b[["x", "y"]].to_numpy(float)
    def ols(tr, te): return np.exp(X1[te] @ np.linalg.lstsq(X1[tr], yc[tr], rcond=None)[0])
    from scipy.spatial import cKDTree
    def gwr(K, ridge=1.0):
        def f(tr, te):
            p = np.zeros(te.sum()); idx = np.where(te)[0]; R = ridge * np.eye(X1.shape[1]); R[0, 0] = 0
            for c in np.unique(code[te]):
                t = np.where(tr & (code == c))[0]; q = np.where(code[idx] == c)[0]; k = min(K, len(t)); T = cKDTree(xy[t])
                for s in range(0, len(q), 500):
                    qq = q[s:s + 500]; d, n = T.query(xy[idx[qq]], k); w = (1 - (d / (d[:, -1:] * 1.0001)) ** 2) ** 2; Z = X1[t[n]]; ZW = Z * w[..., None]
                    beta = np.linalg.solve(np.einsum("nki,nkj->nij", ZW, Z) + R, np.einsum("nki,nk->ni", ZW, yc[t[n]])[..., None])[..., 0]; p[qq] = np.einsum("ni,ni->n", X1[idx[qq]], beta)
            return np.exp(np.clip(p, yc[tr].min(), yc[tr].max()))     # a local regression can explode outside its data
        return f
    def percity(tr, te):
        p = np.zeros(len(b))
        for c in np.unique(code): k = code == c; Z = X1[tr & k]; p[te & k] = X1[te & k] @ np.linalg.solve(Z.T @ Z + np.eye(Z.shape[1]), Z.T @ yc[tr & k])
        return np.exp(p[te])
    table({"current model": oof(current), "one global regression": oof(ols), "one regression per city": oof(percity), "GWR, nearest 300 hexagons": oof(gwr(300)), "GWR, nearest 800 hexagons": oof(gwr(800))})

if which == "D":                                  # standard geostatistics: y = f(own drivers) + spatially correlated residual
    OWNF = m.FEAT; ring = [[z for q in (2, 3, 4) for z in h3.grid_ring(x, q)] for x in b.r9]; pos = {x: i for i, x in enumerate(b.r9)}
    ring = [np.array([pos[z] for z in r if z in pos], int) for r in ring]; yc = y - own(y)
    def kriging(tr, te):
        ti = np.where(tr)[0]; sub = b.r7.map({k: i % 4 for i, k in enumerate(np.random.default_rng(1).permutation(b.r7.unique()))}).to_numpy(); e = np.zeros(len(b))
        for s in range(4):                        # out-of-fold residuals of the first step inside the training data
            a = tr & (sub != s); e_ = lgb.LGBMRegressor(**KW).fit(b.loc[a, OWNF], yc[a]); q = (tr & (sub == s)); e[q] = yc[q] - e_.predict(b.loc[q, OWNF])
        f = lgb.LGBMRegressor(**KW).fit(b.loc[tr, OWNF], yc[tr]); e[te] = yc[te] - f.predict(b.loc[te, OWNF])
        nb = np.array([e[r].mean() if len(r) else 0. for r in ring]); k = float((nb[tr] * e[tr]).sum() / (nb[tr] ** 2).sum()); print("weight on the surroundings' residual", round(k, 2), flush=True)
        return np.exp(f.predict(b.loc[te, OWNF]) + k * nb[te])
    table({"current model": oof(current), "regression-kriging": oof(kriging)})
if which == "E":
    import geopandas as gpd, rasterio; from rasterio.windows import from_bounds; from pyproj import Transformer
    from config import DATA, GHSL_POP_2020, PROXY_HOSTPORT; from concurrent.futures import ThreadPoolExecutor
    SRC = os.environ.get("POP_RASTER"); f_ = DATA / "out" / f"pop_r9_{os.environ.get('POP_NAME', 'ghs')}.parquet"
    if not f_.exists():                           # residents per hexagon: 100 m cells assigned by their centre
        def read(o):
            sa = gpd.read_file(o / "study_areas.gpkg", layer="urban_centre").to_crs("ESRI:54009"); w = []
            with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open("/vsicurl/" + GHSL_POP_2020) as src:
                for g in sa.geometry:
                    k = from_bounds(*g.bounds, src.transform).round_offsets().round_lengths(); v = src.read(1, window=k); r, c = np.where(v > 0); xs, ys = rasterio.transform.xy(src.window_transform(k), r, c); w.append(pd.DataFrame({"x": np.asarray(xs), "y": np.asarray(ys), "v": v[r, c]}))
            return pd.concat(w).drop_duplicates(["x", "y"])
        with ThreadPoolExecutor(4) as ex: q = pd.concat(ex.map(read, [o for o, _ in m.SETS.values()]))
        lon, lat = Transformer.from_crs("ESRI:54009", 4326, always_xy=True).transform(q.x.to_numpy(), q.y.to_numpy()); q["r9"] = [h3.latlng_to_cell(u, w, 9) for u, w in zip(lat, lon)]; q.groupby("r9").v.sum().to_frame("pop").to_parquet(f_)
    b["pop"] = b.r9.map(pd.read_parquet(f_)["pop"]).fillna(0).to_numpy(); d = b[b["pop"] > 1]
    lp = np.log(d["pop"] / d.cell_area_m2 * 1e4); print("log population density against observed log GFA density (GHS-POP, 9 ha)"); print(pd.DataFrame({"r": d.groupby("city").apply(lambda g: np.corrcoef(lp[g.index], g.y_)[0, 1]), "ghsl_volume_r": d.groupby("city").apply(lambda g: np.corrcoef(lp[g.index], np.log(g.ghsl_fsi.clip(lower=1e-3)))[0, 1])}).round(2).to_string())
    n = b[b.city.isin(["amsterdam", "rotterdam", "den_haag", "utrecht"]) & (b.gfa_known > 2000)].copy(); n["m2pp"] = np.log((n.gfa + 1) / (n["pop"] + 1)); n["cls"] = np.where(n.gfa_res / n.gfa_known >= .5, "mostly residential", "mostly non-residential")
    from sklearn.metrics import roc_auc_score; from sklearn.linear_model import LogisticRegression; from sklearn.model_selection import cross_val_predict, GroupKFold
    print(n.groupby("cls").agg(n=("r9", "size"), median_m2_per_resident=("m2pp", lambda v: float(np.exp(v.median())))).round(0).to_string()); yb = (n.cls == "mostly non-residential").astype(int); print("AUC, GFA per resident alone", round(roc_auc_score(yb, n.m2pp), 3))
    def auc(cols): return round(roc_auc_score(yb, cross_val_predict(lgb.LGBMClassifier(n_estimators=150, learning_rate=.05, num_leaves=7, min_child_samples=40, verbose=-1, n_jobs=NJ), n[cols], yb, groups=n.r6, cv=GroupKFold(5), method="predict_proba")[:, 1]), 3)
    print("AUC, drivers + amenities", auc(COLS), "| plus GFA per resident", auc(COLS + ["m2pp"]))
