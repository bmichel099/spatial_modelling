# Dutch pilot – first pass (Stream A)

**19 December 2026 – Amsterdam, Rotterdam, The Hague, Utrecht.** First end-to-end run of the methodology ([v0.4](methodology.md)) on cities with official building data. All code is in [`pipeline/`](../pipeline); every step uses free, open data and tools.

## 1. What was built

| Step | Script | Result |
|---|---|---|
| Study areas | `s01_study_area.py` | GHSL "urban centre" (GHS-SMOD 2020, class 30) around each city centre. Rotterdam and The Hague form one GHSL urban centre (678 km²); hexagons are given to the nearer city centre. 85,716 H3 res-10 hexagons (≈1.26 ha each at this latitude). |
| Official buildings | `s02_download_official.py` | 3D BAG (data.3dbag.nl): 1.49 million buildings with height, footprint, storeys and outline. BAG (PDOK): 2.37 million units with usable floor area and function. |
| Satellite data | `s03_ghsl.py` | GHS-BUILT-V 2020 volume and GHS-BUILT-H 2018 height, read directly from the global files on AWS. |
| Context layers | `s04_overture.py` | Overture Maps 2026-12-16: 351,329 street segments, rail / metro / tram / bus stops, large water bodies and parks. |
| Network measures | `s05_network.py` | cityseer: metric closeness and betweenness (800 m, 1.6 km, 4.8 km); angular (space-syntax-style) integration and choice on the segment (dual) graph (800 m, 4.8 km); network walking distance to the nearest stop by mode. |
| Ground truth | `s06_ground_truth.py` | Per hexagon: FSI, GSI, storeys, height, 90th percentile height, use shares and main use (75% rule). Buildings are split across hexagons by footprint area. |
| Model table | `s07_features.py` | 18 drivers tagged fixed / public investment / masterplan; NACH normalisation of angular choice. 51,046 "built" hexagons (coverage > 5%, < 50% large water or park). |
| Models | `s08_model.py` | OLS density-gradient baseline vs LightGBM; leave-city-out tests; out-of-fold expected values; SHAP driver importance. |

**Data decisions taken along the way**
- 3D BAG estimates storeys only up to 5 (44% of buildings have none). Elsewhere storeys = height ÷ floor-to-floor height by use: 2.9 m residential (the median measured where both are known is 2.89 m), 3.6 m office and other non-residential, 6 m industrial or large buildings with no units.
- 1,854 buildings have footprints larger than a hexagon; assigning them by centroid produced FSI values up to 210. Splitting by footprint overlap fixed this (maximum now 35.7; 99.9% below 6.7).
- Network distance to stops is used up to 3.2 km; beyond that (or where a stop could not be attached to the street network) 1.3 × straight-line distance.

**Built hexagons per city:** Amsterdam 13,328 · The Hague 15,645 · Rotterdam 16,204 · Utrecht 5,869. Median FSI 0.56–0.66, median coverage 0.22–0.27, median 2.5–2.8 storeys.

## 2. Degradation test: satellite vs official density

| Scale | Built units compared | Rank correlation (Spearman) | GHSL ÷ official FSI (median) |
|---|---|---|---|
| Hexagon (res 10, ≈1.3 ha) | 51,046 | 0.55 | 1.58 |
| Res 9 (≈9 ha) | 8,111 | 0.69 | 1.49 |
| District (res 8, ≈65 ha) | 1,353 | 0.77 | 1.46 |

GHSL orders districts reasonably well but overstates density by about 1.5×, partly because coverage is overestimated (GHSL coverage 0.31–0.35 vs official 0.22–0.27) and partly from the assumed 3 m storey height. In data-poor cities, satellite data must therefore be bias-corrected, and is only trustworthy at district scale or coarser.

## 3. How well do the drivers predict density?

Main test: train on three cities, predict the fourth (whole city), district FSI at H3 res 8 (`pipeline/diagnostics/district_fsi_test.py`):

| Model | Amsterdam | The Hague | Rotterdam | Utrecht | Mean | Hexagon R² (mean) |
|---|---|---|---|---|---|---|
| Drivers | 0.28 | −0.15 | 0.39 | 0.40 | 0.23 | 0.13 |
| Drivers + main land use | 0.36 | −0.10 | 0.42 | 0.45 | 0.28 | 0.16 |
| Drivers, transit constrained | 0.38 | −0.41 | 0.45 | 0.45 | 0.22 | 0.10 |

(R² of log district FSI. The Hague is about 24% denser than the other three cities predict.)

The full validation in `s08_model.py` (calibration on half of a city's 2 km blocks, tested on the other half) gives hexagon R² of about 0.05–0.08 and district R² close to zero for all variants. Calibrating on half the blocks is unstable, because the halves differ (centre vs edge).

**Reading:** across these four cities, location and network drivers explain roughly a quarter of district-scale variation in density and very little at hexagon level. LightGBM does not yet beat the simple gradient baseline. Forcing "closer to a stop is denser" costs accuracy, so density around Dutch stations is not consistently higher (stations often sit next to rail yards and business parks).

**Likely reasons, to test next:**
1. **Planning and era dominate in the Netherlands.** Densities follow the planning doctrine of each building period more than market location. Regulation flattens density gradients ([Bertaud & Malpezzi 2003](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf)), as does polycentricity ([Liotta et al. 2022](https://arxiv.org/abs/2111.02112)), and the Randstad is both heavily planned and polycentric. A building-era variable lifted district R² in a first test (0.26 vs 0.10 under the same split), but the result was not stable.
2. **Drivers are still thin.** No job accessibility or transit travel times yet (needs GTFS timetables), no station hierarchy (intercity vs local), and no sub-centre structure.
3. **Hexagons are noisy.** The site question is answered at site / district scale, where the model is more reliable.

## 4. Driver importance (SHAP, model on all four cities)

| Driver | Group | Share of importance |
|---|---|---|
| Local through-movement (betweenness, 800 m) | masterplan | 9.9% |
| Distance to rail station | public | 8.8% |
| Distance to tram stop | public | 8.6% |
| Distance to historic centre | fixed | 8.3% |
| Distance to motorway | public | 7.0% |
| City-scale closeness (4.8 km) | public | 6.7% |
| Distance to metro | public | 6.3% |
| Distance to bus stop | public | 6.0% |
| Tram stops within 800 m | public | 5.5% |
| Normalised angular choice, 4.8 km (NACH) | public | 4.8% |
| other 8 drivers | | 28.1% |

By group: **public investment 61%**, **masterplan 27%**, **fixed 12%**. Given the modest predictive power, these shares show what the model leans on, not established causes.

## 5. Not yet produced

- **Expected-vs-actual gap maps** exist in `data/out/results_hex.parquet` but are not presented. With this level of accuracy, most "gaps" would be model error rather than under-provision.
- Centre identification and centre types, land-use model, web viewer.

## 6. Options for the next iteration

1. **Strengthen drivers in the Dutch cities:** GTFS-based transit travel time and job accessibility (needs the GTFS host allowed), station hierarchy, sub-centres, building era as an explicit "planning period" control, and predicting new-build density.
2. **Add Kuala Lumpur now:** test whether location drivers explain more in a less planning-dominated market, using satellite heights (Google Open Buildings 2016–2023, GHSL) bias-corrected with the Dutch mapping.
3. **Lean on comparables:** build the precedent finder first, since it does not depend on a high-R² model.
