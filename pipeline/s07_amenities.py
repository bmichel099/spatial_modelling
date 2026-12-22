"""Step 7 – amenity density, for every city set or the ones named.

Source: Overture places (points of interest). Kept: open places with confidence >= 0.5, sorted into six groups that
a masterplanner programmes: shops, food and drink, daily services, health, education, leisure and culture. The model
uses their total. Offices, hotels, business services, industry, transport and religious places are left out.
Output: <raw>/overture_amenities.parquet (all places in the study area + 3 km), <out>/amenities_r9.parquet
        (H3 res-9 cell, count per group)      Run: python3 s07_amenities.py [rom ...]
"""
import sys, numpy as np, pandas as pd, geopandas as gpd, h3, pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc
import shapely
from config import DATA, OVERTURE_BUCKET, PROXY, SAT_SETS

SETS = {"nl": (DATA / "raw", DATA / "out")} | {k: (DATA / f"raw_{k}", DATA / f"out_{k}") for k in SAT_SETS}
only = sys.argv[1:] or list(SETS)
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
places = ds.dataset(f"{OVERTURE_BUCKET}/theme=places/type=place/", filesystem=fs, format="parquet")
for key in only:
    raw, out = SETS[key]; cache = raw / "overture_amenities.parquet"
    if not cache.exists():
        buf = gpd.read_file(out / "study_areas.gpkg", layer="network_buffer").to_crs("EPSG:4326"); b = buf.total_bounds
        f = (pc.field("bbox", "xmin") < b[2]) & (pc.field("bbox", "xmax") > b[0]) & (pc.field("bbox", "ymin") < b[3]) & (pc.field("bbox", "ymax") > b[1])
        t = places.to_table(columns={"geometry": pc.field("geometry"), "cat": pc.field("basic_category"), "conf": pc.field("confidence"),
                                     "status": pc.field("operating_status"), "tax": pc.field("taxonomy", "hierarchy")}, filter=f).to_pandas()
        g = shapely.from_wkb(t.geometry.to_numpy()); t["lon"], t["lat"] = shapely.get_x(g), shapely.get_y(g)
        t["l0"] = [x[0] if x is not None and len(x) > 0 else None for x in t.tax]; t["l1"] = [x[1] if x is not None and len(x) > 1 else None for x in t.tax]
        t = t[shapely.contains_xy(buf.union_all(), t.lon, t.lat)]
        t.drop(columns=["geometry", "tax"]).to_parquet(cache, index=False)
    p = pd.read_parquet(cache); print(key, len(p), "places", flush=True)

# ---- groups (Overture taxonomy top level "l0" and basic category "cat")
SHOP_OUT = {"auto_dealer", "vehicle_dealer", "vehicle_parts_store", "warehouse_club_store", "motorcycle_dealer", "boat_dealer"}
LEISURE = {"music_venue", "museum", "theatre_venue", "movie_theater", "performing_arts_venue", "art_gallery", "event_venue", "gaming_venue", "arcade",
           "nightlife_venue", "dance_club", "stadium_arena", "amusement_park", "gym", "sport_or_fitness_facility", "fitness_studio", "swimming_pool",
           "sport_court", "cultural_center", "community_center"}
SCHOOL = {"elementary_school", "preschool", "middle_school", "high_school", "kindergarten", "college_university", "library", "place_of_learning", "education"}
BANK = {"bank_or_credit_union", "bank", "post_office", "laundry_service", "dry_cleaning_service"}
def group(l0, cat):
    if l0 == "shopping": return None if cat in SHOP_OUT else "shops"
    if l0 == "food_and_drink": return None if cat == "food_truck_stand" else "food"
    if l0 == "lifestyle_services" or cat in BANK: return "services"
    if l0 == "health_care": return "health"
    if l0 == "education": return "education" if cat in SCHOOL else None
    if cat in LEISURE: return "leisure"
    return None
GROUPS = ["shops", "food", "services", "health", "education", "leisure"]
for key in only:
    raw, out = SETS[key]; p = pd.read_parquet(raw / "overture_amenities.parquet")
    p = p[(p.conf >= 0.5) & ~p.status.fillna("open").isin(["permanently_closed", "temporarily_closed"])]
    u = p[["l0", "cat"]].drop_duplicates(); u["g"] = [group(a, c) for a, c in zip(u.l0, u.cat)]
    p = p.merge(u, on=["l0", "cat"], how="left"); p = p[p.g.notna()]
    p["r9"] = [h3.latlng_to_cell(a, o, 9) for a, o in zip(p.lat, p.lon)]
    t = pd.crosstab(p.r9, p.g).reindex(columns=GROUPS, fill_value=0); t["all"] = t.sum(axis=1)
    t.reset_index().to_parquet(out / "amenities_r9.parquet", index=False)
    print(key, "amenities kept", int(t["all"].sum()), t[GROUPS].sum().to_dict(), flush=True)
