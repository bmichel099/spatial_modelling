"""Errors in the height data: how much do they change the effects of the height model (../model_height.py)? Every building with recorded floors
gets a second value, the estimate of a floor model that did not see its area. What the estimates change there corrects the effects measured
on estimated floors everywhere. The rule was written first: docs/height_errors.md.

Preparation, no effects:
learn         the floor model (../s10_floor_model.py) once more, from the same buildings and with the same areas left out, but without the
              10 m height map, because it is not known which buildings that map learned from (3 minutes)
learn_cities  models that saw no building of one of the eight cities, with and without the map (5 minutes)
buildings     per city set: recorded floors and estimates of every building
hexagons      per city set: average and tall floors of every place, from recorded floors and from each kind of estimate

Run from pipeline/:  python3 checks/height_errors.py learn;  ... learn_cities;  ... buildings sel;  ... hexagons sel    (one to four minutes per city set)
Output: data/floor_models/no_map and /city_hidden (models), data/out_<set>/height_errors_*.parquet
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import geopandas as gpd
import h3
import lightgbm as lgb
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import Polygon

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import s10_floor_model as s10
from config import DATA, SETS
from s11_observed_gfa import floors_of_tallest, with_parts

EIGHT = "ldn", "nyc", "prg", "rom", "sel", "sgp", "hou", "nl"        # at least half of the floor area rests on recorded floors, without Sydney
WITH, WITHOUT, HIDDEN = s10.MODELS, DATA / "floor_models" / "no_map", DATA / "floor_models" / "city_hidden"
ALL_INPUTS = list(s10.INPUTS)
FEWER = [k for k in ALL_INPUTS if k not in s10.HEIGHT_MAP]
KINDS = {"map": (WITH, ALL_INPUTS), "no_map": (WITHOUT, FEWER)}
out = lambda s, name: DATA / f"out_{s}" / f"height_errors_{name}.parquet"


# ---------------------------------------------------------------- floor models

def learn():
    """The code of s10 itself, with a shorter list of inputs and another folder. The list is changed in place, because s10 uses it as a default."""
    s10.INPUTS[:], s10.MODELS = FEWER, WITHOUT
    s10.learn()


def sample(s):
    """The buildings of a city that s10 learns from (the draw has a fixed seed)."""
    f = s10.usable(s10.load(s))
    return s10.draw(f)[[*ALL_INPUTS, "known"]].assign(set=s) if len(f) >= s10.FEWEST else None


def learn_cities():
    HIDDEN.mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        train = pd.concat([t for t in pool.map(sample, s10.ORDER) if t is not None], ignore_index=True)
    print("buildings learned from", len(train), flush=True)
    for s in EIGHT:
        for kind, (_, inputs) in KINDS.items():
            s10.fit(train[train.set != s], inputs).save_model(HIDDEN / f"{s}_{kind}.txt")
        print(s, "done", flush=True)


# ---------------------------------------------------------------- two values per building

def buildings(s, threads=2):
    """known: recorded floors (a count, or a real measurement; heights that Microsoft estimated from imagery do not count). map, no_map: the
    estimate of every building; where floors are recorded, by the model that did not see the area. map_city, no_map_city: by the model that
    saw no building of the city (eight cities, recorded buildings only)."""
    f = s10.load(s)
    f.loc[(f.how == "height") & (f.ml == 1), "known"] = np.nan
    fold, has, shed = s10.area_fold(f.r7.to_numpy()), f.known.notna().to_numpy(), (f.cls == s10.ONE_FLOOR).to_numpy()
    t = pd.DataFrame({"known": f.known.astype("float32")})
    for kind, (folder, inputs) in KINDS.items():
        factor, floors = json.loads((folder / "factor.json").read_text()), np.zeros(len(f))
        for k in range(s10.FOLDS):
            model = lgb.Booster(model_file=folder / f"{k}.txt")
            i = ~has | (fold == k)                                                                    # recorded: one model; the others: the average of the five
            floors[i] += np.maximum(1, model.predict(f.loc[i, inputs], num_threads=threads)) / np.where(has[i], 1, s10.FOLDS)
        floors = np.where(shed, 1, np.maximum(1, factor.get(s, 1) * floors))
        if s10.covered(s) and s not in factor:                                                       # Nairobi and Cairo: Google height / 4 m, as in s10
            floors = np.where(f.google_h.notna(), s10.google_floors(f), floors)
        t[kind] = floors.astype("float32")
        if s in EIGHT:
            floors = np.maximum(1, lgb.Booster(model_file=HIDDEN / f"{s}_{kind}.txt").predict(f.loc[has, inputs], num_threads=threads))
            t.loc[has, f"{kind}_city"] = np.where(shed[has], 1, floors).astype("float32")
    now = pd.read_parquet(s10.raw(s) / "storeys.parquet")
    same = now.src.isin(["model", "google"]).to_numpy()
    print(f"{s}: {len(f):,} buildings, {has.mean():.0%} recorded with {(f.A * has)[f.inside].sum() / f.A[f.inside].sum():.0%} of the outlines | "
          f"estimates of the others against those in use: largest difference {np.abs(t["map"][same & ~has] / now.storeys[same & ~has] - 1).max():.1e}", flush=True)
    t.to_parquet(out(s, "buildings"), index=False)


# ---------------------------------------------------------------- from buildings to places

def pieces(s):
    """Which building covers how much of which res-10 hexagon, as in ../s11_observed_gfa.py."""
    grid = pd.read_parquet(DATA / f"out_{s}" / "grid.parquet", columns=["h3"]).h3
    outline = [Polygon([(lon, lat) for lat, lon in h3.cell_to_boundary(x)]) for x in grid]
    hexagon = gpd.GeoSeries(outline, crs="EPSG:4326").to_crs(SETS[s]["crs"]).values
    building = shapely.make_valid(gpd.read_parquet(s10.raw(s) / "buildings_full.parquet", columns=["geometry"]).to_crs(SETS[s]["crs"]).geometry.values)
    i, j = shapely.STRtree(building).query(hexagon, predicate="intersects")
    return pd.DataFrame({"i": pd.factorize(np.array([h3.cell_to_parent(x, 9) for x in grid]))[0][i], "j": j, "foot": shapely.area(shapely.intersection(building[j], hexagon[i]))}), \
        pd.unique(np.array([h3.cell_to_parent(x, 9) for x in grid]))


def hexagons(s):
    """Average and tall floors of every place: once for all buildings, once for the buildings with recorded floors only. Tall floors as in s11: a
    building that is mapped in parts counts with the floors of each part where its floors are recorded; an estimate is one figure per building."""
    part, r9 = pieces(s)
    part = part[part.foot > 0].groupby(["i", "j"], sort=False).foot.sum().reset_index()
    value, now = pd.read_parquet(out(s, "buildings")), pd.read_parquet(s10.raw(s) / "storeys.parquet")
    known = value.known.notna().to_numpy()[part.j]
    t = {"foot": np.bincount(part.i, part.foot, len(r9)), "foot_known": np.bincount(part.i, part.foot * known, len(r9)),
         "n": np.bincount(part.i, minlength=len(r9)), "n_known": np.bincount(part.i, known, len(r9))}
    recorded = pd.DataFrame({"storeys": value.known, "src": now.src})
    estimated, kinds = now.src.isin(["model", "google"]), [k for k in value if k != "known"]
    for name, rows, floors in [("now", slice(None), now), ("now, no_map", slice(None), now.assign(storeys=now.storeys.where(~estimated, value.no_map))), *((k, slice(None), pd.DataFrame({"storeys": value[k], "src": "model"})) for k in KINDS),
                               ("known: recorded", known, recorded), *((f"known: {k}", known, pd.DataFrame({"storeys": value[k], "src": "model"})) for k in kinds)]:
        q = part[rows].assign(gfa=lambda d: d.foot * floors.storeys.to_numpy(float)[d.j])
        t[name] = np.bincount(q.i, q.gfa, len(r9))
        q = with_parts(q, floors, s)
        t[f"{name}, tall"] = floors_of_tallest(q.i.to_numpy(), q.floors.to_numpy(), q.gfa.to_numpy()).reindex(range(len(r9))).to_numpy()
    t = pd.DataFrame(t, index=pd.Index(r9, name="r9"))
    truth = pd.read_parquet(DATA / f"out_{s}" / "hex_floors.parquet").query("res == 9").set_index("hexagon").reindex(t.index)
    has = truth.foot > 0
    gap = {k: float(np.abs(t[a][has] / truth[k][has] - 1).max()) for k, a in {"gfa": "now", "foot": "foot", "floors_top10": "now, tall"}.items()}
    print(f"{s}: {len(t):,} places | today's values rebuilt, largest difference {gap} | {t.foot_known.sum() / t.foot.sum():.0%} of the outlines recorded", flush=True)
    t.reset_index().to_parquet(out(s, "places"), index=False)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        globals()[sys.argv[1]]()
    for s in sys.argv[2:]:
        globals()[sys.argv[1]](s)
