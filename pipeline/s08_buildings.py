"""Step 8 – every Overture building of a city set, with the attributes the floor-count model needs.

Outlines above 10 m2 with recorded height and floor count, class, sub-type and source (OpenStreetMap or drawn by machine). Output: data/raw_<set>/buildings_full.parquet. Run: CITYSET=dxb python3 s08_buildings.py
"""
import geopandas as gpd, pandas as pd, shapely, pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc
from config import OUT, RAW, CRS_LOCAL, CITYSET, OVERTURE_BUCKET, PROXY

sa = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs("EPSG:4326")
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
d = ds.dataset(f"{OVERTURE_BUCKET}/theme=buildings/type=building/", filesystem=fs, format="parquet")
parts = []
for a in (sa.geometry if CITYSET == "nl" else [sa.union_all()]):          # the Dutch cities are far apart: one box each
    b = a.bounds
    f = (pc.field("bbox", "xmin") < b[2]) & (pc.field("bbox", "xmax") > b[0]) & (pc.field("bbox", "ymin") < b[3]) & (pc.field("bbox", "ymax") > b[1])
    t = d.scanner(columns={"id": pc.field("id"), "geometry": pc.field("geometry"), "height": pc.field("height"), "num_floors": pc.field("num_floors"),
                            "class": pc.field("class"), "subtype": pc.field("subtype"), "has_parts": pc.field("has_parts"),
                            "source": pc.list_element(pc.field("sources"), 0)}, filter=f, batch_readahead=2, fragment_readahead=2).to_table()   # little read-ahead: keeps memory low
    t = t.set_column(t.column_names.index("source"), "source", pc.struct_field(t["source"], "dataset")).to_pandas()
    parts.append(gpd.GeoDataFrame(t.drop(columns="geometry"), geometry=shapely.from_wkb(t.geometry.values), crs="EPSG:4326"))
bg = pd.concat(parts).drop_duplicates("id")
bg = bg[bg.geom_type.isin(["Polygon", "MultiPolygon"])].to_crs(CRS_LOCAL)
bg["geometry"] = shapely.make_valid(bg.geometry.values); bg = bg[bg.area > 10].reset_index(drop=True)
bg.to_parquet(RAW / "buildings_full.parquet")
print(CITYSET, len(bg), "| floors", round((bg.num_floors > 0).mean(), 3), "| height", round((bg.height > 0).mean(), 3), "| class", round(bg["class"].notna().mean(), 3),
      "|", bg.source.value_counts(normalize=True).round(2).to_dict(), flush=True)
