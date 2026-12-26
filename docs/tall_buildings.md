# Tall buildings: a second measure of height

**Task 3 of the height model, 23 December 2026.** Measured on branch `claude/height-drivers`, merged into main on 26 December 2026. The live model, v2.1.1, and the map do not use it.

**How the sources were read.** F = full text. A = abstract only. D = the provider's own data. S = only an excerpt in a search result.

## Short answer

1. **Every place now has two heights:** average floors, and the floors that its tallest tenth reaches ("tall floors"). Both exist for all 24 cities, for hexagons of about 10 ha and sites of about 70 ha.
2. **Where floors are recorded, tall floors are right on average.** In New York, places above 30 floors match the city's records, with a typical error of 7% (10 ha) and 9% (70 ha).
3. **Where floors are estimated, towers come out about 30% too low.** Average floors hardly suffer.
4. **This can mislead the next steps.** Outside the eight cities with mostly recorded floors, floors near centres and stations are recorded twice as often as elsewhere. Effects on tall floors can then look larger than they are.
5. **A remedy from the literature failed our test** and is not used.

![Average floors and tall floors in Dubai, Riyadh and Kuala Lumpur](images/tall_buildings.png)

## 1. The measure

An average hides towers. A 70 ha site with one 40-floor tower among houses can have an average of 3 floors. So every place now has two heights:

| | What it says |
|---|---|
| **Average floors** | floor area ÷ ground covered by buildings |
| **Tall floors** (`floors_top10`) | the floors that the tallest tenth of the floor area reaches |

To get tall floors, the buildings of a place are sorted by floors, highest first. The value is the number of floors of the building at which the running total reaches a tenth of the floor area. It is computed from the buildings each time, for hexagons of about 10 ha and for sites of about 70 ha, because it cannot be averaged from smaller hexagons.

