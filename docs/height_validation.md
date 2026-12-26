# How well the height model works

**Task 7 of the height model, part 2, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map.

*Sections 1 to 5 were written and committed before any of these tests was run.*

**The results are in [section 6](#6-the-results-in-short), and the ranges for the masterplan tool in [section 11](#11-the-range-for-the-masterplan-tool).** Two cities that played no part in the model, Hyderabad and Jakarta, were predicted afterwards: [how well that worked](two_new_cities.md#7-does-the-model-work-in-a-city-it-has-never-met).

**How the sources were read.** F = full text or data. E = abstract and an automatic extract of the text. A = abstract only.

## 1. The tests

The model is the one of [height_model.md](height_model.md) with the [published centres](published_centres.md): seven drivers, and never the height or density of a place or its surroundings. **Nothing in the model changes because of this task.** Only the ranges for the masterplan tool come out of it.

Every test uses sites of about 70 ha with at least 5 built hexagons, the size of a masterplan. **Average floors is the main outcome.** Tall floors and coverage of usable land stand beside it. We add floor area per usable land (average floors × coverage), because a masterplan needs it and its range cannot be worked out from the other two.

| Test | The equation is fitted on | It is checked on |
|---|---|---|
| **Unseen cities** | The other city sets | Each of the 21 city sets in turn (the four Dutch cities are one) |
| **Unseen regions** | The other world regions | Each of the seven regions in turn |
| **Recorded floors** | The other city sets | The eight cities with mostly recorded floors |
| **Recorded floors only** | The other seven of these eight | The same eight cities, so no estimated floor plays any part |
| **New neighbourhoods** | The other city sets | Sites mostly unbuilt in 2000 |

Leaving out whole groups in turn is the usual test for a model that will meet new ones ([Debray et al. 2013](https://scispace.com/papers/a-framework-for-developing-implementing-and-evaluating-3ht8yp5dgm), E). **One thing about each city is always known: its own average.** The tool has it for every city whose buildings are mapped. So the tests ask whether the model gets the differences inside a city right, not the height of the city.

**World regions** are the seven of the World Bank, read from the [countrycode package](https://cran.r-project.org/package=countrycode) (F, version 1.9.0):

| Region | City sets |
|---|---|
| East Asia and Pacific | Bangkok, Kuala Lumpur, Manila, Seoul, Singapore, Sydney, Tokyo |
| Europe and Central Asia | Dutch cities, London, Prague, Rome, Istanbul |
| Middle East, North Africa, Afghanistan and Pakistan | Cairo, Dubai, Riyadh |
| Latin America and Caribbean | Santiago, São Paulo |
| North America | New York, Houston |
| South Asia | Dhaka |
| Sub-Saharan Africa | Nairobi |

For Dhaka and Nairobi, leaving out the region is the same as leaving out the city.

**New neighbourhoods** are the sites where less than 35% of the ground covered by buildings in 2020 was already covered in 2000 (GHSL). This is the rule of [`transformation.py`](../pipeline/checks/transformation.py). A city set counts if it has at least 20 of them. Eleven do.

**Two simple rules** stand beside the model in every test:

1. **City average:** every site gets the average of its city.
2. **Distance alone:** the same equation with one driver, minutes by car to the nearest main centre.

## 2. The four scores

Each score is worked out per city set and then averaged, so that every set counts once.

| Score | What it is |
|---|---|
| **Typical error** | Half of the sites are closer than this: the middle value of the gap between expected and observed, in % of observed |
| **R²** | Share of the differences between the sites of a city that is explained, in logs. 0 = no better than the average of the city, 1 = perfect |
| **Slope** | Observed on expected, in logs, inside cities. 1 = the differences the model expects are right on average. Below 1 it exaggerates them, above 1 it understates them. With a 95% range from leaving out one city set at a time |
| **Inside the range** | Share of sites inside the 80% range, which always comes from other cities |

The slope inside cities can differ from 1 because the cities differ, not only because the model fits its own data too closely ([Wynants et al. 2018](https://scispace.com/papers/does-ignoring-clustering-in-multicenter-data-influence-the-1dhsfq83zi), E). The city average has no slope, because it expects no differences.

For new neighbourhoods we add the average of observed ÷ expected. It shows whether they are built taller or lower than the model expects.

## 3. The 80% range

**Three groups of sites.** In every city, the sites are ranked by their expected average floors and split into three equal groups: low, middle and high. Each group gets its own range, from the lowest to the highest tenth of observed ÷ expected. The same groups serve all outcomes. A separate range for each group is a published idea ([Boström and Johansson 2020](https://scispace.com/papers/mondrian-conformal-regressors-4fl3olhydi), E). So is letting every city count the same ([Dunn, Wasserman and Ramdas 2022](https://scispace.com/papers/distribution-free-prediction-sets-for-two-layer-hierarchical-ump9mchmwptn), E).

**Measured twice.** Once from all 21 city sets, once from the eight cities with recorded floors. Both use only cities that the equation has not seen. **The tool gets the wider of the two,** separately for every group and outcome. Wider means the larger ratio of top to bottom. The chosen range is taken whole, not mixed from the two.

**Checked in the same way.** For every city, both ranges are worked out again from the *other* cities, by equations that have seen neither. Then we count how many of its sites fall inside. In the test on unseen regions, whole regions are left out instead of cities, for the equation and for the range.

The simple rules get their own ranges in the same way. The city average has one group, because it expects the same everywhere. We show how wide each range is, since a rule can catch 80% of the sites simply by being vague.

**What the range does not promise.** It is right for the average city, not for every city. The one from the eight cities rests on seven at a time, so it is itself uncertain.

## 4. How the results will be read

| Question | Answer |
|---|---|
| **Does the model beat a simple rule?** | Yes, if its typical error is lower on average and in at least three quarters of the city sets (16 of 21, 6 of 8, 9 of 11) |
| **Does it travel to a new region?** | Yes, if it keeps at least three quarters of its gain in typical error over the city average |
| **Does it hold on real floors?** | Yes, if it beats the city average in the eight cities, by the rule above |
| **Is it fair?** | Yes, if the 95% range of the slope includes 1 |
| **Are new neighbourhoods different?** | Yes, if the 95% range of the average observed ÷ expected excludes 1 |
| **Does the range hold?** | Yes, if it contains at least 75% of the sites in all cities together, in the eight cities, and in each of the three groups. Above 85% it is wider than needed, which we say too |

**The model fails in a city** if one of these happens on average floors in the test on unseen cities:

- its typical error is not lower than that of the city average;
- it explains less than 10% of the differences (R² below 0.10, the limit of the first task);
- fewer than 65% of the sites lie inside the wider range.

**Whatever comes out, only the ranges are used.** No driver is added, removed or changed. If the wider range still misses too many sites, that is the result. It is not widened again, and no fourth group is added.

## 5. What was known before, and what the brief left open

**Already seen, with the published centres.** Unseen cities, average floors: typical error 20% (27% with the city average), R² 0.26, and a single 80% range from 0.69 to 1.38 times the expected value. That range held 80% of the sites on average, but 72% of the tenth with the most expected floors, 74% in the eight cities and 44% in Seoul. The highest *third* of sites was at 76%. New neighbourhoods were only seen with older models of floor area ([transformative_masterplans.md](transformative_masterplans.md)). Regions, and distance alone, were never run for height.

**Where the brief needed a choice:**

- **The 72% is for the highest tenth of sites, not the highest third.** Three groups may therefore not cure it. We show the highest tenth separately.
- **The new neighbourhoods are 1,126 sites, not 585.** The smaller number was counted with fewer cities.
- **"Only the cities with recorded floors"** can mean checked there, or also fitted there. We show both; the first is the main one, because it tests the equation that the tool will use.
- **"World region" was not defined.** We use the World Bank's list, so that nobody chose the groups to suit the result.

*Sections 6 to 14 were added after the tests, on the same day. No rule above was changed.*

## 6. The results in short

**Where the model fails: in Seoul, Istanbul, Singapore, Cairo and Prague, where height hardly follows distance to the main centre.**

1. **The model travels.** In cities and world regions it has not seen, its typical error on average floors is 20%, against 27% for the average of the city. It explains about a quarter of the differences inside a city. This also holds where floors are recorded.
2. **On average floors, distance to the main centre does nearly all of this.** Alone it has a typical error of 20.8%, against 20.3% for the whole model. The other six drivers clearly lower the error only for ground coverage. They still correct misses where they matter: where rail access is best, distance alone expects 8% too few floors, and the model is right on average.
3. **New neighbourhoods are the weakest test.** The model beats the city average in 8 of 11 city sets there, and 9 were needed. On average they have 11% more floors than expected. By our rule this is not a clear difference (−3 to +27%), but they do look taller than older places in similar locations ([section 10](#10-new-neighbourhoods)).
4. **The new 80% range holds in the eight cities with recorded floors:** 79% of the sites are inside, against 73% with the old one. It is still too narrow for new neighbourhoods on coverage (72% inside) and floor area (74%).
5. **Nothing changes in the model.** The masterplan tool gets the ranges of section 11.

## 7. The scores

**Average floors, the main outcome**

| Test | Typical error: model | Distance alone | City average | R²: model | Distance alone | Slope of the model | Inside the 80% range | Sites (city sets) |
|---|---|---|---|---|---|---|---|---|
| Unseen cities | **20.3%** | 20.8% | 27.2% | 0.26 | 0.22 | 0.97 (0.80 to 1.14) | 85% | 23,191 (21) |
| Unseen regions | **20.2%** | 20.7% | 27.2% | 0.26 | 0.23 | 0.92 (0.77 to 1.08) | 86% | 23,191 (21) |
| Recorded floors | **23.9%** | 25.0% | 30.3% | 0.26 | 0.20 | 1.02 (0.63 to 1.42) | 79% | 7,295 (8) |
| Recorded floors only | **23.7%** | 24.9% | 30.3% | 0.24 | 0.20 | 0.88 (0.54 to 1.22) | 80% | 7,295 (8) |
| New neighbourhoods | **20.0%** | 20.2% | 27.6% | −0.42 | −0.45 | 0.95 (0.28 to 1.61) | 81% | 1,050 (11) |

"Inside the 80% range" uses the wider of the two ranges. The R² of the city average is zero or slightly below.

**Tall floors**

| Test | Typical error: model | Distance alone | City average | R²: model | Distance alone | Slope of the model | Inside the 80% range |
|---|---|---|---|---|---|---|---|
| Unseen cities | **51.6%** | 52.7% | 67.6% | 0.12 | 0.08 | 1.09 (0.86 to 1.32) | 80% |
| Unseen regions | **51.1%** | 52.5% | 67.6% | 0.11 | 0.08 | 1.02 (0.79 to 1.26) | 80% |
| Recorded floors | **42.4%** | 44.0% | 51.2% | 0.11 | 0.07 | 0.88 (0.48 to 1.29) | 83% |
| Recorded floors only | **43.9%** | 44.8% | 51.2% | 0.07 | 0.06 | 0.86 (0.42 to 1.30) | 78% |
| New neighbourhoods | **46.9%** | 51.3% | 83.6% | −0.61 | −0.85 | 1.01 (0.51 to 1.51) | 79% |

**Coverage of usable land**

| Test | Typical error: model | Distance alone | City average | R²: model | Distance alone | Slope of the model | Inside the 80% range |
|---|---|---|---|---|---|---|---|
| Unseen cities | **20.5%** | 21.7% | 23.4% | 0.15 | 0.07 | 0.80 (0.48 to 1.12) | 80% |
| Unseen regions | **19.9%** | 21.7% | 23.4% | 0.17 | 0.08 | 0.82 (0.54 to 1.10) | 80% |
| Recorded floors | **19.9%** | 20.3% | 22.8% | 0.08 | 0.10 | 0.68 (0.17 to 1.20) | 82% |
| Recorded floors only | **19.0%** | 20.4% | 22.8% | 0.12 | 0.08 | 0.74 (0.24 to 1.24) | 79% |
| New neighbourhoods | **29.1%** | 28.8% | 37.6% | −1.01 | −1.02 | 0.47 (0.16 to 0.78) | **72%** |

**Floor area per usable land**

| Test | Typical error: model | Distance alone | City average | R²: model | Distance alone | Slope of the model | Inside the 80% range |
|---|---|---|---|---|---|---|---|
| Unseen cities | **30.0%** | 30.4% | 38.1% | 0.28 | 0.21 | 0.92 (0.73 to 1.11) | 81% |
| Unseen regions | **29.9%** | 30.3% | 38.1% | 0.27 | 0.21 | 0.89 (0.71 to 1.08) | 82% |
| Recorded floors | **31.4%** | 32.5% | 42.3% | 0.28 | 0.21 | 0.94 (0.54 to 1.34) | 80% |
| Recorded floors only | **30.9%** | 32.9% | 42.3% | 0.27 | 0.18 | 0.84 (0.52 to 1.17) | 80% |
| New neighbourhoods | **34.2%** | 32.7% | 48.8% | −0.50 | −0.41 | 0.69 (−0.03 to 1.41) | **74%** |

## 8. Read by the rules of section 4

| Question | Average floors | Tall floors | Coverage | Floor area |
|---|---|---|---|---|
| Better than the city average, in unseen cities? (16 of 21 needed) | Yes, 18 | Yes, 19 | Yes, 18 | Yes, 18 |
| **Better than distance alone, in unseen cities?** (16 of 21 needed) | **No, 14** | **No, 13** | Yes, 16 | **No, 12** |
| Does it travel to a new region? | Yes | Yes | Yes | Yes |
| Does it hold on real floors? (6 of 8 needed) | Yes, 6 | Yes, 6 | Yes, 6 | Yes, 6 |
| Is it fair, in unseen cities? | Yes | Yes | Yes | Yes |
| Does the range hold: all cities, the eight, the three groups? | Yes | Yes | Yes | Yes |
| *New neighbourhoods:* better than the city average? (9 of 11 needed) | **No, 8** | Yes, 9 | **No, 7** | **No, 8** |
| *New neighbourhoods:* observed ÷ expected | 1.11 (0.97 to 1.27), not clearly different | 0.94 (0.74 to 1.21), not clearly different | 0.95 (0.82 to 1.10), not clearly different | 1.05 (0.88 to 1.25), not clearly different |
| *New neighbourhoods:* is it fair? | Yes | Yes | **No,** it exaggerates the differences | Yes |

**In new regions the model loses nothing.** It keeps 101 to 120% of its gain over the city average. So its effects are not the habit of one region.

**The range is not much narrower than with the city average.** On average floors its top is 2.3 times its bottom, against 2.7. Most of what makes one site taller than another is not in our seven drivers. Planning rules are a likely part of it, as the [test in New York](zoning_new_york.md) suggests.

### What the other six drivers are for

*Looked at after the result.* A typical error is an average over all sites, and most sites are not next to a station or on a slope. So we looked at the fifth of the sites of each city with the most of each driver. The figures say how far observed values lie above (+) or below (−) expected ones, against the average site of the city, in cities the equation has not seen:

| The fifth of sites with | Outcome | Distance alone | The model |
|---|---|---|---|
| the best rail access | Average floors | +8% | 0% |
| the best rail access | Tall floors | +20% | +5% |
| the closest tram stops | Average floors | +7% | +2% |
| the most street junctions | Coverage | +18% | +4% |
| the steepest land | Coverage | −9% | 0% |

So the six drivers remove misses at the places that a masterplan is about. That is a description of today's cities. It does not show that a new station would add floors ([timing test](height_timing.md)).

## 9. Where it fails

Average floors in cities the equation has not seen, weakest first. **Bold: a limit of section 4 is broken.**

| City | Typical error: model | City average | R² of the model | Inside the range | *Explained by distance alone, fitted in the city itself* |
|---|---|---|---|---|---|
| **Istanbul** | **22%** | 21% | **−0.09** | 78% | *2%* |
| **Cairo** | 23% | 23% | **−0.03** | 83% | *10%* |
| **Seoul** | **35%** | 33% | **−0.01** | **51%** | *1%* |
| **Prague** | 22% | 25% | **0.04** | 76% | *8%* |
| **Singapore** | **31%** | 30% | **0.09** | 68% | *3%* |
| Houston | 22% | 25% | 0.13 | 92% | *20%* |
| Dhaka | 17% | 25% | 0.20 | 96% | *32%* |
| Dubai | 28% | 38% | 0.20 | 75% | *26%* |
| Sydney | 18% | 26% | 0.21 | 90% | *16%* |
| Utrecht | 16% | 19% | 0.25 | 95% | *18%* |
| Riyadh | 14% | 14% | 0.28 | 98% | *29%* |
| Nairobi | 23% | 35% | 0.32 | 87% | *54%* |
| São Paulo | 15% | 21% | 0.34 | 92% | *36%* |
| New York | 31% | 45% | 0.34 | 75% | *55%* |
| Santiago | 16% | 26% | 0.37 | 90% | *35%* |
| Rotterdam | 14% | 18% | 0.39 | 85% | *31%* |
| Kuala Lumpur | 19% | 30% | 0.39 | 85% | *35%* |
| Bangkok | 11% | 19% | 0.40 | 98% | *40%* |
| Tokyo | 16% | 28% | 0.42 | 90% | *39%* |
| The Hague | 26% | 35% | 0.43 | 76% | *54%* |
| Rome | 21% | 30% | 0.47 | 86% | *50%* |
| London | 13% | 26% | 0.48 | 97% | *51%* |
| Manila | 12% | 24% | 0.49 | 96% | *49%* |
| Amsterdam | 17% | 28% | 0.52 | 90% | *57%* |

Riyadh and Cairo beat the city average only just, by 0.2 and 0.6 points.

**Why these five?** *Looked at after the result.* The last column shows how much distance explains when the equation is fitted on the city itself: 1 to 10% in the five, 16 to 57% in the other 19. So the problem is not that the effect of distance is borrowed from other cities. In these five, height hardly follows it at all. In Prague and Singapore, the tallest tenth of the sites is not even closer to a main centre than the others (15.6 against 14.9 minutes, and 15.9 against 14.8). In Seoul it hardly is (16.2 against 16.7).

**A likely reason, which we have not tested,** is planned housing estates away from the centre. [More than half of Seoul's population](https://scispace.com/papers/from-i-zeilenbau-i-slabs-to-community-building-clusters-the-32mrg8h4) (A) lives in mass housing estates, and around 1990 so did [more than 40% of Prague's](https://scispace.com/papers/long-term-development-and-current-socio-spatial-4l7l28buzd) (A). Across Europe, such estates were often [built on the edge of the city on purpose](https://scispace.com/papers/large-housing-estates-in-european-cities-an-historical-note-2ujjdgdoor) (A). In Russian cities, where land had no price, [density even rose away from the centre](https://scispace.com/papers/cities-without-land-markets-location-and-land-use-in-the-zdujfzp29q) (A).

**Distance still shapes cities in general.** Population density falls from the centre [in all of 192 cities studied](https://scispace.com/papers/testing-the-monocentric-standard-urban-model-in-a-global-p4corh4m7pg5) (A). The height of buildings need not follow.

**No driver is added for them.** The list is closed, and a rule for single cities would not travel.

## 10. New neighbourhoods

1,126 sites were mostly unbuilt in 2000. 1,050 of them lie in the 11 city sets that have at least 20. **87% of these are in six cities:** Riyadh, Bangkok, Cairo, Santiago, Kuala Lumpur and Dubai.

- **By our rule they are not clearly different.** Observed values are 11% above expected ones on average floors (−3 to +27%), 5% below on coverage (−18 to +10%) and 5% above on floor area (−12 to +25%).
- **But they look taller than older places in similar locations.** *Looked at after the result.* The usual site lies a little below its expected value, because tall sites pull the average up (section 13). Against the other sites of the same cities, new neighbourhoods have **17% more average floors** (+2 to +33%), in 9 of 11 city sets. On floor area it is +16%, which is not clear (−4 to +41%). So the expected value may be low for a new neighbourhood. The brief says not to change the model for this, and we do not.
- **It is off for whole cities.** New neighbourhoods have 85% more floors than expected in Istanbul, 22% more in Seoul and 20% more in Cairo, but 15% fewer in Dubai. That is why R² is below zero.
- **Between the new neighbourhoods of one city** it explains 16% of the differences in average floors, once their own average is known. *Looked at after the result.*

**For a masterplan this is the test that counts most, and the weakest result.** The expected value is a starting point for a new neighbourhood, not a forecast for one site.

## 11. The range for the masterplan tool

**Does it hold?** Average floors, share of sites inside a range that comes from other cities:

| Sites | The old way: one range | Three groups, all cities | Three groups, eight cities | **The wider of the two** |
|---|---|---|---|---|
| All cities | 80% | 80% | 85% | **85%** |
| The eight with recorded floors | 73% | 72% | 79% | **79%** |
| The other 16 | 84% | 84% | 88% | **89%** |
| Low expected floors | 82% | 80% | 89% | **89%** |
| Middle | 82% | 80% | 87% | **87%** |
| High expected floors | 76% | 80% | 78% | **80%** |
| The highest tenth | 72% | 75% | 73% | **75%** |

- **The two steps do different things.** The groups help where expected floors are high (76 to 80%). The eight cities help where floors are recorded (72 to 79%).
- **For low and middle expected floors it is now wider than needed** (89 and 87%), probably because most cities have estimated floors, which differ less than real ones.
- **The very highest sites are still not fully covered:** 15% of the highest tenth are taller than the range, and 10% should be.
- The three other outcomes hold as well: 80% for tall floors, 80% for coverage and 81% for floor area in all cities, and 80 to 83% in the eight.

**The ranges,** for a site of 70 ha, as a multiple of the expected value. The one in bold is the wider and goes to the tool:

| Outcome | Expected floors | From all cities | From the eight cities |
|---|---|---|---|
| **Average floors** | low | 0.71 to 1.37 | **0.64 to 1.56** |
| | middle | 0.70 to 1.38 | **0.66 to 1.49** |
| | high | **0.66 to 1.40** | 0.65 to 1.35 |
| Tall floors | low | 0.45 to 1.66 | **0.46 to 1.92** |
| | middle | **0.43 to 1.69** | 0.50 to 1.74 |
| | high | **0.40 to 2.00** | 0.47 to 1.61 |
| Coverage of usable land | low | **0.64 to 1.46** | 0.69 to 1.55 |
| | middle | **0.65 to 1.37** | 0.66 to 1.29 |
| | high | **0.64 to 1.36** | 0.67 to 1.39 |
| Floor area per usable land | low | 0.53 to 1.65 | **0.52 to 1.72** |
| | middle | 0.53 to 1.54 | **0.52 to 1.55** |
| | high | **0.50 to 1.52** | 0.52 to 1.52 |

*Low, middle and high are thirds of the sites of a city, by expected average floors.* **Example:** if the tool expects 8 average floors on a site in the highest third of its city, the range is 5.3 to 11.2 floors. Before, it was 5.5 to 11.0.

The ranges for a single hexagon (9 ha) are wider. All are in [`pipeline/height_ranges.csv`](../pipeline/height_ranges.csv).

**Where it does not hold: new neighbourhoods on coverage (72% inside) and floor area (74%).** By section 4 the range is not widened for this. The tool has to say it beside the result.

## 12. What this means for a masterplan

- **The expected value says what is usual at this distance from a main centre, in this city.** Stations, streets, water, parks and slope fine-tune it.
- **A site can still differ a lot.** Half of the sites are more than 20% off, and 15 to 21% lie outside the range.
- **In the five cities of section 9 the expected value is worth little more than the average of the city.** The same check can be run in any city with mapped buildings, so the tool could show for every city how well the model works there. *Decided on 24 December 2026: the [masterplan tool](masterplan_tool.md#where-the-model-works) does.*

## 13. Limits

- **Every test gives a city its own average.** In a new city this average comes from the mapped buildings. If many are missing, it is off, and no score here shows it.
- **Estimated floors flatter the scores.** They differ less than real ones. In the eight cities with recorded floors the typical error is 24%, not 20%.
- **The eight cities are few,** and mostly rich. The range they give is itself uncertain.
- **The expected value is an average, not a middle value.** The average of a city is set by its floor area, so tall sites weigh more. The usual site lies about 5% below its expected value on average floors, and 9% below on floor area. The ranges take this into account.
- **The sites are hexagons of 70 ha, not real masterplans.** Real ones come in task 10.

**Against the brief:** its 74% for the eight cities is 73% here, because the range is now also taken from equations that have not seen the city. The other points are in section 5.

## 14. Checks, and how to repeat it

- **Separate code gives the same figures** for all four outcomes and all five tests: typical error, R² and share of sites inside the range, for the model and for distance alone. It also gives the ranges of section 11, and the slopes of average floors, coverage and floor area.
- From `pipeline/`: `python3 checks/height_validation.py tests`, then `ranges` and `why` (about a minute each). The scores are in `data/out/height_validation*.csv`, by city as well.
