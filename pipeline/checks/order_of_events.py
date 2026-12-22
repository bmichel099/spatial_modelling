"""Which came first, the station or the density? What our own cities can say about it.

part "after"     metro systems that opened after the buildings were there (Riyadh, December 2024; Dhaka, December 2022) cannot have caused
                 today's density. The GFA that goes with their stations is therefore placement: stations go where density is, or is planned.
                 Compared with systems from 1984-2009 and with those from before 1975, in three equations
part "ground"    land covered by buildings near today's metro stations in 1975, 2000 and 2020 (GHSL), in systems that opened after 1975
part "earlier"   does the station effect of the proposed equation survive when earlier development (1975, 2000) is held constant?
part "open"      the station effect on land that was still open in 1975, against land that was already built over

Run (after causes_first.py): python3 checks/order_of_events.py after | ground | earlier | open
Output: data/out/order_of_events_<part>.json. Under a minute each.
"""
import json
import sys

import numpy as np
import pandas as pd

import causes_first as cf

m, b, c, x = cf.m, cf.b, cf.c, cf.c.x[0]
cf.add_reach()
CITY = np.asarray(m.city)
# first metro line opened (section "Sources" of docs/chicken_and_egg.md); cities not listed had a metro or a dense railway before 1975
AFTER = ["riyadh", "dhaka"]
LATER = ["bangkok", "kuala_lumpur", "singapore", "manila", "cairo", "dubai", "istanbul"]
GROUPS = {"opened after the buildings (Riyadh, Dhaka)": np.isin(CITY, AFTER), "opened 1984-2009 (seven cities)": np.isin(CITY, LATER)}
GROUPS["older systems (the other cities)"] = ~np.logical_or(*GROUPS.values())
REST = ["tram stop", "stops within 800 m", "junction density", "main road"]
for year in (1975, 2000, 2020):
    x[f"built over in {year}"] = c.c[f"built_{year}"].fillna(0).to_numpy()
    if year < 2020:
        x[f"built over in {year}, around"] = c.near[0] @ x[f"built over in {year}"].to_numpy()


def effect(key, others, rows, y=None, step=cf.NEW):
    """Effect of one variable inside cities with its 95% range (areas of ~36 km2 as clusters)."""
    names = [k for k in dict.fromkeys([key, *others]) if m.within(x[k], rows).std() > 1e-6]
    X, y = m.within(x[names], rows), m.within(m.y if y is None else y, rows)
    bread = np.linalg.pinv(X.T @ X)
    w = bread @ (X.T @ y)
    g = pd.DataFrame(X * (y - X @ w)[:, None]).groupby(b.r6.to_numpy()[rows]).sum().to_numpy()
    s = np.sqrt((bread @ (g.T @ g) @ bread)[0, 0])
    return np.array([w[0], w[0] - 1.96 * s, w[0] + 1.96 * s]) * step


percent = lambda e: [round(float(100 * np.expm1(v)), 1) for v in e]
around = lambda names: [f"{k}, around" for k in names]


def equations(rail):
    local = [rail, *REST]
    return {"position in the city only": ["distance to centre", "main road"], "all causes": [*REST, "distance to centre", "jobs by car"],
            "between neighbours (as proposed)": [*REST, "centre", *around(local), cf.S]}


def after():
    out = {}
    for rail, step in {"metro station": cf.NEW, "rail, by reach": m.near(400) * np.log1p(40)}.items():
        for eq, others in equations(rail).items():
            out[f"{rail} | {eq}"] = {g: percent(effect(rail, others, i, step=step)) for g, i in GROUPS.items()} | {k: percent(effect(rail, others, CITY == k, step=step)) for k in (*AFTER, *LATER)}
            print(f"{rail} | {eq}", json.dumps(out[f"{rail} | {eq}"]), flush=True)
    return out


def ground():
    out, others = {}, ["distance to centre", "main road"]
    for g, i in {**{k: v for k, v in GROUPS.items() if "older" not in k}, **{k: CITY == k for k in (*AFTER, *LATER)}}.items():
        out[g] = {year: [round(float(100 * v), 1) for v in effect("metro station", others, i, x[f"built over in {year}"], 1.)] for year in (1975, 2000, 2020)}
        print(g, out[g], "points of land covered by buildings", flush=True)
    return out


def earlier():
    past, out, step = {"no earlier development": [], "+ 1975": [1975], "+ 1975 and 2000": [1975, 2000]}, {}, m.near(400) * np.log1p(40)
    for name, years in past.items():
        more = [f"built over in {k}{a}" for k in years for a in ("", ", around")]
        out[name] = {g: percent(effect("rail, by reach", equations("rail, by reach")["between neighbours (as proposed)"] + more, i, step=step)) for g, i in {"all cities": np.ones(len(b), bool), **GROUPS}.items()}
        print(name, json.dumps(out[name]), flush=True)
    return out


def open():
    was, out, step = x["built over in 1975"].to_numpy(), {}, m.near(400) * np.log1p(40)
    for g, i in {"all cities": np.ones(len(b), bool), **GROUPS}.items():
        for land, j in {"open in 1975 (< 10% built over)": was < .1, "built over in 1975 (> 30%)": was > .3}.items():
            out[f"{g} | {land}"] = {"hexagons": int((i & j).sum())} | {eq: percent(effect("rail, by reach", others, i & j, step=step)) for eq, others in equations("rail, by reach").items()}
            print(g, "|", land, out[f"{g} | {land}"], flush=True)
    return out


if __name__ == "__main__":
    part = sys.argv[1]
    (m.OUT / f"order_of_events_{part}.json").write_text(json.dumps(globals()[part](), indent=1, default=float))