**Buildings drawn in parts count with the floors of each part.** The brief did not foresee this. The pipeline stores such a building as one average over its outline: the Burj Khalifa has [163 floors](https://www.skyscrapercenter.com/building/burj-khalifa/3) (S), and is stored as 54. A part with only a height is converted with the metres per floor of its own building, if the floors of that building are recorded, and otherwise with those of the city ([floor heights](floor_height.md)). The rule is the same in every city. It matters: without it, places above 30 floors in New York come out 15–17% too low.

## 2. Is it computed right?

| Check | Result |
|---|---|
| A 40-floor tower with 15% of the floor area | 40 floors, as it should be |
| The same tower with 5% | the next building down, as it should be |
| Observed GFA, the input of the live model | identical in all 21 city sets |
| Places with floor area that have both heights | all 248,632, among 232,421 hexagons and 35,719 sites |
| Total floor area at 10 ha, at 70 ha and in the model | the same |

## 3. What it shows

Sites of about 70 ha with at least 5% of the land covered by buildings:

| City | Average floors, typical site | Tall floors, typical site | Tall floors, tallest 5% of sites | Tall floors rest on known floors | The same, tallest 5% of sites |
|---|---|---|---|---|---|
| Houston * | 1.6 | 2.7 | 9 | 93% | 93% |
| Prague * | 3.1 | 8.0 | 15 | 92% | 100% |
| New York * | 2.3 | 3.9 | 23 | 88% | 100% |
| Seoul * | 7.6 | 20.0 | 35 | 86% | 100% |
| Rome * | 2.8 | 5.5 | 10 | 82% | 84% |
| London * | 2.2 | 3.2 | 11 | 81% | 92% |
| Singapore * | 5.3 | 15.0 | 40 | 80% | 100% |
| Dutch cities * | 2.6 | 4.6 | 15 | 50% | 96% |
| Sydney | 1.5 | 2.1 | 10 | 75% | 89% |
| São Paulo | 1.9 | 3.4 | 21 | 50% | 91% |
| Tokyo | 3.0 | 6.1 | 21 | 43% | 99% |
| Istanbul | 4.0 | 6.0 | 25 | 29% | 93% |
| Dubai | 3.2 | 4.4 | 40 | 25% | 100% |
| Kuala Lumpur | 2.8 | 5.7 | 36 | 24% | 97% |
| Manila | 1.9 | 2.8 | 24 | 22% | 100% |
| Santiago | 1.7 | 2.5 | 18 | 22% | 93% |
| Nairobi | 1.4 | 2.6 | 15 | 16% | 88% |
| Bangkok | 2.7 | 3.9 | 19 | 8% | 89% |
| Dhaka | 2.4 | 3.5 | 9 | 7% | 71% |
| Cairo | 2.6 | 4.3 | 11 | 4% | 46% |
| Riyadh | 3.0 | 4.0 | 9 | 1% | 20% |

*\* One of the eight cities (the Dutch cities count as one) with mostly recorded floors. "Known" means a recorded count, a recorded height or mapped parts. In Sydney about half of the recorded heights are themselves estimates ([why it does not count](height_drivers.md)).*

- **Riyadh is mostly an estimate.** Tall floors rest on known floors in 1% of its sites, and in 20% of its tallest ones. King Abdullah Financial District is recorded: the PIF Tower has 72 floors, as in [the Skyscraper Center](https://www.skyscrapercenter.com/riyadh/capital-market-authority-tower/8774/) (S).
- **Dubai and Kuala Lumpur are known at the top.** Their tallest sites rest on known floors almost everywhere, their ordinary sites mostly do not.

## 4. Is it right?

**Against official or measured heights:**

| | Places | Typical error | Ours ÷ official |
|---|---|---|---|
| **New York**, [city records](https://data.cityofnewyork.us/resource/64uk-42ks) (D), 10 ha, all | 4,884 | 15% | 1.07 |
| above 30 floors | 174 | **7%** | **1.00** |
| 70 ha, all | 816 | 14% | 1.00 |
| 13–30 floors | 153 | 19% | 0.87 |
| above 30 floors | 50 | **9%** | **0.99** |
| **São Paulo**, laser survey, areas of about 30 ha, floors mostly known | 38 | 15% | 1.10 |
| floors mostly estimated | 10 | 26% | **0.74** |
| **Dutch cities**, national laser survey, 10 ha, all | 7,963 | 18% | 1.07 |
| above 12 floors, tallest tenth mostly estimated | 81 | 35% | **0.66** |

**If no floors were recorded at all.** This is the worst case. We hide the recorded floors and compare the estimates with them, in parts of the city that the floor model did not see. Average of 18 city sets:

| | Typical error | Ours ÷ recorded, all places | Ours ÷ recorded, places with tall floors above 12 | R² |
|---|---|---|---|---|
| Average floors, 10 ha | 13% | 1.02 | 0.94 | 0.78 |
| **Tall floors, 10 ha** | 24% | 0.91 | **0.70** | 0.69 |
| Average floors, 70 ha | 11% | 1.01 | 0.96 | 0.81 |
| **Tall floors, 70 ha** | 25% | 0.88 | **0.68** | 0.68 |

- Part of the 30% comes from picking places by their true value. Picked by our own value, places above 12 floors are 8% too low at 10 ha and 17% at 70 ha.
- Differences between places also shrink. If one site is really twice as tall as another, our tall floors show it as about 1.6 times.

**Recorded floors are not spread evenly.** Share of 10 ha hexagons whose tallest tenth rests on known floors, comparing quarters of each city:

| | Near the main centre | Far from it | Near stations | Far from them |
|---|---|---|---|---|
| The eight cities | 81% | 70% | 82% | 66% |
| The other thirteen | **30%** | **15%** | **29%** | **13%** |

So in the thirteen, a tower near a station is often counted right, and a tower elsewhere is often estimated too low. A rough calculation: 16 points more known floors near stations, times a shortfall of 10–30%, makes a station look 2–6% better for tall floors than it is.

## 5. A remedy for estimated towers

### How the result will be read

**Written before running it.** Where floors are not recorded, they are estimated, and an estimate is an average of what is likely. Estimates therefore vary less than real buildings, and a measure of the tallest buildings comes out too low. The literature on poverty maps has the same problem, and solves it by giving every estimate an error drawn from the known ones, many times over, and averaging the result.

The test uses buildings whose floors are recorded, but hides them. Errors are drawn from other cities only, so that the remedy works the same way in every city. It works if:

1. the level of tall floors (ours ÷ recorded, over all places) comes closer to one in at least three quarters of the cities, for both sizes;
2. the typical error over all places, as an average of the cities, does not rise by more than one point for either size;
3. where floors really are missing, the surveys agree: ours ÷ survey comes closer to one in the places of the Dutch cities and São Paulo whose tallest tenth is mostly estimated.

If one of the three fails, the remedy is not proposed. If it works, it is a proposal, and nothing changes before it is agreed.

Places with towers are shown too, but are no test: they are picked by their true value, so even a right measure comes out too low there.

*This rule was committed before the test ran (commit `ec32359`).*

### The result: it fails

| | As now | With the remedy | Rule |
|---|---|---|---|
| Level over all places, 10 ha / 70 ha | 0.91 / 0.88 | 1.20 / 1.19 | closer to one in 7 of 18 cities, 14 needed: **fails** |
| Typical error, 10 ha / 70 ha | 24% / 25% | 32% / 33% | rises by 8 points, 1 allowed: **fails** |
| Dutch cities, mostly estimated places, 10 ha / 70 ha | 1.02 / 1.11 | 1.28 / 1.38 | further from one: **fails** |
| São Paulo, mostly estimated areas | 0.74 | 0.93 | closer to one |

It does help where there are towers (0.70 → 0.88 at 10 ha). But it probably also puts towers in places that have none, and most places have none. On made-up cities the code recovers the right answer, so a coding error is unlikely. Real errors may simply differ too much from city to city, but we did not test that.

**The sources.** Poverty maps derive such measures [from the full distribution instead of the predictions](https://scispace.com/papers/micro-level-estimation-of-poverty-and-inequality-56fhawm1z0) (F), [by simulation](https://scispace.com/papers/small-area-estimation-of-poverty-indicators-1t3bzpp8eg) (A), because predictions have [too small a spread](https://scispace.com/papers/percentile-adjusted-estimation-of-poverty-indicators-for-gu7mts3qji) (A). Decision trees, which our floor model uses, are known to [estimate small values too high and large values too low](https://scispace.com/papers/evaluation-of-six-methods-for-correcting-bias-in-estimates-4m01t90qbd) (A). Borrowing the error of a similar case is called [local residual draws](https://scispace.com/papers/tuning-multiple-imputation-by-predictive-mean-matching-and-ek55s1a483) (A).

**What the full paper adds** (read after the test). The [method behind poverty maps](https://scispace.com/papers/micro-level-estimation-of-poverty-and-inequality-56fhawm1z0) (F) draws two errors, one shared by all households of a place and one per household, from a survey that represents the whole population. Our test drew both kinds of error, but not from such a survey: buildings with recorded floors are not a random sample, and the errors came from other cities. The paper also warns about size. The error of an estimate falls to about 5% only at 15,000 households; for 100 it is about 15%, and it would be "ill advised" to go smaller. Our places hold about 190 buildings (10 ha) to 1,000 (70 ha), which is the small end. This explains why the typical error rose. It does not explain why the level came out too high, which points to the errors not being transferable between cities.

## 6. What it means for the next tasks

Decided on 23 December 2026, after this result:

1. **Average floors stay the main outcome.** They hold up with estimated floors.
2. **An effect on tall floors counts only if it also holds in the eight cities,** in the same direction and with at least half the size it has in all cities. The effect in the eight cities is the main figure. The rule is written out in [terrain and airports](terrain_airports.md#2-the-rule-for-each-input).
3. **No correction for uneven recording alone.** Uneven recording makes a station look 2–6% better than it is, but estimated floors also shrink every difference between places. The two pull in opposite directions and roughly cancel out, so correcting only one would add an error.
4. **Task 6 corrects both together,** for tall floors as well as average floors, by comparing effects on recorded and on estimated floors in the eight cities. *Done on 24 December 2026:* the two errors do nearly cancel out. A station goes with +39% on tall floors before and +35 to +37% after ([errors in the height data](height_errors.md)).

## 7. What is still wrong

- **Errors in the source stay.** Merdeka 118 has [118 floors](https://www.skyscrapercenter.com/building/merdeka-118/10115) (S), but the open map draws it in parts of 69 and 23 floors, so its hexagon shows 69. Kingdom Centre in Riyadh has [41 floors](https://skyscrapercenter.com/city/riyadh) (S) and no recorded count. It comes out at 51 from its height.
- **Marina 101 in Dubai counts as 5 floors,** because its mapped parts cover only 47% of the outline.
- **Three of 248,632 places have tall floors more than a tenth below their average,** which should not be possible. The average still uses the metres per floor of the city. None of the three has enough buildings to be used. Using a building's own figure there too would change no city's floor area by more than 0.1%.

## How to repeat it

Step 11 (`s11_observed_gfa.py`) writes `hex_floors.parquet`. From `pipeline/`: `python3 checks/tall_buildings.py example|cities|where_known|new_york|sao_paulo|dutch|estimated|spread|spread_real|picture`. The Dutch parts need `CITYSET=nl`.
