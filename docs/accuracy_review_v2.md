# Accuracy review 2 – more cities, London and global datasets

> **Correction (v0.9):** the errors below for 70 ha sites and 5 km² areas are too low, because the surroundings used for the prediction included part of the site itself. Corrected figures are in [the v0.9 write-up](amenities_and_split_v09.md), section 2.

21 December 2026 · follows [accuracy review 1](accuracy_review_v1.md) · model v0.7, now trained on eight cities

## 1. Does the model improve as cities are added?

Yes, with diminishing returns. For each city, a model is trained on 1–7 of the *other* cities (up to six random combinations per number) and scored on the held-out city (R² of log FSI at H3 res 9, city level removed). Script: `pipeline/diagnostics/learning_curve.py`.

| Training cities | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Mean R² over the 8 held-out cities | 0.28 | 0.34 | 0.37 | 0.38 | 0.39 | 0.39 | 0.40 |
| Kuala Lumpur, Dubai and Riyadh only | 0.24 | 0.31 | 0.36 | 0.37 | 0.38 | 0.39 | 0.39 |

With all seven others: Amsterdam 0.40 · The Hague 0.37 · Rotterdam 0.38 · Utrecht 0.32 · Kuala Lumpur 0.29 · Dubai 0.40 · Riyadh 0.48 · London 0.55.

- **Most of the gain comes from the first three or four cities.** After that, each extra city adds about 0.005–0.008.
- **Cities from a new region matter more than more of the same.** Trained on the Dutch cities only, Kuala Lumpur, Dubai and Riyadh score 0.23, 0.31 and 0.40. Trained on all other cities, they score 0.29, 0.40 and 0.48.
- **London itself adds little to the other cities:** +0.002 R² on average, from −0.007 (Rotterdam) to +0.007 (Amsterdam, Riyadh). Script: `pipeline/diagnostics/london_effect.py`.

**Implication:** add a few training cities in each region where the tool will be used, rather than many cities from regions already covered.

## 2. London

| Item | London |
|---|---|
| Study area (GHSL urban centre) | 1,798 km², 14,370 built sites of ≈9 ha |
| Streets and stops (Overture) | 461,300 road segments; 390 rail, 314 metro (Underground, DLR), 39 tram stations; 9,058 bus stops |
| "Actual" density | 2.36 million Overture footprints. Storeys from OpenStreetMap floor counts (19% of floor area), from measured building heights ÷ 3 m (49%), else from GHSL heights (33%) |
| Median density | FSI 0.39 per 9 ha site; GHSL alone gives about 60% more |

**Accuracy (R² of log FSI, single 9 ha sites)**

| Test | R² |
|---|---|
| London seen by the model (2 km spatial blocks) | 0.59 |
| London unseen, trained on all seven other cities | 0.55 |
| London unseen, trained on the four Dutch cities only | 0.49 |
| Sites where ≥ 80% of footprint area has measured heights or floors | 0.52 |
| Sites where < 50% has (mostly GHSL heights) | 0.53 |

London is the best-predicted city so far. Its score is not mainly a by-product of smooth satellite heights: sites with measured heights score about the same as sites without.

**Error on a site's total floor space:** 27% for a 10 ha site (48% of sites within ±25%), 18% for 70 ha (64%), and 10% for 5 km² (93%).

**What drives expected density in London (share of attributions):**
- surrounding density 51%;
- local street integration 10%;
- junction density and city-scale street choice about 5–6% each;
- stops within 800 m, distance to a park and distance to rail 4–5% each.

19% of London sites fall outside the range of conditions seen in the other cities, mostly on residents reachable by car (London is much larger than the others).

