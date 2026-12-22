# Pipeline

Three stages: collect worldwide data for a city, work out its observed GFA, then fit one model on all cities.

| Order | Script | What it does | Main output |
|---|---|---|---|
| | `config.py` | City list, study areas, data sources | – |
| 1 | `s01_study_area.py` | Study area and hexagon grid | `grid.parquet` |
| 2 | `s02_overture.py` | Roads, stops, water and parks from Overture Maps | `overture_*.parquet` |
| 3 | `s03_stations.py` | Stops by type: train, metro, tram, bus | `overture_transit.parquet` |
| 4 | `s04_network.py` | Junction density, walking distance to stops (and street integration, for the checks only) | `network_hex.parquet` |
| 5 | `s05_main_roads.py` | Distance to a main road (and main-road length, for the checks only) | `main_roads_hex.parquet` |
| 6 | `s06_car_access.py` | Jobs reachable by car (for the checks only since v1.5) | `access_hex.parquet` |
| 7 | `s07_amenities.py` | Amenities per hexagon | `amenities_r9.parquet` |
| 8 | `s08_buildings.py` | All building outlines | `buildings_full.parquet` |
| 9 | `building_parts.py`, `google_heights.py`, `s09_floor_inputs.py`, `height_map.py` | Floors of buildings mapped in parts; inputs of the floor-count model: outline, neighbours, satellite heights (GHSL; Google where available; an open 10 m map since v1.7, which needs `bsdtar`: `apt-get install libarchive-tools`) | `building_parts.parquet`, `floor_features.parquet`, `height_map.parquet` |
| 10 | `s10_floor_model.py` | Metres per floor of every city, then floors of every building: from its parts, else counted, else from its height, else estimated (all cities at once) | `floor_heights.csv`, `storeys.parquet` |
| 11 | `s11_observed_gfa.py` | Observed GFA per hexagon | `hex_truth.parquet` |
| | `nl_download.py`, `nl_observed_gfa.py` | The same for the Dutch cities, from official outlines, heights and uses (needs `floor_heights.csv`) | `hex_truth.parquet` |
| 12 | `s12_drivers.py` | One table per city: observed GFA and raw drivers | `model_table.parquet` |
| 13 | `model_table.py` | All cities together at ~10 ha; **the list of drivers is here** | – |
| 14 | `centres.py` | Which places are centres, and how likely each is to be one; used for `centre_rule.csv` | `centres.parquet` |
| 15 | `model.py` | **The model**: one regression, its predictions and its accuracy | `coefficients.csv`, `model_cells.parquet`, `model_summary.json` |
| 16 | `web_export.py` | Data behind the map | `web/data/` |

Run everything for a city, then refit the model on all cities:

```bash
./run_city.sh rom
```

```bash
./run_model.sh
```

A new city needs one entry in `config.py` (coordinate system, centre, region box). The Google heights exist for Africa, South and South-East Asia and Latin America only; elsewhere that step is skipped.

- `coefficients.csv` – the effect of every variable, for the city map and for a masterplan. `centre_rule.csv` – amenity level and premium of a centre, by city. `lever_limits.csv` – limits from published studies.
- `tree_model.py` – the machine-learning model used until v1.5, kept as a yardstick.
- `checks/` – tests of the current model ([list](checks/README.md)).
- `archive/` – earlier versions and one-off tests that the documents in `docs/` refer to. They were written for older tables and names; to run them, check out commit `52cd6ce` (v1.0).
