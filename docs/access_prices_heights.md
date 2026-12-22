# What could still improve the estimates? Access to jobs, prices and building heights

**22 December 2026. Tests only: the model (v1.6) and the map have not changed.**

**How the sources were read.** A = abstract only. P = paper read in full. Points marked *(our reading)* are ours.

## Short answer

1. **Access to jobs matters for density, but the tool already has it.** On its own, it is one of the better predictors. Once the density around a site is known, it adds nothing: the error does not move.
2. **The same is true of real rush-hour travel times, home prices and rents.** An open dataset covers ten of our eighteen cities, so this could be tested for the first time. We had expected these to help; they do not.
3. **For a masterplan, a new line is best described by its stations,** as now. Describing it by the jobs it reaches predicts slightly worse.
4. **Better building heights do help.** A free 10 m height map cuts the error of estimated floor area by about a fifth where a city has some recorded floors, and by about a quarter where it has none. It is not in the tool yet (section 4).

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
| Jobs reachable by car | 18 | 18.8% → 18.8% | −0.1% (0.0) |
| Jobs reachable by rail | 18 | 18.8% → 18.9% | 0.0% (0.0) |
| People reachable by rail | 18 | 18.8% → 18.9% | 0.0% (0.0) |
| Jobs within 45 minutes by rail | 18 | 18.8% → 18.9% | 0.0% (0.0) |
| Jobs reachable from the nearest station | 18 | 18.8% → 18.8% | 0.0% (0.0) |
| Rush-hour minutes by public transport | 10 | 18.2% → 18.3% | 0.0% (0.2) |
| Rush-hour minutes by car | 10 | 18.2% → 18.2% | +0.1% (0.0) |
| Asking price of homes per m² | 10 | 17.8% → 17.8% | +0.1% (0.1) |
| Asking rent per m² | 10 | 17.9% → 17.9% | −0.2% (0.1) |
| **Jobs by rail instead of distance to train and metro stations** | 18 | 18.8% → 19.2% | **+1.5% (0.4), worse** |

Each variable is entered as the difference between the site and its surroundings, like the others. Entered as the site's own value, on the city map, or in cities the model has never seen, the change stays between −0.3% and +0.5%.

**Without the density of the surroundings, access does matter:**

| Known about the site | Typical error, 70 ha | R² |
|---|---|---|
| Its stations, stops, streets and main roads only | 29.6% | 0.25 |
| + jobs reachable by car | 28.7% | 0.29 |
| + jobs by car and rail, and distance to the centre | 28.8% | 0.29 |
| For comparison: the tool, with the density of the surroundings | 18.8% | 0.64 |

