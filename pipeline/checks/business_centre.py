"""Could one rule find the main centre of every city? The rule and the test were written first: docs/main_centres.md. Not accepted (13 of 18
cities, 14 needed), so nothing here is used by any model: every city keeps the "centre" of config.py.

The rule   business services in Overture places (the workplace categories of centres.py, without hotels and government offices) are counted
           within 750 m of the middle of every hexagon of the study area, built or not. The highest count is the business centre; if several
           tie, the one closest to their average position. Nothing measured on buildings is used
The test   within 2 km of the middle of the largest published prime location (Ahlfeldt, Albers and Behrens) in at least 14 of the 18 covered
           cities. Needs shape_all.zip and PL-data.csv in data/prime_locations/, as checks/height_model.py centres. No fit is involved

Run from pipeline/ (after s07_amenities.py):  python3 checks/business_centre.py      -> data/out/business_centre_location.csv
"""
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
from config import DATA, OUT, SETS

SERVICES = {"professional_service", "financial_service", "corporate_or_business_office", "real_estate_service", "media_service",
            "design_service", "technical_service", "legal_service"}
CLOSED, RADIUS_M, LIMIT_KM, NEEDED = ["permanently_closed", "temporarily_closed"], 750, 2, 14
PRIME = {"amsterdam": 1, "rotterdam": 97, "utrecht": 119, "kuala_lumpur": 55, "dubai": 31, "riyadh": 96, "london": 61, "sydney": 111, "tokyo": 117, "new_york": 79, "manila": 92, "seoul": 106,
         "singapore": 108, "sao_paulo": 112, "houston": 48, "santiago": 104, "istanbul": 50, "bangkok": 7}      # their city numbers, as in checks/height_model.py


def busiest(hexagons, services):
    """The position in "hexagons" with the most services within the radius, and that number. Both are x, y in metres."""
    n = cKDTree(services).query_ball_point(hexagons, RADIUS_M, return_length=True)
    top = np.flatnonzero(n == n.max())
    return top[np.linalg.norm(hexagons[top] - hexagons[top].mean(axis=0), axis=1).argmin()], n.max()


def find():
    """The business centre of every city: longitude, latitude and number of services."""
    out = {}
    for key, s in SETS.items():
        to_local = Transformer.from_crs("EPSG:4326", s["crs"], always_xy=True)
        p = pd.read_parquet(DATA / f"raw_{key}/overture_amenities.parquet")
        p = p[(p.conf >= .5) & p.l1.isin(SERVICES) & ~p.status.fillna("open").isin(CLOSED)]
        services = np.c_[to_local.transform(p.lon.to_numpy(), p.lat.to_numpy())]
        grid = pd.read_parquet(DATA / f"out_{key}/grid.parquet", columns=["h3", "city"])
        grid["r9"] = [h3.cell_to_parent(c, 9) for c in grid.h3]
        for k, g in grid.drop_duplicates("r9").groupby("city", sort=False):
            lat, lon = np.array([h3.cell_to_latlng(c) for c in g.r9]).T
            i, n = busiest(np.c_[to_local.transform(lon, lat)], services)
            out[k] = (lon[i], lat[i], n)
    return out


def test(found):
    prime = gpd.read_file(f"zip://{DATA / 'prime_locations/shape_all.zip'}").rename(columns={"PLrankByCi": "rank", "PLID_Globa": "id"})
    share, out = pd.read_csv(DATA / "prime_locations/PL-data.csv", encoding="latin1").set_index("PLID_Global").PL_TS_emp_pct, []
    for s in SETS.values():
        for k, c in s["cities"].items():
            here, present = gpd.GeoSeries(gpd.points_from_xy(*np.array([found[k][:2], c["centre"]]).T), crs=4326).to_crs(s["crs"])
            row = {"city": c["name"], "lat": found[k][1], "lon": found[k][0], "services": found[k][2], "from present centre, km": here.distance(present) / 1000}
            if k in PRIME:
                q = prime[prime.metro_id == PRIME[k]].to_crs(s["crs"])
                km, big = q.centroid.distance(here) / 1000, q["rank"].astype(int).idxmin()
                row |= {"largest, km": km[big], "present to largest, km": q.centroid[big].distance(present) / 1000, "nearest, km": km.min(), "% of jobs, largest": share[q.id[big]], "nearest": share[q.id[km.idxmin()]],
                        "outline of largest, km": q.geometry[big].distance(here) / 1000, "present to outline, km": q.geometry[big].distance(present) / 1000}
            out.append(row)
    return pd.DataFrame(out).sort_values("largest, km", ascending=False)


if __name__ == "__main__":
    t = test(find())
    t.to_csv(OUT / "business_centre_location.csv", index=False)
    print(t.round({"lat": 4, "lon": 4}).round(2).to_string(index=False))
    count = lambda column: int((t[column] <= LIMIT_KM).sum())
    n = count("largest, km")
    print(f"\nwithin {LIMIT_KM} km of the middle of the largest prime location: {n} of {len(PRIME)}, present centres {count('present to largest, km')}; {NEEDED} needed -> {'accepted' if n >= NEEDED else 'NOT ACCEPTED'}")
    print(f"not part of the test: of its outline {count('outline of largest, km')}, present centres {count('present to outline, km')}; of any prime location {count('nearest, km')}")
