# spatial_modelling

Tool to estimate the building density (GFA) a location can sustain, compare it with what exists, and test masterplan briefs against it – on H3 resolution 10 hexagons.

- Methodology (draft for agreement): [docs/methodology.md](docs/methodology.md)
- Dutch pilot, first pass: [docs/pilot_nl_v1.md](docs/pilot_nl_v1.md)

## Pipeline (Dutch pilot)

Run from `pipeline/` in order: `s01_study_area.py` → `s02_download_official.py` → `s03_ghsl.py` → `s04_overture.py` → `s05_network.py` → `s06_ground_truth.py` → `s07_features.py` → `s08_model.py`. Data are written to `data/` (not committed). Requires `pip install -r requirements.txt` and network access to data.3dbag.nl, service.pdok.nl, AWS (GHSL, Overture).
