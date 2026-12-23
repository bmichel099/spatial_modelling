"""What a reviewer of the model would ask for. All on log GFA per hectare with the average of the city removed, 24 cities.

describe    descriptive statistics, correlations between the causes, shape of the dependent variable
steps       every coefficient of the three steps, with standard errors that ignore clustering, allow for ~36 km2 areas, ~250 km2 areas and
            whole cities
residuals   what is left: spatial autocorrelation (Moran's I) by distance, spread by predicted density, and the correction from logs to m2
lag         the density of the surroundings is itself an outcome: estimates without it, and with it instrumented by the causes further away
            (spatial two-stage least squares, Kelejian and Prucha 1998); and all causes in one step
stability   how strong would something unmeasured have to be to explain an effect away? (Oster 2019)
sample      other thresholds for "built" (by the coverage of the place, which is part of the outcome, and by that of its surroundings), one
            city left out at a time, only places where floors are recorded, ~70 ha units
dense       are very dense places predicted too low? Sites picked by what was built (which makes any model look too low) and by what is
            predicted, next to a perfect model with the same scatter
settings    how fast closeness to a station fades (halved, doubled), and the ring that counts as surroundings

Run: python3 checks/econometrics.py describe | steps | residuals | lag | stability | sample | dense | settings     -> data/out/econometrics_<part>.json
About a minute each.
"""
import json
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from scipy import sparse, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m
from base import OUT, SET_OF, area, around, b, city, over_cities, to_gfa, y

FIRST = [k for k in m.CAUSES if k not in m.BROAD]
CONTROLS = [*(f"{k}, around" for k in m.LOCAL), "density, around"]
SIZE = pd.Series({k: v for k, (_, v) in m.CHANGE.items()})
pc = lambda v: np.round(100 * np.expm1(v), 1)
x = m.table(0)
sets = np.array([SET_OF[k] for k in city])


class Units(m.Sums):
    """Sums for other units or rows than all hexagons."""

    def __init__(self, z, of_city, of_area):
        part = pd.DataFrame({"city": np.asarray(of_city), "r6": np.asarray(of_area)}).groupby(["city", "r6"]).indices
        z = z if isinstance(z, pd.DataFrame) else pd.DataFrame(z)
        self.names, v = list(z), z.to_numpy(float)
        self.city, self.r6 = np.array([k for k, _ in part]), np.array([k for _, k in part])
        self.n = np.array([len(i) for i in part.values()], float)
        self.s, self.zz = np.stack([v[i].sum(axis=0) for i in part.values()]), np.stack([v[i].T @ v[i] for i in part.values()])


def draws(sums, unit, n=500):
    """Weights per area for bootstrap samples that redraw whole units: areas within each city, or whole cities."""
    rng = np.random.default_rng(0)
    within = np.array([SET_OF[k] for k in sums.city]) if unit != "city" else np.zeros(len(sums.n))
    of = {"r6": np.arange(len(sums.n)), "r5": pd.factorize(pd.Series(sums.city) + [h3.cell_to_parent(k, 5) for k in sums.r6])[0], "city": pd.factorize(np.array([SET_OF[k] for k in sums.city]))[0]}[unit]
    groups = [np.unique(of[within == k]) for k in np.unique(within)]
    for _ in range(n):
        times = np.zeros(of.max() + 1)
        for g in groups:
            times[g] = np.bincount(rng.integers(len(g), size=len(g)), minlength=len(g))
        yield times[of]


def effect(w):
    k = [k for k in SIZE.index if k in w.index]
    return pc(w[k] * SIZE[k])


