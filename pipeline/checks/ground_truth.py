"""Is our observed GFA right where independent measurements exist? São Paulo against lidar, Nairobi against a published study.

lidar    São Paulo: roof height above ground of every building in 60 lidar tiles (about 0.3 km2 each) up to 25 km from the
         centre, from the city's public laser survey (https://registry.opendata.aws/pmsp-lidar/, mostly 2017-2018). Needs
         laspy[lazrs]; about 2 GB passes through memory, nothing but the result is kept. A few minutes.
nairobi  Built volume and height in 2015 on a 150 m grid, from the replication files of Henderson, Regan and Venables
         (https://zenodo.org/records/3948449, CC BY 4.0): data/raw_nbo/restud/x/prepped_grid.dta
Our GFA is compared with measured built volume. Neither source says how many metres a floor has, so the total is reported as
metres of measured height per floor of ours (3-4 is plausible), and errors after giving both the same total.

Run: CITYSET=sao python3 checks/ground_truth.py lidar | CITYSET=nbo python3 checks/ground_truth.py nairobi
     -> data/out/ground_truth_<city>.json
"""
import io
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CRS_LOCAL, DATA, OUT, RAW

BUCKET = "https://laz-m3dc-pmsp.s3.sa-east-1.amazonaws.com/"
LIDAR_CRS = 31983
GROUND, BUILDING = 2, 6                       # point classes
LEAST_POINTS = 10
RINGS_KM = (0, 4, 8, 12, 16, 20, 25)


def compare(t, ours, theirs, area):
    """Agreement per unit once both have the same total, and the ratio of the totals (theirs / ours)."""
    r = t[ours] / t[theirs]
    ratio = t[theirs].sum() / t[ours].sum()
    return {"units": len(t), "ratio_of_totals": round(float(ratio), 3), "median_error_same_total": round(float((r * ratio - 1).abs().median()), 3),
            "corr_log": round(float(np.corrcoef(np.log(t[ours] / t[area]), np.log(t[theirs] / t[area]))[0, 1]), 3)}


# ---------------------------------------------------------------- São Paulo

