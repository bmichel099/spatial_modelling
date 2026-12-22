"""Do the parts of buildings give the right floor area? Buildings mapped in parts in New York against official floor area.

Official: gross floor area per tax lot, PLUTO version 26v3 (Department of City Planning), https://data.cityofnewyork.us/resource/64uk-42ks,
in data/raw_nyc/pluto/b1..b5.csv. A lot and a building are paired if the middle of the lot lies in the outline, no other lot does, and
the outline is not larger than the lot (15% margin).

without parts  recorded floors as in v1.8: the count of the outline, else its height / metres per floor
parts          mean floors of the parts, for each share of the outline that they cover

Run: python3 checks/building_parts_test.py (half a minute)     -> data/out/building_parts_new_york.json
"""
import glob
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA
from s10_floor_model import PARTS_COVER, load, raw, recorded

FT2 = .09290304


def score(d, floors):
    r = d.A * floors / d.official
    return {"typical error": round(float((r - 1).abs().median()), 3), "total / official": round(float((d.A * floors).sum() / d.official.sum()), 3),
            "within 25%": round(float(((r - 1).abs() < .25).mean()), 3)}


if __name__ == "__main__":
    c = pd.concat([pd.read_csv(p, low_memory=False, usecols=["latitude", "longitude", "lotarea", "bldgarea", "numfloors"]) for p in sorted(glob.glob(str(raw("nyc") / "pluto" / "b*.csv")))])
    c = c[(c.bldgarea > 0) & c.latitude.notna()]
    outline = gpd.read_parquet(raw("nyc") / "buildings_full.parquet", columns=["geometry"]).geometry
    middle = gpd.GeoSeries(gpd.points_from_xy(c.longitude, c.latitude), crs="EPSG:4326").to_crs(outline.crs)
    i, j = shapely.STRtree(outline.values).query(middle.values, predicate="intersects")
    q = pd.DataFrame({"row": j, "official": c.bldgarea.to_numpy()[i] * FT2, "lot": c.lotarea.to_numpy()[i] * FT2, "official_floors": c.numfloors.to_numpy()[i]})
    q = q[~q.row.duplicated(keep=False)].set_index("row")
    f = load("nyc")
    q = q.join(f[["A", "parts_share", "parts_floors", "parts_height", "known", "how"]])
    q["without"] = recorded(f.assign(parts_share=0), "nyc")[0][q.index]
    q["parts"] = recorded(f.assign(parts_share=(f.parts_share > 0).astype(float)), "nyc")[0][q.index]
    q = q[(q.A <= 1.15 * q.lot) & (q.parts_share > 0) & q.without.notna()]
    use, out = q[q.parts_share >= PARTS_COVER], {}
    groups = {"all": use, **{f"official floors {a}-{b}": use[use.official_floors.between(a, b)] for a, b in ((1, 6), (7, 12), (13, 30), (31, 200))},
              **{f"parts cover {a:.0%} to {b:.0%}": q[(q.parts_share >= a) & (q.parts_share < b)] for a, b in ((0, .5), (.5, .8), (.8, .95), (.95, 2))}}
    for name, d in groups.items():
        out[name] = {"buildings": len(d), "without parts": score(d, d.without), "parts": score(d, d.parts)}
        print(f"{name:28s} {len(d):5d} | without parts {out[name]['without parts']} | parts {out[name]['parts']}")
    (DATA / "out" / "building_parts_new_york.json").write_text(json.dumps(out, indent=1))
