# Do we have the right variables? All plausible causes tested against each other

**22 December 2026. A test on the data of v2.0. The list was adopted in v2.1.** It follows the proposal to [start from causes](causes_first.md) and the [review of what came first](chicken_and_egg.md), and changes the proposed list of variables. All figures: twenty-four cities, 173,269 hexagons, the four Dutch cities counted as one in averages of accuracy.

**How the sources were read.** A = abstract only. Points marked *(our reading)* are ours.

**The question.** Why distance to the main centre, and not to secondary centres? Why not access to jobs, position in the network, or the population within reach?

## Short answer

1. **Most of the proposed list holds.** A search that starts from nothing and picks variables only by how well they predict unseen areas finds nearly the same ones.
2. **Two were missing: jobs within reach and secondary centres.** With them, the causes explain 37% of the density differences between unseen sites, instead of 30%.
3. **One should change:** minutes to the main centre by car instead of kilometres. It explains more, and a new road or bridge can change it.
4. **One should go: closeness to a main road.** Its direction depends on what else is in the equation.
5. **Population within reach should stay out.** Once jobs are known it adds nothing, and it is close to being density itself.
6. **Position in the network is in, through the rail network.** Centrality in the road network is not stable once jobs are known.
7. **The final prediction does not improve** (18.8% typical error before and after). The surroundings already carry these effects. What improves is the explanation, and which changes a plan can be credited with.

## 1. How we decide that a variable is right

