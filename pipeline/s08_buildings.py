"""Step 8 – every Overture building of a city set, with the attributes the floor-count model needs.

Outlines above 10 m2 with recorded height and floor count, class, sub-type and source (OpenStreetMap or drawn by machine). Output: data/raw_<set>/buildings_full.parquet. Run: CITYSET=dxb python3 s08_buildings.py
"""
import io, json
import geopandas as gpd, pandas as pd, shapely, pyarrow as pa, pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq
from config import OUT, RAW, CRS_LOCAL, CITYSET, OVERTURE_BUCKET, PROXY

sa = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").to_crs("EPSG:4326")
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
d = ds.dataset(f"{OVERTURE_BUCKET}/theme=buildings/type=building/", filesystem=fs, format="parquet")
parts, PIECES = [], 4                                                                # read in west-east strips: keeps memory low
for a in (sa.geometry if CITYSET == "nl" else [sa.union_all()]):          # the Dutch cities are far apart: one box each
    b = a.bounds
    edge = [-180.0, *(b[0] + (b[2] - b[0]) * i / PIECES for i in range(1, PIECES)), b[2]]
    for west, east in zip(edge[:-1], edge[1:]):
        f = ((pc.field("bbox", "xmin") >= west) & (pc.field("bbox", "xmin") < east) & (pc.field("bbox", "xmax") > b[0])
             & (pc.field("bbox", "ymin") < b[3]) & (pc.field("bbox", "ymax") > b[1]))
        t = d.scanner(columns={"id": pc.field("id"), "geometry": pc.field("geometry"), "height": pc.field("height"), "num_floors": pc.field("num_floors"),
                                "class": pc.field("class"), "subtype": pc.field("subtype"), "has_parts": pc.field("has_parts"),
                                "source": pc.list_element(pc.field("sources"), 0)}, filter=f, batch_readahead=2, fragment_readahead=2).to_table()
        t = t.set_column(t.column_names.index("source"), "source", pc.struct_field(t["source"], "dataset")).to_pandas()
        g = gpd.GeoDataFrame(t.drop(columns="geometry"), geometry=shapely.from_wkb(t.geometry.values), crs="EPSG:4326")
        del t
        g = g[g.geom_type.isin(["Polygon", "MultiPolygon"])].to_crs(CRS_LOCAL)
        g["geometry"] = shapely.make_valid(g.geometry.values)
        strip = io.BytesIO()
        g[g.area > 10].reset_index(drop=True).to_parquet(strip)              # compressed until all strips are in
        parts.append(strip)
        del g
tables = [pq.read_table(x) for x in parts]
geo = json.loads(tables[0].schema.metadata[b"geo"])
x0, y0, x1, y1 = zip(*(json.loads(t.schema.metadata[b"geo"])["columns"]["geometry"]["bbox"] for t in tables if len(t)))
geo["columns"]["geometry"] |= {"bbox": [min(x0), min(y0), max(x1), max(y1)], "geometry_types": []}
whole = pa.concat_tables([t.replace_schema_metadata(None) for t in tables], promote_options="permissive")
whole = whole.filter(pa.array(~whole["id"].to_pandas().duplicated().to_numpy())).replace_schema_metadata({b"geo": json.dumps(geo).encode()})
pq.write_table(whole, RAW / "buildings_full.parquet")
bg = whole.drop_columns(["geometry", "id"]).to_pandas()
print(CITYSET, len(bg), "| floors", round((bg.num_floors > 0).mean(), 3), "| height", round((bg.height > 0).mean(), 3), "| class", round(bg["class"].notna().mean(), 3),
      "|", bg.source.value_counts(normalize=True).round(2).to_dict(), flush=True)
