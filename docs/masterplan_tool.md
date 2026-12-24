# The masterplan tool: what it does, and by which rules

**Task 9 of the height model, 24 December 2026.** On branch `claude/height-drivers`, not merged. It changes neither the live model, v2.1.1, nor the map, and it fits nothing again.

*Sections 1 to 10 were written and committed before the tool was built and before any site was run. Two sentences were changed afterwards, still before any code: the limit on new streets (section 5) and what the test of the stations can show (section 10, test 6). Three small changes came while the tool was built, before either public site was run: small new ponds and parks stay part of the land (section 3), stations can be named in English (section 2), and the result with the historic centre also stands beside when a centre is added in a covered city (section 8).*

**How the sources were read.** F = full text or data. E = abstract and an automatic extract of the text. A = abstract only.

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
| New streets | Centrelines of the whole layout. They replace today's streets inside the site, and ends within 20 m of a street outside are joined to it | Today's streets |
| New water and parks | Areas | None |
| Steep land | In or out | Land steeper than 15% is taken out |
| Planning limit | One sentence and its source | "None entered" |
| Proposed average floors | A number | The page shows how to read any height |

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
| **Expected average floors, coverage and floor area** | Section 3 |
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

- **The station credit is scaled.** +12% belongs to a station at 400 m that reaches 40 others. A hexagon whose station is further away or reaches fewer gets less, in proportion to the driver. One that is closer or reaches more gets no more than +12%. If a site has a station already, only the improvement counts.
- **Streets in two parts.** Streets up to the average of the city's built places only make the site an ordinary place, so they count in full. What a denser layout adds beyond that is limited to +10% ([`lever_limits.csv`](../pipeline/lever_limits.csv)), the size that [published evidence](lever_evidence_v12.md) supports for moving from a poorly to a well-connected layout. The first version of this page limited the whole effect to +10%. An empty site has hardly any streets, so it would then have looked unbuildable even with a complete layout.
- **Tall floors get no credit for a station**, because none was agreed.
- The page says that the [timing test](two_new_cities.md) does not settle whether the station credit is an effect or placement.

## 6. Similar places

**Which places.** The 100 places of the same size (about 70 ha or 10 ha) that are nearest to the site in the seven drivers in place, each driver relative to its own city and multiplied by its effect on average floors. **The places of the site's own city are left out** (the four Dutch cities count as one), for two reasons. The nearest ones would be its neighbours, and the tool would copy the heights around the site. And the range and the warning below are measured in the same way, in cities not seen.

**What they show.** Their average floors, divided by the average of their own city and multiplied by the average of the site's city: the middle half, where the top quarter begins and where the top tenth begins.

**Without the new station.** The search uses the streets, water and parks of the plan, but not its new station. Places near stations are taller for reasons that we cannot separate from the station, so searching with it would let a larger station effect in by the back door.

**Places built mostly since 2000** (less than 35% of today's built land was built over in 2000) are shown separately. There are 1,126 of them among 23,191, and the 100 nearest places hold only about two (median over all places, counted without looking at any height). So they get a search of their own: the 30 nearest among them.

**Ten named examples:** the nearest places, at most two per city and at least 2 km apart. Each has a name from the map (Overture, divisions), its average and tall floors, and whether at least half of its floor area rests on recorded heights.

**Similarity score** = the distance to the nearest place outside the city, divided by the average distance between places. The warning level is the 95th percentile of the scores that all places get when their own city is left out. This follows the dissimilarity index of [Meyer and Pebesma 2021](https://scispace.com/papers/predicting-into-unknown-space-estimating-the-area-of-17juhqhm3w) (E). We work it out twice, with the effects on average floors and on coverage, because streets, water and slope hardly weigh on floors: with the first alone, an impossible street layout would pass unnoticed. It is worked out for the plan with everything in it, the station included. **A low score is no proof that the result is right.** In a test on grassland, most of the worst predictions lay inside the area marked as safe ([Chen et al. 2026](https://scispace.com/papers/inside-the-area-of-applicability-feature-space-reliability-hv5nlwip83ai), A). That is why the page also shows section 7.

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

The 8% is the satellite figure (GHSL) that agrees best with our own limit for "little or no building", 5% coverage: at 8%, about 8 in 10 of the places it picks are below 5%, and it finds about 8 in 10 of those. No height was used to choose it.

## 10. Before the tool is used

**It has to pass these tests** ([`checks/masterplan.py`](../pipeline/checks/masterplan.py)):

1. An empty plan returns the site as it is today. A site drawn as one place of 70 ha returns the figures that the model already gives for it.
2. The contributions multiply to the total.
3. A new station never adds more than 12% to average floors, whatever it reaches, and nothing to coverage.
4. A site with impossible values triggers the warning.
5. The junctions counted for a site with today's streets equal those of the model.
6. A station entered by the names of its neighbours gets the reach that the model gives it, exactly if the minutes between them are given as well. Without them the tool uses the straight line. In six city sets, 9 in 10 stations then come within 4–6%, measured on 1 + reach.
7. The check of section 7 returns the scores already published for the 24 cities and the two new ones.
8. A published centre entered by hand returns the published minutes. A city without one stops the tool until a centre is entered.
9. A site file outside `data/` is refused, and the page asks nothing from the internet.

**Two public sites** show the page: one in a city where the model works on all four outcomes and one where it fails on all four. We chose London and Seoul from the results of task 7, and the two sites for their public outlines, before running either. The names appear on the pages only, which stay under `data/`.

**Where the brief and the data did not fit together:**

| The brief says | What we found | What the tool does |
|---|---|---|
| Show places built since 2000 separately | Only about two of the 100 nearest are | A search of their own (section 6) |
| One similarity score | Weighted by the effects on floors, it cannot see streets, water or slope | A second score, for coverage |
| Ranges by outcome and by third of the city | They were measured for places of about 70 ha and 10 ha only | The nearer size. For a site of several hundred hectares the range is probably too wide |
| A credit for a station on average floors | Nothing was agreed for tall floors | No credit there, and the page says so |
| Any site boundary | The drivers exist only inside the study areas, up to 25 km from the centre in the largest cities | The tool stops if more than half of a site lies outside |
