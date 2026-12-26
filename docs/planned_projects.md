# Finished projects in the spatial height model

**Task 7f of the height model, 26 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. The last round on the model. It adds one term to the [spatial height model](spatial_model.md) and changes neither the [height model](height_model.md), nor the live model, nor the map, nor any figure of the [masterplan tool](masterplan_tool.md).

*Sections 1 to 8 were written and committed before any area was looked up, before any project was chosen and before any height was measured.* **Results: [sections 11 to 19](#11-the-answer-in-short), added afterwards.**

**F** = we read the passage we use. **A** = we read the abstract only.

## 1. The question

In [task 7e](spatial_model.md) 34 finished projects stood at 2.1 times the middle that the equation gave. They had been listed because they are well known. Is the factor real, or did we list them because they are tall?

**So this time the projects are drawn by a rule, and no height plays a part.** Choosing cases by their outcome "biases conclusions"; when well-known studies were repeated with cases chosen without regard to it, the answers changed ([Geddes 1990](https://scispace.com/papers/how-the-cases-you-choose-affect-the-answers-you-get-25jh2azjnz), A). Then the equation gets a term for projects, and four tests say whether it can tell how tall a project will be.

**Nothing here is called a cause.** The term says how much taller finished projects stand than other places with the same drivers. It does not say what planning them did.

## 2. What a project is

| Part of the definition | How we check it |
|---|---|
| **It covers 10 to 400 ha** | The outline on the map |
| **It was planned as a whole** | A published source says that one developer, a consortium, a housing company or a public body laid out this area under one plan. A phase or a quarter of a larger plan counts. So does an area whose plots were built by different builders. A name on the map is not enough, and neither is a project inside the area |
| **At least 60% of the ground area of its buildings dates from 2000 or later** | Official building years, where they cover at least 80% of the ground area: the Dutch cities, New York City and Houston. Elsewhere published dates, together with satellite images (section 3). Without dates, or with dates that begin before 2000, the images must give a chance of at least 50% |
| **It is largely complete** | At least half of its hectares hold a building, and no source says that more than about a quarter is still to come |

**Rebuilt land counts:** old docks, rail yards, factories. We note for every project how much of it was already built over in 2000.

## 3. How the projects are drawn

1. **Rings.** The places of about 70 ha in every city are ranked by minutes to the largest main centre and split into three equal rings. An area belongs to the ring of its own minutes.
2. **All named areas.** Every polygon with a name and 10 to 400 ha among the land uses and districts of [Overture Maps](https://docs.overturemaps.org/guides/), with at least half of its land in the built hexagons of a study area: 15,760 areas in 24 cities.
3. **Random order** within each ring, with a fixed seed.
4. **Automatic checks**, in this order. The first one that fails is the reason noted.

| Check | Areas it takes out |
|---|---|
| The map gives another use than homes, offices or shops (an industrial estate, a campus, a hospital, a base, a park) | 2,429 |
| It overlaps one of the 34 projects of task 7e by more than 10% of the smaller of the two | 66 |
| Fewer than half of its hectares hold a building | 148 |
| Less than 60% dates from 2000 or later: by official years 716, by satellite images 4,662, no usable image 5 | 5,383 |
| It overlaps a project that was already kept by more than 10% | known only while drawing |

5. **Look-up.** What is left is looked up on the web in that order, with one or two searches by name, in English and in the local language, and the page itself where the extracts do not settle it. The first two that are projects are kept. Heights in a source are not noted, and no area is kept or dropped for them.
6. **Limits.** At most 10 areas are looked up per ring, so a ring can end with fewer than two projects. If that gives fewer than 80 projects in all, every ring goes on in the same order for a third, with up to five more look-ups, then a fourth, until there are 80.

**The satellite check.** Two signs, both worldwide: the share of today's built surface that was not there in 2000 ([GHSL](https://human-settlement.emergency.copernicus.eu/download.php), 2000 and 2020, 100 m), and how little the pattern inside the area in the Landsat mosaic of about 2000 looks like that of 2024 ([Global Forest Change 1.12](https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/download.html), 30 m). The second also sees land that was built over before and rebuilt. A logistic regression turns both into a chance, learned from 838 areas with official years and [the same everywhere](../pipeline/checks/new_land_screen.csv). Judged on city sets that the regression has not seen:

| Areas whose chance is at least | Built since 2000, on land unbuilt in 2000: found | Built since 2000, on land that was built over: found | Older areas taken out | Right |
|---|---|---|---|---|
| **2%** (needed for a look-up) | 74 of 74 | 34 of 40 | 536 of 724 | 36% |
| **50%** (needed without published dates) | 71 of 74 | 7 of 40 | 715 of 724 | 90% |

**So the images miss about one rebuilt area in seven** where there are no official years.

Everything is kept: [the log](../pipeline/checks/planned_projects_log.csv) names every area that was gone through and why it was rejected, [the list](../pipeline/checks/planned_projects.geojson) holds the projects with outline, dates and sources, and [planned_projects.py](../pipeline/checks/planned_projects.py) draws them again.

## 4. The equation

> ln h = level of the city + β·X + θ·WX + δ·Σ exp(−distance to each main centre ÷ κ) + **P·(π₀ + π₁·minutes + π₂·rail station)** + u, with u = λ·Wu + ε

**P** is 1 for a project and 0 elsewhere. *Minutes* and *rail station* are the drivers of the equation: ln of the minutes to the largest main centre, here divided by 20, and the station by its distance and the stations it reaches. So π₀ is what goes with a project 20 minutes from the centre without a station. **Everything else is as in [task 7e](spatial_model.md)**: drivers, neighbours, centres, estimation, weights and ranges.

**How a project enters**

- As **one place**, with the average floors of the buildings inside its outline (floor area ÷ ground area), its own drivers, and those of the 900 m around it as WX. Its distance to the centres is averaged over its hexagons of about 10 ha.
- **The sites it covers leave the fit:** every site of which it takes at least 10%, and always the one that holds most of it. The project takes their place among the neighbours.
- **Its own spread:** ε gets a third one, for projects.
- The sites covered by the 34 projects of task 7e leave the fit too. They count neither as projects nor as ordinary places.
- Its weight is that of any other place of its city. So a project counts more in a city with few places. Beside the result we show it with the same weight for every project.

**The prediction for a project** always comes from a fit without its city group (the four Dutch cities are one group). The level of the city comes from its ordinary places, never from the project's own height. The local component u is zero. The lowest and the top tenth come from the leftovers of the projects in the other city groups, by fits that have seen neither them nor the city in question.

This is close to what planners call reference class forecasting: basing a projection on the "actual performance in a reference class of comparable actions" ([Flyvbjerg 2008](https://scispace.com/papers/curbing-optimism-bias-and-strategic-misrepresentation-in-33zq82ge0o), A).

## 5. The four tests

On average floors. All projects count the same.

| Test | Passes if |
|---|---|
| **1. The middle** | 40 to 60% of the projects are lower than the middle |
| **2. The range** | 70 to 90% lie between the lowest and the top tenth |
| **3. The rings** | In each ring, observed ÷ middle is between 0.8 and 1.25 on average |
| **4. A simple rule** | The typical miss is lower than that of a simple rule: average floors of the 900 m around the project, times one factor |

- **Tests 1 and 2:** where the 95% range of chance is wider than these limits, that range counts. It is what 1,000 sets of heights drawn from the fitted equation give at the same projects.
- **Test 3:** the average is taken on the log scale, as in task 7e, so that twice as tall and half as tall cancel out. On this scale 0.8 and 1.25 mirror each other. The plain average is higher by nature; we show it beside.
- **Test 4:** the typical miss is the median of |expected ÷ observed − 1|. The factor is the average, on the log scale, of observed ÷ around for the projects in the other city groups.

**Shown beside, without a verdict:** the 34 known projects, predicted in the same way; half of today's u and all of it; the same weight for every project; the average of the city groups; projects on rebuilt land (less than 35% of today's built surface is new since 2000) and on new land; projects with at least half of their floor area recorded; projects without a site in our list of the [largest misses](baseline_misses.csv) of the height model.

## 6. Where the gap comes from

Only where building years and floor areas are official: New York City, Houston and the four Dutch cities. Average floors are here floor area ÷ ground area from the records ([PLUTO](https://data.cityofnewyork.us/resource/64uk-42ks) and the [building footprints](https://data.cityofnewyork.us/resource/5zhs-2jue) of New York, HCAD in Houston, BAG in the Netherlands). No pass mark.

1. **Are recent buildings taller?** Per ring: buildings since 2000 against all buildings on the same sites of about 70 ha, for sites with at least 10 buildings since 2000.
2. **Are projects taller than other recent buildings?** Per ring: every project of the list against the buildings since 2000 in the 900 m around it, or within 2 km where there are fewer than 10. The known projects beside.
3. **A figure to check.** We were told that in New York (PLUTO 26v3, sites with at least 10 new lots) buildings since 2010 have 1.8 times the average floors of all buildings within 6 km of the main centre, and 1.2 times beyond 16 km.

## 7. How it ends

| Result | What follows |
|---|---|
| All four tests pass | The equation may be used to explore projects, always with its range |
| Only test 4 fails | The simple rule gives the height. The equation only shows what a new station or centre would change |
| Test 1, 2 or 3 fails | Worldwide data cannot give the height of a project. We write that up and stop |

**Whatever comes out,** the page of the masterplan tool gets one sentence: it shows what is usual, and planned projects often stand well above it.

## 8. What was known before, and where this differs from the request

**Known before.** All results of task 7e, among them the factor of 2.1 for the 34 known projects and 14% for new neighbourhoods. The sites with the largest misses of the height model. **Not looked at:** the names of the areas in their random order, and the height of any of them.

**Where we had to settle something**

| Point | What we do |
|---|---|
| Use | The definition says nothing about it. We take areas for homes, offices and shops, and those for which the map gives no use, because the tool is made for such masterplans |
| Building years | They exist only for the Dutch cities, New York City and Houston. New Jersey has none, and those of Seoul come without coordinates. Elsewhere published dates and satellite images decide |
| Two per ring | At most 10 look-ups per ring. Without a limit, some rings would need hundreds: Tokyo alone has 3,430 areas left to look up |
| Named areas | Their number differs a lot: 48 in Prague, 88 in Rome, 89 in Dhaka, 4,712 in Tokyo. A project without a name on the map cannot be drawn |
| Who decides | One reader, from published sources, by the rule in section 2 |
| Other projects | Many remain among the ordinary places, because nobody has listed them all. So π₀ compares projects with a mix that holds some projects too |

## 9. The list

**101 projects in 24 cities:** 27 in the inner ring, 42 in the middle one and 32 in the outer one. Two per ring were enough, so no ring went on for a third. *Drawn and committed before any height was measured.*

| | Areas |
|---|---|
| Gone through, in random order | 2,129 |
| Taken out automatically | 1,746: another use 745, built before 2000 958, not largely complete 27, overlaps a project of task 7e 10 or one already kept 6 |
| Looked up | 383 |
| Kept | 101 |

Of the 282 areas rejected after a look-up, most were not planned as a whole according to any published source, or had no published date while the images pointed to before 2000. Each reason is in [the log](../pipeline/checks/planned_projects_log.csv).

**What the list looks like**

- **Six projects** in Amsterdam, Dubai, Houston, Kuala Lumpur, Rotterdam, Singapore and Sydney. **One** in Prague and Rome, **two** in Dhaka, Nairobi and Tokyo: few named areas there, or the 10 look-ups per ring ran out.
- **Land:** 41 stand on land that was mostly built over in 2000, 34 on land that was mostly unbuilt, 26 in between.
- **Size:** 10 to 271 ha, half of them below 22 ha.
- **Dates:** official building years for 25; published dates or satellite images for the other 76.
- Many are ordinary: gated estates, suburbs, shopping centres, a fish market. That is the point of drawing them.

The projects are named in the table at the end of this page.

## 10. Tried on made-up heights

*Written and committed before the height of any project was measured.*

We drew 20 sets of heights from the equation, for the real places and the 101 projects, with effects we had chosen ourselves. Every city group got its own effects (they differ by about half of their size), its own λ and its own spread. The floors around a project are those of the six ordinary places closest to it.

| Question | Answer |
|---|---|
| Does the estimate find the true effects? | Yes. The average of the 20 sets is within 1 point of the true value for a project, for the two terms beside it, and for every driver |
| Do the 95% ranges hold them? | In 85 to 100% of the sets, depending on the effect; for a project in 95% |
| How often does a right equation pass tests 1, 2 and 3? | **In all 20 sets**, all three of them |
| And test 4? | **In 2 of 20.** The middle misses by 34% on average, the simple rule by 29% |

**So even a right equation will most likely fail test 4.** A project shares part of its local component with its surroundings. The simple rule sees that, because it starts from the floors around. The equation sets it to zero, as the rule asks for a site that is transformed. With all of today's u the equation misses by 26%, and by less than the simple rule in 13 of the 20 sets.

The rules stay as they are. "Only test 4 fails" therefore does not mean that the equation is wrong. It means that for a height, the floors around are worth more than the equation without them.

**How the projects entered**

- 242 of the 23,191 places left the fit: 150 for the 101 projects, the others for the 34 known ones. 45 of the 46 places with a main centre remain (the other one is covered by CityCentre in Houston, a known project).
- Eight projects lie in sites that were never in the model, because fewer than five of their seven hexagons are built. They take no site away, and their neighbours are the places next to those sites.
- Steigereiland-Noord in Amsterdam has no such neighbour. It is predicted, but it is not in the fit, and its spread is the average of the other Dutch projects.

*Sections 11 to 19 were written after the heights were measured.*

## 11. The answer in short

**By the rule of section 7, worldwide data cannot give the height of a project. We write that up here and stop.** Two of the four tests fail, both by very little.

| Test | Asked for | Found | |
|---|---|---|---|
| **1. The middle** | 40 to 60% of the projects are lower than the middle (by chance 40.6 to 60.4%) | 39.6% (40 of 101) | **Fails**, by one project |
| **2. The range** | 70 to 90% lie between the lowest and the top tenth (by chance 72 to 88%) | 80% (81 of 101): 10 stand above, 10 below | **Passes** |
| **3. The rings** | Observed ÷ middle is between 0.8 and 1.25 in each ring | Inner 1.16, middle 1.18, outer **1.29** | **Fails**, in the outer ring |
| **4. A simple rule** | A lower typical miss than the floors of the 900 m around, times one factor | 19.8% against 29.7% | **Passes** |

**What this round has shown**

- **The factor of two came mostly from our own list.** Projects drawn without looking at height stand at 1.21 times the middle. The 34 well-known ones of task 7e stand at 1.86 times in the same equation.
- **Planned projects are still somewhat taller than other places.** They stand at 1.28 times what ordinary places with the same drivers have: 1.39 in the inner ring, 1.24 in the middle one, 1.23 in the outer one.
- **For a single project the equation says little.** The projects stand at 0.3 to 5.0 times the middle. 54 of 101 lie within 0.8 to 1.25 times, and 26 above 1.5 times.

## 12. How close it was

Section 5 asked for these versions beside the result. **Only the first line decides.**

| Version | Lower than the middle, % | In the range, % | Observed ÷ middle: inner, middle, outer ring | All rings | Typical miss, % | Simple rule, % | Tests that would fail |
|---|---|---|---|---|---|---|---|
| **All 101 (this decides)** | 39.6 | 80 | 1.16, 1.18, 1.29 | 1.21 | 19.8 | 29.7 | 1 and 3 |
| The same weight for every project in the fit | 40.6 | 80 | 1.17, 1.17, 1.249 | 1.20 | 20.1 | 29.7 | none |
| Half of today's u | 48.5 | 80 | 1.14, 1.10, 1.18 | 1.13 | 21.8 | 29.7 | none |
| All of today's u | 50.5 | 80 | 1.13, 1.02, 1.07 | 1.06 | 30.5 | 29.7 | 4 |
| Every city group counts the same (21) | 40.1 | 79 | 1.19, 1.26, 1.29 | 1.23 | 28.0 | 35.3 | 3 |
| On rebuilt land (41) | 34.1 | 76 | 1.26, 1.46, 1.23 | 1.30 | 26.5 | 26.3 | 1, 3 and 4 |
| On new land (34) | 41.2 | 88 | 1.13, 1.08, 1.27 | 1.16 | 19.0 | 30.2 | 3 |
| In between (26) | 46.2 | 77 | 0.97, 1.10, 1.54 | 1.13 | 15.9 | 32.0 | 3 |
| At least half of the floors recorded (51) | 31.4 | 75 | 1.247, 1.34, 1.45 | 1.34 | 26.4 | 33.8 | 1 and 3 |
| Without two known [large misses](baseline_misses.csv) (99) | 39.4 | 81 | 1.16, 1.19, 1.24 | 1.20 | 19.3 | 29.7 | 1 |
| The 34 known projects | 2.9 | 74 | 2.07, 1.56, 1.92 | 1.86 | 44.2 | 34.0 | 1, 3 and 4 |

- **Two of these versions would pass all four tests:** the same weight for every project, by a hair (41 of 101 projects, and 1.249 in the outer ring), and half of today's u. We do not switch to them. Section 5 gave them no verdict, and picking the version that passes is what fixed rules are there to prevent.
- **Is it chance?** Hardly for test 3. A right equation gives 1.29 or more in the outer ring in 0.8% of 20,000 sets of made-up heights. It puts 40 or fewer of the 101 projects below the middle in 2.3% of them. The limit of chance in test 1 is itself drawn at random: with 5 of 20 other seeds, test 1 would just pass. Test 3 fails with all of them, so the ending does not hang on test 1.
- **Test 4 has a weak side.** By the typical miss the equation wins here, while the simple rule won in 18 of the 20 made-up sets of section 10. But the equation is closer for 55 of the 101 projects only, and its worst misses are larger. If large misses count more (root mean square on the log scale), the simple rule is better: 0.42 against 0.52. The simple rule is 1.15 times the floors around (1.11 to 1.17 with one city group left out).
- **Corrected on 26 December 2026: which floors are recorded.** In Cairo and Nairobi most floors come from satellite heights (Google). We had counted them as recorded, but they are estimates. That changes the line on recorded floors above (it said 57 projects and 1.32), point 6 of section 15, and the last column of eight projects in section 14. No test uses it.

## 13. The coefficients

**Average floors, all 24 cities** (22,955 places, 100 of them projects, 21 city groups). In brackets the 95% range.

![The effects of the new terms, the drivers and a main centre, with their 95% ranges](images/planned_effects.png)

| Difference in average floors that goes with | This equation | Task 7e |
|---|---|---|
| **A project** 20 minutes from the main centre, without a station | **+4%** (−10 to +21) | – |
| **A project** 20 minutes from the main centre instead of 30, beyond what goes with it anywhere | **+15%** (−2 to +36) | – |
| **A project** with a rail station at 400 m that reaches 40 others, beyond what goes with it anywhere | **−8%** (−48 to +63) | – |
| The same 20 minutes instead of 30, for a project in all | **+29%** (+7 to +55) | – |
| The same station, for a project in all | **+19%** (−33 to +110) | – |
| 20 minutes to the largest main centre instead of 30 | **+12%** (+7 to +17) | +12% (+7 to +17) |
| Rail station at 400 m that reaches 40 others | **+29%** (+20 to +39) | +30% (+20 to +40) |
| Tram stop at 400 m | **+8%** (−12 to +34) | +8% (−13 to +33) |
| 50% more street junctions | **−2%** (−4 to 0) | −2% (−4 to 0) |
| Water at 400 m instead of 2 km | **+4%** (−1 to +10) | +5% (−1 to +10) |
| Park at 400 m instead of 2 km | **+9%** (+1 to +17) | +9% (+1 to +18) |
| Slope of 10% instead of 2% | **−1%** (−9 to +8) | −1% (−9 to +8) |
| A main centre, 0 km away | **+69%** (+4 to +173) | +66% (+8 to +155) |
| A main centre, 1 km away | **+18%** (+5 to +34) | +19% (+7 to +34) |
| A main centre, 2 km away | **+6%** (−3 to +14) | +6% (−1 to +15) |
| A main centre, 5 km away | **0%** (−1 to +1) | 0% (−1 to +1) |

| Other parameters | This equation | Task 7e |
|---|---|---|
| λ: how alike neighbours are beyond their drivers | 0.70 (0.64 to 0.75) | 0.70 (0.65 to 0.75) |
| κ: km over which the effect of a centre falls to 37% | 0.89 (0.37 to 2.14) | 0.96 (0.44 to 2.07) |
| Spread of ε in places with a main centre, over that of others | 2.11 (1.54 to 2.90) | 2.05 (1.50 to 2.81) |
| Spread of ε of projects, over that of others | 2.10 (1.53 to 2.89) | – |

- **The three terms for projects show no clear direction.** All their ranges include zero.
- **Stations at projects are the least certain.** Only 14 of the 101 projects have one that is as close and as well connected as the one in the table.
- **Nothing else has moved.** All drivers and main centres are within 3 points of task 7e.
- **Slope:** no direction to speak of. Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, point the other way on ground coverage and on tall floors. On average floors both have slightly lower buildings on slopes (−5% and −4%, each city on its own).

**None of this says what a new station or centre would do.** Stations and offices are also put where buildings are already tall. The credit for a new station in the masterplan tool stays at 0 to +12% on average floors.

## 14. The projects it misses

![Observed average floors of the 101 projects against the range of the equation, by ring](images/planned_projects.png)

**The 10 above the top tenth are mainly homes.** Seven are estates in Seoul and Istanbul, where the height model did not work before either ([task 7](height_validation.md)). Around 9 of the 10, the buildings are already taller than the middle.

| Project | City | Ring | ha | Observed | Expected: lowest tenth – **middle** – top tenth | Observed ÷ middle | 900 m around | Floors recorded, % |
|---|---|---|---|---|---|---|---|---|
| Wi City Blooming, block 3 | Seoul | 3 | 10 | **22.3** | 3.5 – **4.5** – 10.7 | 5.0 | 8.1 | 100 |
| Avrupa Konutları Atakent 3 | Istanbul | 3 | 18 | **16.9** | 2.8 – **3.6** – 7.5 | 4.7 | 6.0 | 99 |
| Kayaşehir 18. Bölge | Istanbul | 3 | 10 | **16.4** | 2.6 – **3.5** – 8.4 | 4.7 | 7.2 | 97 |
| Keunmaeul Daelim Hyundai | Seoul | 3 | 12 | **17.9** | 3.0 – **3.8** – 8.8 | 4.7 | 10.3 | 99 |
| Jamsil Trizium | Seoul | 2 | 15 | **27.0** | 5.3 – **6.7** – 14.4 | 4.0 | 8.9 | 97 |
| Lorian Boulevard | São Paulo | 2 | 26 | **7.3** | 1.6 – **2.0** – 4.3 | 3.6 | 2.1 | 6 |
| Wentworth Point | Sydney | 2 | 68 | **6.3** | 1.4 – **1.8** – 4.0 | 3.6 | 3.3 | 87 |
| District 13 | Dubai | 2 | 62 | **8.0** | 2.4 – **3.2** – 7.1 | 2.5 | 7.7 | 76 |
| Sinnae Udian, block 2 | Seoul | 2 | 11 | **16.5** | 5.2 – **6.6** – 14.6 | 2.5 | 8.6 | 98 |
| TEM Avrupa Konutları | Istanbul | 1 | 14 | **12.9** | 4.1 – **5.2** – 11.1 | 2.5 | 4.4 | 6 |

**The 10 below the lowest tenth** are seven housing areas of 1.0 to 3.4 floors on average, two shopping areas and a technology park.

| Project | City | Ring | ha | Observed | Expected: lowest tenth – **middle** – top tenth | Observed ÷ middle | 900 m around | Floors recorded, % |
|---|---|---|---|---|---|---|---|---|
| The Plaza at Harmon Meadows | New York | 1 | 36 | **2.7** | 2.8 – **3.5** – 8.9 | 0.8 | 2.5 | 95 |
| Thanapirom village | Bangkok | 1 | 11 | **2.3** | 2.3 – **2.9** – 7.0 | 0.8 | 2.8 | 0 |
| Yıldız Teknopark | Istanbul | 2 | 11 | **3.2** | 3.4 – **4.3** – 8.9 | 0.7 | 4.8 | 92 |
| Imbaba Airport housing project | Cairo | 1 | 22 | **3.4** | 3.5 – **4.6** – 11.0 | 0.7 | 2.8 | 0 |
| Metropole Zličín | Prague | 3 | 12 | **2.0** | 2.1 – **2.8** – 6.9 | 0.7 | 2.8 | 97 |
| Alam Sutera | Kuala Lumpur | 1 | 25 | **2.5** | 2.7 – **3.5** – 8.5 | 0.7 | 6.2 | 0 |
| Burgen | Rotterdam | 1 | 26 | **2.5** | 2.7 – **3.6** – 9.4 | 0.7 | 2.7 | 79 |
| The Springs 2 | Dubai | 2 | 21 | **2.4** | 3.1 – **4.0** – 8.7 | 0.6 | 2.6 | 0 |
| Plantage de Sniep Zuid | Amsterdam | 1 | 10 | **2.4** | 3.4 – **4.7** – 12.5 | 0.5 | 3.3 | 2 |
| Green Community Phase 3 | Dubai | 3 | 17 | **1.0** | 2.5 – **3.3** – 7.6 | 0.3 | 2.4 | 94 |

The lowest figure may be wrong: in Green Community Phase 3, the map gives one floor for 39 of 61 buildings, and we could not check it. With two floors each, it would still stand below its range.

<details><summary><strong>All 101 projects, by ring</strong></summary>

| Project | City | Ring | ha | Observed | Expected: lowest tenth – **middle** – top tenth | Observed ÷ middle | 900 m around | Floors recorded, % |
|---|---|---|---|---|---|---|---|---|
| TEM Avrupa Konutları | Istanbul | 1 | 14 | **12.9** | 4.1 – **5.2** – 11.1 | 2.5 | 4.4 | 6 |
| Desa Mentari | Kuala Lumpur | 1 | 19 | **8.0** | 2.9 – **3.7** – 9.0 | 2.2 | 4.2 | 87 |
| Royal Arsenal Riverside | London | 1 | 26 | **5.5** | 2.0 – **2.6** – 6.5 | 2.1 | 3.4 | 94 |
| Royal Wharf | London | 1 | 15 | **6.1** | 2.6 – **3.3** – 8.1 | 1.9 | 4.3 | 93 |
| Breakfast Point | Sydney | 1 | 53 | **3.1** | 1.4 – **1.8** – 4.2 | 1.7 | 1.9 | 16 |
| Al Khail Gate Residential | Dubai | 1 | 61 | **6.9** | 3.2 – **4.2** – 9.4 | 1.6 | 3.6 | 67 |
| Barangaroo | Sydney | 1 | 23 | **8.6** | 4.0 – **5.2** – 12.6 | 1.6 | 8.4 | 97 |
| XChange at Secaucus Junction | New York | 1 | 20 | **5.1** | 2.5 – **3.2** – 8.5 | 1.6 | 2.6 | 100 |
| Mapo Raemian Prugio | Seoul | 1 | 14 | **19.7** | 10.3 – **12.9** – 26.8 | 1.5 | 8.3 | 93 |
| Mall Plaza Norte | Santiago | 1 | 17 | **3.6** | 1.9 – **2.4** – 5.8 | 1.5 | 1.7 | 0 |
| Fascinatio | Rotterdam | 1 | 22 | **5.5** | 2.9 – **3.9** – 10.5 | 1.4 | 2.9 | 28 |
| Hoornwijck | The Hague | 1 | 12 | **5.0** | 2.7 – **3.6** – 9.7 | 1.4 | 2.5 | 94 |
| Downtown Dubai | Dubai | 1 | 266 | **9.2** | 6.3 – **8.2** – 18.0 | 1.1 | 10.0 | 67 |
| Ypenburgse Poort | The Hague | 1 | 18 | **3.1** | 2.1 – **2.9** – 7.5 | 1.1 | 2.5 | 71 |
| Central Subzone | Singapore | 1 | 107 | **15.3** | 11.2 – **15.5** – 34.9 | 1.0 | 8.8 | 95 |
| Homes for doctors and nurses, King Saud University | Riyadh | 1 | 14 | **4.4** | 3.6 – **4.6** – 11.1 | 1.0 | 3.7 | 0 |
| Mall Paseo Quilín | Santiago | 1 | 14 | **2.4** | 2.0 – **2.6** – 6.3 | 1.0 | 1.6 | 0 |
| Somerset Green | Houston | 1 | 19 | **2.0** | 1.7 – **2.1** – 5.3 | 0.9 | 2.0 | 33 |
| Gulfgate Center | Houston | 1 | 19 | **2.1** | 1.8 – **2.3** – 5.7 | 0.9 | 1.6 | 100 |
| Vivaldi | Amsterdam | 1 | 29 | **7.7** | 6.7 – **8.9** – 22.8 | 0.9 | 5.6 | 53 |
| Biopolis | Singapore | 1 | 13 | **6.7** | 5.7 – **7.7** – 16.4 | 0.9 | 8.0 | 98 |
| The Plaza at Harmon Meadows | New York | 1 | 36 | **2.7** | 2.8 – **3.5** – 8.9 | 0.8 | 2.5 | 95 |
| Thanapirom village | Bangkok | 1 | 11 | **2.3** | 2.3 – **2.9** – 7.0 | 0.8 | 2.8 | 0 |
| Imbaba Airport housing project | Cairo | 1 | 22 | **3.4** | 3.5 – **4.6** – 11.0 | 0.7 | 2.8 | 0 |
| Alam Sutera | Kuala Lumpur | 1 | 25 | **2.5** | 2.7 – **3.5** – 8.5 | 0.7 | 6.2 | 0 |
| Burgen | Rotterdam | 1 | 26 | **2.5** | 2.7 – **3.6** – 9.4 | 0.7 | 2.7 | 79 |
| Plantage de Sniep Zuid | Amsterdam | 1 | 10 | **2.4** | 3.4 – **4.7** – 12.5 | 0.5 | 3.3 | 2 |
| Jamsil Trizium | Seoul | 2 | 15 | **27.0** | 5.3 – **6.7** – 14.4 | 4.0 | 8.9 | 97 |
| Lorian Boulevard | São Paulo | 2 | 26 | **7.3** | 1.6 – **2.0** – 4.3 | 3.6 | 2.1 | 6 |
| Wentworth Point | Sydney | 2 | 68 | **6.3** | 1.4 – **1.8** – 4.0 | 3.6 | 3.3 | 87 |
| District 13 | Dubai | 2 | 62 | **8.0** | 2.4 – **3.2** – 7.1 | 2.5 | 7.7 | 76 |
| Sinnae Udian, block 2 | Seoul | 2 | 11 | **16.5** | 5.2 – **6.6** – 14.6 | 2.5 | 8.6 | 98 |
| Shin-Kawasaki | Tokyo | 2 | 17 | **6.8** | 2.5 – **3.2** – 7.5 | 2.2 | 3.2 | 13 |
| Rupayan City | Dhaka | 2 | 12 | **5.0** | 1.9 – **2.5** – 5.9 | 2.0 | 3.3 | 0 |
| Zone H, Hadayek El Ahram | Cairo | 2 | 45 | **4.2** | 1.9 – **2.6** – 7.2 | 1.6 | 4.1 | 0 |
| Avalon at Wesmont Station | New York | 2 | 27 | **3.6** | 1.8 – **2.3** – 5.6 | 1.6 | 1.8 | 66 |
| Sector 9, Uttara Model Town | Dhaka | 2 | 36 | **4.2** | 2.1 – **2.7** – 6.2 | 1.5 | 4.1 | 1 |
| Millbrook Park | London | 2 | 16 | **3.5** | 1.8 – **2.4** – 6.2 | 1.4 | 2.1 | 61 |
| Steigereiland-Noord | Amsterdam | 2 | 27 | **5.1** | 2.8 – **3.9** – 10.8 | 1.3 | 4.2 | 90 |
| Greenspan Housing Estate | Nairobi | 2 | 16 | **2.1** | 1.3 – **1.7** – 4.1 | 1.2 | 1.8 | 77 |
| Molenbuurt | The Hague | 2 | 14 | **2.8** | 1.7 – **2.3** – 5.9 | 1.2 | 3.4 | 74 |
| Waterway East | Singapore | 2 | 149 | **8.4** | 4.8 – **7.1** – 18.2 | 1.2 | 8.1 | 91 |
| Fifth phase, Duweiqa housing | Cairo | 2 | 23 | **3.6** | 2.3 – **3.0** – 7.4 | 1.2 | 2.5 | 5 |
| Oostpoort | Amsterdam | 2 | 10 | **4.9** | 3.2 – **4.2** – 10.9 | 1.2 | 4.4 | 33 |
| Terminal Pesquero Metropolitano | Santiago | 2 | 39 | **2.0** | 1.4 – **1.8** – 4.4 | 1.1 | 1.8 | 0 |
| Anchorvale | Singapore | 2 | 202 | **7.7** | 5.1 – **7.1** – 15.5 | 1.1 | 9.2 | 65 |
| Nelsons Grove | Sydney | 2 | 14 | **1.5** | 1.1 – **1.4** – 3.3 | 1.1 | 1.8 | 84 |
| Terwijde. De Wetering | Utrecht | 2 | 271 | **3.1** | 2.2 – **3.0** – 7.7 | 1.0 | 3.1 | 31 |
| Nasra Garden Estate | Nairobi | 2 | 45 | **1.7** | 1.3 – **1.7** – 4.0 | 1.0 | 1.7 | 4 |
| Yeşil Vadi Konutları | Istanbul | 2 | 19 | **4.5** | 3.6 – **4.6** – 9.7 | 1.0 | 4.7 | 0 |
| Al Nakhla residential resort | Riyadh | 2 | 32 | **2.9** | 2.3 – **3.0** – 7.1 | 1.0 | 3.4 | 0 |
| Harnaschpolder | The Hague | 2 | 49 | **2.2** | 1.8 – **2.4** – 6.5 | 0.9 | 2.6 | 90 |
| Glenrose East | Manila | 2 | 17 | **1.7** | 1.4 – **1.8** – 4.2 | 0.9 | 1.9 | 3 |
| Perfect Place | Bangkok | 2 | 93 | **2.4** | 2.0 – **2.5** – 6.3 | 0.9 | 2.7 | 0 |
| Serena | Kuala Lumpur | 2 | 12 | **2.8** | 2.3 – **3.0** – 7.5 | 0.9 | 3.3 | 0 |
| Villa Nakarin On Nut-Wongwaen | Bangkok | 2 | 12 | **2.7** | 2.3 – **2.9** – 7.1 | 0.9 | 2.7 | 0 |
| Victoria Place Subdivision | Manila | 2 | 13 | **2.1** | 1.8 – **2.3** – 5.4 | 0.9 | 2.5 | 0 |
| Bayou Estates | Houston | 2 | 31 | **1.5** | 1.3 – **1.7** – 4.4 | 0.9 | 1.3 | 98 |
| Cambridge Heights At Nutley | New York | 2 | 23 | **2.2** | 2.1 – **2.6** – 6.4 | 0.9 | 1.9 | 100 |
| Sierra Vista | Houston | 2 | 12 | **1.4** | 1.3 – **1.7** – 4.2 | 0.8 | 1.7 | 100 |
| PUJ 1 | Kuala Lumpur | 2 | 16 | **2.2** | 2.0 – **2.6** – 7.3 | 0.8 | 2.9 | 0 |
| Parkwijk, Langerak | Utrecht | 2 | 170 | **2.4** | 2.2 – **2.9** – 8.0 | 0.8 | 2.7 | 29 |
| Jardín de la Foresta | Santiago | 2 | 10 | **1.4** | 1.4 – **1.8** – 4.4 | 0.8 | 1.5 | 0 |
| SABIC headquarters | Riyadh | 2 | 29 | **2.7** | 2.7 – **3.5** – 8.2 | 0.8 | 3.3 | 0 |
| Roma Est | Rome | 2 | 14 | **2.5** | 2.5 – **3.3** – 8.2 | 0.8 | 3.5 | 51 |
| Bolwerk | Rotterdam | 2 | 13 | **2.1** | 2.0 – **2.9** – 9.3 | 0.7 | 2.3 | 23 |
| Gouden Griffel | Rotterdam | 2 | 23 | **2.0** | 2.0 – **2.8** – 8.2 | 0.7 | 2.2 | 11 |
| Yıldız Teknopark | Istanbul | 2 | 11 | **3.2** | 3.4 – **4.3** – 8.9 | 0.7 | 4.8 | 92 |
| The Springs 2 | Dubai | 2 | 21 | **2.4** | 3.1 – **4.0** – 8.7 | 0.6 | 2.6 | 0 |
| Wi City Blooming, block 3 | Seoul | 3 | 10 | **22.3** | 3.5 – **4.5** – 10.7 | 5.0 | 8.1 | 100 |
| Avrupa Konutları Atakent 3 | Istanbul | 3 | 18 | **16.9** | 2.8 – **3.6** – 7.5 | 4.7 | 6.0 | 99 |
| Kayaşehir 18. Bölge | Istanbul | 3 | 10 | **16.4** | 2.6 – **3.5** – 8.4 | 4.7 | 7.2 | 97 |
| Keunmaeul Daelim Hyundai | Seoul | 3 | 12 | **17.9** | 3.0 – **3.8** – 8.8 | 4.7 | 10.3 | 99 |
| Al Furjan | Dubai | 3 | 270 | **5.0** | 2.3 – **3.1** – 7.6 | 1.6 | 4.9 | 61 |
| Anglicare The Ponds Village | Sydney | 3 | 13 | **1.8** | 0.9 – **1.2** – 2.5 | 1.6 | 1.5 | 40 |
| Aeon LakeTown mori | Tokyo | 3 | 18 | **3.8** | 2.0 – **2.6** – 6.1 | 1.5 | 2.4 | 0 |
| Santa Barbara 2 | Manila | 3 | 11 | **2.0** | 1.1 – **1.5** – 3.6 | 1.4 | 1.6 | 0 |
| St. George's Park | London | 3 | 10 | **2.5** | 1.4 – **1.8** – 4.4 | 1.4 | 1.9 | 97 |
| Silver Oak Trails | Houston | 3 | 43 | **1.7** | 1.0 – **1.3** – 3.6 | 1.2 | 1.9 | 100 |
| Waterside Estate | Sydney | 3 | 25 | **1.3** | 0.8 – **1.0** – 2.5 | 1.2 | 1.9 | 92 |
| Zone A, South of the Academy, New Cairo | Cairo | 3 | 62 | **3.0** | 1.9 – **2.5** – 6.0 | 1.2 | 3.5 | 1 |
| Wisetsuk Nakhon, project 19, phase 1 | Bangkok | 3 | 33 | **2.6** | 1.7 – **2.2** – 5.4 | 1.2 | 2.6 | 0 |
| Northshore | Singapore | 3 | 56 | **7.9** | 4.6 – **6.8** – 17.7 | 1.2 | 6.3 | 91 |
| Villa Solaia | São Paulo | 3 | 34 | **1.9** | 1.3 – **1.6** – 3.6 | 1.2 | 2.2 | 1 |
| Laddarom Elegance Ratchaphruek-Rattanathibet | Bangkok | 3 | 13 | **2.5** | 1.7 – **2.2** – 5.3 | 1.2 | 2.5 | 0 |
| Schiphol-Rijk | Amsterdam | 3 | 125 | **3.3** | 2.3 – **3.1** – 8.2 | 1.1 | 2.8 | 60 |
| Gateway Center | New York | 3 | 35 | **2.5** | 1.8 – **2.3** – 5.8 | 1.1 | 3.7 | 100 |
| Keijzershof | Rotterdam | 3 | 68 | **2.7** | 1.8 – **2.5** – 8.1 | 1.1 | 1.8 | 33 |
| De Bongerd | Amsterdam | 3 | 22 | **3.2** | 2.2 – **3.0** – 8.6 | 1.1 | 3.5 | 89 |
| Veldhuizen | Utrecht | 3 | 142 | **2.5** | 1.7 – **2.3** – 6.2 | 1.1 | 2.2 | 64 |
| Al Reem compound | Riyadh | 3 | 16 | **2.7** | 2.0 – **2.6** – 6.3 | 1.1 | 3.0 | 0 |
| El Diyar compound | Cairo | 3 | 128 | **2.2** | 1.6 – **2.1** – 5.5 | 1.0 | 3.3 | 0 |
| Residencial Tamboré 6 Villagio | São Paulo | 3 | 14 | **1.6** | 1.1 – **1.5** – 3.7 | 1.0 | 2.4 | 0 |
| Tuindershof | Rotterdam | 3 | 24 | **2.4** | 1.7 – **2.4** – 7.8 | 1.0 | 1.6 | 14 |
| Ackerswoude | The Hague | 3 | 40 | **2.2** | 1.6 – **2.2** – 6.8 | 1.0 | 1.9 | 7 |
| Aman Perdana | Kuala Lumpur | 3 | 126 | **2.0** | 1.6 – **2.1** – 5.4 | 1.0 | 2.6 | 16 |
| Punggol Town Centre | Singapore | 3 | 126 | **7.1** | 5.1 – **7.3** – 18.3 | 1.0 | 8.5 | 81 |
| Forestwood | Houston | 3 | 70 | **1.5** | 1.2 – **1.6** – 4.3 | 0.9 | 1.4 | 96 |
| Indah 12 | Kuala Lumpur | 3 | 18 | **2.1** | 1.9 – **2.5** – 6.0 | 0.9 | 2.7 | 0 |
| Metropole Zličín | Prague | 3 | 12 | **2.0** | 2.1 – **2.8** – 6.9 | 0.7 | 2.8 | 97 |
| Green Community Phase 3 | Dubai | 3 | 17 | **1.0** | 2.5 – **3.3** – 7.6 | 0.3 | 2.4 | 94 |

</details>

Everything in figures, with the 34 known projects: [project_results.csv](../pipeline/checks/project_results.csv).

## 15. Where the gap comes from

**1. Mostly from our own list in task 7e:** 1.86 for the well-known projects, 1.21 for those drawn by the rule.

**2. From the surroundings.** Projects stand where the buildings around are already taller than their drivers say, by 14% on average. With all of today's u, 1.21 becomes 1.06.

**3. From being recent.** Buildings since 2000 against all buildings on the same sites, in official records:

| | Inner ring | Middle ring | Outer ring | Against older buildings on the same sites, by ring |
|---|---|---|---|---|
| New York City | **1.32** (308 sites) | **1.25** (217 sites) | **1.19** (133 sites) | 1.41, 1.29, 1.22 |
| Houston | **1.20** (380 sites) | **1.19** (326 sites) | **1.10** (283 sites) | 1.35, 1.29, 1.17 |
| Four Dutch cities | **1.13** (332 sites) | **1.03** (329 sites) | **1.04** (286 sites) | 1.20, 1.09, 1.04 |

Recent buildings are taller in every ring, most of all near the centre.

**4. Not visibly from being planned as a whole, where we can look.** 27 of the drawn projects lie in these cities. They stand at **1.02 times** the other buildings since 2000 around them (95% range 0.88 to 1.19), and 13 of the 27 are taller. The 6 known ones there stand at 0.87 times. **But these 27 projects have no gap in the equation either** (0.98 times the middle). The gap sits in the other 74 (1.31 times), where no official years exist. So the records cannot explain it.

**5. More on rebuilt land.** 1.30 times the middle, against 1.16 on new land.

**6. Estimated heights may hide a part of it.** Where at least half of the floor area is recorded, the projects stand at 1.34 times the middle (51 projects), elsewhere at 1.09 times (50). Without Seoul and Istanbul it is 1.16 against 1.07.

**The figure we were given for New York: 1.8 near the centre, 1.2 far from it**

| Buildings since 2010 ÷ all buildings on the same sites | We were told | Floor area ÷ measured outlines, as in the equation | The same in a separate check | With the recorded number of floors of each plot |
|---|---|---|---|---|
| Within 6 km | 1.8 | **1.43** (61 sites) | 1.45 | 1.79 (61 sites) |
| 6 to 16 km | – | **1.44** (249) | 1.45 | 1.50 (243) |
| Beyond 16 km | 1.2 | **1.29** (178) | 1.24 | 1.18 (177) |

**The 1.8 used the recorded number of floors of each plot, which leaves out podiums.** New York records [the floors of the tallest building on the plot](https://data.cityofnewyork.us/resource/64uk-42ks). With that number we get 1.8 and 1.2 as well. It overstates new plots near the centre most. Spread over that many floors, their floor area would need only 70% of the ground that the buildings really cover, against 91% for older plots. For new plots with more than 20 floors it is 49%, for those with up to 6 floors 96%. Far from the centre it is the other way round (92% for new plots, 82% for older ones), so 1.29 becomes 1.18.

With floor area ÷ [measured outlines](https://data.cityofnewyork.us/resource/5zhs-2jue), two separate calculations agree. Recent buildings stand out by about 44% within 16 km of the centre, and by 24 to 29% beyond.

*Corrected on 26 December 2026. This section first said that the figure comes close if every plot counts the same, whatever its size. That was not the reason.*

**The heights of the projects are uncertain themselves.** Our average floors are 1.24 times the official floor area ÷ ground area in the Dutch cities, whose records count usable floor area only, and 1.57 times in Houston.

## 16. The site in Cairo again

The place of [task 7e](spatial_model.md#16-one-site-before-and-after), now as a finished project that covers the whole hexagon, by the fit without Cairo. It has 3.4 floors today. **After tests 1 and 3, these figures must not be used to plan anything.**

![The site as it is, with a station, with a centre and with both, beside task 7e](images/planned_example.png)

**Average floors:** lowest tenth – **middle** – top tenth.

| | As a project (u = 0) | With half of today's u | With all of today's u | Task 7e, as a new place (u = 0) |
|---|---|---|---|---|
| As it is | 2.1 – **2.7** – 6.5 | 2.1 – **2.9** – 6.5 | 1.7 – **3.0** – 8.3 | 1.8 – **2.5** – 3.5 |
| With a new station | 2.3 – **3.0** – 7.2 | 2.4 – **3.2** – 7.3 | 1.9 – **3.4** – 9.2 | 2.3 – **3.0** – 4.3 |
| With a new centre | 2.9 – **3.8** – 9.0 | 3.0 – **4.0** – 9.1 | 2.3 – **4.2** – 11.5 | 2.3 – **4.1** – 8.1 |
| With both | 3.3 – **4.3** – 10.1 | 3.3 – **4.5** – 10.2 | 2.6 – **4.7** – 12.9 | 2.9 – **5.0** – 9.9 |

**Change around the site**

| | New station | New centre | Both |
|---|---|---|---|
| Next to it | +10% | +18% | +30% |
| 1.2 to 2 km | +3% | +7% | +10% |
| 2 to 3 km | +1% | +3% | +4% |
| 3 to 5 km | 0% | +1% | +1% |

- **In the middle,** a new station goes with +12% (+22% in task 7e), a new centre with +40% (+66%) and both with +56% (+103%). In this equation a station counts for less at a project (−8%), but that figure is very uncertain. A centre counts for less mostly because distances are now averaged over the project instead of taken from its middle.
- **The range reaches much higher,** because it is taken from real projects.
- The simple rule would give 3.9 floors.

## 17. What this means

1. **No height for a masterplan from this equation,** neither its middle nor its range.
2. **The masterplan tool keeps its figures.** Its page now says: "This page shows what is usual, and planned projects often stand well above it."
3. **There is no single factor to multiply by.** The drawn projects stand at 1.15 times the floors around them on average, but one in ten at less than 0.74 times and one in ten at more than 2.00 times. Since 26 December 2026 the page of the masterplan tool shows this whole spread, by ring, [as a record of what was built](masterplan_tool.md#12-the-benchmark-what-finished-projects-reached) and not as a forecast.
4. **What is missing is probably local, above all what the rules allow.** For buildings since 2010 in New York, a 10% higher floor-area limit goes with 9% more floor area, whatever stood there before ([our test](zoning_new_york.md)). We know of no worldwide source of such limits. Copying the next blocks beat the height model, and boosted trees did no better than the regression ([baseline](baseline.md)): information is missing, not a better formula.
5. **This was the last round on the model.** We try no other version.

## 18. Looked at afterwards

In no rule, and no way round the verdict: we chose these figures after seeing the result.

- **The failure sits mostly in two cities.** The 10 projects in Seoul and Istanbul stand at 2.60 times the middle, the other 91 at 1.11 times (rings 1.11, 1.14, 1.07; 42% are lower than the middle). Counted without these two cities, all four tests would pass.
- **Size.** The 13 projects of 70 ha or more stand at 1.06 times the middle, the smaller ones at 1.23 times.

## 19. How it was checked, and how to repeat it

- **A second program** with its own code (dense matrices, another way to the optimum) gives the same coefficients, the same four results, and every project's expected floors and range to within 0.05%. It also gives the same example.
- **The 34 known projects,** measured again with the new code, have exactly the heights of task 7e.
- **The comparison of recent and all buildings** was repeated with a plain loop over the sites, with the same figures. With all sites of New York City instead of those in our study area, the figures since 2010 are 1.44, 1.43 and 1.25.
- **The masterplan tool:** the figures of both public test sites are unchanged, and the sentence is the only difference on their pages.

**Limits.** One point in time, with today's stations, streets and centres, also for projects that brought their own. One reader decided what a project is, from published extracts; many pages could not be opened. Outside the six cities with official years, dates or satellite images decide, and the images miss about one rebuilt area in seven. Other projects remain among the ordinary places. Areas without a name on the map cannot be drawn.

**How the list was drawn** is described at the top of [planned_projects.py](../pipeline/checks/planned_projects.py). The rest:

```
cd pipeline
python3 checks/project_model.py made_up                         section 10
python3 checks/project_model.py heights fit tests example       sections 11 to 14 and 16 (a few minutes)
python3 checks/project_gap.py records sites projects pluto      section 15
python3 checks/project_page.py                                  the page and the pictures
```

## The 101 projects

Ring 1 is the third of the city closest to its largest main centre. Outlines, sources and names on the map are in [planned_projects.geojson](../pipeline/checks/planned_projects.geojson). "Images" is the chance by satellite that the area was built since 2000.

| City | Ring | Project | ha | Planned by | Built |
|---|---|---|---|---|---|
| Amsterdam | 1 | Plantage de Sniep Zuid | 10 | Municipality of Diemen: council decision of 2001 on the redevelopment, of 2006 on building the new district, zoning plan of 2011 | since 2006 |
| Amsterdam | 1 | Vivaldi | 29 | City of Amsterdam, a quarter of Zuidas with its own zoning plan (2016) | since 2006, a few plots still open |
| Amsterdam | 2 | Oostpoort | 10 | City of Amsterdam with OCP (Bouwfonds, Ymere, Stadgenoot): urban plan of 2004 for the former gasworks | 90% since 2000, by official years |
| Amsterdam | 2 | Steigereiland-Noord | 27 | City of Amsterdam, as part of the first phase of IJburg | since 2000, first phase of IJburg; one plot still open |
| Amsterdam | 3 | De Bongerd | 22 | City of Amsterdam (district Noord) with De Bongerd Development Consortium | 98% since 2000, by official years; last part of about 110 homes to come |
| Amsterdam | 3 | Schiphol-Rijk | 125 | Schiphol Area Development Company (city, municipality, province and airport), from the 1990s | 61% since 2000, by official years |
| Bangkok | 1 | Thanapirom village | 11 | one housing project (developer not named in the sources) | completed in 2009 |
| Bangkok | 2 | Villa Nakarin On Nut-Wongwaen | 12 | one housing estate; developer not named in the source | completed in 2012 |
| Bangkok | 2 | Perfect Place | 93 | Property Perfect (developer) | last phase completed in 2018; images: unbuilt in 2000 |
| Bangkok | 3 | Laddarom Elegance Ratchaphruek-Rattanathibet | 13 | Quality Houses (developer) | no date published; images: unbuilt in 2000 |
| Bangkok | 3 | Wisetsuk Nakhon, project 19, phase 1 | 33 | Wisatesuk (developer) | completed in 2012 |
| Cairo | 1 | Imbaba Airport housing project | 22 | Egyptian Ministry of Housing (Central Agency for Reconstruction), on the land of the former Imbaba airport | first works finished in 2017, homes on sale since 2020 |
| Cairo | 2 | Fifth phase, Duweiqa housing | 23 | state housing project in Duweiqa (Suzanne Mubarak housing); that this is its fifth phase comes from the map only | all homes of the project assigned by 2010; images: 88% |
| Cairo | 2 | Zone H, Hadayek El Ahram | 45 | one of 16 lettered zones laid out by a housing association (Hadayek El Ahram); sources differ on its name | no date published; images: 99% |
| Cairo | 3 | El Diyar compound | 128 | one gated compound with its own master plan (Diyar El Mokhabarat); developer not named in the source | no date published; images: unbuilt in 2000 |
| Cairo | 3 | Zone A, South of the Academy, New Cairo | 62 | New Urban Communities Authority, as a quarter of the new town New Cairo (South of the Academy, zone A); plots built one by one | no date published; New Cairo was founded in 2000; images: unbuilt in 2000 |
| The Hague | 1 | Hoornwijck | 12 | Municipality of Rijswijk, turned into a business park from 1997 | 91% since 2000, by official years |
| The Hague | 1 | Ypenburgse Poort | 18 | City of Delft (laid out the business park and sold the plots; name fixed in 1996) | 83% since 2000, by official years; last plots sold after 2000 |
| The Hague | 2 | Harnaschpolder | 49 | Municipality of Delft, with Midden-Delfland and developers: plan of 2005 for about 1,300 homes | 87% since 2000, by official years |
| The Hague | 2 | Molenbuurt | 14 | Municipality of Delft: plan for Voordijkshoorn, part 2 of Harnaschpolder | 2006-2007 |
| The Hague | 3 | Ackerswoude | 40 | Municipality of Pijnacker-Nootdorp, on former greenhouse land | nearly all homes delivered by 2022 |
| Dhaka | 2 | Rupayan City | 12 | Rupayan Housing Estate (developer) | since 2014, handed over from 2022 |
| Dhaka | 2 | Sector 9, Uttara Model Town | 36 | Dhaka Improvement Trust, now RAJUK: sector 9 of Uttara Model Town, plots built one by one | plots laid out by about 1990, buildings later; images: 65% |
| Dubai | 1 | Al Khail Gate Residential | 61 | Dubai Properties Group (developer) | no year published; phase 2 being handed over when reported; images: 98% |
| Dubai | 1 | Downtown Dubai | 266 | Emaar Properties (developer) | since 2004, most of it handed over from 2009 |
| Dubai | 2 | District 13 | 62 | Nakheel (master developer), a district of Jumeirah Village Circle; plots built by several builders | no date published for the district; first homes in Jumeirah Village Circle delivered from about 2010; images: 97% |
| Dubai | 2 | The Springs 2 | 21 | Emaar (developer), part of The Springs | launched in 1999, completed in the early to mid 2000s; images: 96% |
| Dubai | 3 | Green Community Phase 3 | 17 | Properties Investment (Dubai Investments and Union Properties) | since 2015; first stage lived in since 2017, last one due by the end of 2017 |
| Dubai | 3 | Al Furjan | 270 | Nakheel (developer) | since 2009; first phase finished in 2013, last homes due in 2024 |
| Houston | 1 | Gulfgate Center | 19 | Wulfe & Co. (developer) with the City of Houston, in place of a mall of 1956 | rebuilt from 2001, first part opened in 2002 |
| Houston | 1 | Somerset Green | 19 | Hines (developer), 46 acres of former industrial land | since 2013; 100% since 2000, by official years |
| Houston | 2 | Bayou Estates | 31 | one subdivision (developer not named in the source) | median year 2003; 65% since 2000, by official years |
| Houston | 2 | Sierra Vista | 12 | one subdivision; developer not named in the source | median year 2005; 100% since 2000, by official years |
| Houston | 3 | Forestwood | 70 | one subdivision; latest part by Lennar | median year 2005; 69% since 2000, by official years |
| Houston | 3 | Silver Oak Trails | 43 | one subdivision; developer not named in the source | 2003 to about 2007; 100% since 2000, by official years |
| Istanbul | 1 | TEM Avrupa Konutları | 14 | Emlak Konut (public housing investor) with Artaş, Öztaş and Doğu | since the end of 2007 |
| Istanbul | 2 | Yeşil Vadi Konutları | 19 | KİPTAŞ (housing company of the metropolitan municipality) | the mosque at its centre dates from 2010; images: unbuilt in 2000 |
| Istanbul | 2 | Yıldız Teknopark | 11 | Yıldız Technical University and its technology park company | in Davutpaşa since 2009, last building 2017 |
| Istanbul | 3 | Avrupa Konutları Atakent 3 | 18 | Artaş (developer) with Emlak Konut | delivered in 2012 |
| Istanbul | 3 | Kayaşehir 18. Bölge | 10 | TOKİ (national housing administration) | on sale in 2015, delivered in the three years after |
| Kuala Lumpur | 1 | Alam Sutera | 25 | I&P Group, now part of SP Setia (developer) | launched in 2005; images: 99% |
| Kuala Lumpur | 1 | Desa Mentari | 19 | Mentari Housing Development (developer), on state land, to rehouse squatters | about 2003, start not published |
| Kuala Lumpur | 2 | PUJ 1 | 16 | launched by one developer and finished by another (IJM Corporation) | launched in 2001, completed in 2006 |
| Kuala Lumpur | 2 | Serena | 12 | IOI Properties (developer), a quarter of the township Bandar Puteri Puchong | no date published; images: 97% |
| Kuala Lumpur | 3 | Aman Perdana | 126 | Mah Sing Group (developer), 314 acres | since 2004; images: unbuilt in 2000 |
| Kuala Lumpur | 3 | Indah 12 | 18 | SP Setia (developer), a quarter of Setia Alam | no date published; images: 99% |
| London | 1 | Royal Arsenal Riverside | 26 | Berkeley Group (developer) with the borough of Greenwich, on the former Royal Arsenal; masterplan by Allies and Morrison | since 2000; about 4,000 of more than 5,000 homes built, and 23 listed buildings kept |
| London | 1 | Royal Wharf | 15 | Ballymore and Oxley (developers) | first homes in 2017, finished in 2020 |
| London | 2 | Millbrook Park | 16 | London Borough of Barnet and the landowners (Inglis Consortium): one outline permission for the former barracks | since about 2012, last works due in 2026 |
| London | 3 | St. George's Park | 10 | Bellway (developer), on the site of the former St George's Hospital | first residents in 2021, one home left for sale in March 2025 |
| Manila | 2 | Glenrose East | 17 | Sta. Lucia Land (developer) | no date published; images: 86% |
| Manila | 2 | Victoria Place Subdivision | 13 | one gated subdivision with a clubhouse (developer not named in the sources) | no date published; images: 64% |
| Manila | 3 | Santa Barbara 2 | 11 | Filinvest Land (developer), a phase of Mission Hills at Havila | one listing gives 1991, other phases followed after 2010; images: 68% |
| Nairobi | 2 | Greenspan Housing Estate | 16 | one gated community in Donholm (developer not named in the sources) | no date published; images: 100% |
| Nairobi | 2 | Nasra Garden Estate | 45 | one controlled estate built to an initial plan (developer not named in the sources) | no date published; images: 84% |
| New York | 1 | The Plaza at Harmon Meadows | 36 | Hartz Mountain Industries (developer) | begun in 1981, more buildings later (469 flats among them); images: 53% |
| New York | 1 | XChange at Secaucus Junction | 20 | Fraternity Meadows (developer) | since 2006, first homes in 2008 |
| New York | 2 | Avalon at Wesmont Station | 27 | Somerset Development, with AvalonBay and Pulte, on the site of an aircraft engine factory | since 2008 |
| New York | 2 | Cambridge Heights At Nutley | 23 | one gated community (developer not named in the sources) | homes of 2001 |
| New York | 3 | Gateway Center | 35 | Related Companies (developer) | opened in 2002, extended in 2014 |
| Prague | 3 | Metropole Zličín | 12 | Portland Trust (developer) | opened in October 2002 |
| Riyadh | 1 | Homes for doctors and nurses, King Saud University | 14 | King Saud University, a public body (homes for the staff of its hospitals, on its campus) | no date published; images: 72% |
| Riyadh | 2 | SABIC headquarters | 29 | SABIC (company), its headquarters | no date published; images: 79% |
| Riyadh | 2 | Al Nakhla residential resort | 32 | one gated community of the Al Nakhla company | no opening date published; images: 96% |
| Riyadh | 3 | Al Reem compound | 16 | Mohammad Al Habib Real Estate (developer) | on the market in 2012 |
| Rome | 2 | Roma Est | 14 | one shopping centre (managed by Klépierre; developer not named in the sources) | opened in 2007 |
| Rotterdam | 1 | Burgen | 26 | Vestia (housing company) with the municipality of Rotterdam: renewal of the Burgen | from 2000 to about 2010; 71% since 2000 by official years |
| Rotterdam | 1 | Fascinatio | 22 | municipality of Capelle aan den IJssel: the ring of businesses of its district Fascinatio | since 2001; 99% since 2000 by official years |
| Rotterdam | 2 | Bolwerk | 13 | municipality of Lansingerland, part of the new district Westpolder/Bolwerk | 98% since 2000, by official years |
| Rotterdam | 2 | Gouden Griffel | 23 | municipality of Lansingerland, part of the new district Westpolder/Bolwerk | 100% since 2000, by official years |
| Rotterdam | 3 | Keijzershof | 68 | municipality of Pijnacker-Nootdorp | since 2000; the last parts under way |
| Rotterdam | 3 | Tuindershof | 24 | municipality of Pijnacker-Nootdorp | 82% since 2000, by official years; plan of 2019, last homes under way |
| Santiago | 1 | Mall Paseo Quilín | 14 | Inmobiliaria Paseo Quilín (the Cousiño family and a partner) | opened in 2006 |
| Santiago | 1 | Mall Plaza Norte | 17 | Mallplaza (developer) | opened in 2003, extension announced for 2011 |
| Santiago | 2 | Jardín de la Foresta | 10 | one condominium (developer not named in the sources) | no date published; images: 82% |
| Santiago | 2 | Terminal Pesquero Metropolitano | 39 | State of Chile with a grant from the Government of Japan: one wholesale fish market | agreed in 1994, opened in 1995 or 1996, retail market in 2004; images: 90% |
| São Paulo | 2 | Lorian Boulevard | 26 | one gated condominium (developer not named in the sources) | listed as built in 2016, one of its buildings in 2022; images: 97% |
| São Paulo | 3 | Residencial Tamboré 6 Villagio | 14 | one gated community in the planned district of Tamboré (developer not named in the sources) | no reliable date published; images: 99% |
| São Paulo | 3 | Villa Solaia | 34 | one gated community in Tamboré (developer not named in the sources) | no date published; images: 71% |
| Seoul | 1 | Mapo Raemian Prugio | 14 | a redevelopment association (Ahyeon area 3), built by Samsung C&T and Daewoo | completed in 2014, on a cleared older quarter |
| Seoul | 2 | Sinnae Udian, block 2 | 11 | SH Corporation, the housing company of the city of Seoul: block 2 of its Sinnae 3 area | lived in since the end of 2013 |
| Seoul | 2 | Jamsil Trizium | 15 | a rebuilding association (Jamsil estate 3), built by GS, Hyundai and Hyundai Development | completed in August 2007, on a cleared older estate |
| Seoul | 3 | Wi City Blooming, block 3 | 10 | Byucksan Engineering & Construction (developer), in the Siksa development area | since 2007, lived in since the end of 2010 |
| Seoul | 3 | Keunmaeul Daelim Hyundai | 12 | Daelim and Hyundai (builders), one housing estate | approved for use in December 2001 |
| Singapore | 1 | Biopolis | 13 | JTC Corporation, part of the one-north plan of 2001 | first phase in 2003, 13 buildings by 2013, one more phase since 2020 |
| Singapore | 1 | Central Subzone | 107 | the Urban Redevelopment Authority, a public body, on reclaimed land | plan of 2003, towers in the years after it; images: 62% |
| Singapore | 2 | Anchorvale | 202 | Housing and Development Board, one of the four neighbourhoods of Sengkang New Town | first flats in 2001, later ones until 2021 |
| Singapore | 2 | Waterway East | 149 | the Housing and Development Board, a public body | homes from about 2015; images: 87% |
| Singapore | 3 | Northshore | 56 | the Housing and Development Board, a public body | first homes completed in 2020; images: 61% |
| Singapore | 3 | Punggol Town Centre | 126 | Housing and Development Board: town centre of the new town Punggol 21 | first homes of the new town in 2001, mall in 2016; images: 72% |
| Sydney | 1 | Barangaroo | 23 | Barangaroo Delivery Authority (State of New South Wales), on the former container wharves; Lendlease built the south | first towers from 2012 to 2016, the south complete in 2026; 5.2 of 22 ha still to come |
| Sydney | 1 | Breakfast Point | 53 | Rosecorp (developer), on a former gasworks | master plan adopted by the council in 2002, last homes in 2017 |
| Sydney | 2 | Nelsons Grove | 14 | one retirement village in Pemulwuy (run by Keyton; developer not named in the sources) | no date published; images: 95% |
| Sydney | 2 | Wentworth Point | 68 | one development control plan (Homebush Bay West) for former industrial land; plots by Billbergia and others | about 1,500 homes by 2011, 5,900 occupied by 2021; about 1,600 still to come |
| Sydney | 3 | Anglicare The Ponds Village | 13 | Anglicare (operator of the retirement village) | no date published for the first homes; the care home beside it opened in 2017; images: 100% |
| Sydney | 3 | Waterside Estate | 25 | Stockland (developer) | sixth stage before the planning panel in 2011; images: 99% |
| Tokyo | 2 | Shin-Kawasaki | 17 | City of Kawasaki: district plan for the former Shin-Tsurumi marshalling yard | first research buildings in 2000, others in 2003 and 2019 |
| Tokyo | 3 | Aeon LakeTown mori | 18 | Urban Renaissance Agency (new town), Aeon and Obayashi (mall) | opened in October 2008 |
| Utrecht | 2 | Parkwijk, Langerak | 170 | municipality of Utrecht, the first districts of Leidsche Rijn (plans of 1998 and 2000) | since 1998; 76% since 2000 by official years |
| Utrecht | 2 | Terwijde. De Wetering | 271 | municipality of Utrecht, part of Leidsche Rijn (plan of 2002 for the business park) | 99% since 2000, by official years |
| Utrecht | 3 | Veldhuizen | 142 | municipality of Vleuten-De Meern (now Utrecht), part of the Leidsche Rijn development | 75% since 2000, by official years |
