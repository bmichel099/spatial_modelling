# The baseline: what an improved model has to beat

**Task 7c of the height model, 25 December 2026.** On branch `claude/height-drivers`. It changes neither the height model, nor the live model, v2.1.1, nor the map.

*Sections 1 to 6 were written and committed before any of these results was seen.*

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