def describe():
    raw = pd.DataFrame({"GFA, m2 per ha": b.gfa / area * 1e4, "building coverage, %": 100 * b.gsi, "minutes by car to the main centre": b.t_main,
                        "jobs within 15 min by car, relative to the city average": b.jobs_15 / m.city_mean(b.jobs_15),
                        "km to the nearest secondary centre": b.r9.map(pd.read_parquet(OUT / "secondary_centres.parquet").set_index("r9").secondary_km),
                        "m on foot to a train or metro station": b[["d_rail_m", "d_metro_m"]].min(axis=1), "m on foot to a tram stop": b.d_tram_m, "stops within 800 m": b.stops_800,
                        "junctions within 800 m": b.node_density_800, "in a centre, %": 100 * m.OWN.centre})
    q = raw.describe(percentiles=[.1, .5, .9]).T.drop(columns=["min", "max"])
    print(q.round(1).to_string())
    c = x[m.CAUSES + ["density"]].corr()
    print(c.round(2).to_string())
    out = {"table": q.to_dict("index"), "correlations": c.to_dict(), "within-city sd of log GFA": float(x.density.std()), "share of variance of log GFA between cities": float(1 - x.density.var() / y.var()),
           "skew of GFA": float(stats.skew(b.gfa / area)), "skew of log GFA": float(stats.skew(x.density)), "excess kurtosis of log GFA": float(stats.kurtosis(x.density)),
           "hexagons per city": b.groupby("city").size().to_dict(), "areas of 36 km2": int(b.groupby(["city", "r6"]).ngroups), "sites of 70 ha with 5 or more built hexagons": int((b.groupby(["city", "r8"]).size() >= 5).sum()),
           "stations at the 5 km cap, %": float(100 * (raw["m on foot to a train or metro station"] >= 4999).mean()), "tram cities": sorted(b.city[b.d_tram_m < 5000].unique())}
    print({k: v for k, v in out.items() if k not in ("table", "correlations")})
    return out


def steps():
    sums = m.Sums(x)
    g = sums.within()
    w = m.solve(g)
    full = lambda g: m.least_squares(g, "density", [*FIRST, *CONTROLS])

    def all_of(g):
        s, e = m.solve(g), full(g)
        return pd.concat([e, s[m.BROAD], s[[m.Q]]])

    t = pd.DataFrame({"weight": all_of(g)})
    for unit in ("r6", "r5", "city"):
        d = pd.DataFrame([all_of(sums.within(k)) for k in draws(sums, unit)])
        t[f"se {unit}"] = d.std()
        t[f"low {unit}"], t[f"high {unit}"] = d.quantile(.025), d.quantile(.975)
    # step 1 and 2 as if hexagons were independent
    X = x[[*FIRST, *CONTROLS]].to_numpy()
    u1 = x.density.to_numpy() - X @ full(g).to_numpy()
    left = x.density - x[FIRST] @ w[FIRST]
    u2 = left.to_numpy() - x[m.BROAD].to_numpy() @ w[m.BROAD].to_numpy()
    se = lambda X, u: np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (u @ u) / (len(u) - X.shape[1] - 24))
    t["se independent"] = pd.concat([pd.Series(se(X, u1), [*FIRST, *CONTROLS]), pd.Series(se(x[m.BROAD].to_numpy(), u2), m.BROAD)])
    r2 = lambda u, v: float(1 - (u @ u) / (v @ v))
    p = m.parts(x, w)
    v = x.density.to_numpy()
    out = {"table": t.to_dict("index"), "hexagons": len(b), "areas": len(sums.n), "R2 step 1": r2(u1, v), "R2 step 2, of what step 1 leaves": r2(u2, left.to_numpy()),
           "R2 causes, in sample": r2(v - p[m.CAUSES].sum(axis=1).to_numpy(), v), "R2 all, in sample": r2(v - p.sum(axis=1).to_numpy(), v),
           "areas r5": len({(c, h3.cell_to_parent(k, 5)) for c, k in zip(sums.city, sums.r6)})}
    ef = pd.DataFrame({"effect": effect(t.weight)} | {f"{e} {u}": effect(t[f"{e} {u}"]) for u in ("r6", "r5", "city") for e in ("low", "high")})
    print(t.round(4).to_string(), ef.to_string(), {k: v for k, v in out.items() if k != "table"}, sep="\n")
    return out | {"effects": ef.to_dict("index")}


def ring_matrix(k):
    row = {c: i for i, c in enumerate(b.r9)}
    pairs = [(i, row[z]) for i, c in enumerate(b.r9) for z in h3.grid_ring(c, k) if z in row]
    i, j = np.array(pairs).T
    return sparse.csr_matrix((np.ones(len(i)), (i, j)), shape=(len(b),) * 2)


