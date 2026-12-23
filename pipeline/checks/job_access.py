"""Jobs and people within reach by train and metro, without timetables, so that it works in any city.

part "measure" (one city set): walk to a station, ride, walk to the job. Uses the rail network of station_network.py (40 km/h,
  1 minute per stop) plus 5 minutes of waiting; walks at 5 km/h in a straight line x 1.3, at most 1.6 km at each end. Jobs stand for
  GHSL non-residential building volume and people for the rest of the volume, per ~10 ha hexagon. Every destination counts
  exp(-0.07 x minutes), as for the car (s06_car_access.py), and destinations closer than 2.5 km are left out, so that a
  place's own density never counts towards its accessibility.
    rail_jobs, rail_people   decay-weighted jobs and people within reach by rail
    rail_jobs_45             jobs within 45 minutes door to door, without decay
    station_jobs             decay-weighted jobs within reach of the nearest open station, from its door
  Output: data/out_<set>/job_access_r9.parquet      about 10 seconds to 1 minute per city set
part "test": does access to jobs improve the regression of model.py, as an addition or instead of distance to stations, with and
  without the density of the surroundings? Empty ~70 ha sites, in areas and in whole cities the model has not seen.
  Output: data/out/job_access_<version>.json
part "prices": the same for asking prices, rents and rush-hour travel times to the centre, in the ten of our cities covered by
  Lepetit, Viguie & Liotta (https://doi.org/10.5281/zenodo.7086267, CC BY 4.0). TransportData.csv and RealEstateData.csv,
  reduced to those cities, in data/raw_liotta/*.sel.csv. Output: data/out/prices_and_times_<source>.json

Run: CITYSET=rom python3 checks/job_access.py measure
     python3 checks/job_access.py test masterplan | map | alone
     python3 checks/job_access.py prices prices | rents | "travel times"
"""
import json
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
WALK_M_MIN, DETOUR, REACH_M, WAIT, DECAY, NEAR_M = 5000 / 60, 1.3, 1600, 5, .07, 2500


