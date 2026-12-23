"""Causes first: what do stations, distance to the centre and access really go with, and can they lead the model?

The tool judges a site against its surroundings. That hides causes that a site shares with its surroundings: a station serves both,
and both are equally far from the centre. This check separates the two.

part "ladder"    the full effect of a new station, access and distance to the centre when controls are added one group at a time
part "share"     how much of the density differences inside cities each group of causes explains (Shapley shares of R2)
part "stations"  train stations by how well connected they are, and what amenities do to the effect
part "accuracy"  a short list of causes predicts first; the surroundings only add what the causes miss there. "areas" or "cities" not seen
part "network"   does it help to weigh every train or metro station by how much of the rail network it reaches?
part "two_scales"  "areas" or "cities": what neighbours share (distance to the centre, access) is measured across the city, what differs
                 between neighbours (stations, streets, roads) between neighbours only; then the surroundings add what is still missing
part "position"  which measure of the position in the city explains density best
part "proposal"  "areas" or "cities": the two scales with stations by reach, the equation proposed in docs/causes_first.md
part "plans"     the same on sites that resemble masterplans: predicted over observed GFA

In "causes first" the density of the surroundings counts only for what their own causes do not explain (a spatial error model, or the
"location fundamentals" of quantitative urban models). A site that gets a station its surroundings never had is credited with all of it.

Run (after causes.py prepare for every city set): python3 checks/causes_first.py ladder | share | stations | network | accuracy areas | accuracy cities |
     two_scales areas | two_scales cities | position | proposal areas | proposal cities | plans
Output: data/out/causes_first_<part>.json. About a minute each.
"""
import json
import sys
import warnings
from itertools import combinations
from math import factorial
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
warnings.filterwarnings("ignore")
from causes import Causes

TRANSPORT, STREETS, ACCESS = ["train station", "metro station", "tram stop", "stops within 800 m"], ["junction density", "main road"], ["distance to centre", "jobs by car", "jobs by rail"]
SHORT = [*TRANSPORT, *STREETS, *ACCESS]
S, AMEN = "density of surroundings", ["amenities", "amenities, difference"]
import model_v20 as m

CACHE = m.OUT / "causes_first_table.pkl"                  # the prepared variables; delete it after new data (about a minute to build)
if CACHE.exists():
    c = Causes.__new__(Causes)
    c.__dict__.update(pd.read_pickle(CACHE), m=m)
else:
    c = Causes()
    pd.to_pickle({k: v for k, v in c.__dict__.items() if k not in ("m", "sites")}, CACHE)
b = m.b
c.sites = type("Sites", (), {"site": b.groupby(["city", "r8"]).ngroup().to_numpy()})
NEW = m.near(400) - m.near(5000)                          # a station at 400 m where the nearest was 5 km away


def slope(names, x=None, rows=slice(None)):
    return m.fit(c.x[0] if x is None else x, names, rows)


def se(names, key, x=None):
    """Standard error of one weight, clustered on ~36 km2 areas."""
    x = c.x[0] if x is None else x
    X, w = m.within(x[names]), slope(names, x).to_numpy()
    bread = np.linalg.pinv(X.T @ X)
    g = pd.DataFrame(X * (m.within(m.y) - X @ w)[:, None]).groupby(b.r6.to_numpy()).sum().to_numpy()
    return float(np.sqrt((bread @ (g.T @ g) @ bread)[names.index(key), names.index(key)]))