def residuals():
    p = m.held_out({0: x}, m.Sums(x))
    left = {"density itself": x.density, "after the causes": x.density - p[m.CAUSES].sum(axis=1), "after the full model": x.density - p.sum(axis=1)}
    left = {k: (v - v.groupby(city).transform("mean")).to_numpy() for k, v in left.items()}
    moran = {}
    for k in (1, 2, 3, 6, 10):
        W = ring_matrix(k)
        n = np.asarray(W.sum(axis=1)).ravel()
        some = n > 0
        for name, v in left.items():
            moran.setdefault(name, {})[k] = float((v[some] * (W @ v)[some] / n[some]).sum() / (v[some] ** 2).sum())
    print(pd.DataFrame(moran).round(3).to_string())
    u, fit = left["after the full model"], p.sum(axis=1)
    tenth = fit.groupby(city).rank(pct=True).mul(10).clip(upper=9.999).astype(int)
    spread = pd.Series(u).groupby(tenth).std()
    print("sd of the residual by tenth of predicted density", spread.round(3).tolist())
    scale = pd.Series(to_gfa(fit) / 1e4 / np.exp(fit) / np.exp(m.LEVEL.density)).groupby(city).first()
    out = {"moran by ring": moran, "sd by tenth of prediction": spread.tolist(), "sd of residual": float(u.std()), "skew": float(stats.skew(u)), "excess kurtosis": float(stats.kurtosis(u)),
           "log to level factor per city": scale.to_dict(), "smearing factor, average": over_cities(scale), "smearing by Duan, average": over_cities(pd.Series(np.exp(u)).groupby(city).mean())}
    print({k: v for k, v in out.items() if k != "moran by ring"})
    return out


def lag():
    z = x.copy()
    further = [f"{k}, further" for k in [*m.LOCAL, "centre"]]
    z[further] = np.column_stack([around(z[f"{k}, around"]) for k in [*m.LOCAL, "centre"]])
    z[[f"{k}, further" for k in m.BROAD]] = np.column_stack([around(z[f"{k}, around"]) for k in m.BROAD])
    sums = Units(z, city, b.r6)
    own, around_x = [*m.CAUSES], [f"{k}, around" for k in m.CAUSES]
    specs = {"in use (step 1)": ([*FIRST, *CONTROLS], None), "without the density of the surroundings": ([*FIRST, *CONTROLS[:-1]], None),
             "without any surroundings": (FIRST, None), "all eight causes in one step, own and around": ([*own, *around_x, "density, around"], None),
             "the same, density of the surroundings instrumented": ([*own, *around_x, "density, around"], [*further, *(f"{k}, further" for k in m.BROAD)])}

    def fit(g, names, instruments):
        if instruments is None:
            return m.least_squares(g, "density", names)
        exog = [k for k in names if k != "density, around"]
        zn = [*exog, *instruments]
        first = np.linalg.lstsq(g.loc[zn, zn].to_numpy(), g.loc[zn, names].to_numpy(), rcond=None)[0]
        A = g.loc[names, zn].to_numpy() @ first
        return pd.Series(np.linalg.solve(A, first.T @ g.loc[zn, "density"].to_numpy()), names)

    out = {}
    for name, (names, inst) in specs.items():
        w = fit(sums.within(), names, inst)
        d = pd.DataFrame([fit(sums.within(k), names, inst) for k in draws(sums, "r6", 200)])
        keep = [k for k in w.index if k in SIZE.index]
        out[name] = {"effects": effect(w).to_dict(), "low": effect(d.quantile(.025)).to_dict(), "high": effect(d.quantile(.975)).to_dict(), "weight of the density around": float(w.get("density, around", np.nan)), "its se": float(d["density, around"].std()) if "density, around" in d else None}
        print(name, {k: (out[name]["effects"][k], out[name]["low"][k], out[name]["high"][k]) for k in keep}, "| density around", round(out[name]["weight of the density around"], 3), out[name]["its se"])
    # strength of the instruments: what they add to explaining the density of the surroundings, F with ~36 km2 clusters by bootstrap
    names, inst = specs["the same, density of the surroundings instrumented"]
    exog = [k for k in names if k != "density, around"]
    g = sums.within()
    rss = lambda k: g.loc["density, around", "density, around"] - g.loc["density, around", k] @ m.least_squares(g, "density, around", k)
    a = m.least_squares(g, "density, around", [*exog, *inst])[inst]
    V = pd.DataFrame([m.least_squares(sums.within(k), "density, around", [*exog, *inst])[inst] for k in draws(sums, "r6", 300)]).cov()
    out["instruments"] = {"partial R2": float(1 - rss([*exog, *inst]) / rss(exog)), "F with clusters": float(a @ np.linalg.solve(V, a) / len(inst))}
    print(out["instruments"])
    return out


