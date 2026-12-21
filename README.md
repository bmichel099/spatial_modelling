# spatial_modelling

**[Open the city map](web/)** – observed and predicted floor area (GFA) for sixteen cities: Amsterdam, Rotterdam, The Hague, Utrecht, London, Prague, Rome, Dubai, Riyadh, Kuala Lumpur, Singapore, Manila, Seoul, Tokyo, Sydney and New York (methodology v1.0).

Tool to estimate the building density (GFA) a location can sustain, compare it with what exists, and test masterplan briefs against it – on H3 resolution 9 hexagons (about 10 ha).

- Methodology (draft for agreement): [docs/methodology.md](docs/methodology.md)
- Dutch pilot, first pass: [docs/pilot_nl_v1.md](docs/pilot_nl_v1.md)
- Dutch pilot, iteration 2 (stronger drivers): [docs/pilot_nl_v2.md](docs/pilot_nl_v2.md)
- Kuala Lumpur, first test outside the Netherlands: [docs/kuala_lumpur_v1.md](docs/kuala_lumpur_v1.md)
- Raising accuracy (research, tests) and Dubai / Riyadh: [docs/accuracy_review_v1.md](docs/accuracy_review_v1.md)
- More cities, London and global datasets: [docs/accuracy_review_v2.md](docs/accuracy_review_v2.md)
- Sydney, Tokyo, New York and Prague; main roads: [docs/cities_v08.md](docs/cities_v08.md)
- Amenity density, split prediction and lever checks: [docs/amenities_and_split_v09.md](docs/amenities_and_split_v09.md)
- Manila, Rome, Seoul and Singapore; blind test; better building heights: [docs/cities_v10.md](docs/cities_v10.md)
- Methods review: LandScan, WorldPop, spatial econometrics, skewed densities: [docs/methods_review_v2.md](docs/methods_review_v2.md)
- Theory review: which approaches suit the tool, and what the literature includes that it does not: [docs/theory_review_v1.md](docs/theory_review_v1.md)
- Critical review against the literature (incl. IGC/LSE Cities Spatial Model): [docs/review_literature_v1.md](docs/review_literature_v1.md)

## City map (Stream A, methodology v1.0)

`web/index.html` with `web/data/` (`summary.json`, `context.json` and one file per city in `city/`, loaded when the city is opened): hexagon map (H3 resolution 9) of observed GFA, predicted GFA and the difference for the sixteen cities. Rebuild the data with `pipeline/s16_amenities.py`, `pipeline/s17_split_model.py` then `pipeline/s12_web_export.py`; serve the `web/` folder with any static web server. GitHub Pages publishes the `main` branch, so the map is at https://bmichel099.github.io/spatial_modelling/web/ and this README is the site's home page.

## Pipeline (Dutch pilot)

Run from `pipeline/` in order: `s01_study_area.py` → `s02_download_official.py` → `s03_ghsl.py` → `s04_overture.py` → `s05_network.py` → `s06_ground_truth.py` → `s09_access.py` → `s07_features.py` → `s10_compare.py` → `s08_model.py`; current model (v0.9–v1.0): `s16_amenities.py` → `s17_split_model.py` → `s12_web_export.py`, on the shared table `features_r9.py` (`s11_v06.py` reproduces v0.6–v0.8). Every other city: run `s01`, `s03`, `s04`, `s05`, `s06c_truth_footprints.py`, `s09`, `s07` with `CITYSET=` `kl` (Kuala Lumpur), `sgp` (Singapore), `mnl` (Manila), `sel` (Seoul), `rom` (Rome), `dxb` (Dubai), `ruh` (Riyadh), `ldn` (London), `syd` (Sydney), `tyo` (Tokyo), `nyc` (New York) or `prg` (Prague); `s06c` uses Google heights (`google_heights.py`) where they exist, and `s06b_truth_satellite.py` is the older satellite-only version (London: optional lidar check `s06d_truth_lidar.py`). Since v0.8, after `s04` run `s04b_transit_modes.py` (stations serving several modes; street-running light rail as tram), and run `s15_main_roads.py` for every set (`s05b_transit_access.py` refreshes stop access without recomputing the street network). Very large networks: `s05_network.py` can run as `STAGE=metric` and `STAGE=angular` in parallel, then `STAGE=hex`. Then `s16`, `s17` and `s12` (`s14_context.py` is an optional test of prime-location drivers, not used by the model; s09 needs the national GTFS feed in `data/raw/gtfs/` for the Dutch cities only). Data are written to `data/` (not committed). Requires `pip install -r requirements.txt` and network access to data.3dbag.nl, service.pdok.nl, AWS (GHSL, Overture).
