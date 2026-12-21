"""Step 14 – context drivers (accuracy upgrade candidates), for every city set.

1. Tradable-services businesses from Overture places (professional, corporate office, financial, bank, legal,
   real-estate, B2B, media, technical, design services; not permanently closed), counted per H3 res-8 cell (≈70 ha).
   Prime locations (after Ahlfeldt, Albers & Behrens, 'Prime Locations'): the res-8 cells that together hold the
   densest 30% of a city's tradable-services businesses. Driver: distance to the nearest prime cell other than the
   site's own res-8 cell (÷ city radius), and tradable businesses within 1–3 km (donut, own cell excluded).
Output: <out>/context_r9.parquet (res-9 cell, prime distance, tradable donut count)
"""
import numpy as np, pandas as pd, geopandas as gpd, h3, pyarrow.fs as pafs, pyarrow.dataset as ds, pyarrow.compute as pc
from shapely import wkb
from scipy.spatial import cKDTree
from config import DATA, OVERTURE_BUCKET, PROXY, SAT_SETS

TRADABLE = {"professional_service", "corporate_or_business_office", "financial_service", "bank_or_credit_union",
            "real_estate_service", "b2b_service", "attorney_or_law_firm", "legal_service", "media_service",
            "technical_service", "b2b_office_and_professional_service", "design_service", "insurance_agency",
            "investing_service", "accounting_service", "advertising_or_marketing_service", "consulting_service"}
SETS = {"nl": (DATA / "raw", DATA / "out", (3.95, 51.75, 5.45, 52.55))} | {k: (DATA / f"raw_{k}", DATA / f"out_{k}", v["bbox"]) for k, v in SAT_SETS.items()}
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=PROXY)
places = ds.dataset(f"{OVERTURE_BUCKET}/theme=places/type=place/", filesystem=fs, format="parquet")
to_xyz = lambda lat, lon: np.c_[np.cos(np.radians(lat)) * np.cos(np.radians(lon)), np.cos(np.radians(lat)) * np.sin(np.radians(lon)), np.sin(np.radians(lat))] * 6371.0

for key, (raw, out, b) in SETS.items():
    if not (out / "grid.parquet").exists(): continue
    cache = raw / "overture_places_tradable.parquet"
    if not cache.exists():
        f = (pc.field("bbox", "xmin") < b[2]) & (pc.field("bbox", "xmax") > b[0]) & (pc.field("bbox", "ymin") < b[3]) & (pc.field("bbox", "ymax") > b[1])
        t = places.to_table(columns=["geometry", "basic_category", "operating_status"], filter=f & pc.field("basic_category").isin(list(TRADABLE))).to_pandas()
        t = t[t.operating_status.fillna("open") != "permanently_closed"]
        pts = [wkb.loads(g) for g in t.geometry]
        pd.DataFrame({"lon": [p.x for p in pts], "lat": [p.y for p in pts], "cat": t.basic_category.values}).to_parquet(cache, index=False)
    p = pd.read_parquet(cache)
    grid = pd.read_parquet(out / "grid.parquet")
    grid["r9"] = [h3.cell_to_parent(c, 9) for c in grid.h3]; grid["r8"] = [h3.cell_to_parent(c, 8) for c in grid.h3]
    city_of_r8 = grid.groupby("r8").city.agg(lambda s: s.mode()[0])
    p["r8"] = [h3.latlng_to_cell(la, lo, 8) for la, lo in zip(p.lat, p.lon)]
    cnt = p.groupby("r8").size()
    rows = []
    for city, cells8 in city_of_r8.groupby(city_of_r8):
        c8 = cnt.reindex(cells8.index).fillna(0).sort_values(ascending=False)
        share = c8.cumsum() / max(c8.sum(), 1)
        prime = c8.index[: max(1, int((share < 0.30).sum()) + 1)]
        radius = np.sqrt(len(grid[grid.city == city]) * h3.average_hexagon_area(10, unit="km^2") / np.pi)
        pl = np.array([h3.cell_to_latlng(x) for x in prime]); ptree = cKDTree(to_xyz(pl[:, 0], pl[:, 1]))
        all8 = c8.index; a8 = np.array([h3.cell_to_latlng(x) for x in all8]); atree = cKDTree(to_xyz(a8[:, 0], a8[:, 1]))
        r9s = grid[grid.city == city].r9.unique()
        for r9 in r9s:
            la, lo = h3.cell_to_latlng(r9); own = h3.cell_to_parent(r9, 8); xyz = to_xyz(np.array([la]), np.array([lo]))[0]
            d, j = ptree.query(xyz, k=min(3, len(prime)))
            d, j = np.atleast_1d(d), np.atleast_1d(j)
            dprime = next((dd for dd, jj in zip(d, j) if prime[jj] != own), d[-1])
            near = atree.query_ball_point(xyz, 3.0)
            donut = sum(c8.iloc[i] for i in near if all8[i] != own and np.linalg.norm(to_xyz(a8[i:i+1, 0], a8[i:i+1, 1])[0] - xyz) >= 1.0)
            rows.append((r9, city, dprime, dprime / radius, np.log1p(donut)))
        print(key, city, "tradable businesses", int(c8.sum()), "| prime res-8 cells", len(prime), flush=True)
    pd.DataFrame(rows, columns=["r9", "city", "d_prime_km", "rel_d_prime", "log_tradable_1_3km"]).to_parquet(out / "context_r9.parquet", index=False)
