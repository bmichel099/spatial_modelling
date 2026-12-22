"""Would an open worldwide dataset with a height per building improve our floors?

globfp   3D-GloBFP (Che et al. 2024, https://doi.org/10.5194/essd-16-5357-2024), CC BY 4.0. Version of July 2024, one file per country:
         https://zenodo.org/records/12674244 (e.g. United_Arab_Emirates.rar; unpack with bsdtar)
gba      GlobalBuildingAtlas (Zhu et al. 2025, https://arxiv.org/abs/2506.04106), CC BY-NC 4.0: a benchmark only, never an input of the tool.
         Read from its copy on Source Cooperative (https://source.coop/tge-labs/globalbuildingatlas-lod1)

Tried on buildings with a counted number of floors, matched by location:
  now            the floor model in use, on ~5 km2 areas it did not learn from
  dataset        its height / our metres per floor
  now + dataset  a regression of log floors on both, fitted in four fifths of the areas and tried in the rest (against the same with "now" alone)
  trees          the same comparison with decision trees, which can learn where to trust the dataset
Errors are typical errors in floor area per hexagon with at least 5 such buildings.

Run: python3 checks/height_products.py gba dxb  |  globfp dxb <folder>/United_Arab_Emirates.shp      (about 1 minute)
Output: data/out/height_products_<dataset>_<city>.json
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.fs as pafs
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA, SAT_SETS, WORK_CLASSES  # noqa: E402
from s10_floor_model import FOLDS, HEIGHTS, HOMES, MODELS, WORK, area_fold, floors, load  # noqa: E402


def read_gba(box):
    """GlobalBuildingAtlas outlines with their height in metres inside a box (west, south, east, north): 5 degree tiles, named by their north-west corner."""
    s3 = pafs.S3FileSystem(anonymous=True, region="us-west-2", endpoint_override="s3.us-west-2.amazonaws.com", force_virtual_addressing=False)
    name = lambda v, plus, minus, digits: f"{plus if v >= 0 else minus}{abs(v):0{digits}d}"
    parts = []
    for w in range(int(box[0] // 5 * 5), int(box[2] // 5 * 5) + 1, 5):
        for b in range(int(box[1] // 5 * 5), int(box[3] // 5 * 5) + 1, 5):
            tile = f"{name(w, 'e', 'w', 3)}_{name(b + 5, 'n', 's', 2)}_{name(w + 5, 'e', 'w', 3)}_{name(b, 'n', 's', 2)}"
            f = pq.ParquetFile(s3.open_input_file(f"us-west-2.opendata.source.coop/tge-labs/globalbuildingatlas-lod1/{tile}.parquet"))
            column = {f.metadata.row_group(0).column(i).path_in_schema: i for i in range(f.metadata.num_columns)}

            def touches(g):
                low, high = (lambda c: g.column(column[c]).statistics.min), (lambda c: g.column(column[c]).statistics.max)
                return low("bbox.xmin") < box[2] and high("bbox.xmax") > box[0] and low("bbox.ymin") < box[3] and high("bbox.ymax") > box[1]
            groups = [i for i in range(f.num_row_groups) if touches(f.metadata.row_group(i))]
            if groups:
                parts.append(f.read_row_groups(groups, columns=["source", "height", "geometry"]))
    t = pa.concat_tables(parts)
    return gpd.GeoDataFrame({"source": t["source"].to_pandas(), "Height": pc.max_element_wise(t["height"], 0).to_pandas()},
                            geometry=shapely.from_wkb(t["geometry"].to_numpy()), crs=4326)


def matched(s, path=None):
    """Our buildings with the height that the dataset gives at the same place (3D-GloBFP from a file, else GlobalBuildingAtlas)."""
    d, crs = load(s), SAT_SETS[s]["crs"]
    d = d[d.inside].reset_index(drop=True)
    lon, lat = Transformer.from_crs(crs, 4326, always_xy=True).transform(d.x.to_numpy(), d.y.to_numpy())
    box = (lon.min(), lat.min(), lon.max(), lat.max())
    g = (gpd.read_file(path, bbox=box) if path else read_gba(box)).to_crs(crs)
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


def unseen_trees(q, fold, now, columns):
    """The same with decision trees on our floors, the size of the outline and the given columns of q."""
    x, y, out = q[["A"] + columns].assign(now=now), np.log(q["count"].astype(float)), np.zeros(len(q))
    settings = dict(objective="regression", learning_rate=.05, num_leaves=15, min_data_in_leaf=60, verbose=-1, seed=0)
    for k in range(FOLDS):
        t = fold == k
        if t.any():
            out[t] = lgb.train(settings, lgb.Dataset(x[~t], y[~t], weight=q.A[~t]), 150).predict(x[t])
    out = np.maximum(1, np.exp(out))
    return out * (q.A * q["count"]).sum() / (q.A * out).sum()


def main(dataset, s, path=None):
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
    estimates = {"now": now, "dataset": direct, "now, refitted": unseen_fit(q, fold, [n, n * n]), "now + dataset": unseen_fit(q, fold, [n, n * n, h, h * n]),
                 "trees: now": unseen_trees(q, fold, now, []), "trees: now + dataset": unseen_trees(q, fold, now, ["dataset_m"])}
    for name, f in estimates.items():
        f = pd.Series(f, q.index)
        error = lambda r: (lambda g: (g.f / g.t - 1).abs().median())(pd.DataFrame({"r": q[r], "f": q.A * f, "t": true, "n": 1}).groupby("r").sum().query("n >= 5"))
        rows[name] = {"error 9 ha": error("r9"), "error 70 ha": error("r8"), "towers: floor area / counted": (q.A * f)[tall].sum() / true[tall].sum(),
                      "others: floor area / counted": (q.A * f)[~tall].sum() / true[~tall].sum(), "towers: rank correlation": f[tall].corr(q["count"][tall], method="spearman")}
    print(f"{dataset}, {s}: matched {d.dataset_m.notna().mean():.0%} of buildings; {len(q)} with counted floors, {tall.sum()} of them above 12 floors")
    print(pd.DataFrame(rows).T.round(3).to_string())
    given = q.groupby(pd.cut(q["count"], [0, 2, 5, 12, 20, 30, 300], labels=["1-2", "3-5", "6-12", "13-20", "21-30", "31+"]), observed=True).dataset_m.median().round(0)
    print("median height given, by counted floors:", given.to_dict())
    (DATA / "out" / f"height_products_{dataset}_{s}.json").write_text(json.dumps({"rows": rows, "height by floors": given.to_dict()}, indent=1, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:4])
