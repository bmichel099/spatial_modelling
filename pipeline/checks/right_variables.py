"""Do we have the right variables? Every plausible cause of density that can be measured worldwide, tested in the causes-first equation.

part "prepare"  for one city set: what can be reached from every ~10 ha hexagon. Car times on Overture roads as in s06_car_access.py;
                everything closer than 2.5 km is left out, so that a place's own density never counts towards its access.
                  jobs_30, people_30     jobs (GHSL non-residential volume) and residents (GHS-POP) within 30 minutes by car; _15 within 15 minutes
                  jobs_car, people_car   the same, every zone counting exp(-0.07 x minutes)
                  land_car               built-up zones reached, each counting the same: centrality in the road network, whatever is built there
                  t_main                 minutes by car to the main centre
                  jobs_ring, people_ring jobs and residents 2.5 to 5 km away in a straight line
                  d_motorway_km          distance to the nearest motorway or trunk road
                Output: data/out_<set>/right_variables_r9.parquet      1 to 5 minutes per city set
part "position"      which measure of the position in the city explains density best, alone and next to distance to the main centre
part "one_by_one"    every other candidate added to the proposed equation: direction, overlap, accuracy
part "stations"      ways to measure a station: any station, stations reached, jobs reached, residents reached
part "combinations"  every possible combination of the citywide candidates, and of the local ones: in what share of them does a variable keep its
                direction and stay significant (Sala-i-Martin 1997, https://scispace.com/papers/i-just-ran-two-million-regressions-377d31zby1)
part "secondary"     does density fall with distance to a secondary centre, or are only the centres themselves dense?
part "equations"     whole equations side by side, with what they say about the levers of a plan
part "search"        start from nothing and add, each time, the candidate that improves the prediction of unseen areas most
Accuracy: empty ~70 ha sites. "causes" = what the causes alone predict; "all" = with what the surroundings show beyond their own causes.

Run: CITYSET=rom python3 checks/right_variables.py prepare; python3 checks/right_variables.py position | one_by_one | stations | combinations | secondary | equations | search
Output: data/out/right_variables_<part>.json. About a minute each.
"""
import json
import sys
import warnings
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
warnings.filterwarnings("ignore")


def prepare():
    import geopandas as gpd
    import shapely
    from scipy.spatial import cKDTree
    import s06_car_access as car
    from config import CITIES, GHSL, OUT, RAW
    lon0, lat0, lon1, lat1 = car.REGION_BBOX
    box = {"type": "Polygon", "coordinates": [[(lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0)]]}
    z = car.with_xy(sorted(h3.geo_to_cells(box, 7)), "z")
    z["jobs"] = z.z.map(car.ghsl_per_zone(car.GHSL_VNRES_2020)).fillna(0)
    z["people"] = z.z.map(car.ghsl_per_zone(f"{GHSL}/ghs-pop/r2023a/54009/100m/2020/GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0.tif")).fillna(0)
    z = z[(z.jobs > 0) | (z.people > 0)]
    if (RAW / "country.parquet").exists():
        own = gpd.read_parquet(RAW / "country.parquet").union_all().buffer(0.005)
        z = z[shapely.contains_xy(own, z.lon, z.lat)]
    grid = pd.read_parquet(OUT / "grid.parquet")
    grid["r9"] = [h3.cell_to_parent(c, 9) for c in grid.h3]
    o = car.with_xy(grid.r9.unique(), "r9")
    main = pd.DataFrame([{"city": k, "lon": c["centre"][0], "lat": c["centre"][1]} for k, c in CITIES.items()])
    main["x"], main["y"] = car.to_local.transform(main.lon.to_numpy(), main.lat.to_numpy())
    to = pd.concat([z, main], ignore_index=True)
    t = car.car_times(o, to)
    here, there = o[["x", "y"]].to_numpy(), to[["x", "y"]].to_numpy()
    km = np.hypot(here[:, [0]] - there[:, 0], here[:, [1]] - there[:, 1]) / 1000
    n = len(z)
    far, w = km[:, :n] >= car.NEAR_KM, np.exp(-car.DECAY * t[:, :n]) * (km[:, :n] >= car.NEAR_KM)
    out = pd.DataFrame({"r9": o.r9, "land_car": w @ ((z.jobs > 0) & (z.people > 100)).to_numpy(float)})      # built-up zones
    for k in ("jobs", "people"):
        v = z[k].to_numpy()
        out[f"{k}_car"], out[f"{k}_15"], out[f"{k}_30"], out[f"{k}_ring"] = w @ v, (far & (t[:, :n] <= 15)) @ v, (far & (t[:, :n] <= 30)) @ v, (far & (km[:, :n] < 5)) @ v
    city = grid.groupby("r9").city.first().reindex(o.r9).map({k: i for i, k in enumerate(main.city)}).to_numpy()
    out["t_main"] = t[np.arange(len(o)), n + city]
    roads = gpd.read_parquet(RAW / "overture_roads.parquet")
    fast = roads.geometry[roads["class"].isin(["motorway", "trunk"])]
    pts = shapely.get_coordinates(shapely.segmentize(fast.to_numpy(), 100)) if len(fast) else np.array([[1e9, 1e9]])
    out["d_motorway_km"] = np.minimum(cKDTree(pts).query(here)[0] / 1000, 20)
    out.to_parquet(OUT / "right_variables_r9.parquet", index=False)
    old = pd.read_parquet(OUT / "access_hex.parquet", columns=["h3", "cma_car"]).assign(r9=grid.r9.to_numpy()).groupby("r9").cma_car.first().reindex(o.r9)
    print(OUT.name, len(out), "zones", n, "| same as the model's jobs by car:", round(np.corrcoef(old, out.jobs_car)[0, 1], 4), "| missing", int((~np.isfinite(out.t_main)).sum()),
          "| people 30 min (m)", (out.people_30.quantile([.1, .5, .9]) / 1e6).round(2).tolist(), flush=True)