def measure():
    import geopandas as gpd
    import rasterio
    from rasterio.windows import from_bounds
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree

    from config import CRS_LOCAL, GHSL_V_2020, GHSL_VNRES_2020, OUT, PROXY_HOSTPORT
    to_local = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True)

    def volume(url, box):
        with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            with rasterio.open("/vsicurl/" + url) as src:
                w = from_bounds(*box, src.transform).round_offsets().round_lengths()
                a, tr, nodata = src.read(1, window=w).astype(float), src.window_transform(w), src.nodata
        a[a == nodata] = 0
        return a, tr

    box = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").to_crs("ESRI:54009").total_bounds
    (work, tr), (all_, _) = volume(GHSL_VNRES_2020, box), volume(GHSL_V_2020, box)
    r, c = np.nonzero(all_ > 0)
    lon, lat = Transformer.from_crs("ESRI:54009", "EPSG:4326", always_xy=True).transform(*rasterio.transform.xy(tr, r, c))
    dest = pd.DataFrame({"z": [h3.latlng_to_cell(la, lo, 9) for la, lo in zip(lat, lon)], "jobs": work[r, c], "people": (all_ - work)[r, c].clip(min=0)}).groupby("z").sum()

    def points(cells):
        la, lo = np.array([h3.cell_to_latlng(x) for x in cells]).T
        return np.c_[to_local.transform(lo, la)]

    st = pd.read_parquet(OUT / "stations_network.parquet")
    links, n = pd.read_parquet(OUT / "stations_links.parquet"), len(st)
    T = dijkstra(csr_matrix((links.minutes, (links.a, links.b)), shape=(n, n)), directed=False, limit=60)
    T[~st.open.to_numpy()] = np.inf
    T[:, ~st.open.to_numpy()] = np.inf
    sxy = st[["x", "y"]].to_numpy()
    r9 = pd.read_parquet(OUT / "station_network_r9.parquet", columns=["r9"]).r9.to_numpy()
    o, d = points(r9), points(dest.index)

    def walks(p):                                      # minutes from every point to every station, infinite beyond 1.6 km
        m = np.full((len(p), n), np.inf, np.float32)
        for i, js in enumerate(cKDTree(sxy).query_ball_point(p, REACH_M)):
            m[i, js] = np.hypot(*(sxy[js] - p[i]).T) * DETOUR / WALK_M_MIN
        return m

    out_walk, in_walk = walks(o), walks(d)
    served = np.isfinite(in_walk).any(axis=1)          # destinations without a station nearby are not reached by rail
    d, in_walk, jobs, people = d[served], in_walk[served], dest.jobs.to_numpy()[served], dest.people.to_numpy()[served]
    near_dest = [np.flatnonzero(np.isfinite(w)) for w in in_walk]
    T = T.astype(np.float32)

    def reach(p, start):
        """start: minutes from every point to every station. Quickest trip to every destination, then the weighted sums."""
        some = np.flatnonzero(np.isfinite(start).any(axis=1))
        res = np.zeros((len(p), 3))
        for part in np.array_split(some, max(1, len(some) // 400)):
            to_station = np.full((len(part), n), np.inf, np.float32)
            for row, i in enumerate(part):
                js = np.flatnonzero(np.isfinite(start[i]))
                to_station[row] = (start[i, js][:, None] + T[js]).min(axis=0)
            t = np.stack([(to_station[:, js] + in_walk[k, js]).min(axis=1) for k, js in enumerate(near_dest)], axis=1) + WAIT
            far = np.hypot(p[part, 0][:, None] - d[:, 0], p[part, 1][:, None] - d[:, 1]) >= NEAR_M
            w = np.exp(-DECAY * t) * far
            res[part] = np.c_[w @ jobs, w @ people, ((t <= 45) & far) @ jobs]
        return res

    hexagons = reach(o, out_walk)
    at_door = np.full((n, n), np.inf, np.float32)
    np.fill_diagonal(at_door, 0)
    door = reach(sxy, at_door)[:, 0]
    live = np.flatnonzero(st.open)
    nearest = live[cKDTree(sxy[live]).query(o)[1]]
    out = pd.DataFrame({"r9": r9, "rail_jobs": hexagons[:, 0], "rail_people": hexagons[:, 1], "rail_jobs_45": hexagons[:, 2], "station_jobs": door[nearest]})
    out.to_parquet(OUT / "job_access_r9.parquet", index=False)
    top = st.assign(jobs=door).nlargest(4, "jobs").name
    print(f"{OUT.name}: {len(o)} hexagons, {np.isfinite(out_walk).any(axis=1).mean():.0%} within 1.6 km of a station | {served.mean():.0%} of destinations served | most jobs within reach:", ", ".join(map(str, top)), flush=True)


# ---------------------------------------------------------------- does it improve the regression?

class Sites:
    """Predictions for empty ~70 ha sites that the regression has not seen, and their errors, on the given hexagons."""

    def __init__(self, m, x, rows=None):
        level = x[0].groupby(m.city).transform("mean")  # so that every fold puts a city at the same level
        self.m, self.x = m, {v: t - level for v, t in x.items()}       # x: view -> table of variables
        self.rows = np.ones(len(m.b), bool) if rows is None else rows
        self.site = m.b.groupby(["city", "r8"]).ngroup().to_numpy()
        self.folds = {"areas": m.area_folds(), "new city": m.city}

    def score(self, names, how):
        m, r, f = self.m, self.rows, self.folds[how]
        p = np.full(len(m.b), np.nan)
        for k in np.unique(f[r]):
            p[r & (f == k)] = self.x[8].loc[r & (f == k), names].to_numpy() @ m.fit(self.x[0], names, r & (f != k))
        t = pd.DataFrame({"city": m.city, "site": self.site, "block": m.b.r6, "obs": m.b.gfa, "area": m.area, "pred": np.exp(p) * m.area})[r]
        t["pred"] *= t.groupby("city").obs.transform("sum") / t.groupby("city").pred.transform("sum")
        s = t.groupby("site").agg(city=("city", "first"), block=("block", "first"), obs=("obs", "sum"), pred=("pred", "sum"), area=("area", "sum"), n=("obs", "size"))
        s = s[s.n >= 5]
        e, o = np.log(s.pred / s.obs), np.log(s.obs / s.area)
        by = lambda v: v.groupby(s.city)
        r2 = (1 - by(e ** 2).sum() / by((o - by(o).transform("mean")) ** 2).sum()).mean()
        return float(by((s.pred / s.obs - 1).abs()).median().mean()), float(r2), pd.DataFrame({"block": s.block, "loss": e ** 2 / by(e).transform("size")}), len(s)

    def compare(self, lists, base):
        """Every list against the first. new: effect of the added variable between its 25th and 75th percentile in a city."""
        first, out = {}, {}
        for name, names in lists.items():
            r = {}
            for how in self.folds:
                e, r2, loss, n = self.score(names, how)
                old = first.setdefault(how, loss)
                d = (loss.loss - old.loss).groupby(loss.block).sum()
                r[how] = {"typical error": e, "r2": r2, "squared error, change %": 100 * d.sum() / old.loss.sum(),
                          "standard error": 100 * np.sqrt(len(d)) * d.std() / old.loss.sum(), "sites": n}
            line = f"{name:52s} " + " | ".join(f"{h} {v['typical error']:.3f} R2 {v['r2']:.3f} ({v['squared error, change %']:+.1f}%, se {v['standard error']:.1f})" for h, v in r.items())
            for v in [k for k in names if k not in base]:
                w, (lo, hi) = self.m.fit(self.x[0], names, self.rows)[v], np.quantile(self.m.within(self.x[0][v], self.rows), [.25, .75])
                cities = [k for k in np.unique(self.m.city[self.rows]) if self.m.within(self.x[0][v], self.rows & (self.m.city == k)).std() > 1e-6]
                usable = lambda k: [q for q in names if self.m.within(self.x[0][q], self.rows & (self.m.city == k)).std() > 1e-6]
                same = sum(np.sign(self.m.fit(self.x[0], usable(k), self.rows & (self.m.city == k))[v]) == np.sign(w) for k in cities)
                r[v] = {"weight": float(w), "effect, 25th to 75th percentile, %": float(100 * np.expm1(w * (hi - lo))), "same direction": f"{same}/{len(cities)}"}
                line += f" | {v}: {w:+.3f}, {r[v]['effect, 25th to 75th percentile, %']:+.1f}%, {same}/{len(cities)}"
            out[name] = r
            print(line, flush=True)
        return out


def surroundings(m):
    """view -> row numbers of the surroundings of every hexagon, as in model.py."""
    b, row = m.b, m.row
    near = {0: [[row[z] for k in m.RINGS for z in h3.grid_ring(x, k) if z in row] for x in b.r9]}
    around = {}
    for s, g in b.groupby("r8").r9:
        ring = set().union(*(h3.grid_disk(x, max(m.RINGS)) for x in g)) - set(h3.cell_to_children(s, 9))
        around[s] = [row[z] for z in ring if z in row]
    near[8] = [around[s] for s in b.r8]
    return near


def add(x, near, name, v):
    """The variable itself ("name") and its difference from the surroundings ("name, difference"); 0 where unknown."""
    v = np.asarray(v, float)
    for view, idx in near.items():
        seen = {}
        mean = np.array([seen.setdefault(id(n), np.nanmean(v[n]) if len(n) and np.isfinite(v[n]).any() else np.nan) for n in idx])
        x[view][name] = v
        x[view][f"{name}, difference"] = np.nan_to_num(v - mean)


def test(version):
    import warnings
    warnings.filterwarnings("ignore")
    import model_v20 as m
    b = m.b
    acc = pd.concat([pd.read_parquet(f / "job_access_r9.parquet") for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9").reindex(b.r9).reset_index()
    assert acc.rail_jobs.notna().all()
    x, near = {k: m.terms(k) for k in (0, 8)}, surroundings(m)
    relative = lambda v: np.log(v / m.city_mean(v) + .05)                 # .05: a place without rail is not infinitely worse
    car = np.exp(b.log_cma_car)
    station = m.near(np.minimum(b.d_rail_m, b.d_metro_m))
    quality = np.log(acc.station_jobs / m.city_mean(acc.station_jobs) + .05)
    for name, v in {"jobs by car": b.rel_cma_car, "jobs by rail": relative(acc.rail_jobs), "people by rail": relative(acc.rail_people),
                    "jobs by rail in 45 min": relative(acc.rail_jobs_45), "jobs by car and rail": np.log(car + acc.rail_jobs),
                    "station x jobs it reaches": station * (quality - m.city_mean(quality)), "distance to centre": b.rel_d_centre}.items():
        add(x, near, name, v)
    for k in m.SITE:                                                      # without the surroundings: the site's own values
        for view in x:
            x[view][f"own {k}"] = m.FORM[k](b[m.SITE[k]])
    own, rail_lists, s, out = [f"own {k}" for k in m.SITE], ["train station", "metro station"], Sites(m, x), {}
    corr = lambda p, q: float(np.corrcoef(m.within(x[0][p]), m.within(x[0][q]))[0, 1])
    if version != "alone":
        base = {"masterplan": m.MASTERPLAN, "map": m.MAP}[version]
        lists = {"the tool": base} | {f"+ {k} ({how})": base + [k + tail] for k in ("jobs by car", "jobs by rail", "people by rail", "jobs by rail in 45 min", "jobs by car and rail", "station x jobs it reaches")
                                      for how, tail in {"difference": ", difference", "own value": ""}.items()}
        lists["jobs by rail instead of stations"] = [k for k in base if k not in rail_lists] + ["jobs by rail, difference"]
        if version == "map":
            lists = {k: v for k, v in lists.items() if "difference" in k or k == "the tool"}
        out = s.compare(lists, base)
    else:                                                                 # without the density of the surroundings
        out["correlation with density of the surroundings"] = {k: corr(k, m.SURROUNDINGS) for k in ("jobs by car", "jobs by rail", "jobs by car and rail", "distance to centre")}
        print(out)
        out |= s.compare({"site variables": own, "+ jobs by car": own + ["jobs by car"], "+ jobs by rail": own + ["jobs by rail"],
            "+ jobs by car and rail (both)": own + ["jobs by car", "jobs by rail"], "+ distance to centre": own + ["distance to centre"],
            "+ jobs by car, rail, distance to centre": own + ["jobs by car", "jobs by rail", "distance to centre"],
            "jobs by car and rail only": ["jobs by car", "jobs by rail"]}, own)
    (m.OUT / f"job_access_{version}.json").write_text(json.dumps(out, indent=1))


def prices(what):
    import warnings
    warnings.filterwarnings("ignore")
    from scipy.spatial import cKDTree
    import model_v20 as m
    b, raw = m.b, m.OUT.parent / "raw_liotta"
    need = {"travel times": ["minutes by public transport", "minutes by car"], "prices": ["price"], "rents": ["Rent"]}[what]
    names = {c: c.lower() for c in ("Amsterdam", "Rotterdam", "London", "Prague", "Rome", "Sao_Paulo", "Singapore", "Sydney", "New_York")} | {"The_Hague": "den_haag"}
    assert set(names.values()) <= set(m.city)
    T, P = pd.read_csv(raw / "TransportData.sel.csv"), pd.read_csv(raw / "RealEstateData.sel.csv")
    ll = np.array([h3.cell_to_latlng(c) for c in b.r9])
    v = pd.DataFrame(np.nan, b.index, ["minutes by public transport", "minutes by car", "Rent", "Sale"])
    for name, key in names.items():
        rows = np.flatnonzero(m.city == key)
        t = T[T.City == name]
        p = np.c_[Transformer.from_crs("EPSG:4326", f"EPSG:{t.GridEPSG.iloc[0]}", always_xy=True).transform(ll[rows, 1], ll[rows, 0])]
        for col, k in {"DurationTransit": "minutes by public transport", "DurationDriving": "minutes by car"}.items():
            g = t[t[col].notna()]
            d, i = cKDTree(g[["X", "Y"]]).query(p, distance_upper_bound=1000)
            v.loc[rows[np.isfinite(d)], k] = g[col].to_numpy()[i[np.isfinite(d)]] / 60
        for kind in ("Rent", "Sale") if what != "travel times" else ():                                  # asking prices around, nearer ones and more adverts count more
            g = P[(P.City == name) & (P.TransactionType == kind) & P.medPriceSqm.notna()]
            g = g[g.medPriceSqm.between(*g.medPriceSqm.quantile([.02, .98]))]
            if len(g) < 100:
                continue
            at, adverts, log_price, found = g[["X", "Y"]].to_numpy(), g.nRealEstateData.to_numpy(), np.log(g.medPriceSqm.to_numpy()), np.full(len(p), np.nan)
            for i, j in enumerate(cKDTree(at).query_ball_point(p, 1500)):
                if j and adverts[j].sum() >= 5:
                    found[i] = np.average(log_price[j], weights=np.minimum(adverts[j], 50) * np.exp(-((at[j] - p[i]) ** 2).sum(axis=1) / 2 / 700 ** 2))
            v.loc[rows, kind] = found
    print(v.notna().groupby(m.city).mean().loc[list(names.values())].round(2).to_string())
    x, near = {k: m.terms(k) for k in (0, 8)}, surroundings(m)
    v["price"] = v.Sale.where(v.Sale.notna().groupby(m.city).transform("mean") > .5, v.Rent)     # sale prices; rents where few
    for k in ("minutes by public transport", "minutes by car"):
        add(x, near, k, np.log(v[k]))
    for k in ("price", "Rent"):
        add(x, near, k, v[k])
    own = [f"own {k}" for k in m.SITE]
    for view in x:
        for k in m.SITE:
            x[view][f"own {k}"] = m.FORM[k](b[m.SITE[k]])
    rows = v[need].notna().all(axis=1).to_numpy()
    rows = rows & (pd.Series(rows).groupby(m.city).transform("sum").to_numpy() >= 200)
    s, out = Sites(m, x, rows), {}
    print(f"{what}: {rows.sum()} hexagons in {len(np.unique(m.city[rows]))} cities; correlation with density", {k: round(float(np.corrcoef(m.within(x[0][k], rows), m.within(m.y, rows))[0, 1]), 2) for k in need})
    for version, base in {"masterplan": m.MASTERPLAN, "map": m.MAP}.items():
        out[version] = s.compare({f"{version}: the tool": base} | {f"+ {k} ({how})": base + [k + tail] for k in need for how, tail in {"own value": "", "difference": ", difference"}.items()}, base)
    out["without surroundings"] = s.compare({"site variables, without surroundings": own} | {f"+ {k}": own + [k] for k in need}, own)
    (m.OUT / f"prices_and_times_{what.replace(' ', '_')}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
