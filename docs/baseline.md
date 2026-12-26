# The baseline: what an improved model has to beat

**Task 7c of the height model, 25 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the height model, nor the live model, v2.1.1, nor the map.

*Sections 1 to 6 were written and committed before any of these results was seen.*

**Results: [sections 8 to 16](#8-the-short-answer), added afterwards.** All charts and maps are on one page, [baseline.html](baseline.html): download it and open it in a browser.

## 1. The question

The [height model](height_model.md) has been compared with two simple rules: the average of the city, and distance to a main centre alone ([validation](height_validation.md)). It has never been compared with the simplest rule of all, **copying the height of the neighbours**. This page does that. It also draws, for every city, what stands there against what the model expects.

**The height of the neighbours is only a rule to compare with.** It does not become an input of the model, whatever comes out.

## 2. The sites

Sites of about 70 ha with at least 5 of 7 hexagons built, as in the validation: 23,191 sites in 24 cities. The four Dutch cities count as one, which leaves 21 **city groups**.

**Every site is treated as empty.** No rule sees anything that stands on it. All of them get the average of the city, as the model does, and learn anything else from the *other* city groups.

**Average floors is the main outcome.** Tall floors, coverage of usable land and floor area per usable land stand beside it.

## 3. The eight rules

| Rule | What it knows about a site | How it is worked out |
|---|---|---|
| **City average** | Nothing | The same value everywhere |
| **Distance alone** | Minutes to the nearest main centre | The equation of the height model with this one driver |
| **Next blocks** | The same outcome right next to the site | The buildings of the hexagons that touch the site, up to about 350 m from its edge, taken as one place |
| **Surroundings** | The same outcome from 0.6 to 1.4 km | The same for the three rings of hexagons around the site, 0.6 to 1.4 km from its middle. The first ring is the next blocks |
| **Similar places** | What stands on the 20 sites of the same city with the closest drivers | The average (in logs) of the 20. Closeness is measured as in the [masterplan tool](masterplan_tool.md): each driver counts by its effect on the outcome. Sites within 2 km are left out |
| **The model** | The seven drivers | The height model |
| **The model plus surroundings** | The seven drivers, and how far the surroundings differ from what their own drivers predict | Expected value of the model × (observed ÷ expected in the surroundings), to a power |
| **A flexible method** | The seven drivers | Boosted trees with exactly the inputs of the model and the settings of [`tree_model.py`](../pipeline/tree_model.py). Nothing is tuned |

**How closely to follow other places** is one number for each of the four rules that use them: next blocks, surroundings, similar places, and the model plus surroundings. It is learned in the other city groups (least squares in logs, inside cities, every group counting the same). Without it, the model plus surroundings could win only because it follows the neighbours less blindly, and not because the drivers add something. **Plain copying**, which follows the neighbours fully, is shown beside it and decides nothing.

Only built hexagons are copied: more than 5% covered by buildings, less than half water or park. Every site has at least one that touches it.

## 4. The five sets of sites

They are chosen without looking at the height of the site.

| Set | Sites | City groups with at least 20 |
|---|---|---|
| **1. All sites** | 23,191 | 21 |
| **2. The eight cities with recorded floors.** Read first, because estimated floors use neighbouring buildings and so flatter copying | 7,295 | 8 |
| **3. New neighbourhoods,** mostly unbuilt in 2000, as in the validation | 1,126 | 11 |
| **4. Few built neighbours:** less than a quarter of the hexagons from 0.6 to 1.4 km are built | 39 | **0** |
| **5. Sites that should differ from their surroundings:** in every city, the tenth that the model expects to stand furthest above them and the tenth furthest below | about 4,640 | 21 |

**Set 4 cannot answer its question with our data.** Only hexagons inside the study area are counted, because we know nothing about the others. That leaves 39 sites, and no city group has 20. (If unknown hexagons count as empty, there are 96 sites and still no group with 20.) The reason is that our cities are continuously built, and a site only counts if most of it is built. **We keep the brief's definition and report what the 39 sites show, without a verdict.** Beside it we show a wider set that was not asked for: **4b, less than half of the hexagons built,** with 665 sites and 12 groups.

**Set 5 is chosen from the drivers alone:** expected floors of the site ÷ expected floors of its surroundings, both from equations that have not seen the city. The two tenths are also shown separately.

## 5. Scores, and how they will be read

The four scores are those of the [validation](height_validation.md#2-the-four-scores): typical error, R², slope of observed on expected, and share of sites inside the 80% range. Every city group counts the same. Every rule gets its own range, in three groups of sites and by the same procedure, from cities that its equation has not seen. One exception: for the flexible method, the trees behind the errors of the other cities have seen the city that is checked. Anything else would take 210 more runs.

| Question | Answer |
|---|---|
| **Does the model add something to the neighbours?** Asked for each set | Yes, if the model plus surroundings has a lower typical error than the surroundings in at least three quarters of the city groups, and by at least 1 point on average |
| **Which works better, the model or its neighbours?** Asked for each set, for the surroundings and for the next blocks | The one with the lower typical error, if both conditions hold for it. Otherwise there is no clear winner |
| **Does the simple form of the equation cost accuracy?** | Yes, if the flexible method beats the model by both conditions |

A city group counts in a set if it has at least 20 of its sites.

**What we expect:** copying wins on all sites, as it does on floor area (18% typical error against 30% for distance alone).

**Whatever comes out, nothing in the model changes in this task.**

## 6. Observed against expected height

1. **Charts.** One for each city: observed against expected average floors, always predicted without that city, with the line where both are equal, the typical error and R². The chart for all cities shows floors relative to the average of the city. Otherwise it would look better than it is, because the model is given each city's average.
2. **Maps.** For each city, observed and expected floors in the same colours, and the difference. One page that opens in a browser.
3. **Sizes.** The scores for places of 9 ha, 70 ha and 5 km². Tall floors were never measured for 5 km² and cannot be averaged from smaller places, so they are left out there.
4. **The largest misses.** For each city, the five sites of 70 ha furthest above and the five furthest below their expected floors (observed ÷ expected). Sites of one list are at least 2 km apart, so that one district does not fill it. The name is that of the nearest neighbourhood on the map. Before giving a reason we look at the same clues for every site: how much of its floor area is recorded, when it was built over, how much of it is in its largest building, and which land uses are mapped there.
5. **Errors in the data.** In the eight cities, on sites with at least half of the building outlines recorded, every building with recorded floors also has an estimate from a floor model that did not see its area ([height_errors.md](height_errors.md)). We compare both on the same buildings: how far the estimates are off, and how far the model is off from the one and from the other. The share of the squared misses (in logs, inside cities) that the errors of the estimates would make up on their own is the most that could come from the data.

**The likely reason of a miss is a reading, not a finding.** It is one of these: planning rule, housing estate, protected area, recent project, map error. We add three, because these five will not cover every place: another centre, another use (industry, port, airport, campus), not clear.

## 7. What was known before

- **For height,** the city average, distance alone and the model were scored on sets 1, 2 and 3 in the validation. On average floors their typical errors were 27.2%, 20.8% and 20.3% on all sites, 30.3%, 25.0% and 23.9% in the eight cities, and 27.6%, 20.2% and 20.0% in new neighbourhoods.
- **Copying, similar places and trees were never run for height.** They were for floor area, with older models ([transformative_masterplans.md](transformative_masterplans.md)), and in the review on the values behind the city map: 18% for the surroundings and 16% for the next blocks.
- **Sets 4 and 5 were never looked at.** Before writing this page we only counted sites.

---

*Everything below was written after the results were seen. Sections 1 to 7 have not been changed.*

## 8. The short answer

**Copying the neighbours beats the height model on every set of sites.** In the eight cities with recorded floors, the next blocks miss average floors by 11.5% and the surroundings by 13.4%. The model misses by 23.9%, distance to a main centre alone by 25.0%, and the average of the city by 30.3%. On all sites the figures are 8.9%, 11.0%, 20.3%, 20.8% and 27.2%.

**The model adds something to the surroundings in one case: sites that should be lower than their surroundings** (11.8% against 14.9%, better in 18 of 21 city groups). Even there, the next blocks alone do better (9.7%).

| Sites | What works best | Why |
|---|---|---|
| All sites, the eight cities, new neighbourhoods, less than half built around | **The neighbours** | The next blocks have the lowest error. Adding the model to the surroundings changes it by half a point or less |
| Should be taller than their surroundings | **The neighbours** | Adding the model to the surroundings makes it worse (13.7% against 12.6%) |
| Should be lower than their surroundings | **Both together** beat the surroundings | 11.8% against 14.9%, though copying the next blocks gives 9.7% |
| Few built neighbours | **No answer** | 39 sites, and no city group with 20 |
| Any set | Never the model alone | It misses by about twice as much as copying |

**The simple form of the equation costs nothing.** Boosted trees with the same seven drivers are not a clear winner on any set. What is missing is information, not a better formula.

**What this means.** Three quarters of the differences in height inside a city are shared by blocks that touch each other (R² 0.75). Our seven drivers explain a quarter (R² 0.26). About two thirds of what the model misses is shared with the blocks next door (65%). So most of it is not chance: it covers whole areas. Planning rules, the age of the buildings and the price of land work in that way, but this page does not test them. Task 7d does.

**Why the neighbours still stay out of the model.** Copying says what is usual next door. It cannot say what changes with a new station or a finer street network, which is the question of a masterplan. It is the mark to beat, not the method.

## 9. Every rule on every set of sites, average floors

| Typical error | Eight cities | All sites | New neighbourhoods | Few built neighbours | Should differ | *4b: less than half built around* | *should be taller* | *should be lower* |
|---|---|---|---|---|---|---|---|---|
| City average | 30.3% | 27.2% | 27.6% | 38.1% | 24.2% | 36.0% | 23.4% | 25.4% |
| Distance alone | 25.0% | 20.8% | 20.2% | 17.6% | 21.7% | 24.7% | 20.5% | 23.6% |
| Next blocks | **11.5%** | **8.9%** | **9.5%** | 8.3% | **9.7%** | **9.9%** | **10.5%** | **9.7%** |
| Surroundings | 13.4% | 11.0% | 11.2% | 8.2% | 13.3% | 11.9% | 12.6% | 14.9% |
| Similar places | 21.1% | 18.2% | 17.3% | 20.7% | 19.4% | 23.9% | 20.3% | 18.7% |
| **The model** | 23.9% | 20.3% | 20.0% | 21.9% | 22.1% | 24.8% | 22.3% | 22.0% |
| **The model plus surroundings** | 13.2% | 10.6% | 10.8% | **7.8%** | 12.7% | 12.0% | 13.7% | 11.8% |
| A flexible method | 23.9% | 20.3% | 20.8% | 19.3% | 21.5% | 26.0% | 21.3% | 21.7% |
| *Sites (city groups)* | *7,295 (8)* | *23,191 (21)* | *1,050 (11)* | *39 (13)* | *4,641 (21)* | *577 (12)* | *2,331 (21)* | *2,310 (21)* |

*The lowest error of each column is in bold. Sets in italics were not asked for or are parts of another set. Few built neighbours: all 39 sites taken together, because no city group has 20. New neighbourhoods and set 4b hold only the city groups with at least 20 such sites.*

| Rule | R², eight cities | R², all sites | Slope, all sites | Inside the 80% range, eight cities | Inside the 80% range, all sites |
|---|---|---|---|---|---|
| City average | −0.13 | −0.10 | – | 79% | 86% |
| Distance alone | 0.20 | 0.22 | 0.99 | 79% | 85% |
| Next blocks | 0.72 | 0.75 | 1.00 | 80% | 86% |
| Surroundings | 0.62 | 0.65 | 1.00 | 80% | 86% |
| Similar places | 0.31 | 0.32 | 1.00 | 79% | 85% |
| **The model** | 0.26 | 0.26 | 0.97 | 79% | 85% |
| **The model plus surroundings** | 0.63 | 0.66 | 0.98 | 80% | 86% |
| A flexible method | 0.23 | 0.25 | 0.93 | 79% | 86% |

**How closely other places are followed** was learned in the other cities: 0.94 for the next blocks, 0.96 for the surroundings and for the model plus surroundings, 0.94 for similar places. So the best rule is almost plain copying. Following the neighbours fully gives nearly the same errors: 11.1% and 13.1% in the eight cities, 8.4% and 10.7% on all sites.

## 10. The questions of section 5

Points of typical error gained, and in brackets the number of city groups where the first rule does better. A rule wins if it does better in three quarters of the groups and by at least 1 point on average.

| Sites | Model plus surroundings against surroundings | The model against surroundings | The model against next blocks | Trees against the model |
|---|---|---|---|---|
| Eight cities | +0.3 (6 of 8): no clear winner | −10.5 (0 of 8): surroundings win | −12.4 (0 of 8): next blocks win | 0.0 (4 of 8): no clear winner |
| All sites | +0.3 (17 of 21): no clear winner | −9.3 (0 of 21): surroundings win | −11.3 (0 of 21): next blocks win | −0.1 (9 of 21): no clear winner |
| New neighbourhoods | +0.5 (9 of 11): no clear winner | −8.7 (1 of 11): surroundings win | −10.5 (0 of 11): next blocks win | −0.8 (6 of 11): no clear winner |
| Few built neighbours | no verdict | no verdict | no verdict | no verdict |
| Should differ from their surroundings | +0.5 (15 of 21): no clear winner | −8.8 (0 of 21): surroundings win | −12.4 (0 of 21): next blocks win | +0.6 (12 of 21): no clear winner |
| *4b: less than half built around* | −0.2 (4 of 12): no clear winner | −13.0 (1 of 12): surroundings win | −14.9 (0 of 12): next blocks win | −1.2 (5 of 12): no clear winner |
| *Should be taller* | −1.1 (5 of 21): surroundings win | −9.6 (0 of 21): surroundings win | −11.8 (0 of 21): next blocks win | +1.0 (13 of 21): no clear winner |
| *Should be lower* | +3.1 (18 of 21): **adds something** | −7.1 (2 of 21): surroundings win | −12.3 (0 of 21): next blocks win | +0.3 (11 of 21): no clear winner |

- **All of set 5 misses the rule by one city group and half a point.** The two halves pull in opposite directions: the model helps where a site should be lower and hurts where it should be taller. It gets the direction right more often than not. Where it expects a site to stand below its surroundings, 72% do, and where it expects a site to stand above them, 60% do.
- **The differences it expects are small.** Even in these two tenths, chosen because they should differ most, the model typically expects a site to be only 7% taller or 6% lower than its surroundings. The seven drivers change slowly from one place to the next, and real heights do not.
- **The model against distance alone:** +1.1 points in the eight cities (7 of 8), where the model wins. On all sites it is +0.6 (14 of 21), so there is no clear winner. Where a site should be taller, distance alone wins by 1.8 points.
- **The model against similar places:** copying the 20 most similar sites of the same city beats the model on all sites (by 2.1 points) and in the eight cities (by 2.8). Similar places use real heights of that city, which the model never sees.

## 11. The other outcomes

| Typical error, all sites (eight cities) | Tall floors | Coverage | Floor area |
|---|---|---|---|
| City average | 67.6% (51.2%) | 23.4% (22.8%) | 38.1% (42.3%) |
| Distance alone | 52.7% (44.0%) | 21.7% (20.3%) | 30.4% (32.5%) |
| Next blocks | 22.8% (20.1%) | 12.0% (12.7%) | 15.7% (17.3%) |
| Surroundings | 27.3% (24.1%) | 13.4% (13.7%) | 18.5% (20.0%) |
| Similar places | 44.1% (37.6%) | 17.5% (17.2%) | 26.5% (27.3%) |
| **The model** | 51.6% (42.4%) | 20.5% (19.9%) | 30.0% (31.4%) |
| **The model plus surroundings** | 26.4% (23.8%) | 12.7% (13.4%) | 17.8% (19.6%) |
| A flexible method | 51.4% (41.7%) | 20.5% (19.5%) | 30.0% (31.2%) |

The order of the rules is practically the same for every outcome. Tall floors are the hardest to predict for all of them.

| Model plus surroundings against surroundings | Tall floors | Coverage | Floor area |
|---|---|---|---|
| Eight cities | +0.3 (4 of 8): no clear winner | +0.3 (6 of 8): no clear winner | +0.4 (5 of 8): no clear winner |
| All sites | +0.9 (15 of 21): no clear winner | +0.7 (17 of 21): no clear winner | +0.6 (16 of 21): no clear winner |
| New neighbourhoods | +1.7 (7 of 11): no clear winner | 0.0 (6 of 11): no clear winner | +1.1 (7 of 11): no clear winner |
| Few built neighbours | no verdict | no verdict | no verdict |
| Should differ from their surroundings | +0.3 (14 of 21): no clear winner | +0.7 (13 of 21): no clear winner | +0.8 (14 of 21): no clear winner |
| *4b: less than half built around* | +1.3 (9 of 12): **adds something** | +1.2 (9 of 12): **adds something** | +0.2 (7 of 12): no clear winner |
| *Should be taller* | −4.5 (2 of 21): surroundings win | +0.6 (13 of 21): no clear winner | −0.4 (11 of 21): no clear winner |
| *Should be lower* | +5.5 (19 of 21): **adds something** | +1.0 (15 of 21): no clear winner | +2.0 (17 of 21): **adds something** |

## 12. Observed against expected

![Observed against expected average floors, one chart per city](images/baseline_charts.png)

**The model gets the broad pattern right, not the single site.** Nine in ten sites are expected to have between 0.7 and 1.4 times the average floors of their city. In reality they range from 0.6 to 1.7 times. The slope is close to 1, so a site that is expected to be 10% taller is 10% taller on average. But single sites are spread widely around that average.

**In five cities the model says hardly more about single sites than the average of the city does:** Istanbul, Cairo, Seoul, Prague and Singapore (R² from −0.09 to 0.09). The validation found the same five.

| City | Sites | City average | Distance alone | Next blocks | Surroundings | The model | Model plus surroundings | R² of the model |
|---|---|---|---|---|---|---|---|---|
| Amsterdam | 301 | 28.4% | 17.6% | 9.7% | 11.0% | 17.3% | 10.5% | 0.52 |
| Bangkok | 1,789 | 18.5% | 12.3% | 5.5% | 6.3% | 10.9% | 5.8% | 0.40 |
| Cairo | 886 | 23.4% | 22.0% | 7.6% | 9.4% | 22.8% | 9.7% | −0.03 |
| Dhaka | 715 | 25.4% | 12.9% | 5.9% | 8.1% | 17.2% | 7.9% | 0.20 |
| Dubai | 853 | 38.5% | 28.9% | 8.3% | 10.7% | 27.5% | 10.6% | 0.20 |
| Houston | 1,242 | 25.4% | 20.3% | 8.2% | 9.9% | 22.3% | 9.6% | 0.13 |
| Istanbul | 675 | 21.1% | 23.3% | 8.5% | 12.0% | 21.9% | 11.8% | −0.09 |
| Kuala Lumpur | 1,259 | 30.0% | 20.8% | 11.8% | 14.1% | 18.9% | 13.4% | 0.39 |
| London | 1,924 | 25.8% | 13.4% | 6.1% | 7.5% | 13.2% | 6.9% | 0.48 |
| Manila | 1,133 | 24.3% | 11.5% | 5.8% | 7.1% | 11.9% | 6.5% | 0.49 |
| Nairobi | 508 | 35.4% | 20.8% | 7.3% | 9.4% | 23.5% | 8.8% | 0.32 |
| New York | 1,560 | 44.9% | 35.4% | 9.0% | 10.3% | 30.6% | 9.5% | 0.34 |
| Prague | 248 | 25.1% | 23.3% | 15.5% | 16.8% | 22.2% | 16.6% | 0.04 |
| Riyadh | 1,207 | 14.0% | 13.4% | 4.6% | 6.1% | 13.8% | 6.3% | 0.28 |
| Rome | 391 | 29.7% | 21.9% | 10.6% | 11.5% | 20.5% | 11.2% | 0.47 |
| Rotterdam | 364 | 18.0% | 15.0% | 9.7% | 11.9% | 13.6% | 11.0% | 0.39 |
| Santiago | 993 | 25.9% | 16.5% | 6.2% | 7.9% | 16.2% | 7.7% | 0.37 |
| São Paulo | 1,800 | 21.1% | 14.4% | 6.9% | 8.4% | 14.7% | 7.8% | 0.34 |
| Seoul | 1,248 | 33.0% | 35.6% | 18.5% | 22.6% | 34.6% | 22.9% | −0.01 |
| Singapore | 381 | 30.4% | 32.3% | 14.7% | 17.5% | 30.5% | 18.1% | 0.09 |
| Sydney | 1,181 | 25.9% | 19.2% | 6.8% | 10.7% | 18.0% | 9.8% | 0.21 |
| The Hague | 340 | 35.0% | 24.9% | 11.0% | 15.3% | 25.8% | 14.7% | 0.43 |
| Tokyo | 2,061 | 27.7% | 21.1% | 9.6% | 11.6% | 16.4% | 11.1% | 0.42 |
| Utrecht | 132 | 18.6% | 15.1% | 9.0% | 11.4% | 15.7% | 9.7% | 0.25 |

**Larger places are easier to predict.** For places of 5 km² the model misses average floors by 15.5%, and for places of 9 ha by 26.1%.

| What | Size | Places | City average | Distance alone | The model | R² of the model | Slope | Inside the 80% range |
|---|---|---|---|---|---|---|---|---|
| Average floors | 9 ha | 173,269 | 33.4% | 26.8% | 26.1% | 0.16 | 0.95 | 87% |
| Average floors | 70 ha | 23,191 | 27.2% | 20.8% | 20.3% | 0.26 | 0.97 | 85% |
| Average floors | 5 km² | 3,700 | 22.4% | 15.9% | 15.5% | 0.35 | 0.99 | 83% |
| Tall floors | 9 ha | 173,269 | 66.1% | 50.5% | 48.5% | 0.10 | 0.96 | 83% |
| Tall floors | 70 ha | 23,191 | 67.6% | 52.7% | 51.6% | 0.12 | 1.09 | 80% |
| Coverage | 9 ha | 173,269 | 31.6% | 30.1% | 28.4% | 0.12 | 0.94 | 80% |
| Coverage | 70 ha | 23,191 | 23.4% | 21.7% | 20.5% | 0.15 | 0.80 | 80% |
| Coverage | 5 km² | 3,700 | 19.4% | 16.2% | 15.2% | 0.19 | 0.81 | 79% |
| Floor area | 9 ha | 173,269 | 47.5% | 40.8% | 40.1% | 0.18 | 0.99 | 82% |
| Floor area | 70 ha | 23,191 | 38.1% | 30.4% | 30.0% | 0.28 | 0.92 | 81% |
| Floor area | 5 km² | 3,700 | 32.9% | 23.9% | 23.7% | 0.38 | 0.95 | 80% |

*A place of "9 ha" is one hexagon of H3 resolution 9, a site of 70 ha one of resolution 8, a place of 5 km² one of resolution 7.*

## 13. The largest misses

The five sites furthest above and the five furthest below their expected floors in every city, 240 in all: [baseline_misses.csv](baseline_misses.csv), and on the page with a map. **The likely reason is a reading, not a finding.** It comes from the clues listed in section 6 and from what is known about the place.

| Likely reason | Taller than expected | Lower than expected |
|---|---|---|
| Housing estate | 34 | 20 |
| Not clear | 8 | 36 |
| Another use | 5 | 28 |
| Planning rule | – | 25 |
| Another centre | 22 | – |
| Recent project | 17 | 1 |
| Main centre | 17 | – |
| Map error | 17 | – |
| Protected area | – | 7 |
| Informal settlement | – | 3 |
| *All* | *120* | *120* |

*We added two reasons while reading. **Main centre:** the model knows the centre and still expects too little. **Informal settlement:** many very small buildings. Most names come from the map. We replaced them by hand where a better known name helps, such as Canary Wharf.*

**Taller than expected** (typically 2.5 times):

- **Housing estates and recent projects, 51 of 120.** In Prague, Singapore and Istanbul, large estates stand 16 to 28 minutes by car from the nearest main centre, where the model expects low buildings. In Prague and Singapore they come from public building programmes, which did not follow the price of land.
- **Centres, 39 of 120.** In 22 cases the list of main centres misses a real one, such as Canary Wharf, Nishi-Shinjuku, Gulshan, Westlands or the King Abdullah Financial District. In 17 the model knows the centre and expects too little.
- **Map errors, 17 of 120.** The floors on the map cannot be right: the height of a stadium, a hall, an oil tank or even a pyramid is counted as floors, or the floors of one tower are counted over a whole block.

**Lower than expected** (typically half):

- **Another use, 28 of 120:** greenhouses in the Netherlands, cemeteries in Cairo and Santiago, industry in Riyadh, Rome and Dubai. Together with five in the green belt of Seoul, 19 of the 120 are greenhouse areas.
- **Planning rules and protected areas, 32 of 120:** low houses in New Jersey, Singapore, Sydney, Tokyo and São Paulo, the green belt of Seoul, the shore of the Bosphorus, historic quarters and conservation areas.
- **Not clear, 36 of 120.** Mostly areas of small houses, many from before 1975. Nothing in our data says why they have not been rebuilt.

**Read these lists with care.** In the sites that are taller than expected, 73% of the floor area is recorded (median). In the sites that are lower it is only 16%, so some of them may be wrong estimates. *Corrected on 26 December 2026 from 81% and 28%: floors in Cairo and Nairobi mostly come from satellite heights, and we had counted them as recorded.*

**Where the planning rules come from.** We read these sources only as excerpts in a web search. The pages themselves could not be opened from here, and no single site was checked against its zone: houses in Singapore may have [two or three storeys](https://www.ura.gov.sg/Corporate/Guidelines/Development-Control/Residential/Bungalows/EC); [law 2960 of 1983](https://www.alomaliye.com/1983/11/22/2960-sayili-bogazici-kanunu/) limits building along the Bosphorus; houses-only zones in São Paulo allow [10 m](https://www.saopaulo.sp.leg.br/iah/fulltext/leis/L16402.pdf); low-rise zones in Setagaya, Tokyo, [10 m in principle](https://www.city.setagaya.lg.jp/documents/3853/4-7_kenchikubutunotakasanoseigen.pdf); the low-density zone in Parramatta, Sydney, [9 m](https://participate.cityofparramatta.nsw.gov.au/projects/download/14038/ProjectDocument); the green belt of Seoul covers [greenhouse areas in the south of the city](https://cm.asiae.co.kr/en/article/2024110520084978057) and [Hwajeon-dong](https://cm.asiae.co.kr/en/article/2020052911071939646); villa colonies in Střešovice, Prague, have been [conservation zones](https://www.praha.eu/public/be/24/bb/2567017_1306205_vyhlaska_c._15_1991.pdf) since 1991. For the towns in New Jersey and the other protected areas we have no source, only the map and what is generally known.

## 14. Errors in the data

On 4,307 sites of the eight cities, at least half of the building outlines have recorded floors. There we compared the same buildings with recorded and with estimated floors.

| City | Sites | Estimates against recorded floors | The model against recorded floors | The model against estimates | Share of the misses that data errors could make up, at most | The same, if the floor model had not seen the city |
|---|---|---|---|---|---|---|
| Amsterdam | 200 | 11.2% | 15.4% | 14.5% | 56% | 80% |
| Houston | 1,001 | 8.4% | 17.4% | 17.4% | 31% | 42% |
| London | 773 | 7.3% | 13.7% | 14.8% | 26% | 35% |
| New York | 1,205 | 15.0% | 17.7% | 18.2% | 64% | 97% |
| Prague | 222 | 9.4% | 23.0% | 21.7% | 24% | 31% |
| Rome | 337 | 12.0% | 20.3% | 19.7% | 41% | 74% |
| Seoul | 374 | 10.4% | 23.2% | 20.5% | 25% | 53% |
| Singapore | 195 | 7.9% | 20.4% | 20.1% | 25% | 48% |
| **Average** | 538 | 10.2% | 18.9% | 18.4% | 34% | 55% |

- **The estimates are off by 10.2%.**
- **The model misses by about the same on both:** 18.9% against recorded floors and 18.4% against estimated ones. **So better height data alone would not make the misses smaller.**
- **At most a third of the squared misses (34%) could come from errors in the data.** For a city that the floor model has never seen it is about half (55%). Cities where only some floors are recorded lie somewhere between. Both figures are upper limits: they assume that the errors only add to the misses. In fact they also hide some, because estimates make tall and low buildings look more alike. Against recorded floors the squared misses are larger (0.098), not smaller (0.084).

*The errors of the model are lower here than in section 9, because only well recorded sites count, and because every column is centred on these sites.*

## 15. Looked at after the results

These two checks were not planned. They decide nothing.

- **Does copying win only because floors are estimated?** No. On sites where both the site and its neighbours are at least half recorded, measured on recorded floors alone, the next blocks miss by 10.4%, the surroundings by 11.7% and the model by 18.2% ([script](../pipeline/checks/baseline.py), `errors`).
- **Does it win only because the neighbours touch the site?** No. Without the ring that touches it, the surroundings (about 0.9 to 1.4 km) miss by 12.8% on all sites. With the model added it is 12.2%, better in 18 of 21 city groups but by less than a point (`beyond`).

## 16. How it was checked, and what differs from the brief

**Checks**

- Observed values and the expected values of the model are the same as in the validation, and the city average, distance alone and the model reproduce its errors.
- A second program, written separately, gives the same expected floors, tall floors and coverage for the model, the next blocks, the surroundings, the model plus surroundings and similar places (followed fully), on all 23,191 sites.
- The neighbours of 40 sites were also counted one by one.
- Boosted trees from another library (scikit-learn instead of LightGBM) give the same error on all sites: 20.3%.
- The figures on the page and in the tables come straight from the result files.

**Differences from the brief**

- **Few built neighbours** holds only 39 sites and no city group with 20. We report it without a verdict and show set 4b beside it.
- **Tall floors** were never measured for places of 5 km².
- **The range of the flexible method** uses trees that have seen the city that is checked, so it may look slightly better than it is. Its errors do not have this problem.
- **The surroundings** reach from 0.6 to 1.4 km from the middle of the site, as in the brief, so their first ring is the next blocks.
- **How closely to follow other places** is learned in the other cities. The brief left this open. Plain copying gives nearly the same result (section 9).

**To repeat it:** from `pipeline/`, run `python3 checks/baseline.py trees`, then `rules`, then `sizes`, `errors`, `misses` and `beyond`, and at the end `python3 checks/baseline_page.py`. The likely reasons in `baseline_misses.csv` were written by hand.
