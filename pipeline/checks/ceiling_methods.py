"""What should replace one fixed factor as the ceiling? Published methods compared on the ~70 ha sites, treated as empty.

A ceiling is the density that one comparable place in ten exceeds. "Comparable" is what the methods treat differently:
  fixed factor      predicted GFA x one number for every place (the 1.35 first proposed)
  city factor       one number per city, from the city's other areas (for a new city: from all cities)
  linear            quantile regression on the conditions of the place (Koenker & Bassett 1978), the standard method for limits
                    when some limiting factors are not measured (Cade, Terrell & Schroeder 1999)
  trees             the same with trees, free of a functional form
  ... calibrated    corrected on places left out of the fit so that the promised share holds (conformalized quantile
                    regression, Romano, Patterson & Candes 2019), per city where the city is known
Judged on places in areas (or cities) never used: is the ceiling exceeded by 10% of places in every city and every kind of
place, and how close is it to what is built (pinball loss)?      Also: does a stochastic frontier suit the data (skewness)?
A last test adds "is a centre" (centres.py) to the conditions, as a masterplan could declare it.
Run (after ceiling.py fit): python3 checks/ceiling_methods.py areas | city | frontier | effects   -> data/out/ceiling_methods_<how>.json
"""
import json
import sys
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model_v20 as m
from ceiling import built_since_2000, pinball

warnings.filterwarnings("ignore")
Q = .9
CONDITIONS = ["density rank", "station", "metro", "amenities", "amenities vs around", "streets", "main roads", "jobs", "centre distance", "new"]


def table(how, size="70 ha"):
    t = pd.read_parquet(m.OUT / "ceiling_sites.parquet")
    t = t[(t.how == how) & (t["size"] == size)].set_index("site")
    b = m.b
    near = lambda k: np.exp(-b[k].clip(0, 5000) / 1000)                                     # 1 at the station, 0 far away
    x = pd.DataFrame({"r8": b.r8, "station": np.maximum(near("d_rail_m"), near("d_metro_m")), "metro": near("d_metro_m"), "amenities": b.amen, "amenities vs around": b.dif8_amen,
                      "streets": b.integ_800, "main roads": b.main_road_800, "jobs": b.rel_cma_car, "centre distance": b.rel_d_centre}).groupby("r8").mean()
    print("missing conditions, set to the average:", x.isna().sum()[lambda v: v > 0].to_dict())
    t = t.join(x.fillna(x.mean())).assign(new=built_since_2000().reindex(t.index).fillna(False).astype(float))
    t["density rank"] = (t.model / t.area).groupby(t.city).rank(pct=True)
    for k in CONDITIONS[1:-1]:
        t[k] = (t[k] - t[k].mean()) / t[k].std()
    t["centre"] = pd.read_parquet(m.OUT / "centres.parquet").set_index("r8").centre.reindex(t.index).fillna(False).astype(float)
    t["r"], t["part"] = np.log(t.obs / t.model), t.fold % 5
    return t


def linear(x, y, q=Q, names=CONDITIONS):
    X = lambda v: np.c_[np.ones(len(v)), v[names], v["density rank"] ** 2]
    beta = sm.QuantReg(y.to_numpy(), X(x)).fit(q=q, max_iter=300, p_tol=1e-4).params
    return lambda v: X(v) @ beta


def linear_centre(x, y, q=Q):
    return linear(x, y, q, [*CONDITIONS, "centre"])


def trees(x, y, q=Q):
    g = lgb.LGBMRegressor(objective="quantile", alpha=q, learning_rate=.04, n_estimators=120, num_leaves=8, min_child_samples=150, reg_lambda=5, verbose=-1, n_jobs=2).fit(x[CONDITIONS], y)
    return lambda v: g.predict(v[CONDITIONS])


def constant(x, y, q=Q):
    return lambda v, a=y.quantile(q): np.full(len(v), a)


def ceilings(t, fit, calibrate, own_city):
    """Log factor per place. Fit without the place's own part; corrected on the other parts, each predicted without itself."""
    out = pd.Series(0., index=t.index)
    for k in range(5):
        test, rest = t[t.part == k], t[t.part != k]
        out[test.index] = fit(rest, rest.r)(test)
        if calibrate:
            miss = pd.concat([pd.Series(rest.r[rest.part == j] - fit(rest[rest.part != j], rest.r[rest.part != j])(rest[rest.part == j]), index=rest.index[rest.part == j]) for j in set(rest.part)])
            add = miss.groupby(rest.city).quantile(Q) if own_city else pd.Series(dtype=float)
            out[test.index] += test.city.map(add).astype(float).fillna(miss.quantile(Q)).to_numpy()
    return out


