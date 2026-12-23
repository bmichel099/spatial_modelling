"""The figures behind the corrections to the note on version 2.1.1 (docs/note_corrections.md). The model is used as it is.

sites         how many ~70 ha sites, and how many of them are centres?
range         how far do sites fall from their prediction? Observed / predicted GFA of sites treated as empty, and the accuracy of the causes alone,
              in areas and in cities not seen
instruments   section 7.2 of the note: how far away are the instruments for the density of the surroundings, do they agree with each other
              (Hansen's J), and how much do the local effects depend on the weight of that density?
recorded      the effects where most floor area is recorded, with and without Sydney
new_york      the error of the model in New York against official floor area (after checks/zoning.py prepare), next to that against our estimate
late_metros   the station effect of the equation in use in Riyadh and Dhaka, whose metro opened after the buildings

Run: python3 checks/note_corrections.py sites | range | instruments | recorded | new_york | late_metros     -> data/out/note_corrections_<part>.json
About a minute each.
"""
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m
from base import OUT, RINGS, SET_OF, SITES, accuracy, around, b, city, over_cities, r2, sites as of_size

SETS = pd.Series(city).map(SET_OF)
BUILT = 5                                                                          # fewest built hexagons of a site, as in the accuracy tables


def sites():
    c = pd.read_parquet(OUT / "centres.parquet").set_index("r8")
    by_city, whole = b.groupby([city, "r8"]).size(), b.groupby("r8").size()         # a site on the border of two cities counts in each, or once
    used = by_city.index[by_city >= BUILT].get_level_values(1)
    once = whole.index[whole >= BUILT]
    return {"sites, by city": len(used), "of which centres": int(c.centre[used].sum()), "share, %": round(100 * float(c.centre[used].mean()), 1),
            "sites, whatever the city": len(once), "of which centres, whatever the city": int(c.centre[once].sum())}


def reduced(s, slope):
    """The predicted difference from the surroundings, relative to the average of the city, times the fairness slope: error, R2 and range."""
    log = np.log(s.pred / s.area)
    lift = log - s.ctx
    s = s.assign(pred=np.exp(log - (1 - slope) * (lift - lift.groupby(s.city).transform("mean"))) * s.area)
    s["pred"] *= s.obs.groupby(s.city).transform("sum") / s.pred.groupby(s.city).transform("sum")
    r2_of = lambda g: r2(np.log(g.obs / g.area), np.log(g.pred / g.area))
    ratio = (s.obs / s.pred).groupby(s.city)
    return {"typical error": over_cities((s.pred / s.obs - 1).abs().groupby(s.city).median()), "R2": over_cities({k: r2_of(g) for k, g in s.groupby("city")}),
            "10%": over_cities(ratio.quantile(.1)), "90%": over_cities(ratio.quantile(.9))}


def range_():
    x, out = {v: m.table(v) for v in (0, 7, 8)}, {}
    sums = m.Sums(x[0])
    for seen, folds in {"areas not seen": None, "cities not seen": pd.factorize(SETS)[0]}.items():
        for size, (view, _, _) in SITES.items():
            p = m.held_out(x, sums, view, folds)
            whole, causes = accuracy(p.sum(axis=1), size), accuracy(p[m.CAUSES].sum(axis=1), size)
            r = {"model": [whole["mean"]["median_error"], whole["mean"]["r2"]], "causes alone": [causes["mean"]["median_error"], causes["mean"]["r2"]], "fairness": whole["fairness"]}
            if size == "70 ha":
                s = of_size(p.sum(axis=1), size)
                ratio = (s.obs / s.pred).groupby(s.city)
                r["observed / predicted"] = {f"{q:.0%}": over_cities(ratio.quantile(q)) for q in (.05, .1, .25, .5, .75, .9, .95)}
                r["difference from the surroundings reduced"] = reduced(s, whole["fairness"])
            out[f"{seen}, {size}"] = r
            print(f"{seen}, {size}", json.dumps(r, default=lambda v: round(float(v), 3)))
    return out