**Why it disappears** *(our reading)*:
- **Access hardly changes within a kilometre.** A site and its surroundings reach nearly the same jobs in nearly the same time.
- **The surroundings were built with that access.** Their density already contains what it was worth to builders, together with what we cannot measure, such as planning rules.
- **Density outlives access.** In Los Angeles, places near former tram stops are [still denser decades after the lines closed](https://scispace.com/papers/vestiges-of-transit-urban-persistence-at-a-micro-sale-3kpa3bi1no) (A), and today's zoning explains most of it statistically.

## 3. And for a masterplan that brings a new line?

This is where access could matter most: the plan changes the site's access, while the surroundings stay as they are.

- **Stations already carry this effect:** a metro station at 400 m goes with 12% more GFA, a train station with 9% ([the equation](regression_v16.md)), capped by what before-and-after studies support ([limits](lever_evidence_v12.md)).
- **A station that reaches twice as many jobs goes with only about 1% more GFA** than one that does not. The direction is the same in 15 of 18 cities, but the effect is too small to use.
- **An upper bound:** ignoring the surroundings, 10% more jobs within reach by car goes with about 6% more GFA. Part of that is the reverse effect, since roads and jobs also go where density is.

**What studies of change find:**

| Study | Finding |
|---|---|
| [48 US cities](https://scispace.com/papers/how-transit-scaling-shapes-cities-3lgm4pbf4y) (A) | More jobs within reach by public transport goes with higher residential density. A comparison of places, not of before and after |
| [Amsterdam, North–South metro line](https://scispace.com/papers/impacts-of-new-light-rail-investment-on-accessibility-and-01tesestab2h) (A) | Measured by jobs reachable within 30 minutes. Effects were strongest where access improved most, but housing density changed little or not significantly |
| [Toronto, Sheppard line](https://scispace.com/papers/the-sheppard-subway-line-toronto-changes-in-residential-land-2pax3s8ryj) (A) | Weak link between the change in access and the change in density over ten years; station areas densified faster than similar places in most cases |
| [Bengaluru](https://scispace.com/papers/faster-taller-better-transit-improvements-and-land-use-3lg5xlny37) (A) | Buildings stay low even next to the metro because of floor-area limits. The gains are several times larger when the limits are relaxed near stations |
| [Lyon](https://scispace.com/papers/urban-growth-and-accessibility-interest-and-limits-of-2qlt8u8eri) (A) | Access explains density in each year, but not how it changed |

**Conclusion:** access to jobs is possible to implement and now exists for every city, in seconds per city. It should stay out of the regression, because it repeats what is there and predicts no better. This follows the rule of keeping only meaningful variables that do not overlap.

## 4. Better building heights

**Does the tool estimate building heights?** Yes, since v1.1. Observed GFA is outline × floors. Where no floors or height are recorded, a second model estimates the floors from the outline, the neighbouring buildings, the building class and satellite heights ([methodology](methodology.md), section 7.4). It fills gaps in *observed* GFA. It does not predict the height of a masterplan: the tool predicts GFA.

**Its weak spot is towers,** above all where few floors are recorded: only 1% of floor area in Riyadh, 14% in Manila, 18% in Kuala Lumpur and 27% in Dubai. Its worldwide satellite input has cells of 100 m, too coarse to tell a tower from the car park beside it.

**A finer map now exists:** heights for every 10 m, worldwide, from the Sentinel satellites ([Chen et al. 2025](https://zenodo.org/records/13285155), CC BY 4.0). It was added to the inputs of the floor model and tested on buildings with known floors, in the five cities downloaded so far. All figures are typical errors in floor area for a 70 ha site:

| City | Some floors recorded: in use → with the map | No floors recorded: in use → with the map |
|---|---|---|
| Dubai | 38% → **27%** | 49% → **39%** |
| Kuala Lumpur | 13% → **10%** | 14% → **11%** |
| Seoul | 14% → **12%** | 30% → **19%** |
| Singapore | 10% → **9%** | 28% → **20%** |
| São Paulo | 8% → 8% | 38% → **26%** |
| **Average** | **17% → 13%** | **31% → 23%** |

- **"Some floors recorded":** areas of ~5 km² are hidden, the rest of the city is known. **"No floors recorded":** the whole city is hidden. This is the case of Riyadh, which has too few known buildings to test directly.
- **Towers:** the share of floor area above 12 floors that is captured rises from 73% to 78%, and from 54% to 62% in a hidden city.
- **Levels:** in a hidden city the estimated total rises from 88% to 96% of the real one, so less floor area is missed.
- **On its own the map is poor:** divided by 3 m per floor it is further off than the floor model in Dubai and São Paulo. It is useful as one input among others.

**Not known yet:**
- **What the map itself learned from.** If its authors used the same recorded heights as we test on, part of the gain is borrowed. The paper is needed to check this.
- **How much the density predictions gain.** That needs the map for all cities, new observed GFA and a new fit.

Another candidate, [3D-GloBFP](https://essd.copernicus.org/articles/16/5357/2024/), gives a height per building and has an open licence, but its download site cannot be reached from the project's environment.

## 5. What this says about the remaining error

About a third of the difference between sites stays unexplained. Candidates that have now been tested and do not reduce it: a more flexible algorithm ([v1.3](algorithms_and_stations_v13.md)), interchanges and rail centrality (v1.3), access to jobs, travel times, home prices and rents. That leaves:

1. **Planning rules.** No worldwide source. For a project, the practice usually knows them.
2. **Observed GFA that is itself estimated.** Sites where most floors are recorded were predicted better than others: 15.4% against 18.4% in [v1.1](model_review_v11.md). Section 4 shows a way to reduce this.
3. **History and decisions about single plots,** which no location variable can predict.

**Correction.** The [v1.3 write-up](algorithms_and_stations_v13.md) named land prices and travel times to jobs as likely improvements, and the [theory review](theory_review_v1.md) said there was no free source of prices. There is one for 192 cities, and it does not help. Two cautions: it holds asking prices of homes, not land prices, and it dates from 2017–2019.

## 6. Limits of these tests

- Rail speeds and waiting times are the same everywhere; buses are not included in access by rail.
- Car times are free-flow, except in the ten cities with Google times. Those are times to the centre, not to all jobs.
- Prices are on a 1 km grid, averaged over the adverts within 1.5 km. Sale prices are used where they cover most of the city, rents elsewhere (Sydney, Prague and New York).
- All of these are comparisons between places, not proof of what a change would cause.

## 7. Run it

From `pipeline/`: `CITYSET=<city> python3 checks/station_network.py` and `CITYSET=<city> python3 checks/job_access.py measure` for every city, then `python3 checks/job_access.py test masterplan|map|alone` and `python3 checks/job_access.py prices prices|rents|"travel times"`. For the heights: `python3 checks/height_map.py own` and `new` (about four minutes each).
