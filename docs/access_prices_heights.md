# What could still improve the estimates? Access to jobs, prices and building heights

**22 December 2026. Sections 1 to 3 are tests that changed nothing in the model. Section 4, better building heights, is in use since v1.7. All figures are measured on the data of v1.7.**

**How the sources were read.** A = abstract only. P = paper read in full. Points marked *(our reading)* are ours.

## Short answer

1. **Access to jobs matters for density, but the tool already has it.** On its own, it is one of the better predictors. Once the density around a site is known, it adds nothing: the error does not move.
2. **The same is true of real rush-hour travel times, home prices and rents.** An open dataset covers ten of our eighteen cities, so this could be tested for the first time. We had expected these to help; they do not.
3. **For a masterplan, a new line is best described by its stations,** as now. Describing it by the jobs it reaches predicts slightly worse.
4. **Better building heights do help.** A free 10 m height map cuts the error of estimated floor area by about a seventh, both where a city has some recorded floors and where it has none. It is in use since v1.7 (section 4).

## 1. Is access to jobs in the model?

It was, until v1.4: jobs reachable by car, for every city. It was dropped in v1.5 because it changed nothing. Public-transport timetables were used in the [Dutch pilot](pilot_nl_v2.md) only, because they are not available everywhere.

This time access was measured in four ways, all in the regression now in use:

