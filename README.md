# spatial_modelling

**[Open the city map](web/)** – expected vs actual density for Amsterdam, Rotterdam, The Hague, Utrecht, London, Kuala Lumpur, Dubai and Riyadh (methodology v0.7.1).

Tool to estimate the building density (GFA) a location can sustain, compare it with what exists, and test masterplan briefs against it – on H3 resolution 9 hexagons (about 10 ha).

- Methodology (draft for agreement): [docs/methodology.md](docs/methodology.md)
- Dutch pilot, first pass: [docs/pilot_nl_v1.md](docs/pilot_nl_v1.md)
- Dutch pilot, iteration 2 (stronger drivers): [docs/pilot_nl_v2.md](docs/pilot_nl_v2.md)
- Kuala Lumpur, first test outside the Netherlands: [docs/kuala_lumpur_v1.md](docs/kuala_lumpur_v1.md)
- Raising accuracy (research, tests) and Dubai / Riyadh: [docs/accuracy_review_v1.md](docs/accuracy_review_v1.md)
- More cities, London and global datasets: [docs/accuracy_review_v2.md](docs/accuracy_review_v2.md)
- Critical review against the literature (incl. IGC/LSE Cities Spatial Model): [docs/review_literature_v1.md](docs/review_literature_v1.md)

## City map (Stream A, methodology v0.6)

`web/index.html` with `web/data/*.json`: hexagon map (H3 resolution 9) of actual vs expected density for the eight cities. Rebuild the data with `pipeline/s11_v06.py` then `pipeline/s12_web_export.py`; serve the `web/` folder with any static web server. GitHub Pages publishes the `main` branch, so the map is at https://bmichel099.github.io/spatial_modelling/web/ and this README is the site's home page.

## Pipeline (Dutch pilot)

Run from `pipeline/` in order: `s01_study_area.py` → `s02_download_official.py` → `s03_ghsl.py` → `s04_overture.py` → `s05_network.py` → `s06_ground_truth.py` → `s09_access.py` → `s07_features.py` → `s10_compare.py` → `s08_model.py`; v0.6: `s11_v06.py` → `s12_web_export.py`. Kuala Lumpur (satellite data): run `s01`, `s03`, `s04`, `s05`, `s06b_truth_satellite.py`, `s09`, `s07` with `CITYSET=kl`; Dubai / Riyadh / London the same with `CITYSET=dxb` / `ruh` / `ldn` and `s06c_truth_footprints.py` (London: optional lidar check `s06d_truth_lidar.py`); then `s14_context.py`, `s11` and `s12` (s09 needs the national GTFS feed in `data/raw/gtfs/`). Data are written to `data/` (not committed). Requires `pip install -r requirements.txt` and network access to data.3dbag.nl, service.pdok.nl, AWS (GHSL, Overture).
