"""Are buildings taller near a smaller centre? The rule and the reading of the result were written first: docs/smaller_centres.md. The list of
drivers of the height model stays closed, whatever comes out.

where    which centres of centres.py are smaller ones, how far every place is from one, and whether centres.py finds three business districts
         that the published list misses. No heights
effects  distance to a smaller centre as an eighth driver, beside the seven, on all three outcomes; and without the smaller centres themselves
predict  how well the equation predicts places in cities it has not seen, with and without it. Reported, decides nothing

Run from pipeline/ (after centres.py and main_centres.py):  python3 checks/smaller_centres.py where effects predict      (about a minute)
Output: data/out/smaller_centres.parquet (km per hexagon, and whether it lies in one), smaller_centres_<part>.csv
"""
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import model_height as mh
from base import OUT, SET_OF, b, city, over_cities, r2
from config import SETS
from model_height import DRIVERS, OUTCOMES, OWN, RECORDED, TALL, Y, design, effects, judge, places, spread, sums, unseen
from published_centres import in_use, local, only, text

NEW, KM = "smaller centre", OUT / "smaller_centres.parquet"
MINUTES, STATION = DRIVERS[:2]
EIGHT = np.isin(city, RECORDED)
KEY = {k: key for key, s in SETS.items() for k in s["cities"]}
MISSED = {"Canary Wharf": ("london", 51.5036, -.0196), "Shinjuku": ("tokyo", 35.6896, 139.7006), "King Abdullah Financial District": ("riyadh", 24.7626, 46.6402)}


# ---------------------------------------------------------------- where they are

def groups(sites):
    """Centre sites that touch belong to one centre. sites: site -> city. Returns site -> the first site of its centre."""
    out = {}
    for x in sites:
        stack = [] if x in out else [x]
        while stack:
            q = stack.pop()
            if q not in out and sites.get(q) == sites[x]:
                out[q] = x
                stack += h3.grid_ring(q, 1)
    return out


def km_to(sites):
    """Straight-line km from every place to the middle of the nearest of these sites of its city."""
    out = np.full(len(b), np.nan)
    for k, x in pd.Series(sites).groupby(sites).groups.items():
        lat, lon = np.array([h3.cell_to_latlng(s) for s in x]).T
        i = np.flatnonzero(city == k)
        out[i] = cKDTree(local(KEY[k], lon, lat)).query(b[["x", "y"]].to_numpy()[i])[0] / 1000
    return out


def where():
    s = pd.read_parquet(OUT / "centres.parquet").set_index("r8")
    sites, main = s.city[s.centre].to_dict(), in_use()
    group = groups(sites)
    main["touches"] = [[group[x] for x in h3.grid_disk(a, 1) if sites.get(x) == k] for a, k in zip(main.area, main.lies_in)]
    main["inside"] = [sites.get(a) == k for a, k in zip(main.area, main.lies_in)]
    published = main.id != "present centre"
    print(f"main centres in use: {len(main)}, of which {main.inside.sum()} stand in a centre of centres.py and {main.touches.map(bool).sum()} stand in or touch one"
          f" | published only: {main.inside[published].sum()} and {main.touches[published].map(bool).sum()} of {published.sum()}")
    is_main = {g for v in main.touches for g in v}
    smaller = {x: k for x, k in sites.items() if group[x] not in is_main}
    old = pd.read_parquet(OUT / "secondary_centres.parquet").set_index("r9").secondary_km.reindex(b.r9).to_numpy()
    point = {k: local(key, *v["centre"])[0] for key, q in SETS.items() for k, v in q["cities"].items()}
    middle = {x: local(KEY[k], *h3.cell_to_latlng(x)[::-1])[0] for x, k in sites.items()}
    nearest = {k: group[min((x for x in sites if sites[x] == k), key=lambda x: np.hypot(*(middle[x] - point[k])))] for k in point}
    again = km_to({x: k for x, k in sites.items() if group[x] != nearest[k]})
    print(f"the distance in the live model, rebuilt by its own rule: largest difference {1000 * np.nanmax(np.abs(again - old)):.0f} m, at {old[np.nanargmax(np.abs(again - old))]:.0f} km")
    t = pd.DataFrame({"r9": b.r9, "km": km_to(smaller), "inside": b.r8.isin(set(smaller)).to_numpy()})
    t.to_parquet(KM, index=False)
    count = lambda q: pd.Series({x: k for x, k in sites.items() if group[x] in q and x == group[x]}).value_counts()
    by = pd.DataFrame({"centres": count(set(group.values())), "main": count(is_main), "smaller": count(set(group.values()) - is_main),
                       "main now, smaller in the live model": count({g for g in is_main if g not in nearest.values()}), "median km": t.km.groupby(city).median(),
                       "share of places in one, %": 100 * t.inside.groupby(city).mean()}).fillna(0)
    print(by.round(2).to_string() + "\n", by.iloc[:, :4].sum().to_dict())
    by.to_csv(OUT / "smaller_centres_where.csv")
    s["rank"], s["of"] = s.groupby("city").activity.rank(ascending=False), s.groupby("city").activity.transform("size")
    for name, (k, lat, lon) in MISSED.items():
        x = h3.latlng_to_cell(lat, lon, 8)
        r = s.loc[x]
        near_by = min((q for q in sites if sites[q] == k), key=lambda q: h3.great_circle_distance((lat, lon), h3.cell_to_latlng(q)))
        print(f"{name}: {'FOUND' if x in sites else 'NOT found'} | {r.amenities:.0f} amenities and {r.workplaces:.0f} workplaces per hexagon, rank {r['rank']:.0f} of {r.of} | "
              f"{'smaller' if x in smaller else 'main' if x in sites else 'no'} centre of {sum(g == group.get(x) for g in group.values())} sites | nearest centre site at "
              f"{h3.great_circle_distance((lat, lon), h3.cell_to_latlng(near_by), unit='km'):.1f} km with {s.amenities[near_by]:.0f} amenities and {s.workplaces[near_by]:.0f} workplaces per hexagon")