def frontier(t):
    """A stochastic frontier needs residuals skewed towards low values (places held below what they could be)."""
    s = t.r.groupby(t.city).agg(lambda v: float(((v - v.mean()) ** 3).mean() / v.std() ** 3))
    print("skewness of log(observed / predicted): all", round(float(t.r.skew()), 2), "|", s.round(2).to_dict())
    return {"all": float(t.r.skew()), "by city": s.round(3).to_dict(), "cities with the required sign": int((s < 0).sum())}


def effects(t, runs=40):
    """What raises the ceiling over the predicted GFA: linear quantile regression on all sites, 90% interval over ~36 km2 areas."""
    names = [*CONDITIONS, "centre"]
    X = lambda v: np.c_[np.ones(len(v)), v[names], v["density rank"] ** 2]
    fit = lambda v: sm.QuantReg(v.r.to_numpy(), X(v)).fit(q=Q, max_iter=200, p_tol=1e-3).params
    area = {k: g for k, g in t.groupby("block")}
    rng, names_out = np.random.default_rng(0), ["constant", *names, "density rank squared"]
    many = np.array([fit(pd.concat([area[k] for k in rng.choice(list(area), len(area))])) for _ in range(runs)])
    out = {k: [round(float(v), 3) for v in (a, lo, hi)] for k, a, lo, hi in zip(names_out, fit(t), *np.quantile(many, [.05, .95], axis=0))}
    for k, v in out.items():
        print(f"{k:22s} {v[0]:+.3f}  [{v[1]:+.3f}, {v[2]:+.3f}]")
    return out


if __name__ == "__main__":
    how = sys.argv[1]
    t = table({"city": "new city"}.get(how, "areas"))
    if how == "frontier":
        (m.OUT / "ceiling_frontier.json").write_text(json.dumps(frontier(t), indent=1))
        sys.exit()
    if how == "effects":
        (m.OUT / "ceiling_effects.json").write_text(json.dumps(effects(t), indent=1))
        sys.exit()
    known = how == "areas"
    runs = {"fixed factor": (constant, False), "linear": (linear, False), "trees": (trees, False), "linear, calibrated": (linear, True), "trees, calibrated": (trees, True), "linear, calibrated, centre declared": (linear_centre, True)}
    if known:
        runs["city factor"] = (constant, True)
    centre = t.centre == 1
    b = m.b.groupby("r8")[["d_rail_m", "d_metro_m"]].min().reindex(t.index).min(axis=1) < 800
    low = t.ctx.groupby(t.city).rank(pct=True) <= .5
    groups = {"centres": centre, "centres, low density around": centre & low, "station within 800 m": b, "built after 2000": t.new == 1, "low density around": low, "dense around": ~low,
              "least dense fifth": t["density rank"] <= .2, "densest fifth": t["density rank"] > .8}
    out = {}
    for name, (fit, cal) in runs.items():
        f = ceilings(t, fit, cal, known)
        above = t.r > f
        by, g = above.groupby(t.city).mean(), {k: round(float(above[i].mean()), 3) for k, i in groups.items()}
        fac = np.exp(f)
        out[name] = {"above": float(above.mean()), "by city": by.round(3).to_dict(), "average miss by city": float((by - .1).abs().mean()), "by group": g, "average miss by group": float(np.mean([abs(v - .1) for v in g.values()])),
                     "pinball": pinball(t, t.model * fac), "factor 10/50/90%": np.quantile(fac, [.1, .5, .9]).round(2).tolist(), "factor by city": fac.groupby(t.city).median().round(2).to_dict(),
                     "factor by group": {k: round(float(fac[i].median()), 2) for k, i in groups.items()}}
        print(f"{name:20s} above {above.mean():5.1%} | cities {by.min():.0%} ({by.idxmin()}) to {by.max():.0%} ({by.idxmax()}), average miss {out[name]['average miss by city']:.1%} | groups {min(g.values()):.0%} to {max(g.values()):.0%} ({max(g, key=g.get)}), "
              f"miss {out[name]['average miss by group']:.1%} | loss {out[name]['pinball']:.4f} | factor {out[name]['factor 10/50/90%']}", flush=True)
        if name.startswith("linear, calibrated"):
            print("     factor by city", out[name]["factor by city"], "| by group", out[name]["factor by group"], "| above by group", g)
            times = {k: round(float((t.model * fac / t.surroundings)[i].median()), 2) for k, i in ({"all": t.r > -9, "not centres": ~centre} | groups).items()}
            out[name]["ceiling over surroundings"] = times
            print("     ceiling as a multiple of the density around:", times, "| sites", {k: int(i.sum()) for k, i in groups.items()})
            keep = t.assign(factor=fac)[["city", "factor", "density rank"]]
            print("     largest and smallest within a city (10-90%):", keep.groupby("city").factor.quantile([.1, .9]).unstack().round(2).T.to_dict("list"))
    (m.OUT / f"ceiling_methods_{how}.json").write_text(json.dumps(out, indent=1))
