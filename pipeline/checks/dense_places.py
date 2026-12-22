"""Are very dense places predicted too low, and are the drivers behind them underestimated?

groups    predicted against observed GFA of empty ~70 ha sites, grouped in three ways: by what was built, by what the model predicts,
          and by conditions known beforehand. Grouping by what was built makes any model look too low at the top (Lerch et al. 2017,
          https://doi.org/10.1214/16-STS588), so a perfect model with the same scatter is simulated next to it.
drivers   does each driver go with more GFA in dense places? Regression on the densest quarter by surroundings, by prediction, and
          with every driver allowed to change with the density of the surroundings
form      other ways to fit the same variables: average instead of typical density (Poisson), curves for the surroundings
recorded  is the observation itself the problem? Effects in hexagons with mostly recorded floors against mostly estimated ones, and the
          sites predicted densest, by how their floors are known
quantiles the effect of each driver for places that turn out sparse, usual and dense for their conditions (Koenker and Bassett 1978)

Run: python3 checks/dense_places.py [groups|drivers|quantiles|form|recorded ...]     -> data/out/dense_places_<part>.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m
from config import DATA, SAT_SETS

VERSIONS = {"map": m.MAP, "masterplan": m.MASTERPLAN}
b, city, x = m.b, m.city, {v: m.terms(v) for v in (0, 8)}
FOLDS, CENTRE = m.area_folds(), x[0].centre.to_numpy() > 0


def with_rule(p, w):
    """The masterplan version as used: the average weight of a centre replaced by the premium of the city."""
    gain = np.log1p(pd.read_csv(Path(m.__file__).with_name("centre_rule.csv"), index_col=0).extra_gfa)
    return p + CENTRE * (pd.Series(city).map(gain).to_numpy() - np.array([w[k]["centre"] for k in FOLDS]))


def predictions():
    w = {}
    return {"map": m.held_out(x, m.MAP, 8, FOLDS), "masterplan": with_rule(m.held_out(x, m.MASTERPLAN, 8, FOLDS, w), w), "map, city not seen": m.held_out(x, m.MAP, 8, city)}


def site_table(p):
    s = m.sites(p, "70 ha")
    by = b.groupby("r8")
    add = pd.DataFrame({"metro": by.d_metro_m.min() < 800, "station": np.minimum(by.d_metro_m.min(), by.d_rail_m.min()) < 800, "centre": pd.Series(CENTRE, b.index).groupby(b.r8).max()})
    s = s.join(add, on="site")
    s["o"], s["p"] = np.log(s.obs / s.area), np.log(s.pred / s.area)
    return s


def rank(v, s):
    return v.groupby(s.city).rank(pct=True, method="first")


def ratio(s):
    return {"sites": len(s), "predicted / observed, total": float(s.pred.sum() / s.obs.sum()), "predicted / observed, middle site": float((s.pred / s.obs).median()),
            "denser than predicted, share": float((s.obs > s.pred).mean()), "typical error": float((s.pred / s.obs - 1).abs().median())}


def show(name, r):
    print(f"  {name:58s} {r['sites']:6d} sites | total {r['predicted / observed, total']:.2f} | middle {r['predicted / observed, middle site']:.2f} | denser than predicted {r['denser than predicted, share']:.0%} | error {r['typical error']:.3f}", flush=True)
    return r


def groups():
    out, rng = {}, np.random.default_rng(0)
    for name, p in predictions().items():
        s = site_table(p)
        print(name)
        o, q, c = rank(s.o, s), rank(s.p, s), rank(s.ctx, s)
        pick = {"by what was built: densest tenth": o > .9, "by what was built: densest 5%": o > .95, "by what was built: least dense tenth": o <= .1,
                "by what is predicted: densest tenth": q > .9, "by what is predicted: densest 5%": q > .95, "by what is predicted: densest 1%": q > .99, "by what is predicted: least dense tenth": q <= .1,
                "surroundings: densest tenth": c > .9, "surroundings: densest 5%": c > .95,
                "metro within 800 m": s.metro, "centre": s.centre, "metro and centre": s.metro & s.centre, "metro, centre, densest quarter of surroundings": s.metro & s.centre & (c > .75),
                "centre, least dense half of surroundings": s.centre & (c <= .5), "predicted 25% or more above the surroundings": s.p - s.ctx - (s.p - s.ctx).groupby(s.city).transform("median") > np.log(1.25)}
        out[name] = {k: show(k, ratio(s[i])) for k, i in pick.items()}
        # a perfect model with the same scatter: what would be built is the prediction times a random draw from the real errors of the city
        e, sims = s.o - s.p, []
        for _ in range(20):
            t = s.assign(obs=np.exp(s.p + e.groupby(s.city).transform(lambda v: rng.choice(v - v.mean(), len(v)))) * s.area)
            t["obs"] *= t.groupby("city").pred.transform("sum") / t.groupby("city").obs.transform("sum")
            r = rank(np.log(t.obs / t.area), t)
            sims.append([ratio(t[r > .9])["predicted / observed, total"], ratio(t[r > .9])["predicted / observed, middle site"], ratio(t[r <= .1])["predicted / observed, middle site"]])
        out[name]["a perfect model with the same scatter, by what was built"] = dict(zip(("densest tenth, total", "densest tenth, middle site", "least dense tenth, middle site"), np.mean(sims, axis=0).tolist()))
        print("  perfect model with the same scatter:", out[name]["a perfect model with the same scatter, by what was built"])
        by = pd.DataFrame({"by what is predicted": s[q > .9].groupby("city").apply(lambda g: g.pred.sum() / g.obs.sum()), "by surroundings": s[c > .9].groupby("city").apply(lambda g: g.pred.sum() / g.obs.sum()),
                           "sites": s[q > .9].groupby("city").size()})
        out[name]["densest tenth by city, predicted / observed"] = by.round(3).to_dict("index")
        print(by.round(2).T.to_string())
    return out


def se(X, e, cluster):
    bread = np.linalg.inv(X.T @ X)
    s = pd.DataFrame(X * e[:, None]).groupby(cluster).sum().to_numpy()
    return np.sqrt(np.diag(bread @ (s.T @ s) @ bread) * len(s) / (len(s) - 1))


def table(names, rows, columns=None):
    X, w = m.within(x[0][names], rows), m.fit(x[0], names, rows)
    return pd.DataFrame({"weight": w, "se": se(X, m.within(m.y, rows) - X @ w.to_numpy(), b.r6.to_numpy()[rows])})


def percent(w):
    return pd.Series({k: 100 * np.expm1(v * m.CHANGE[k][1]) for k, v in w.items() if k in m.CHANGE})


def compare(names, one, two, label):
    A, B = table(names, one), table(names, two)
    t = pd.DataFrame({label[0]: percent(A.weight), label[1]: percent(B.weight), "difference / its standard error": ((A.weight - B.weight) / np.hypot(A.se, B.se))[[k for k in names if k in m.CHANGE]]})
    print(t.round(1).to_string(), f"\n  hexagons {one.sum()} / {two.sum()}", flush=True)
    return t.round(3).to_dict("index")


def drivers():
    out = {}
    for name, names in VERSIONS.items():
        ctx = b.ctx0.groupby(city).rank(pct=True).to_numpy()
        pred = pd.Series(m.held_out(x, names, 0, FOLDS)).groupby(city).rank(pct=True).to_numpy()
        print("\n" + name)
        out[name] = {"surroundings": compare(names, ctx > .75, ctx <= .75, ("densest quarter of surroundings", "others")),
                     "prediction": compare(names, pred > .75, pred <= .75, ("highest quarter of predictions", "others"))}
        # each driver may change with the density of the surroundings: does it predict better?
        z = {}
        for v in x:
            c = m.within(x[v][m.SURROUNDINGS])
            z[v] = x[v].assign(**{f"{k} x surroundings": x[v][k] * c for k in names}, **{"dense": np.maximum(c, 0) ** 2})
        for label, extra in {"as in use": [], "drivers change with the surroundings": [f"{k} x surroundings" for k in names if k != m.SURROUNDINGS], "curve for the surroundings": [f"{m.SURROUNDINGS} x surroundings"]}.items():
            p = m.held_out(z, names + extra, 8, FOLDS)
            a, s = m.accuracy(p, "70 ha"), site_table(p)
            q = rank(s.p, s) > .9
            out[name][label] = {"typical error": a["mean"]["median_error"], "r2": a["mean"]["r2"], "densest tenth by prediction, predicted / observed": float(s.pred[q].sum() / s.obs[q].sum()),
                                "densest tenth by what was built, middle site": float((s.pred / s.obs)[rank(s.o, s) > .9].median()), "weights": m.fit(z[0], names + extra)[extra].round(3).to_dict()}
            print(f"  {label:40s}", {k: round(v, 3) if isinstance(v, float) else v for k, v in out[name][label].items()}, flush=True)
    return out


def quantiles():
    import statsmodels.api as sm
    out, keep = {}, np.random.default_rng(0).random(len(b)) < .35
    for name, names in VERSIONS.items():
        r = {q: percent(pd.Series(sm.QuantReg(m.within(m.y)[keep], sm.add_constant(m.within(x[0][names])[keep])).fit(q=q, max_iter=2000).params[1:], names)) for q in (.25, .5, .75, .9)}
        t = pd.DataFrame(r)
        out[name] = t.round(2).to_dict("index")
        print(name, "\n", t.round(1).to_string(), flush=True)
    return out


def poisson(X, gfa, group, rounds=60):
    """Poisson pseudo-maximum likelihood with city levels: fits the average GFA, not the typical one (Santos Silva and Tenreyro 2006)."""
    w = np.zeros(X.shape[1])
    for _ in range(rounds):
        mu = np.exp(X @ w)
        mu *= (np.bincount(group, gfa) / np.bincount(group, mu))[group]
        z = X @ w + (gfa - mu) / mu
        total = np.bincount(group, mu)
        centred = np.column_stack([v - (np.bincount(group, mu * v) / total)[group] for v in (*X.T, z)])
        new = np.linalg.lstsq(centred[:, :-1] * np.sqrt(mu)[:, None], centred[:, -1] * np.sqrt(mu), rcond=None)[0]
        if np.abs(new - w).max() < 1e-7:
            break
        w = w + .5 * (new - w) if _ < 3 else new
    return w


def form():
    out, group = {}, pd.factorize(city)[0]
    fsi = np.exp(m.y.to_numpy())
    for name, names in VERSIONS.items():
        p = np.zeros(len(b))
        for k in range(m.FOLDS):
            t = FOLDS != k
            p[~t] = x[8].loc[~t, names].to_numpy() @ poisson(x[0].loc[t, names].to_numpy(), fsi[t], group[t])
        for label, q in {"least squares on logarithms (in use)": m.held_out(x, names, 8, FOLDS), "Poisson": p}.items():
            a, s = m.accuracy(q, "70 ha"), site_table(q)
            top = rank(s.p, s) > .9
            out[f"{name}, {label}"] = r = {"typical error": a["mean"]["median_error"], "r2": a["mean"]["r2"], "densest tenth by prediction, predicted / observed": float(s.pred[top].sum() / s.obs[top].sum()),
                                           "densest tenth by what was built, middle site": float((s.pred / s.obs)[rank(s.o, s) > .9].median())}
            print(f"{name}, {label}", {k: round(v, 3) for k, v in r.items()}, flush=True)
        w = poisson(x[0][names].to_numpy(), fsi, group)
        t = pd.DataFrame({"in use": percent(m.fit(x[0], names)), "Poisson": percent(pd.Series(w, names))})
        out[f"{name}, effects in %"] = t.round(2).to_dict("index")
        print(t.round(1).to_string(), flush=True)
    return out


def recorded():
    f = []
    for s in SAT_SETS:
        t = pd.read_parquet(DATA / f"raw_{s}" / "floor_features.parquet", columns=["A", "count", "height", "inside", "r9"])
        gfa = t.A * pd.read_parquet(DATA / f"raw_{s}" / "storeys.parquet").storeys.to_numpy()
        f.append(pd.DataFrame({"r9": t.r9, "gfa": gfa, "rec": gfa * ((t["count"] > 0) | (t.height > 0))})[t.inside].groupby("r9").sum())
    f = pd.concat(f)
    official = ["amsterdam", "rotterdam", "den_haag", "utrecht"]
    share = b.r9.map(f.rec / f.gfa)
    share[b.city.isin(official)] = np.nan
    # within the same cities: those with enough hexagons of both kinds
    hi, lo = (share >= .6).to_numpy(), (share < .4).to_numpy()
    n = pd.DataFrame({"hi": hi, "lo": lo}).groupby(city).sum()
    both = np.isin(city, n.index[(n.hi >= 300) & (n.lo >= 300)])
    print("cities with both kinds:", list(n.index[(n.hi >= 300) & (n.lo >= 300)]))
    out = {name: compare(names, hi & both, lo & both, ("mostly recorded floors", "mostly estimated floors")) for name, names in VERSIONS.items()}
    site = f.groupby(b.drop_duplicates("r9").set_index("r9").r8.reindex(f.index)).sum()
    for name, p in predictions().items():
        s = site_table(p)
        known = s.site.map(site.rec / site.gfa).where(~s.city.isin(official), 1)
        s = s.assign(floors=np.select([known >= .6, known < .4], ["recorded", "estimated"], "between"))[rank(s.p, s) > .9]
        t = s.groupby(["city", "floors"]).agg(sites=("obs", "size"), pred=("pred", "sum"), obs=("obs", "sum"))
        t["ratio"] = t.pred / t.obs
        out[f"{name}, densest tenth by prediction"] = {k: t[k].unstack().round(3).to_dict("index") for k in ("ratio", "sites")}
        print(f"\n{name}: predicted / observed in the tenth of sites predicted densest, by how floors are known\n", t[["ratio", "sites"]].unstack().round(2).to_string())
    return out


if __name__ == "__main__":
    out = {}
    for name in sys.argv[1:] or ("groups", "drivers", "quantiles", "form", "recorded"):
        out[name] = globals()[name]()
        (m.OUT / f"dense_places_{name}.json").write_text(json.dumps(out[name], indent=1))
