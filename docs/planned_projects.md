# Finished projects in the spatial height model

**Task 7f of the height model, 26 December 2026.** On branch `claude/height-drivers`. The last round on the model. It adds one term to the [spatial height model](spatial_model.md) and changes neither the [height model](height_model.md), nor the live model, nor the map, nor any figure of the [masterplan tool](masterplan_tool.md).

*Sections 1 to 8 were written and committed before any area was looked up, before any project was chosen and before any height was measured.*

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
