"""Metres per floor: is 3 m right where the map gives a building's height but not its floors?

Where a height is recorded without a floor count, observed GFA divides it by 3 m (4 m for workplaces). Part "cities" measures the real
figure in every city from the buildings with both, weighted by outline area. Part "new_york" replaces the 3 m by three rules measured
that way and compares the floor area with the city's own records (PLUTO, see checks/zoning.py):
  one figure   sum of heights / sum of floors in the city
  by height    the same within height classes (a roof and a tall ground floor weigh more on a house than on a tower)

Run: python3 checks/floor_height.py cities [set ...] ; python3 checks/floor_height.py new_york     (about 20 seconds each)
Output: data/out/floor_height_<part>.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA, FLOOR_M, WORK_CLASSES, WORK_FLOOR_M  # noqa: E402
from s10_floor_model import NAMES, ORDER, raw  # noqa: E402

CLASSES = [0, 5, 7.5, 10, 13, 20, 40, 1000]                # metres
FEWEST = 30                                                # buildings with both in a height class; else the city's one figure


def buildings(s):
    b = pd.read_parquet(raw(s) / "buildings_full.parquet", columns=["num_floors", "height", "class"])
    f = pd.read_parquet(raw(s) / "floor_features.parquet", columns=["A", "how", "inside", "ml", "known", "r9"])
    return b.join(f)[lambda d: d.inside]


def both(b):
    """Buildings with a counted number of floors and a measured height. Heights that are floors x 3.0 were typed in, not measured."""
    q = b[b.num_floors.between(1, 170) & (b.height > 2) & (b.ml != 1)]
    r = q.height / q.num_floors
    return q[r.between(2, 8) & ((r - 3).abs() > .005)]


def figures(q):
    one = float((q.A * q.height).sum() / (q.A * q.num_floors).sum())
    g = q.assign(k=pd.cut(q.height, CLASSES)).groupby("k", observed=False).apply(lambda x: (x.A * x.height).sum() / (x.A * x.num_floors).sum() if len(x) >= FEWEST else one)
    return one, g.fillna(one)


def cities(*sets):
    out = {}
    for s in sets or ORDER:
        b = buildings(s)
        q = both(b)
        one, by = figures(q)
        floor_area = b.A * b.known
        share = float(floor_area[b.how == "height"].sum() / floor_area.sum())
        out[NAMES.get(s, s)] = {"buildings": len(q), "metres per floor": round(one, 2), "by height": [round(v, 2) for v in by], "share of known floor area from heights": round(share, 2),
                                "observed GFA too high by, about": round(share * (1 - FLOOR_M / one), 2)}
        print(NAMES.get(s, s), out[NAMES.get(s, s)], flush=True)
    return out


def new_york():
    b, z = buildings("nyc"), pd.read_parquet(DATA / "out_nyc" / "zoning_r9.parquet")
    stored = pd.read_parquet(raw("nyc") / "storeys.parquet").storeys.astype(float)
    b["now"] = stored[b.index]
    one, by = figures(both(b))
    h = b.how.eq("height")
    b["one figure"] = np.where(h, np.maximum(1, b.height / one), b.now)
    b["by height"] = np.where(h, np.maximum(1, b.height / pd.cut(b.height.clip(.1), CLASSES).map(by).astype(float)), b.now)
    print("metres per floor", round(one, 2), by.round(2).to_dict())
    keep = z[(z.lot > 3e4) & (z.floor > 0)]
    b["r8"] = [None] * len(b)
    out = {}
    for k in ("now", "one figure", "by height"):
        t = (b.A * b[k]).groupby(b.r9).sum().reindex(keep.index).fillna(0)
        import h3
        site = pd.Series([h3.cell_to_parent(x, 8) for x in keep.index], keep.index)
        s = pd.DataFrame({"t": t, "o": keep.floor}).groupby(site).sum()
        s = s[site.value_counts().reindex(s.index) >= 5]
        top = s[s.o >= s.o.quantile(.9)]
        out[k] = {"total against official": round(float(t.sum() / keep.floor.sum()), 3), "typical difference per 70 ha, same total": round(float((s.t / s.t.sum() / (s.o / s.o.sum()) - 1).abs().median()), 3),
                  "densest tenth": round(float(top.t.sum() / top.o.sum()), 3)}
        print(k, out[k])
    return out


if __name__ == "__main__":
    part, *more = sys.argv[1:]
    r = globals()[part](*more)
    name = "_".join([part, *more])
    (DATA / "out" / f"floor_height_{name}.json").write_text(json.dumps(r, indent=1))
