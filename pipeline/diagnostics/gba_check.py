"""GlobalBuildingAtlas (GBA, Zhu et al. 2025, ESSD; Zenodo record 18361667, CC BY-NC 4.0) as an "actual density" source.

Test only: the non-commercial licence keeps GBA out of the tool. Footprints with estimated heights (m) per 0.1° tile;
storeys = max(1, height / 3 m), GFA = footprint × storeys, split across H3 res-10 cells by overlap, as in s06c.
Compared at H3 res 9 and res 8 with the official data: 3D BAG + BAG (Dutch cities) and the London lidar sample.
Run: CITYSET=nl python3 diagnostics/gba_check.py   or   CITYSET=ldn ...   (tiles extracted to data/raw/gba/<set>_x)
"""
import sys, glob, numpy as np, pandas as pd, geopandas as gpd, h3, shapely
from pathlib import Path
from shapely.geometry import Polygon
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA, OUT, CRS_LOCAL, CITYSET

grid = pd.read_parquet(OUT / "grid.parquet")
polys = gpd.GeoDataFrame({"h3": grid.h3}, crs="EPSG:4326",
                         geometry=[Polygon([(lo, la) for la, lo in h3.cell_to_boundary(x)]) for x in grid.h3]).to_crs(CRS_LOCAL)
hull = polys.union_all().envelope
parts = []
for f in sorted(glob.glob(str(DATA / "raw" / "gba" / f"{CITYSET}_x" / "*.geojson"))):
    g = gpd.read_file(f).to_crs(CRS_LOCAL)
    g = g[g.intersects(hull)]
    if len(g): parts.append(g[["source", "height", "geometry"]])
bg = pd.concat(parts, ignore_index=True)
bg = gpd.GeoDataFrame(bg, geometry="geometry", crs=CRS_LOCAL)
bg["geometry"] = shapely.make_valid(bg.geometry.values); bg = bg[bg.area > 10].reset_index(drop=True)
bg["gfa"] = bg.area * np.maximum(1, bg.height.fillna(3) / 3.0)
print("GBA buildings", len(bg), "| footprint sources", bg.source.value_counts(normalize=True).round(2).to_dict(),
      "| median height", round(bg.height.median(), 1), flush=True)
pairs = gpd.sjoin(bg[["geometry"]], polys, predicate="intersects")
ia = shapely.area(shapely.intersection(bg.geometry.values[pairs.index.values], polys.geometry.values[pairs.index_right.values]))
sh = ia / bg.area.values[pairs.index.values]
gb = pd.DataFrame({"h3": polys.h3.values[pairs.index_right.values], "gfa_gba": bg.gfa.values[pairs.index.values] * sh,
                   "foot_gba": bg.area.values[pairs.index.values] * sh}).groupby("h3").sum()

if CITYSET == "nl":     # official data at res 10 -> compare at res 9 and 8
    o = pd.read_parquet(OUT / "hex_truth.parquet")[["h3", "gfa", "foot", "cell_area_m2", "ghsl_fsi"]]
    fp = pd.read_parquet(OUT / "hex_truth_footprint.parquet")[["h3", "gfa"]].rename(columns={"gfa": "gfa_fp"})
    t = o.merge(fp, on="h3").merge(gb, left_on="h3", right_index=True, how="left").fillna({"gfa_gba": 0, "foot_gba": 0})
    t["ghsl_gfa"] = t.ghsl_fsi.fillna(0) * t.cell_area_m2
    levels = (9, 8)
elif not (OUT / "lidar_check_r9.parquet").exists():   # no official sample yet: compare the two global sources directly
    fp = pd.read_parquet(OUT / "hex_truth.parquet")[["h3", "gfa", "foot", "cell_area_m2", "ghsl_fsi"]]
    t = fp.merge(gb, left_on="h3", right_index=True, how="left").fillna({"gfa_gba": 0, "foot_gba": 0})
    t["ghsl_gfa"] = t.ghsl_fsi.fillna(0) * t.cell_area_m2; t["gfa_fp"] = t.gfa   # reference = footprint method (tool)
    print("no lidar sample: reference is the tool's footprint method, not official data")
    levels = (9, 8)
else:                   # London: official = lidar sample at res 9 (cells fully inside a lidar tile)
    lid = pd.read_parquet(OUT / "lidar_check_r9.parquet")
    fp = pd.read_parquet(OUT / "hex_truth.parquet")[["h3", "gfa", "cell_area_m2", "ghsl_fsi"]].rename(columns={"gfa": "gfa_fp"})
    t = fp.merge(gb, left_on="h3", right_index=True, how="left").fillna({"gfa_gba": 0, "foot_gba": 0})
    t["ghsl_gfa"] = t.ghsl_fsi.fillna(0) * t.cell_area_m2
    t["h9"] = [h3.cell_to_parent(x, 9) for x in t.h3]
    t = t[t.h9.isin(lid.h9)].merge(lid[["h9", "gfa", "foot"]], on="h9")
    t[["gfa", "foot"]] = t[["gfa", "foot"]].div(t.groupby("h9").h3.transform("size"), axis=0)   # spread cell totals over children
    levels = (9,)
rows = []
for res in levels:
    t["p"] = [h3.cell_to_parent(x, res) for x in t.h3]
    g = t.groupby("p")[["gfa", "foot", "gfa_fp", "gfa_gba", "ghsl_gfa", "cell_area_m2"]].sum()
    g = g[(g.foot / g.cell_area_m2 > .05) & (g.cell_area_m2 > .5 * h3.average_hexagon_area(res, unit="m^2"))]
    for name, col in (("GlobalBuildingAtlas", "gfa_gba"), ("footprints + OSM/GHSL heights (tool)", "gfa_fp"), ("GHSL only", "ghsl_gfa")):
        ok = g[col] > 0
        rows.append({"set": CITYSET, "res": res, "source": name, "n": int(ok.sum()),
                     "rank_corr": round(g.gfa[ok].corr(g[col][ok], method="spearman"), 2),
                     "log_corr": round(np.corrcoef(np.log(g.gfa[ok]), np.log(g[col][ok]))[0, 1], 2),
                     "median_ratio": round(float(np.median(g[col][ok] / g.gfa[ok])), 2)})
r = pd.DataFrame(rows); print(r.to_string(index=False))
r.to_csv(OUT / "gba_check.csv", index=False)
