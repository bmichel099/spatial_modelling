"""Step 2 – Overture Maps layers for the driver calculations (study areas + 3 km network buffer).

- transportation/segment (roads): street network, split at every connector so junctions are real nodes
- base/water: rivers, lakes, sea (for waterfront access)
- base/land_use (park): large parks
Stops follow in s03. Output: data/raw_<set>/overture_<layer>.parquet      Run: CITYSET=rom python3 s02_overture.py
"""
import numpy as np, pandas as pd, geopandas as gpd, shapely, pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc
from shapely import wkb
from shapely.ops import substring
from config import OUT, RAW, OVERTURE_BUCKET, CRS_LOCAL, PROXY, PROXY_HOSTPORT

fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
buf = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer")
area = buf.union_all()
b = buf.to_crs("EPSG:4326").total_bounds

def read(theme, typ, cols, extra=None):
    d = ds.dataset(f"{OVERTURE_BUCKET}/theme={theme}/type={typ}/", filesystem=fs, format="parquet")
    f = (pc.field("bbox", "xmin") < b[2]) & (pc.field("bbox", "xmax") > b[0]) & \
        (pc.field("bbox", "ymin") < b[3]) & (pc.field("bbox", "ymax") > b[1])
    if extra is not None: f = f & extra
    t = d.to_table(columns=cols + ["geometry"], filter=f).to_pandas()
    g = gpd.GeoDataFrame(t.drop(columns="geometry"), geometry=[wkb.loads(x) for x in t.geometry], crs="EPSG:4326")
    return g.to_crs(CRS_LOCAL)

# Roads (no footpaths/cycleways/service roads: keeps the network comparable across countries)
ROAD = ["motorway", "trunk", "primary", "secondary", "tertiary", "residential", "living_street", "unclassified", "pedestrian"]
seg = read("transportation", "segment", ["id", "class", "connectors"], (pc.field("subtype") == "road") & pc.field("class").isin(ROAD))
seg = seg[seg.intersects(area)]
parts = []
for cls, geom, con in zip(seg["class"], seg.geometry, seg.connectors):
    at = sorted({0.0, 1.0, *[c["at"] for c in con]}) if con is not None else [0.0, 1.0]
    for a0, a1 in zip(at[:-1], at[1:]):
        if a1 - a0 > 1e-9:
            parts.append((cls, substring(geom, a0, a1, normalized=True)))
edges = gpd.GeoDataFrame(parts, columns=["class", "geometry"], crs=CRS_LOCAL)
edges = edges[edges.length > 0.5]
edges.to_parquet(RAW / "overture_roads.parquet"); print("road edges", len(edges))

w = read("base", "water", ["subtype", "class"])
w = w[w.geom_type.isin(["Polygon", "MultiPolygon"]) & w.intersects(area)]
w = w[w.area > 100_000]  # >10 ha: rivers, lakes, harbours, sea – not canals
w.to_parquet(RAW / "overture_water.parquet"); print("water polygons", len(w))

lu = read("base", "land_use", ["subtype", "class"], pc.field("subtype") == "park")
lu = lu[lu.geom_type.isin(["Polygon", "MultiPolygon"]) & lu.intersects(area)]
lu = lu[lu.area > 50_000]  # parks >5 ha
lu.to_parquet(RAW / "overture_parks.parquet"); print("parks", len(lu))
