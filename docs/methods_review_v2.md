# Methods review: LandScan, WorldPop, spatial econometrics and skewed densities

21 December 2026 · tests on fourteen cities (Manila and Seoul not yet ready) · scripts: `pipeline/archive/method_checks.py`, `pipeline/archive/worldpop_check.py`

All predictions below are out of fold on areas of about 36 km², and each city's predicted total equals its observed total. Figures compare methods with each other; they are not the published accuracy figures, because the 70 ha scores in sections 3 and 4 do not treat the site as empty.

The theoretical side is in the [theory review](theory_review_v1.md).

## 1. Summary

| Idea | Verdict |
|---|---|
| LandScan Mosaic as a density driver | No: circular, because it is itself built from modelled floor counts |
| LandScan day/night population for land use | Worth a test later, as a check only. Not testable today: the download site's security certificate has expired |
| WorldPop as a driver | No: no gain in accuracy |
| WorldPop as a check on observed GFA | Weak: follows our observed GFA less closely than GHS-POP does |
| LandScan's method for missing floor counts | **Yes: the most useful idea to borrow** (section 5) |
| Spatial spillovers | Already in the model; equal to the textbook alternative |
| Geographically weighted regression (GWR) | No: less accurate than the current model |
| SLEUTH / cellular automata | No: simulates where a city spreads, not how densely it is built |
| Log density, rescaled to totals | Already done; confirmed as a good choice |

## 2. Population data

**How the datasets are made matters more than their resolution.**

