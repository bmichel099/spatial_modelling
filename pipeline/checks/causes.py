"""Could the model do without the density of the surroundings and the amenities, and use only causes of density?

Both go with density, but partly because they follow it. This test drops them and puts everything in their place that can be measured
worldwide and comes before density: access to jobs and people, centrality in the street and rail networks, geography.

part "prepare"  for one city set: terrain (Copernicus GLO-30, a surface model, so ground = lowest tenth of each ~270 m block), share of
                the ground covered by buildings in 1975, 2000 and 2020 (GHSL, ~300 m), street centrality at 800 m and 4.8 km.
                Output: data/out_<set>/causes_r9.parquet
part "ladder"   "areas" or "cities": accuracy of the regression when groups of causes are added one by one, up to the tool's own variables; also with the
                causes predicting first and their miss in the surroundings added after
part "trees"    the same variables in a flexible model (LightGBM): is the limit the equation or the variables? "areas" or "cities"
part "inside"   what is in the density of the surroundings: how much the causes explain of it, and what the rest is worth
part "effects"  the effect of a station, stops, junctions and main roads with and without the surroundings
part "plans"    sites built after 2000, and sites with a station in low-density surroundings: which model comes closest?
All: empty ~70 ha sites in areas (or cities) not seen.

Run: CITYSET=rom python3 checks/causes.py prepare ; python3 checks/causes.py ladder areas | ladder cities | trees areas | trees cities | inside | effects | plans
Output: data/out/causes_<part>.json. Under a minute each, the ones with trees 1 to 3 minutes.
"""
import json
import sys
import warnings
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from scipy import sparse

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
warnings.filterwarnings("ignore")
STREETS = {"streets 4.8 km, closeness": "cc_harmonic_4800_ang", "streets 4.8 km, through traffic": "cc_betweenness_4800_ang",
           "streets 800 m, closeness": "cc_harmonic_800_ang", "streets 800 m, through traffic": "cc_betweenness_800_ang"}


