"""Step 6 – by car: jobs within reach and minutes to the main centre.

Origins are H3 res-9 hexagons, destinations H3 res-7 zones (about 5 km2) across the whole region. Jobs stand for GHSL
non-residential building volume, because there is no worldwide source of jobs.
Travel times: Overture roads at typical free-flow speeds, plus 2 minutes to and from the car.
  t_main    minutes to the main centre of the city (config.py)
  jobs_15   jobs within 15 minutes
  cma_car   all jobs, every zone counting exp(-0.07 x minutes), the decay used by the IGC Cities Spatial Model
            (https://cran.r-project.org/web/packages/IGC.CSM/); for the checks
Zones closer than 2.5 km are left out, so that a place's own density never counts towards its accessibility.

Output: data/out_<set>/access_hex.parquet      Run: CITYSET=rom python3 s06_car_access.py
"""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as pafs
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import from_bounds
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

from config import CITIES, CRS_LOCAL, GHSL_VNRES_2020, OUT, OVERTURE_BUCKET, PROXY, PROXY_HOSTPORT, RAW, REGION_BBOX

SPEED = {"motorway": 100, "trunk": 80, "primary": 50, "secondary": 50, "tertiary": 40, "residential": 30, "living_street": 15, "unclassified": 40}
REGIONAL = ["motorway", "trunk", "primary", "secondary", "tertiary"]       # smaller streets only near the study area
DECAY, NEAR_KM, LIMIT_MIN, CLOSE_MIN = 0.07, 2.5, 60, 15
WGS, MOLLWEIDE = "EPSG:4326", "ESRI:54009"
to_local = Transformer.from_crs(WGS, CRS_LOCAL, always_xy=True)
lon0, lat0, lon1, lat1 = REGION_BBOX


def with_xy(cells, name):
    d = pd.DataFrame({name: cells})
    d[["lat", "lon"]] = [h3.cell_to_latlng(c) for c in cells]
    d["x"], d["y"] = to_local.transform(d.lon.to_numpy(), d.lat.to_numpy())
    return d


def ghsl_per_zone(url):
    xs, ys = Transformer.from_crs(WGS, MOLLWEIDE, always_xy=True).transform([lon0, lon1, lon0, lon1], [lat0, lat0, lat1, lat1])
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/" + url) as src:
            window = from_bounds(min(xs), min(ys), max(xs), max(ys), src.transform).round_offsets().round_lengths()
            a, transform, nodata = src.read(1, window=window).astype(float), src.window_transform(window), src.nodata
    r, c = np.nonzero((a > 0) & (a != nodata))
    lon, lat = Transformer.from_crs(MOLLWEIDE, WGS, always_xy=True).transform(*rasterio.transform.xy(transform, r, c))
    return pd.Series(a[r, c]).groupby(np.array([h3.latlng_to_cell(la, lo, 7) for la, lo in zip(lat, lon)])).sum()


def destination_zones():
    box = {"type": "Polygon", "coordinates": [[(lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0)]]}
    z = with_xy(sorted(h3.geo_to_cells(box, 7)), "z")
    z["jobs"] = z.z.map(ghsl_per_zone(GHSL_VNRES_2020)).fillna(0)
    z = z[z.jobs > 0]
    if (RAW / "country.parquet").exists():                            # next to a border: only zones on the city's own side
        own = gpd.read_parquet(RAW / "country.parquet").union_all().buffer(0.005)
        z = z[shapely.contains_xy(own, z.lon, z.lat)]
    return z.reset_index(drop=True)


