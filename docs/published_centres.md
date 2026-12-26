# Published business centres as main centres

**Task 5c of the height model, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map, nor any study area.

*Sections 1 to 5 were written and committed before any travel time was calculated and before any fit.*

**How the sources were read.** F = full text or data. A = abstract only.

## 1. Why, and what we have already seen

Minutes to the main centre is one of the seven drivers of the [height model](height_model.md). Most of our main centres are historic squares, and in several cities business has moved. Our own rule for finding the business centre [failed its test by one city](main_centres.md). It is dropped, and so is the idea of testing it on 107 other cities.

**The decision:** use the [prime locations](https://github.com/Ahlfeldt/AABPL-toolkit) of Ahlfeldt, Albers and Behrens (F). These are very dense clusters of business services. The authors [offer them](https://raw.githubusercontent.com/Ahlfeldt/AABPL-toolkit/main/AABPL-paper.pdf) (F) as a better measure of a city's centre than its geographic centre, its historic centre or its town hall, and their own estimates for American cities use the distance to the nearest one. They are found by counting firms, weighted by estimated jobs. Building heights play no part in finding them.

**What we had seen before writing this page**
- The effects of all seven drivers with the present centres ([height model, section 6](height_model.md#6-the-effects)).
- How far the present centres lie from the prime locations, and the places our own rule found.
- Where every prime location lies. This was needed to write the rule in section 2.

**The idea is not entirely new to these data.** Something similar was tried three times:

| When | What was tried | Result |
|---|---|---|
| [Version 0.7](accuracy_review_v1.md) | Distance to the nearest business cluster, found from Overture places. Floor area, seven cities | R² rose by 0 to 0.04. Not adopted |
| [Version 2.1](methodology.md), live today | Distance to the nearest secondary centre, found from workplaces and amenities. Floor area, the same 24 cities | 2 km instead of 4 goes with +6% (3 to 10), in 22 of 24 cities. In the live model |
| [Task 1](height_drivers.md) of the height model | The same secondary centres, added once beside the minutes, to trace the station effect. Only the effect of the station was read | Not in the list of drivers |

No minutes to a prime location had been calculated, and no height model had been fitted with another main centre.

## 2. The rule

1. **Which centres.** In the 18 covered cities, the published prime locations (commit `05c4b40`). Cairo, Dhaka, The Hague, Nairobi, Prague and Rome keep the present centre of `config.py`. All 24 cities stay in the model.
2. **The middle** of a prime location is the centroid of its outline. In every case here it lies inside the outline.
3. **Left out:** a prime location whose middle is not in the study area of its own city. Rotterdam and The Hague share one study area, in which every hexagon belongs to the nearer of the two present centres. There, a city's study area means its own hexagons.
4. **Nearest** means the fewest minutes by car, for every hexagon separately, to the middle of any prime location of the city that is not left out.
5. **Largest** means the first in the authors' own ranking by jobs, among those not left out.
6. **Minutes** are calculated as today: same roads, same speeds, two minutes to and two from the car. They enter the equation as a logarithm and in place only. Minutes to the present centre are calculated again in the same run and must equal the stored ones.

**What does not change:** the study areas, the live model, the map, `config.py`, the closed list of drivers, the labels, and the credit of a new station (0 to +12% on average floors, nothing on coverage).

**What the rule leaves out.** The 18 cities have 42 prime locations, and 41 are used.

| Prime location | Why it is left out |
|---|---|
| Rotterdam's second (2.8% of the jobs of this kind) | It lies in The Hague, 1.4 km from our present centre there |

One more is not used, because it is not published as New York's: Newark is a city of its own in the data, and one of its four prime locations lies inside the study area of New York.

**Where the brief and the data do not fit.** The brief counts The Hague as not covered, and so did [our own page](height_model.md#10-the-main-centres). In fact the data treat Rotterdam and The Hague as one city, and its second prime location is in The Hague. We follow the brief here: The Hague keeps its present centre. A rule that would settle both cases is "every published prime location inside the study area counts, whichever city it was published for". Its result is reported beside the main figure and decides nothing.

## 3. What is reported, and how it will be read

**Side by side:** the effects of all seven drivers on average floors, tall floors and coverage, with the present and with the new centres.

- **Main figure:** minutes to the nearest prime location.
- **Other choices.** The [five so far](height_model.md#3-how-the-rest-is-measured-and-what-counts-as-good) are recorded floors only, equal weight for every city, Poisson, without the wider area, and access to jobs instead of minutes. Three more join them:
  1. the largest prime location instead of the nearest;
  2. the present centres in all cities;
  3. the 18 covered cities only (16 city groups).
- **A driver passes, or is borderline, only if all eight point the same way.** This holds for all seven drivers, because they share one equation.
- The labels, the minimum number of cities and the two extra conditions for tall floors stay as they are.
- **Which centre fits better decides nothing.** We report how well both predict, and that is all.

**Reading the difference between the two.** A historic centre cannot be flattered by today's offices, but it measures closeness less well where business has moved. A business centre is the opposite. So the comparison alone cannot tell which figure is right.

| Effect of minutes with the new centres, compared with the present ones (in logs) | What we will say |
|---|---|
| More than a third larger | Either the new centres measure closeness better, or closeness is flattered. Section 4 has to tell |
| Between three quarters and four thirds | The choice of centre matters little for this effect |
| Less than three quarters, or the label is lost | The result depends on which centre is meant |

## 4. Is closeness flattered?

Offices cluster where buildings are tall. It also works the other way: in Chinese cities, new skyscrapers [helped new subcentres to form](https://scispace.com/papers/reshaping-the-city-does-the-skyscraper-cause-the-formation-kznp65dm9rq9) (A). So a centre found by counting offices may be chosen partly for its height, and closeness then looks more important than it is.

**4a. Without the middle.** The fit is repeated without the places within 2 km (straight line) of the middle of any main centre in use. In the six cities without a published centre, that is the present one. The surroundings and the wider area of the remaining places are still measured on all places. It is judged for each outcome on all cities; for tall floors the eight cities with recorded floors are shown beside it.
- The effect **remains** if at least three quarters of it are left (in logs) and its 95% range excludes zero.
- If it does not, we say that closeness matters mainly next to the centre itself, and that we cannot tell for sites further out.

**4b. Made-up data.** The design was [committed in task 5b](main_centres.md#5-is-closeness-to-the-business-centre-flattered) and is used unchanged, for average floors:
- Every round draws hidden causes and gives every place its height *before* the centre plays a role: the hidden causes plus the effects of the other six drivers, which stay where they are. Hidden causes have the size and the pattern in space of the real errors.
- The centre is placed in the **tallest area** of the city: the 70 ha area with the highest average before the centre, among those with at least five built hexagons. There is one centre per city.
- The minutes to it are calculated on the real roads.
- The true effect of 20 instead of 30 minutes is **zero** in one set of 300 rounds and **+10%** in another. Both use the same draws, and the effects differ between cities as much as in the fitted model.
- The equation is fitted as if nothing were known.

**The limits, set in the brief.** If the average error is above **2 points** with a true effect of zero, or above **2.5 points** with +10%, minutes to the main centre are reported as a **description and not as an effect**:
- we say "places closer to a main centre are taller", never that being closer makes them taller;
- the driver stays in the equation, because the list is closed and because a site has to be compared with places at a similar distance;
- a plan gets no credit for making a place closer to a centre.

**Beside it, without a say in the verdict**
- *The same rounds with the centres where they really are,* so that hidden causes fall independently of them. This shows what the equation does when nothing is flattered.
- *The same rounds with as many centres as the city really has* (one to five). The first goes to the tallest area, the next to the tallest area at least 2 km from those already placed, and so on. This is closer to the measure we use, the nearest of several.
- *All of these fitted without the places within 2 km of the made-up centres,* to see whether test 4a would notice the problem.
- *How tall the areas of the real centres are* among the areas of their city, next to the same figure for the made-up ones. This shows how far-fetched the made-up case is.

## 5. What is not used

- **No height, floor area or building volume** to place a centre.
- **No satellite embeddings,** neither as a driver nor to place a centre. They describe what is already built, so a centre found with them would tend to be a tall, dense place. That is the result the model has to explain.

---

*Everything below was written after the travel times were calculated and the model was fitted.*

## 6. The results in short

1. **With the published centres, closeness goes with taller buildings more clearly.** Places 20 instead of 30 minutes from a main centre are 13% taller on average floors (9 to 17; 20 of 21 cities agree). If every published centre in the study area counted, also those of The Hague and Newark, it would be 12% (7 to 17). With the present centres it was 9% (4 to 15; 17 of 21).
2. **It is a description, not an effect.** In made-up cities whose centre stands in the tallest area, the equation finds +4.6% where the truth is zero and +15.1% where it is +10%. Both errors are above the limits of section 4.
3. **The gain from 9 to 13% proves nothing.** It is 4 points, and in the made-up cities flattery alone adds about 5. So we cannot say that the new centres measure closeness better.
4. **The other six drivers hardly move.** One label changes: the rail station on coverage goes from "fails" to "borderline". It still gets no credit.
5. **For a masterplan,** closeness helps to say what is usual at a site. A plan gets no credit for shortening the trip to a centre. The credit of a new station does not change.

## 7. Present and new centres side by side

*Present* means the centres of `config.py` in all 24 cities. *New* means the rule of section 2. Every cell gives the effect with its 95% range, then the cities that agree on the direction.

**Average floors, the main outcome**

| Driver | Present centres | New centres | Label |
|---|---|---|---|
| **20 minutes from a main centre instead of 30** | +9% (+4 to +15); 17 of 21 | **+13% (+9 to +17); 20 of 21** | passes, as a description |
| Rail station at 400 m that reaches 40 others | +20% (+15 to +25); 20 of 21 | +20% (+15 to +25); 20 of 21 | passes |
| Tram stop at 400 m | +23% (+13 to +35); 12 of 17 | +24% (+14 to +35); 13 of 17 | borderline |
| 50% more street junctions | −1% (−2 to 0); 14 of 21 | −1% (−2 to 0); 14 of 21 | fails |
| Water at 400 m instead of 2 km | +4% (0 to +8); 10 of 21 | +4% (0 to +8); 10 of 21 | fails |
| Park at 400 m instead of 2 km | +1% (−2 to +3); 16 of 21 | +1% (−2 to +3); 17 of 21 | fails |
| Slope of 10% instead of 2% | 0% (−4 to +4); 9 of 21 | 0% (−4 to +4); 12 of 21 | fails |

**Tall floors.** The eight cities with mostly recorded floors are the main figure.

| Driver | Eight cities, present | Eight cities, new | All cities, present | All cities, new | Label |
|---|---|---|---|---|---|
| **20 minutes from a main centre instead of 30** | +9% (−8 to +29) | **+16% (+3 to +32)** | +18% (+9 to +28); 17 of 21 | +24% (+16 to +32); 20 of 21 | passes, as a description |
| Rail station | +32% (+20 to +45) | +32% (+20 to +46) | +39% (+29 to +49); 18 of 21 | +39% (+30 to +49); 18 of 21 | passes |
| Tram stop | +46% (+20 to +77) | +46% (+20 to +77) | +37% (+21 to +55); 13 of 17 | +38% (+22 to +55); 13 of 17 | borderline |
| Street junctions | +1% (−2 to +3) | +1% (−2 to +3) | 0% (−1 to +1); 10 of 21 | 0% (−1 to +1); 11 of 21 | fails |
| Water | +7% (−2 to +16) | +7% (−2 to +16) | +5% (−1 to +10); 12 of 21 | +5% (−1 to +11); 12 of 21 | fails |
| Park | +2% (−2 to +6) | +2% (−2 to +6) | 0% (−3 to +4); 14 of 21 | +1% (−3 to +4); 16 of 21 | fails |
| Slope | −4% (−16 to +9) | −4% (−15 to +8) | 0% (−7 to +6); 11 of 21 | 0% (−6 to +7); 11 of 21 | fails |

**Coverage of usable land**

| Driver | Present centres | New centres | Label |
|---|---|---|---|
| **20 minutes from a main centre instead of 30** | +9% (+4 to +14); 18 of 21 | **+10% (+5 to +16); 18 of 21** | passes, as a description |
| Street junctions | +8% (+6 to +11); 20 of 21 | +8% (+6 to +11); 20 of 21 | passes |
| Rail station | +7% (+3 to +12); 14 of 21 | +7% (+3 to +12); 15 of 21 | fails → **borderline** |
| Tram stop | +16% (+9 to +24); 13 of 17 | +16% (+9 to +24); 13 of 17 | borderline |
| Water | −7% (−13 to −1); 15 of 21 | −7% (−13 to −1); 15 of 21 | borderline |
| Slope * | −9% (−15 to −2); 16 of 21 | −9% (−15 to −2); 16 of 21 | borderline |
| Park | 0% (−3 to +2); 9 of 21 | 0% (−3 to +3); 8 of 21 | fails |

*\* Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, point the other way, with the present and with the new centres.*

**The other choices.** All eight point the same way for minutes, on all three outcomes.

| 20 minutes instead of 30 | Average floors | Tall floors | Coverage |
|---|---|---|---|
| **Main figure, all cities** | **+13%** | **+24%** | **+10%** |
| Recorded floors only (eight cities) | +11% | +16% | +9% |
| Every city counts the same | +13% | +24% | +11% |
| Poisson | +18% | +38% | +9% |
| Without the wider area | +14% | +24% | +11% |
| Access to jobs instead: twice the jobs in reach | +19% | +31% | +22% |
| The largest prime location instead of the nearest | +12% | +22% | +9% |
| Present centres in all cities | +9% | +18% | +9% |
| The 18 covered cities only | +13% | +24% | +8% |

Judged on its own by the full rule, access to jobs passes on average and on tall floors and fails on coverage (13 of 21 cities), as before.

**If every published centre in the study area counted,** The Hague would use the prime location published for Rotterdam, and New York also the one of Newark. Closeness would go with +12% (+7 to +17) on average floors and +10% (+5 to +15) on coverage. On tall floors in the eight cities it would be +13%, with a range that just includes zero (−0.2 to +28).

## 8. How the two are read

| | New effect, compared with the present one (in logs) | By section 3 |
|---|---|---|
| Average floors | 1.38 times | More than a third larger: either the new centres measure closeness better, or closeness is flattered |
| Tall floors | 1.75 times in the eight cities, 1.29 in all | The same for the main figure |
| Coverage | 1.13 times | The choice of centre matters little |

Section 9 has to tell which of the two it is. It cannot rule out flattery: on average floors, flattery of the size found there is enough to explain the whole difference.

**Both errors are known from research.** If the centre is put in the wrong place, the fall in density with distance comes out [too weak](https://scispace.com/papers/population-density-gradients-and-urbanisation-measurement-36hil0avmp) (A). So +9% may be too low. If the centre is picked by its offices, closeness can come out too strong, as section 9 shows. So +13% may be too high.

**Other studies point the same way.** In 62 large metropolitan areas, the density of jobs goes with the distance to the [nearest subcentre as well as to the traditional centre](https://scispace.com/papers/employment-densities-spatial-autocorrelation-and-subcenters-5at4uershr) (A). In Addis Ababa, a city outside our list, [buildings get much lower](https://scispace.com/papers/testing-the-gradient-predictions-of-the-monocentric-city-ri6m9mufuv) (A) away from the centre.

**How much the minutes change.** In Manila, Istanbul and Seoul, half of the built places get a time that differs by more than 5 minutes. In Sydney, Dubai, Riyadh, Bangkok, Houston, São Paulo and Utrecht it is a fifth to almost a half, in Amsterdam and New York 11 to 14%. In the other 12 cities that is true of fewer than 1 place in 100. In Dubai the median time falls from 23 to 15 minutes, because the nearest of four centres counts.

**Which city points the other way?** On average floors only Prague. With the present centres it was Seoul, Prague, Riyadh and Istanbul.

**How well both predict** sites of about 70 ha in cities the equation has not seen. This decides nothing.

| | Average floors | Tall floors | Coverage |
|---|---|---|---|
| Differences within a city explained (R²), present → new | 22% → 26% | 8% → 12% | 15% → 15% |
| Typical error | 21% → 20% | 53% → 52% | 20% → 20% |
| 80% range, times the expected value | 0.68 to 1.39 → 0.69 to 1.38 | 0.42 to 1.78 → 0.43 to 1.78 | 0.64 to 1.39, both |

## 9. Is closeness flattered? Yes, beyond the limits

**9a. Without the middle.** Leaving out the 4,731 places within 2 km of a centre in use (3% of all) hardly weakens closeness.

| | All places | Without the middle | Part that is left (in logs) |
|---|---|---|---|
| Average floors | +13% (+9 to +17) | +11% (+8 to +15) | 87%: **remains** |
| Tall floors | +24% (+16 to +32) | +21% (+14 to +29) | 91%: **remains** |
| Tall floors, eight cities | +16% (+3 to +32) | +15% (+2 to +29) | 90%: **remains** |
| Coverage | +10% (+5 to +16) | +10% (+5 to +16) | 102%: **remains** |

So closeness does not only matter next to the centre itself.

**9b. Made-up data,** 300 rounds each, average floors. The table shows what the equation finds on average.

| Where the centre stands | True effect 0 | True effect +10% | The 95% range contains the truth |
|---|---|---|---|
| Where the real ones are | −0.1% | +9.9% | in 95% of the rounds |
| **One per city, in its tallest area** (this decides) | **+4.6%** (limit +2) | **+15.1%** (limit +12.5) | in 40% |
| As many as the city has, in its tallest areas | +6.2% | +16.9% | in 13% |

**The verdict: minutes to the main centre are a description, not an effect.** This holds for all three outcomes. We say "places closer to a main centre are taller", never that being closer makes them taller.

**What stands beside it, without a say in the verdict**

- **The equation itself is sound.** With the centres where they really are, it returns the truth. The error comes only from where the centre is put.
- **Test 9a would not have noticed.** The same step in the made-up cities still finds +3.2% where the truth is zero, and +13.6% where it is +10%.
- **The made-up case is more extreme than reality, but not by far.** On a scale from 0 for the lowest area of a city to 100 for the tallest, the areas of our 47 real centres stand at 93 on average, and 85% of them are in the tallest tenth. A centre placed for its height stands at 99 to 100. In made-up cities where nothing is flattered, the real centres would stand at 68 without an effect and at 83 with +10%.
- **The present centres are not free of the problem.** Their areas stand at 90 on average, and two-thirds are in the tallest tenth.

*Looked at after the result, so it changes nothing:*

- **Flattery alone does not explain what we see.** None of the 300 rounds with a true effect of zero reaches the +13% we measure. The highest finds +10.2% with one centre and +11.5% with several.
- **But the size cannot be trusted.** Without the middle, 87% of the effect is left on average floors. In made-up cities without flattery it is 95 to 105%, with flattery 82 to 94% (nine rounds in ten). So either there is some flattery, or closeness counts more near the centre. We cannot tell which.

## 10. What it means for a masterplan

- **Closeness stays a condition of the site.** It can be a step from the average of the city to what is usual at the site, worded as "places this close to a business centre are usually this much taller".
- **No credit for shortening the trip.** A new road or bridge that brings the site closer to a centre adds nothing to the expected height. The brief already gives no credit for being close to one.
- **A new station keeps its credit:** 0 to +12% on average floors, +6% in the central figure, nothing on coverage, always next to the result without it. The effect we measure for a station is the same with both sets of centres.
- **A plan that becomes a centre itself** is not covered by this. That stays a scenario of its own.

## 11. Does anything else in the height model change?

- **One label:** the rail station on coverage, from "fails" (14 of 21 cities) to "borderline" (15 of 21).
- **No single city decides the result.** Without any one city, closeness on average floors stays between +12.6 and +14.5%, and the station between +19.1 and +21.5%.
- **History.** With the land built over in 1975 held constant, 103% of the station effect on average floors is left, as before.
- **The 80% range still holds:** 80% of the sites fall inside it on all three outcomes. As before it is too narrow in Seoul (44% on average floors) and for the tenth of sites with the most expected floors (72%).
- **A new city.** Closeness on average floors can be expected between 0 and +29% (before: −7 to +30%).

`pipeline/height_coefficients.csv` now holds the results with the new centres. Its column "read as" says "description" for minutes and "effect" for the other drivers that pass.

## 12. Limits, and where this differs from the brief

- **The Hague is covered after all,** as part of Rotterdam (section 2). The brief and our own page said it was not. We followed the brief. Changing this would move the main figure from +13 to +12%, together with Newark. **Decided on 24 December 2026:** the rule stays as committed, and the +12% is reported beside the main figure.
- **The published list is short.** It has one to five centres per city. Canary Wharf in London (its station is 3.7 km from the nearest outline), Shinjuku in Tokyo (3.3 km) and the King Abdullah Financial District in Riyadh (6.7 km) are not on it. For a site next to one of them, minutes to the nearest centre say too little. [Smaller centres](smaller_centres.md) shows which of the three our own list finds. **Decided on 24 December 2026:** in the masterplan tool, the user can add a missing centre and sees the result with and without it.
- **Two kinds of centre stand side by side:** published business centres in 18 cities, the present ones in six. With the 18 cities alone closeness goes with +13, +24 and +8%, against +13, +24 and +10%.
- **One centre is a little too far.** The middle of Houston's second prime location is joined to the road network at a motorway, which adds about two minutes to every trip there. The rule fixes the method, so it stays.
- **The made-up data cover average floors only.** We did not test how much tall floors are flattered.
- **What would settle it?** Timing: whether buildings near a business centre grew after the offices came. We have no dates for the centres. Without dates, a study of driving in Los Angeles deals with a similar problem by using [access to historic places and to early 20th-century transport](https://scispace.com/papers/urban-spatial-structure-and-the-potential-for-vehicle-miles-30a3ky8b5t) (A) in place of today's. Our historic centres could serve in that way. But a protected old town keeps buildings low for reasons of its own, so the test would not be clean, and we did not run it.

## How to repeat it

From `pipeline/`:

1. `python3 main_centres.py list`, then `CITYSET=<set> python3 main_centres.py` for every city set (half a minute each). The minutes to the present centres equal the stored ones exactly.
2. `python3 model_height.py`
3. `python3 checks/published_centres.py compare|change|middle|predict|any|areas`
4. `python3 checks/centre_simulation.py`: `areas`, `minutes`, `rounds` and `table`, as described at the top of that file.

Plain least squares with one level per city gives the same effects, and separate code gives the same result for three made-up rounds.

Prime locations: Ahlfeldt, G. M., Albers, T. N. H. and Behrens, K., "Prime Locations", American Economic Review: Insights; data under the MIT licence, commit `05c4b40` ([licence text](../pipeline/main_centres_licence.txt)).