def instruments():
    ring = [(q, r) for q, r in product(range(-9, 10), repeat=2) if max(abs(q), abs(r), abs(q + r)) in RINGS]        # a full grid
    second = Counter((a + c, e + d) for (a, e), (c, d) in product(ring, repeat=2))
    share = sum(n for (q, r), n in second.items() if max(abs(q), abs(r), abs(q + r)) <= max(RINGS)) / sum(second.values())
    z = m.table(0)
    further, controls, density = [f"{k}, further" for k in m.CAUSES], [*m.CAUSES, *(f"{k}, around" for k in m.CAUSES)], "density, around"
    z[further] = np.column_stack([around(z[f"{k}, around"]) for k in m.CAUSES])
    centred = lambda names: (z[names] - z[names].groupby(city).transform("mean")).to_numpy(float)
    q, _ = np.linalg.qr(centred(controls))
    rest = lambda v: v - q @ (q.T @ v)                                                                              # what the controls leave
    (y, d), Z = rest(centred(["density", density])).T, rest(centred(further))
    first = Z @ np.linalg.lstsq(Z, d, rcond=None)[0]
    out = {"weight of the instruments within 1.4 km on a full grid, %": round(100 * share, 1), "weight of the density around, two-stage": float(first @ y / (first @ d)),
           "the same, one instrument at a time": {k: round(float(v @ y / (v @ d)), 2) for k, v in zip(m.CAUSES, Z.T)}}
    for unit, of in {"areas of 36 km2": pd.Series(city).astype(str) + b.r6.astype(str).to_numpy(), "whole cities": SETS}.items():
        of = pd.factorize(of)[0]
        moments = lambda w: np.stack([np.bincount(of, v * (y - w * d)) for v in Z.T], axis=1)
        w = out["weight of the density around, two-stage"]
        for _ in range(3):                                                                                          # efficient weights
            S = np.linalg.inv(moments(w).T @ moments(w))
            w = float(Z.T @ d @ S @ (Z.T @ y) / (Z.T @ d @ S @ (Z.T @ d)))
        S, g = np.linalg.inv(moments(w).T @ moments(w)), Z.T @ (y - w * d)
        out[f"Hansen's J, {unit}"] = {"clusters": int(of.max() + 1), "J": round(float(g @ S @ g), 1), "degrees of freedom": len(further) - 1, "P": float(chi2.sf(g @ S @ g, len(further) - 1))}
    C, left, change = centred(controls), centred(["density", density]), {k: v for k, (_, v) in m.CHANGE.items()}
    effects = {}
    for w in (.4, .6, .79, .96, 1.1):
        weights = pd.Series(np.linalg.lstsq(C, left[:, 0] - w * left[:, 1], rcond=None)[0], controls)
        effects[w] = {k: round(float(100 * np.expm1(weights[k] * change[k])), 1) for k in [*m.LOCAL, "centre"]}
    out["local effects in % if the weight of the density around were"] = effects
    return out


def recorded():
    from econometrics import Units, effect, recorded_share, x
    most, out = (recorded_share() >= .5).to_numpy(), {}
    for name, rows in {"at least half recorded": most, "the same without Sydney": most & (city != "sydney")}.items():
        out[name] = {"hexagons": int(rows.sum())} | effect(m.solve(Units(x[rows], city[rows], b.r6[rows]).within())).to_dict()
    return out


def new_york():
    """Sites of ~70 ha inside the five boroughs, mostly plots, in areas not seen. Both sides are scaled to the same total."""
    from zoning import HEX
    p = m.held_out({v: m.table(v) for v in (0, 8)}, m.Sums(m.table(0)), 8).sum(axis=1)
    z = pd.read_parquet(HEX).reindex(b.r9).reset_index(drop=True)
    rows = (city == "new_york") & (z.lot / b.cell_area_m2.to_numpy() > .3).to_numpy()
    t = pd.DataFrame({"site": b.r8, "predicted": np.exp(p) * b.cell_area_m2, "official": z.floor, "estimated here": b.gfa, "n": 1})[rows].groupby("site").sum()
    t = t[(t.n >= BUILT) & (t.official > 0)]
    share = t / t.sum()
    return {"sites": len(t)} | {f"typical error, {a} against {o}": float((share[a] / share[o] - 1).abs().median())
                                for a, o in (("predicted", "official"), ("predicted", "estimated here"), ("estimated here", "official"))}


def late_metros():
    """A station at 400 m that reaches 40 others, both cities together. The range redraws whole areas of ~36 km2."""
    from econometrics import Units, draws, x
    rows = np.isin(city, ["riyadh", "dhaka"])
    sums, size = Units(x[rows], city[rows], b.r6[rows]), m.CHANGE["rail station"][1]
    of = lambda g: float(100 * np.expm1(m.solve(g)["rail station"] * size))
    drawn = [of(sums.within(k)) for k in draws(sums, "r6")]
    return {"areas": len(sums.n), "effect, %": of(sums.within()), "95% range": np.quantile(drawn, [.025, .975]).tolist()}


if __name__ == "__main__":
    for part in sys.argv[1:] or ["sites"]:
        result = {"sites": sites, "range": range_, "instruments": instruments, "recorded": recorded, "new_york": new_york, "late_metros": late_metros}[part]()
        (OUT / f"note_corrections_{part}.json").write_text(json.dumps(result, indent=1, default=float))
        print(json.dumps(result, indent=1, default=float))
