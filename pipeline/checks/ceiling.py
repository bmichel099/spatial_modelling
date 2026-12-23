"""One evidence-based ceiling for a site instead of two predictions?

Ceiling = predicted GFA x a factor, so that only one in ten comparable places is denser. The factor is learned from places
other than those tested (other areas, or other cities), always with sites treated as empty.

part "fit"      out-of-area and out-of-city predictions per site for three sizes, with and without amenities, and the site
                "working as a centre" (typical conditions of its city's centres). About 3 minutes
part "test"     is it exceeded by one place in ten, everywhere? By city, centres, new neighbourhoods, stations, surroundings;
                fixed factor against a flexible one (quantile trees); against the "working as a centre" prediction
Run: python3 checks/ceiling.py fit; python3 checks/ceiling.py test      -> data/out/ceiling_sites.parquet, ceiling.json
"""
import json
import multiprocessing as mp
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import centres
import model_v20 as m
import tree_model as tm

b, city = m.b, m.city
NO_AMEN = [k for k in tm.INPUTS if k not in ("amen", "dif_amen")]
Q = .9


def as_centre(x, train, test, centre):
    """Inputs of the test hexagons with a metro at 400 m and the streets, roads and amenities of the city's centres."""
    x = x.copy()
    source = train if (train & np.isin(city, city[test])).any() else np.ones(len(b), bool)      # a new city uses its own centres' conditions, not their density
    for k in ("node_density_800", "d_main_road_m", "amen"):
        v = b[k].where(centre & source).groupby(city).transform("median")[test]
        x[f"dif_{k}"] += v - x[k]
        x[k] = v
    x["dif_d_metro_m"] += 400 - x.d_metro_m
    x["d_metro_m"] = 400
    return x


def fold(job):
    test, centre = job
    full, bare = tm.fit(~test), tm.fit(~test, NO_AMEN)
    out = {}
    for size, (view, *_) in m.SITES.items():
        out["model", size], out["no amenities", size] = sum(tm.predict(full, test, view)), sum(tm.predict(bare, test, view))
    slope, trees = full
    out["as a centre", "70 ha"] = slope * b.loc[test, "ctx8"].to_numpy() + trees.predict(as_centre(tm.inputs(test, 8), ~test, test, centre))
    return out


def run_fits():
    centre = b.r8.map(centres.find_centres().centre).to_numpy(bool)
    rows = []
    for how, group in {"areas": m.area_folds(), "new city": city}.items():
        tests = [group == k for k in np.unique(group)]
        pred = {}
        with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
            for test, out in zip(tests, ex.map(fold, [(t, centre) for t in tests])):
                for k, v in out.items():
                    pred.setdefault(k, np.zeros(len(b)))[test] = v
        fold_no = pd.Series(pd.factorize(group)[0], index=b.index)
        for size, (view, unit, _) in m.SITES.items():
            t = m.sites(b[f"ctx{view}"], size).rename(columns={"pred": "surroundings"})
            for (name, s), v in pred.items():
                if s == size and name != "as a centre":
                    t[name] = m.sites(v, size).pred
            if size == "70 ha":      # same city scale as the model, so that a change of conditions shows as a change of level
                d = pd.DataFrame({"site": b.r8, "r": np.exp(pred["as a centre", size] - pred["model", size]) * m.to_gfa(pred["model", size]) * m.area / 1e4})
                t["as a centre"] = t.site.map(d.groupby("site").r.sum())
            t["fold"] = t.site.map(fold_no.groupby(b[unit]).first())
            rows.append(t.assign(size=size, how=how))
    pd.concat(rows).to_parquet(m.OUT / "ceiling_sites.parquet")


def factor(t, name, q=Q):
    """Observed over predicted that only (1 - q) of places exceed, learned without the fold of the place (areas or cities)."""
    r = np.log(t.obs / t[name])
    out = pd.Series(0., index=t.index)
    for k in t.fold.unique():
        i = t.fold == k
        out[i] = r[~i].quantile(q)
    return np.exp(out)


def describe(t, ceil):
    above = t.obs > ceil
    by = above.groupby(t.city).mean()
    return {"share above": float(above.mean()), "worst city": [by.idxmax(), float(by.max())], "lowest city": [by.idxmin(), float(by.min())], "by city": by.round(3).to_dict()}


def flexible(t, name):
    """A factor that varies with conditions: quantile trees on log(observed / predicted), learned without the place's own fold."""
    x = t[COND].astype(float)
    r = np.log(t.obs / t[name])
    out = pd.Series(0., index=t.index)
    for k in range(5):
        i = t.fold % 5 == k
        g = lgb.LGBMRegressor(objective="quantile", alpha=Q, learning_rate=.03, n_estimators=150, num_leaves=8, min_child_samples=150, verbose=-1, n_jobs=3).fit(x[~i], r[~i])
        out[i] = g.predict(x[i])
    return np.exp(out)


def pinball(t, ceil):
    d = np.log(t.obs / ceil)
    return float(np.where(d > 0, Q * d, (Q - 1) * d).mean())


def built_since_2000():
    """Sites with less than 35% of today's built surface in 2000 (GHSL), as in transformation.py. Read once, then kept."""
    path = m.OUT / "ceiling_new.parquet"
    if not path.exists():
        from transformation import built_surface
        with ProcessPoolExecutor(2) as ex:
            s00, s20 = ex.map(built_surface, (2000, 2020))
        s = pd.DataFrame({"r8": b.r8, "s00": s00, "s20": s20}).groupby("r8").sum()
        s.assign(new=(s.s00 < .35 * s.s20) & (s.s20 > 0)).to_parquet(path)
    return pd.read_parquet(path).new


