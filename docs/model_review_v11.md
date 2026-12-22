# Floors, centres and model review – methodology v1.1

22 December 2026 · follows [the v1.0 write-up](cities_v10.md) · sixteen cities, one model

## In short

- **Missing floor counts are now estimated building by building.** On buildings whose floors are known, the error of a 70 ha site's floor area falls from about 40% to 15% (section 1).
- **The density model is slightly more accurate:** a 70 ha site is typically 17.1% off, from 17.7% in v1.0, and 17.3% off in a city the model has never seen. It needs 14 drivers instead of 18.
- **Centres in two steps:** the likelihood of a centre can be predicted usefully and is now on the map. Splitting the GFA prediction in two does not improve it, so there is still one model and one predicted GFA (section 2).
- **Review:** accuracy survives every robustness test. One data error was found and fixed, one published figure was misleading and is corrected, and the code is reduced to a numbered chain (sections 3–5).

## 1. Observed GFA: estimating missing floors

**The problem.** Observed GFA is building outline × floors. Outside the Netherlands, most outlines have no floor count. Until v1.0, the gaps were filled with GHSL satellite heights, which flatten towers and overstate low buildings.

**The method** follows [Stipek et al. 2024](https://doi.org/10.1038/s41598-024-66467-2), who predict building height from the shape of outlines, and [LandScan Mosaic](https://doi.org/10.1038/s41598-025-28125-z), which predicts floor counts the same way. A gradient-boosted model learns from buildings with known floors in all cities. It uses the outline's size and shape, the outlines around it, the building class, and satellite heights (GHSL everywhere; Google's 4 m heights in Kuala Lumpur, Singapore and Manila). Three choices matter:
- **Streets, stations and amenities are deliberately left out.** They are drivers of the density model; using them here would make that model look better than it is.
- **Sheds, glasshouses, garages and barns count as one floor** unless a count is recorded.
- **Recorded data always win:** a floor count first, then a recorded height ÷ 3 m, then the estimate.

**The test.** Whole areas of buildings with known floors were hidden and predicted (average of twelve city sets, the Dutch cities counting as one; `pipeline/checks/floor_model.py`).

| | Satellite heights alone (v1.0) | Estimate, city not in the training | **Estimate, as used** |
|---|---|---|---|
| Typical error of floor area, ~10 ha hexagon | 44% | 29% | **17%** |
| Typical error of floor area, 70 ha site | 40% | 26% | **15%** |
| Correlation of floors between hexagons | 0.46 | 0.70 | **0.81** |
| Share of floor area above 12 floors that is captured | 33% | 47% | **57%** |

- **It is better in every city tested,** most in Tokyo (64% to 11% per hexagon), Sydney (70% to 17%) and Kuala Lumpur (56% to 13%), least in Dubai (64% to 45%).
- **Towers are still too low.** Just over half of the floor area above 12 floors is captured.
- **Riyadh** has 347 buildings with known floors, so it relies on what other cities teach. In a separate check on those buildings, its error falls from 69% to 46% per hexagon: better, still weak.
- **Manila's** test rests on fewer than 5,000 buildings (47% to 15%).
- **The Dutch cities are the exception.** Checked against official floor area, satellite heights rank sites slightly better there (correlation 0.89 against 0.87). They use official data anyway.

**What changed in observed GFA** (million m², whole study area)

| | Satellite for the gaps | New | Floor area with recorded floors or height |
|---|---|---|---|
| Prague | 117 | 115 | 79% |
| Rome | 229 | 227 | 67% |
| London | 730 | 711 | 67% |
| New York | 1,058 | 1,054 | 93% |
| Sydney | 523 | 472 | 66% |
| Seoul | 1,151 | 1,037 | 60% |
| Tokyo | 2,025 | 1,534 | 30% |
| Singapore | 559 | 527 | 58% |
| Kuala Lumpur | 1,053 | 862 | 18% |
| Manila | 867 | 674 | 14% |
| Dubai | 621 | 604 | 27% |
| Riyadh | 902 | 831 | 1% |

The first column uses GHSL for every gap. v1.0 used Google heights in Kuala Lumpur, Singapore and Manila, which gave lower totals (824, 497 and 485). **Manila's GFA on the map therefore rises by 39%.** v1.0 divided Google's heights by 4.43 m per floor, a figure set mostly by the city's mapped towers. That counted low buildings of 3–7 m as 1.2 floors, where the 17,767 mapped ones have 2.0.

**Known limitation: 3 m per floor.** Where both height and floors are recorded, offices, hotels and shops of six or more floors measure about 4 m per floor (New York 3.9, Seoul 4.1, Tokyo 4.1, Sydney 4.1), apartments about 2.3–3.3 m. Office districts in cities that rely on recorded heights, above all New York, are therefore somewhat overstated. Correcting it would change city totals by only 0.5–1.8%, because the use of most buildings is unknown. It is left as it is.

## 2. Centres in two steps

**What was tested.** Instead of one prediction: first the likelihood that a site is a centre, then separate densities for centres and other places, weighted by that likelihood.

**What counts as a centre.** A ~70 ha site with at least twice the activity (amenities plus workplaces) of its surroundings, among the busiest fifth of its city. This is the residual idea used for Paris by [Garcia-López, Hémet & Viladecans-Marsal](https://doi.org/10.2139/SSRN.2664538). 9% of sites qualify.

**Does it improve predicted GFA? No** (`pipeline/checks/centres_two_steps.py`, empty 70 ha sites)

| | Without amenities | With amenities |
|---|---|---|
| One step | 19.0% / R² 0.63 | **17.1% / 0.69** |
| Two steps | 18.9% / 0.63 | 17.2% / 0.69 |

The reason is that amenity density already tells the model whether a site is a centre. With amenities, the model predicts centres at 98% of their real GFA; without them, at 82%. Entering the planned amenities of a masterplan is the same as telling the tool that a centre is intended.

**Is the likelihood useful on its own? Yes.** From public transport, streets, main roads, position in the city and surrounding density only – not the site's own amenities or density:

| Class on the map | Share of sites | Of which centres today |
|---|---|---|
| Mostly housing | 44% | 2% |
| Some potential | 48% | 11% |
| Strong potential | 8% | 37% |

- Picking one centre and one other site at random, the model ranks the centre higher 78% of the time, and 77% in a city it has never seen (50% would be guessing).
- **It is an association.** Stations were often built where centres already were.
- **It cannot tell an office district from a mixed-use centre.** Worldwide data on workplaces are too thin.

**How it serves a masterplan.** Low potential with a brief that assumes a centre is a warning. Strong potential without a centre today is an opportunity to look at.

## 3. Is the accuracy real?

Typical error of an empty 70 ha site, average over the sixteen cities (`pipeline/checks/`).

| Test | Typical error | R² |
|---|---|---|
| **The model** | **17.1%** | **0.69** |
| Other random divisions into training and test areas (five) | 17.0–17.1% | 0.69 |
| 1.4 km gap between training and test areas ([Roberts et al. 2017](https://doi.org/10.1111/ecog.02881)) | 17.1% | 0.69 |
| Every city counts equally in training | 17.2% | 0.69 |
| City never seen | 17.3% | 0.68 |
| Ordinary regression on the same inputs | 17.8% | 0.67 |
| Only surroundings and amenities | 17.9% | 0.67 |
| Without amenities | 19.0% | 0.63 |
| Copying the surroundings | 20.4% | 0.57 |

- **An ordinary regression comes close.** Machine learning adds less than one percentage point. The strength lies in the inputs, not in the algorithm.
- **Surroundings and amenities carry most of the accuracy.** Public transport, streets, main roads and location together bring the error from 17.9% to 17.1% once amenities are known, and from 20.4% to 19.0% when they are not. So the model says a lot about what fits a context, and less about what new infrastructure would change.
- **The gain over v1.0 is small and not fully like for like.** Observed GFA changed as well, and estimated floors vary less between places than real ones, which makes some cities easier to predict. Kuala Lumpur improved most (27% to 22%), Manila from 18% to 14%; Seoul got worse (22% to 25%), as its real variation is now better visible.
- **It does not come from the estimated floors.** Sites where most floors are recorded are predicted slightly better (15.4%) than sites where most are estimated (18.4%).

**Correction: dense places are not under-predicted.** Earlier write-ups said that sites at least twice as dense as their surroundings are predicted at 58% of their real GFA. That figure picks sites on their outcome, which makes any model look too low. The fair question is whether sites that the model *expects* to be dense are. They are: sites predicted at 2.0 times their surroundings are 2.0 times as dense. Judged across all sites, observed differences are 0.97 times the predicted ones (1.00 would be perfect; the test of [Mincer & Zarnowitz 1969](https://www.nber.org/books-and-chapters/economic-forecasts-and-expectations-analysis-forecasting-behavior-and-performance/evaluation-economic-forecasts)). No correction is needed. Individual towers and exceptional places remain unpredictable from location.

## 4. Econometric review

| Question | Status |
|---|---|
| Skewed densities | Handled: the model works on log density; totals are rescaled per city |
| Differences between cities | Handled: city averages removed (city fixed effects), since v1.1 from the training areas only |
| Neighbouring sites resemble each other | Handled: tests on whole ~36 km² areas and unseen cities; standard errors of the benchmark regression are clustered on those areas (690) |
| Density of the surroundings as an input | Fit for prediction: it is known for an edge site. Not a causal effect: neighbours share unobserved causes |
| Amenities and density cause each other | Not solvable with a single point in time. Amenities are an input because a masterplan sets them; their effect is a consistency check, not a cause |
| Station effects | Associations. Most of the effect runs through amenities (below) |
| Overlapping drivers | Reduced: 14 drivers instead of 18 (below) |
| Choosing drivers and testing on the same places | Limited risk: the shorter list was also checked on a second division into areas and on unseen cities |
| City totals | Taken as known. The tool says where GFA goes within a city, not how much a city needs |

**Fewer drivers.** Leaving out any one driver except amenities changes the error by at most 0.2 percentage points, so the list was longer than needed. In the benchmark regression, jobs and residents reachable by car even had opposite signs, because they measure almost the same thing (variance inflation 72–77; values above 10 are usually seen as a problem). On the shorter list the highest value is 6. Four drivers were dropped: residents reachable by car, car time to the centre, city-scale street choice and distance to motorways.

| 70 ha site, typical error / R² | 18 drivers | **14 drivers** | 11 drivers |
|---|---|---|---|
| Areas not seen, division 1 | 17.0% / 0.691 | **17.1% / 0.689** | 17.3% / 0.688 |
| Areas not seen, division 2 | 17.1% / 0.691 | **17.0% / 0.690** | 17.3% / 0.688 |
| Cities not seen | 17.3% / 0.682 | **17.3% / 0.682** | 17.5% / 0.680 |

The 11-driver version also drops main-road density and the distances to water and parks. It is slightly worse, and main-road density is something a masterplan can change, so those stay.

**What moves predicted GFA** (median change when one input changes; `pipeline/checks/levers.py`)

| Change | Amenities held constant | Amenities left to follow |
|---|---|---|
| Metro station at 400 m | +3% | +14% |
| Train station at 400 m | +1% | +12% |
| Tram stop at 400 m | +1% | +5% |
| Street layout, from poorly to well connected | +8% | +18% |
| Main roads, from few to many | −8% | −2% |
| Amenities doubled | +11% | – |

A station on its own adds little; a station with the shops and services that usually come with it adds more. In a masterplan the two should be entered together. "Poorly to well connected" and "few to many" are the 25th to 75th percentile of existing places. Main roads go with slightly less GFA per hectare; density here counts all land, and a likely reason is that main roads take up part of it.

## 5. What was fixed and tidied

- **Error found:** 0.1–1.5% of the built 1.5 ha hexagons were matched to stubs of road that are cut off from the network, so they appeared to have no jobs within reach. Only the connected network is used now.
- **City averages** came from all areas, including those used for testing. They now come from the training areas only. The effect was under 1%.
- **One chain of numbered scripts,** from study area to web data, with one list of drivers in one place ([guide](../pipeline/README.md)). Two scripts bring a city from nothing to the map. Rewritten steps were compared with the old ones and give identical results.
- **Timetable data** are no longer used anywhere, not even in the Dutch cities.
- **Earlier versions and one-off tests** moved to `pipeline/archive/`.

## 6. What remains weak

1. Towers in cities with few recorded floors: Riyadh, Manila, Kuala Lumpur, Dubai, Tokyo.
2. Regulation, heritage and building era are not in the model.
3. Amenity counts are thin in Riyadh and Dubai. In Riyadh the model does better without them (15.4% against 16.3%).
4. The effect of new infrastructure is not proven by a model of existing cities, and transport, streets and roads add little accuracy on their own (section 3). Before the site tool is built, lever effects should be limited to what published before-and-after studies support.
