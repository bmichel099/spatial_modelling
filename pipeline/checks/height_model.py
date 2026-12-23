"""Checks on the height model (../model_height.py). What counts as a good result was written first: docs/height_model.md, sections 1 to 3.

agree    the same effects from the scripts of the earlier tasks, and from plain least squares
tall     are effects stronger on tall floors than on average floors? And every outcome with access to jobs instead of minutes
history  the land already built over in 1975 held constant
range    does the 80% range of a site contain 80% of the sites, in cities the equation has not seen? Typical error and R2 there
cities   the weight of every city in every effect, its own effect, and the effect without it
levels   floor area from its three parts, and the levels of the cities
centres  the distance between our main centres and the published prime locations of Ahlfeldt, Albers and Behrens. Needs shape_all.zip and
         PL-data.csv from https://github.com/Ahlfeldt/AABPL-toolkit (SHAPEFILES and DATA, GlobalCities) in data/prime_locations/

Run from pipeline/:  python3 checks/height_model.py <part>      (about a minute each)     -> data/out/height_model_<part>.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import model_height as mh
from base import OUT, b, city, over_cities, r2
from model_height import COVER, DRIVERS, FLOORS, JOBS, NAMES, NEARBY, OUTCOMES, OWN, RECORDED, TALL, Y, design, effects, fit, judge, percent, places, site_range, solve, sums
from s10_floor_model import NAMES as LABEL

ALL, EIGHT = slice(None), np.isin(city, RECORDED)
text = lambda t: [f"{e:+.1f} ({l:+.1f} to {h:+.1f})" for e, l, h in zip(t.effect, t.low, t.high)]


def agree():
    import height_terrain as ht
    hf, hm, _ = ht.setup()
    names, X = [*hf.FINAL, ht.SLOPE], design()
    A, B = hm.design(names), X
    print("drivers of the two scripts, largest gap:", np.abs(A - B).max())
    for j, k in enumerate(OUTCOMES):
        y = hm.Y[{FLOORS: "floors", TALL: "tall floors", COVER: "coverage of usable land"}[k]]
        old, eight = hm.fit(A, y, draws=1), hm.fit(A, y, hm.RECORDED, draws=1)
        xx, xy = sums(X, Y[:, j])
        beta, se, without = fit(xx, xy)
        plain = np.linalg.lstsq(X, Y[:, j], rcond=None)[0]
        print(f"{k}: largest gap in effects {np.abs(old['beta'] - beta).max():.1e}, errors {np.abs(old['se'] - se).max():.1e}, without one city {np.abs(old['without'] - without).max():.1e}, eight cities "
              f"{np.abs(eight['beta'] - fit(*sums(X, Y[:, j], EIGHT))[0]).max():.1e}, plain least squares {np.abs(plain - beta).max():.1e}")


def tall():
    ratio = Y[:, 1] - Y[:, 0]                                                                         # log(tall floors / average floors)
    out = []
    for name, drivers in {"minutes": DRIVERS, "access to jobs": [JOBS, *NEARBY]}.items():
        X = design(drivers)
        t = pd.concat([effects(*sums(X, ratio, rows), drivers).assign(places=k) for k, rows in {"all cities": ALL, "eight cities": EIGHT}.items()])
        t["text"] = text(t)
        out.append(t.assign(position=name))
        print(f"\nTALL FLOORS / AVERAGE FLOORS, position by {name}: does the driver move tall floors more than average floors?\n" + t.assign(agree=t.cities.astype(str) + " of " + t.of.astype(str)).pivot(columns="places", values=["text", "agree"]).loc[drivers].to_string(), flush=True)
    pd.concat(out).rename_axis("driver").to_csv(OUT / "height_model_tall.csv")


def jobs():
    out = []
    for k in OUTCOMES:
        t, _ = judge(k, [JOBS, *NEARBY])
        print(f"\n{k.upper()}, access to jobs instead of minutes\n" + t[["effect", "low", "high", "P", "cities", "of", "eight: effect", "eight: low", "eight: high", "eight / all", "label", "because"]].round(3).to_string(), flush=True)
        out.append(t.assign(outcome=k))
    pd.concat(out).rename_axis("driver").to_csv(OUT / "height_model_jobs.csv")


def history():
    land = mh.read("causes_r9.parquet", "r9").reindex(b.r9).reset_index(drop=True)
    own, out = OWN.assign(**{f"built over in {y}": land[f"built_{y}"] for y in (1975, 2000)}), []
    for name, past in {"nothing": [], "1975": ["built over in 1975"], "1975 and 2000": ["built over in 1975", "built over in 2000"]}.items():
        X = design([*DRIVERS, *past], own=own)
        for j, k in enumerate(OUTCOMES):
            for where, rows in {"all": ALL, "eight": EIGHT}.items():
                out.append(effects(*sums(X, Y[:, j], rows), [*DRIVERS, *past]).loc[DRIVERS].assign(outcome=k, held=name, where=where))
    t = pd.concat(out).rename_axis("driver").reset_index()
    t["text"], t["log"] = text(t), np.log1p(t.effect / 100)
    print("held constant: land built over in\n" + t.pivot(index=["outcome", "where", "driver"], columns="held", values="text")[["nothing", "1975", "1975 and 2000"]].loc[list(OUTCOMES)].to_string())
    s = t[t.driver == "rail station"].pivot(index=["outcome", "where"], columns="held", values=["log", "low"])
    print("\nTHE STATION: part of the effect that is left\n" + pd.DataFrame({k: s["log", k] / s["log", "nothing"] for k in ("1975", "1975 and 2000")}).round(2).assign(low_1975=s["low", "1975"].round(1)).to_string())
    t.to_csv(OUT / "height_model_history.csv", index=False)


def check_range():
    X = design()
    xx, xy = sums(X, Y)
    out = []
    for size in ("70 ha", "9 ha"):
        t, o, p, _ = places(size, *mh.unseen(X, xx, xy))
        t["third"] = p[FLOORS].groupby(t.city).rank(pct=True).mul(3).apply(np.ceil).clip(1, 3).map({1: "lowest third", 2: "middle", 3: "highest third"})
        top = p[FLOORS].groupby(t.city).rank(pct=True) > .9
        inside = {k: pd.Series(np.nan, t.index) for k in OUTCOMES}
        for g in NAMES:                                                                               # the range of a city comes from cities whose equation saw neither
            _, _, q, _ = places(size, *mh.unseen(X, xx, xy, [g]))
            other, here = (t.set != g).to_numpy(), (t.set == g).to_numpy()
            for k in OUTCOMES:
                low, high = site_range(np.log(o[k] / q[k]).to_numpy()[other], t.set[other])
                inside[k][here] = np.log(o[k] / p[k])[here].between(low, high).astype(float)
        for k in OUTCOMES:
            e, r, level = np.log(o[k] / p[k]), inside[k], alone(k, t, o)
            by, sets_ = t.groupby("city").groups, t.groupby("set").groups
            low, high = np.exp(site_range(e.to_numpy(), t.set))
            out.append({"outcome": k, "size": size, "places": len(t), "low": low, "high": high, "inside %, cities": 100 * np.mean([r[i].mean() for i in sets_.values()]),
                    "inside %, all places": 100 * r.mean(), "typical error %": 100 * over_cities({c: (p[k][i] / o[k][i] - 1).abs().median() for c, i in by.items()}), "with the city average %": 100 * over_cities({c: (level[i] / o[k][i] - 1).abs().median() for c, i in by.items()}),
                    "R2": over_cities({c: r2(np.log(o[k][i]), np.log(p[k][i])) for c, i in by.items()}), **{f"inside %, {v}": 100 * np.mean([r[i][t.third[i] == v].mean() for i in sets_.values()]) for v in ("lowest third", "middle", "highest third")},
                    "inside %, highest tenth": 100 * np.mean([r[i][top[i]].mean() for i in sets_.values()]), "too low %, highest tenth": 100 * np.mean([(e[i][top[i]] > 0).mean() for i in sets_.values()])})
            if size == "70 ha":
                each = pd.Series({LABEL[c]: 100 * r[i].mean() for c, i in sets_.items()}).round(0).sort_values()
                print(f"\n{k}, {size}, inside the 80% range by city: " + ", ".join(f"{c} {v:.0f}" for c, v in each.items()), flush=True)
    out = pd.DataFrame(out)
    print("\n" + out.round(2).T.to_string())
    out.to_csv(OUT / "height_model_range.csv", index=False)


def alone(k, t, o):
    """What the average of the city alone gives for a place: the same level everywhere."""
    if k == TALL:                                                                                     # not a ratio of totals: the average weighted by footprint, as in model_height.places
        foot = b.groupby("r8" if t.hexagon[0] in set(b.r8) else "r9").foot.sum().reindex(t.hexagon).to_numpy()
        return (o[k] * foot).groupby(t.city).transform("sum") / pd.Series(foot).groupby(t.city).transform("sum")
    top, bottom = OUTCOMES[k]
    total = b.groupby("city")[[top, bottom]].sum()
    return t.city.map(total[top] / total[bottom])


def cities():
    X, n, out = design(), len(DRIVERS), []
    xx, xy = sums(X, Y)
    A = np.linalg.pinv(xx.sum(0))
    weight = pd.DataFrame(100 * np.stack([np.einsum("ij,jk,ik->i", A, q, A) for q in xx])[:, :n] / np.diag(A)[:n], NAMES, DRIVERS)
    print("WEIGHT OF EVERY CITY, %\n" + weight.rename(index=LABEL).round(1).to_string())
    for j, k in enumerate(OUTCOMES):
        own = pd.DataFrame([percent(solve(q, r[:, j])) for q, r in zip(xx, xy)], NAMES, DRIVERS).where(np.array([np.diag(q)[:n] > 1e-9 for q in xx]))
        print(f"\n{k.upper()}, OWN EFFECT OF EVERY CITY, %\n" + own.rename(index=LABEL).round(0).to_string(), flush=True)
        full = effects(xx, xy[:, :, j])
        lost = {c: effects(np.delete(xx, g, 0), np.delete(xy[:, :, j], g, 0)) for g, c in enumerate(NAMES)}
        e = pd.DataFrame({c: v.effect for c, v in lost.items()})
        clear = lambda v: (v.low > 0) | (v.high < 0)
        print(f"{k}, without one city: " + "; ".join(f"{d} {e.loc[d].min():+.1f} ({LABEL[e.loc[d].idxmin()]}) to {e.loc[d].max():+.1f} ({LABEL[e.loc[d].idxmax()]})" for d in DRIVERS))
        print("  range starts or stops excluding zero: " + ("; ".join(f"{d} without {LABEL[c]}" for c, v in lost.items() for d in DRIVERS if clear(v)[d] != clear(full)[d]) or "never"), flush=True)
        out.append(pd.concat([own.stack().rename("own"), weight.stack().rename("weight"), e.T.stack().rename("without")], axis=1).assign(outcome=k))
    pd.concat(out).rename_axis(["city", "driver"]).to_csv(OUT / "height_model_cities.csv")


def levels():
    t = pd.read_parquet(OUT / "height_cells.parquet")
    q = t[t["size"] == "9 ha"].set_index("hexagon").reindex(b.r9)
    foot = q[f"{COVER.split(' of ')[0]}, expected"].to_numpy() * b.usable_m2.to_numpy()
    s = pd.DataFrame({"city": city, "observed": b.gfa, "expected": q[f"{FLOORS}, expected"].to_numpy() * foot, "with observed footprint": q[f"{FLOORS}, expected"].to_numpy() * b.foot, "foot": b.foot, "expected foot": foot}).groupby("city").sum()
    r = pd.DataFrame({"average floors": s.observed / s.foot, "expected / observed, average floors": s["with observed footprint"] / s.observed, "footprint": s["expected foot"] / s.foot, "floor area": s.expected / s.observed})
    print(r.round(3).to_string())


PRIME = {"amsterdam": 1, "rotterdam": 97, "utrecht": 119, "kuala_lumpur": 55, "dubai": 31, "riyadh": 96, "london": 61, "sydney": 111, "tokyo": 117, "new_york": 79, "manila": 92, "seoul": 106,
         "singapore": 108, "sao_paulo": 112, "houston": 48, "santiago": 104, "istanbul": 50, "bangkok": 7}      # their city numbers; Manila is called Quezon City there


def centres():
    """Only a comparison: prime locations are not an input, and no centre is moved."""
    import geopandas as gpd
    from config import SETS
    prime = gpd.read_file(f"zip://{OUT.parent / 'prime_locations/shape_all.zip'}").rename(columns={"PLrankByCi": "rank", "PLID_Globa": "id"})
    share, out = pd.read_csv(OUT.parent / "prime_locations/PL-data.csv", encoding="latin1").set_index("PLID_Global").PL_TS_emp_pct, []
    for s in SETS.values():
        for k, c in s["cities"].items():
            row = {"city": c["name"]}
            if k in PRIME:
                q = prime[prime.metro_id == PRIME[k]].to_crs(s["crs"])
                p = gpd.GeoSeries(gpd.points_from_xy(*[[v] for v in c["centre"]]), crs=4326).to_crs(s["crs"]).iloc[0]
                km = q.centroid.distance(p) / 1000
                big = q["rank"].astype(int).idxmin()
                row |= {"prime locations": len(q), "nearest, km": km.min(), "largest, km": km[big], "centre inside one": bool(q.contains(p).any()), "% of tradable jobs, nearest": share.get(q.id[km.idxmin()]), "largest": share.get(q.id[big])}
            out.append(row)
    t = pd.DataFrame(out).sort_values("largest, km", ascending=False)
    print(t.round(1).to_string(index=False))
    for k in ("nearest, km", "largest, km"):
        print(f"more than 2 km from the {k.split(',')[0]}:", ", ".join(f"{r.city} ({v:.1f})" for r, v in zip(t.itertuples(), t[k]) if v > 2))
    print("not covered:", ", ".join(t.city[t["largest, km"].isna()]))
    t.to_csv(OUT / "height_model_centres.csv", index=False)


if __name__ == "__main__":
    for part in sys.argv[1:]:
        {"agree": agree, "tall": tall, "jobs": jobs, "history": history, "range": check_range, "cities": cities, "levels": levels, "centres": centres}[part]()
