"""Step 12 – export the v0.9 results for the web map (web/data/).

city/<city>.json  one file per city, loaded when the city is opened: {"c": cells, "g": outlines}
             c: built cells: [h3, observed GFA, predicted GFA, baseline from surroundings, then the uplift parts in the
                order of summary.groups, amenities per hectare]; all GFA in m2 per hectare; baseline + parts = predicted
                other cells: [h3, observed GFA, reason not judged]
             g: hexagon outlines in the same order as c: [lon1, lat1, ..., lon6, lat6]
context.json large water bodies (simplified), train/metro stations, city centres
summary.json accuracy and per-city figures (from s17_split_model.py)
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
c = pd.read_parquet(OUT / "v09_cells.parquet"); summ = json.loads((OUT / "v09_summary.json").read_text()); GROUPS = summ["groups"]
import h3, shutil
for f in ("cells.json", "geom.json"):  # single-file layout before v0.8
    (WEB / f).unlink(missing_ok=True)
shutil.rmtree(WEB / "city", ignore_errors=True); (WEB / "city").mkdir(parents=True)
for k, cc in c.groupby("city", sort=False):
    lines = []
    for x in cc.to_dict("records"):
        if x["built"]:
            v = [round(x["base_ha"])] + [round(x["part_" + g]) for g in GROUPS]     # rounded parts still add up to the prediction
            rec = [x["r9"], round(x["obs_ha"]), sum(v)] + v + [round(x["am_ha"], 1)]
        else:
            rec = [x["r9"], round(x["fsi"] * 1e4), x["mask"] or "edge of the study area"]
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
(WEB / "summary.json").write_text(json.dumps(summ, indent=1))
for f in sorted(WEB.rglob("*.json")): print(f.relative_to(WEB), round(f.stat().st_size / 1e6, 2), "MB")
print("water polygons", len(polys), "stations", len(stations))
