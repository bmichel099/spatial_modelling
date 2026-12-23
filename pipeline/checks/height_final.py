"""The final list of drivers for the height model, judged again by the four conditions of docs/height_drivers.md.

What changed since that test was decided after seeing its results, not by a new rule:
  position    one measure, minutes to the main centre. Access to jobs takes its place in a second run, as a check on every result
  land        coverage is measured on usable land: no water, no parks of more than 5 ha. The share of usable land is a third part, so that
                  log floor area per ha = log average floors + log coverage of the usable land + log share of usable land
              With the same drivers in each part, the effects add up exactly
  recorded    Sydney no longer counts as a city with mostly recorded floors (half of its "recorded" heights are estimates): eight cities are left

Drivers, functions and data are those of height_drivers.py and height_drivers_more.py, unchanged.

rule    the four conditions for every part, with minutes and with access to jobs; what each verdict was before
cities  the weight of every city in every effect, its own effect, and what happens to the effect when it is left out. The own effect of the
        rail station is not printed: it is the subject of the timing test (height_timing.py), whose reading is written down first

Run from pipeline/:  python3 checks/height_final.py rule | cities     -> data/out/height_final_<part>.csv     (about a minute each)
"""
import sys

import numpy as np
import pandas as pd

import height_drivers_more as hm
from base import OUT
from height_drivers_more import LOCAL, NAMES, RATIO, Y, area, b, city, design, fit, pc, sets, summary, within

FINAL, CHECK = ["minutes to main centre", *LOCAL], ["access to jobs", *LOCAL]
FLOORS, COVER, USABLE, TOTAL = "floors", "coverage of usable land", "share of usable land", "floor area"
PARTS = [FLOORS, COVER, USABLE, TOTAL]
b["usable_m2"] = (area - b.water_m2 - b.parks_m2).clip(lower=.2 * area)                               # the limit concerns fewer than 1 in 5,000 hexagons
RATIO.update({COVER: ("foot", "usable_m2"), USABLE: ("usable_m2", "cell_area_m2")})
Y.update({k: within(np.log(b[RATIO[k][0]] / b[RATIO[k][1]]).to_frame())[:, 0] for k in (COVER, USABLE)})
hm.RECORDED = EIGHT = hm.RECORDED & (city != "sydney")


def judge(outcome, drivers):
    """The four conditions; the other measure of position joins the "other choices" of the fourth."""
    t, others, r = hm.judge(outcome, drivers)
    swap = CHECK if drivers == FINAL else FINAL
    others[f"{swap[0]} instead"] = pc(fit(design(swap), Y[outcome], draws=1)["beta"], swap)
    t["4 choices"] = (np.sign(others).T == np.sign(t["effect %"])).T.all(axis=1)
    t["passes"] = t[["1 range", "2 cities", "3 recorded", "4 choices"]].all(axis=1)
    return t, others, r


def rule():
    gap = np.log(b.gfa / area) - np.log(b.gfa / b.foot) - np.log(b.foot / b.usable_m2) - np.log(b.usable_m2 / area)
    print(f"usable land: {100 * (b.usable_m2 / area).mean():.1f}% of a hexagon on average, less than all of it in {100 * (b.usable_m2 < area - 1).mean():.0f}% of hexagons, "
          f"at the limit in {int((b.usable_m2 <= .2001 * area).sum())} | three parts against floor area, largest gap in logs {np.abs(gap).max():.1e}")
    print("cities with mostly recorded floors:", sorted(set(city[EIGHT])))
    before, out = pd.read_csv(OUT / "height_drivers_rule.csv", index_col=0), []
    before = before[before.index.isin(FINAL + CHECK)]
    for name, drivers in {"minutes": FINAL, "access to jobs": CHECK}.items():
        effect = {}
        for outcome in [*PARTS, *(["coverage"] if name == "minutes" else [])]:                        # "coverage" of all land: does the list or the land change the verdict?
            t, others, r = judge(outcome, drivers)
            old = before[before.outcome == {COVER: "coverage"}.get(outcome, outcome)].passes
            t["passed before"] = old.reindex(t.index)
            effect[outcome] = t["effect %"]
            print(f"\n{outcome.upper()}, position by {name}, R2 in cities not seen {r:.3f}\n{t.round(3).to_string()}\nother choices, effect in %\n{others.round(1).to_string()}", flush=True)
            out.append(pd.concat([t, others.add_prefix("other: ")], axis=1).assign(outcome=outcome, position=name, r2=r))
        logs = np.log1p(pd.DataFrame(effect)[PARTS] / 100)
        print("\nfloors + coverage of usable land + share of usable land - floor area, largest gap of an effect in logs:", float((logs[PARTS[:3]].sum(axis=1) - logs[TOTAL]).abs().max()))
    pd.concat(out).to_csv(OUT / "height_final_rule.csv")


def cities():
    n, Z = len(FINAL), design(FINAL)
    xx = np.stack([Z[sets == k].T @ Z[sets == k] for k in NAMES])
    A = np.linalg.pinv(xx.sum(0))
    weight = pd.DataFrame(100 * np.stack([np.einsum("ij,jk,ik->i", A, q, A) for q in xx])[:, :n] / np.diag(A)[:n], NAMES, FINAL)      # partial leverage; adds up to 100
    print("\nWEIGHT OF EACH CITY, %\n" + weight.round(1).to_string(), flush=True)
    out = []
    for outcome in (FLOORS, COVER):
        y, full = Y[outcome], summary(fit(Z, Y[outcome], draws=1), FINAL)
        own = np.stack([pc(np.linalg.pinv(q) @ (Z[sets == k].T @ y[sets == k]), FINAL) for q, k in zip(xx, NAMES)])
        own[np.stack([np.diag(q)[:n] for q in xx]) <= 1e-9] = np.nan                                  # the city has no such thing
        own = pd.DataFrame(own, NAMES, FINAL)
        print(f"\n{outcome.upper()}, OWN EFFECT OF EACH CITY, %, without the rail station\n" + own.drop(columns="rail station").round(1).to_string(), flush=True)
        clear = (full.low > 0) | (full.high < 0)
        for k in NAMES:
            t = summary(fit(Z, y, sets != k, draws=1), FINAL)
            now = (t.low > 0) | (t.high < 0)
            t["change"] = np.where(np.sign(t["effect %"]) != np.sign(full["effect %"]), "reverses", np.where(clear & ~now, "no longer clear", np.where(~clear & now, "becomes clear", "")))
            out.append(t.assign(outcome=outcome, without=k, weight=weight.loc[k], own=own.loc[k].where(own.columns != "rail station")))
        t = pd.concat([z for z in out if z.outcome.iloc[0] == outcome]).rename_axis("driver").reset_index()
        g = t.groupby("driver", sort=False)["effect %"]
        lines = pd.DataFrame({"all": full["effect %"], "lowest without one city": g.min(), "city": t.loc[g.idxmin()].set_index("driver").without, "highest": g.max(), "city ": t.loc[g.idxmax()].set_index("driver").without})
        print(f"\n{outcome.upper()}, LEAVING OUT ONE CITY\n{lines.round(1).to_string()}\nchanges: " + "; ".join(f"{r.driver} {r.change} without {r.without}" for r in t[t.change != ""].itertuples()), flush=True)
    pd.concat(out).to_csv(OUT / "height_final_cities.csv")


if __name__ == "__main__":
    for part in sys.argv[1:] or ["rule", "cities"]:
        {"rule": rule, "cities": cities}[part]()