def prepare():
    import rasterio
    from pyproj import Transformer
    from rasterio.windows import from_bounds
    from scipy.ndimage import uniform_filter
    from config import GHSL, OUT, PROXY_HOSTPORT
    net = pd.read_parquet(OUT / "network_hex.parquet")
    net = net[["h3"]].join(net.reindex(columns=list(STREETS.values())))       # street centrality was not computed for the cities added in v2.0
    out = net.assign(r9=[h3.cell_to_parent(x, 9) for x in net.h3]).drop(columns="h3").groupby("r9").mean()
    la, lo = np.array([h3.cell_to_latlng(x) for x in out.index]).T
    elev, slope = np.full(len(out), np.nan), np.full(len(out), np.nan)
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        for a, o in sorted(set(zip(np.floor(la).astype(int), np.floor(lo).astype(int)))):
            name = f"Copernicus_DSM_COG_10_{'N' if a >= 0 else 'S'}{abs(a):02d}_00_{'E' if o >= 0 else 'W'}{abs(o):03d}_00_DEM"
            i = (np.floor(la) == a) & (np.floor(lo) == o)
            with rasterio.open(f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif") as src:
                w = from_bounds(lo[i].min() - .01, la[i].min() - .01, lo[i].max() + .01, la[i].max() + .01, src.transform)
                w = w.intersection(rasterio.windows.Window(0, 0, src.width, src.height)).round_offsets().round_lengths()
                z, to = src.read(1, window=w).astype(float), src.window_transform(w)
            k, (h, v) = 9, (s // 9 * 9 for s in z.shape)
            z = np.percentile(z[:h, :v].reshape(h // k, k, v // k, k).swapaxes(1, 2).reshape(h // k, v // k, -1), 10, axis=2)
            to = to * rasterio.Affine.scale(k)
            g = np.gradient(z, abs(to.e) * 111320, to.a * 111320 * np.cos(np.radians(la[i].mean())))
            r, c = (np.clip(q, 0, n - 1) for q, n in zip(rasterio.transform.rowcol(to, lo[i], la[i]), z.shape))
            elev[i], slope[i] = z[r, c], np.degrees(np.arctan(np.hypot(*g)))[r, c]
        out["slope"], out["elevation"] = slope, elev - np.nanmedian(elev)
        x, y = Transformer.from_crs(4326, "ESRI:54009", always_xy=True).transform(lo, la)
        for year in (1975, 2000, 2020):
            with rasterio.open(f"/vsicurl/{GHSL}/ghs-built-s/r2023a/54009/100m/{year}/GHS_BUILT_S_E{year}_GLOBE_R2023A_54009_100_V1_0.tif") as src:
                w = from_bounds(x.min() - 500, y.min() - 500, x.max() + 500, y.max() + 500, src.transform).round_offsets().round_lengths()
                s, to = uniform_filter(src.read(1, window=w).astype(float), 3), src.window_transform(w)
            out[f"built_{year}"] = s[((y - to.f) / to.e).astype(int), ((x - to.c) / to.a).astype(int)] / 1e4
    out.reset_index().to_parquet(OUT / "causes_r9.parquet", index=False)
    print(OUT.name, len(out), out.isna().sum().sum(), "missing |", out.mean().round(2).to_dict(), flush=True)


def grow(X, y):
    import lightgbm as lgb
    from tree_model import TREES
    return lgb.LGBMRegressor(**TREES, n_jobs=2).fit(X, y)


# ---------------------------------------------------------------- variables

class Causes:
    """The variables in two views (0 fitting, 8 empty site), in groups. "around" = average over the surroundings."""

    def __init__(self):
        import model_v20 as m
        from job_access import Sites, surroundings
        self.m, b = m, m.b
        read = lambda name: pd.concat([pd.read_parquet(f / name) for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9").reindex(b.r9).reset_index(drop=True)
        c, jobs, rail = read("causes_r9.parquet"), read("job_access_r9.parquet"), read("station_network_r9.parquet")
        self.c = c
        relative = lambda v: np.log(v / m.city_mean(v) + .05)
        lost = m.cells.assign(lost=(m.cells.water_m2 + m.cells.parks_m2) / m.cells.cell_area_m2).set_index("r9").lost.clip(0, 1).to_dict()
        site = {k: m.FORM[k](b[v]) for k, v in m.SITE.items()}
        access = {"jobs by car": b.rel_cma_car, "distance to centre": b.rel_d_centre, "jobs by rail": relative(jobs.rail_jobs), "people by rail": relative(jobs.rail_people)}
        centrality = {k: np.log(c[v] + (c[v].mean() * .01)) for k, v in STREETS.items()}
        centrality |= {f"rail: {k}": np.log1p(rail[k]) for k in ("stations_1600", "directions_800", "between_800", "reach_30")}
        geography = {"distance to water": np.log1p(b.d_water_km), "distance to park": np.log1p(b.d_park_km), "slope": np.log1p(c.slope), "elevation": c.elevation,
                     "land lost to water and parks, 2 km": pd.Series([np.mean([lost[z] for z in h3.grid_disk(x, 6) if z in lost]) for x in b.r9])}
        self.groups = {"site": list(site), "access": list(access), "centrality": list(centrality), "geography": list(geography)}
        self.x = {v: m.terms(v)[["density of surroundings", *m.AMENITIES, "centre"]].join(pd.DataFrame({k: np.asarray(z, float) for k, z in (site | access | centrality | geography).items()})) for v in (0, 8)}
        self.x = {v: x.rename(columns={"amenities around": "amenities, difference"}) for v, x in self.x.items()}
        around = {**site, **centrality, **{k: geography[k] for k in ("slope", "elevation")}, "built over in 1975": c.built_1975}
        self.near = {}                                       # view -> matrix that averages over the surroundings
        for v, idx in surroundings(m).items():
            size = np.array([len(n) for n in idx])
            self.near[v] = sparse.csr_matrix((np.repeat(1 / np.maximum(size, 1), size), np.concatenate([np.asarray(n, int) for n in idx]), np.r_[0, size.cumsum()]), shape=(len(idx), len(idx)))
            z = np.column_stack([np.asarray(s, float) for s in around.values()])
            seen = {}
            mean = np.array([seen.setdefault(id(n), np.nanmean(z[n], axis=0) if len(n) else np.full(z.shape[1], np.nan)) for n in idx])
            self.x[v] = self.x[v].join(pd.DataFrame(mean, columns=[f"{k}, around" for k in around]))
            self.x[v] = self.x[v].fillna(self.x[0].mean())
            self.x[v]["nothing"] = 0.
        self.groups["conditions around"] = [f"{k}, around" for k in around if k != "built over in 1975"]
        self.groups["earlier development around"] = ["built over in 1975, around"]
        self.sites = Sites(m, self.x)
        self.all = [k for g in ("site", "access", "centrality", "geography", "conditions around") for k in self.groups[g]]

    def minus_city(self, names):
        """The variables minus their average in the city. Without this, folds with slightly different weights would put parts of the
        same city at different levels."""
        level = self.x[0][names].groupby(self.m.city).transform("mean")
        return {v: (self.x[v][names] - level).to_numpy() for v in self.x}

    def held_out(self, names, folds, model="regression"):
        """Log density of every hexagon as part of an empty site, not levelled."""
        m, p = self.m, np.zeros(len(self.m.b))
        X = self.minus_city(names)
        for k in np.unique(folds):
            i = folds == k
            if model == "regression":
                p[i] = X[8][i] @ m.fit(self.x[0], names, ~i).to_numpy()
            else:
                p[i] = grow(X[0][~i], m.within(m.y, ~i)).predict(X[8][i])
        return p

    def causes_first(self, names, folds):
        """The causes predict first; what they miss in the surroundings (observed minus predicted there) is added in a second step."""
        m, p, X = self.m, np.zeros(len(self.m.b)), self.minus_city(names)
        for k in np.unique(folds):
            i = folds == k
            w = m.fit(self.x[0], names, ~i).to_numpy()
            missed = m.within(m.y - X[0] @ w)
            around = {v: a @ missed for v, a in self.near.items()}
            weight = around[0][~i] @ missed[~i] / (around[0][~i] @ around[0][~i])
            p[i] = X[8][i] @ w + weight * around[8][i]
        return p

    def score(self, p):
        """Typical error, R2 and squared error per site, as in model.accuracy."""
        m, r8 = self.m, self.sites.site
        t = pd.DataFrame({"city": m.city, "obs": m.b.gfa, "area": m.area, "pred": np.exp(p) * m.area})
        t["pred"] *= t.groupby("city").obs.transform("sum") / t.groupby("city").pred.transform("sum")
        s = t.groupby(r8).agg(city=("city", "first"), obs=("obs", "sum"), pred=("pred", "sum"), area=("area", "sum"), n=("obs", "size"))
        s = s[s.n >= 5]
        e, o, by = np.log(s.pred / s.obs), np.log(s.obs / s.area), lambda v: v.groupby(s.city)
        r2 = 1 - by(e ** 2).sum() / by((o - by(o).transform("mean")) ** 2).sum()
        return {"typical error": float(by((s.pred / s.obs - 1).abs()).median().mean()), "r2": float(r2.mean()), "by city": r2.round(3).to_dict(),
                "error by city": by((s.pred / s.obs - 1).abs()).median().round(4).to_dict()}


def lists(c):
    g, amen = c.groups, ["amenities", "amenities, difference"]
    s = ["density of surroundings"]
    return {"city average only": ["nothing"], "stations, stops, junctions, main road": g["site"], "+ access to jobs and people": g["site"] + g["access"],
            "+ street and rail centrality": g["site"] + g["access"] + g["centrality"], "+ geography": g["site"] + g["access"] + g["centrality"] + g["geography"],
            "+ conditions of the surroundings (all causes)": c.all, "+ built over in 1975 around": c.all + g["earlier development around"],
            "surroundings only": s, "all causes + surroundings": c.all + s, "all causes + surroundings + centre": c.all + s + ["centre"],
            "all causes + centre": c.all + ["centre"], "all causes + amenities": c.all + amen, "all causes + surroundings + amenities": c.all + s + amen}


def ladder(how):
    c = Causes()
    m, out = c.m, {}
    f = m.area_folds() if how == "areas" else m.city
    tool = {v: m.terms(v) for v in (0, 8)}
    versions = {k: lambda v=v: c.held_out(v, f) for k, v in lists(c).items()}
    versions |= {"causes first, then what they miss around": lambda: c.causes_first(c.all, f), "causes first, then what they miss around, + centre": lambda: c.causes_first(c.all + ["centre"], f)}
    versions |= {"THE TOOL, masterplan": lambda: m.held_out(tool, m.MASTERPLAN, 8, f), "THE TOOL, map": lambda: m.held_out(tool, m.MAP, 8, f)}
    for name, predict in versions.items():
        out[name] = r = c.score(predict())
        print(f"{how}: {name:56s} {r['typical error']:.3f} R2 {r['r2']:.3f}", flush=True)
    return out


def trees(how):
    c, out = Causes(), {}
    f = c.m.area_folds() if how == "areas" else c.m.city
    chosen = lists(c)
    names = ["+ conditions of the surroundings (all causes)", "+ built over in 1975 around", "all causes + surroundings", "all causes + surroundings + amenities"]
    for k in names if how == "areas" else names[:1] + names[2:3]:
        out[k] = r = c.score(c.held_out(chosen[k], f, "trees"))
        print(f"trees, {how}: {k:48s} {r['typical error']:.3f} R2 {r['r2']:.3f}", flush=True)
    return out


def inside():
    """Density of the surroundings = what the causes explain (held out) + the rest. What is each part worth for the site?"""
    c = Causes()
    m, f, s = c.m, c.m.area_folds(), "density of surroundings"
    ctx = pd.Series(c.x[8][s])
    out = {}
    X = c.x[8][c.all] - c.x[8][c.all].groupby(m.city).transform("mean")
    X = X.to_numpy()
    w = pd.Series(m.within(ctx))
    by_line, by_trees = np.zeros(len(w)), np.zeros(len(w))
    for k in np.unique(f):
        i = f == k
        by_line[i] = X[i] @ np.linalg.lstsq(X[~i], w[~i], rcond=None)[0]
        by_trees[i] = grow(X[~i], w[~i]).predict(X[i])
    share = lambda p: float(np.mean([1 - ((w - p)[m.city == k] ** 2).sum() / (w[m.city == k] ** 2).sum() for k in np.unique(m.city)]))
    y = m.within(m.y)
    for name, p in {"regression": by_line, "trees": by_trees}.items():
        both = np.column_stack([m.within(pd.Series(p)), m.within(pd.Series(w - p)), *(m.within(c.x[8][k]) for k in m.SITE)])
        b = np.linalg.lstsq(both, y, rcond=None)[0]
        out[name] = {"share of surrounding density explained by causes": share(p), "weight of the explained part": float(b[0]), "weight of the rest": float(b[1]),
                     "correlation of the rest with the site's density": float(np.corrcoef(w - p, y)[0, 1]), "correlation of the explained part": float(np.corrcoef(p, y)[0, 1])}
        print(name, {k: round(v, 3) for k, v in out[name].items()}, flush=True)
    return out


def effects():
    """Effect on GFA (%) of the changes of model.CHANGE, with three ways to deal with the surroundings."""
    c, out = Causes(), {}
    m, near = c.m, c.m.near
    t = {k: (near(400), near(1050)) for k in ("train station", "metro station", "tram stop")}
    t |= {"stops within 800 m": (np.log(9 / 5), 0), "junction density": (np.log(1.5), 0), "main road": (near(100, m.ROAD_REACH) - near(500, m.ROAD_REACH), 0)}
    x = m.terms(0)
    models = {"site variables only": (c.groups["site"], None), "all causes, no surrounding density": (c.all, None), "all causes + surrounding density": (c.all + ["density of surroundings"], None),
              "all causes + surrounding density + amenities": (c.all + ["density of surroundings", "amenities", "amenities, difference"], None)}
    for name, (names, _) in models.items():
        w = m.fit(c.x[0], names)
        out[name] = {k: float(100 * np.expm1(w[k] * own + w.get(f"{k}, around", 0) * around)) for k, (own, around) in t.items()}
    tool = m.effects(x, m.MASTERPLAN)
    out["the tool, masterplan"] = {k: float(tool.effect_pct[k]) for k in t}
    print(pd.DataFrame(out).round(1).to_string())
    return out


def plans():
    """Predicted over observed GFA and typical error in groups of sites that resemble masterplans."""
    c, out = Causes(), {}
    m, f = c.m, c.m.area_folds()
    p = {"causes only": c.held_out(c.all, f), "causes + centre": c.held_out(c.all + ["centre"], f), "causes first + centre": c.causes_first(c.all + ["centre"], f), "the tool, masterplan": m.held_out({v: m.terms(v) for v in (0, 8)}, m.MASTERPLAN, 8, f),
         "causes + surroundings": c.held_out(c.all + ["density of surroundings"], f)}
    t = pd.DataFrame({"city": m.city, "obs": m.b.gfa, "area": m.area, "s00": c.c.built_2000, "s20": c.c.built_2020, "ctx": c.x[8]["density of surroundings"],
                      "station": np.minimum(m.b.d_rail_m, m.b.d_metro_m), "centre": c.x[8].centre} | {k: np.exp(v) * m.area for k, v in p.items()})
    for k in p:
        t[k] *= t.groupby("city").obs.transform("sum") / t.groupby("city")[k].transform("sum")
    s = t.groupby(c.sites.site).agg({"city": "first", "obs": "sum", "area": "sum", "s00": "sum", "s20": "sum", "ctx": "mean", "station": "min", "centre": "max"} | {k: "sum" for k in p}).assign(n=t.groupby(c.sites.site).size())
    s = s[s.n >= 5]
    low, new, station = s.ctx.groupby(s.city).rank(pct=True) <= .5, s.s00 < .35 * s.s20, s.station < 800
    for g, i in {"all sites": s.n > 0, "mostly built after 2000": new, "built after 2000, station or centre": new & (station | (s.centre > 0)), "station, low-density surroundings": station & low,
                 "station and centre, low-density surroundings": station & low & (s.centre > 0), "densest tenth of surroundings": s.ctx.groupby(s.city).rank(pct=True) > .9}.items():
        out[g] = {"sites": int(i.sum())} | {k: {"total": float(s[k][i].sum() / s.obs[i].sum()), "middle": float((s[k] / s.obs)[i].median()), "typical error": float((s[k] / s.obs - 1).abs()[i].median())} for k in p}
        print(f"{g:46s}{int(i.sum()):6d} | " + " | ".join(f"{k}: total {v['total']:.2f} middle {v['middle']:.2f} error {v['typical error']:.2f}" for k, v in out[g].items() if k != "sites"), flush=True)
    return out


if __name__ == "__main__":
    part, *how = sys.argv[1:]
    res = globals()[part](*how)
    if res is not None:
        from config import OUT
        (OUT / f"causes_{'_'.join([part, *how])}.json").write_text(json.dumps(res, indent=1))