# ---------------------------------------------------------------- the candidates

BASE_LOCAL, BASE_BROAD, CENTRE = ["rail, by reach", "tram stop", "stops within 800 m", "junction density", "main road"], ["distance to main centre"], ["centre"]
S = "density of surroundings"
KM_DECAY = .14                                       # per km: 0.07 per minute at 30 km/h


def centre_distances(m, centres):
    """km to the nearest secondary centre and what all centres and workplaces beyond 2.5 km offer. Secondary: centre sites that do not
    touch the main centre. "other": not counting the centre a hexagon is part of."""
    from config import SETS
    b, points = m.b, {k: c["centre"] for v in SETS.values() for k, c in v["cities"].items()}
    out = pd.DataFrame(index=b.index, columns=["secondary", "secondary, other", "largest five", "centres reached", "workplaces reached"], dtype=float)
    count = {}
    for k, g in centres.groupby("city"):
        lat0 = points[k][1]
        flat = lambda la, lo: np.c_[np.asarray(la) * 111.32, np.asarray(lo) * 111.32 * np.cos(np.radians(lat0))]
        i = np.flatnonzero(b.city == k)
        here, own = flat(*np.array([h3.cell_to_latlng(x) for x in b.r9.iloc[i]]).T), b.r8.iloc[i].to_numpy()
        sites = flat(*np.array([h3.cell_to_latlng(x) for x in g.r8]).T)
        is_centre, cluster, n = dict(zip(g.r8, g.centre)), {}, 0
        for x in g.r8[g.centre]:                       # centre sites that touch belong together
            if x not in cluster:
                n, todo = n + 1, [x]
                while todo:
                    q = todo.pop()
                    if q not in cluster and is_centre.get(q, False):
                        cluster[q] = n
                        todo += h3.grid_ring(q, 1)
        label = np.array([cluster.get(x, 0) for x in g.r8])
        to_main = np.hypot(*(sites - flat([lat0], [points[k][0]])).T)
        main = label[np.where(label > 0, to_main, np.inf).argmin()]
        size = pd.Series((g.activity * g.n).to_numpy()).groupby(label).sum().drop([0, main], errors="ignore")
        d = np.hypot(here[:, [0]] - sites[:, 0], here[:, [1]] - sites[:, 1])
        second = (label > 0) & (label != main)
        mine = np.array([cluster.get(x, -1) for x in own])
        far = d >= 2.5
        out.iloc[i, 0] = np.where(second, d, np.inf).min(axis=1)
        out.iloc[i, 1] = np.where(second & (label != mine[:, None]), d, np.inf).min(axis=1)
        out.iloc[i, 2] = np.where(np.isin(label, size.nlargest(5).index), d, np.inf).min(axis=1)
        out.iloc[i, 3] = (far * np.exp(-KM_DECAY * d)) @ (g.activity * g.n * (label > 0)).to_numpy()
        out.iloc[i, 4] = (far * np.exp(-KM_DECAY * d)) @ (g.workplaces * g.n).to_numpy()
        count[k] = len(size)
    return out.replace(np.inf, np.nan), count