- [LandScan Mosaic](https://scispace.com/papers/landscan-mosaic-enables-high-resolution-gridded-population-tcg4azenhi7b) estimates people from building use, floor counts and occupancy rates. Missing building height, floor count and use are [estimated by machine learning](https://www.ornl.gov/news/ornl-releases-landscan-mosaic/). Predicting floor area from it would mostly return its own modelled floor area.
- [GHS-POP](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php) spreads census counts using the distribution, volume and classification of buildings mapped by GHSL.
- [WorldPop](https://developers.google.com/earth-engine/datasets/catalog/WorldPop_GP_100m_R2025A_v1_pop) spreads census counts with a random forest on many map layers.

**Test: residents per hectare against observed GFA per hectare** (correlation of logs, 9 ha hexagons)

| | WorldPop | GHS-POP |
|---|---|---|
| Mean of 13 cities (New York left out: 1.5 GB file) | 0.41 | 0.53 |
| Best | 0.67 (Rome) | 0.75 (Riyadh) |
| Weakest | 0.13 (Dubai) | 0.07 (Sydney) |

GHS-POP's higher figure is not independent evidence: it shares its building data with GHSL, which also fills heights in several cities (Riyadh above all).

**Test: effect on the model** (13 cities, site treated as empty)

| | R², 9 ha | R², 70 ha | Typical error, 70 ha |
|---|---|---|---|
| Current model | 0.466 | 0.672 | 17.5% |
| + residents of the surroundings, WorldPop | 0.467 | 0.672 | 17.5% |
| + residents of the surroundings, GHS-POP | 0.467 | 0.672 | 17.6% |
| + residents on the site itself, WorldPop | 0.498 | 0.673 | 17.5% |

The last row is circular (an empty site has no residents) and still adds nothing at 70 ha. Residents reachable by car are already a driver.

**Test: land use, Dutch cities** (official land use known). GFA per resident is higher where most floor area is non-residential: 234 against 109 m² (GHS-POP). On its own it ranks a non-residential hexagon above a residential one 77% of the time (WorldPop 74%). The existing drivers and amenities already reach 87%; adding GFA per resident gives 89%. Population is a small help for land use, not a substitute.

## 3. Skewed densities

GFA per hectare is strongly right-skewed: mean skewness 3.5 across the cities, against −0.2 after taking logs. The model therefore predicts log density, turns it back into GFA, and rescales each city to its observed total. This is the same logic as WorldPop's: [log population density as the target](https://pmc.ncbi.nlm.nih.gov/articles/PMC4331277), used as weights to share out known totals.

| One-step model, same drivers | R² in logs, 9 ha | R² in GFA, 9 ha | Typical error, 9 ha | Typical error, 70 ha |
|---|---|---|---|---|
| **Log target** | **0.454** | 0.485 | 30.9% | 18.5% |
| Raw target | 0.423 | 0.488 | 30.5% | 17.9% |
| Poisson | 0.412 | 0.485 | 31.1% | 18.5% |
| Gamma | 0.443 | 0.490 | 30.4% | 17.8% |
| *Current two-step model (log)* | *0.485* | *0.512* | *29.5%* | *16.2%* |

- The choice of target hardly matters; the two-step structure matters more.
- **The densest places stay under-predicted whatever the target.** The densest tenth of hexagons is predicted at about 75% of its real GFA, and at 70–72% in every one-step version. The log is not the cause; the drivers do not identify those places well enough. **Correction (v1.1):** picking the densest places by their outcome makes any model look too low. Grouped by what the model predicts, dense places are not under-predicted ([v1.1 write-up](model_review_v11.md), section 3).

## 4. Spatial econometrics

**Spillovers.** Neighbouring hexagons are alike: Moran's I (0 = no pattern, 1 = perfect clustering) of log density is 0.53. Without the surroundings the model leaves 0.33 unexplained; with them, 0.22.

The model uses the density of the surroundings and the difference between the site's drivers and theirs. The second part follows the [SLX model](https://scispace.com/papers/the-slx-model-3meigq1xtj), recommended as the starting point when theory does not dictate a specification. The textbook alternative, regression-kriging, gives the same accuracy:

| | R², 9 ha | R², 70 ha | Typical error, 70 ha |
|---|---|---|---|
| **Current model** | **0.485** | 0.729 | 16.2% |
| Regression-kriging | 0.478 | **0.736** | 16.2% |
| One linear regression for all cities | 0.407 | 0.666 | 18.5% |
| One linear regression per city | 0.422 | 0.636 | 18.6% |
| GWR, nearest 800 hexagons | 0.388 | 0.534 | 19.3% |
| GWR, nearest 300 hexagons | 0.339 | 0.437 | 21.3% |

**GWR** gets worse the more local it is: local coefficients fit local peculiarities that do not carry over to the next district. Its coefficients can also be [unstable through local collinearity](https://scispace.com/papers/multicollinearity-and-correlation-among-local-regression-39mngt9fmw), although [this is disputed](https://scispace.com/papers/geographically-weighted-regression-and-multicollinearity-3uzadujhum). It would also need training data around every site.

**SLEUTH** simulates [urban growth and land-use change](https://scispace.com/papers/mapping-and-modelling-land-use-change-an-application-of-the-2gq6t473un) on a grid. It answers "will this land become urban?", not "how much floor area?".

**Cause and effect.** Neither GWR nor a spatial-lag model turns a pattern into a causal effect. [Gibbons and Overman](https://eprints.lse.ac.uk/43403) argue that spatial econometrics usually leaves identification unsolved and that natural experiments are the better route. The Kuala Lumpur before/after comparison is that kind of test. It did not confirm a station effect, so the levers remain associations.

## 5. What others have done, and what to borrow

| Work | Approach | Relation to this tool |
|---|---|---|
| [Jedwab, Barr and Brueckner](https://scispace.com/papers/cities-without-skylines-worldwide-building-height-gaps-and-8lklvkjam6) | Compare each country's actual stock of tall buildings with what it would be without strict regulation; the gap measures regulation | Same observed-minus-expected logic, by country rather than by neighbourhood |
| [Ahlfeldt and Barr](https://researchonline.lse.ac.uk/id/eprint/112791) | Theory and evidence on what sets building height | Supports the choice of drivers: centrality and access raise land prices, which raise height |
| [Milojevic-Dupont et al.](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7725312/) | Predict building heights from footprints and streets; the surrounding urban fabric is highly predictive | Same main finding as here; usable for filling missing heights |
| [FU3D](https://www.nature.com/articles/s41597-025-05711-4) | Projects built volume worldwide at 1 km from population and GDP | Too coarse for a site |
| [LandScan Mosaic](https://scispace.com/papers/landscan-mosaic-enables-high-resolution-gridded-population-tcg4azenhi7b) | Estimates missing floor counts and uses per building, then people | **Its step for missing floor counts is worth copying** |

**To borrow: estimating missing floor counts.** Riyadh, Tokyo, Seoul and Dubai rely on GHSL heights, which hardly distinguish towers from houses. A model trained on buildings with known floor counts (footprint size and shape, neighbours, streets, satellite height) could replace them. This improves the observed GFA, on which everything else rests. It must be tested by hiding known floor counts, and by predicting cities it has not seen, because Riyadh has almost no floor counts of its own.

## 6. Limits of this review

- LandScan was not tested.
- Several papers were read as abstracts or search extracts, not in full.
- No published model was found that predicts neighbourhood floor area across many cities from masterplan levers. That is a gap in these searches, not proof that none exists.
