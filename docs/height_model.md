# The height model

**Task 5 of the height model, 23 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map.

*Sections 1 to 4 were written and committed before the model was fitted.*

**Newer results exist.** The figures on this page use the present centres of `config.py`. Since 24 December 2026 the height model measures minutes to the nearest published business centre. [Published centres](published_centres.md) shows all effects side by side. Minutes go from +9% to +13% on average floors and are now read as a description, not as an effect; the other drivers hardly change.

**How the sources were read.** F = full text or data. A = abstract only.

## 1. What is fixed before the fit

**The list of drivers is closed:** minutes to the main centre, rail station, tram stop, street junctions, water, park and slope. Nothing is added or removed because of what this task shows. Land lost within 2 km is left out.

**One equation, three outcomes.** Average floors is the main outcome. Tall floors (the floors that the tallest tenth of the floor area reaches) and coverage of usable land use the same drivers. Each driver enters in place; those that differ between neighbours also enter as the average of the surroundings (0.6 to 1.4 km) and of the wider area (about 36 km²). The height or density of a place and its surroundings is never an input.

**Three labels.** They replace all earlier wording.

| Label | When | What it means |
|---|---|---|
| **Passes** | All conditions hold, and more cities agree than the minimum | Read as an effect |
| **Borderline** | All other conditions hold, and the number of agreeing cities is exactly the minimum or one below it | Neither passed nor failed. Stays in the equation; a plan gets no credit for it |
| **Fails** | Anything else | Stays in the equation; not read as an effect |

