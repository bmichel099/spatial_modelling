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
acc = pd.read_parquet(OUT / "access_hex.parquet")            # drivers v2: regional accessibility (s09_access.py)
g = g.merge(acc, on="h3", how="left")
for c in ("jobs_pt45", "pop_pt45", "jobs_car30", "pop_car30", "dep_all_800", "cma_pt", "cma_car", "fma_pt", "fma_car"):
    g[f"log_{c}"] = np.log1p(g[c])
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
    s = st[st["mode"] == m]
    if len(s) == 0:                                              # e.g. no trams in Kuala Lumpur
        g[f"d_{m}_m"] = 20000.0; continue
    xy = np.c_[s.geometry.x, s.geometry.y]
    lab = DBSCAN(eps=150, min_samples=1).fit_predict(xy); c = pd.DataFrame(xy).groupby(lab).mean().values
    straight = cKDTree(c).query(np.c_[g.x, g.y])[0]
    net = g.get(f"cc_{m}_nearest_max_3200", pd.Series(np.nan, index=g.index))
    g[f"d_{m}_m"] = np.where(net.notna() & (net < 3199), net, np.maximum(3200, 1.3 * straight))
    fix = (1.3 * straight < g[f"d_{m}_m"]) & (straight < 1000)                  # stops not attached to the network
    g[f"d_{m}_m"] = np.where(fix, 1.3 * straight, g[f"d_{m}_m"])
for d in (800, 4800):
    g[f"nach_{d}"] = np.log1p(g[f"cc_betweenness_{d}_ang"]) / np.log(g[f"cc_farness_{d}_ang"] + 3)
    g[f"integ_{d}"] = g[f"cc_hillier_{d}_ang"]
for d in (1600, 4800): g[f"closeness_{d}"] = g.get(f"cc_harmonic_{d}", np.nan)      # Dutch diagnostics only (see s05)
g["node_density_800"] = g.cc_density_800
g["betw_800"] = np.log1p(g.cc_betweenness_800); g["betw_4800"] = np.log1p(g.get("cc_betweenness_4800", np.nan))
g["tram_stops_800"] = g.get("cc_tram_800_nw", pd.Series(0.0, index=g.index))

FEATURES = {
    "d_centre_km": "fixed", "d_water_km": "fixed", "d_motorway_km": "public",
    "d_rail_m": "public", "d_metro_m": "public", "d_tram_m": "public", "d_bus_m": "public", "tram_stops_800": "public",
    "integ_4800": "public", "nach_4800": "public", "closeness_4800": "public", "betw_4800": "public",
    "integ_800": "masterplan", "nach_800": "masterplan", "closeness_1600": "masterplan", "betw_800": "masterplan",
    "node_density_800": "masterplan", "d_park_km": "masterplan",
    # drivers v2 (regional accessibility, station hierarchy)
    "log_jobs_pt45": "public", "log_pop_pt45": "public", "log_jobs_car30": "public", "log_pop_car30": "public",
    "t_centre_pt": "public", "t_centre_car": "public", "log_dep_all_800": "public", "rail_dep_1200": "public",
    "d_intercity_m": "public",
}
# gravity market access (theory-consistent alternative to the cumulative counts; tested in diagnostics/review_tests.py)
EXTRA = ["log_cma_pt", "log_cma_car", "log_fma_pt", "log_fma_car"]
V1 = ["d_centre_km", "d_water_km", "d_motorway_km", "d_rail_m", "d_metro_m", "d_tram_m", "d_bus_m", "tram_stops_800",
      "integ_4800", "nach_4800", "closeness_4800", "betw_4800", "integ_800", "nach_800", "closeness_1600", "betw_800",
      "node_density_800", "d_park_km"]
keep = ["h3", "city", "lon", "lat", "x", "y", "cell_area_m2", "fsi", "gsi", "storeys", "height", "h_p90", "gfa",
        "main_use", "sh_res", "sh_office", "sh_industrial", "sh_other", "sh_hotel", "year_med", "water_share",
        "parks_share", "ghsl_fsi", "ghsl_gsi", "ghsl_height", "ghsl_vol"] + list(FEATURES) + EXTRA
for k in keep:                                                    # cities with satellite data only lack some columns
    if k not in g.columns: g[k] = np.nan
t = g[keep].copy()
t["built"] = (t.gsi > 0.05) & (t.water_share < .5) & (t.parks_share < .5)
t.to_parquet(OUT / "model_table.parquet", index=False)
fg = pd.DataFrame({"group": pd.Series(FEATURES)}); fg["set"] = ["v1" if f in V1 else "v2" for f in fg.index]
fg.to_csv(OUT / "feature_groups.csv")
print(t[t.built][list(FEATURES)].describe().T[["mean", "50%", "min", "max"]].round(2))
