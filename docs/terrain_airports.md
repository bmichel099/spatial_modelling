# Terrain, scarce land and airport limits

**Task 4 of the height model, 23 December 2026.** Measured on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map.

*Section 9 was added later the same day, after two papers could be read in full. No verdict changed.*

*Sections 1 to 3 were written and committed before any effect was measured, and before anything was tested on tall floors (commits `7b73164` and `d5348b3`).*

**How the sources were read.** F = full text or data. A = abstract only. S = only an excerpt in a search result.

## Short answer

1. **Slope does not change how tall buildings are. It changes how much ground they cover.** A slope of 10% instead of 2% goes with 9% less coverage (range −15% to −2%). This is borderline: Istanbul and São Paulo, the two hilliest cities, point the other way. On average floors the effect is zero, give or take 4%. Slope matters more for whether land is built at all: in ten hilly cities, 84% of flat places are built, but 28% of those steeper than 15% (section 9).
2. **Land lost to water or steep slopes within 2 km fails on all three outcomes** and is left out.
3. **Airports get a warning, not a cap.** In the eight cities with recorded floors, 25% of the buildings above 30 m near a large runway stand more than 5 m above the common limit. The rule allowed 5%.
4. **Leaving out the places near runways moves no effect that counts by more than 12%.**
5. **Two earlier verdicts hang on a single city:** tram stops on floors, and water on coverage. Their effects do not change, but each falls just below three quarters of the cities once an input is added.

## 1. What is tested

