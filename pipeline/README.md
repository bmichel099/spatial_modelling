# Pipeline

Three stages: collect worldwide data for a city, work out its observed GFA, then fit one model on all cities.

| Order | Script | What it does | Main output |
|---|---|---|---|
| | `config.py` | City list, study areas, data sources | – |
| 1 | `s01_study_area.py` | Study area and hexagon grid | `grid.parquet` |
| 2 | `s02_overture.py` | Roads, stops, water and parks from Overture Maps | `overture_*.parquet` |
| 3 | `s03_stations.py`, `station_network.py` | Stops by type: train, metro, tram, bus; the rail network, and how many stations each one reaches within 30 minutes | `overture_transit.parquet`, `station_network_r9.parquet` |
| 4 | `s04_network.py` | Junction density, walking distance to stops (and street integration, for the checks only) | `network_hex.parquet` |
| 5 | `s05_main_roads.py` | Distance to a main road and main-road length (for the checks only since v2.1) | `main_roads_hex.parquet` |
| 6 | `s06_car_access.py` | Minutes by car to the main centre, jobs within 15 minutes by car | `access_hex.parquet` |
| 7 | `s07_amenities.py` | Amenities per hexagon: used to recognise centres, not in the equation | `amenities_r9.parquet` |
| 8 | `s08_buildings.py` | All building outlines | `buildings_full.parquet` |
| 9 | `building_parts.py`, `google_heights.py`, `s09_floor_inputs.py`, `height_map.py` | Floors of buildings mapped in parts; inputs of the floor-count model: outline, neighbours, satellite heights (GHSL; Google where available; an open 10 m map since v1.7, which needs `bsdtar`: `apt-get install libarchive-tools`) | `building_parts.parquet`, `building_levels.parquet`, `floor_features.parquet`, `height_map.parquet` |
| 10 | `s10_floor_model.py` | Metres per floor of every city, then floors of every building: from its parts, else counted, else from its height, else estimated (all cities at once) | `floor_heights.csv`, `storeys.parquet` |
| 11 | `s11_observed_gfa.py` | Observed GFA per hexagon; average floors and floors of the tallest tenth, at 10 ha and 70 ha ([tall buildings](../docs/tall_buildings.md), not used by the live model) | `hex_truth.parquet`, `hex_floors.parquet` |
| 12 | `s12_drivers.py` | One table per city: observed GFA and raw drivers | `model_table.parquet` |
| 13 | `model_table.py` | All cities together at ~10 ha; **the list of drivers is here** | – |
| 14 | `centres.py` | Which places are centres, and the distance of every hexagon to the nearest secondary centre | `centres.parquet`, `secondary_centres.parquet` |
| | `terrain_airports.py` | Slope, land lost to water or steep slopes within 2 km, and runways ([terrain and airports](../docs/terrain_airports.md), not used by the live model). Per city, after step 12 | `terrain_r9.parquet`, `runways.parquet` |
| | `base.py` | Shared by the model and the checks: all hexagons in one table, averages of the surroundings, test areas, accuracy | – |
| 15 | `model.py` | **The model**: causes first, then the surroundings; its predictions, effects and accuracy | `coefficients.csv`, `model_cells.parquet`, `model_summary.json` |
| | `main_centres.py` | Main centres of the height model: the published business centres of Ahlfeldt, Albers and Behrens where they exist, else the centre of `config.py`; minutes by car to them ([write-up](../docs/published_centres.md), not used by the map). After step 6 | `main_centres.csv`, `centre_minutes.parquet` |
| | `model_height.py` | The height model: average floors, tall floors and coverage from their drivers alone ([write-up](../docs/height_model.md), not used by the map). After step 15 and `main_centres.py` | `height_coefficients.csv`, `height_cells.parquet` |
| | `model_spatial.py` | The spatial height model, beside the height model: the same drivers in a place and in its neighbours, main centres whose effect fades with distance, and what neighbours share ([rules and results](../docs/spatial_model.md), used neither by the map nor by the masterplan tool). After `model_height.py` | `spatial_coefficients.csv`, `spatial_places.parquet` |
| | `masterplan.py`, `masterplan_page.py` | The masterplan tool: a site boundary and a plan in, one page out ([rules and tests](../docs/masterplan_tool.md)). After `model_height.py` | `page.html` and `result.json`, next to the site file under `data/` |
| 16 | `web_export.py` | Data behind the map | `web/data/` |

Run everything for a city, then refit the model on all cities:

```bash
./run_city.sh rom
```

```bash
./run_model.sh
```

The page of one site (its files stay under `data/`, which git ignores):

```bash
python3 masterplan.py ../data/sites/<name>/site.json
```

Every city goes through the same steps; no city has data or rules of its own. A new city needs one entry in `config.py` (coordinate system, centre, region box). The Google heights exist for Africa, South and South-East Asia and Latin America only; elsewhere that step is skipped.

- `coefficients.csv` – the effect of every variable, with its 95% range. `centre_rule.csv` – the amenities per hectare that make a plan a centre, by city. `lever_limits.csv` – limits from published studies.
- For the height model: `height_coefficients.csv` – the effects of its seven drivers. `height_ranges.csv` – the 80% range of a site, for low, middle and high expected floors ([how it is measured](../docs/height_validation.md#3-the-80-range)). `main_centres.csv` – its main centres.
- `project_benchmark.csv` – how finished projects stand to the buildings around them, for the page of the masterplan tool ([how it is made and tested](../docs/masterplan_tool.md#12-the-benchmark-what-finished-projects-reached)).
- `model_v20.py` – the regression used from v1.6 to v2.0. `tree_model.py` – the machine-learning model used until v1.5. Both are kept because earlier checks were made with them.
- `checks/` – tests of the current model ([list](checks/README.md)).
- `archive/` – earlier versions and one-off tests that the documents in `docs/` refer to. They were written for older tables and names; to run them, check out commit `52cd6ce` (v1.0).