Accuracy alone cannot decide, because the surroundings hide most effects. Research warns against adding whatever is available: a control variable needs [a reason in terms of cause and effect](https://scispace.com/papers/statistical-control-requires-causal-justification-2bajjmwy) (A), and some controls [make an estimate worse](https://scispace.com/papers/a-crash-course-in-good-and-bad-controls-in4g7lgi) (A). So a variable must pass five tests:

| Test | How |
|---|---|
| It is a cause in urban economics, not a result of density | Literature |
| It is measured the same way worldwide | Overture, GHSL, Copernicus |
| It explains more of the density in areas and cities the model has not seen | Causes alone, ~70 ha sites |
| Its direction is the same in most cities | Regression city by city |
| Its direction holds whatever else is in the equation | Every possible combination, after [Sala-i-Martin 1997](https://scispace.com/papers/i-just-ran-two-million-regressions-377d31zby1) (A) |

The last method has critics, who prefer to [start from the full list and reduce it](https://scispace.com/papers/we-ran-one-regression-tqdw7g8iky) (A). Section 5 therefore adds a search over all variables.

## 2. Position in the city

R² = share of the density differences between unseen ~70 ha sites that the causes explain, without the surroundings. Stations, stops, junctions, main road and centre are always in. "Range" = extra GFA in a well-placed quarter of a city against a badly placed one.

| Measure | R² instead of km to the centre | R² next to it | Range, on its own | Same direction, next to km |
|---|---|---|---|---|
| None | 0.23 | – | – | – |
| **Kilometres to the main centre (proposed)** | **0.30** | – | +23% | 21 of 24 |
| **Minutes to the main centre by car** | **0.32** | 0.32 | +26% | 20 of 24 |
| Distance to the nearest secondary centre | 0.24 | **0.31** | +8% | **23 of 24** |
| Distance to the five largest secondary centres | 0.27 | 0.32 | +17% | 22 of 24 |
| All centres within reach, weighted by size | 0.29 | 0.30 | +28% | 14 of 24 |
| **Jobs within 15 minutes by car** | **0.35** | **0.36** | +31% | 21 of 24 |
| Jobs within 30 minutes by car | 0.29 | 0.32 | +14% | 16 of 24 |
| Jobs by car, nearer ones counting more | 0.33 | 0.34 | +25% | 19 of 24 |
| Jobs by rail | 0.27 | 0.31 | +19% | 17 of 24 |
| Residents within 15 minutes by car | 0.32 | 0.33 | +29% | 19 of 24 |
| Residents within 30 minutes by car | 0.29 | 0.32 | +14% | 18 of 24 |
| Residents 2.5 to 5 km away | 0.29 | 0.31 | +25% | 18 of 24 |
| Centrality in the road network | 0.31 | 0.32 | +21% | 19 of 24 |

Notes on the measures:
- **Jobs** are the volume of non-residential buildings ([GHSL](https://human-settlement.emergency.copernicus.eu/)), because there is no worldwide source of jobs. **Residents** are [GHS-POP 2020](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php).
- **Everything closer than 2.5 km is left out** of jobs and residents, so that a place's own density does not count as access.
- **Car times are free-flow.** Fifteen minutes here is more in real traffic.
- **Centrality in the road network** = the built-up land within reach by car, whatever is built on it.
- **Secondary centres** are the published [definition of centres](centre_premium.md): 4 to 91 per city.

### Access to jobs
Research supports the question. In Berlin, access to jobs [explains the fall in land prices away from the centre entirely](https://scispace.com/papers/if-alonso-was-right-modeling-accessibility-and-explaining-t8nakaogm2) (A). For house prices, measures with several job centres or access to jobs [do better than distance to one centre](https://scispace.com/papers/urban-location-and-housing-prices-within-a-hedonic-model-3142q4wvlo) (A). In Los Angeles, overall access to jobs [fits where workers live better than one or several centres](https://scispace.com/papers/modelling-worker-residence-distribution-in-the-los-angeles-3nlfub84fb) (A).

Our data agree. Jobs within 15 minutes is the best single measure of position, and it takes about half the effect of the main centre (from +22% to +11% for 20 minutes instead of 30).

**A caution.** Jobs also follow people: across 64 studies, [more results show jobs following people than the reverse](https://scispace.com/papers/do-jobs-follow-people-or-people-follow-jobs-a-meta-analysis-57ozp5rupr) (A). And our stand-in for jobs is buildings, so part of the effect may be "dense places lie near dense places". Counting workplaces on the map instead of building volume, the gain is smaller (R² 0.31) and the direction holds in 13 of 24 cities only. So the effect of jobs is an upper limit. For this reason the [earlier review](chicken_and_egg.md) preferred distance to the centre *instead of* jobs. We now suggest both, with that caution.

### Secondary centres
They matter, but over a short distance. Against places 3 to 5 km from the nearest secondary centre, all other causes equal:

| Distance to the nearest secondary centre | GFA per hectare |
|---|---|
| Up to 1.5 km, outside the centre itself | +15% (11 to 18) |
| 1.5 to 3 km | +4% (2 to 7) |
| 5 to 8 km | −2% (−6 to +3) |

Beyond 3 km there is no effect. Studies differ in the same way. In Spain's largest metropolitan areas, sub-centres [have no significant effect beyond the sub-centre itself](https://scispace.com/papers/does-polycentrism-reduce-land-consumption-an-analysis-for-1it98suouu) (A). In Barcelona, the effect [depends on the kind of sub-centre](https://scispace.com/papers/the-effect-of-employment-sub-centres-on-population-density-285kufc3ik) (A). This variable hardly overlaps with the others. Centres are found by their activity, which also follows density, so this too is an upper limit.

### Population within reach
Residents within 15 minutes behave like jobs, but weaker. Next to jobs they add nothing (R² 0.36 with and without; the effect of twice the residents falls from +12% to +3%). They also overlap more with the density of the surroundings (0.58, against 0.51 for jobs). Within walking distance, population *is* the density of the site and its surroundings, measured again: people live where the floors are. An [earlier test](methods_review_v2.md) found no gain from residents of the surroundings.

## 3. Position in the network

| Measure | R² of the causes | Same direction | Verdict |
|---|---|---|---|
| No station variable | 0.27 | – | |
| Any station, by distance | 0.29 | 20 of 24 | |
| **Station by the stations it reaches in 30 minutes (proposed)** | **0.30** | **21 of 24** | **Keep** |
| Station by the jobs it reaches | 0.30 | 21 of 24 | The same thing (overlap above 30), harder to enter for a plan |
| + number of stations, lines meeting, through traffic by rail | 0.30 | 11 to 15 of 21 to 24 | Adds nothing |
| + street closeness and through traffic, 800 m and 4.8 km (18 cities) | 0.30 | 9 to 18 of 18 | Adds nothing |

A station is therefore already measured by its place in the network. That the number of jobs it reaches gives the same result fits the idea that a station matters because it gives access to work.

## 4. Do they hold in every combination?

Share of all regressions in which a variable has its usual direction, and is also significant. Citywide variables: 4,095 combinations. Local ones: 2,048.

| Variable | Same direction | And significant | Range of its effect |
|---|---|---|---|
| Minutes to the main centre | 100% | 100% | −7 to −18% |
| Distance to secondary centres (five largest) | 100% | 100% | −6 to −11% |
| Jobs within 15 minutes | 100% | 100% | +19 to +29% |
| Rail station by reach | 100% | 100% | +9 to +14% |
| Stops within 800 m | 100% | 100% | +12 to +20% |
| Street junctions | 100% | 100% | +11 to +19% |
| Tram stop | 100% | 100% | +2 to +3% |
| Being a centre | 100% | 100% | +25 to +30% |
| Slope | 100% | 100% | −2 to −5% |
| Land lost to water and parks within 2 km | 100% | 100% | +3 to +5% |
| Jobs by rail | 100% | 100% | +4 to +13% |
| Residents within 15 minutes | 100% | 90% | +4 to +26% |
| Distance to a park | 94% | 79% | 0 to +4% |
| Distance to a motorway | 88% | 75% | −7 to +5% |
| Elevation | 81% | 37% | −1 to +4% |
| Distance to water | 76% | 41% | −5 to +1% |
| **Closeness to a main road** | **72%** | **50%** | −3 to +2% |
| **Centrality in the road network** | **72%** | **55%** | −3 to +20% |

Effects are for a high against a low quarter of the city, so rare things such as tram stops look small here. Slope and land lost to water are stable but small; adding slope raises R² by 0.002. Built-up land in 1975 is also a strong predictor, but it records history rather than a cause a plan can use, and it makes the final prediction worse.

## 5. A search that starts from nothing

Of 40 candidates (several are different measures of the same thing), always adding the one that improves the prediction of unseen areas most:

| Step | Variable added | R² of the causes | Clear gain? |
|---|---|---|---|
| 1 | Minutes to the main centre | 0.20 | yes |
| 2 | Stops within 800 m | 0.28 | yes |
| 3 | Being a centre | 0.32 | yes |
| 4 | Jobs 2.5 to 5 km away | 0.36 | yes |
| 5 | Built over in 1975 | 0.37 | yes |
| 6 | Rail station by jobs reached | 0.39 | yes |
| 7 | Distance to a secondary centre | 0.40 | yes |
| 8 to 12 | Land lost to water, residents, parks, number of stations, residents by rail | 0.41 | no |

The data pick our list, plus jobs, secondary centres and history. **After seven variables nothing more is gained.** Even with everything we can measure worldwide, the causes explain about 40%. What is missing is not on any world map: planning rules, land prices, ownership. In New York, [floor-area limits closed two-thirds or more of this gap](zoning_new_york.md). That is why the surroundings stay in the model.

## 6. The list we would now use

| Variable | Status | Effect on GFA (upper limits in italics) |
|---|---|---|
| Minutes to the main centre by car | replaces km | 20 instead of 30: +11% |
| Jobs within 15 minutes by car | **new** | twice as many: *+12%* |
| Distance to the nearest secondary centre | **new** | 2 km instead of 4: *+6%* |
| Rail station by the stations it reaches | kept | reaching 40 others: +23% (credited to a plan: +18%, since 23 December 2026 0 to +12%) |
| Tram stop | kept, least certain | +28% |
| Stops within 800 m | kept | 8 instead of 4: *+9%* |
| Street junctions | kept | 50% more: +6% |
| Being a centre | kept | *+24%*, for a plan too since v2.1.1 |
| Main road at 100 m | **dropped** | was −4% |

| ~70 ha sites | Causes alone: error / R² | With the surroundings: error / R² |
|---|---|---|
| Proposed before | 29.4% / 0.30 | 18.8% / 0.66 |
| **This list** | **28.1% / 0.37** | **18.8% / 0.66** |
| This list, cities not seen | 28.3% / 0.36 | 18.8% / 0.66 |

- **The number of variables stays small:** eight instead of seven.
- **A masterplan needs no extra input.** Minutes to the centre, jobs within reach and secondary centres follow from where the site is. If a plan brings a new main road or bridge, travel times can be computed again.
- **Very dense sites stay too low:** the densest tenth is predicted at 83% of what is built, with either list.

## 7. Limits

- These are patterns between places, not proof of cause.
- With the surroundings in, the new list is no more accurate than the old one. In squared error it is slightly worse, not clearly so (t = −1.7).
- "Fifteen minutes" was chosen among four ways to count jobs because it did best on unseen areas and unseen cities. The others give the same direction.
- Street centrality was available for 18 of the 24 cities.
- Not tested, because there is no worldwide source: planning rules, land prices, land ownership and plot sizes, household income.

**To repeat:** `CITYSET=rom python3 pipeline/checks/right_variables.py prepare` for every city set, then `position | one_by_one | stations | combinations | secondary | equations | search`.
