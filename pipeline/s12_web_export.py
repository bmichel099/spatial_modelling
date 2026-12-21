"""Step 12 – export the v0.6 results for the web map (web/data/).

city/<city>.json  one file per city, loaded when the city is opened: {"c": cells, "g": outlines}
             c: one record per hexagon: [h3, city, fsi, typical, low, achievable, coverage, storeys,
                height, use, gap, drivers, null, drivers outside the reference range] for built cells,
                [h3, city, fsi, null, ..., mask] for the rest
             g: hexagon outlines in the same order as c: [lon1, lat1, ..., lon6, lat6]
context.json large water bodies (simplified), train/metro stations, city centres
summary.json validation and per-city figures (from s11_v06.py)
"""
import json, numpy as np, pandas as pd, geopandas as gpd
from sklearn.cluster import DBSCAN
from config import OUT, RAW, CITIES, CRS_LOCAL, DATA
# every city set shown on the map: (raw folder, output folder, local CRS)
from config import SAT_SETS
SETS = [(DATA / "raw", DATA / "out", "EPSG:28992")] + [(DATA / f"raw_{k}", DATA / f"out_{k}", v["crs"]) for k, v in SAT_SETS.items()]
CENTRES = {**{k: [v["name"], v["centre"][0], v["centre"][1]] for k, v in CITIES.items()},
           **{k: [v["name"], v["centre"][0], v["centre"][1]] for s_ in SAT_SETS.values() for k, v in s_["cities"].items()}}

WEB = OUT.parents[1] / "web" / "data"
c = pd.read_parquet(OUT / "v06_cells.parquet")
r2 = lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), 2)
import h3, shutil
for f in ("cells.json", "geom.json"):  # single-file layout before v0.8
    (WEB / f).unlink(missing_ok=True)
shutil.rmtree(WEB / "city", ignore_errors=True); (WEB / "city").mkdir(parents=True)
for k, cc in c.groupby("city", sort=False):
    lines = []
    for x in cc.itertuples():
        if x.built:
            rec = [x.r9, x.city, r2(x.fsi), r2(x.typical), r2(x.low), r2(x.achievable), r2(x.gsi), r2(x.storeys), r2(x.height),
                   x.use, x.gap, json.loads(x.drivers), None, int(x.outside_range)]
        else:
            rec = [x.r9, x.city, r2(x.fsi), None, None, None, r2(x.gsi), None, None, x.use, None, None, x.mask]
        lines.append(json.dumps(rec, separators=(",", ":")))
    # hexagon outlines, same order as the cells (so the page needs no H3 library)
    geom = [json.dumps([round(v, 5) for la, lo in h3.cell_to_boundary(x) for v in (lo, la)], separators=(",", ":")) for x in cc.r9]
    (WEB / "city" / f"{k}.json").write_text('{"c":[\n' + ",\n".join(lines) + '\n],\n"g":[\n' + ",\n".join(geom) + "\n]}\n")

polys, stations = [], []
for raw, out, crs in SETS:
    if not (out / "study_areas.gpkg").exists(): continue
    sa = gpd.read_file(out / "study_areas.gpkg", layer="urban_centre").to_crs(crs).buffer(1500).union_all()
    w = gpd.read_parquet(raw / "overture_water.parquet").to_crs(crs)[["geometry"]]
    w = gpd.GeoDataFrame(geometry=[w.union_all().intersection(sa)], crs=crs).explode(index_parts=False)
    w = w[w.area > 200_000].simplify(40).to_crs("EPSG:4326")
    for g in w.geometry:
        for p in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            if p.is_empty: continue
            polys.append([[[round(a, 4), round(b, 4)] for a, b in p.exterior.coords]] +
                         [[[round(a, 4), round(b, 4)] for a, b in ring.coords] for ring in p.interiors if len(ring.coords) > 6])
    st = gpd.read_parquet(raw / "overture_transit.parquet").to_crs(crs)
    st = st[st["mode"].isin(["rail", "metro"]) & st.within(sa)]
    for m, g in st.groupby("mode"):
        xy = np.c_[g.geometry.x, g.geometry.y]; lab = DBSCAN(eps=150, min_samples=1).fit_predict(xy)
        pts = gpd.GeoSeries(gpd.points_from_xy(*pd.DataFrame(xy).groupby(lab).mean().values.T), crs=crs).to_crs("EPSG:4326")
        stations += [[m, round(p.x, 4), round(p.y, 4)] for p in pts]
ctx = {"water": polys, "stations": stations, "centres": CENTRES}
(WEB / "context.json").write_text(json.dumps(ctx, separators=(",", ":")))
(WEB / "summary.json").write_text((OUT / "v06_summary.json").read_text())
for f in sorted(WEB.rglob("*.json")): print(f.relative_to(WEB), round(f.stat().st_size / 1e6, 2), "MB")
print("water polygons", len(polys), "stations", len(stations))