def tile_heights(key, tree, geom, local):
    import laspy
    las = laspy.read(io.BytesIO(urllib.request.urlopen(BUCKET + urllib.parse.quote(key), timeout=300).read()))
    c = np.asarray(las.classification)
    keep = (c == GROUND) | (c == BUILDING)
    x, y = local.transform(np.asarray(las.x)[keep], np.asarray(las.y)[keep])
    z, c = np.asarray(las.z)[keep], c[keep]
    del las
    g = c == GROUND
    if g.sum() < 1000 or (~g).sum() < 1000:              # water, forest
        return pd.DataFrame()
    ground = pd.DataFrame({"i": x[g] // 25, "j": y[g] // 25, "z": z[g]}).groupby(["i", "j"]).z.median()
    x, y, z = x[~g], y[~g], z[~g]
    box = shapely.box(x.min(), y.min(), x.max(), y.max())
    inside = [k for k in tree.query(box, predicate="contains")]
    order = np.argsort(x)
    x, y, z = x[order], y[order], z[order]
    out = []
    for k in inside:
        x0, y0, x1, y1 = geom[k].bounds
        s = slice(*np.searchsorted(x, (x0, x1)))
        near = (y[s] >= y0) & (y[s] <= y1)
        hit = shapely.contains_xy(geom[k], x[s][near], y[s][near])
        zz = z[s][near][hit]
        i, j = (x0 + x1) / 2 // 25, (y0 + y1) / 2 // 25
        floor = [ground.get((i + a, j + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        floor = [v for v in floor if v is not None]
        out.append((k, len(zz), float(np.median(zz) - np.median(floor)) if len(zz) >= LEAST_POINTS and floor else np.nan))
    return pd.DataFrame(out, columns=["row", "points", "lidar_h"])


def lidar(tiles=60):
    file = RAW / "lidar_heights.parquet"
    if not file.exists():
        t = pd.read_csv(RAW / "lidar" / "sample.csv")
        to_utm = Transformer.from_crs(4326, LIDAR_CRS, always_xy=True)
        cx, cy = to_utm.transform(-46.6339, -23.5503)
        t["km"] = np.hypot((t.x0 + t.x1) / 2 - cx, (t.y0 + t.y1) / 2 - cy) / 1000
        t["ring"] = pd.cut(t.km, RINGS_KM)
        t = t.dropna(subset="ring").sort_values("km")
        t = pd.concat([g.sample(min(len(g), tiles // (len(RINGS_KM) - 1)), random_state=2) for _, g in t.groupby("ring", observed=True)])
        geom = gpd.read_parquet(RAW / "buildings_full.parquet", columns=["geometry"]).to_crs(CRS_LOCAL).geometry.values
        tree, local = shapely.STRtree(geom), Transformer.from_crs(LIDAR_CRS, CRS_LOCAL, always_xy=True)
        with ThreadPoolExecutor(3) as ex:
            parts = list(ex.map(lambda k: tile_heights(k, tree, geom, local), t.key))
        done = [p.assign(tile=k) for p, k in zip(parts, t.key) if len(p)]
        print(len(done), "of", len(t), "tiles have buildings", flush=True)
        pd.concat(done).drop_duplicates("row").to_parquet(file, index=False)
    d = pd.read_parquet(file).dropna(subset="lidar_h")
    f = pd.read_parquet(RAW / "floor_features.parquet").iloc[d.row]
    s = pd.read_parquet(RAW / "storeys.parquet").iloc[d.row]
    b = pd.read_parquet(RAW / "buildings_full.parquet", columns=["height"]).iloc[d.row]
    d["A"], d["r9"], d["src"], d["floors"], d["map_h"] = f.A.to_numpy(), f.r9.to_numpy(), s.src.to_numpy(), s.storeys.to_numpy(float), b.height.to_numpy(float)
    d["google_h"], d["gh"] = pd.read_parquet(RAW / "google_h.parquet").google_h.iloc[d.row].to_numpy(float), f.gh.to_numpy(float)
    d = d[d.lidar_h >= 2]                                                                                       # gone, or not a building
    d["ours"], d["lidar"] = d.A * d.floors, d.A * d.lidar_h
    metres = d.lidar.sum() / d.ours.sum()
    out = {"tiles": int(d.tile.nunique()), "buildings": len(d)}
    for name, g in [("all", d), *d.groupby("src")]:
        q = g.groupby("tile")[["A", "ours", "lidar"]].sum()
        tall = g.lidar_h > 40
        out[name] = {"buildings": len(g), "share_of_area": round(float(g.A.sum() / d.A.sum()), 3), "building_corr": round(float(np.corrcoef(np.log(g.floors), np.log(g.lidar_h))[0, 1]), 3),
                     "above_40m_captured": round(float(g.ours[tall].sum() * metres / max(g.lidar[tall].sum(), 1)), 3), "tiles": compare(q[q.A > 5000], "ours", "lidar", "A")}
    for source in ("map_h", "google_h", "gh"):                                                                 # the height sources themselves
        m = d[d[source] > 0]
        q = m.assign(theirs=m.A * m[source]).groupby("tile")[["A", "theirs", "lidar"]].sum()
        out[f"{source} against lidar"] = {"buildings": len(m), "height_level": round(float((m.A * m[source]).sum() / m.lidar.sum()), 3), "tiles": compare(q[q.A > 5000], "theirs", "lidar", "A")}
    return out


# ---------------------------------------------------------------- Nairobi

def nairobi():
    g = pd.read_stata(RAW / "restud" / "x" / "prepped_grid.dta", columns=["xdd", "ydd", "vol15", "cov15", "vol04", "cov04"], convert_categoricals=False).dropna(subset=["xdd", "ydd", "vol15"])
    g["h10"] = [h3.latlng_to_cell(y, x, 10) for x, y in zip(g.xdd, g.ydd)]
    t = pd.read_parquet(OUT / "hex_truth.parquet").set_index("h3")
    out = {}
    for res, side, least in ((9, "10 ha", 3), (8, "70 ha", 20)):
        g["u"] = [h3.cell_to_parent(x, res) for x in g.h10]
        study = g.groupby("u").agg(cells=("vol15", "size"), vol=("vol15", "sum"), cov=("cov15", "sum"))
        study = study[study.cells >= least]
        ours = t.assign(u=[h3.cell_to_parent(x, res) for x in t.index]).groupby("u")[["gfa", "foot", "cell_area_m2"]].sum()
        q = study.join(ours, how="inner")
        land = q.cells * 150 ** 2                                        # both as density, because the grids do not match exactly
        q["study"], q["here"], q["one"] = q.vol / land, q.gfa / q.cell_area_m2, 1.0
        q["study_cov"], q["here_cov"] = q["cov"] / land, q.foot / q.cell_area_m2
        q = q[(q.study_cov > .05) & (q.here_cov > .05)]
        q["study_height"], q["here_floors"] = q.study / q.study_cov, q.here / q.here_cov
        out[side] = {"gfa": compare(q, "here", "study", "one"), "coverage": compare(q, "here_cov", "study_cov", "one"), "floors": compare(q, "here_floors", "study_height", "one")}
    return out


if __name__ == "__main__":
    what = sys.argv[1]
    r = {"lidar": lidar, "nairobi": nairobi}[what]()
    (DATA / "out" / f"ground_truth_{'sao_paulo' if what == 'lidar' else 'nairobi'}.json").write_text(json.dumps(r, indent=1))
    print(json.dumps(r, indent=1))
