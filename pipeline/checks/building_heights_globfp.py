"""Would the open height-per-building dataset 3D-GloBFP (Che et al. 2024, https://doi.org/10.5194/essd-16-5357-2024) improve our floors?

Tried on buildings with a counted number of floors, matched by location:
  now            the floor model in use, on ~5 km2 areas it did not learn from
  dataset        its height / our metres per floor
  now + dataset  a regression of log floors on both, fitted in four fifths of the areas and tried in the rest (against the same with "now" alone)
Errors are typical errors in floor area per hexagon with at least 5 such buildings.

Data: version of July 2024, one file per country, CC BY 4.0: https://zenodo.org/records/12674244 (e.g. United_Arab_Emirates.rar; unpack with bsdtar)
Run: python3 checks/building_heights_globfp.py dxb <folder>/United_Arab_Emirates.shp      (about 1 minute)
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import lightgbm as lgb
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA, SAT_SETS, WORK_CLASSES  # noqa: E402
from s10_floor_model import FOLDS, HEIGHTS, HOMES, MODELS, WORK, area_fold, floors, load  # noqa: E402


def matched(s, path):
    """Our buildings with the height that the dataset gives at the same place."""
    d, crs = load(s), SAT_SETS[s]["crs"]
    d = d[d.inside].reset_index(drop=True)
    lon, lat = Transformer.from_crs(crs, 4326, always_xy=True).transform(d.x.to_numpy(), d.y.to_numpy())
    g = gpd.read_file(path, bbox=(lon.min(), lat.min(), lon.max(), lat.max())).to_crs(crs)
    i, j = shapely.STRtree(g.geometry.values).query(shapely.points(d.x, d.y), predicate="within")
    return d.assign(dataset_m=pd.Series(g.Height.to_numpy()[j], i).groupby(level=0).max())


def unseen_fit(q, fold, columns):
    """Floors from a regression on the given columns, always predicted for areas not used to fit it. Same total floor area as counted."""
    x, y, w = np.column_stack([np.ones(len(q))] + columns), np.log(q["count"].astype(float)).to_numpy(), np.sqrt(q.A.to_numpy())
    out = np.zeros(len(q))
    for k in range(FOLDS):
        t = fold == k
        if t.any():
            out[t] = x[t] @ np.linalg.lstsq(x[~t] * w[~t, None], y[~t] * w[~t], rcond=None)[0]
    out = np.maximum(1, np.exp(out))
    return out * (q.A * q["count"]).sum() / (q.A * out).sum()


def main(s, path):
    d = matched(s, path)
    q = d[(d["count"] > 0) & d.dataset_m.notna()].copy()
    fold, now = area_fold(q.r7.to_numpy()), np.zeros(len(q))
    for k in range(FOLDS):
        if (fold == k).any():
            now[fold == k] = floors(lgb.Booster(model_file=str(MODELS / f"{k}.txt")), q[fold == k])
    now = np.maximum(1, now * json.loads((MODELS / "factor.json").read_text()).get(s, 1))
    m = pd.read_csv(HEIGHTS).query("set == @s").set_index("use").metres_per_floor
    direct = np.maximum(1, q.dataset_m / np.where(q.cls.isin(WORK_CLASSES), m[WORK], m[HOMES]))
    n, h, tall, true = np.log(now), np.log(q.dataset_m.clip(lower=2).to_numpy()), (q["count"] > 12).to_numpy(), q.A * q["count"]
    rows = {}
    for name, f in {"now": now, "dataset": direct, "now, refitted": unseen_fit(q, fold, [n, n * n]), "now + dataset": unseen_fit(q, fold, [n, n * n, h, h * n])}.items():
        f = pd.Series(f, q.index)
        error = lambda r: (lambda g: (g.f / g.t - 1).abs().median())(pd.DataFrame({"r": q[r], "f": q.A * f, "t": true, "n": 1}).groupby("r").sum().query("n >= 5"))
        rows[name] = {"error 9 ha": error("r9"), "error 70 ha": error("r8"), "towers: floor area / counted": (q.A * f)[tall].sum() / true[tall].sum(),
                      "others: floor area / counted": (q.A * f)[~tall].sum() / true[~tall].sum(), "towers: rank correlation": f[tall].corr(q["count"][tall], method="spearman")}
    print(f"{s}: matched {d.dataset_m.notna().mean():.0%} of buildings; {len(q)} with counted floors, {tall.sum()} of them above 12 floors")
    print(pd.DataFrame(rows).T.round(2).to_string())
    given = q.groupby(pd.cut(q["count"], [0, 2, 5, 12, 20, 30, 300], labels=["1-2", "3-5", "6-12", "13-20", "21-30", "31+"]), observed=True).dataset_m.median().round(0)
    print("median height given, by counted floors:", given.to_dict())
    (DATA / "out" / f"globfp_{s}.json").write_text(json.dumps({"rows": rows, "height by floors": given.to_dict()}, indent=1, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:3])
