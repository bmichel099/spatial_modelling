# The masterplan tool: what it does, and by which rules

**Task 9 of the height model, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map, and it fits nothing again. **The tool passes its eleven tests. The results are in [section 11](#11-the-results).** Since 26 December 2026 the page also shows [what finished projects reached](#12-the-benchmark-what-finished-projects-reached), apart from the expected floors.

*Sections 1 to 10 were written and committed before the tool was built and before any site was run. Two sentences were changed afterwards, still before any code: the limit on new streets (section 5) and what the test of the stations can show (section 10, test 6). Three small changes came while the tool was built, before either public site was run: small new ponds and parks stay part of the land (section 3), stations can be named in English (section 2), and the result with the historic centre also stands beside when a centre is added in a covered city (section 8). After both public sites had been run, the tool also tried its reading of a proposed height on the city itself (section 7), and four points were made more exact: bridges in a street drawing (section 2), streets as part of the land (section 4), a distance on foot (section 5), and what the first score misses (section 6). None of this changes a figure of either site.*

**How the sources were read.** F = full text or data. E = abstract and an automatic extract of the text. A = abstract only. S = summary of a web search only: the page itself could not be opened from here.

## 1. The question it answers

*How tall and how dense do buildings usually get where the conditions are like those of this site, and what could the plan add?*

The tool uses the [height model](height_model.md) as it is: seven drivers, the same effects in every city, and the city's own average as the only thing that differs between cities. **The heights around a site are never an input.** What comes out is a description of places like the site. It is not a permission, a limit or a forecast of demand.

The output is one page per site, for a reader without a background in statistics.

## 2. What goes in

One small file per site (JSON), next to the drawings it names. Only the first three lines are required.

| Input | Form | If it is missing |
|---|---|---|
| Title and city | Text | Required |
| Site boundary | GeoJSON or shapefile | Required |
| **Business centres** | Name and position | Required where no [published centre](published_centres.md) covers the city: the tool stops and asks. It never guesses. In a covered city, a large centre that is missing can be added |
| New stations | Points, each with the stations it reaches in 30 minutes, or the names of its neighbours on the line, in English or in the local script. The tool then counts the reach as the model does ([`station_network.py`](../pipeline/station_network.py)) | No new station |
| New streets | Centrelines of the whole layout. They replace today's streets inside the site, and ends within 20 m of a street outside are joined to it. Lines that cross become a junction, so leave out roads on bridges and in tunnels | Today's streets |
| New water and parks | Areas | None |
| Steep land | In or out | Land steeper than 15% is taken out |
| Planning limit | One sentence and its source | "None entered" |
| Proposed average floors | A number | The page shows how to read any height |

An example with an invented site:

```json
{
  "title": "An invented site",
  "city": "London",
  "boundary": "boundary.geojson",
  "centres": {"Canary Wharf": [-0.0196, 51.505]},
  "stations": [{"name": "New station", "lon": 0.032, "lat": 51.523, "links": {"Canning Town": 4}}],
  "streets": "streets.geojson",
  "proposed_floors": 6
}
```

**Files of real projects stay under `data/`, which git ignores.** The tool refuses a site file that lies anywhere else, and it writes its results next to it. The page holds its own map and asks nothing from the internet when it is opened, because map services would learn where the site is.

## 3. How a site is measured

1. **Hexagons.** The site is laid over the hexagons of about 10 ha of the model. Each counts with the part of it that lies in the site. At least half of the site must lie in the study area of its city, or the tool stops. If more than 5% lies outside, the page says so.
2. **Usable land** = the site without water, parks and land steeper than 15%, today's and the plan's. Water and parks are cut from the boundary itself; steep land comes from the [terrain step](terrain_airports.md), by hexagon. New water up to 10 ha and new parks up to 5 ha stay part of the land: the model does not know such small ones, and ordinary places have them too. The page says so when a plan has some.
3. **Drivers in place.** The same seven values as in the model, for every hexagon, built or not.
4. **Surroundings (0.6–1.4 km) and wider area (~36 km²).** As in the model, from the built hexagons there. **They stay as they are today under any plan**, because a plan is credited only with what it adds to its own location.
5. **Expected values.** The equation of [`height_coefficients.csv`](../pipeline/height_coefficients.csv), with the level of the city as in `places()` of [`model_height.py`](../pipeline/model_height.py). Average floors are weighted by expected footprint and coverage by usable land, so floor area = average floors × coverage × usable land.

**The first figure is always the site without a new station.**

## 4. The figures on the page

| Figure | How it is made |
|---|---|
| **Expected average floors, coverage and floor area** | Section 3. Streets are part of the usable land, so a floor area ratio per plot, as planning rules use it, would be higher. The page says so |
| **Their range** | 8 in 10 places lie inside it: [`height_ranges.csv`](../pipeline/height_ranges.csv), by outcome and by the third of the city the site falls in (by its expected average floors). Sites under 30 ha get the range and the level of places of about 10 ha, larger ones those of about 70 ha. The two sizes meet at about 28 ha |
| **Contribution of each driver** | From the average building of the city to the site, one line per driver and one for the surroundings and the wider area together. The lines multiply exactly to the result. A site is an average over several hexagons, so the split uses the logarithmic mean, a standard way to split a change without a remainder ([Ang and Choi 1997](https://scispace.com/papers/decomposition-of-aggregate-energy-and-gas-emission-fjoickp1n6), A) |
| **Access to jobs instead of minutes** | The same equation with the other measure of position, as a check beside every result |
| **Tall floors** | Only where section 7 allows it, and never without the range |

## 5. What a plan can change

| The plan has | Average floors | Coverage of usable land | Usable land |
|---|---|---|---|
| **A new station** | **0 to +12%, +6% in the middle**, beside the result without it | Nothing | – |
| **New streets** | Nothing: junctions fail the rule on floors | The effect of the equation: +8.0% for 50% more junctions. Up to the average of the city it counts in full, beyond that at most +10% | – |
| **New water or parks** | Nothing | Nothing: water is borderline and parks fail | Less, by water above 10 ha and parks above 5 ha |
| A road or bridge that shortens the trip to a centre | Nothing: the minutes stay as they are today | Nothing | – |
| A tram stop | Nothing: borderline | Nothing | – |

- **The station credit is scaled.** +12% belongs to a station 400 m away on foot that reaches 40 others. As in the model, a walk is 1.3 times the straight line, so this is about 300 m on the map. A hexagon whose station is further away or reaches fewer gets less, in proportion to the driver. One that is closer or reaches more gets no more than +12%. If a site has a station already, only the improvement counts.
- **Streets in two parts.** Streets up to the average of the city's built places only make the site an ordinary place, so they count in full. What a denser layout adds beyond that is limited to +10% ([`lever_limits.csv`](../pipeline/lever_limits.csv)), the size that [published evidence](lever_evidence_v12.md) supports for moving from a poorly to a well-connected layout. The first version of this page limited the whole effect to +10%. An empty site has hardly any streets, so it would then have looked unbuildable even with a complete layout.
- **Tall floors get no credit for a station**, because none was agreed.
- The page says that the [timing test](two_new_cities.md) does not settle whether the station credit is an effect or placement.

## 6. Similar places

**Which places.** The 100 places of the same size (about 70 ha or 10 ha) that are nearest to the site in the seven drivers in place, each driver relative to its own city and multiplied by its effect on average floors. **The places of the site's own city are left out** (the four Dutch cities count as one), for two reasons. The nearest ones would be its neighbours, and the tool would copy the heights around the site. And the range and the warning below are measured in the same way, in cities not seen.

**What they show.** Their average floors, divided by the average of their own city and multiplied by the average of the site's city: the middle half, where the top quarter begins and where the top tenth begins.

**Without the new station.** The search uses the streets, water and parks of the plan, but not its new station. Places near stations are taller for reasons that we cannot separate from the station, so searching with it would let a larger station effect in by the back door.

**Places built mostly since 2000** (less than 35% of today's built land was built over in 2000) are shown separately. There are 1,126 of them among 23,191, and the 100 nearest places hold only about two (median over all places, counted without looking at any height). So they get a search of their own: the 30 nearest among them.

**Ten named examples:** the nearest places, at most two per city and at least 2 km apart. Each has a name from the map (Overture, divisions), its average and tall floors, and whether at least half of its floor area rests on recorded heights. *Corrected on 26 December 2026: in Cairo, Nairobi and Hyderabad, heights from satellites were labelled as recorded. They are estimates. No figure used the label.*

**Similarity score** = the distance to the nearest place outside the city, divided by the average distance between places. The warning level is the 95th percentile of the scores that all places get when their own city is left out. This follows the dissimilarity index of [Meyer and Pebesma 2021](https://scispace.com/papers/predicting-into-unknown-space-estimating-the-area-of-17juhqhm3w) (E). We work it out twice, with the effects on average floors and on coverage, because streets, water and slope hardly weigh on floors: with the first alone, a street layout denser than that of 999 in 1,000 places passed unnoticed in two of three cities that we tried. It is worked out for the plan with everything in it, the station included. **A low score is no proof that the result is right.** In a test on grassland, most of the worst predictions lay inside the area marked as safe ([Chen et al. 2026](https://scispace.com/papers/inside-the-area-of-applicability-feature-space-reliability-hv5nlwip83ai), A). That is why the page also shows section 7.

**How to read a proposed height**, from the brief:

| The proposal is | What it means |
|---|---|
| Up to the top quarter of similar places | The conditions commonly go with this height |
| Between the top quarter and the top tenth | Some similar places reach it. The team should show what those places have, and how the plan provides it |
| Above the top tenth | The conditions alone do not explain it. There must be another reason, such as a new centre, scarce land or a landmark role |

## 7. How well the model works in the city

For every outcome, the page uses the test of [task 7](height_validation.md): the typical error of the model in this city, next to the errors of the city average and of distance alone. The equation has not seen the city. **Three signs of failure:** an error no lower than that of the city average, less than 10% of the differences explained, or fewer than 65% of the sites inside the range.

- **Average floors fail:** a notice at the top says that the expected value is worth little more than the city average, and the city average stands beside it.
- **Tall floors:** a figure with its range if none of the three signs shows on tall floors. Otherwise the page says that they cannot be used here and points to the ten named examples.
- **Coverage or floor area fail:** a line beside the figure. The brief did not ask for this, but coverage fails in 10 of the 24 cities and floor area in 6.
- **The reading of a proposed height** (section 6) is tried on the city itself: how many of its own places lie below the top quarter and below the top tenth of the places most like them? 75 and 90 in 100 would be right. The page gives both shares, and says that the reading is weak where average floors fail. *Added after the two public sites had been run, without a limit set beforehand, so it is information and not a test.*
- **A city outside the 24** goes through the same check, with the equation as it is. It needs mapped buildings and the usual steps first ([`two_new_cities.py`](../pipeline/checks/two_new_cities.py)).

## 8. Centres

- **Covered city (18):** the published centres give the main figure. If the user adds a missing one, the result with it stands beside, and so does the result with the historic centre.
- **City without a published centre:** the centres that the user enters give the main figure, and the result with the historic centre stands beside. The equation was fitted with the historic centre in Cairo, Dhaka, The Hague, Nairobi, Prague and Rome, and it is not fitted again.
- **If one of these differs from the main figure by more than 10% on average floors, the page says so at the top.** It also says so if the model works with one and fails with the other.
- We never choose between centres by which one fits better.

## 9. What the page says beside the result

| Notice | When |
|---|---|
| The model does not work here | Section 7, average floors |
| The centre decides the result | Section 8 |
| This site is unlike anything in the data | Section 6, either score above its level |
| **Airport:** check its limits | Within 4 km of a runway of 1,200 m or more. The height left above the ground is given only where it is at least 30 m. There is no cap |
| **New neighbourhood:** the expected floors may be low | Mostly unbuilt in 2000: less than 35% of the land built over in 2020 was built over in 2000, or less than 8% of all land was. Nothing is adjusted. In the tests such sites had 11% more floors than expected (range −3 to +27%), and the ranges held 72% of them on coverage and 74% on floor area |
| **Few streets today** | No street layout is entered and the site has less than half the junctions of an average built place of the city. The page adds what coverage and floor area would be with average streets, because an empty site otherwise looks unbuildable |
| **Steep land** | Some was taken out. Wherever the effect of slope is reported, the page adds that Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, point the other way |
| Minutes to a centre are a description, not an effect | Always |
| This page shows what is usual, and planned projects often stand well above it | Always, added on 26 December 2026 after [task 7f](planned_projects.md). It leads to the [benchmark](#12-the-benchmark-what-finished-projects-reached) |
| Too little is built around the site for a benchmark | Buildings cover less than 5% of the land within 900 m |
| The projects cover 10 to 400 ha, so take more care | In the benchmark, for a smaller or larger site |

The 8% is the satellite figure (GHSL) that agrees best with our own limit for "little or no building", 5% coverage: at 8%, about 8 in 10 of the places it picks are below 5%, and it finds about 8 in 10 of those. No height was used to choose it.

## 10. Before the tool is used

**It has to pass these tests** ([`checks/masterplan.py`](../pipeline/checks/masterplan.py)):

1. An empty plan returns the site as it is today. A site drawn as one place of 70 ha returns the figures that the model already gives for it.
2. The contributions multiply to the total.
3. A new station never adds more than 12% to average floors, whatever it reaches, and nothing to coverage.
4. A site with impossible values triggers the warning.
5. The junctions counted for a site with today's streets equal those of the model. Entered as a plan, today's streets return the same, apart from two rules of a drawing: lines that cross become a junction, bridges included, and loose ends are joined to a street within 20 m.
6. A station entered by the names of its neighbours gets the reach that the model gives it, exactly if the minutes between them are given as well. Without them the tool uses the straight line. In six city sets, 9 in 10 stations then come within 4–6%, measured on 1 + reach.
7. The check of section 7 returns the scores already published for the 24 cities and the two new ones.
8. A published centre entered by hand returns the published minutes. A city without one stops the tool until a centre is entered.
9. A site file outside `data/` is refused, and the page asks nothing from the internet.
10. Every notice of section 9 appears when it should and only then. Tall floors are given only where their check passes, and ten named examples stand on every page. *(Added while the tool was built. The second half of test 5 as well.)*
11. Finished projects entered as sites get the floors around them and the ring that they were measured with, and nothing in a plan changes the benchmark. *(Added with the benchmark on 26 December 2026.)*

**Two public sites** show the page: one in a city where the model works on all four outcomes and one where it fails on all four. We chose London and Seoul from the results of task 7, and the two sites for their public outlines, before running either. The names appear on the pages only, which stay under `data/`.

**Where the brief and the data did not fit together:**

| The brief says | What we found | What the tool does |
|---|---|---|
| Show places built since 2000 separately | Only about two of the 100 nearest are | A search of their own (section 6) |
| One similarity score | Weighted by the effects on floors, it cannot see streets, water or slope | A second score, for coverage |
| Ranges by outcome and by third of the city | They were measured for places of about 70 ha and 10 ha only | The nearer size. For a site of several hundred hectares the range is probably too wide |
| A credit for a station on average floors | Nothing was agreed for tall floors | No credit there, and the page says so |
| Any site boundary | The drivers exist only inside the study areas, up to 25 km from the centre in the largest cities | The tool stops if more than half of a site lies outside |
| 0 to +12% for a new station | That is the credit for one station 400 m away on foot that reaches 40 others. Few sites lie that close as a whole | The credit is scaled by hexagon, so most sites get less (section 5) |
| Ask for the business centres where none is published | In those six cities the equation was fitted with the historic centre | The business centres give the main figure, and the historic centre stands beside it (section 8) |

## 11. The results

**The tool passes all eleven tests** (24 December 2026, all run again on 26 December with the benchmark). The sites are random places of the model, drawn as a user would draw them.

| Test | Result |
|---|---|
| 1. Empty plan | Nothing changes at 18 places in 6 cities. A place of 70 ha drawn by hand gets the model's own figures within 0.02% |
| 2. Contributions | They multiply exactly to the total on 12 sites of 10 to 490 ha with a plan |
| 3. New station | 48 stations that reach 0 to 1,000,000 others add 0 to 12.0% to average floors, 0 to 6.0% in the middle, and nothing to coverage |
| 4. Impossible values | A station that reaches a million others triggers both warnings at 6 of 6 places. A street every 20 m does too. Without them, none of the six gets a warning |
| 5. Junctions | Within 0.07 junctions in 84 hexagons. Today's streets entered as a plan return the same within 0.04%, and within 2.8% once loose ends are joined. Four places have bridges; drawn as crossings, these add 2 to 19% |
| 6. Stations | 60 stations in 6 city sets get exactly the reach of the model if the minutes are given. By the names alone, 9 in 10 come within 5.2%; the largest gap is 40% |
| 7. Check of the city | 24 cities and the two new ones get their published scores |
| 8. Centres | Published centres entered by hand give the published minutes in London and Dubai. In Rome the tool stops until a centre is entered |
| 9. Private files | A site file outside `data/` is refused, and the page asks nothing from the internet |
| 10. Notices | Right in 26 of 26 cases. Tall floors only where they may stand, and ten named examples, at 6 places in 6 cities |
| 11. Benchmark | All 38 finished projects in 6 cities get the floors around them within 0.02% and their own ring. A plan with new streets, water, a park, a station and a centre changes nothing in it, at 6 places |

**A second calculation** with separate code (points instead of drawings laid over each other, simple loops, another route search) gives the figures of both public sites again: every expected value, range and credit within 0.01%, and the same similar places.

### Where the model works

By the three signs of section 7. "Works" means closer than the average of the city, not close: in New York a typical guess on average floors still misses by 31%, against 45% for the city average. In Bangkok it misses by 11%.

| | Average floors | Ground covered | Floor area | Tall floors |
|---|---|---|---|---|
| Bangkok, London, New York, Riyadh, Rome, Santiago, São Paulo, Tokyo | works | works | works | works |
| Kuala Lumpur, Manila, Nairobi, Sydney | works | works | works | **fails** |
| Amsterdam, Dhaka | works | **fails** | works | works |
| Dubai, Houston | works | **fails** | works | **fails** |
| The Hague, Rotterdam, Utrecht | works | **fails** | **fails** | works |
| Istanbul, Prague | **fails** | works | works | **fails** |
| Cairo, Singapore | **fails** | **fails** | **fails** | works |
| Seoul | **fails** | **fails** | **fails** | **fails** |
| *Played no part in the model:* Hyderabad, from its two business centres | works | works | works | works |
| *Played no part in the model:* Jakarta | works | works | works | **fails** |

With its historic centre instead, Hyderabad fails on everything but ground covered. This is why the page says how much hangs on the centre.

### How good is the reading of a proposed height?

On average over the 24 cities, 71 in 100 places lie below the first mark (75 would be right) and 86 in 100 below the second (90 would be right). So the reading is a little too strict. It is weakest where the model fails: in Seoul and Singapore only 67 in 100 lie below the second mark. But it is weak in The Hague as well (73), where average floors work. That is why the page gives the two shares for its own city.

### The two public pages

- **London, 57 ha, with two planned stations and one large centre added.** The page expects 2.1 floors on average, and 1.4 to 3.3 at 8 in 10 such places. The average building of the city has 2.6. The site is further from a station and from the centre than the average building there. The two stations add 0 to +8%, not +12%, because parts of the site lie further from them. With the added centre the page expects 2.3 floors, with the historic centre 2.1, and with access to jobs 2.1.
- **Seoul, 35 ha, without a plan.** A notice at the top says that the model does not work there. The city average, 7.8 floors, stands beside the expected 9.7. Tall floors are not given.
- **The real plans go far beyond both pages.** For the site in London, up to 15,000 homes on about 100 ha are reported (S). At 70 m² per home, our assumption, that is a floor area ratio of about 1, against 0.40 on the page (0.21 to 0.68). For the one in Seoul, a ratio of about 9 is reported, and roads and parks take 40% of the land (S). If the 9 is counted per plot, as usual, it is about 5.4 on the whole district, against 2.3 on the page (1.1 to 3.4). **So the page shows what usually stands where the conditions are like these. It is not the most that can be built.** A plan above it needs another reason, and the page says which kinds of reason count.

The facts about both sites come from search summaries, and the pages say so. The new stations were placed by hand.

### What stays open

- **No real masterplan has been tried yet.** That is a later task, with two or three named plans.
- **Similar places are mostly old ones, and can come from few cities.** Of the 100 places most like the site in London, one was built mostly since 2000, and they lie in 3 cities. For the one in Seoul it is none, in 17 cities.
- **A site of several hundred hectares** gets the range of places of about 70 ha, which is probably too wide.

## 12. The benchmark: what finished projects reached

*Added on 26 December 2026, after [task 7f](planned_projects.md). This rule was committed before the test was run by ring. Known before: the figures of each ring, and that one range for all rings holds 76 of the 101 projects.*

**Why.** The expected floors say what is usual where the conditions are like those of the site. Planned projects often stand well above them, and worldwide data cannot say how far. So the page also gives a record: how finished projects stand to the buildings around them. **It stands apart from the expected floors, which do not change.**

**How it is made**

1. **Around the site:** the average floors (floor area ÷ ground area) of all buildings whose middle lies within 900 m of the boundary, without the site itself. The projects were measured in the same way.
2. **The ring:** the places of about 70 ha of a city are sorted by minutes by car to its largest main centre and split into three equal parts. A site belongs to the ring of its own minutes, as every project does. A centre or a station that the user adds does not change it.
3. **Three figures:** for the 101 projects that were [drawn without looking at height](planned_projects.md#3-how-the-projects-are-drawn), observed floors ÷ floors around. From the projects of the site's ring we take the figure that one in ten stays below, the average on the log scale, and the figure that one in ten exceeds.
4. **Three heights:** the floors around the site times each of these figures.
5. **The 34 well-known projects** of [task 7e](spatial_model.md) stand on a line of their own, all rings together. They were listed because people know them. So their line says what such projects reached, not what is usual.

**When there is none.** If buildings cover less than 5% of the land within 900 m, our limit for "little or no building", the page gives no benchmark. Only one of the 101 projects had so little around it (4.8%).

**What the page says with it:** that it is a record of what was built and not a forecast, how many projects stand behind it, and that it does not show what a new station or a new centre would add.

**The test.** Every project is held against the figures of its ring from the other cities (the four Dutch cities count as one, as in every test). It lies inside if its floors lie between the lower and the upper height. We report how many do, for all projects and by ring, next to one range for all rings. 8 in 10 would be right. There is no pass mark, and we try no other version.

### What the projects reached

Observed floors ÷ floors of the 900 m around ([`project_benchmark.csv`](../pipeline/project_benchmark.csv)):

| | Projects | One in ten below | Average | One in ten above |
|---|---|---|---|---|
| Inner ring | 27 in 16 cities | 0.83 | 1.33 | 2.04 |
| Middle ring | 42 in 23 cities | 0.82 | 1.10 | 1.92 |
| Outer ring | 32 in 20 cities | 0.67 | 1.07 | 1.72 |
| All drawn projects | 101 in 24 cities | 0.74 | 1.15 | 2.00 |
| *The well-known ones, not what is usual* | 34 in 23 cities | 1.06 | 1.66 | 2.58 |

### Does it hold?

**76 of the 101 projects lie inside, 75%.** Each was held against the projects of its ring in the other cities. 8 in 10 would be right.

| | Projects | Inside | Below | Above | Inside with one range for all rings |
|---|---|---|---|---|---|
| Inner ring | 27 | 20 (74%) | 4 | 3 | 21 |
| Middle ring | 42 | 32 (76%) | 5 | 5 | 34 |
| Outer ring | 32 | 24 (75%) | 4 | 4 | 21 |
| **All** | **101** | **76 (75%)** | 13 | 12 | 76 |

- **The gap to 8 in 10 is no larger than so few projects explain.** If all cities were alike, figures from so few projects would hold 75.7 of the 101 on average.
- **One range for all rings holds as many,** but less evenly: only 21 of 32 in the outer ring.
- **It does not hold in Seoul and Istanbul.** Only 1 of their 10 projects lies inside, and 8 stand above. Of the other 91, 75 lie inside, 12 below and 4 above. So the page says where the projects of the site's own city stand.
- **The well-known projects,** held against the other well-known ones: 25 of 34 inside, 5 below, 4 above. Against all drawn projects, 20 of 34 lie inside and 13 stand above.

**On the two public pages**

| | Floors around | Ring | One in ten below | Average | One in ten above | Well-known projects | Projects of the city itself |
|---|---|---|---|---|---|---|---|
| London | 2.6 | middle | 2.1 | 2.9 | 5.0 | 2.8, 4.3, 6.7 | All 4 lie inside their bar |
| Seoul | 9.8 | inner | 8.1 | 13 | 20 | 10, 16, 25 | All 5 stand above their bar |

No expected figure on either page has changed.

**How it was checked.** A second calculation with separate code (plain loops, distances instead of a buffer) gives the same three figures for every group, the same counts in the test and the same floors around both sites (within 0.03%). All 135 projects, drawn and well-known, entered as sites get the floors around them within 0.03%, and 134 get their own ring. The other lies on the limit between two rings: 24.25 minutes instead of 24.14, because the tool leaves out steep land.

**What it cannot say.** Whether a height will be reached or allowed. What a new station or a new centre would add. Anything exact where the floors around are mostly estimated: the page gives the share that is recorded.

## 13. How to repeat it

From `pipeline/`, with the data of all cities in `data/`:

- `python3 masterplan.py ../data/sites/<name>/site.json` makes `result.json` and `page.html` next to the site file, in about a minute.
- `python3 checks/project_benchmark.py` makes the figures of the benchmark and its test, in a few seconds.
- `python3 checks/masterplan.py` runs the eleven tests in about 8 minutes, or only those named after it (`3 4`). Parts can run at the same time. The results are in `data/out/masterplan_checks.csv`.
