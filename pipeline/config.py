"""Shared settings for the Dutch pilot (methodology v0.4, section 12)."""
from pathlib import Path

import os
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CITYSET = os.environ.get("CITYSET", "nl")      # "nl" = Dutch pilot (official data); "kl" = Kuala Lumpur (satellite data)
RAW = DATA / ("raw" if CITYSET == "nl" else f"raw_{CITYSET}")
OUT = DATA / ("out" if CITYSET == "nl" else f"out_{CITYSET}")
for p in (RAW, OUT):
    p.mkdir(parents=True, exist_ok=True)

H3_RES = 10
CRS_LOCAL = "EPSG:28992"   # Amersfoort / RD New – metric CRS used by 3D BAG and BAG
NETWORK_BUFFER_M = 3000    # extra street network around each study area (edge effects)

# City centre = historic centre point (used to pick the GHSL urban centre and for distance-to-centre)
CITIES = {
    "amsterdam": {"name": "Amsterdam", "centre": (4.8913, 52.3731)},   # Dam
    "rotterdam": {"name": "Rotterdam", "centre": (4.4792, 51.9225)},   # Stadhuis
    "den_haag":  {"name": "Den Haag",  "centre": (4.3133, 52.0799)},   # Binnenhof
    "utrecht":   {"name": "Utrecht",   "centre": (5.1214, 52.0907)},   # Domtoren
}

if CITYSET == "kl":
    CRS_LOCAL = "EPSG:32647"   # WGS 84 / UTM zone 47N
    CITIES = {"kuala_lumpur": {"name": "Kuala Lumpur", "centre": (101.6936, 3.1478)}}   # Dataran Merdeka (historic centre)

OVERTURE_RELEASE = "2026-12-16.0"
OVERTURE_BUCKET = f"overturemaps-us-west-2/release/{OVERTURE_RELEASE}"
GHSL = "https://jrc-ghsl.s3.amazonaws.com"
GHSL_SMOD_2020 = f"{GHSL}/ghs-smod/r2023a/54009/1000m/2020/GHS_SMOD_E2020_GLOBE_R2023A_54009_1000_V2_0.tif"
GHSL_H_2018 = f"{GHSL}/ghs-built-h-anbh/r2023a/54009/100m/2018/GHS_BUILT_H_ANBH_E2018_GLOBE_R2023A_54009_100_V1_0.tif"
GHSL_V_2020 = f"{GHSL}/ghs-built-v/r2023a/54009/100m/2020/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0.tif"

WFS_3DBAG = "https://data.3dbag.nl/api/BAG3D/wfs"
WFS_BAG = "https://service.pdok.nl/lv/bag/wfs/v2_0"
import os
PROXY = os.environ.get("HTTPS_PROXY", "")                # read at run time: the port changes when the container restarts
PROXY_HOSTPORT = PROXY.replace("http://", "")

# --- regional accessibility (drivers v2)
REGION_BBOX = (3.95, 51.75, 5.45, 52.55)          # lon/lat: Randstad incl. Haarlem, Leiden, Schiphol, Almere
if CITYSET == "kl":
    REGION_BBOX = (101.15, 2.65, 102.10, 3.60)    # Klang Valley
GTFS_ZIP = RAW / "gtfs" / "gtfs-nl.zip" if CITYSET == "nl" else None   # timetables are optional (not in the v0.6 core model)
GTFS_DATE = 20260609                              # reference weekday (Tuesday 9 June 2026): the only period when
                                                  # GVB, RET and HTM tram/metro data are all present in this feed copy
GHSL_VNRES_2020 = f"{GHSL}/ghs-built-v-nres/r2023a/54009/100m/2020/GHS_BUILT_V_NRES_E2020_GLOBE_R2023A_54009_100_V1_0.tif"
GHSL_POP_2020 = f"{GHSL}/ghs-pop/r2023a/54009/100m/2020/GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0.tif"
