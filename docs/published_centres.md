# Published business centres as main centres

**Task 5c of the height model, 24 December 2026.** On branch `claude/height-drivers`. It changes neither the live model, v2.1.1, nor the map, nor any study area.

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
