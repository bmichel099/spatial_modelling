"""Is the floor-count model better than reading heights from satellite data alone?

new_city  each city predicted by a model that learned from the other cities only
gaps      the city's own recorded floors help, but whole ~5 km2 areas are hidden and predicted
dutch     the Dutch cities treated like any other city (OpenStreetMap floors only), against official floor area

Compared with today's alternative, GHSL height / 3 m. Tests use buildings with known floors in well-covered hexagons.
Run: python3 checks/floor_model.py [new_city|gaps|dutch ...]     -> data/out/floor_model_test.csv
"""
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA
from s10_floor_model import FLOOR_M, INPUTS, NAMES, ONE_FLOOR, ORDER, OUTLINE, SATELLITE, draw, fit, floors, load, raw, usable, well_covered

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
        o[f"error_{unit}"], o[f"corr_floors_{unit}"] = (g.p / g.t - 1).abs().median(), np.corrcoef(np.log(g.p / g.a), np.log(g.t / g.a))[0, 1]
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


def gaps(test, train):
    rows = []
    for how, inputs in (("own floors, + satellite", OUTLINE + SATELLITE), ("own floors, + Google", INPUTS)):
        p = {s: np.zeros(len(f)) for s, f in test.items()}
        for k in range(5):
            model = fit(train[train.fold != k], inputs)
            for s, f in test.items():
                hidden = (f.fold == k).to_numpy()
                p[s][hidden] = floors(model, f[hidden], inputs)
        rows += [score(f, p[s], how, s) for s, f in test.items()]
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
    for name in sys.argv[1:] or ("new_city", "gaps", "dutch"):
        rows += globals()[name](*data)
    if rows:
        r = pd.DataFrame(rows)
        r.to_csv(FILE, index=False)
        for k in ("error_r9", "error_r8", "corr_floors_r9", "total", "tall_area_captured"):
            t = r.pivot_table(index="city", columns="how", values=k, sort=False)
            t.loc["AVERAGE"] = t.mean()
            print(f"\n{k}\n{t.round(2).to_string()}")
