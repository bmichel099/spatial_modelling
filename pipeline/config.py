"""Shared settings: city sets, study areas, data sources. CITYSET=<code> selects the city set a script works on."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CITYSET = os.environ.get("CITYSET", "")         # code of the city set a script works on, a key of SETS; empty for scripts that take all cities together
RAW, OUT = DATA / f"raw_{CITYSET}", DATA / (f"out_{CITYSET}" if CITYSET else "out")        # data/out: results for all cities together
for p in (RAW, OUT) if CITYSET else (OUT,):
    p.mkdir(parents=True, exist_ok=True)

H3_RES = 10
NETWORK_BUFFER_M = 3000    # extra street network around each study area (edge effects)

# City sets: local metric CRS, city centre (historic centre: it picks the GHSL urban centre), region box (lon/lat) for car access.
# Every city gets the same data and the same method; an entry here is all a new city needs. The first four share a set and a region.
SETS = {
    "nl":  dict(crs="EPSG:28992", cities={"amsterdam": {"name": "Amsterdam", "centre": (4.8913, 52.3731)},           # Dam
                                          "rotterdam": {"name": "Rotterdam", "centre": (4.4792, 51.9225)},           # Stadhuis
                                          "den_haag": {"name": "Den Haag", "centre": (4.3133, 52.0799)},             # Binnenhof
                                          "utrecht": {"name": "Utrecht", "centre": (5.1214, 52.0907)}},              # Domtoren
                bbox=(3.95, 51.75, 5.45, 52.55)),                                                                    # Randstad
    "kl":  dict(crs="EPSG:32647", cities={"kuala_lumpur": {"name": "Kuala Lumpur", "centre": (101.6936, 3.1478)}},   # Dataran Merdeka
                bbox=(101.15, 2.65, 102.10, 3.60)),
    "dxb": dict(crs="EPSG:32640", cities={"dubai": {"name": "Dubai", "centre": (55.2990, 25.2635)}},                 # Al Fahidi / Bur Dubai
                bbox=(54.85, 24.70, 55.80, 25.55)),
    "ruh": dict(crs="EPSG:32638", cities={"riyadh": {"name": "Riyadh", "centre": (46.7133, 24.6312)}},               # Al Masmak
                bbox=(46.30, 24.30, 47.15, 25.10)),
    "ldn": dict(crs="EPSG:27700", cities={"london": {"name": "London", "centre": (-0.1276, 51.5073)}},               # Charing Cross
                bbox=(-0.65, 51.20, 0.40, 51.80)),
    # v0.8 cities. max_radius_km clips very large GHSL urban centres (Tokyo-Yokohama, New York-New Jersey) to a
    # circle around the centre so that compute stays comparable with London (≈1,800 km²).
    "syd": dict(crs="EPSG:32756", cities={"sydney": {"name": "Sydney", "centre": (151.2069, -33.8732)}},             # Town Hall
                bbox=(150.55, -34.25, 151.45, -33.45)),
    "tyo": dict(crs="EPSG:32654", cities={"tokyo": {"name": "Tokyo", "centre": (139.7671, 35.6812), "max_radius_km": 25}},  # Tokyo Station
                bbox=(139.25, 35.25, 140.30, 36.10)),
    "nyc": dict(crs="EPSG:32618", cities={"new_york": {"name": "New York", "centre": (-73.9857, 40.7484), "max_radius_km": 25}},  # Midtown
                bbox=(-74.45, 40.35, -73.50, 41.15)),
    "prg": dict(crs="EPSG:32633", cities={"prague": {"name": "Prague", "centre": (14.4213, 50.0875)}},               # Old Town Square
                bbox=(14.10, 49.90, 14.75, 50.25)),
    # v1.0 cities. country: the GHSL urban centre crosses a national border (Singapore-Johor Bahru); the study area and
    # the jobs reachable by car stop at the border.
    "mnl": dict(crs="EPSG:32651", cities={"manila": {"name": "Manila", "centre": (120.9772, 14.5896), "max_radius_km": 25}},              # Rizal Park / Intramuros
                bbox=(120.70, 14.15, 121.35, 15.00)),
    "rom": dict(crs="EPSG:32633", cities={"rome": {"name": "Rome", "centre": (12.4828, 41.8955)}},                   # Piazza Venezia
                bbox=(12.10, 41.60, 12.90, 42.15)),
    "sel": dict(crs="EPSG:32652", cities={"seoul": {"name": "Seoul", "centre": (126.9780, 37.5665), "max_radius_km": 25}},                # City Hall
                bbox=(126.45, 37.15, 127.50, 37.95)),
    "sgp": dict(crs="EPSG:32648", cities={"singapore": {"name": "Singapore", "centre": (103.8517, 1.2897), "country": "SG"}},         # City Hall / Padang
                bbox=(103.55, 1.15, 104.10, 1.60)),
    # v1.2 cities: Latin America (heights measured for nearly every building of the municipality) and Africa.
    "sao": dict(crs="EPSG:32723", cities={"sao_paulo": {"name": "São Paulo", "centre": (-46.6339, -23.5503), "max_radius_km": 25}},      # Praça da Sé
                bbox=(-47.10, -23.95, -46.17, -23.15)),
    "nbo": dict(crs="EPSG:32737", cities={"nairobi": {"name": "Nairobi", "centre": (36.8219, -1.2864)}},             # City centre (KICC)
                bbox=(36.50, -1.60, 37.25, -0.95)),
    # v2.0 cities: major cities where published studies find that planning rules shape what is built less than elsewhere
    # (docs/cities_v20.md).
    "hou": dict(crs="EPSG:32615", cities={"houston": {"name": "Houston", "centre": (-95.3698, 29.7604), "max_radius_km": 25}},       # City Hall
                bbox=(-95.90, 29.30, -94.85, 30.22)),
    "scl": dict(crs="EPSG:32719", cities={"santiago": {"name": "Santiago", "centre": (-70.6506, -33.4378), "max_radius_km": 25}},    # Plaza de Armas
                bbox=(-71.10, -33.85, -70.35, -33.05)),
    "ist": dict(crs="EPSG:32635", cities={"istanbul": {"name": "Istanbul", "centre": (28.9714, 41.0171), "max_radius_km": 25}},      # Eminonu
                bbox=(28.40, 40.70, 29.60, 41.40)),
    "cai": dict(crs="EPSG:32636", cities={"cairo": {"name": "Cairo", "centre": (31.2357, 30.0444), "max_radius_km": 25}},            # Tahrir Square
                bbox=(30.80, 29.60, 31.75, 30.45)),
    "bkk": dict(crs="EPSG:32647", cities={"bangkok": {"name": "Bangkok", "centre": (100.5018, 13.7563), "max_radius_km": 25}},       # Giant Swing
                bbox=(100.05, 13.35, 101.00, 14.20)),
    "dac": dict(crs="EPSG:32646", cities={"dhaka": {"name": "Dhaka", "centre": (90.4125, 23.7266), "max_radius_km": 25}},            # Zero Point
                bbox=(90.00, 23.35, 90.85, 24.15)),
}
WORK_CLASSES = [4, 5, 6, 9]          # building classes of s09 with higher floors than homes: offices and commerce, retail, industry, education and health
GOOGLE_FLOOR_M = 4.0                 # metres of Google height per floor: 2.4-4.4 m by city, and 4 m has the lowest error in cities it was not taken from (checks/floor_model.py google)
ON_THE_MAP = ["floors", "height", "parts"]      # where floors come from in storeys.parquet if the open map records them. The others are estimates: "model", and "google" (satellite heights: Cairo, Nairobi, Hyderabad)
FLOOR_M = 3.0                        # height given to one-floor buildings (sheds). Recorded heights are divided by a figure measured in each city: floor_heights.csv, s10
# Data corrections: segregated metro stations that s03 would count as street trams, because the map lacks a tunnel tag
# (Manila MRT-3 under EDSA) or the track runs fenced off beside a road (London DLR).
KEEP_METRO = {"mnl": ["Ayala", "Buendia", "Boni"], "ldn": ["Beckton Park"]}.get(CITYSET, [])
CRS_LOCAL, CITIES, REGION_BBOX = (SETS[CITYSET][k] for k in ("crs", "cities", "bbox")) if CITYSET else (None, {}, None)

OVERTURE_RELEASE = "2026-12-16.0"
OVERTURE_BUCKET = f"overturemaps-us-west-2/release/{OVERTURE_RELEASE}"
GHSL = "https://jrc-ghsl.s3.amazonaws.com"
GHSL_SMOD_2020 = f"{GHSL}/ghs-smod/r2023a/54009/1000m/2020/GHS_SMOD_E2020_GLOBE_R2023A_54009_1000_V2_0.tif"
GHSL_H_2018 = f"{GHSL}/ghs-built-h-anbh/r2023a/54009/100m/2018/GHS_BUILT_H_ANBH_E2018_GLOBE_R2023A_54009_100_V1_0.tif"
GHSL_V_2020 = f"{GHSL}/ghs-built-v/r2023a/54009/100m/2020/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0.tif"

PROXY = os.environ.get("HTTPS_PROXY", "")                # read at run time: the port changes when the container restarts
PROXY_HOSTPORT = PROXY.replace("http://", "")
GHSL_VNRES_2020 = f"{GHSL}/ghs-built-v-nres/r2023a/54009/100m/2020/GHS_BUILT_V_NRES_E2020_GLOBE_R2023A_54009_100_V1_0.tif"