COND = ["rail", "metro", "amen", "dam", "integ", "roads", "ctx_rank", "cma", "pred_rank"]


def test():
    t0 = pd.read_parquet(m.OUT / "ceiling_sites.parquet")
    c = centres.find_centres()
    s = b.groupby("r8").agg(rail=("d_rail_m", "min"), metro=("d_metro_m", "min"), amen=("amen", "mean"), dam=("dif8_amen", "mean"), integ=("integ_800", "mean"),
                            roads=("main_road_800", "mean"), cma=("rel_cma_car", "mean"))
    out = {}
    print("CEILING = predicted x fixed factor; share of places above it should be 10%")
    for (how, size), t in t0.groupby(["how", "size"]):
        for name in ("model", "no amenities", "surroundings"):
            f = factor(t, name)
            r = describe(t, t[name] * f)
            out[f"{how}, {size}, {name}"] = r | {"factor": float(f.mean()), "factor half": float(np.exp(np.log(t.obs / t[name]).quantile(.5))), "factor 75%": float(np.exp(np.log(t.obs / t[name]).quantile(.75)))}
            print(f"{how:9s}{size:6s} {name:13s} factor {f.mean():.2f} (75%: {out[f'{how}, {size}, {name}']['factor 75%']:.2f}) | above {r['share above']:.1%} | cities {r['lowest city'][1]:.0%} ({r['lowest city'][0]}) to {r['worst city'][1]:.0%} ({r['worst city'][0]})")
    t = t0[(t0.how == "areas") & (t0["size"] == "70 ha")].set_index("site")
    t = t.join(s).assign(centre=t.index.map(c.centre))
    t["centre"] = t.centre.fillna(False).astype(bool)
    t["ctx_rank"], t["pred_rank"] = t.groupby("city").ctx.rank(pct=True), (t.model / t.area).groupby(t.city).rank(pct=True)
    t["ceil"], t["flex"] = t.model * factor(t, "model"), t.model * flexible(t, "model")
    t["ceil_bare"] = t["no amenities"] * factor(t, "no amenities")
    print("pinball loss (lower is better): fixed", round(pinball(t, t.ceil), 4), "| varies with conditions", round(pinball(t, t.flex), 4))
    out["pinball"] = {"fixed": pinball(t, t.ceil), "flexible": pinball(t, t.flex)}
    station, lively, low = t[["rail", "metro"]].min(axis=1) < 800, t.groupby("city").dam.rank(pct=True) > .8, t.ctx_rank <= .5
    new = built_since_2000().reindex(t.index).fillna(False).astype(bool)
    groups = {"all": t.obs > 0, "centres": t.centre, "not centres": ~t.centre, "station within 800 m": station, "amenities in top fifth": lively,
              "same, with a station, low-density surroundings": lively & station & low, "low-density surroundings": low, "dense surroundings": ~low}
    groups |= {"centres, low-density surroundings": t.centre & low, "centres without a station within 800 m": t.centre & ~station}
    groups |= {"mostly built after 2000": new, "after 2000, centres": new & t.centre}
    out["groups"] = {}
    print("share of places above the ceiling by group (70 ha, areas not seen): fixed | varies with conditions | fixed, amenities not entered | and ceiling, predicted against surroundings")
    ctx_gfa = np.exp(t.ctx - t.ctx.groupby(t.city).transform("mean") + np.log(t.model / t.area).groupby(t.city).transform("mean")) * t.area
    for g, i in groups.items():
        r = {"n": int(i.sum()), "above": float((t.obs > t.ceil)[i].mean()), "above, flexible": float((t.obs > t.flex)[i].mean()), "above, no amenities": float((t.obs > t.ceil_bare)[i].mean()),
             "ceiling/surroundings": float((t.ceil / ctx_gfa)[i].median()), "predicted/surroundings": float((t.model / ctx_gfa)[i].median()), "observed/ceiling": float((t.obs / t.ceil)[i].median())}
        out["groups"][g] = r
        print(f"{g:50s}{r['n']:6d} | {r['above']:.0%} | {r['above, flexible']:.0%} | {r['above, no amenities']:.0%} | ceiling {r['ceiling/surroundings']:.2f} x surroundings, predicted {r['predicted/surroundings']:.2f}, observed is {r['observed/ceiling']:.0%} of the ceiling")
    # ordinary places far from stations: ceiling today against the prediction "working as a centre"
    i = (t[["rail", "metro"]].min(axis=1) > 1000) & ~t.centre
    q = lambda v: np.quantile(v, [.5, .1, .9]).round(2).tolist()
    out["ordinary places"] = r = {"n": int(i.sum()), "ceiling / predicted": q((t.ceil / t.model)[i]), "as a centre / predicted": q((t["as a centre"] / t.model)[i]),
                                  "as a centre is above the ceiling": float((t["as a centre"] > t.ceil)[i].mean()), "density above as a centre": float((t.obs > t["as a centre"])[i].mean())}
    print("ordinary places (no station within 1 km, not a centre):", r)
    d = np.log(t.obs / t.model)
    out["factor by city"] = np.exp(d.groupby(t.city).quantile(Q)).round(2).to_dict()
    print("each city's own factor:", out["factor by city"])
    near = t[t.centre]
    d = np.log(near.obs / near.model)
    out["centres only"] = {"factor that 1 in 10 centres exceed": float(np.exp(d.quantile(.9))), "median": float(np.exp(d.median()))}
    print("centres:", out["centres only"])
    (m.OUT / "ceiling.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    if "fit" in sys.argv:
        run_fits()
    if "test" in sys.argv:
        test()