def stability():
    """Oster (2019), with the usual approximation: the strength of selection on unmeasured things, relative to the measured ones, that would
    bring an effect to zero if everything measurable explained 1.3 times as much as now."""
    g = m.Sums(x).within()
    r2 = lambda names: float(g.loc["density", names] @ m.least_squares(g, "density", names) / g.loc["density", "density"])
    long, out = [*FIRST, *CONTROLS], {}
    for k in FIRST:
        short = [k]
        b0, b1, r0, r1 = m.least_squares(g, "density", short)[k], m.least_squares(g, "density", long)[k], r2(short), r2(long)
        top = min(1, 1.3 * r1)
        out[k] = {"alone, %": float(pc(b0 * SIZE[k])), "in the model, %": float(pc(b1 * SIZE[k])), "R2 alone": r0, "R2 model": r1, "delta": float(b1 * (r1 - r0) / ((b0 - b1) * (top - r1))),
                  "effect if unmeasured = measured, %": float(pc(SIZE[k] * (b1 - (b0 - b1) * (top - r1) / (r1 - r0))))}
        print(k, {q: round(v, 3) for q, v in out[k].items()})
    return out


def recorded_share():
    from config import DATA, SETS
    per = []
    for s in SETS:
        f = pd.read_parquet(DATA / f"raw_{s}" / "floor_features.parquet", columns=["A", "count", "height", "inside", "r9"])
        f["gfa"] = f.A * pd.read_parquet(DATA / f"raw_{s}" / "storeys.parquet").storeys.to_numpy()
        f["recorded"] = f.gfa * ((f["count"] > 0) | (f.height > 0))
        per.append(f[f.inside].groupby("r9")[["gfa", "recorded"]].sum())
    g = pd.concat(per)
    g.index = [k if isinstance(k, str) else h3.int_to_str(int(k)) for k in g.index]
    g = g.groupby(level=0).sum()
    return b.r9.map(g.recorded / g.gfa).fillna(0)


def sample():
    out, fit = {}, lambda rows: effect(m.solve(Units(x[rows], city[rows], b.r6[rows]).within()))

    def add(name, e, n):
        out[name] = {"units": int(n)} | e.to_dict()
        print(f"{name:52s} {int(n):7d}", e.to_dict(), flush=True)

    every = np.ones(len(b), bool)
    add("all built hexagons (the model)", fit(every), len(b))
    for t in (.10, .15, .20):
        add(f"coverage above {t:.0%}", fit((b.gsi > t).to_numpy()), (b.gsi > t).sum())
    next_door = around(b.gsi)
    for t in (.10, .15, .20):
        add(f"coverage of the surroundings above {t:.0%}", fit(next_door > t), (next_door > t).sum())
    r = recorded_share()
    add("half or more of GFA from recorded floors", fit((r >= .5).to_numpy()), (r >= .5).sum())
    add("less than half", fit((r < .5).to_numpy()), (r < .5).sum())
    third = b.groupby("city").t_main.rank(pct=True).fillna(.5)
    add("nearest half to the main centre", fit((third <= .5).to_numpy()), (third <= .5).sum())
    add("furthest half", fit((third > .5).to_numpy()), (third > .5).sum())
    one = pd.DataFrame({k: fit(sets != k) for k in np.unique(sets)})
    out["one city left out at a time"] = {"lowest": one.min(axis=1).to_dict(), "which lowest": one.idxmin(axis=1).to_dict(), "highest": one.max(axis=1).to_dict(), "which highest": one.idxmax(axis=1).to_dict()}
    print(pd.DataFrame(out["one city left out at a time"]).to_string())
    # ~70 ha units: density of the whole site, averages of the causes, surroundings outside the site
    x8, big = m.table(8), pd.DataFrame({"city": city, "r8": b.r8})
    z = (x8 + 0).groupby([big.city, big.r8]).mean()
    s = pd.DataFrame({"gfa": b.gfa, "area": area, "n": 1}).groupby([big.city, big.r8]).sum()
    z["density"] = np.log(s.gfa / s.area)
    z = z[s.n >= 5]
    add("units of ~70 ha", effect(m.solve(Units(z.reset_index(drop=True), z.index.get_level_values(0), [h3.cell_to_parent(k, 6) for k in z.index.get_level_values(1)]).within())), len(z))
    return out


