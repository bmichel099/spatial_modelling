"""Which published method should define a centre? Compared on the same activity data, for the ~70 ha sites the tool uses.

Activity = amenities + workplaces (Overture places) per hexagon of the site.
  rule until v1.3   at least twice the activity 0.6-1.4 km away, and top fifth of the city
  McMillen          log activity above a smooth surface of the city (locally weighted regression on location, nearest 50% of
                    the sites), by more than 1.64 or 1.96 local standard errors: the 10% and 5% levels of McMillen (2001) as
                    applied to Paris by Garcia-Lopez, Hemet & Viladecans-Marsal
  dartboard         activity above 99% of what ~70 ha would hold if the city's hexagons were shuffled (de Bellefon et al. 2019)
  main centres      activity above that of 99.5% of the city's sites, the threshold of Prime Locations (Ahlfeldt et al. 2026)
Tests: official centres of four cities; official office, shop and service floor area of the four Dutch cities (BAG; the same
method applied to those records gives the "true" centres); the same map with 30% of the places missing.
Run: python3 checks/centre_methods.py [window]     window = also vary the settings      -> data/out/centre_methods.json
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import centres
import model_v20 as m
from centre_definition import official

NL = ["amsterdam", "rotterdam", "den_haag", "utrecht"]
inside = set(m.cells.r9)
sites = m.b.groupby("r8").agg(city=("city", "first"), n=("r9", "size"), fsi=("log_fsi", lambda v: np.exp(v).mean()), ctx=("ctx0", lambda v: np.exp(v).mean()))
OWN = {s: [x for x in h3.cell_to_children(s, 9) if x in inside] for s in sites.index}
CITY = sites.city.to_numpy()
XY = np.array([h3.cell_to_latlng(s) for s in sites.index])


def per_hexagon(count):
    return np.array([sum(count.get(x, 0) for x in OWN[s]) / len(OWN[s]) for s in sites.index])


@lru_cache
def weights(share):
    return [(i, centres.smoother(sites.index[i], share)) for i in (np.flatnonzero(CITY == k) for k in np.unique(CITY))]


def lwr_z(activity, share=.5, plus=.5):
    z = np.zeros(len(activity))
    for i, w in weights(share):
        z[i] = centres.above_surface(activity[i] + plus - .5, w)
    return z


def dartboard(count, level=.99):
    out = np.zeros(len(sites))
    for k in np.unique(CITY):
        out[CITY == k] = centres.by_chance([count.get(x, 0) for s in sites.index[CITY == k] for x in OWN[s]], level)
    return out


def rule_v13(count):
    a = per_hexagon(count)
    near = [[x for x in set().union(*(h3.grid_disk(z, max(m.RINGS)) for z in OWN[s])) - set(OWN[s]) if x in inside] for s in sites.index]
    around = np.array([sum(count.get(x, 0) for x in v) / max(len(v), 1) for v in near])
    return ((a + .5) / (around + .5) >= 2) & (a >= pd.Series(a).groupby(CITY).transform(lambda v: v.quantile(.8)).to_numpy())


def core(flag, activity):
    """The connected group of flagged sites around the city's most active site: the city centre itself."""
    out = np.zeros(len(flag), bool)
    place = {s: q for q, s in enumerate(sites.index)}
    for k in np.unique(CITY):
        i = np.flatnonzero((CITY == k) & flag)
        todo, seen = [i[np.argmax(activity[i])]], set()
        while todo:
            q = todo.pop()
            if q not in seen:
                seen.add(q)
                todo += [place[x] for x in h3.grid_disk(sites.index[q], 1) if x in place and flag[place[x]] and CITY[place[x]] == k]
        out[list(seen)] = True
    return out


def methods(count, extra=False):
    a = per_hexagon(count)
    z = lwr_z(a)
    d = a > dartboard(count)
    top = a > pd.Series(a).groupby(CITY).transform(lambda v: v.quantile(.995)).to_numpy()
    out = {"rule until v1.3": rule_v13(count), "McMillen 5% level (1.96)": z > 1.96, "McMillen 10% level (1.64)": z > 1.64, "dartboard 1% level": d, "main centres (top 0.5%)": top,
           "McMillen 10% or dartboard": (z > 1.64) | d, "McMillen 10% or city core": (z > 1.64) | core(d, a), "McMillen 5% or city core": (z > 1.96) | core(d, a)}
    if extra:
        for share in (.3, .7):
            out[f"McMillen 10%, nearest {share:.0%}"] = lwr_z(a, share) > 1.64
        for level in (.95, .995):
            out[f"McMillen 10% or dartboard {1 - level:.1%}"] = (z > 1.64) | (a > dartboard(count, level))
        for plus in (.1, 1):
            out[f"McMillen 10%, log(activity + {plus})"] = lwr_z(a, plus=plus) > 1.64
    return out