| Input | How it is measured | How it enters the equation | Expected direction, and why |
|---|---|---|---|
| **Slope** | [Copernicus GLO-30](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) (F). The lowest tenth of each block of 270 m counts as the ground, because the source includes buildings and trees. Slope between blocks, averaged over the hexagon | ln(1 + slope in %), in place, in the surroundings and in the wider area, like the other inputs that differ between neighbours. Shown for 10% instead of 2% | Fewer floors and less coverage: steep land [curtails development](https://scispace.com/papers/the-geographic-determinants-of-housing-supply-2ibn0eqwoo) (F) |
| **Land lost** | Share of the land within 2 km that is water (above 10 ha, Overture) or steeper than 15%, on the same blocks. No parks: that was the older definition in `checks/causes.py` | As a share, once, like minutes to the main centre, because it already is an average of the surroundings. Shown for 20 points more | Taller: scarce land is worth more |
| **Airport limit** | Runways from Overture (theme base, type infrastructure, subtype airport, class runway) | **Not a driver.** A cap or a warning, by section 3 | – |

The terrain data are [free of charge and may be adapted](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N40_00_W074_00_DEM/INFO/eula_F.pdf) (F); the licence does not exclude commercial use.

**A doubt about land lost, noted before the test.** The study closest to our question looks at density within Norwegian cities. It finds that scarce land goes with taller buildings, but [through the supply of each type of land in the whole city, "rather than through local geography"](https://scispace.com/papers/land-scarcity-and-urban-density-within-cities-457x0z41uxlp) (A). If that holds elsewhere, land lost within 2 km will show no effect even though scarcity matters. *(Added later: we have now read the working paper in full. It holds this finding; the published version of 2024 does not. See section 9.)*

## 2. The rule for each input

Each input is added on its own to the final list of drivers: minutes to the main centre, rail station, tram stop, street junctions, water and park. It is then judged on three outcomes, in this order:

1. **Average floors, the main outcome.** The [four conditions of the driver rule](height_drivers.md#1-the-rule-for-keeping-a-driver), unchanged: the 95% range excludes zero; at least three quarters of the cities agree on the direction; the direction is the same in the eight cities with mostly recorded floors; and it is the same under every other choice (without the wider area, every city counting the same, the eight cities only, Poisson, access to jobs instead of minutes).
2. **Tall floors.** The same four conditions and two more, set by the review: in the eight cities, the effect has the same direction, and at least half the size it has in all cities (compared in logs). The effect in the eight cities is the main figure, and the one in all cities stands beside it. The reason: estimated towers come out too low, and floors are recorded more often near stations and centres ([tall buildings](tall_buildings.md)). The first added condition repeats the third of the four, so the new one is the size.
3. **Coverage of the usable land.** The four conditions.

**What follows.** An input that passes on one of the three joins the one list of drivers for the height model (task 5), and is read as an effect only where it passed. An input that passes on none is left out.

**Checks that are reported but do not change the verdict:**

- both inputs in the equation at once;
- land lost with water taken out of the drivers, because the two overlap;
- slope from a second worldwide terrain model, from which buildings and trees were removed ([GEDTM30](https://zenodo.org/records/25388087), 240 m, CC BY 4.0) (F). If tall buildings leak into the first one, the effect of slope will be larger there;
- slope after cutting off every rise of the ground narrower than five blocks (*added after the terrain was checked and before any effect was measured, see below*);
- whether an input improves the prediction in cities the equation has not seen, and what it does to the effects of the other drivers.

If one of the first four reverses the direction, the input is reported as passing by the rule but not safe to read as an effect.

**Addition of 23 December, before any effect was measured.** The terrain was first checked against the bare-earth survey of the United States in New York and Houston. Tall buildings leak into the ground level even with the lowest tenth of each block, and into the second model just as much (section 4). So there is a third slope: the same blocks, after a [morphological opening](https://scispace.com/papers/a-progressive-morphological-filter-for-removing-nonground-7e7ke2dekk) (A), the standard way to take buildings out of laser surveys. It leaks least but also loses small hills, so it stays a check and not the input. The leak works in one direction: it makes tall places look steeper. So:

- if slope goes with *fewer* floors, the leak has hidden part of the effect, and the direction is safe;
- if slope goes with *more* floors, the effect may only be the leak. It then counts only if the third slope also gives a 95% range above zero.

The effects of the other drivers on tall floors come out of the same equations. They belong to task 5 and are not printed.

## 3. The rule for the airport limit

**The limit.** International standards set a flat surface [45 m above the airport, within 4 km of the larger runways](https://issuu.com/igli1975/docs/603670_annex14/54) (S). Fukuoka applies it as law: [54.1 m within 4 km](https://scispace.com/papers/estimating-the-effect-of-land-use-regulation-on-land-price-3hjl3mxkyl) (A). For runways under about 1,200 m the same standard uses 2 to 2.5 km. So the test uses runways of at least 1,200 m, and gives the result for all runways beside it. The elevation of the airport is the highest part of its runway in the terrain data. What is allowed at a place is that elevation plus 45 m, minus the ground at the place.

**The buildings.** In the eight cities, all buildings within 4 km whose height is recorded or whose floors are counted (floors × metres per floor of the city). Heights that Microsoft estimated from imagery are left out. For buildings in parts, the highest part counts.

**When are there too many?** Nearly all buildings are low, so a share of all buildings would say nothing. What matters are the buildings tall enough for the limit to concern them: those above 30 m, about ten floors. A cap is used only if both hold:

1. over the eight cities together, no more than 5% of the recorded buildings above 30 m within 4 km stand more than 5 m above the limit (5 m is one to two floors, the likely error of a height);
2. the same holds in at least three quarters of the cities that have such buildings.

A cap that is wrong more often than one time in twenty would forbid heights that are already being built. If either fails, the tool shows a warning near runways and applies no cap.

**With and without.** The equation is fitted again without the places within 4 km of a runway of at least 1,200 m. An effect depends on them if its verdict changes or if it moves by more than a quarter.

## 4. Are the measurements right?

All inputs exist for all 173,269 built hexagons in the 24 cities, without gaps (the four Dutch cities count as one below).

**Tall buildings leak into the ground level.** The slopes were compared with the [bare-earth survey of the United States](https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/n41w074/USGS_1_n41w074.tif) (F), treated the same way:

| Median slope, % | Survey | Copernicus, lowest tenth (the input) | GEDTM30 | Copernicus, opened |
|---|---|---|---|---|
| New York, up to 3 floors | 1.3 | 1.3 | 1.3 | 0.6 |
| New York, 12–30 floors | 1.2 | 1.6 | 1.7 | 0.6 |
| New York, above 30 floors | **1.0** | **2.8** | **3.2** | 0.7 |
| Houston, up to 3 floors | 0.1 | 0.3 | 0.2 | 0.1 |
| Houston, above 30 floors | **0.2** | **0.8** | **0.6** | 0.5 |
| Agreement with the survey (r), New York / Houston | – | 0.94 / 0.76 | 0.95 / 0.78 | 0.70 / 0.70 |

- Below 12 floors the input is close to the survey. Among towers no spot of ground is left within 270 m for the satellite to see, so the lowest tenth is still partly building.
- A model sold as bare earth leaks just as much. The third slope leaks least, but loses real hills.
- Slope is measured over 540 m. It says how hilly a place is, not how steep a single plot is.

**The cities differ a lot.** Istanbul is the hilliest: 47% of its places are steeper than 5%. In the Dutch cities, Dubai, Houston, Bangkok and Dhaka none is. In no city are more than 2% of the built places steeper than 15%. So "land lost" is mostly water; steep land matters only around Seoul, Santiago and Istanbul.

## 5. Do slope and land lost matter?

The ranges are 95% ranges with cities as the unit. "Cities" counts those that agree on the direction.

| | All cities | Cities | Eight cities with recorded floors | Verdict |
|---|---|---|---|---|
| **Slope of 10% instead of 2%** | | | | |
| Average floors | −0.1% (−4 to +4) | 9 of 21 | −3% (−9 to +4) | **fails** |
| Tall floors | −0.4% (−7 to +6) | 11 of 21 | **−4% (−16 to +9)** | **fails** |
| Coverage of usable land | **−9% (−15 to −2)** | 16 of 21 | −13% (−18 to −8) | **passes all four**; now called **borderline**, because 16 is exactly the minimum. Istanbul and São Paulo, the two hilliest cities, point the other way |
| **20 points more land lost within 2 km** | | | | |
| Average floors | +4% (−5 to +14) | 10 of 21 | +6% (−15 to +32) | **fails** |
| Tall floors | +4% (−7 to +17) | 10 of 21 | **+8% (−20 to +46)** | **fails** |
| Coverage of usable land | −0.1% (−6 to +6) | 12 of 21 | +2% (−3 to +8) | **fails** |

**Slope and coverage: how sure?**

- Every other choice gives −6% to −13%.
- The two other slopes give the same: −9% (−15 to −4) for the second model and −8% (−12 to −5) for the opened one. So the leak is not behind it.
- No single city drives it. Without any one of them the effect is −7% to −11%, and the range stays below zero. Seoul weighs most (13%).
- Five cities point the other way. Dhaka and Bangkok are so flat that they say little (under 3% of the weight together). But Istanbul and São Paulo are the two hilliest cities (+5% and +4%; Cairo +5%), so building on slopes without less coverage is possible.
- In cities the equation has not seen, drivers now explain 15.3% of the differences in coverage instead of 14.1%.

**Slope and floors.** This is a real "little or nothing": the range excludes effects beyond about 4% in either direction.

**Land lost.** This is "we cannot tell": the range would allow up to +14% on floors. Water already is a driver, and the two overlap (r = 0.53). Without water in the list, land lost still fails.

**The other drivers.** Their effects move by about one point at most. But two verdicts change, because the rule asks for three quarters of the cities and both stood exactly there:

| | Before | With slope | With land lost |
|---|---|---|---|
| Tram stop, average floors | +23%, 13 of 17 cities: passes | +23%, 12 of 17: fails | +24%, 12 of 17: fails |
| Water, coverage | −8%, 16 of 21 cities: passes | −7%, 15 of 21: fails | −8%, 15 of 21: fails |

The city that switches sides has an effect close to zero. The tram stop does the opposite on coverage: with slope, 13 instead of 11 cities agree and it passes. Such verdicts are borderline and should be called that.

*Since task 5 there is one label for this, "borderline": all other conditions hold, and the number of agreeing cities is exactly the minimum or one below it. It applies to tram stops on floors and on coverage, to water on coverage and to slope on coverage ([the height model](height_model.md#1-what-is-fixed-before-the-fit)).*

## 6. Airports: a cap or a warning?

**A warning.** Both conditions fail. Counts of buildings above 30 m, within 4 km of a runway of at least 1,200 m:

| | Buildings above 30 m | More than 5 m above the limit | Share |
|---|---|---|---|
| Seoul | 3,708 | 1,915 | 52% |
| New York | 240 | 116 | 48% |
| London | 183 | 69 | 38% |
| Dutch cities | 42 | 6 | 14% |
| Singapore | 8,196 | 1,108 | 14% |
| Prague | 334 | 16 | 5% |
| Houston | 2 | 0 | 0% |
| Rome | 0 | – | – |
| **All eight** | **12,705** | **3,230** | **25%, 5% allowed** |

Two of the seven cities with such buildings stay within 5%; six were needed.

**No reading of the data changes this:**

| | Share above the limit | Cities within 5% |
|---|---|---|
| Runways of any length | 36% | 1 of 8 |
| Only where the ground leaves room for 30 m or more | 18% | 2 of 7 |
| Only buildings with a measured height | 52% | 2 of 7 |
| Only buildings with counted floors | 14% | 1 of 6 |
| More than 10 m above the limit | 18% | 3 of 7 |
| Within 2.5 km only | 14% | 3 of 7 |

**Why so many?**

- **Hills.** The limit is a flat surface. Near Seoul Air Base the ground itself rises above it, and buildings stand on it all the same. Within 4 km of large runways, the ground leaves less than 30 m in 13% of our hexagons.
- **The limit is where a study starts, not a ban.** Under the [new international rules](https://www.caa.co.uk/commercial-industry/airports/safety/new-icao-obstacle-limitation-surfaces/) (S), a building above the outer surfaces is assessed rather than refused.
- **Real limits are drawn per airport,** and often are not circles.

**Airports still hold heights down.** Of the recorded buildings above 30 m, 36% are above 50 m within 4 km of a runway, and 46% beyond. In New York it is 16% against 44%. That is a comparison, not an effect. So the warning is worth having:

> *This site is within 4 km of a runway. A common limit there is 45 m above the airport, about … m above the ground here. Many buildings nearby exceed it, so check the airport's own limits.*

**With and without these places.** 10.6% of the built hexagons lie within 4 km of a large runway. Without them:

| | All places | Without them | Verdict |
|---|---|---|---|
| Minutes to the main centre, floors | +10% | +9% | same |
| Rail station, floors | +20% | +20% | same |
| Tram stop, floors | +23% | +22% | 12 instead of 13 of 17 cities: borderline again |
| Minutes to the main centre, coverage | +8% | +7% | same |
| Street junctions, coverage | +8% | +8% | same |
| Water, coverage | −8% | −8% | same |

By the rule, only the tram stop depends on them, because its verdict changes; its effect hardly does. With runways of any length the largest move is also the tram stop's, by 12%. Parks move by more than a quarter, but their effect is below 1% and passes nowhere.

## 7. What follows for the height model

1. **Slope joins the one list of drivers,** and is read on coverage only, as borderline: Istanbul and São Paulo, the two hilliest cities, point the other way. It describes a site; a masterplan cannot change it, and gets no credit for it.
2. **Land lost is left out.**
3. **Near runways the tool shows a warning** and caps nothing. The places stay in the data. The height left above the ground is given only where it is at least 30 m; elsewhere the warning only says that the airport's limits must be checked (decided for task 5).
4. **With slope in the list, tram stops (floors) and water (coverage) no longer meet the rule.** They stay in the equation. A masterplan loses nothing: a tram already gets no credit, and water is not something a plan adds. Task 5 reports both as borderline.

## 8. Where this differs from the brief

- **The lowest tenth of a block does not keep buildings out** where they are tall. It does below about 12 floors.
- **The 4 km belong to runways of 1,200 m or more** (S). For shorter ones the standard uses 2 to 2.5 km.
- **The 15% rule comes from whole metropolitan areas,** within 50 km of the centre, and explains house prices and supply, not height ([Saiz 2010](https://scispace.com/papers/the-geographic-determinants-of-housing-supply-2ibn0eqwoo)) (F). It gives no reason to expect an effect of land lost within 2 km.
- **The older definition of land lost** is in `checks/causes.py`; `checks/right_variables.py` only uses it.

## 9. What two papers add, read in full

Read after the results. The figures on our cities are descriptions, not tests.

### Saiz 2010, on land and housing supply

[The paper](https://scispace.com/papers/the-geographic-determinants-of-housing-supply-2ibn0eqwoo) (F) measures how much land within 50 km of 269 American cities is lost to water, wetlands and slopes above 15%.

- **Steep land is mostly not built at all.** Around Los Angeles, areas that are mostly steep hold 48% of the land and under 4% of the people. Ours show the same:

| Slope | Places | Built | Built, average of ten hilly cities | Seoul | Coverage where built |
|---|---|---|---|---|---|
| Up to 2% | 147,779 | 83% | 84% | 72% | 24% |
| 2–5% | 46,284 | 83% | 84% | 64% | 24% |
| 5–10% | 16,757 | 69% | 70% | 42% | 22% |
| 10–15% | 3,816 | 43% | 52% | 19% | 17% |
| Above 15% | 2,428 | **14%** | **28%** | **4%** | 13% |

*Places are hexagons of about 10 ha with at least half their area free of water and parks. "Built" means more than 5% covered by buildings, as in the model.*

- **So our −9% is only part of the story.** The equation learns from built places. It says how much less ground is covered *if* a slope is built on, not how likely that is. A masterplan on steep land needs both.
- **Scarce land makes whole cities expensive.** It also makes their housing supply respond less to demand, above all in large cities. The paper says nothing about height. Our equation removes the average of each city, so it cannot see such an effect. The tool does not lose it: every city keeps its own level.
- **Our land lost is an undercount.** Saiz used cells of 90 m; ours are 270 m, because smaller ones let more buildings leak in. In the area around New York, the bare-earth survey finds 2.1% of the land steeper than 15% at 90 m and 0.5% at 270 m. We also leave out wetlands.
- **Rules follow geography.** Growing cities with little land, and cities with high prices, regulate more. So limits on building are partly a result, as we found in [New York](zoning_new_york.md).

### Krause & Seidel, on density within Norwegian cities

*Corrected on 23 December 2026. We first wrote that the finding on scarce land "should not carry weight", because we could only open the published article. The working paper is now read in full.*

- **The finding on scarce land is in the [working paper](https://www.ifo.de/DocDL/cesifo1_wp8660.pdf)** (version of February 2021, F), not in the [published article](https://doi.org/10.1016/j.jue.2024.103708) of 2024 (F). As far as we can tell the two are versions of one paper; the later one is about who lives in which kind of density. We do not know why the part was dropped.
- **Scarce land in a whole ring goes with taller buildings.** The study looks at 3,478 neighbourhoods in 13 Norwegian urban areas. Twice as much unsuitable land in a ring at the same distance from the centre goes with "a 8.7% increase in average building height", about 0.2 floors. Coverage rises too, but less surely (90% level).
- **Unsuitable land nearby goes with lower density,** through less coverage and fewer people per floor area. Its effect on height is not clear.
- **This fits our result.** Our "land lost" is the nearby kind, within 2 km, and it shows nothing on height. The kind that goes with height, the whole ring, is not in our equation and has not been tested.
- **On slope it partly differs.** There, *uneven* ground goes with less coverage and also with fewer floors, while the average slope is not clear on either. We only measure the average slope, and find less coverage and no fewer floors.

The published article adds:

- **It splits density as we do:** people per floor area × average floors × coverage. It also finds that floors and coverage behave differently, which supports explaining them apart.
- **Two differences.** In Norway, height falls steadily with distance to the centre and coverage does not; in our cities both fall. And there, 96% of the differences in height (by the Theil index) lie within cities. Here it is 60% for floors and 86% for coverage (variance of logs), because our cities range from Nairobi to Singapore. So **much of a city's height is its own level, which the drivers do not explain.**
- **It claims no causes:** its results "should not be interpreted as causal effects".

### What follows

1. The verdicts stay: slope on coverage only (borderline; Istanbul and São Paulo, the two hilliest cities, point the other way), land lost left out.
2. **Decided on 24 December 2026:** the site tool (task 9) takes land steeper than 15% out of a site's usable land by default, like water and parks. The user can change it; the equation stays as it is. Fewer than 2% of the built places in any city are that steep, so the data would hardly change.

## 10. What is still uncertain

- Slope is not an experiment. Steep places may differ in other ways, such as their age or who lives there.
- Runways come from OpenStreetMap; closed or military ones may be missing or wrongly mapped.
- In Singapore most heights near runways are counted floors times metres per floor.

## How to repeat it

From `pipeline/`: `CITYSET=rom python3 terrain_airports.py` for every city set (1–3 minutes each), then `python3 checks/height_terrain.py measure|survey|slope|lost|cities|airports|flagged_floors|flagged_coverage|papers`.

Contains data produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. Runways and water: Overture Maps Foundation, © OpenStreetMap contributors, ODbL.