# ---------------------------------------------------------------- the eighth driver

def add():
    """Distance to a smaller centre next to the seven drivers, for every choice of main centre. Only here: ../model_height.py does not change."""
    t = pd.read_parquet(KM).set_index("r9").reindex(b.r9)
    assert t.km.notna().all()
    for own in (OWN, mh.LARGEST, mh.PRESENT):
        own[NEW] = np.log1p(t.km.to_numpy())
    mh.CHANGE[NEW] = "2 km from a smaller centre instead of 4", np.log(3 / 5)                          # as in the live model
    return ~t.inside.to_numpy()


def table():
    keep, drivers, out = add(), [*DRIVERS, NEW], []
    X = design(drivers)
    Z, V = only(keep, X, Y)
    for j, k in enumerate(OUTCOMES):
        for name, use in {"seven drivers": DRIVERS, "with smaller centres": drivers}.items():
            t, others = judge(k, use)
            out.append(t.join(spread(k, use)[0]).join(others.add_prefix("other: ")).assign(outcome=k, equation=name))
        t, eight = effects(*sums(Z, V[:, j]), drivers), effects(*sums(Z, V[:, j], EIGHT), drivers)
        out.append(t.join(eight.add_prefix("eight: ")).assign(outcome=k, equation="without the smaller centres themselves"))
    t = pd.concat(out).rename_axis("driver").reset_index()
    t.to_csv(OUT / "smaller_centres_effects.csv", index=False)
    print(f"places in a smaller centre: {(~keep).sum()} of {len(b)}")
    t["all cities"], t["eight cities"] = ([text(*r) for r in t[c].to_numpy()] for c in (["effect", "low", "high"], ["eight: effect", "eight: low", "eight: high"]))
    t["agree"] = t.cities.astype(str) + " of " + t.of.astype(str)
    print("\nTHE SMALLER CENTRE\n" + t[t.driver == NEW][["outcome", "equation", "all cities", "P", "agree", "eight cities", "eight / all", "new city: low", "new city: high", "label", "because"]].round(3).to_string(index=False))
    print(t[(t.driver == NEW) & t.label.notna()].set_index("outcome")[[c for c in t if c.startswith("other: ")]].round(1).T.to_string())
    logs = t.assign(log=np.log1p(t.effect / 100), log8=np.log1p(t["eight: effect"] / 100)).pivot(index=["outcome", "driver"], columns="equation", values=["log", "log8"])
    left = pd.DataFrame({c: logs[c, "without the smaller centres themselves"] / logs[c, "with smaller centres"] for c in ("log", "log8")}).xs(NEW, level="driver")
    print("\npart of it that is left without the centres themselves, all and eight cities\n" + left.astype(float).round(2).to_string())
    q = t[t.driver != NEW].pivot(index=["outcome", "driver"], columns="equation", values=["all cities", "eight cities", "label"])
    change = (logs["log", "with smaller centres"] / logs["log", "seven drivers"]).astype(float)
    print("\nTHE SEVEN, without and with it\n" + q[["all cities", "label"]].assign(part=change.reindex(q.index).round(2)).drop(columns=[("label", "without the smaller centres themselves"), ("all cities", "without the smaller centres themselves")]).to_string())
    print(q.loc[TALL]["eight cities"].to_string())


def predict():
    add()
    out = []
    for name, use in {"seven drivers": DRIVERS, "with smaller centres": [*DRIVERS, NEW]}.items():
        X = design(use)
        t, o, p, _ = places("70 ha", *unseen(X, *sums(X, Y)))
        by = t.groupby("city").groups
        out += [{"outcome": k, "equation": name, "R2": over_cities({c: r2(np.log(o[k][i]), np.log(p[k][i])) for c, i in by.items()}),
                 "typical error %": 100 * over_cities({c: (p[k][i] / o[k][i] - 1).abs().median() for c, i in by.items()})} for k in OUTCOMES]
    t = pd.DataFrame(out)
    print("\nPLACES OF ~70 HA IN CITIES NOT SEEN\n" + t.pivot(index="outcome", columns="equation", values=["R2", "typical error %"]).round(3).to_string())
    t.to_csv(OUT / "smaller_centres_predict.csv", index=False)


if __name__ == "__main__":
    for part in sys.argv[1:]:
        {"where": where, "effects": table, "predict": predict}[part]()
