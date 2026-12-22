"""New York: how much of what the model cannot explain do floor-area limits explain, and do they cause density or record it?

Planning rules are the most important cause of density without a worldwide source. New York publishes the floor area ratio allowed on
every plot (PLUTO, Department of City Planning), so there the missing cause can be added and tested.

part "prepare"   plots -> 9 ha hexagons: floor area allowed per ha (plot area x the highest of the residential, commercial and
                 manufacturing limits), official floor area, estimated land value. Output: data/out_nyc/zoning_r9.parquet
part "accuracy"  empty ~70 ha sites in areas not seen, all models fitted in New York alone: causes, surroundings and the tool, each
                 without and with the limits (the site's own and those around it). "official": the same on official floor area
part "eras"      do the limits explain buildings that are older than the limits? If so, they record density as much as they cause it
part "cap"       is the lower of prediction and limit better than the prediction? How full are plots of different ages?

Data: https://data.cityofnewyork.us/resource/64uk-42ks (version 26v3), one CSV per borough in data/raw_nyc/pluto/b1..b5.csv
Run: python3 checks/zoning.py prepare ; python3 checks/zoning.py accuracy | accuracy official | eras | cap     (under a minute each)
Output: data/out/zoning_<part>.json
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
from config import DATA  # noqa: E402

RAW, HEX = DATA / "raw_nyc" / "pluto", DATA / "out_nyc" / "zoning_r9.parquet"
FT2, LOWEST = .092903, .05                                 # LOWEST: limit per m2 of land given to hexagons where nothing may be built
CITY = "new_york"


def plots():
    """One row per plot. limit: floor area ratio allowed; the higher limit for schools, hospitals and the like is left out."""
    d = pd.concat([pd.read_csv(RAW / f"b{i}.csv", low_memory=False) for i in range(1, 6)], ignore_index=True)
    d = d[d.latitude.notna() & (d.lotarea > 0)].reset_index(drop=True)
    house = d.bldgclass.astype(str).str[0].isin(list("ABSV")) | d.bldgclass.astype(str).eq("C0")
    return pd.DataFrame({"lat": d.latitude, "lon": d.longitude, "lot": d.lotarea * FT2, "floor": d.bldgarea.fillna(0) * FT2, "year": d.yearbuilt,
                         "limit": d[["residfar", "commfar", "mnffar"]].max(axis=1).fillna(0), "limit_facilities": d[["residfar", "commfar", "mnffar", "facilfar"]].max(axis=1).fillna(0),
                         "land_value": d.assessland / np.where(house, .06, .45), "park": d.zonedist1.astype(str).eq("PARK")})


def prepare():
    d = plots()
    d["allowed"], d["allowed_facilities"] = d.limit * d.lot, d.limit_facilities * d.lot
    big = d.lot > 1e4                                      # plots over 1 ha are spread over a disc of the same size
    k = np.arange(60)
    r, a = np.sqrt((k + .5) / len(k)), k * np.pi * (3 - np.sqrt(5))
    e = d[big].loc[d[big].index.repeat(len(k))].copy()
    radius, r, a = np.sqrt(e.lot / np.pi).to_numpy(), np.tile(r, big.sum()), np.tile(a, big.sum())
    e["lat"] += radius * r * np.sin(a) / 111320
    e["lon"] += radius * r * np.cos(a) / (111320 * np.cos(np.radians(e.lat)))
    size = ["lot", "floor", "allowed", "allowed_facilities", "land_value"]
    e[size] /= len(k)
    d = pd.concat([d[~big], e])
    d["r9"] = [h3.latlng_to_cell(*p, 9) for p in zip(d.lat, d.lon)]
    out = d.groupby("r9")[size].sum()
    out.to_parquet(HEX)
    print(len(out), "hexagons;", (out / 1e6).sum().round(1).to_dict())


class NewYork:
    def __init__(self, official=False):
        import causes
        from job_access import Sites, surroundings
        self.c = c = causes.Causes()
        self.m = m = c.m
        z = pd.read_parquet(HEX).reindex(m.b.r9).reset_index(drop=True)
        land = m.b.cell_area_m2
        self.rows = ((m.city == CITY) & (z.lot / land > .3)).to_numpy()      # inside the five boroughs, mostly plots
        self.z = z
        if official:                                       # official floor area instead of outlines x floors, for the site and around it
            use = self.rows & (z.floor > 0).to_numpy()
            self.rows = use
            m.b.loc[use, "gfa"] = z.floor[use]
            m.y.loc[use] = np.log(z.floor[use] / land[use])
            for v, a in c.near.items():
                c.x[v]["density of surroundings"] = np.where(use, a @ m.y.to_numpy(), c.x[v]["density of surroundings"])
        new = {"limit": np.log((z.allowed / land).clip(lower=LOWEST)), "limit with facilities": np.log((z.allowed_facilities / land).clip(lower=LOWEST)),
               "average limit on plots": np.log((z.allowed / z.lot).clip(lower=LOWEST)), "land value": np.log((z.land_value / z.lot).clip(lower=1))}
        for v, idx in surroundings(m).items():
            for k, s in new.items():
                s = s.where(self.rows).to_numpy()
                seen = {}
                around = np.array([seen.setdefault(id(n), np.nanmean(s[n]) if len(n) and np.isfinite(s[n]).any() else np.nan) for n in idx])
                c.x[v][k], c.x[v][f"{k}, around"] = np.nan_to_num(s), np.nan_to_num(np.where(np.isfinite(around), around, s))
        self.sites = Sites(m, c.x, self.rows)
        self.tool = {v: m.terms(v) for v in (0, 8)}
        for v in self.tool:                                # the tool's own variables: differences from the surroundings
            t = self.tool[v].assign(**{SURR: c.x[v]["density of surroundings"]})
            for k in new:
                t[f"{k}"] = c.x[v][k] - c.x[v][f"{k}, around"]
                t[f"{k}, own"] = c.x[v][k]
            self.tool[v] = t
        self.tool_sites = Sites(m, self.tool, self.rows)


SURR = "density of surroundings"


def with_limit(n, p, folds, relative):
    """Accuracy of a given prediction p in New York, and after a second step: its error regressed on the limits, areas not seen."""
    m, r = n.m, n.rows
    z = (n.tool if relative else n.c.x)[8]
    Z = z[["limit"] if relative else ["limit", "limit, around"]].to_numpy()
    e, q = m.y.to_numpy() - p, p.copy()
    for k in np.unique(folds[r]):
        i, o = r & (folds != k), r & (folds == k)
        w = np.linalg.lstsq(np.column_stack([np.ones(i.sum()), Z[i]]), e[i], rcond=None)[0]
        q[o] = p[o] + w[0] + Z[o] @ w[1:]
    out = {}
    for name, v in (("", p), (" + limits", q)):
        t = pd.DataFrame({"r8": m.b.r8, "obs": m.b.gfa, "pred": np.exp(v) * m.area, "land": m.area})[r]
        s = t.groupby("r8").agg(obs=("obs", "sum"), pred=("pred", "sum"), land=("land", "sum"), n=("obs", "size")).query("n >= 5")
        s["pred"] *= t.obs.sum() / t.pred.sum()
        d = np.log(s.obs / s.land)
        out[name] = (float((s.pred / s.obs - 1).abs().median()), float(1 - (np.log(s.pred / s.obs) ** 2).sum() / ((d - d.mean()) ** 2).sum()))
    return out


def accuracy(gfa="map"):
    n = NewYork(gfa == "official")
    m, c, out = n.m, n.c, {}
    own = lambda k: [k, f"{k}, around"]
    runs = [("city average only", n.sites, ["nothing"]), ("limits only", n.sites, own("limit")), ("stations, stops, junctions, main road", n.sites, c.groups["site"]),
            ("  + limits", n.sites, c.groups["site"] + own("limit")), ("all causes", n.sites, c.all), ("  + limits", n.sites, c.all + own("limit")),
            ("  + limits incl. facilities", n.sites, c.all + own("limit with facilities")), ("  + average limit on plots", n.sites, c.all + own("average limit on plots")),
            ("  + land value", n.sites, c.all + own("land value")), ("  + limits and land value", n.sites, c.all + own("limit") + own("land value")),
            ("surroundings only", n.tool_sites, [SURR]), ("  + limit", n.tool_sites, [SURR, "limit"]),
            ("tool, masterplan", n.tool_sites, m.MASTERPLAN), ("  + limit", n.tool_sites, m.MASTERPLAN + ["limit"]), ("  + land value", n.tool_sites, m.MASTERPLAN + ["land value"]),
            ("tool, map", n.tool_sites, m.MAP), ("  + limit", n.tool_sites, m.MAP + ["limit"])]
    base = ""
    for seed in range(3):                                  # few large areas in one city: average over three divisions
        folds = m.area_folds(seed)
        n.sites.folds = n.tool_sites.folds = {"areas": folds}
        for name, s, names in runs:
            base = name if not name.startswith(" ") else base
            e, r2, _, sites = s.score(names, "areas")
            out.setdefault(name if name == base else base + name.replace("  ", " "), []).append((e, r2))
    if gfa == "map":                                       # the same with the weights of the live model, learned from all eighteen cities
        views = {v: m.terms(v) for v in (0, 8)}
        for seed in range(3):
            folds = m.area_folds(seed)
            for name, p in {"all causes, learned from 18 cities": c.held_out(c.all, folds), "tool, masterplan, learned from 18 cities": m.held_out(views, m.MASTERPLAN, 8, folds)}.items():
                for k, v in with_limit(n, p, folds, name.startswith("tool")).items():
                    out.setdefault(name + k, []).append(v)
    print(gfa, n.rows.sum(), "hexagons,", sites, "sites,", m.b.r6[n.rows].nunique(), "areas")
    out = {k: {"typical error": float(np.mean([a for a, _ in v])), "r2": float(np.mean([r for _, r in v])), "r2 by division": [round(r, 3) for _, r in v]} for k, v in out.items()}
    for k, v in out.items():
        print(f"{k:58s} {v['typical error']:.3f} R2 {v['r2']:.3f} {v['r2 by division']}")
    w = {}
    for name, x, names in (("all causes", c.x[0], c.all + own("limit")), ("tool, masterplan", n.tool[0], m.MASTERPLAN + ["limit"]), ("tool, map", n.tool[0], m.MAP + ["limit"])):
        w[name] = {"weight of the limit": float(m.fit(x, names, n.rows)["limit"])}
        for k in ("metro station", "train station"):
            w[name][k + ", without and with the limits"] = [float(100 * np.expm1(m.fit(x, [q for q in names if "limit" not in q], n.rows)[k] * m.station)), float(100 * np.expm1(m.fit(x, names, n.rows)[k] * m.station))]
    print(json.dumps(w, indent=1))
    return {"models": out, "weights": w}


def clustered(X, y, block):
    X = np.column_stack([np.ones(len(X)), X])
    inv = np.linalg.pinv(X.T @ X)
    w = inv @ X.T @ y
    s = pd.DataFrame(X * (y - X @ w)[:, None]).groupby(np.asarray(block)).sum().to_numpy()
    return w[1:], np.sqrt(np.diag(inv @ s.T @ s @ inv) * len(s) / (len(s) - 1))[1:]


ERAS = {"before 1945": (1800, 1945), "1945-1960": (1945, 1961), "1961-1999": (1961, 2000), "2000-2009": (2000, 2010), "2010 and later": (2010, 2030)}


def eras():
    """Floor area ratio of the plots built in each era against today's limit on the same plots, in hexagons with at least 5 such plots
    (3 for eras after 1961): elasticity, alone and with the variables of the masterplan regression."""
    n = NewYork()
    m, out = n.m, {}
    d = plots()
    d = d[(d.limit > 0) & (d.floor > 0) & (d.year > 1800)]
    d["r9"] = [h3.latlng_to_cell(*p, 9) for p in zip(d.lat, d.lon)]
    d["allowed"] = d.limit * d.lot
    row = {x: i for i, x in enumerate(m.b.r9) if n.rows[i]}
    d = d[d.r9.isin(row)]
    g = {k: d[(d.year >= a) & (d.year < b)].groupby("r9").agg(lot=("lot", "sum"), floor=("floor", "sum"), allowed=("allowed", "sum"), n=("lot", "size")) for k, (a, b) in ERAS.items()}
    g = {k: v[v.n >= (5 if k in ("before 1945", "1945-1960") else 3)] for k, v in g.items()}
    x = n.tool[0]
    both = g["before 1945"].index.intersection(g["2000-2009"].index.union(g["2010 and later"].index))
    for sample, keep in (("all hexagons", None), ("hexagons with both old and new buildings", both)):
        for k, v in g.items():
            v = v if keep is None else v[v.index.isin(keep)]
            i = [row[r] for r in v.index]
            y, z, t = np.log(v.floor / v.lot).to_numpy(), np.log(v.allowed / v.lot).to_numpy(), x.iloc[i]
            block = m.b.r6.iloc[i]
            (a, *_), (sa, *_) = clustered(z[:, None], y, block)
            w, s = clustered(np.column_stack([z, t[m.MASTERPLAN]]), y, block)
            r2 = lambda q: float(np.corrcoef(q, y)[0, 1] ** 2)
            out[f"{sample} | {k}"] = {"hexagons": len(v), "elasticity": float(a), "se": float(sa), "elasticity, other variables equal": float(w[0]), "se, others equal": float(s[0]),
                                      "r2 of the limit": r2(z), "r2 of the surroundings": r2(t[SURR]), "floor area / allowed, total": float(v.floor.sum() / v.allowed.sum())}
            print(f"{sample:42s} {k:15s}", {a: round(b, 2) for a, b in out[f"{sample} | {k}"].items()})
    # what do new buildings follow: today's limit, or what stood there before 1961?
    old = d[d.year < 1961].groupby("r9").agg(lot=("lot", "sum"), floor=("floor", "sum"), n=("lot", "size")).query("n >= 5")
    old = np.log(old.floor / old.lot)
    explained = lambda q, y: float(1 - np.var(y - np.column_stack([np.ones(len(y)), q]) @ np.linalg.lstsq(np.column_stack([np.ones(len(y)), q]), y, rcond=None)[0]) / np.var(y))
    metro = m.MASTERPLAN.index("metro station")
    for k in ("1961-1999", "2000-2009", "2010 and later"):
        v = g[k][g[k].index.isin(old.index)]
        i = [row[q] for q in v.index]
        y, z, o, t = np.log(v.floor / v.lot).to_numpy(), np.log(v.allowed / v.lot).to_numpy(), old[v.index].to_numpy(), x.iloc[i][m.MASTERPLAN].to_numpy()
        block = m.b.r6.iloc[i]
        w, s = clustered(np.column_stack([z, o, t]), y, block)
        out[f"new buildings | {k}"] = {"hexagons": len(v), "limit": float(w[0]), "se limit": float(s[0]), "older buildings": float(w[1]), "se older": float(s[1]),
                                       "r2 older buildings and site": explained(np.column_stack([o, t]), y), "r2 with the limit": explained(np.column_stack([z, o, t]), y),
                                       "metro, without the limit": float(clustered(np.column_stack([o, t]), y, block)[0][1 + metro]), "metro, with the limit": float(w[2 + metro]), "se metro": float(s[2 + metro])}
        print("NEW", k, {a: round(b, 2) for a, b in out[f"new buildings | {k}"].items()})
    return out


def cap():
    n = NewYork()
    m, out = n.m, {}
    d = plots()
    d = d[(d.limit > 0) & (d.floor > 0) & (d.year > 1800)]
    d["used"] = d.floor / d.lot / d.limit
    d["era"] = pd.cut(d.year, [1800, 1944, 1960, 1999, 2009, 2030], labels=list(ERAS))
    q = d.groupby("era").apply(lambda g: pd.Series({"plots": len(g), "middle plot, share of limit used": g.used.median(), "plots at 80% or more": (g.used >= .8).mean(),
                                                    "floor area above 105% of today's limit": g.floor[g.used > 1.05].sum() / g.floor.sum()}))
    print(q.round(2).to_string())
    out["plots"] = q.to_dict("index")
    z, r = n.z, n.rows
    for name, names in (("masterplan", m.MASTERPLAN), ("map", m.MAP)):
        p = m.held_out({v: m.terms(v) for v in (0, 8)}, names, 8)            # the tool as it is: learned from all cities, New York's areas hidden
        t = pd.DataFrame({"r8": m.b.r8, "obs": z.floor, "pred": m.to_gfa(p) / 1e4 * m.area, "allowed": z.allowed, "lot": z.lot, "land": m.area})[r]
        s = t.groupby("r8").agg({**{k: "sum" for k in ("obs", "pred", "allowed", "lot", "land")}, "r8": "size"}).rename(columns={"r8": "n"})
        s = s[(s.n >= 5) & (s.obs > 0)]                    # official floor area: the limits are written in it, and the map's level is higher
        s["pred"] *= s.obs.sum() / s.pred.sum()
        err = lambda e: float((e / s.obs - 1).abs().median())
        r2 = lambda e: float(1 - (np.log(e / s.obs) ** 2).sum() / ((np.log(s.obs / s.land) - np.log(s.obs / s.land).mean()) ** 2).sum())
        lower = np.minimum(s.pred, s.allowed.clip(lower=1))
        lower *= s.obs.sum() / lower.sum()
        over = s.pred > s.allowed
        out[name] = {"sites": len(s), "prediction": [err(s.pred), r2(s.pred)], "lower of prediction and limit": [err(lower), r2(lower)],
                     "sites predicted above the limit": float(over.mean()), "there: observed / limit": float(s.obs[over].sum() / s.allowed[over].sum()),
                     "there: observed / predicted": float(s.obs[over].sum() / s.pred[over].sum()), "elsewhere: observed / predicted": float(s.obs[~over].sum() / s.pred[~over].sum()),
                     "sites built above the limit": float((s.obs > s.allowed).mean()), "all: observed / limit": float(s.obs.sum() / s.allowed.sum())}
        gap, room = np.log(s.obs / s.pred), np.log(s.allowed.clip(lower=1) / s.pred)
        out[name]["correlation of the error with room under the limit"] = float(np.corrcoef(gap, room.clip(-2, 3))[0, 1])
        by = pd.qcut(s.allowed / s.pred, 5)
        out[name]["observed / predicted by room under the limit"] = {str(k): [round(float(g.obs.sum() / g.pred.sum()), 2), len(g)] for k, g in s.groupby(by)}
        print(name, json.dumps(out[name], indent=1))
    o = pd.DataFrame({"r8": m.b.r8, "map": m.b.gfa, "official": z.floor})[r].groupby("r8").agg(map=("map", "sum"), official=("official", "sum"), n=("map", "size")).query("n >= 5 and official > 0")
    h = pd.DataFrame({"map": m.b.gfa, "official": z.floor})[r].query("official > 0")
    for unit, v in (("9 ha", h), ("70 ha", o)):
        top = v[v.official >= v.official.quantile(.9)]
        out[f"observed against official floor area, {unit}"] = w = {"units": len(v), "total": float(v["map"].sum()) / float(v.official.sum()), "typical error, same total": float((v["map"] / v["map"].sum() / (v.official / v.official.sum()) - 1).abs().median()),
                                                               "correlation of logs": float(np.corrcoef(np.log(v["map"]), np.log(v.official))[0, 1]), "densest tenth, total": float(top["map"].sum() / top.official.sum())}
        print(unit, w)
    return out


if __name__ == "__main__":
    part, *more = sys.argv[1:]
    r = globals()[part](*more)
    if r is not None:
        (DATA / "out" / f"zoning_{'_'.join([part, *more])}.json").write_text(json.dumps(r, indent=1))
