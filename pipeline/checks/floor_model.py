"""Is the floor-count model better than reading heights from satellite data alone?

new_city  each city predicted by a model that learned from the other cities only
google    cities with Google heights, each predicted from the others, against Google height / 4 m; and metres per counted floor
gaps      the city's own recorded floors help, but whole ~5 km2 areas are hidden and predicted
dutch     the Dutch cities treated like any other city (OpenStreetMap floors only), against official floor area

Compared with today's alternative, GHSL height / 3 m. Tests use buildings with known floors in well-covered hexagons.
Run: python3 checks/floor_model.py [new_city|google|gaps|dutch ...]     -> data/out/floor_model_test.csv
"""
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA
from s10_floor_model import FLOOR_M, INPUTS, NAMES, ONE_FLOOR, ORDER, OUTLINE, SATELLITE, covered, draw, google_floors, fit, floors, load, raw, usable, well_covered

FILE = DATA / "out" / "floor_model_test.csv"
MOST_TESTED, FEWEST = 150_000, 4_000


def area_fold(r7, k=5):
    cells, i = np.unique(r7, return_inverse=True)
    return np.random.default_rng(7).integers(0, k, len(cells))[i]


def samples():
    """Per city: buildings to test on (whole ~70 ha sites) and the sample the model learns from."""
    test, train = {}, []
    for s in ORDER:
        f = load(s)
        f["fold"] = area_fold(f.r7.to_numpy())
        f = usable(f)
        if len(f) < FEWEST:
            continue
        train.append(draw(f).assign(set=s))
        sites = pd.Series(f.r8.unique())
        test[s] = f[f.r8.isin(sites.sample(frac=min(1, MOST_TESTED / len(f)), random_state=1))]
    return test, pd.concat(train, ignore_index=True)


def score(f, p, how, s):
    a, t, p = f.A.to_numpy(), f.known.to_numpy(), np.maximum(1, np.nan_to_num(np.asarray(p, float), nan=1))
    o = {"how": how, "city": NAMES[s], "buildings": len(f), "corr_building": np.corrcoef(np.log(t), np.log(p))[0, 1], "total": (a * p).sum() / (a * t).sum()}
    tall = t > 12
    o["tall_area_captured"] = (a * p)[tall].sum() / (a * t)[tall].sum() if tall.sum() >= 50 else np.nan
    for unit, smallest in (("r9", 3_000), ("r8", 20_000)):
        g = pd.DataFrame({"u": f[unit].to_numpy(), "a": a, "t": a * t, "p": a * p}).groupby("u").sum()
        g = g[g.a > smallest]
        predicted, true = np.log(g.p / g.a), np.log(g.t / g.a)
        o[f"error_{unit}"], o[f"corr_floors_{unit}"] = (g.p / g.t - 1).abs().median(), np.corrcoef(predicted, true)[0, 1]
        o[f"slope_{unit}"] = np.polyfit(predicted, true, 1)[0]                 # above 1: tall areas too low and low areas too high
    return o


def ghsl(f):
    return np.where(f.cls == ONE_FLOOR, 1, f.gh / FLOOR_M)


def new_city(test, train):
    rows = [score(f, ghsl(f), "GHSL", s) for s, f in test.items()]
    for s, f in test.items():
        others = train[train.set != s]
        for how, inputs in (("new city, outlines", OUTLINE), ("new city, + satellite", OUTLINE + SATELLITE)):
            rows.append(score(f, floors(fit(others, inputs), f, inputs), how, s))
    return rows


def google(test, train):
    rows = []
    for s, f in ((s, f) for s, f in test.items() if covered(s)):
        others = train[train.set != s]
        same = others[[covered(o) for o in others.set]]
        rows += [score(f, google_floors(f), "Google / 4 m", s),
                 score(f, floors(fit(others), f), "new city, all cities", s), score(f, floors(fit(same), f), "new city, Google cities", s)]
    for s in (s for s in ORDER if covered(s)):
        c = load(s)
        c = c[c.inside & (c.how == "floors") & (c.known >= 2) & (c.cls != ONE_FLOOR) & c.google_h.notna()]
        print(f"{NAMES[s]:13s} {len(c):6d} buildings with counted floors: {(c.A * c.google_h).sum() / (c.A * c.known).sum():.2f} m of Google height per floor")
    return rows