| Measure | Cities | How |
|---|---|---|
| Jobs reachable by car | 18 | Road network at typical free-flow speeds. A job counts for less the further away it is (7% less per minute, as in the [IGC Cities Spatial Model](review_literature_v1.md), section 5) |
| Jobs and people reachable by train and metro | 18 | **New.** Walk, wait 5 minutes, ride at 40 km/h plus 1 minute per stop, walk. Built from tracks and stations alone, so it needs no timetables |
| Jobs reachable from the nearest station | 18 | **New.** Tells a well-connected station from a poorly connected one |
| Minutes to the centre at rush hour, by car and public transport | 10 | **New.** Google travel times from an [open dataset of 192 cities](https://doi.org/10.5281/zenodo.7086267) (Lepetit, Viguié and Liotta, CC BY 4.0) |

There is no worldwide source of jobs. The volume of non-residential buildings stands in for them ([GHSL](https://human-settlement.emergency.copernicus.eu/)). Jobs within 2.5 km are left out, so that a place's own density never counts as access.

## 2. Does it improve the prediction?

**Empty sites of ~70 ha in areas the model has not seen, masterplan version.** Change = change in squared error; below zero is better. In brackets: its standard error.

| Added to the tool | Cities | Typical error before → after | Change in squared error |
|---|---|---|---|
| Jobs reachable by car | 18 | 18.5% → 18.5% | 0.0% (0.0) |
| Jobs reachable by rail | 18 | 18.5% → 18.5% | 0.0% (0.0) |
| People reachable by rail | 18 | 18.5% → 18.5% | 0.0% (0.0) |
| Jobs within 45 minutes by rail | 18 | 18.5% → 18.5% | 0.0% (0.0) |
| Jobs reachable from the nearest station | 18 | 18.5% → 18.5% | 0.0% (0.0) |
| Rush-hour minutes by public transport | 10 | 18.2% → 18.3% | 0.0% (0.2) |
| Rush-hour minutes by car | 10 | 18.2% → 18.2% | +0.1% (0.0) |
| Asking price of homes per m² | 10 | 18.0% → 18.0% | +0.1% (0.0) |
| Asking rent per m² | 10 | 18.1% → 18.1% | −0.3% (0.1) |
| **Jobs by rail instead of distance to train and metro stations** | 18 | 18.5% → 18.8% | **+1.6% (0.4), worse** |

Each variable is entered as the difference between the site and its surroundings, like the others. Entered as the site's own value, on the city map, or in cities the model has never seen, the change stays between −0.3% and +0.4%.

**Without the density of the surroundings, access does matter:**

| Known about the site | Typical error, 70 ha | R² |
|---|---|---|
| Its stations, stops, streets and main roads only | 28.9% | 0.26 |
| + jobs reachable by car | 28.1% | 0.30 |
| + jobs by car and rail, and distance to the centre | 27.7% | 0.30 |
| For comparison: the tool, with the density of the surroundings | 18.5% | 0.64 |

**Why it disappears** *(our reading)*:
- **Access hardly changes within a kilometre.** A site and its surroundings reach nearly the same jobs in nearly the same time.
- **The surroundings were built with that access.** Their density already contains what it was worth to builders, together with what we cannot measure, such as planning rules.
- **Density outlives access.** In Los Angeles, places near former tram stops are [still denser decades after the lines closed](https://scispace.com/papers/vestiges-of-transit-urban-persistence-at-a-micro-sale-3kpa3bi1no) (A), and today's zoning explains most of it statistically.

## 3. And for a masterplan that brings a new line?

This is where access could matter most: the plan changes the site's access, while the surroundings stay as they are.

- **Stations already carry this effect:** a metro station at 400 m goes with 12% more GFA, a train station with 9% ([the equation](regression_v16.md)), capped by what before-and-after studies support ([limits](lever_evidence_v12.md)).
- **A station that reaches twice as many jobs goes with only about 1% more GFA** than one that does not. The direction is the same in 14 of 18 cities, but the effect is too small to use.
- **An upper bound:** ignoring the surroundings, 10% more jobs within reach by car goes with about 5% more GFA. Part of that is the reverse effect, since roads and jobs also go where density is.

**What studies of change find:**

| Study | Finding |
|---|---|
| [48 US cities](https://scispace.com/papers/how-transit-scaling-shapes-cities-3lgm4pbf4y) (A) | More jobs within reach by public transport goes with higher residential density. A comparison of places, not of before and after |
| [Amsterdam, North–South metro line](https://doi.org/10.1177/00420980261483896) (P) | Measured by jobs reachable within 30 minutes. House prices rose by 2.1% on average. Up to 2022, housing density rose clearly around one station of five, away from the centre, and not significantly overall |
| [Toronto, Sheppard line](https://scispace.com/papers/the-sheppard-subway-line-toronto-changes-in-residential-land-2pax3s8ryj) (A) | Weak link between the change in access and the change in density over ten years; station areas densified faster than similar places in most cases |
| [Bengaluru](http://dx.doi.org/10.22617/WPS230480-2) (P) | Buildings stay low even next to the metro because of floor-area limits. In the authors' model the metro alone raises welfare by 1.3%, and by 3.4% when the limits are relaxed near stations |
| [Lyon](https://scispace.com/papers/urban-growth-and-accessibility-interest-and-limits-of-2qlt8u8eri) (A) | Access explains density in each year, but not how it changed |

**Conclusion:** access to jobs is possible to implement and now exists for every city, in seconds per city. It should stay out of the regression, because it repeats what is there and predicts no better. This follows the rule of keeping only meaningful variables that do not overlap.

## 4. Better building heights

**Does the tool estimate building heights?** Yes, since v1.1. Observed GFA is outline × floors. Where no floors or height are recorded, a second model estimates the floors from the outline, the neighbouring buildings, the building class and satellite heights ([methodology](methodology.md), section 7.4). It fills gaps in *observed* GFA. It does not predict the height of a masterplan: the tool predicts GFA.

**Its weak spot is towers,** above all where few floors are recorded: only 1% of floor area in Riyadh, 14% in Manila, 18% in Kuala Lumpur and 27% in Dubai. Its worldwide satellite input has cells of 100 m, too coarse to tell a tower from the car park beside it.

**A finer map is in use since v1.7:** heights for every 10 m, worldwide, from the Sentinel satellites ([Chen et al. 2025](https://zenodo.org/records/13285155), CC BY 4.0). It was added to the inputs of the floor model and tested on buildings with known floors. All figures are typical errors in floor area for a 70 ha site:

| City | Some floors recorded: without → with the map | No floors recorded: without → with the map |
|---|---|---|
| Dubai | 39% → **34%** | 49% → **46%** |
| Dutch cities | 12% → **10%** | 21% → 22% |
| Kuala Lumpur | 12% → **11%** | 14% → **11%** |
| London | 12% → **9%** | 13% → **11%** |
| Manila | 13% → 14% | 15% → **12%** |
| New York | 13% → **12%** | 17% → 19% |
| Prague | 11% → **9%** | 15% → **12%** |
| Rome | 18% → **12%** | 26% → **19%** |
| São Paulo | 8% → **7%** | 37% → **35%** |
| Seoul | 14% → **11%** | 31% → **17%** |
| Singapore | 11% → **9%** | 30% → **14%** |
| Sydney | 20% → **17%** | 43% → **33%** |
| Tokyo | 12% → **11%** | 24% → 28% |
| **Average** | **15% → 13%** | **26% → 22%** |

- **"Some floors recorded":** areas of ~5 km² are hidden, the rest of the city is known. **"No floors recorded":** the whole city is hidden. This is the case of Riyadh, which has too few known buildings to test directly.
- **Towers:** the share of floor area above 12 floors that is captured rises from 59% to 65%, and from 52% to 59% in a hidden city. Towers stay the weak spot.
- **Correction.** The first test, in five cities, promised more for Dubai (38% → 27%). With all cities in the training data the gain there is smaller.

**One factor per city was added at the same time.** Even with the map, the total of the estimated buildings was 18% too low in Dubai and 28% too high in Sydney. Since v1.7 the estimates of a city are multiplied by one number, recorded ÷ estimated floor area, measured on its own recorded buildings. On areas not used to measure it, totals come out right (within 4% in every city) and the typical error goes from 12.7% to 12.1%. It helps most in Tokyo and Sydney; in London, Manila, New York and Singapore the error is about 1 point higher. Riyadh has too few recorded floors, so it has no factor.

**An independent check: Nairobi.** Google measured heights there from its own satellite images. The map brings our estimates closer to Google's: the typical error of a 70 ha site falls from 52% to 48%, and the correlation between 9 ha hexagons rises from 0.75 to 0.81. The error stays large, which is why Nairobi itself uses Google's heights.

**Not known yet:** what the map itself learned from. If its authors used the same recorded heights as we test on, part of the gain in the table is borrowed. The gain in Nairobi suggests that it is not all borrowed *(our reading)*. The paper is needed to check this.

**A second candidate was tested and not used.** [3D-GloBFP](https://essd.copernicus.org/articles/16/5357/2024/) (Che et al. 2024, read in full) gives one height per building worldwide, for 2020. *Correction: this page used to say it could not be downloaded. The newest files cannot, but the [July 2024 version](https://zenodo.org/records/12674244) can (CC BY 4.0).* Tested on buildings with counted floors:

| | Dubai | Kuala Lumpur | Singapore |
|---|---|---|---|
| Buildings with counted floors that it covers | 12,634 | 39,255 | 25,605 |
| Typical error, 70 ha site: **our floors in use** | **31%** | **14%** | **9%** |
| Typical error, 70 ha site: this dataset | 46% | 58% | 29% |
| Towers above 12 floors, floor area found: ours → this dataset | 75% → 53% | 80% → 66% | 90% → 66% |
| Rank correlation with counted floors among towers: ours → this dataset | 0.50 → 0.13 | 0.53 → 0.13 | 0.67 → 0.14 |
| Height it gives to buildings of 1–2 floors / above 30 floors (median) | 22 / 52 m | 14 / 47 m | 26 / 47 m |

- **It pulls everything towards the middle:** houses come out several times too tall and towers far too low.
- **It adds nothing to our estimate.** Used together with our floors, it changes the error by less than 1 point in all three cities.
- **Riyadh cannot be judged.** The dataset covers only 19% of its buildings, and only 42 of those have counted floors.
- **The paper warns of this itself.** For buildings above 50 m its error is 27 m in West and Central Asia (its figure 3), and it says that high buildings tend to be underestimated.
- **A lesson for our own tests:** its error in the United States is 3.4 m on buildings from its own sources, but 16.4 m on city records it had not used. Accuracy must be measured on data the model has not seen, as we do with hidden areas and hidden cities.

**The GlobalBuildingAtlas was tested on towers too, and is not used.** It gives a height for nearly every building in the world, seen by commercial satellites at 3 m detail ([Zhu et al. 2025](https://scispace.com/papers/globalbuildingatlas-an-open-global-and-complete-dataset-of-z7gb6zrcvx0t), abstract). It was already a benchmark for the Netherlands and London ([accuracy review 2](accuracy_review_v2.md), section 3). Its [worldwide copy](https://source.coop/tge-labs/globalbuildingatlas-lod1) allows the same test in the cities with towers:

| Ours → GlobalBuildingAtlas | Dubai | Kuala Lumpur | Singapore | Seoul |
|---|---|---|---|---|
| Buildings with counted floors that it covers | 13,562 | 41,354 | 29,992 | 68,993 |
| Typical error, 70 ha site | 32% → 40% | 15% → 24% | 9% → 40% | 12% → 55% |
| Towers above 12 floors, floor area found | 69% → 37% | 71% → 47% | 86% → 39% | 90% → 48% |
| Other buildings, floor area against counted | 161% → 120% | 115% → 104% | 106% → 76% | 126% → 68% |
| Rank correlation with counted floors among towers | 0.49 → 0.32 | 0.45 → 0.32 | 0.63 → 0.39 | 0.47 → 0.36 |

- **Closer than ours on buildings up to 12 floors in Dubai and Kuala Lumpur, weak on towers everywhere.** It finds less than half of their floor area. A [study in India](https://scispace.com/papers/evaluating-the-suitability-of-the-globalbuildingatlas-for-5a7xng67bki8) (abstract) also finds its heights too low, more so for taller buildings.
- **It adds little next to our floors,** even when a flexible model decides where to trust it. The 70 ha error then falls by 0.2 to 0.9 points in Kuala Lumpur, Singapore and Seoul, and rises by 0.5 in Dubai. The share of tower floor area found rises by 2 points at most.
- **Riyadh:** it covers 99% of the buildings, but only 254 of those have counted floors, too few to judge.
- **Its licence rules out commercial use** (CC BY-NC 4.0), so it stays a benchmark either way.

**A lead for Dubai that did not hold elsewhere.** In the same tests, correcting our own estimates for the size of the outline, learned from Dubai's counted buildings, cuts the 70 ha error there from 32% to 25% in areas not used for it. In Kuala Lumpur, Singapore and Seoul the gain is under 1 point. It has not been adopted: tried in thirteen cities, it makes eight of them worse ([towers and stepped buildings](building_parts.md), section 5).

Figures for our own floors differ slightly between the two tables, because each dataset covers a different set of buildings. Both checks are in `pipeline/checks/height_products.py`.

## 5. What this says about the remaining error

About a third of the difference between sites stays unexplained. Candidates that have now been tested and do not reduce it: a more flexible algorithm ([v1.3](algorithms_and_stations_v13.md)), interchanges and rail centrality (v1.3), access to jobs, travel times, home prices and rents. That leaves:

1. **Planning rules.** No worldwide source. For a project, the practice usually knows them.
2. **Observed GFA that is itself estimated.** Sites where most floors are recorded were predicted better than others: 15.4% against 18.4% in [v1.1](model_review_v11.md). The height map of section 4 reduces this a little; what is left needs local data.
3. **History and decisions about single plots,** which no location variable can predict.

**Correction.** The [v1.3 write-up](algorithms_and_stations_v13.md) named land prices and travel times to jobs as likely improvements, and the [theory review](theory_review_v1.md) said there was no free source of prices. There is one for 192 cities, and it does not help. Two cautions: it holds asking prices of homes, not land prices, and it dates from 2017–2019.

## 6. Limits of these tests

- Rail speeds and waiting times are the same everywhere; buses are not included in access by rail.
- Car times are free-flow, except in the ten cities with Google times. Those are times to the centre, not to all jobs.
- Prices are on a 1 km grid, averaged over the adverts within 1.5 km. Sale prices are used where they cover most of the city, rents elsewhere (Sydney, Prague and New York).
- All of these are comparisons between places, not proof of what a change would cause.

## 7. Run it

From `pipeline/`: `CITYSET=<city> python3 checks/station_network.py` and `CITYSET=<city> python3 checks/job_access.py measure` for every city, then `python3 checks/job_access.py test masterplan|map|alone` and `python3 checks/job_access.py prices prices|rents|"travel times"`. For the heights: `python3 checks/height_map_test.py own`, `new`, `level` and `nairobi` (one to four minutes each).