def road_links():
    """Travel time in seconds between neighbouring road connectors, and where the connectors are."""
    fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
    box = (pc.field("bbox", "xmin") < lon1) & (pc.field("bbox", "xmax") > lon0) & (pc.field("bbox", "ymin") < lat1) & (pc.field("bbox", "ymax") > lat0)
    seg = ds.dataset(f"{OVERTURE_BUCKET}/theme=transportation/type=segment/", filesystem=fs, format="parquet").to_table(
        columns=["class", "connectors", "geometry"], filter=box & (pc.field("subtype") == "road") & pc.field("class").isin(list(SPEED))).to_pandas()
    line = shapely.from_wkb(seg.geometry.to_numpy())
    near = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").to_crs(WGS).union_all()
    shapely.prepare(near)
    keep = seg["class"].isin(REGIONAL).to_numpy() | shapely.intersects(near, line)
    seg, line = seg[keep], line[keep]
    length = gpd.GeoSeries(line, crs=WGS).to_crs(CRS_LOCAL).length.to_numpy()
    links, where = [], {}
    for cls, g, metres, connectors in zip(seg["class"], line, length, seg.connectors):
        if connectors is None:
            continue
        for c in connectors:
            if c["connector_id"] not in where:
                p = g.interpolate(c["at"], normalized=True)
                where[c["connector_id"]] = (p.x, p.y)
        on = sorted((c["at"], c["connector_id"]) for c in connectors)
        links += [(c0, c1, (a1 - a0) * metres / (SPEED[cls] / 3.6)) for (a0, c0), (a1, c1) in zip(on[:-1], on[1:])]
    return pd.DataFrame(links, columns=["a", "b", "t"]), where


def car_times(origins, zones):
    """Minutes from every origin to every zone: shortest paths from the zones on the reversed network."""
    links, where = road_links()
    names = pd.unique(pd.concat([links.a, links.b]))
    node = {c: i for i, c in enumerate(names)}
    part = connected_components(csr_matrix((links.t + 1e-3, (links.a.map(node), links.b.map(node))), shape=(len(node),) * 2), directed=False)[1]
    joined = dict(zip(names, part == np.bincount(part).argmax()))          # drop stubs that are not joined to the main network
    links = links[links.a.map(joined)]
    node = {c: i for i, c in enumerate(pd.unique(pd.concat([links.a, links.b])))}
    xy = np.c_[to_local.transform(*np.array([where[c] for c in node]).T)]
    tree = cKDTree(xy)
    n_o, n_z = len(node) + np.arange(len(origins)), len(node) + len(origins) + np.arange(len(zones))
    a, b = links.a.map(node), links.b.map(node)
    u = np.r_[a, b, n_o, tree.query(zones[["x", "y"]])[1]]
    v = np.r_[b, a, tree.query(origins[["x", "y"]])[1], n_z]
    t = np.r_[links.t, links.t, np.full(len(n_o) + len(n_z), 120.0)] + 1e-3
    back = csr_matrix((t, (v, u)), shape=(n_z[-1] + 1,) * 2)
    out = np.full((len(n_o), len(n_z)), np.inf)
    for k in range(0, len(n_z), 64):
        out[:, k:k + 64] = dijkstra(back, indices=n_z[k:k + 64], limit=LIMIT_MIN * 60)[:, n_o].T
    print("road links", len(links), "| zones", len(zones), "| origins", len(origins), flush=True)
    return out / 60


if __name__ == "__main__":
    grid = pd.read_parquet(OUT / "grid.parquet")
    grid["r9"] = [h3.cell_to_parent(c, 9) for c in grid.h3]
    origins, zones = with_xy(grid.r9.unique(), "r9"), destination_zones()
    centres = pd.DataFrame([{"z": k, "jobs": 0., "lon": c["centre"][0], "lat": c["centre"][1]} for k, c in CITIES.items()])
    centres["x"], centres["y"] = to_local.transform(centres.lon.to_numpy(), centres.lat.to_numpy())
    minutes = car_times(origins, pd.concat([zones, centres], ignore_index=True))
    to_centre, minutes = pd.DataFrame(minutes[:, len(zones):], index=origins.r9, columns=centres.z), minutes[:, :len(zones)]
    far = np.hypot(origins.x.to_numpy()[:, None] - zones.x.to_numpy(), origins.y.to_numpy()[:, None] - zones.y.to_numpy()) / 1000 >= NEAR_KM
    jobs, city = zones.jobs.to_numpy(), grid.groupby("r9").city.first()
    out = pd.DataFrame({"r9": origins.r9, "cma_car": (np.exp(-DECAY * minutes) * far) @ jobs, "jobs_15": (far & (minutes <= CLOSE_MIN)) @ jobs,
                        "t_main": [to_centre.at[x, city[x]] for x in origins.r9]})
    grid[["h3", "r9"]].merge(out, on="r9", how="left").drop(columns="r9").to_parquet(OUT / "access_hex.parquet", index=False)
    print(out.describe().round(1).to_string())