def gaps(test, train):
    rows = []
    with_google = train.set.map({s: covered(s) for s in ORDER})
    google_cities = [s for s in test if covered(s)]
    for how, inputs, learn, cities in (("own floors, + satellite", OUTLINE + SATELLITE, train, list(test)), ("own floors, + Google", INPUTS, train, list(test)),
                                       ("own floors, + Google, Google cities only", INPUTS, train[with_google], google_cities)):
        p = {s: np.zeros(len(test[s])) for s in cities}
        for k in range(5):
            model = fit(learn[learn.fold != k], inputs)
            for s, f in ((s, test[s]) for s in cities):
                hidden = (f.fold == k).to_numpy()
                p[s][hidden] = floors(model, f[hidden], inputs)
        rows += [score(test[s], p[s], how, s) for s in cities]
    return rows


def dutch(test, train):
    f = load("nl")
    counts = pd.read_parquet(raw("nl") / "buildings_full.parquet", columns=["num_floors", "height"])
    osm = counts.num_floors.where(counts.num_floors.between(1, 170))
    f, osm, height = f[f.inside], osm[f.inside], counts.height.fillna(0)[f.inside]
    others, inputs = train[train.set != "nl"], OUTLINE + SATELLITE
    own = f.assign(known=osm.astype(float))[well_covered(f, osm.notna()) & osm.notna()]
    official = pd.read_parquet(DATA / "out" / "hex_truth.parquet", columns=["h3", "gfa", "foot", "cell_area_m2"])
    for how, p in (("GHSL", ghsl(f)), ("model, new city", floors(fit(others, inputs), f, inputs)),
                   ("model, with Dutch OpenStreetMap floors", floors(fit(pd.concat([others, draw(own, seed=1)]), inputs), f, inputs)),
                   ("official floors (best possible)", f.known.fillna(1))):
        p = pd.Series(np.maximum(1, np.nan_to_num(np.asarray(p, float), nan=1)), index=f.index)
        if not how.startswith("official"):
            p = osm.fillna((height / FLOOR_M).clip(lower=1).where(height > 0, p))
        for unit, res in (("r9", 9), ("r8", 8)):
            q = official.groupby([h3.cell_to_parent(x, res) for x in official.h3])[["gfa", "foot", "cell_area_m2"]].sum()
            q["p"] = (f.A * p).groupby(f[unit]).sum()
            q = q[(q.foot / q.cell_area_m2 > .05) & (q.p > 0) & (q.cell_area_m2 > .5 * h3.average_hexagon_area(res, unit="m^2"))]
            off = np.abs(q.p / q.p.sum() / (q.gfa / q.gfa.sum()) - 1).median()
            print(f"{how:40s} {unit} correlation {np.corrcoef(np.log(q.p), np.log(q.gfa))[0, 1]:.3f} | typical error, same total {off:.3f} | total {q.p.sum() / q.gfa.sum():.2f}", flush=True)
    return []


if __name__ == "__main__":
    data, rows = samples(), []
    for name in sys.argv[1:] or ("new_city", "google", "gaps", "dutch"):
        rows += globals()[name](*data)
    if rows:
        r = pd.DataFrame(rows)
        r.to_csv(FILE, index=False)
        for k in ("error_r9", "error_r8", "corr_floors_r9", "slope_r9", "slope_r8", "total", "tall_area_captured"):
            t = r.pivot_table(index="city", columns="how", values=k, sort=False)
            t.loc["AVERAGE"] = t.mean()
            print(f"\n{k}\n{t.round(2).to_string()}")