The conditions are those of [height_drivers.md](height_drivers.md#1-the-rule-for-keeping-a-driver): the 95% range excludes zero; at least three quarters of the cities agree on the direction; the eight cities with mostly recorded floors point the same way; so does every other choice. The minimum is 16 of 21 cities, or 13 of the 17 with trams. So 15 or 16 cities (12 or 13 for trams) is borderline, and it takes 17 (14) to pass.

**What a plan is credited with does not change here.** A new station gets 0 to +12% on average floors, +6% in the central figure, and nothing on coverage. Borderline drivers get nothing.

**Slope never stands alone.** Wherever its effect on coverage is reported, this goes with it: Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, point the other way.

**Near runways** (within 4 km of one of 1,200 m or more) the tool gives a warning. It gives the height left above the ground only where that is at least 30 m. Elsewhere it only says that the airport's limits must be checked.

## 2. How the results on tall floors will be read

**What we have already seen.** On tall floors, only slope and land lost have been measured (task 4). The effects of the other six drivers have not been looked at.

**The rule** has two more conditions for tall floors, set in task 4: in the eight cities with mostly recorded floors, the effect has the same direction and at least half the size (in logs) it has in all cities. The main figure is the one of the eight cities; the one of all cities stands beside it.

| Result | What we will say |
|---|---|
| Passes on tall and on average floors | It goes with taller buildings, towers included |
| Passes on tall floors only | It goes with towers, not with average height. For water and parks this would fit the idea that views pay for height. It gets no credit in a plan before it is confirmed in new cities (task 7) |
| Passes on average floors only | It goes with average height. For towers we cannot tell, because tall floors are measured less well. We will not say that towers do not respond |
| Fails, and both ranges (all cities, eight cities) lie within −10% to +10% | No effect of a size that matters |
| Fails, and a range is wider than that | We cannot tell |
| Meets the rule, but the range of the eight cities includes zero | The direction is supported, the size is not |

**"Stronger on towers than on average floors"** will only be said if the effect on the ratio of the two (tall ÷ average floors) has a 95% range that excludes zero, in all cities and in the eight.

**Nothing on tall floors changes a credit.** The timing test covers average floors only, so a new station adds nothing extra to tall floors, whatever comes out.

## 3. How the rest is measured, and what counts as good

| Part | How | Good if |
|---|---|---|
| **Level of a city** | One factor per city makes predicted average floors (total floor area ÷ total footprint) equal to the observed. Tall floors: the average weighted by footprint. Coverage: total footprint ÷ total usable land. For 70 ha, tall floors get their own factor, because they cannot be averaged from smaller places | Exact |
| **Range of a site** | Sites of about 70 ha, predicted by an equation that has not seen their city. The 80% range runs from the lowest to the highest tenth of observed ÷ predicted, every city counting the same. To check it, the range for each city comes from the *other* cities only, from equations that saw neither | On average over the cities, 75 to 85% of sites fall inside. If not, that is the result; the range is not adjusted to fit |
| **Spread between cities** | Each effect is estimated in each city alone, with an error from its areas of about 5 km². They are combined by a random-effects model (DerSimonian-Laird), which gives the [range to expect in a new city](https://scispace.com/papers/interpretation-of-random-effects-meta-analyses-3wqyseoko4) (A), 95% | Reported, no threshold |
| **Other choices** | Access to jobs instead of minutes, equal weight for every city, Poisson, without the wider area, recorded floors only | Part of the rule |
| **History** | The share of land already built over in 1975 (GHSL), in place, in the surroundings and in the wider area, held constant. Never used to predict | The station effect "remains" if at least three quarters of it are left and its range excludes zero, as in [height_timing.md](height_timing.md). On average floors we have seen a close relative of this test there, so only the result on tall floors is new |
| **Main centres** | Distance from each main centre in `config.py` to the published [prime locations](https://sites.google.com/view/ahlfeldt/toolkits-and-webtools/prime-locations) of the city: to the nearest and to the largest | Cities more than 2 km apart are listed. No centre is moved |

## 4. The test on made-up data

The question: if we knew the true effects, would this equation find them, and would its 95% ranges contain them?

- **The cities stay real:** the same hexagons, streets, water, parks, slopes and trams. Only the heights are made up, from known effects plus hidden causes.
- **The true effects:** minutes +10%, rail station +20%, tram stop +20%, junctions +8%, water −8%, park 0, slope −9%. These are the sizes seen so far, on floors for the first three and on coverage for the last four. The equation is linear, so the choice hardly matters for the result.
- **They differ between cities,** as much as the fitted model says they do.
- **The hidden causes** have the size of the real errors in each city, and their pattern in space: neighbours share them, and more so the closer they are.
- **Three placements of stations:**
  1. *As today:* stations stay where they are, and hidden causes fall independently of them. 500 rounds.
  2. *Anywhere:* every station moves to a built place drawn at random in its city. 300 rounds.
  3. *In tall areas:* half of the stations move to the tenth of areas (70 ha) that is tallest before any station is built. The other half go anywhere. 300 rounds.
- **Counted:** the average error of every effect, and how often its 95% range contains the truth. For the station also without the surroundings in the equation, to show what they contribute.

**How it will be read.** An effect is measured well if its average error is at most a quarter of the true effect (2 points for the park) and its range contains the truth in at least 90% of the rounds. In placement 3 we expect some error, because no equation without a timing test can remove placement altogether. Its size says how much of the station effect could be placement. It does not change the credit of 0 to +12%, which already starts at nothing.

**What this test cannot show.** It has no hidden cause that is tied to the main centre, such as an old and protected core. So a good score for minutes does not prove that minutes are free of such causes. The review that led to this model did test that: with a true effect of +18%, the equation returned about +31%.

---

*Everything below was written after the model was fitted.*

## 5. Results in short

1. **Minutes to the main centre and rail stations go with taller buildings,** on average floors and on tall floors. On ground coverage, minutes and street junctions pass.
2. **Rail stations go with towers more than with average height:** +32% on tall floors against +19% on average floors, in the cities where floors are recorded.
3. **Holding constant what was already built in 1975 does not reduce the station effect on height.** On coverage it takes away more than half of it.
4. **On made-up data the equation finds the true effects,** as long as stations are not placed where buildings are already tall. If half of them are, a true +20% comes out as +30%. The credit for a new station stays at 0 to +12%.
5. **The drivers explain little of the difference between two sites:** 22% for average floors, 15% for coverage and 8% for tall floors, in cities the equation has not seen. The 80% range of a site is therefore wide: −32% to +39% on average floors.
6. **In eight cities our main centre is more than 2 km from the largest business centre** found by other researchers. Riyadh, Istanbul, Manila and Dubai are the furthest apart.

## 6. The effects

All ranges are 95% ranges with cities as the unit. "Cities" counts those that agree on the direction. The last column is the range to expect in a new city.

**Average floors, the main outcome**

| Driver | Effect | Cities | Eight cities with recorded floors | Label | New city |
|---|---|---|---|---|---|
| 20 minutes from the main centre instead of 30 | **+9%** (+4 to +15) | 17 of 21 | +5% (−7 to +19) | **passes** | −7 to +30% |
| Rail station at 400 m that reaches 40 others | **+20%** (+15 to +25) | 20 of 21 | +19% (+8 to +30) | **passes** | +1 to +41% |
| Tram stop at 400 m | +23% (+13 to +35) | 12 of 17 | +35% (+19 to +54) | borderline | −13 to +52% |
| 50% more street junctions | −1% (−2 to 0) | 14 of 21 | −2% (−4 to +1) | fails | −6 to +4% |
| Water at 400 m instead of 2 km | +4% (0 to +8) | 10 of 21 | +4% (−3 to +11) | fails | −13 to +17% |
| Park at 400 m instead of 2 km | +1% (−2 to +3) | 16 of 21 | +1% (−2 to +5) | fails | −8 to +13% |
| Slope of 10% instead of 2% | 0% (−4 to +4) | 9 of 21 | −3% (−9 to +4) | fails | −13 to +17% |

**Tall floors.** The eight cities are the main figure here.

| Driver | Eight cities | All cities | Cities | Label | What we say, by section 2 |
|---|---|---|---|---|---|
| Minutes to the main centre | **+9%** (−8 to +29) | +18% (+9 to +28) | 17 of 21 | **passes** | The direction is supported, the size is not. It has 0.52 times the size it has in all cities, just above the half that is needed |
| Rail station | **+32%** (+20 to +45) | +39% (+29 to +49) | 18 of 21 | **passes** | It goes with taller buildings, towers included |
| Tram stop | +46% (+20 to +77) | +37% (+21 to +55) | 13 of 17 | borderline | Neither passed nor failed |
| Street junctions | +1% (−2 to +3) | 0% (−1 to +1) | 10 of 21 | fails | No effect of a size that matters |
| Water | +7% (−2 to +16) | +5% (−1 to +10) | 12 of 21 | fails | We cannot tell |
| Park | +2% (−2 to +6) | 0% (−3 to +4) | 14 of 21 | fails | No effect of a size that matters |
| Slope | −4% (−16 to +9) | 0% (−7 to +6) | 11 of 21 | fails | We cannot tell |

So **water and parks do not pass on tall floors either.** The idea that views pay for height is not confirmed. For water it is not ruled out.

*Stronger on towers than on average floors?* Only the rail station meets the condition: +16% (+12 to +20) on the ratio of the two in all cities, and +11% (+8 to +15) in the eight. Minutes and trams are clear in all cities but not in the eight. As agreed, this adds nothing to the credit of a new station.

**Coverage of usable land**

| Driver | Effect | Cities | Eight cities | Label | New city |
|---|---|---|---|---|---|
| Minutes to the main centre | **+9%** (+4 to +14) | 18 of 21 | +6% (0 to +13) | **passes** | −8 to +24% |
| Street junctions | **+8%** (+6 to +11) | 20 of 21 | +6% (+3 to +10) | **passes** | 0 to +18% |
| Tram stop | +16% (+9 to +24) | 13 of 17 | +16% (+8 to +24) | borderline | −10 to +41% |
| Water | −7% (−13 to −1) | 15 of 21 | −9% (−18 to +2) | borderline | −26 to +13% |
| Slope * | −9% (−15 to −2) | 16 of 21 | −13% (−18 to −8) | borderline | −29 to +21% |
| Rail station | +7% (+3 to +12) | 14 of 21 | +12% (+9 to +15) | fails | −7 to +20% |
| Park | 0% (−3 to +2) | 9 of 21 | +3% (−1 to +6) | fails | −8 to +11% |

*\* Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, point the other way.*

**Access to jobs instead of minutes.** Twice the jobs in reach goes with +19% (+9 to +29) on average floors and +31% (+15 to +49) on tall floors, and passes on both. On coverage it fails: only 13 of 21 cities agree. No other label changes.

**How much depends on one city?** Leaving out any single city keeps the station effect on average floors between +18.9% and +21.3%, and that of minutes between +8.5% and +11.3%. On coverage, water is fragile: without any one of six cities its range includes zero.

**Cities differ.** Minutes point the other way in Seoul, Prague, Riyadh and Istanbul. The effect of a rail station on average floors runs from −4% in Nairobi to +94% in Dubai.

## 7. How well does it predict?

*Tested further on 24 December 2026, with the published centres: on unseen regions, recorded floors only and new neighbourhoods. The ranges for the masterplan tool now come from there ([how well the model works](height_validation.md)). Two cities that played no part in the model, Hyderabad and Jakarta, were predicted as well: it works in both on average floors, but not on tall floors in Jakarta ([two new cities](two_new_cities.md#7-does-the-model-work-in-a-city-it-has-never-met)).*

Sites of about 70 ha, in cities the equation has not seen. Each city keeps its own level.

| | Average floors | Tall floors | Coverage |
|---|---|---|---|
| Differences within a city explained (R²) | 22% | 8% | 15% |
| Typical error | 21% | 53% | 20% |
| The same with the average of the city alone | 27% | 68% | 23% |
| 80% range, times the expected value | 0.68 to 1.39 | 0.42 to 1.78 | 0.64 to 1.39 |
| **Sites inside it, average of the cities** (75 to 85% needed) | **80%** | **80%** | **80%** |
| Lowest and highest city | 45% Seoul, 95% Manila | 55% Kuala Lumpur, 96% Dhaka | 57% Dhaka, 92% Tokyo |
| Sites expected to be in the tallest (or densest) tenth by floors | 70% | 71% | 80% |

- **The range holds on average, not everywhere.** In Seoul fewer than half of the sites fall inside it. In the tenth of sites with the most expected floors, where many masterplans will be, it holds for 70% instead of 80%. It is too narrow there.
- **Those sites are not expected too low in general:** 42% of them are taller than expected and 58% lower.
- **Tall floors are not usable for a single site.** The typical error is half the value.

**The levels.** Predicted average floors, tall floors and coverage equal the observed ones in every city, by construction. Floor area, the product of the parts, is then right within 4% in 22 of the 24 cities; it is 9% too high in The Hague and 4% too low in Prague.

**Near runways,** 2,794 of the 23,191 sites get the warning, and 2,227 of them have at least 30 m left above the ground.

## 8. History: land built over in 1975

| Station effect | Without history | With land built over in 1975 | Part that is left |
|---|---|---|---|
| Average floors | +20% | +21% (+15 to +26) | 103%: **remains** |
| Tall floors | +39% | +40% (+30 to +50) | 102%: **remains** |
| Coverage | +7% | +3% (0 to +7) | 45%: does not remain |

In the eight cities the parts are 106%, 103% and 51%. Adding the year 2000 changes nothing.

- **This does not show that stations came first.** It says that stations do not look better merely because they stand in older parts of the city. Buildings can have been tall in 1975, or have been replaced since; the map only says whether land was built over.
- **It supports the decision to give a station nothing on coverage.**
- **Coverage is largely about age.** With 1975 held constant, minutes (+9% to +3%), slope (−9% to −4%) and water (−7% to 0%) shrink so far that their ranges include zero. Street junctions stay clear at +4%. The list does not change because of this, but the effects on coverage should be read as "older and more central places cover more ground".

## 9. The made-up data

1,100 rounds. "Contains" is how often the 95% range contains the true effect.

| | True effect | Stations as today, 500 rounds | Anywhere, 300 rounds | Half in tall areas, 300 rounds |
|---|---|---|---|---|
| Minutes to the main centre | +10% | +10.0%, contains 92% | +10.0%, 95% | **+6.5%, 61%** |
| **Rail station** | **+20%** | **+20.2%, 94%** | **+19.8%, 94%** | **+30.0%, 22%** |
| Tram stop | +20% | +20.4%, 92% | +20.4%, 93% | +18.7%, 92% |
| Street junctions | +8% | +8.0%, 95% | +8.0%, 96% | +7.9%, 93% |
| Water | −8% | −8.0%, 94% | −8.2%, 94% | −7.6%, 93% |
| Park | 0% | 0.0%, 93% | 0.0%, 92% | +0.2%, 93% |
| Slope | −9% | −9.1%, 94% | −9.1%, 97% | −8.9%, 94% |

- **The equation and its ranges work.** Without placement by height, every effect comes back within half a point, and the ranges contain the truth in 92 to 97% of the rounds.
- **Placement by height breaks the station effect, as feared.** It adds 10 points, takes 3.5 points from the main centre, and the range no longer warns us. If our cities were like that, the +20% we measure would be about +11% in truth, close to the +12% we use as the upper limit. And a station with no effect at all would show up as about +8%.
- **The surroundings are what keeps this in check.** Without them in the equation the same station would come out as +58%, and as +30% even with stations as they are today. The wider area adds little to this.
- **How likely is that case?** *Looked at after the result.* With half of the stations in tall areas, 57% of all stations end up in the tallest tenth of areas. In our real cities it is 29%, as in the made-up cities with stations as today (29%). So placement as strong as in the third case is unlikely. Weaker placement is not ruled out, because an effect and placement can give the same share.
- **It says nothing on hidden causes tied to the main centre,** as written in section 4.

## 10. The main centres

Ahlfeldt, Albers and Behrens find ["prime locations"](https://cep.lse.ac.uk/_NEW/PUBLICATIONS/abstract.asp?index=7318) (A), very dense clusters of business services, in 125 cities worldwide. Their [outlines](https://github.com/Ahlfeldt/AABPL-toolkit) cover 18 of our 24 cities. Not covered: Prague, Rome, Nairobi, Cairo and Dhaka. The Hague has no entry of its own, but it is not uncovered, as we first wrote: the data treat Rotterdam and The Hague as one city, and its second prime location lies in The Hague (corrected on 24 December 2026).

| More than 2 km from the largest | Our centre | To the largest | To the nearest | The largest lies near |
|---|---|---|---|---|
| Riyadh | Al Masmak, the old town | 8.2 km | 8.2 km | Olaya, King Fahad Library station |
| Istanbul | Eminönü, the old town | 7.3 km | 5.0 km | Levent |
| Manila | Intramuros, the old town | 5.7 km | 5.7 km | Makati, Ayala station |
| Dubai | Al Fahidi, the old town | 5.6 km | 2.4 km | Emirates Towers and the financial centre |
| Bangkok | Giant Swing, the old town | 5.4 km | 5.4 km | Lumphini and Silom |
| Santiago | Plaza de Armas | 5.3 km | 0.3 km | El Golf |
| Amsterdam | Dam | 4.0 km | 0.7 km | Zuid |
| London | Charing Cross | 2.4 km | 1.2 km | The City |

In the other ten cities it is 0.2 to 1.7 km.

**What it means.** Our centres are historic ones, and in these cities business has moved, or a second centre has grown larger. Two of the four cities in which minutes point the other way on average floors, Riyadh and Istanbul, are on this list; the other two, Seoul and Prague, are not (Seoul's centre is right by this measure, Prague is not covered). So "minutes to the main centre" is probably measured less well in the cities on the list. As agreed, no centre was moved, the prime locations are not an input, and we did not try whether another centre would fit better.

## 11. Where this differs from the brief

- **The rail station on coverage fails; it is not borderline.** With slope in the list, 14 of 21 cities agree, two below the minimum. Nothing follows from it, because a station already gets nothing on coverage.
- **The three parts do not add up exactly.** Setting the level of each part separately leaves the floor area of a city up to 9% off (section 7).
- **Prime locations exist for 18 of the 24 cities.**
- **The brief is right about the Norwegian study and we were wrong.** The working paper does contain the result on scarce land ([corrected here](terrain_airports.md#9-what-two-papers-add-read-in-full)).

## 12. What is open

1. **Which centre?** Settled on 24 December 2026. Our own rule, counting business services, was tested on its location before any fit. It lands within 2 km of the largest prime location in 13 of 18 cities and needed 14, so it was dropped ([main centres](main_centres.md)). The model now uses the published prime locations in the 18 cities that have them and the present centres in the other six ([published centres](published_centres.md)).
2. **A range that depends on the site.** Settled on 24 December 2026. The range is now measured for three groups of sites, once in all cities and once in the eight with recorded floors, and the masterplan tool gets the wider of the two ([how well the model works](height_validation.md#11-the-range-for-the-masterplan-tool)). It replaces the ranges of section 7. It still misses too many new neighbourhoods on coverage and floor area.
3. **Height data.** Tall floors, and part of the effects on average floors, rest on estimated floors outside the eight cities. **Checked on 24 December 2026:** correcting for errors in the heights hardly changes the effects, on average floors or on tall floors ([errors in the height data](height_errors.md)). Towers with estimated floors are still too low.
4. **More than distance.** On average floors, minutes to the main centre alone predict nearly as well as all seven drivers, and in five cities height hardly follows distance at all ([where it fails](height_validation.md#9-where-it-fails)).

**Decided on 24 December 2026, for later tasks**
- *Task 7 (done):* the 80% range is measured separately for sites with low, middle and high expected floors, relative to their city. Each group gets its range from the cities that were left out, and is checked in the same way.
- *Task 9 (done, [the masterplan tool](masterplan_tool.md)):* land steeper than 15% is taken out of the usable land of a site by default, like water and parks. The user can change it. The equation stays as it is.
- *Task 9 (done):* minutes to a main centre are a description, not an effect. The user can add a missing main centre and sees the result with and without it. A plan gets no credit for a shorter trip to a centre.

**Tried on 25 December 2026:** [a spatial model beside this one](spatial_model.md), to ask how tall a new place could be. Its range must not be used for a masterplan. On 41 places inside finished projects, the height model has the same gap: they stand at 1.5 times what it expects.

**Tried on 26 December 2026:** [101 finished projects, drawn by a rule, in that spatial model](planned_projects.md). Two of four tests fail, so worldwide data cannot give the height of a project. This was the last round on the model.

## How to repeat it

From `pipeline/`: `python3 model_height.py` (about a minute), then `python3 checks/height_model.py agree|tall|jobs|history|range|cities|levels|centres` and `python3 checks/height_simulation.py`, as described at the top of that file. The model and the scripts of tasks 1 to 4 give identical effects. The model has used the published centres since 24 December 2026; the figures on this page come from the version of commit `4e0245f`. `python3 checks/published_centres.py compare` gives the effects with both.

Prime locations: Ahlfeldt, G. M., Albers, T. N. H. and Behrens, K., "Prime Locations", American Economic Review: Insights; data under the MIT licence, commit `05c4b40`.
