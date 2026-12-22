"""Dutch cities – observed GFA per hexagon from official data (3D BAG + BAG), plus the water and park shares.

Per building (3D BAG lod12): height = 70th percentile roof height - ground level; storeys = height / metres per floor, as in every
other city: the figures measured for homes and for other buildings (floor_heights.csv, step "heights" of s10), and 6 m for industry
and for large buildings without units. The storey counts of the 3D BAG (b3_bouwlagen) are not used: they are estimates and run 20%
above the storeys that people counted on the same buildings. Check against the registered usable area: checks/floor_height.py dutch;
GFA = footprint x storeys. Buildings are split across hexagons in proportion to their footprint area.
Per building use: BAG units' usable floor area by function, as shares of the building's GFA.
Per hexagon (footprint-weighted):
  FSI = GFA / hexagon area; GSI = footprint / hexagon area; L = FSI / GSI;
  height = footprint-weighted mean; h_p90 = 90th percentile building height;
  use shares and main use (>= 75% of known-use floor area: residential / office / industrial / other; else mixed).
Masks: share of the hexagon covered by large water (>10 ha) or large parks (>5 ha).
Output: data/out/hex_truth.parquet
"""
import glob, numpy as np, pandas as pd, geopandas as gpd, h3
from shapely.geometry import Polygon
from pyproj import Transformer
from config import OUT, RAW, CRS_LOCAL
from s10_floor_model import HEIGHTS, HOMES, WORK

grid = pd.read_parquet(OUT / "grid.parquet")
to_ll = Transformer.from_crs(CRS_LOCAL, "EPSG:4326", always_xy=True)

# --- buildings
b = pd.concat([pd.read_parquet(f) for f in glob.glob(str(RAW / "bag3d" / "*.parquet"))], ignore_index=True)
b = b.drop_duplicates("identificatie")
for c in ["b3_h_70p", "b3_h_maaiveld", "b3_opp_grond", "oorspronkelijkbouwjaar", "cx", "cy"]:
    b[c] = pd.to_numeric(b[c], errors="coerce").astype(float)
b["height"] = b.b3_h_70p - b.b3_h_maaiveld
b = b[(b.height > 1.5) & (b.b3_opp_grond > 0)]
b["pand"] = b.identificatie.str.replace("NL.IMBAG.Pand.", "", regex=False)
print("buildings", len(b), flush=True)

# --- units (verblijfsobjecten): usable floor area by function
v = pd.concat([pd.read_parquet(f) for f in glob.glob(str(RAW / "vbo" / "*.parquet"))], ignore_index=True)
v = v.drop_duplicates("identificatie")
v = v[v.status.str.contains("in gebruik|Verbouw", case=False, na=False)]
v["oppervlakte"] = pd.to_numeric(v.oppervlakte, errors="coerce").astype(float)
v = v[v.oppervlakte.between(1, 100_000)]
FUN = {"woonfunctie": "res", "kantoorfunctie": "office", "industriefunctie": "industrial", "logiesfunctie": "hotel"}
def cls(g):
    parts = [p.strip() for p in str(g).split(",")]
    if "woonfunctie" in parts: return "res"           # dwelling takes precedence (CBS convention)
    return FUN.get(parts[0], "other")                 # retail, education, health, sport, assembly, ...
v["use"] = v.gebruiksdoel.map(cls)
v["pand"] = v.pandidentificatie.astype(str).str.split(",").str[0].str.strip()
pu = v.pivot_table(index="pand", columns="use", values="oppervlakte", aggfunc="sum", fill_value=0)
pu = pu.astype(float); tot = pu.sum(axis=1)
pu = pu[tot > 0].div(tot[tot > 0], axis=0)                    # use shares within each building
b = b.merge(pu, left_on="pand", right_index=True, how="left")
USES = ["res", "office", "industrial", "hotel", "other"]
per_floor = pd.read_csv(HEIGHTS).query("set == 'nl'").set_index("use").metres_per_floor
fth = np.where(b.res.fillna(0) >= .5, per_floor[HOMES], np.where(b.industrial.fillna(0) >= .5, 6.0, per_floor[WORK]))
fth = np.where(b.res.isna(), np.where(b.b3_opp_grond > 1000, 6.0, per_floor[HOMES]), fth)
b["storeys"] = np.maximum(1, b.height / fth)
b["gfa"] = b.b3_opp_grond * b.storeys
# split each building across the hexagons its footprint overlaps
import shapely
polys_all = gpd.GeoDataFrame({"h3": grid.h3}, geometry=[Polygon([(lo, la) for la, lo in h3.cell_to_boundary(c)]) for c in grid.h3],
                             crs="EPSG:4326").to_crs(CRS_LOCAL)