def ladder():
    """% more GFA for: a station at 400 m where there was none; twice the jobs by car; halfway to the centre (as a share of the city's radius)."""
    around = [f"{k}, around" for k in (*TRANSPORT, *STREETS)]
    steps = {"stations, stops, streets, roads": [*TRANSPORT, *STREETS],
             "+ distance to centre, jobs by car and rail": SHORT,
             "+ amenities on the site": SHORT + AMEN,
             "+ built over in 1975 around (no amenities)": SHORT + ["built over in 1975, around"],
             "+ same conditions around (no amenities)": SHORT + around,
             "+ density of surroundings (no amenities)": SHORT + around + [S],
             "+ density of surroundings + amenities": SHORT + around + [S] + AMEN}
    far = np.minimum(b.d_rail_m, b.d_metro_m) > 2500
    close = np.minimum(b.d_rail_m, b.d_metro_m) < 600
    jr = pd.Series(m.within(c.x[0]["jobs by rail"]))
    gain = float((jr[close].groupby(m.city[close]).mean() - jr[far].groupby(m.city[far]).mean()).dropna().mean())
    print(f"gain in jobs by rail near a station against far from one (log): {gain:.2f}")
    size = {"train station": NEW, "metro station": NEW, "tram stop": NEW, "stops within 800 m": np.log(9 / 5), "junction density": np.log(1.5),
            "jobs by car": np.log(2), "distance to centre": -.5, "jobs by rail": gain}
    out = {"gain in jobs by rail": gain}
    for name, names in steps.items():
        w = slope(names)
        out[name] = {k: {"effect_pct": 100 * np.expm1(w[k] * v), "low": 100 * np.expm1((w[k] - 1.96 * (e := se(names, k))) * v), "high": 100 * np.expm1((w[k] + 1.96 * e) * v)} for k, v in size.items() if k in names}
        p = c.x[0][names] - c.x[0][names].groupby(m.city).transform("mean")
        fit = 1 - np.var(m.within(m.y) - p.to_numpy() @ w.to_numpy()) / np.var(m.within(m.y))
        out[name]["R2, 9 ha"] = float(fit)
        print(f"{name:46s} R2 {fit:.2f} | " + " | ".join(f"{k} {v['effect_pct']:+.0f}% ({min(v['low'], v['high']):+.0f} to {max(v['low'], v['high']):+.0f})" for k, v in out[name].items() if isinstance(v, dict)), flush=True)
    tool = m.terms(0)
    w = m.fit(tool, m.MASTERPLAN)
    out["the tool, masterplan"] = {k: {"station shared with surroundings": 100 * np.expm1(w[k] * m.station), "new to the area": 100 * np.expm1(w[k] * NEW)} for k in TRANSPORT[:3]}
    print("the tool, masterplan", out["the tool, masterplan"])
    return out


def share():
    """Shapley shares of the R2 inside cities, 9 ha hexagons and ~70 ha sites, average over cities."""
    groups = {"distance to centre": ["distance to centre"], "jobs by car and rail": ["jobs by car", "jobs by rail"], "stations and stops": TRANSPORT, "junction density": ["junction density"], "main road": ["main road"]}
    y, out = pd.Series(m.within(m.y)), {}
    X = c.x[0][SHORT] - c.x[0][SHORT].groupby(m.city).transform("mean")
    def explained(names, rows):
        if not names:
            return 0.
        A = X.loc[rows, names].to_numpy()
        return 1 - np.var(y[rows] - A @ np.linalg.lstsq(A, y[rows], rcond=None)[0]) / np.var(y[rows])
    per = {}
    for k in np.unique(m.city):
        rows, n, g = m.city == k, len(groups), list(groups)
        v = {q: explained([z for a in q for z in groups[a]], rows) for r in range(n + 1) for q in combinations(g, r)}
        per[k] = {a: sum(factorial(len(q)) * factorial(n - len(q) - 1) / factorial(n) * (v[tuple(z for z in g if z in q or z == a)] - v[q]) for q in v if a not in q) for a in g} | {"all": v[tuple(g)], "distance to centre alone": v[("distance to centre",)]}
    t = pd.DataFrame(per).T
    out = {"average": {k: m.over_cities(t[k]) for k in t}, "by city": t.round(3).to_dict("index")}
    print(t.round(2).to_string(), "\n", {k: round(v, 3) for k, v in out["average"].items()})
    return out