def same_as_busiest(flag, density, where):
    """Of the k sites a method marks in a city, the share that is among the k sites with most official floor area per hectare."""
    rank = pd.Series(density).groupby(CITY).rank(ascending=False).to_numpy()
    k = pd.Series(flag).groupby(CITY).transform("sum").to_numpy()
    return float((flag & (rank <= k))[where].sum() / flag[where].sum())


def found(flag, off):
    on = set(sites.index[flag])
    return [float(np.mean([x in on for x in off.r8])), float(np.mean([bool(on & set(h3.grid_disk(x, 1))) for x in off.r8]))]


if __name__ == "__main__":
    extra = len(sys.argv) > 1
    count = pd.read_parquet(m.OUT / "activity_r9.parquet").set_index("r9").activity.to_dict()
    flags = methods(count, extra)
    thin = methods({x: v for x, v in zip(count, np.random.default_rng(1).binomial(np.array(list(count.values()), int), .7))}, extra)
    nl = pd.read_parquet(m.OUT / "official_activity_nl.parquet").set_index("r9").official_m2.to_dict()
    dutch, floor = np.isin(CITY, NL), per_hexagon(nl)
    true = lwr_z(floor, plus=100) > 1.64                                                # m2 per hexagon
    total = floor * [len(OWN[s]) for s in sites.index]
    area = np.array([len(OWN[s]) for s in sites.index])
    off = official()
    off = off[off.r8.isin(sites.index)]
    enough, out = sites.n.to_numpy() >= 3, {}
    print(f"{len(off)} official centres; Dutch true centres {true[dutch].mean():.1%} of land, {total[dutch & true].sum() / total[dutch].sum():.0%} of official floor area")
    for k, f in flags.items():
        by = pd.Series(f[enough]).groupby(CITY[enough]).mean()
        out[k] = r = {"share of sites": float(f[enough].mean()), "by city": by.round(3).to_dict(), "official centres": found(f, off),
                      "Dutch land": float(f[dutch].mean()), "Dutch floor area": float(total[dutch & f].sum() / total[dutch].sum()),
                      "Dutch correct": float((f & true)[dutch].sum() / f[dutch].sum()), "Dutch found": float((f & true)[dutch].sum() / true[dutch].sum()),
                      "Dutch same as busiest": same_as_busiest(f, total / area, dutch),
                      "density over surroundings": float(np.median((sites.fsi / sites.ctx)[f])),
                      "stable": float((f & thin[k]).sum() / (f | thin[k]).sum()) if k in thin else None}
        print(f"{k:34s} {r['share of sites']:5.1%} ({by.min():.0%} {by.idxmin()}–{by.max():.0%} {by.idxmax()}) | official {r['official centres'][0]:.0%}/{r['official centres'][1]:.0%} | Dutch {r['Dutch land']:.1%} land, "
              f"{r['Dutch floor area']:.0%} floor area, {r['Dutch correct']:.0%} correct, {r['Dutch found']:.0%} found, {r['Dutch same as busiest']:.0%} among the busiest | x{r['density over surroundings']:.2f} | stable {r['stable'] or float('nan'):.0%}")
    f = flags["McMillen 10% or dartboard"]
    print("missed by McMillen 10% or dartboard:", off[~off.r8.isin(sites.index[f])].groupby("city").name.apply(list).to_dict())
    # is the gain over the old rule on Dutch records more than chance? ~36 km2 areas drawn again 2,000 times
    old, block = flags["rule until v1.3"], np.array([h3.cell_to_parent(x, 6) for x in sites.index])
    share = pd.DataFrame({"block": block, "new": f, "old": old, "new hit": f * total, "old hit": old * total, "all": total})[dutch].groupby("block").sum().to_numpy(float)
    rng = np.random.default_rng(0)
    lift = lambda t: (t[2] / t[0]) / (t[3] / t[1])                                          # official floor area per marked site, new against old
    draws = [lift(share[rng.integers(0, len(share), len(share))].sum(axis=0)) for _ in range(2000)]
    out["official floor area per marked site, new / old"] = [float(lift(share.sum(axis=0))), *np.quantile(draws, [.025, .975]).round(2).tolist()]
    print("official floor area per marked site, new against old rule:", out["official floor area per marked site, new / old"])
    (m.OUT / ("centre_methods_settings.json" if extra else "centre_methods.json")).write_text(json.dumps(out, indent=1, ensure_ascii=False))