def dense():
    """Picking sites by their outcome makes any model look too low at the top; picking them by the prediction does not."""
    import base
    s = base.sites(m.held_out({8: m.table(8)}, m.Sums(x), 8).sum(axis=1), "70 ha")
    s["o"], s["p"] = np.log(s.obs / s.area), np.log(s.pred / s.area)
    rank = lambda v: v.groupby(s.city).rank(pct=True, method="first")
    centre = s.site.map(pd.read_parquet(OUT / "centres.parquet").set_index("r8").centre).astype(bool)

    def ratio(t):
        return {"sites": len(t), "GFA, predicted / observed": over_cities(t.groupby("city").pred.sum() / t.groupby("city").obs.sum()), "middle site": over_cities((t.pred / t.obs).groupby(t.city).median())}

    o, q, c, out, rng, e, sims = rank(s.o), rank(s.p), rank(s.ctx), {}, np.random.default_rng(0), s.o - s.p, []
    for name, i in {"built densest, tenth": o > .9, "predicted densest, tenth": q > .9, "predicted densest, 5%": q > .95, "predicted densest, 1%": q > .99, "densest surroundings, tenth": c > .9, "centres": centre,
                    "centres in the densest quarter of surroundings": centre & (c > .75), "centres in the least dense half of surroundings": centre & (c <= .5)}.items():
        out[name] = ratio(s[i])
    for _ in range(20):                                    # what would be built if the prediction were right on average, with the scatter of the city
        t = s.assign(obs=np.exp(s.p + e.groupby(s.city).transform(lambda v: rng.choice(v - v.mean(), len(v)))) * s.area)
        t["obs"] *= t.groupby("city").pred.transform("sum") / t.groupby("city").obs.transform("sum")
        sims.append(list(ratio(t[rank(np.log(t.obs / t.area)) > .9].copy()).values()))
    out["a perfect model with the same scatter: built densest, tenth"] = dict(zip(ratio(s), np.mean(sims, axis=0)))
    print(pd.DataFrame(out).T.round(2).to_string())
    return out


def settings():
    from scipy.spatial import cKDTree
    import base
    out, own = {}, m.OWN.copy()

    def run(name, km=1.):
        m.OWN = own.copy()
        if km != 1.:
            rail = np.zeros(len(b))
            for k, folder in base.FOLDERS.items():
                st = pd.read_parquet(folder / "stations_network.parquet").query("open")
                i = np.flatnonzero(b.city.map(SET_OF) == k)
                d, j = cKDTree(st[["x", "y"]]).query(b.loc[i, ["x", "y"]], k=min(8, len(st)))
                rail[i] = (base.near(m.WALK * d, km) * np.log1p(st.reach.to_numpy()[j])).max(axis=1)
            m.OWN["rail station"], m.OWN["tram stop"] = rail, base.near(b.d_tram_m, km)
        m.LEVEL = m.OWN.groupby(city).transform("mean")
        z = m.table(0)
        w = m.solve(m.Sums(z).within())
        size = SIZE.copy()
        size["rail station"], size["tram stop"] = ((base.near(400, km) - base.near(5000, km)) * k for k in (np.log(41), 1))
        p = m.held_out({0: z, 8: m.table(8)}, m.Sums(z), 8)
        a, c = base.accuracy(p.sum(axis=1), "70 ha")["mean"], base.accuracy(p[m.CAUSES].sum(axis=1), "70 ha")["mean"]
        out[name] = {"effects": pc(w[SIZE.index] * size).to_dict(), "typical error, 70 ha": a["median_error"], "R2": a["r2"], "R2 causes alone": c["r2"]}
        print(name, {k: round(v, 3) if not isinstance(v, dict) else v for k, v in out[name].items()}, flush=True)

    run("in use: closeness falls to 37% at 1 km")
    run("at 0.5 km", .5)
    run("at 2 km", 2.)
    m.OWN, m.LEVEL = own, own.groupby(city).transform("mean")
    row = {k: i for i, k in enumerate(b.r9)}
    for name, rings in (("surroundings 0.3-1.0 km", (1, 2, 3)), ("surroundings 0.9-1.7 km", (3, 4, 5)), ("surroundings 1.2-2.4 km", (4, 5, 6, 7))):
        W = sum(ring_matrix(k) for k in rings)
        n = np.asarray(W.sum(axis=1)).ravel()
        z = x.copy()
        far = (W @ x[[*m.CAUSES, "density"]].to_numpy()) / np.maximum(n, 1)[:, None]                 # x is relative to the city: 0 = average where nothing is around
        z[m.AROUND] = far
        w = m.solve(m.Sums(z).within())
        p = m.held_out({0: z}, m.Sums(z), 0)
        a = base.accuracy(p.sum(axis=1), "9 ha")["mean"]
        out[name] = {"effects": effect(w).to_dict(), "typical error, 9 ha": a["median_error"], "R2": a["r2"]}
        print(name, {k: round(v, 3) if not isinstance(v, dict) else v for k, v in out[name].items()}, flush=True)
    return out


if __name__ == "__main__":
    for part in sys.argv[1:]:
        (OUT / f"econometrics_{part}.json").write_text(json.dumps(globals()[part](), indent=1, default=float))
