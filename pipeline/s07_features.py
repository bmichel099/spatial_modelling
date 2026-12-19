"""Step 7 – model table: drivers + targets per hexagon.

Drivers (only things that exist before development; tagged by who can influence them):
  fixed:      d_centre_km (straight line to the historic centre), d_water_km (large water), d_motorway_km
  public:     d_rail_m, d_metro_m, d_tram_m, d_bus_m (network walking distance to the nearest stop, capped 3.2 km)
  network:    city-scale closeness/integration and choice (4.8 km), local ones (800 m / 1.6 km), node density
  masterplan: d_park_km (large park), local street measures above
Angular choice is normalised as NACH = log(choice + 1) / log(total depth + 3) (Hillier, Yang & Turner 2012),
so it can be compared across cities.
Output: data/out/model_table.parquet
"""
import numpy as np, pandas as pd, geopandas as gpd
from scipy.spatial import cKDTree
from pyproj import Transformer
from config import OUT, RAW, CITIES, CRS_LOCAL

g = pd.read_parquet(OUT / "hex_truth.parquet")
n = pd.read_parquet(OUT / "network_hex.parquet")
g = g.merge(n, on="h3", how="left")
to_loc = Transformer.from_crs("EPSG:4326", CRS_LOCAL, always_xy=True)
cxy = {k: to_loc.transform(*c["centre"]) for k, c in CITIES.items()}
g["d_centre_km"] = [np.hypot(x - cxy[c][0], y - cxy[c][1]) / 1000 for x, y, c in zip(g.x, g.y, g.city)]

def dist_to(gdf, step=25):
    """Distance (km) from hexagon centres to the nearest point on the boundary/lines of gdf (sampled)."""
    pts = []
    for geom in gdf.geometry.boundary if gdf.geom_type.iloc[0].endswith("Polygon") else gdf.geometry:
        L = geom.length; k = max(2, int(L / step))
        pts += [geom.interpolate(t) for t in np.linspace(0, L, k)]
    tree = cKDTree(np.array([(p.x, p.y) for p in pts]))
    return tree.query(np.c_[g.x, g.y])[0] / 1000

g["d_water_km"] = dist_to(gpd.read_parquet(RAW / "overture_water.parquet"))
g["d_park_km"] = dist_to(gpd.read_parquet(RAW / "overture_parks.parquet"))
roads = gpd.read_parquet(RAW / "overture_roads.parquet")
g["d_motorway_km"] = dist_to(roads[roads["class"] == "motorway"])

# network walking distance to the nearest stop; where none is reachable within 3.2 km (or a stop could not be
# attached to the network), use 1.3 x straight-line distance (typical network/straight-line ratio)
from sklearn.cluster import DBSCAN
st = gpd.read_parquet(RAW / "overture_transit.parquet")
for m in ("rail", "metro", "tram", "bus"):
    s = st[st["mode"] == m]; xy = np.c_[s.geometry.x, s.geometry.y]
    lab = DBSCAN(eps=150, min_samples=1).fit_predict(xy); c = pd.DataFrame(xy).groupby(lab).mean().values
    straight = cKDTree(c).query(np.c_[g.x, g.y])[0]
    net = g[f"cc_{m}_nearest_max_3200"]
    g[f"d_{m}_m"] = np.where(net.notna() & (net < 3199), net, np.maximum(3200, 1.3 * straight))
    fix = (1.3 * straight < g[f"d_{m}_m"]) & (straight < 1000)                  # stops not attached to the network
    g[f"d_{m}_m"] = np.where(fix, 1.3 * straight, g[f"d_{m}_m"])
for d in (800, 4800):
    g[f"nach_{d}"] = np.log1p(g[f"cc_betweenness_{d}_ang"]) / np.log(g[f"cc_farness_{d}_ang"] + 3)
    g[f"integ_{d}"] = g[f"cc_hillier_{d}_ang"]
g["closeness_1600"] = g.cc_harmonic_1600; g["closeness_4800"] = g.cc_harmonic_4800
g["node_density_800"] = g.cc_density_800
g["betw_800"] = np.log1p(g.cc_betweenness_800); g["betw_4800"] = np.log1p(g.cc_betweenness_4800)
g["tram_stops_800"] = g.cc_tram_800_nw

FEATURES = {
    "d_centre_km": "fixed", "d_water_km": "fixed", "d_motorway_km": "public",
    "d_rail_m": "public", "d_metro_m": "public", "d_tram_m": "public", "d_bus_m": "public", "tram_stops_800": "public",
    "integ_4800": "public", "nach_4800": "public", "closeness_4800": "public", "betw_4800": "public",
    "integ_800": "masterplan", "nach_800": "masterplan", "closeness_1600": "masterplan", "betw_800": "masterplan",
    "node_density_800": "masterplan", "d_park_km": "masterplan",
}
keep = ["h3", "city", "lon", "lat", "x", "y", "cell_area_m2", "fsi", "gsi", "storeys", "height", "h_p90", "gfa",
        "main_use", "sh_res", "sh_office", "sh_industrial", "sh_other", "sh_hotel", "year_med", "water_share",
        "parks_share", "ghsl_fsi", "ghsl_gsi", "ghsl_height", "ghsl_vol"] + list(FEATURES)
t = g[keep].copy()
t["built"] = (t.gsi > 0.05) & (t.water_share < .5) & (t.parks_share < .5)
t.to_parquet(OUT / "model_table.parquet", index=False)
pd.Series(FEATURES).to_csv(OUT / "feature_groups.csv", header=["group"])
print(t[t.built][list(FEATURES)].describe().T[["mean", "50%", "min", "max"]].round(2))
