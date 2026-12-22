# Raising accuracy – research, tests and Dubai / Riyadh

> **Correction (v0.9):** the errors below for 70 ha sites and 5 km² areas are too low, because the surroundings used for the prediction included part of the site itself. Corrected figures are in [the v0.9 write-up](amenities_and_split_v09.md), section 2.

**21 December 2026 – methodology v0.7.** Code: `pipeline/archive/s14_context.py`, `pipeline/archive/s06c_truth_footprints.py`, `pipeline/archive/accuracy_tests.py`, `footprint_truth_check.py`; model in `pipeline/archive/s11_v06.py`.

## 1. How do global spatial models report high R²?

| Approach | Example | Why R² is high | Usable for a masterplan? |
|---|---|---|---|
| Measure the existing buildings from satellites | 3D-GloBFP: R² 0.66–0.96 across 33 regions ([ESSD](https://essd.copernicus.org/articles/16/5357/2024/)) | Inputs observe the outcome (radar, optical, footprints) | No: a site not yet built has nothing to observe |
| Predict from the surrounding built form | Milojevic-Dupont et al.: the morphology of surrounding buildings is highly predictive of height ([PLOS ONE](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7725312/)) | Neighbouring buildings carry the local height | Partly: the existing surroundings of a site are known |
| Distribute known totals | WorldPop random-forest population maps spread census counts using settlement covariates ([Stevens et al. 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4331277)) | Totals per area are given; covariates observe settlement | No: the total is what we want to know |
| Add spatial context to the model | Random forests with spatial-lag features: errors up to 33% lower ([ar5iv](https://ar5iv.arxiv.org/html/1902.00562)); block-level context in building-height models: RMSE 32% lower ([PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8917199/)) | Nearby values are informative | Yes, if the context excludes the site itself |
| Random rather than spatial testing | – | Neighbouring cells leak into the test set ([Ploton et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486894)) | Inflated; in our Dutch data random folds gave 0.36 where spatial folds gave about 0 at hexagon level |

**Reading:** most high-R² global models either observe the buildings or are tested in a way that leaks. Our tool must predict a site from conditions that exist before it is built and is tested spatially, so its ceiling is lower. The legitimate lever is context: the existing surroundings of a site.

## 2. Prime locations (Ahlfeldt, Albers & Behrens)

A few ultra-dense "prime locations" can concentrate up to half of a city's tradable-services jobs on a tiny share of land ([AER: Insights 2026](https://www.aeaweb.org/doi/10.1257/aeri.20240193)). In 125 global cities, prime locations are persistent and anchored by city size and early public transit; cities without early transit have prime locations farther from their historic cores ([working paper](https://repec.cepr.org/repec/cpr/ceprdp/DP15470.pdf)).

**Test.** Prime locations were identified from tradable-services businesses in Overture places (professional, corporate, financial, legal, real-estate and B2B services): the 70 ha cells holding the densest 30% of them. In every city these were a few per cent of the urban area, as the paper describes. Drivers used: distance to the nearest prime cell other than the site's own (÷ city radius), and tradable businesses 1–3 km away.

**Result:** small gain (0 to +0.04 R²). Business data coverage also varies a lot (Riyadh: 6,519 businesses in Overture vs 38,438 in Kuala Lumpur). **Not adopted for now.** Its main point, that density concentrates in a few persistent centres, is largely captured by the neighbourhood context below.

## 3. Tests (H3 res 9, seven cities)

| R² (log FSI) | Dutch cities | Kuala Lumpur | Dubai | Riyadh |
|---|---|---|---|---|
| v0.6.1, city seen | 0.31–0.36 | 0.19 | 0.25 | 0.41 |
| + prime locations | 0.30–0.37 | 0.19 | 0.28 | 0.44 |
| **+ neighbourhood context** | **0.31–0.41** | **0.32** | **0.42** | **0.52** |
| v0.6.1, trained on Dutch cities only | 0.27–0.34 | 0.03 | 0.07 | 0.13 |
| **+ neighbourhood context, trained on Dutch cities only** | **0.31–0.39** | **0.23** | **0.31** | **0.40** |

**Neighbourhood context** = mean log FSI of built sites 2–4 rings away (≈0.6–1.4 km), excluding the site and its immediate neighbours. For a new edge neighbourhood this is the density of the existing city around it, known before anything is built. It is the largest single gain, and it is what lets a model trained in one country work in another.

**Noise ceiling.** Two independent measures of the same density agree only so far (correlation of log FSI at res 9): official vs GHSL r = 0.65 (Dutch cities); Google vs GHSL r = 0.69 (Kuala Lumpur); footprints vs GHSL r = 0.76 (Dubai) and 0.84 (Riyadh). Part of what the model "misses" is measurement error in the data it is scored against.

## 4. Accuracy by site size (v0.7, each site predicted by a model that did not see its 2 km area)

Typical (median) error of the expected total floor space; in brackets the share of sites within ±25%.

| City | 10 ha site | 70 ha site | 5 km² area |
|---|---|---|---|
| Amsterdam | 32% (42%) | 18% (66%) | 8% (97%) |
| Rotterdam | 37% (39%) | 27% (48%) | 19% (69%) |
| The Hague | 25% (50%) | 15% (74%) | 5% (98%) |
| Utrecht | 27% (48%) | 13% (72%) | 9% (100%) |
| Kuala Lumpur | 41% (32%) | 24% (52%) | 10% (86%) |
| Dubai | 36% (36%) | 23% (53%) | 10% (88%) |
| Riyadh | 28% (45%) | 19% (62%) | 10% (92%) |

For the practice's typical briefs (large neighbourhoods), **site totals are within about a fifth of what is built**. Single 10 ha cells are not reliable on their own. Rotterdam is weaker because its satellite-based level is set about 8% high.

## 5. Dubai and Riyadh

| Item | Dubai | Riyadh |
|---|---|---|
| Study area (GHSL urban centre) | 844 km², 6,570 built sites | 1,072 km², 8,865 built sites |
| Streets / stops (Overture) | 203,795 segments; 206 metro, 41 tram, 1,623 bus stop points | 251,934 segments; 260 metro, 716 bus |
| "Actual" density | 525,464 footprints; floor counts (OpenStreetMap) for 5.5% of buildings but 28% of floor area (towers); else GHSL heights | 631,097 footprints; 99% of floor area from GHSL heights |

**Footprint method checked against official Dutch data:** correlation 0.80 at site scale and 0.84 at district scale, about 12% high (GHSL alone: 0.66 / 0.75, 56% high). Building coverage from footprints matches almost exactly (0.97).

**Caveats:**
- Riyadh's heights are almost all GHSL averages, which are smooth, so its high R² partly reflects a smoother target.
- Overture's bus stops are sparse in both cities.
- Riyadh's metro opened at the end of 2024, after the building data.

## 6. Decisions (v0.7)

1. **Add neighbourhood context** (density of the surrounding area). It changes what "expected" means: *for a site with this location, these streets and transport, and this kind of surrounding area*. A whole district that is under-built compared with the rest of the city no longer shows as a gap; single sites that differ from their surroundings do. For project testing on a city edge, this is the right comparison.
2. **Report accuracy by site size**, not single-cell R². For a 70 ha site the typical error is 13–27%.
3. **Train on all cities with ground truth** (official or satellite/footprint), one model.
4. **Prime locations:** not adopted (small gain, uneven business data); revisit if better business data appear.
