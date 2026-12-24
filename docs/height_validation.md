# How well the height model works

**Task 7 of the height model, part 2, 24 December 2026.** On branch `claude/height-drivers`. It changes neither the live model, v2.1.1, nor the map.

*Sections 1 to 5 were written and committed before any of these tests was run.*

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
