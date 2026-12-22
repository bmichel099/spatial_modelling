"""Official Dutch building data for the check dutch_official.py: download building data for the study areas, in 1 km tiles.

- 3D BAG (data.3dbag.nl WFS, layer lod12): per building height (70th percentile of roof points),
  ground level, estimated storeys, footprint area, volume, construction year.
- BAG verblijfsobjecten (PDOK WFS): per unit usable floor area ('oppervlakte') and use ('gebruiksdoel').
Each tile is saved separately so the download can resume. Output: data/raw_nl/{bag3d,vbo}/<tile>.parquet. Run: CITYSET=nl python3 checks/dutch_download.py
"""
import json, time, sys, requests, numpy as np, pandas as pd, geopandas as gpd
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from shapely.geometry import box, shape
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import OUT, PROXY, RAW  # noqa: E402

WFS_3DBAG = "https://data.3dbag.nl/api/BAG3D/wfs"
WFS_BAG = "https://service.pdok.nl/lv/bag/wfs/v2_0"

S = requests.Session(); S.proxies = {"https": PROXY}
T = 1000  # tile size (m)
sa = gpd.read_file(OUT / "study_areas.gpkg", layer="urban_centre").union_all()
x0, y0, x1, y1 = sa.bounds
tiles = [(x, y) for x in np.arange(np.floor(x0 / T) * T, x1, T) for y in np.arange(np.floor(y0 / T) * T, y1, T)
         if box(x, y, x + T, y + T).intersects(sa)]
print(len(tiles), "tiles", flush=True)
(RAW / "bag3d").mkdir(exist_ok=True); (RAW / "vbo").mkdir(exist_ok=True)

def get(url, params):
    for i in range(5):
        try:
            r = S.get(url, params=params, timeout=180); r.raise_for_status(); return r.json()
        except Exception as e:
            time.sleep(2 ** i)
    raise RuntimeError(f"failed {url} {params}")

def bag3d(t):
    f = RAW / "bag3d" / f"{int(t[0])}_{int(t[1])}.parquet"
    if f.exists(): return 0
    p = dict(service="WFS", version="2.0.0", request="GetFeature", typeNames="BAG3D:lod12", count=100000,
             bbox=f"{t[0]},{t[1]},{t[0]+T},{t[1]+T}", outputFormat="application/json",
             propertyName="identificatie,b3_h_70p,b3_h_maaiveld,b3_bouwlagen,b3_opp_grond,b3_volume_lod12,"
                          "oorspronkelijkbouwjaar,b3_kas_warenhuis,geom")
    feats = get(WFS_3DBAG, p)["features"]
    rows = []
    for ft in feats:
        if not ft.get("geometry"): continue
        geom = shape(ft["geometry"])
        rows.append({**ft["properties"], "cx": geom.centroid.x, "cy": geom.centroid.y, "wkb": geom.wkb})
    pd.DataFrame(rows).to_parquet(f, index=False); return len(rows)

def vbo(t):
    f = RAW / "vbo" / f"{int(t[0])}_{int(t[1])}.parquet"
    if f.exists(): return 0
    rows, start = [], 0
    while True:
        p = dict(service="WFS", version="2.0.0", request="GetFeature", typeNames="bag:verblijfsobject", count=1000,
                 startIndex=start, sortBy="identificatie", outputFormat="application/json",
                 bbox=f"{t[0]},{t[1]},{t[0]+T},{t[1]+T},urn:ogc:def:crs:EPSG::28992",
                 propertyName="identificatie,oppervlakte,gebruiksdoel,status,pandidentificatie,geom")
        feats = get(WFS_BAG, p)["features"]
        rows += [{**ft["properties"], "vx": ft["geometry"]["coordinates"][0], "vy": ft["geometry"]["coordinates"][1]}
                 for ft in feats if ft.get("geometry")]
        if len(feats) < 1000: break
        start += 1000
    pd.DataFrame(rows).to_parquet(f, index=False); return len(rows)

JOBS = (("3D BAG", bag3d), ("BAG units", vbo)) if len(sys.argv) < 2 else [j for j in (("3D BAG", bag3d), ("BAG units", vbo)) if j[0].startswith(sys.argv[1])]
for name, fn in JOBS:
    n, done, t0 = 0, 0, time.time()
    with ThreadPoolExecutor(6) as ex:
        for fut in as_completed([ex.submit(fn, t) for t in tiles]):
            n += fut.result(); done += 1
            if done % 100 == 0: print(f"{name}: {done}/{len(tiles)} tiles, {n} records, {time.time()-t0:.0f}s", flush=True)
    print(f"{name} done: {n} records", flush=True)