**Official check (Environment Agency lidar): pending.**
- The 1 m lidar surface and terrain models are open data ([Environment Agency, Open Government Licence](https://environment.data.gov.uk/dataset/df4e3ec3-315e-48aa-aaaf-b5ae74d7b2bb)).
- Their download service has answered "too many requests" to every request from this session since 13:04.
- A sampler (`pipeline/s06d_truth_lidar.py`) retries politely, with waits of up to 30 minutes. It will measure 50 random 1 km tiles, stratified by distance from the centre: building height = median of lidar surface minus terrain inside each footprint.

## 3. How good are the global "actual density" sources?

The model can only be scored against the density data it is given. Where two independent measures of the same place disagree, no model can match both. Comparison at H3 res 9 (≈9 ha), log floor area. Script: `pipeline/diagnostics/gba_check.py`.

| Reference | Compared source | Correlation | Level (source ÷ reference) |
|---|---|---|---|
| Official Dutch data (3D BAG + BAG) | **Footprints + OSM/GHSL heights (used by the tool)** | **0.80** | 1.12 |
| Official Dutch data | [GlobalBuildingAtlas](https://zenodo.org/records/18361667) | 0.75 | 0.91 |
| Official Dutch data | GHSL alone | 0.66 | 1.56 |
| London, tool's footprint method | GlobalBuildingAtlas | 0.90 | 0.90 |
| London, tool's footprint method | GHSL alone | 0.84 | 1.59 |

- **The tool's footprint method stays the best worldwide option.** It ranks sites better than the GlobalBuildingAtlas in the Netherlands (0.80 vs 0.75).
- **The atlas is closer on overall level** (9% low vs 12% high), but the tool sets each city's level separately, so this matters less.
- **In London the two independent global sources agree closely (0.90).** That makes London's "actual" density the most reliable of the global-data cities, and partly explains its higher R².
- **GlobalBuildingAtlas licence: CC BY-NC 4.0 (non-commercial).** It is used here only as a benchmark and is not part of the tool.
- **The British GlobalBuildingAtlas archive on Zenodo is truncated.** The downloaded file matches Zenodo's published checksum but ends early. All 66 London tiles were recovered.

## 4. Extra worldwide drivers tested

R² of log FSI at res 9, city level removed, mean over the eight cities. Seen = 2 km spatial-block cross-validation; unseen = trained on the seven other cities. Scripts: `pipeline/diagnostics/extra_drivers.py`, `global_drivers_test.py`.

| Drivers | Seen | Unseen | Cities improved |
|---|---|---|---|
| v0.7 (15 drivers) | 0.413 | 0.398 | – |
| + main roads (trunk, primary and secondary road length within 800 m; distance to the nearest) | 0.420 | 0.403 | 8 of 8 seen, 7 of 8 unseen |
| + terrain (slope and elevation relative to the city) | 0.415 | 0.397 | mixed |
| + both | 0.421 | 0.403 | – |

- **Main roads:** small but consistent gain (+0.005 to +0.007). The data are already in the pipeline, and the road hierarchy is part of the road layout a user can enter, so it would become a masterplan lever at no extra input.
- **Terrain:**
  - Source: [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/), free on AWS. It is a surface model (buildings and trees included), so the ground was approximated by the lowest 10% of each ≈270 m block; this makes Dutch slopes 0.2° on average, as they should be.
  - No gain overall. Kuala Lumpur, the only hilly city, gains when seen (+0.006) but loses when unseen (−0.008).
  - Not adopted. Worth re-testing for hilly cities.

## 5. Global datasets: what else could raise accuracy

| Dataset | What it could add | Access and licence | Status |
|---|---|---|---|
| More training cities in the practice's regions | The proven gain, especially in a new region (section 1) | Overture + GHSL everywhere; "actual" density from footprints | Recommended next |
| Better building heights for data-poor cities | A more accurate "actual" density lifts what can be learned and measured (section 3) | [Google Open Buildings 2.5D](https://sites.research.google/gr/open-buildings/temporal/) (Global South only, used for Kuala Lumpur); Overture heights and OSM floors (used); GlobalBuildingAtlas (non-commercial) | In use where available |
| Main-road hierarchy (Overture) | Arterial frontage and access | Already downloaded | Tested: small gain, adoption proposed |
| [AlphaEarth satellite embeddings](https://developers.google.com/earth-engine/guides/aef_on_gcs_readme) (10 m, annual 2017–2025) | Could sharpen "actual" density where heights are poor. Using them on the site itself would be circular: they describe what is already built | CC BY 4.0, but the Cloud Storage bucket is requester-pays (needs a billing account) | Not tested; no free access route confirmed |
| [WSF 3D](https://geoservice.dlr.de/web/datasets/wsf_3d) (90 m height and volume) | A second satellite height source to average with GHSL | DLR; licence to be confirmed; download host not reachable from here | Not tested |
| Airports (Overture / OpenStreetMap) | Height limits around airports (e.g. London City, Dubai International) | Open | Candidate, not tested |
| Regulation (height and floor-area caps, heritage) | The largest missing driver | No worldwide data | User input in Stream B |
| Terrain (Copernicus DEM) | Hills, views, buildability | Free | Tested: no gain |
| Building era (GHSL age) | Era-specific density | Free | Tested earlier: no gain ([pilot 2](pilot_nl_v2.md)) |

**Where the remaining error is.** In every city, about half of the site-to-site variation is not explained. The evidence points to three causes:
1. **Measurement:** independent density sources agree at 0.66–0.90.
2. **Regulation and history,** which no worldwide data describe.
3. **Plot-level decisions** that location cannot predict.

None of the datasets above is likely to close that gap. Accuracy for a whole masterplan site is the meaningful measure: 14–25% typical error for a 70 ha site across the eight cities.

## 6. Proposals

1. **London stays in the model and on the map** (eight cities). Done.
2. **Adopt main-road density** as driver 16 (+0.006 R², usable as a road-layout lever). Awaiting your decision.
3. **Next accuracy step:** add training cities in regions you work in but which are not yet covered (e.g. another Gulf city and another South-East Asian city), rather than more European cities.
4. **Finish the London lidar check** when the service allows it, and report the footprint method's level and ranking against it.