bg = gpd.GeoDataFrame(b.drop(columns="wkb"), geometry=shapely.make_valid(shapely.from_wkb(b.wkb.values)), crs=CRS_LOCAL).reset_index(drop=True)
bg = bg[bg.area > 0].reset_index(drop=True)
pairs = gpd.sjoin(bg[["geometry"]], polys_all, predicate="intersects")[["index_right"]]
ia = shapely.area(shapely.intersection(bg.geometry.values[pairs.index.values], polys_all.geometry.values[pairs.index_right.values]))
w = pd.DataFrame({"bi": pairs.index.values, "h3": polys_all.h3.values[pairs.index_right.values], "a": ia})
w["share"] = w.a / bg.geometry.area.values[w.bi.values]
b = bg.drop(columns="geometry").iloc[w.bi.values].reset_index(drop=True)
b["h3"] = w.h3.values; b["share"] = w.share.values.clip(0, 1)
b["gfa"] *= b.share; b["b3_opp_grond"] *= b.share
for u in USES:
    if u not in b: b[u] = np.nan
    b[f"gfa_{u}"] = b.gfa * b[u]
b["gfa_known"] = b.gfa.where(b.res.notna(), 0)
print("building-hexagon pieces", len(b), flush=True)

# --- aggregate to hexagons
g = b.groupby("h3").agg(gfa=("gfa", "sum"), foot=("b3_opp_grond", "sum"), n_bldg=("share", "sum"),
                        h_p90=("height", lambda s: np.nanpercentile(s, 90)),
                        n_pieces=("share", "size"),
                        year_med=("oorspronkelijkbouwjaar", "median"),
                        gfa_known=("gfa_known", "sum"), **{f"gfa_{u}": (f"gfa_{u}", "sum") for u in USES})
b["hw"] = b.height * b.b3_opp_grond
g["height"] = b.groupby("h3").hw.sum() / g.foot
g = grid.merge(g, left_on="h3", right_index=True, how="left")
g[["gfa", "foot", "n_bldg", "gfa_known"] + [f"gfa_{u}" for u in USES]] = g[["gfa", "foot", "n_bldg", "gfa_known"] + [f"gfa_{u}" for u in USES]].fillna(0)
g["fsi"] = g.gfa / g.cell_area_m2
g["gsi"] = (g.foot / g.cell_area_m2).clip(upper=1)
g["storeys"] = np.where(g.foot > 0, g.gfa / g.foot, np.nan)
for u in USES:
    g[f"sh_{u}"] = np.where(g.gfa_known > 0, g[f"gfa_{u}"] / g.gfa_known, np.nan)
sh = g[["sh_res", "sh_office", "sh_industrial", "sh_other"]].fillna(0)
g["main_use"] = np.select([sh.sh_res >= .75, sh.sh_office >= .75, sh.sh_industrial >= .75, sh.sh_other >= .75],
                          ["residential", "office", "industrial", "other"], "mixed")
g.loc[g.gfa_known <= 0, "main_use"] = "none"

# --- masks: large water and parks
hexagon = polys_all.geometry.values
x0, y0, x1, y1 = shapely.total_bounds(hexagon)
X, Y = np.meshgrid(np.arange(x0, x1, 2000), np.arange(y0, y1, 2000))
tiles = shapely.box(X.ravel(), Y.ravel(), X.ravel() + 2000, Y.ravel() + 2000)
row_of = pd.Series(range(len(polys_all)), polys_all.h3)
for name in ("water", "parks"):                    # cut into 2 km tiles first, as in s11: large waters have very long outlines
    pieces = shapely.intersection(tiles, gpd.read_parquet(RAW / f"overture_{name}.parquet").geometry.union_all())
    i, j = shapely.STRtree(pieces).query(hexagon, predicate="intersects")
    covered = np.bincount(i, shapely.area(shapely.intersection(hexagon[i], pieces[j])), len(hexagon))
    g[f"{name}_share"] = covered[g.h3.map(row_of)] / g.cell_area_m2

g.to_parquet(OUT / "hex_truth.parquet", index=False)
print(g.groupby("city")[["fsi", "gsi", "storeys", "height"]].median().round(2))
print(g.groupby(["city", "main_use"]).size().unstack(fill_value=0))