class Race:
    """All candidates in two views (0 fitting, 8 empty site), and every regression from sums of squares per area, so that thousands take seconds."""

    def __init__(self):
        import causes_first as cf
        self.cf, self.m = cf, cf.m
        m, c, b = cf.m, cf.c, cf.b
        cf.add_reach()
        read = lambda name: pd.concat([pd.read_parquet(f / name) for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9").reindex(b.r9).reset_index(drop=True)
        new, jobs = read("right_variables_r9.parquet"), read("job_access_r9.parquet")
        centres, self.secondary = centre_distances(m, pd.read_parquet(m.OUT / "centres.parquet"))
        share = lambda v: np.log(v / m.city_mean(v) + .05)
        lone = m.near(np.minimum(b.d_rail_m, b.d_metro_m))
        broad = {"distance to main centre": np.log1p(b.d_centre_km), "minutes to main centre by car": np.log(new.t_main.replace(np.inf, np.nan)),
                 "distance to secondary centre": np.log1p(centres["secondary"]), "distance to another secondary centre": np.log1p(centres["secondary, other"]),
                 "distance to the five largest secondary centres": np.log1p(centres["largest five"]), "all centres reached, by size": share(centres["centres reached"]),
                 "workplaces reached": share(centres["workplaces reached"]),
                 "jobs by car": share(new.jobs_car), "jobs within 15 min by car": share(new.jobs_15), "jobs within 30 min by car": share(new.jobs_30), "jobs 2.5 to 5 km away": share(new.jobs_ring),
                 "residents by car": share(new.people_car), "residents within 15 min by car": share(new.people_15), "residents within 30 min by car": share(new.people_30), "residents 2.5 to 5 km away": share(new.people_ring),
                 "jobs by rail": share(jobs.rail_jobs), "residents by rail": share(jobs.rail_people), "centrality in the road network": share(new.land_car),
                 "distance to motorway": np.log1p(new.d_motorway_km)}
        local = {"rail, by jobs reached": lone * np.log1p(jobs.station_jobs.fillna(0) / 1e6)}
        self.broad = [*broad, "distance to water", "distance to park", "slope", "elevation", "land lost to water and parks, 2 km", "built over in 1975, around"]
        x = {v: c.x[v].drop(columns=["distance to centre", "jobs by car", "jobs by rail", "people by rail", "distance to centre, log"], errors="ignore").copy() for v in (0, 8)}
        for v in x:
            for k, z in broad.items():
                x[v][k] = np.asarray(pd.Series(np.asarray(z, float)).fillna(pd.Series(m.city_mean(pd.Series(np.asarray(z, float))))).fillna(0))
            a = c.near[v]
            for k, z in local.items():
                z = np.nan_to_num(np.asarray(z, float))
                x[v][k], x[v][f"{k}, around"] = z, np.where(np.diff(a.indptr) > 0, a @ z, z)
        self.names = list(x[0])
        self.at = {k: i for i, k in enumerate(self.names)}
        level = x[0].groupby(m.city).transform("mean").to_numpy()
        self.x = {v: x[v].to_numpy() - level for v in x}
        self.y, self.near = m.y.to_numpy() - m.city_mean(m.y), c.near
        self.sums()
        r8 = c.sites.site
        self.site, n = r8, np.bincount(r8)
        self.obs, self.size = np.bincount(r8, b.gfa), np.bincount(r8, m.area)
        s = pd.DataFrame({"r8": r8, "city": m.city, "r6": b.r6}).groupby("r8").first()
        self.site_city, self.site_block, self.enough = s.city.to_numpy(), s.r6.to_numpy(), n >= 5

    def sums(self):
        """Sums of squares of the columns in self.x: per fold, area and city. Run again after changing the columns."""
        m, b = self.m, self.m.b
        z = np.column_stack([self.x[0], self.y])
        self.folds = {"areas": m.area_folds(), "cities": pd.factorize(m.city)[0]}
        self.city = self.folds["cities"]
        self.gram = {}                                    # way of testing -> fold -> sums of squares of the other folds, city averages removed
        for how, f in self.folds.items():
            part = {(q, k): (len(i), z[i].sum(axis=0), z[i].T @ z[i]) for (q, k), i in pd.Series(range(len(z))).groupby([self.city, f]).indices.items()}
            for k in np.unique(f):
                total = 0
                for q in np.unique(self.city):
                    p = [v for (a, e), v in part.items() if a == q and e != k]
                    if p:
                        n, s, zz = (sum(v[j] for v in p) for j in range(3))
                        total = total + zz - np.outer(s, s) / n
                self.gram[how, k] = total
        self.blocks = np.stack([z[i].T @ z[i] for i in pd.Series(range(len(z))).groupby(b.r6.to_numpy()).indices.values()])      # for standard errors
        self.full = self.blocks.sum(axis=0)
        self.by_city = {k: z[m.city == k].T @ z[m.city == k] for k in np.unique(m.city)}

    def solve(self, g, names, target):
        i = [self.at[k] for k in names]
        return np.linalg.lstsq(g[np.ix_(i, i)], target[i], rcond=None)[0]

    def weights(self, g, local, broad, extra):
        """Local causes between neighbours, then the citywide ones on what is left (causes_first.two_scale_weights)."""
        full = [*local, *extra, *(f"{k}, around" for k in local if f"{k}, around" in self.at), S]
        w = pd.Series(self.solve(g, full, g[:, -1]), full)[[*local, *extra]]
        if broad:
            left = g[:, -1] - g[:, [self.at[k] for k in w.index]] @ w.to_numpy()
            w = pd.concat([w, pd.Series(self.solve(g, broad, left), broad)])
        return w

    def predict(self, local, broad, extra, how):
        f, only, both = self.folds[how], np.zeros(len(self.y)), np.zeros(len(self.y))
        for k in np.unique(f):
            i, w = f == k, self.weights(self.gram[how, k], local, broad, extra)
            j = [self.at[q] for q in w.index]
            missed = self.y - self.x[0][:, j] @ w.to_numpy()
            a0, a8 = self.near[0] @ missed, self.near[8] @ missed
            q = a0[~i] @ missed[~i] / (a0[~i] @ a0[~i])
            only[i] = self.x[8][i][:, j] @ w.to_numpy()
            both[i] = only[i] + q * a8[i]
        return only, both

    def causes_only(self, local, broad, extra, how):
        f, only = self.folds[how], np.zeros(len(self.y))
        for k in np.unique(f):
            w = self.weights(self.gram[how, k], local, broad, extra)
            only[f == k] = self.x[8][np.ix_(f == k, [self.at[q] for q in w.index])] @ w.to_numpy()
        return only

    def score(self, p):
        """Typical error, R2 (Dutch cities as one) and the squared error of every site."""
        pred = np.bincount(self.site, np.exp(p) * self.m.area)
        c, scale = pd.Series(self.site_city), pd.Series(self.obs).groupby(self.site_city).sum() / pd.Series(pred).groupby(self.site_city).sum()
        pred = pred * c.map(scale).to_numpy()
        s = pd.DataFrame({"city": self.site_city, "e": np.log(pred / self.obs), "o": np.log(self.obs / self.size), "a": np.abs(pred / self.obs - 1)})[self.enough]
        by = s.groupby("city")
        r2 = 1 - (s.e ** 2).groupby(s.city).sum() / ((s.o - by.o.transform("mean")) ** 2).groupby(s.city).sum()
        return {"error": self.m.over_cities(by.a.median()), "r2": self.m.over_cities(r2)}, s.e ** 2 / by.e.transform("size")

    def better(self, new, old):
        """t value of the drop in squared error against another version, clustered on ~36 km2 areas; above 2 = clearly better."""
        d = (old - new).groupby(self.site_block[self.enough]).sum()
        return float(d.sum() / np.sqrt((d ** 2).sum()))

    def test(self, local, broad, extra, old=None):
        out, loss = {}, {}
        for how in ("areas", "cities"):
            for name, p in zip(("causes", "all"), self.predict(local, broad, extra, how)):
                r, loss[name, how] = self.score(p)
                out[f"{name}, {how}"] = r | ({"t": self.better(loss[name, how], old[name, how])} if old else {})
        return out, loss

    def effect(self, local, broad, extra, key):
        """Weight, standard error clustered on areas, effect between a low and a high place of a city (25th and 75th percentile), cities with the same direction, overlap (VIF)."""
        w = self.weights(self.full, local, broad, extra)
        use = [*local, *extra, *(f"{k}, around" for k in local if f"{k}, around" in self.at), S] if key in [*local, *extra] else broad
        base = [] if key in [*local, *extra] else [*local, *extra]
        i, j = [self.at[k] for k in use], [self.at[k] for k in base]
        beta = self.solve(self.full, use, self.full[:, -1] - (self.full[:, j] @ w[base].to_numpy() if j else 0))
        g = self.blocks
        score = g[:, i, -1] - (g[:, i][:, :, j] @ w[base].to_numpy() if j else 0) - g[:, i][:, :, i] @ beta
        bread = np.linalg.pinv(self.full[np.ix_(i, i)])
        se = np.sqrt(np.diag(bread @ (score.T @ score) @ bread))[use.index(key)]
        v = pd.Series(self.x[0][:, self.at[key]])
        step = self.m.over_cities((v.groupby(self.m.city).quantile(.75) - v.groupby(self.m.city).quantile(.25)))
        same = [np.sign(self.weights(z, *([[q for q in part if z[self.at[q], self.at[q]] > 1e-6 * len(self.y) ** .5] for part in (local, broad, extra)]))[key]) == np.sign(w[key])
                for z in self.by_city.values() if z[self.at[key], self.at[key]] > 1]
        r = self.full[np.ix_(i, i)] / np.sqrt(np.outer(np.diag(self.full)[i], np.diag(self.full)[i]))
        return {"weight": float(w[key]), "t": float(w[key] / se), "low to high, %": float(100 * np.expm1(w[key] * step)), "same direction": f"{sum(same)}/{len(same)}",
                "vif": float(np.diag(np.linalg.pinv(r))[use.index(key)])}

    def overlap(self, a, b):
        """Correlation inside cities, average over cities."""
        i, j = self.at[a], self.at[b]
        return self.m.over_cities({k: z[i, j] / np.sqrt(z[i, i] * z[j, j]) for k, z in self.by_city.items() if z[i, i] > 1e-6 and z[j, j] > 1e-6})


def show(name, r):
    t = lambda v: f" ({v['t']:+.1f})" if "t" in v else ""
    print(f"{name:52s}" + " | ".join(f"{k}: {v['error']:.3f} R2 {v['r2']:.3f}{t(v)}" for k, v in r.items()), flush=True)


def race():
    """Prepared once (about a minute), then read from data/out/right_variables_table.pkl; delete it after new data."""
    import model_v20 as m
    f = m.OUT / "right_variables_table.pkl"
    if not f.exists():
        r = Race()
        pd.to_pickle({k: v for k, v in r.__dict__.items() if k not in ("cf", "m")}, f)
        return r
    r = Race.__new__(Race)
    r.__dict__.update(pd.read_pickle(f), m=m)
    return r


def describe(r, local, broad, extra, key):
    e = r.effect(local, broad, extra, key) | {"overlap with surroundings": r.overlap(key, S), "overlap with distance to main centre": r.overlap(key, BASE_BROAD[0])}
    print(f"    {key}: " + ", ".join(f"{k} {v if isinstance(v, str) else round(v, 2)}" for k, v in e.items()), flush=True)
    return e


POSITION = ["distance to main centre", "minutes to main centre by car", "distance to secondary centre", "distance to another secondary centre", "distance to the five largest secondary centres", "all centres reached, by size",
            "workplaces reached", "jobs by car", "jobs within 15 min by car", "jobs within 30 min by car", "jobs 2.5 to 5 km away", "residents by car", "residents within 15 min by car", "residents within 30 min by car",
            "residents 2.5 to 5 km away", "jobs by rail", "residents by rail", "centrality in the road network"]
LOCAL_MORE = ["streets 800 m, closeness", "streets 800 m, through traffic", "streets 4.8 km, closeness", "streets 4.8 km, through traffic", "rail: stations_1600", "rail: directions_800", "rail: between_800"]


def position():
    r, out = race(), {}
    print("secondary centres per city:", r.secondary)
    out["secondary centres"] = r.secondary
    none, nothing = r.test(BASE_LOCAL, [], CENTRE)
    show("no position in the city", none)
    base, loss = r.test(BASE_LOCAL, BASE_BROAD, CENTRE)
    out["none"], out["base"] = none, base
    for k in POSITION:
        alone, _ = r.test(BASE_LOCAL, [k], CENTRE, loss)
        show(f"{k}, instead", alone)
        out[k] = {"instead": alone, "effect alone": describe(r, BASE_LOCAL, [k], CENTRE, k)}
        if k != BASE_BROAD[0]:
            more, _ = r.test(BASE_LOCAL, [*BASE_BROAD, k], CENTRE, loss)
            show(f"{k}, added", more)
            out[k] |= {"added": more, "effect added": describe(r, BASE_LOCAL, [*BASE_BROAD, k], CENTRE, k), "distance to main centre then": r.effect(BASE_LOCAL, [*BASE_BROAD, k], CENTRE, BASE_BROAD[0])}
    return out


def one_by_one():
    r, out = race(), {}
    out["base"], loss = r.test(BASE_LOCAL, BASE_BROAD, CENTRE)
    show("proposed equation", out["base"])
    for k in [q for q in r.broad if q not in POSITION] + LOCAL_MORE:
        local, broad = (BASE_LOCAL, [*BASE_BROAD, k]) if k in r.broad else ([*BASE_LOCAL, k], BASE_BROAD)
        v, _ = r.test(local, broad, CENTRE, loss)
        show(f"+ {k}", v)
        out[k] = v | {"effect": describe(r, local, broad, CENTRE, k)}
    for k in [*BASE_LOCAL, *CENTRE, *BASE_BROAD]:
        v, _ = r.test([q for q in BASE_LOCAL if q != k], [q for q in BASE_BROAD if q != k], [q for q in CENTRE if q != k], loss)
        show(f"without {k}", v)
        out[f"without {k}"] = v | {"effect": describe(r, BASE_LOCAL, BASE_BROAD, CENTRE, k)}
    return out


def stations():
    r, out = race(), {}
    rest = BASE_LOCAL[1:]
    out["base"], loss = r.test(BASE_LOCAL, BASE_BROAD, CENTRE)
    for name, local, broad in (("no rail", rest, []), ("any station", ["rail, any station", *rest], []), ("by stations reached (proposed)", BASE_LOCAL, []), ("by jobs reached", ["rail, by jobs reached", *rest], []),
                               ("no station, jobs by rail", rest, ["jobs by rail"]), ("by stations reached + jobs by rail", BASE_LOCAL, ["jobs by rail"]), ("by stations and by jobs reached", [*BASE_LOCAL, "rail, by jobs reached"], [])):
        v, _ = r.test(local, BASE_BROAD + broad, CENTRE, loss)
        show(name, v)
        out[name] = v | {k: describe(r, local, BASE_BROAD + broad, CENTRE, k) for k in [q for q in local if q.startswith("rail")] + broad}
    return out


def robust(r, always, optional, target, controls=()):
    """Every combination of the optional variables next to the fixed ones. For each: share of regressions with its usual direction and |t| > 1.96, and the middle and range of the effect."""
    from itertools import combinations
    g, seen = r.blocks, {k: [] for k in [*always, *optional]}
    fixed = [r.at[k] for k in [*controls, *always]]
    first = 0 if fixed else 1
    y = g[:, :, -1] if target is None else g[:, :, -1] - g[:, :, [r.at[k] for k in target.index]] @ target.to_numpy()
    total = y.sum(axis=0)
    for n in range(first, len(optional) + 1):
        for more in combinations(optional, n):
            i = np.array(fixed + [r.at[k] for k in more])
            bread = np.linalg.inv(r.full[np.ix_(i, i)])
            w = bread @ total[i]
            score = y[:, i] - g[np.ix_(np.arange(len(g)), i, i)] @ w
            se = np.sqrt((((score @ bread) ** 2).sum(axis=0)))
            for j, k in enumerate([*controls, *always, *more]):
                if k in seen:
                    seen[k].append((w[j], w[j] / se[j]))
    out = {}
    for k, v in seen.items():
        w, t = np.array(v).T
        side, z = np.sign(np.median(w)), pd.Series(r.x[0][:, r.at[k]])
        step = r.m.over_cities(z.groupby(r.m.city).quantile(.75) - z.groupby(r.m.city).quantile(.25))
        if step == 0:
            step = 1
        q = lambda p: float(100 * np.expm1(np.quantile(w, p) * step))
        out[k] = {"regressions": len(w), "same direction": float((np.sign(w) == side).mean()), "same direction and significant": float((side * t > 1.96).mean()), "effect, middle %": q(.5), "effect, low %": min(q(.05), q(.95)), "effect, high %": max(q(.05), q(.95))}
        print(f"{k:46s}" + ", ".join(f"{a} {round(e, 2)}" for a, e in out[k].items()), flush=True)
    return out


def combinations_():
    r, w = race(), None
    w = r.weights(r.full, BASE_LOCAL, [], CENTRE)
    print("CITYWIDE")
    wide = robust(r, [], ["minutes to main centre by car", "distance to the five largest secondary centres", "jobs within 15 min by car", "residents within 15 min by car", "jobs by rail", "centrality in the road network", "distance to motorway", "distance to water", "distance to park",
                          "slope", "elevation", "land lost to water and parks, 2 km"], w)
    print("LOCAL")
    more = [*BASE_LOCAL, *CENTRE, "rail: stations_1600", "rail: directions_800", "rail: between_800", "streets 800 m, closeness", "streets 800 m, through traffic"]
    near = robust(r, [], more, None, controls=[S, *(f"{k}, around" for k in more if f"{k}, around" in r.at)])
    return {"citywide": wide, "local": near}


def secondary():
    """Does density fall with distance to a secondary centre, or are only the centres themselves dense? Density by distance band, all other causes held constant."""
    r, m = race(), None
    m, main = r.m, "minutes to main centre by car"
    d = pd.concat([centre_distances(m, pd.read_parquet(m.OUT / "centres.parquet"))[0]], axis=1)["secondary"].to_numpy()
    w = r.weights(r.full, BASE_LOCAL, [], CENTRE)
    left = r.y - r.x[0][:, [r.at[k] for k in w.index]] @ w.to_numpy()
    bands = [(0, .001), (.001, 1.5), (1.5, 3), (3, 5), (5, 8), (8, 99)]
    z = pd.DataFrame({f"{a:g} to {e:g} km": ((d >= a) & (d < e)).astype(float) for a, e in bands}).assign(main=r.x[0][:, r.at[main]])
    z = z.drop(columns="3 to 5 km")
    out = {}
    for name, i in {"all hexagons": np.ones(len(d), bool), "outside every centre": r.x[8][:, r.at["centre"]] < pd.Series(r.x[8][:, r.at["centre"]]).groupby(m.city).transform("max").to_numpy()}.items():
        i = i & np.isfinite(d)
        X = (z[i] - z[i].groupby(m.city[i]).transform("mean")).to_numpy()
        t = pd.Series(left[i])
        t = (t - t.groupby(m.city[i]).transform("mean")).to_numpy()
        b = np.linalg.lstsq(X, t, rcond=None)[0]
        bread, res = np.linalg.pinv(X.T @ X), t - X @ b
        g = pd.DataFrame(X * res[:, None]).groupby(m.b.r6.to_numpy()[i]).sum().to_numpy()
        se = np.sqrt(np.diag(bread @ (g.T @ g) @ bread))
        out[name] = {k: {"%": float(100 * np.expm1(b[j])), "low": float(100 * np.expm1(b[j] - 1.96 * se[j])), "high": float(100 * np.expm1(b[j] + 1.96 * se[j])), "hexagons": int(z[i][k].sum())} for j, k in enumerate(z) if k != "main"}
        print(name, "against 3 to 5 km:", {k: f"{v['%']:+.0f}% ({v['low']:+.0f} to {v['high']:+.0f}), {v['hexagons']}" for k, v in out[name].items()}, flush=True)
    return out


def equations(how="all"):
    """Whole equations side by side, with what they say about a plan's levers."""
    r, out = race(), {}
    m, lean = r.m, [k for k in BASE_LOCAL if k != "main road"]
    main, time, second, five, jobs, people, land = ("distance to main centre", "minutes to main centre by car", "distance to secondary centre", "distance to the five largest secondary centres", "jobs within 15 min by car", "residents within 15 min by car", "centrality in the road network")
    base, loss = r.test(BASE_LOCAL, [main], CENTRE)
    size = {"station reaching 40 others": ("rail, by reach", m.near(400) * np.log1p(40)), "tram stop": ("tram stop", m.near(400) - m.near(5000)), "8 stops, not 4": ("stops within 800 m", np.log(9 / 5)), "50% more junctions": ("junction density", np.log(1.5)),
            "being a centre": ("centre", 1), "5 km from the centre, not 10": (main, np.log(6 / 11)), "20 min from the centre, not 30": (time, np.log(20 / 30)), "2 km from a secondary centre, not 4": (second, np.log(3 / 5)), "4 km from a large secondary centre, not 8": (five, np.log(5 / 9)),
            "twice the jobs within 15 min": (jobs, np.log(2)), "twice the residents within 15 min": (people, np.log(2))}
    for name, (local, broad) in {"proposed": (BASE_LOCAL, [main]), "minutes instead of km": (BASE_LOCAL, [time]), "minutes + secondary centre": (BASE_LOCAL, [time, second]), "minutes + five largest": (BASE_LOCAL, [time, five]),
                                 "minutes + jobs": (BASE_LOCAL, [time, jobs]), "minutes + residents": (BASE_LOCAL, [time, people]), "minutes + jobs + residents": (BASE_LOCAL, [time, jobs, people]), "jobs alone": (BASE_LOCAL, [jobs]), "minutes + five largest + jobs": (BASE_LOCAL, [time, five, jobs]),
                                 "minutes + secondary + jobs": (BASE_LOCAL, [time, second, jobs]), "minutes + five largest + jobs + slope": (BASE_LOCAL, [time, five, jobs, "slope"]), "minutes + five largest, no main road": (lean, [time, five]),
                                 "minutes + five largest + jobs, no main road": (lean, [time, five, jobs]), "minutes + jobs, no main road": (lean, [time, jobs]), "RECOMMENDED: minutes + secondary + jobs, no main road": (lean, [time, second, jobs]), "recommended + slope": (lean, [time, second, jobs, "slope"]), "recommended + residents": (lean, [time, second, jobs, people]), "recommended, no tram": ([k for k in lean if k != "tram stop"], [time, second, jobs]), "everything citywide": (BASE_LOCAL, [k for k in r.broad if k != "built over in 1975, around"])}.items():
        v, _ = r.test(local, broad, CENTRE, loss)
        show(name, v)
        w = r.weights(r.full, local, broad, CENTRE)
        e = {k: r.effect(local, broad, CENTRE, k) for k in broad} if len(broad) < 6 else {}
        lever = {k: round(float(100 * np.expm1(w[q] * z)), 1) for k, (q, z) in size.items() if q in w}
        print("     ", lever, "|", {k: (x["same direction"], round(x["vif"], 1), round(x["t"], 1)) for k, x in e.items()}, flush=True)
        dense = {}
        for part, p in zip(("causes", "all"), r.predict(local, broad, CENTRE, "areas")):      # densest tenth of the sites of each city: predicted over observed GFA
            pred = pd.Series(np.bincount(r.site, np.exp(p) * m.area))
            pred *= pd.Series(r.site_city).map(pd.Series(r.obs).groupby(r.site_city).sum() / pred.groupby(r.site_city).sum())
            top = r.enough & (pd.Series(r.obs / r.size).where(r.enough).groupby(r.site_city).rank(pct=True) > .9).to_numpy()
            dense[part] = float(pred[top].sum() / r.obs[top].sum())
        print("      densest tenth:", {k: round(x, 3) for k, x in dense.items()}, flush=True)
        out[name] = v | {"levers": lever, "effects": e, "densest tenth": dense}
    return out


def search():
    """Best next variable by squared error of the causes in unseen areas, until nothing improves it clearly in unseen areas and unseen cities."""
    r, out = race(), []
    pool_l, pool_b, pool_e = [*BASE_LOCAL, *LOCAL_MORE, "rail, by jobs reached", "rail, any station"], r.broad, CENTRE
    local, broad, extra = [], [], []
    _, last = r.score(np.zeros(len(r.y)))
    for step in range(12):
        best = None
        for k in [q for q in [*pool_l, *pool_b, *pool_e] if q not in [*local, *broad, *extra]]:
            v = (local + [k] * (k in pool_l), broad + [k] * (k in pool_b), extra + [k] * (k in pool_e))
            res, loss = r.score(r.causes_only(*v, "areas"))
            if best is None or loss.sum() < best[2].sum():
                best = (k, v, loss, res)
        k, (local, broad, extra), loss, res = best
        full, _ = r.test(local, broad, extra)
        out.append({"added": k, "t": r.better(loss, last)} | full)
        print(f"{step + 1:2d} {k:46s} t {out[-1]['t']:.1f} |", end=" ")
        show("", full)
        last = loss
    return out


if __name__ == "__main__":
    part, *how = sys.argv[1:]
    res = globals()[{"combinations": "combinations_"}.get(part, part)](*how)
    if res is not None:
        import model_v20 as m
        (m.OUT / f"right_variables_{'_'.join([part, *how])}.json").write_text(json.dumps(res, indent=1, default=float))