def stations():
    """Train stations by connection: end or halt (at most 2 directions) or junction (3 or more), few or many jobs within reach."""
    job = pd.concat([pd.read_parquet(f / "job_access_r9.parquet") for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9").reindex(b.r9).station_jobs.to_numpy()
    d = pd.concat([pd.read_parquet(f / "station_network_r9.parquet") for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9").reindex(b.r9).directions_800.to_numpy()
    q = pd.Series(job).where(b.d_rail_m < 1500).groupby(m.city).rank(pct=True)
    x = c.x[0].copy()
    t = x["train station"]
    metro_too = b.d_metro_m < 800
    out = {}
    kinds = {"few jobs within reach (lowest third)": (q <= 1 / 3), "middle third": (q > 1 / 3) & (q <= 2 / 3), "many jobs within reach (highest third)": q > 2 / 3, "over 1.5 km away": q.isna()}
    parts = {k: t * v for k, v in kinds.items()}
    around = [f"{k}, around" for k in (*TRANSPORT, *STREETS)]
    for name, rest in {"causes only": [k for k in SHORT if k not in ("train station", "jobs by rail")], "causes + amenities": [k for k in SHORT if k not in ("train station", "jobs by rail")] + AMEN,
                       "with density of surroundings": [k for k in SHORT if k not in ("train station", "jobs by rail")] + around + [S]}.items():
        z = x.assign(**parts)
        w = slope(rest + list(parts), z)
        out[name] = {k: 100 * float(np.expm1(w[k] * NEW)) for k in parts if k != "over 1.5 km away"}
        print(name, {k: round(v, 1) for k, v in out[name].items()}, flush=True)
    # density by distance to the nearest train station, all else equal
    bands = [0, 300, 600, 900, 1200, 1600, 2500]
    z = x.assign(**{f"train {lo}-{hi} m": ((b.d_rail_m >= lo) & (b.d_rail_m < hi)).astype(float) for lo, hi in zip(bands, bands[1:])}, **{f"metro {lo}-{hi} m": ((b.d_metro_m >= lo) & (b.d_metro_m < hi)).astype(float) for lo, hi in zip(bands, bands[1:])})
    rings = [k for k in z if k.startswith(("train ", "metro ")) and k.endswith(" m")]
    base = [k for k in SHORT if k not in ("train station", "metro station", "jobs by rail")]
    for name, extra in {"rings, causes only": [], "rings, + amenities": AMEN}.items():
        w = slope(base + extra + rings, z)
        out[name] = {k: 100 * float(np.expm1(w[k])) for k in rings}
        print(name, {k: round(v) for k, v in out[name].items()}, flush=True)
    r = pd.DataFrame({k: m.within(x[k]) for k in [*SHORT, "amenities"]}).corr().amenities.drop("amenities")
    out["correlation with amenities, inside cities"] = r.round(2).to_dict()
    print(out["correlation with amenities, inside cities"])
    by = {}
    for k in np.unique(m.city):
        i = m.city == k
        names = [n for n in SHORT if n != "jobs by rail" and m.within(c.x[0][n], i).std() > 1e-6]
        w = m.fit(c.x[0], names, i)
        by[k] = {n: 100 * float(np.expm1(w[n] * NEW)) for n in TRANSPORT[:3] if n in names}
    out["by city, causes only"] = by
    print(pd.DataFrame(by).T.round(0).to_string())
    return out


def rail_reach():
    """Best station for every hexagon: closeness x log(1 + stations within 30 minutes of it by rail). A lone long-distance station
    counts for little, a station in a dense network for a lot. Train and metro together; also the plain closeness of the same stations."""
    from scipy.spatial import cKDTree
    reach, plain = np.zeros(len(b)), np.zeros(len(b))
    for k, folder in m.FOLDERS.items():
        st = pd.read_parquet(folder / "stations_network.parquet")
        st = st[st.open]
        i = np.flatnonzero(b.city.map(m.SET_OF) == k)
        d, j = cKDTree(st[["x", "y"]]).query(b.loc[i, ["x", "y"]], k=min(8, len(st)))
        z = m.near(1.3 * d)
        reach[i], plain[i] = (z * np.log1p(st.reach.to_numpy()[j])).max(axis=1), z.max(axis=1)
    return reach, plain


def add_reach():
    from job_access import add
    reach, plain = rail_reach()
    near = {v: [a.indices[a.indptr[i]:a.indptr[i + 1]] for i in range(a.shape[0])] for v, a in c.near.items()}
    for name, v in {"rail, by reach": reach, "rail, any station": plain}.items():
        for view, a in c.near.items():
            c.x[view][name] = v
            c.x[view][f"{name}, around"] = np.where(np.diff(a.indptr) > 0, a @ v, v)


def same_direction(names, key):
    w, alone = slope(names)[key], []
    for k in np.unique(m.city):
        i = m.city == k
        if m.within(c.x[0][key], i).std() > 1e-6:
            has = [n for n in names if m.within(c.x[0][n], i).std() > 1e-6]
            alone.append(np.sign(m.fit(c.x[0], has, i)[key]) == np.sign(w))
    return f"{sum(alone)}/{len(alone)}"


def network():
    add_reach()
    rest, out = [k for k in SHORT if k not in ("train station", "metro station", "jobs by rail")], {}
    sets = {"train and metro stations": ["train station", "metro station"], "any station": ["rail, any station"], "stations by reach": ["rail, by reach"],
            "train, metro and reach": ["train station", "metro station", "rail, by reach"]}
    f = m.area_folds()
    for name, rail in sets.items():
        local = [k for k in rest if k not in ACCESS] + rail
        near_too = rest + rail + [f"{k}, around" for k in local] + [S]
        w, v = slope(rest + rail), slope(near_too)
        r = c.score(c.causes_first(rest + rail, f))
        out[name] = {"causes only": {k: float(w[k]) for k in rail}, "with surroundings": {k: float(v[k]) for k in rail}, "same direction": {k: same_direction(near_too, k) for k in rail},
                     "R2 of causes, 9 ha": float(1 - np.var(m.within(m.y) - m.within(c.x[0][rest + rail]) @ w.to_numpy()) / np.var(m.within(m.y))), "causes first, 70 ha": over(r)}
        print(name, json.dumps(out[name], default=float), flush=True)
    for reach in (2, 10, 40, 150):
        w = out["stations by reach"]
        print(f"a station at 400 m that reaches {reach} others in 30 minutes: causes only {100 * np.expm1(w['causes only']['rail, by reach'] * m.near(400) * np.log1p(reach)):+.0f}%, with surroundings {100 * np.expm1(w['with surroundings']['rail, by reach'] * m.near(400) * np.log1p(reach)):+.0f}%")
    return out


def over(r):
    """Averages with the four Dutch cities counted as one, as everywhere else."""
    return {"typical error": m.over_cities(r["error by city"]), "r2": m.over_cities(r["by city"])}


def two_scale_weights(local, broad, extra, rows):
    """local: from differences between neighbours (their conditions and density held constant). broad: from what is left, across the city."""
    x = c.x[0]
    first = m.fit(x, [*local, *extra, *(f"{k}, around" for k in local), S], rows)[[*local, *extra]]
    left = m.y - x[[*local, *extra]].to_numpy() @ first.to_numpy()
    second = pd.Series(np.linalg.lstsq(m.within(x[broad], rows), m.within(left, rows), rcond=None)[0], broad) if broad else pd.Series(dtype=float)
    return pd.concat([first, second])


def two_scale(local, broad, extra, folds):
    names, p = [*local, *extra, *broad], np.zeros(len(b))
    X, share = c.minus_city(names), []
    for k in np.unique(folds):
        i = folds == k
        w = two_scale_weights(local, broad, extra, ~i).to_numpy()
        missed = m.within(m.y - X[0] @ w)
        around = {v: a @ missed for v, a in c.near.items()}
        q = around[0][~i] @ missed[~i] / (around[0][~i] @ around[0][~i])
        p[i] = X[8][i] @ w + q * around[8][i]
        share.append(q)
    return p, float(np.mean(share))


LOCAL, BROADS = [*TRANSPORT, *STREETS], {"distance to centre + jobs by car": ["distance to centre", "jobs by car"], "distance to centre": ["distance to centre"], "jobs by car": ["jobs by car"], "none": []}


def two_scales(how):
    f, out = m.area_folds() if how == "areas" else m.city, {}
    size = {**{k: NEW for k in TRANSPORT[:3]}, "stops within 800 m": np.log(9 / 5), "junction density": np.log(1.5), "main road": m.near(100, m.ROAD_REACH) - m.near(500, m.ROAD_REACH), "jobs by car": np.log(2), "distance to centre": -.5, "centre": 1, "amenities": np.log(2)}
    for name, broad in BROADS.items() if how == "areas" else list(BROADS.items())[:1]:
        for more, extra in {"": [], " + centre": ["centre"], " + amenities": AMEN}.items():
            p, q = two_scale(LOCAL, broad, extra, f)
            w = two_scale_weights(LOCAL, broad, extra, np.ones(len(b), bool))
            out[name + more] = over(c.score(p)) | {"weight of what the surroundings add": q, "effects": {k: float(100 * np.expm1(w[k] * v)) for k, v in size.items() if k in w}}
            print(f"{how}: {name + more:44s} {out[name + more]['typical error']:.3f} R2 {out[name + more]['r2']:.3f} | weight of the rest {q:.2f} |", {k: round(v, 1) for k, v in out[name + more]["effects"].items()}, flush=True)
    return out


def position():
    """Position in the city: which measure explains density best, alone and next to the site's own causes, and in how many cities?"""
    c.x[0]["distance to centre, log"] = np.log(b.d_centre_km.to_numpy() + 1)
    y, out = m.within(m.y), {}
    for name, broad in {"distance to centre, share of radius": ["distance to centre"], "distance to centre, log km": ["distance to centre, log"], "jobs by car": ["jobs by car"], "jobs by rail": ["jobs by rail"],
                        "distance and jobs by car": ["distance to centre", "jobs by car"]}.items():
        fit = lambda names: float(1 - np.var(y - m.within(c.x[0][names]) @ slope(names).to_numpy()) / np.var(y))
        out[name] = {"R2 alone": fit(broad), "R2 with stations, streets, roads": fit(LOCAL + broad), "R2 without position": fit(LOCAL), "same direction": {k: same_direction(LOCAL + broad, k) for k in broad}}
        print(name, out[name], flush=True)
    return out


def proposal(how):
    """The proposed equation: rail stations by reach, tram, stops, junctions, main road, position in the city, is it a centre; then the surroundings."""
    add_reach()
    f, out = m.area_folds() if how == "areas" else m.city, {}
    for v in c.x:
        c.x[v]["distance to centre, log"] = np.log(b.d_centre_km.to_numpy() + 1)
    local = ["rail, by reach", "tram stop", "stops within 800 m", *STREETS]
    for name, (loc, broad, extra) in {"by reach + jobs by car + centre": (local, ["jobs by car"], ["centre"]), "by reach + distance to centre + centre": (local, ["distance to centre"], ["centre"]),
                                      "by reach + log distance to centre + centre": (local, ["distance to centre, log"], ["centre"]),
                                      "by reach + jobs by car": (local, ["jobs by car"], []), "by reach + jobs by car + amenities": (local, ["jobs by car"], AMEN)}.items():
        p, q = two_scale(loc, broad, extra, f)
        w = two_scale_weights(loc, broad, extra, np.ones(len(b), bool))
        size = {f"station reaching {k} others": ("rail, by reach", m.near(400) * np.log1p(k)) for k in (2, 10, 40, 150)} | {"tram stop": ("tram stop", NEW), "8 stops, not 4": ("stops within 800 m", np.log(9 / 5)), "50% more junctions": ("junction density", np.log(1.5)),
                "main road at 100 m": ("main road", m.near(100, m.ROAD_REACH) - m.near(500, m.ROAD_REACH)), "10% more jobs by car": ("jobs by car", np.log(1.1)), "halfway to the centre": ("distance to centre", -.5), "5 km from the centre, not 10": ("distance to centre, log", np.log(6 / 11)), "centre": ("centre", 1), "twice the amenities": ("amenities", np.log(2))}
        out[name] = over(c.score(p)) | {"weight of the rest": q, "effects": {k: float(100 * np.expm1(w[v] * z)) for k, (v, z) in size.items() if v in w}, "same direction": {k: same_direction([*loc, *extra, *(f"{z}, around" for z in loc), S], k) for k in loc} if how == "areas" else {}}
        print(f"{how}: {name:42s} {out[name]['typical error']:.3f} R2 {out[name]['r2']:.3f} | rest {q:.2f} |", {k: round(v, 1) for k, v in out[name]["effects"].items()}, out[name]["same direction"], flush=True)
    return out


def versions(f):
    tool = {v: m.terms(v) for v in (0, 8)}
    lean = [k for k in SHORT if k != "jobs by rail"]
    return {"causes only": lambda: c.held_out(SHORT, f), "causes first, then the surroundings": lambda: c.causes_first(SHORT, f),
            "causes first, + centre": lambda: c.causes_first(SHORT + ["centre"], f), "causes first, no jobs by rail, + centre": lambda: c.causes_first(lean + ["centre"], f),
            "causes first, + amenities": lambda: c.causes_first(SHORT + AMEN, f), "tool, masterplan": lambda: m.held_out(tool, m.MASTERPLAN, 8, f),
            "tool, no centre, no amenities": lambda: m.held_out(tool, [S, *m.SITE], 8, f), "tool, map": lambda: m.held_out(tool, m.MAP, 8, f), "surroundings only": lambda: c.held_out([S], f)}


def accuracy(how):
    f, out = m.area_folds() if how == "areas" else m.city, {}
    for name, predict in versions(f).items():
        if how == "cities" and name in ("causes first, no jobs by rail, + centre", "causes first, then the surroundings", "surroundings only", "tool, no centre, no amenities"):
            continue
        r = over(c.score(predict()))
        out[name] = r
        print(f"{how}: {name:44s} {r['typical error']:.3f} R2 {r['r2']:.3f}", flush=True)
    return out


def plans():
    f, out = m.area_folds(), {}
    p = {k: v() for k, v in versions(f).items() if k in ("causes only", "causes first, + centre", "tool, masterplan", "surroundings only")}
    for name, extra in {"two scales": [], "two scales, + centre": ["centre"]}.items():
        p[name] = two_scale(LOCAL, BROADS["distance to centre + jobs by car"], extra, f)[0]
    t = pd.DataFrame({"city": m.city, "obs": b.gfa, "area": m.area, "s00": c.c.built_2000, "s20": c.c.built_2020, "ctx": c.x[8][S], "station": np.minimum(b.d_rail_m, b.d_metro_m), "train": b.d_rail_m, "centre": c.x[8].centre} | {k: np.exp(v) * m.area for k, v in p.items()})
    for k in p:
        t[k] *= t.groupby("city").obs.transform("sum") / t.groupby("city")[k].transform("sum")
    s = t.groupby(c.sites.site).agg({"city": "first", "obs": "sum", "area": "sum", "s00": "sum", "s20": "sum", "ctx": "mean", "station": "min", "train": "min", "centre": "max"} | {k: "sum" for k in p}).assign(n=t.groupby(c.sites.site).size())
    s = s[s.n >= 5]
    s["density"] = s.obs / s.area
    low, new, near = s.ctx.groupby(s.city).rank(pct=True) <= .5, s.s00 < .35 * s.s20, s.station < 800
    for g, i in {"all sites": s.n > 0, "station": near, "train station": s.train < 800, "built after 2000": new, "built after 2000, station or centre": new & (near | (s.centre > 0)), "station, low-density surroundings": near & low,
                 "station and centre, low-density surroundings": near & low & (s.centre > 0), "densest tenth of sites": s.density.groupby(s.city).rank(pct=True) > .9}.items():
        out[g] = {"sites": int(i.sum())} | {k: {"total": float(s[k][i].sum() / s.obs[i].sum()), "typical error": float((s[k] / s.obs - 1).abs()[i].median())} for k in p}
        print(f"{g:46s}{int(i.sum()):6d} | " + " | ".join(f"{k}: {v['total']:.2f} / {v['typical error']:.2f}" for k, v in out[g].items() if k != "sites"), flush=True)
    return out


if __name__ == "__main__":
    part, *how = sys.argv[1:]
    res = globals()[part](*how)
    (m.OUT / f"causes_first_{'_'.join([part, *how])}.json").write_text(json.dumps(res, indent=1, default=float))
