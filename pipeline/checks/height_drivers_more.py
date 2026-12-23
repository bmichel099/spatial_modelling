"""Supplement to height_drivers.py: what docs/height_drivers.md promised before the test was run, and what was looked at afterwards.

It uses the drivers, cities and functions of height_drivers.py unchanged. Importing that script repeats its test, which takes most of the time.

rule    the rule for keeping a driver, applied to floors and to coverage. For that, the last table of height_drivers.py is repeated for
        coverage. Also the cities with mostly recorded floors without Sydney, where half of the "recorded" heights are estimates
cities  the weight of every city in every effect, its own effect, and the effect with its 95% range when that city is left out
unseen  accuracy in cities not seen, for ~10 ha and ~70 ha, against the average of the city
after   Looked at after the result, so it decides nothing. Do minutes to the main centre and access to jobs hide each other? Is coverage lower
        near water and parks only because of the water and the park inside the hexagon? How steeply does height fall with distance?

Run from pipeline/:  python3 checks/height_drivers_more.py rule cities unseen after     -> data/out/height_drivers_<part>.csv
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import f as fisher
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import height_drivers as hd
from height_drivers import ALL, CHANGE, LOCAL, MAIN, RECORDED, X, Y, design, fit, pc, sets, within
from base import OUT, SITES, accuracy, area, b, city, over_cities, r2

RATIO = {"floors": ("gfa", "foot"), "coverage": ("foot", "cell_area_m2")}                            # both are one total divided by another
POSITION = MAIN[:2]
NAMES = np.unique(sets)


def summary(f, drivers=MAIN):
    """Effects in % with their 95% range (CV3, t with G - 1), as in height_drivers.py."""
    n, reach = len(drivers), student.ppf(.975, f["G"] - 1) * f["se"]
    low, high = np.sort([pc(f["beta"] - reach, drivers), pc(f["beta"] + reach, drivers)], 0)
    return pd.DataFrame({"effect %": pc(f["beta"], drivers), "low": low, "high": high, "P": f["p"][:n], "same": f["same"][:n], "of": f["of"][:n],
                         "effective cities": f["cities"][:n]}, index=drivers)


def other_choices(outcome):
    """The last table of height_drivers.py, for any of the two outcomes."""
    y, (top, bottom), swap = Y[outcome], RATIO[outcome], ["jobs within 15 min" if k == "access to jobs" else k for k in MAIN]
    hd.b = pd.DataFrame({"gfa": b[top], "foot": b[bottom]})                                          # what its Poisson model explains, and the base it starts from
    t = {"without the wider area": pc(fit(design(MAIN, False), y, draws=1)["beta"]), "every city counts the same": pc(fit(X, y, equal=True, draws=1)["beta"]),
         "mostly recorded floors": pc(fit(X, y, RECORDED, draws=1)["beta"]), "Poisson": pc(hd.poisson(X)),
         "jobs within 15 min instead": pc(fit(design(swap), y, draws=1)["beta"], swap)}
    hd.b = b
    return pd.DataFrame(t, index=MAIN)


def rule():
    out = []
    for outcome in RATIO:
        t, others = summary(fit(X, Y[outcome])), other_choices(outcome)
        sign = np.sign(t["effect %"])
        t["1 range"], t["2 cities"] = (t.low > 0) | (t.high < 0), t.same / t.of >= .75
        t["3 recorded"], t["4 choices"] = np.sign(others["mostly recorded floors"]) == sign, (np.sign(others).T == sign).T.all(axis=1)
        t["passes"] = t[["1 range", "2 cities", "3 recorded", "4 choices"]].all(axis=1)
        nine, eight = summary(fit(X, Y[outcome], RECORDED)), summary(fit(X, Y[outcome], RECORDED & (city != "sydney")))
        print(f"\nTHE RULE, {outcome}\n{t.round(2).to_string()}\n\n{outcome}, other choices, effect in %\n{others.round(1).to_string()}")
        print(f"\n{outcome}, mostly recorded floors without Sydney\n{eight.round(2).to_string()}")
        out.append(pd.concat([t, others.add_prefix("other: "), nine.add_prefix("nine: "), eight.add_prefix("without Sydney: ")], axis=1).assign(outcome=outcome))
    pd.concat(out).to_csv(OUT / "height_drivers_rule.csv")


def cities():
    n = len(MAIN)
    xx = np.stack([X[sets == k].T @ X[sets == k] for k in NAMES])
    A = np.linalg.pinv(xx.sum(0))
    weight = np.stack([np.einsum("ij,jk,ik->i", A, q, A) for q in xx])[:, :n] / np.diag(A)[:n]        # partial leverage; adds up to 1
    print("\nWEIGHT OF EACH CITY, % (hexagons in the first column)\n" + pd.DataFrame(100 * weight, NAMES, MAIN).round(1).assign(hexagons=[(sets == k).sum() for k in NAMES]).to_string())
    out = []
    for outcome in RATIO:
        y, full = Y[outcome], summary(fit(X, Y[outcome], draws=1))
        own = np.stack([pc(np.linalg.pinv(q) @ (X[sets == k].T @ y[sets == k])) for q, k in zip(xx, NAMES)])
        own[np.stack([np.diag(q)[:n] for q in xx]) <= 1e-9] = np.nan                                  # the city has no such thing
        print(f"\n{outcome.upper()}, OWN EFFECT OF EACH CITY, %\n" + pd.DataFrame(own, NAMES, MAIN).round(1).to_string())
        clear = (full.low > 0) | (full.high < 0)
        text = {}
        for i, k in enumerate(NAMES):
            t = summary(fit(X, y, sets != k, draws=1))
            now = (t.low > 0) | (t.high < 0)
            mark = np.where(np.sign(t["effect %"]) != np.sign(full["effect %"]), " REVERSES", np.where(clear & ~now, " NO LONGER CLEAR", np.where(~clear & now, " becomes clear", "")))
            text[k] = [f"{e:.1f} ({l:.1f} to {h:.1f}){m}" for e, l, h, m in zip(t["effect %"], t.low, t.high, mark)]
            out.append(t.assign(outcome=outcome, without=k, weight=weight[i], own=own[i]))
        print(f"\n{outcome.upper()}, EFFECT WITHOUT EACH CITY, % (95% range)\n" + pd.DataFrame(text, MAIN).T.to_string())
    pd.concat(out).to_csv(OUT / "height_drivers_cities.csv")


def predict(drivers, outcome):
    """Log outcome minus the average of the city, by an equation that has not seen the city."""
    Z = design(drivers)
    f = fit(Z, Y[outcome], draws=1)
    p = np.empty(len(b))
    for g, k in enumerate(NAMES):
        p[sets == k] = Z[sets == k] @ f["without"][g]
    return p, f["r2"]


def unseen():
    """The level of a city is known (its own totals), everything else comes from the other cities."""
    total = lambda v: pd.Series(v).groupby(city).transform("sum").to_numpy()
    rows = []
    for label, drivers in {"all seven": MAIN, "station and tram stop": MAIN[2:4], "minutes and jobs": POSITION, "all but minutes and jobs": LOCAL, "average of the city": None}.items():
        (p_floors, r_floors), (p_cover, r_cover) = [predict(drivers, k) for k in RATIO] if drivers else [(np.zeros(len(b)), 0.)] * 2
        foot = np.exp(p_cover) * area
        gfa = np.exp(p_floors) * foot
        foot, gfa = foot * total(b.foot) / total(foot), gfa * total(b.gfa) / total(gfa)
        for size, (_, unit, fewest) in SITES.items():
            t = pd.DataFrame({"city": city, "site": b[unit], "gfa": b.gfa, "foot": b.foot, "p_gfa": gfa, "p_foot": foot, "area": area, "n": 1}).groupby(["city", "site"]).sum().reset_index()
            t = t[t.n >= fewest]
            for outcome, (obs, pred) in {"floor area": (t.gfa / t.area, t.p_gfa / t.area), "floors": (t.gfa / t.foot, t.p_gfa / t.p_foot), "coverage": (t.foot / t.area, t.p_foot / t.area)}.items():
                lo, lp, err = np.log(obs), np.log(pred), (pred / obs - 1).abs()
                by = t.groupby("city").groups
                within_city = lambda v, i: v[i] - v[i].mean()
                rows.append({"drivers": label, "outcome": outcome, "size": size, "R2": over_cities({c: r2(lo[i], lp[i]) for c, i in by.items()}),
                             "R2, pattern only": over_cities({c: r2(within_city(lo, i), within_city(lp, i)) for c, i in by.items()}),
                             "typical error %": 100 * over_cities({c: err[i].median() for c, i in by.items()}), "sites": len(t)})
        print(f"{label}: R2 as in height_drivers.py, floors {r_floors:.3f}, coverage {r_cover:.3f}", flush=True)
    t = pd.DataFrame(rows)
    print("\nCITIES NOT SEEN\n" + t[t["size"] != "5 km2"].pivot(index=["outcome", "drivers"], columns="size", values=["R2", "R2, pattern only", "typical error %"]).round(3).to_string())
    p = predict(MAIN, "floor area")[0]                                                                # the same figures as in the accuracy tables of the model
    print("\nfloor area directly, base.accuracy:", {s: {k: round(v, 3) for k, v in accuracy(p + within_mean(np.log(b.gfa / area)), s)["mean"].items()} for s in ("9 ha", "70 ha")})
    t.to_csv(OUT / "height_drivers_unseen.csv", index=False)


def within_mean(v):
    return v.groupby(city).transform("mean").to_numpy()


def after():
    pair = within(hd.own[POSITION])
    r = pd.Series({k: np.corrcoef(pair[sets == k].T)[0, 1] for k in NAMES})
    A = np.linalg.pinv(X.T @ X)
    print(f"\nminutes to the main centre (log) and access to jobs, correlation within cities: {np.corrcoef(pair.T)[0, 1]:.2f} overall, median city {r.median():.2f}, from {r.min():.2f} ({r.idxmin()}) to {r.max():.2f} ({r.idxmax()})")
    print("overlap with the other drivers (VIF):", dict(zip(MAIN, (np.diag(A) * (X ** 2).sum(0))[:len(MAIN)].round(1))))
    out = []
    for outcome, y in Y.items():
        f = fit(X, y)
        gap = (f["without"] - f["beta"])[:, :2]
        V = (f["G"] - 1) / f["G"] * gap.T @ gap
        wald = f["beta"][:2] @ np.linalg.solve(V, f["beta"][:2]) / 2
        print(f"\n{outcome.upper()}: both have no effect? F = {wald:.1f}, P = {fisher.sf(wald, 2, f['G'] - 1):.4f} (CV3)")
        for label, drivers in {"both": MAIN, "only minutes": [k for k in MAIN if k != "access to jobs"], "only access to jobs": MAIN[1:]}.items():
            for sample, rows in {"all": ALL, "recorded": RECORDED}.items():
                f = fit(design(drivers), y, rows)
                t = summary(f, drivers)
                out.append(t.assign(outcome=outcome, equation=label, sample=sample, r2=f["r2"]))
                print(f"{label}, {sample}, R2 {f['r2']:.3f}\n" + t.loc[[k for k in drivers if k in POSITION]].round(2).to_string(header=label == "both" and sample == "all"))
    # one driver only, as elasticities: % change of the outcome for 1% more minutes or kilometres
    for name, v in {"minutes by car": np.log(b.t_main), "kilometres": np.log(b.d_centre_km.clip(lower=.2))}.items():
        x = within(v.fillna(within_mean_of(v)).to_frame())
        for outcome, y in Y.items():
            f = fit(x, y)
            reach = student.ppf(.975, f["G"] - 1) * f["se"][0]
            print(f"elasticity of {outcome} to {name} from the main centre, nothing else in the equation: {f['beta'][0]:.2f} ({f['beta'][0] - reach:.2f} to {f['beta'][0] + reach:.2f}), {f['same'][0]} of {f['of'][0]} cities, R2 {f['r2']:.3f}")
    dry = (1 - b.water_share.fillna(0) - b.parks_share.fillna(0)).clip(lower=.2)
    y = within(np.log(b.foot / (area * dry)).to_frame())[:, 0]
    print("\nCOVERAGE OF THE LAND THAT IS NOT WATER OR PARK\n" + summary(fit(X, y)).loc[["water", "park"]].round(2).to_string())
    pd.concat(out).to_csv(OUT / "height_drivers_after.csv")


def within_mean_of(v):
    return v.groupby(city).transform("mean")


if __name__ == "__main__":
    for part in sys.argv[1:] or ["rule", "cities", "unseen", "after"]:
        {"rule": rule, "cities": cities, "unseen": unseen, "after": after}[part]()
