"""How far off is observed GFA in the four Dutch cities, where an official register can tell?

The Dutch cities are treated like every other city (s08-s11). This script works out the same floor area from official data (3D BAG
and the register of buildings and addresses, BAG; download: dutch_download.py) and compares the two. Nothing of it enters the tool.

Official GFA of a building = outline x roof height (70th percentile of the roof, above ground) / metres per floor. Metres per floor
are measured as in s10, from Dutch buildings with official height and a counted number of floors: one figure for homes, one for
workplaces; 6 m for industry and for large buildings without an address. The register's own floor counts are not used: they are model
estimates and run 20% above the floors that people counted.

official   data/out_nl/hex_official.parquet (GFA per hexagon)                                   about 1 minute
compare    typical difference by city for 9 and 70 ha, level, tall places
Run: CITYSET=nl python3 checks/dutch_official.py official compare
"""
import glob
import json
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CRS_LOCAL, DATA, OUT, RAW, WORK_CLASSES  # noqa: E402
from s10_floor_model import measured, own_figure  # noqa: E402

INDUSTRY_FLOOR_M, LARGE_M2 = 6.0, 1000


def read(folder):
    d = [pd.read_parquet(f) for f in glob.glob(str(RAW / folder / "*.parquet"))]
    return pd.concat([x for x in d if len(x)], ignore_index=True).drop_duplicates("identificatie")


def buildings():
    b = read("bag3d")
    for k in ("b3_h_70p", "b3_h_maaiveld", "b3_opp_grond"):
        b[k] = pd.to_numeric(b[k], errors="coerce").astype(float)
    b["height"] = b.b3_h_70p - b.b3_h_maaiveld
    b["shape"] = shapely.make_valid(shapely.from_wkb(b.wkb.values))
    return b[(b.height > 1.5) & (b.b3_opp_grond > 0) & (shapely.area(b["shape"]) > 0)].reset_index(drop=True)


def main_use(b):
    """homes, industry, work or unknown: the use with the largest share of the registered floor area."""
    v = read("vbo")
    v = v[v.status.str.contains("in gebruik|Verbouw", case=False, na=False)]
    m2, purpose = pd.to_numeric(v.oppervlakte, errors="coerce"), v.gebruiksdoel.astype(str)
    use = np.select([purpose.str.contains("woonfunctie"), purpose.str.startswith("industriefunctie")], ["homes", "industry"], "work")
    t = m2.where(m2.between(1, 100_000)).groupby([v.pandidentificatie.astype(str).str.split(",").str[0].str.strip(), use]).sum().unstack(fill_value=0)
    share = t.div(t.sum(axis=1), axis=0).reindex(b.identificatie.str.replace("NL.IMBAG.Pand.", "", regex=False))
    return np.select([share.isna().all(axis=1), share.homes >= .5, share.industry >= .5], ["unknown", "homes", "industry"], "work")


def metres_per_floor(b):
    f = pd.read_parquet(RAW / "floor_features.parquet")
    shapes = gpd.read_parquet(RAW / "buildings_full.parquet", columns=["geometry"]).geometry
    i, j = shapely.STRtree(b["shape"].values).query(shapely.point_on_surface(shapes.values), predicate="intersects")
    height = np.zeros(len(f))
    height[i] = b.height.to_numpy()[j]
    q = measured(f.assign(height=height, ml=0))
    work = q.cls.isin(WORK_CLASSES)
    return own_figure(q[~work])[0], own_figure(q[work])[0]


def official():
    b, grid = buildings(), pd.read_parquet(OUT / "grid.parquet")
    use, (home, work) = main_use(b), metres_per_floor(b)
    industry = (use == "industry") | ((use == "unknown") & (b.b3_opp_grond > LARGE_M2))
    floors = np.maximum(1, b.height / np.select([industry, use == "work"], [INDUSTRY_FLOOR_M, work], home))
    outline = [Polygon([(lon, lat) for lat, lon in h3.cell_to_boundary(x)]) for x in grid.h3]
    hexagon = gpd.GeoSeries(outline, crs="EPSG:4326").to_crs(CRS_LOCAL).values
    i, j = shapely.STRtree(b["shape"].values).query(hexagon, predicate="intersects")
    share = shapely.area(shapely.intersection(b["shape"].values[j], hexagon[i])) / shapely.area(b["shape"].values[j])
    foot = b.b3_opp_grond.to_numpy()[j] * share
    t = grid[["h3", "city", "cell_area_m2"]].copy()
    for name, v in (("gfa", foot * floors.to_numpy()[j]), ("foot", foot)):
        t[name] = np.bincount(i, v, len(grid))
    t.to_parquet(OUT / "hex_official.parquet", index=False)
    print(f"official GFA {t.gfa.sum() / 1e6:.0f} million m2 | metres per floor: homes {home:.2f}, workplaces {work:.2f}")


def compare():
    ours, true = (pd.read_parquet(OUT / f"{k}.parquet").set_index("h3") for k in ("hex_truth", "hex_official"))
    t, out = true.join(ours[["gfa", "foot"]], rsuffix="_ours"), {}
    for name, res, fewest in (("9 ha", 9, 3), ("70 ha", 8, 25)):
        g = t.groupby([[h3.cell_to_parent(x, res) for x in t.index], "city"]).agg(n=("gfa", "size"), area=("cell_area_m2", "sum"), gfa=("gfa", "sum"), ours=("gfa_ours", "sum"), foot=("foot", "sum")).reset_index("city")
        g = g[(g.n >= fewest) & (g.foot / g.area > .05) & (g.ours > 0)]
        level = g.groupby("city")[["ours", "gfa"]].transform("sum")
        g["off"] = np.abs(g.ours / g.gfa - 1)
        g["off_level"] = np.abs(g.ours / g.gfa / (level.ours / level.gfa) - 1)
        g["dense"] = g.gfa / g.area >= (g.gfa / g.area).groupby(g.city).transform(lambda v: v.quantile(.9))
        for city, q in [*g.groupby("city"), ("all four", g)]:
            d = q[q.dense]
            out[f"{city}, {name}"] = {"places": len(q), "typical difference": q.off.median(), "typical difference, same city total": q.off_level.median(),
                                      "ours / official": q.ours.sum() / q.gfa.sum(), "correlation of logs": np.corrcoef(np.log(q.ours), np.log(q.gfa))[0, 1],
                                      "densest tenth, ours / official": d.ours.sum() / d.gfa.sum(), "densest tenth, typical difference": d.off.median()}
    print(pd.DataFrame(out).T.round(3).to_string())
    (DATA / "out" / "dutch_official.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    for part in sys.argv[1:]:
        globals()[part]()
