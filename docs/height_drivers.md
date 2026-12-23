# What drives building height, and what drives ground coverage?

**23 December 2026. A test on the data of v2.1.1. It changes neither the model nor the map.** It follows a review of the model that proposes to explain building height (average floors) instead of floor area, with one equation and without the density of the surroundings.

**Result, added after the test.** A rail station and a tram stop go with taller buildings. Street junctions, water and parks only change ground coverage, and for parks that is just the land the park takes. Minutes to the main centre and access to jobs fail the rule: they overlap, so neither has a clear effect of its own next to the other. In cities the equation has not seen, the drivers explain about a fifth of the differences in height.

**After the decisions that followed** (section 11), with one measure of position: minutes to the main centre passes for height and for coverage, and the park drops out. Whether the station effect is more than placement was then tested, and the test does not settle it ([height_timing.md](height_timing.md)).

*Sections 1 and 2 were written and committed before the test was run ([commit 1477d4f](https://github.com/bmichel099/spatial_modelling/commit/1477d4f)) and have not been changed. The results follow from section 3.*

## 1. The rule for keeping a driver

Floor area per hectare = average floors × ground coverage. In logs, the effect of a driver on floor area is therefore exactly its effect on floors plus its effect on coverage.

A driver stays in the height equation if all four hold for **average floors**:

1. its 95% range excludes zero;
2. at least three quarters of the cities that have it agree on the direction;
3. the direction is the same in the cities with mostly recorded floors;
4. the direction is the same under every other choice in the last table of the script: without the wider area, every city counting the same, mostly recorded floors only, a Poisson model, and jobs within 15 minutes instead of access to all jobs.

A driver that fails on floors but passes on **coverage** belongs in the coverage equation. A driver that fails on both leaves.

**Where the rule leaves room, this is how it is applied:**

- **Coverage** has to pass the same four conditions, measured on coverage. The script prints its last table for floors only, so the same table is made for coverage with the script's own functions (`checks/height_drivers_more.py`).
- **The range decides, not the P-value.** The range leaves out one city at a time (CV3, t with G − 1 degrees of freedom). If the wild bootstrap P-value is above 0.05 although the range excludes zero, the driver passes and is marked *borderline*. (Since task 5 the word means something else: exactly the minimum number of agreeing cities, or one below it. See [the height model](height_model.md#1-what-is-fixed-before-the-fit).)
- **Cities** are the 21 city sets. The four Dutch cities count as one, so three quarters means at least 16 of 21.
- **One city drives a result** if leaving it out reverses the direction or brings zero into the 95% range.
- **Expected directions.** Closer to the main centre, more jobs within reach, a station, a tram stop, water and a park: taller. More street junctions: more coverage; no expectation for height. A driver that passes the rule against its expected direction is reported as such, because the review also asks for a reason in urban economics.
- **Nothing is added, dropped or redefined after seeing the results.** Anything that looks worth changing is listed as a question.

## 2. What was checked before running

The tables of all 24 cities exist (21 files, the four Dutch cities share one), with 173,269 built hexagons and no missing value in any input. All files, columns and functions that the script needs exist under the names it uses.

Five points differ from how the review describes them, or limit what the test can show:

| Point | What the repository holds | What is done about it |
|---|---|---|
| "Nine cities with mostly recorded floors" | "Recorded" also counts recorded **heights** divided by metres per floor. In six of the nine (New York, Houston, London, Sydney, Amsterdam, Rome) heights supply more than counted floors. In **Sydney**, 34 of the 71 points are heights that Microsoft estimated from imagery, so only 37% is really recorded | The script runs as written, with nine cities. The result without Sydney is shown next to it |
| Height and coverage are measured separately | Where floors are not recorded, the floor model estimates them from, among others, the ground coverage and the size of the buildings within 50 to 500 m. In the other 12 city sets, "floors" therefore partly repeats coverage | Condition 3 of the rule matters more than the review suggests |
| The last table of the script | Covers floors only | Repeated for coverage |
| Reporting standard: weight of each city, effect without each city | The script prints only the lowest and highest effect without one city | Printed city by city |
| R² in unseen cities | The script measures hexagons of about 10 ha. The review quotes sites of about 70 ha | Both are given |

Water means water bodies above 10 ha (rivers, lakes, harbours, sea; no canals) and parks are those above 5 ha. Both distances are straight lines to the nearest edge.

## 3. The result

The script ran exactly as it was given ([`height_drivers.py`](../pipeline/checks/height_drivers.py)). The effects on floors and coverage add up to the effect on floor area (largest gap in logs: 4 × 10⁻¹⁵). A second calculation, with plain least squares refitted for every city left out, gives the same effects and errors.

| Driver | Effect on height (average floors) | Effect on ground coverage | By the rule | Remark |
|---|---|---|---|---|
| Rail station at 400 m that reaches 40 others, none before | +19.6% (+14.6 to +24.9) | +8.9% (+4.0 to +13.9) | **Height** | 20 of 21 cities agree on floors, only 15 on coverage |
| Tram stop at 400 m, none before | +23.0% (+12.6 to +34.4) | +17.8% (+10.3 to +25.9) | **Height**, just | 13 of 17 cities agree on floors, the fewest that pass; 11 on coverage |
| 50% more street junctions | −1.0% (−2.3 to +0.3) | +8.5% (+6.1 to +10.9) | **Coverage only** | No effect on floors |
| Water at 400 m instead of 2 km | +3.6% (−0.5 to +7.8) | −18.1% (−22.9 to −13.1) | **Coverage only** | More than half of it is the water itself (section 7) |
| Park at 400 m instead of 2 km | +0.5% (−2.1 to +3.1) | −12.9% (−15.5 to −10.1) | **Coverage only** | All of it is the park itself (section 7) |
| 20 minutes by car from the main centre instead of 30 | +6.9% (−0.2 to +14.4) | +2.2% (−1.8 to +6.3) | **Neither** | 15 of 21 cities agree on floors; hidden by access to jobs (section 7) |
| Twice the jobs within reach by car, near ones counting more | +9.6% (−2.5 to +23.2) | +21.7% (+11.1 to +33.3) | **Neither** | Range on floors includes zero; only 14 of 21 cities agree on coverage |

*Effect with its 95% range, leaving out one city at a time. Everything is measured against the average of the city.*

- **Kept for height:** rail station and tram stop.
- **Kept for coverage:** street junctions, water and park.
- **Leave both equations:** minutes to the main centre and access to jobs.

**How sure is each one?**

- **Rail station: the firmest.** The direction is the same in 20 of 21 city sets (Nairobi differs) and in all nine with mostly recorded floors. The effect stays between +18.7% and +21.0% whichever city is left out, and between +19% and +23% under every other choice.
- **Tram stop: weaker.** One city fewer and it would fail. Three city sets carry 63% of the weight: the Dutch cities (35%), Istanbul (15%) and Prague (14%). The method's authors [warn that ranges can be off when few groups carry the result](https://scispace.com/papers/cluster-robust-inference-a-guide-to-empirical-practice-u5ekmpht) (excerpts). Still, the range stays above zero whichever city is left out. The four that go the other way (Bangkok, Cairo, Dhaka, Santiago) weigh 3.5% together.
- **Street junctions: firm on coverage,** with 20 of 21 city sets agreeing. On height the effect is about zero (−2.3 to +0.3%).
- **Water and parks: firm as figures, less so as drivers.** Much of the effect is the land that the water or the park takes up.
- **Minutes and access to jobs: open.** On floor area as a whole both pass all four conditions. Split into height and coverage, neither does.

**No single city decides any of the five drivers that are kept.** The two measures of position are close calls on height. Leaving out any one of Seoul, Cairo, Istanbul or Riyadh would give minutes to the main centre a clear effect, most of all Seoul (+9.8%, range +5.4 to +14.5). Leaving out New York would do the same for access to jobs (+11.6%, range +0.1 to +24.4).

## 4. All tables of the test

### Average floors, all cities

21 city sets, 173,269 hexagons, R² in cities not seen 0.20.

| Driver | Effect | 95% range | P | Lowest and highest without one city | Effective cities | Same direction |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +6.9% | −0.2 to +14.4 | 0.062 | +5.9 to +9.8 | 16.1 | 15 of 21 |
| Access to jobs | +9.6% | −2.5 to +23.2 | 0.12 | +5.4 to +11.8 | 14.9 | 16 of 21 |
| Rail station | +19.6% | +14.6 to +24.9 | <0.001 | +18.7 to +21.0 | 9.9 | 20 of 21 |
| Tram stop | +23.0% | +12.6 to +34.4 | 0.013 | +20.3 to +24.8 | 5.6 | 13 of 17 |
| Street junctions | −1.0% | −2.3 to +0.3 | 0.13 | −1.3 to −0.8 | 17.7 | 14 of 21 |
| Water | +3.6% | −0.5 to +7.8 | 0.076 | +2.8 to +4.5 | 14.9 | 10 of 21 |
| Park | +0.5% | −2.1 to +3.1 | 0.75 | +0.2 to +1.5 | 12.6 | 15 of 21 |

### Average floors, the nine cities with mostly recorded floors

9 city sets, 64,351 hexagons, R² in cities not seen 0.19. With so few cities, the ranges are wide.

| Driver | Effect | 95% range | P | Lowest and highest without one city | Effective cities | Same direction |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +2.8% | −13.4 to +22.1 | 0.71 | +1.3 to +10.8 | 5.6 | 6 of 9 |
| Access to jobs | +9.6% | −24.8 to +59.7 | 0.77 | −4.9 to +18.7 | 4.9 | 7 of 9 |
| Rail station | +20.7% | +9.3 to +33.2 | 0.015 | +18.7 to +24.8 | 4.6 | 9 of 9 |
| Tram stop | +39.1% | +22.4 to +58.1 | 0.004 | +35.0 to +43.9 | 5.5 | 8 of 8 |
| Street junctions | −1.7% | −3.5 to +0.2 | 0.11 | −2.1 to −1.3 | 6.7 | 6 of 9 |
| Water | +4.6% | −1.4 to +11.1 | 0.16 | +2.7 to +5.6 | 6.8 | 4 of 9 |
| Park | −0.5% | −4.8 to +4.0 | 0.88 | −1.0 to +1.3 | 6.1 | 4 of 9 |

### Ground coverage, all cities

R² in cities not seen 0.16.

| Driver | Effect | 95% range | P | Lowest and highest without one city | Effective cities | Same direction |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +2.2% | −1.8 to +6.3 | 0.26 | +0.8 to +3.2 | 16.1 | 13 of 21 |
| Access to jobs | +21.7% | +11.1 to +33.3 | <0.001 | +19.2 to +23.3 | 14.9 | 14 of 21 |
| Rail station | +8.9% | +4.0 to +13.9 | 0.019 | +7.7 to +10.0 | 9.9 | 15 of 21 |
| Tram stop | +17.8% | +10.3 to +25.9 | 0.010 | +14.8 to +19.1 | 5.6 | 11 of 17 |
| Street junctions | +8.5% | +6.1 to +10.9 | <0.001 | +8.1 to +9.4 | 17.7 | 20 of 21 |
| Water | −18.1% | −22.9 to −13.1 | <0.001 | −19.5 to −16.8 | 14.9 | 21 of 21 |
| Park | −12.9% | −15.5 to −10.1 | <0.001 | −13.3 to −12.3 | 12.6 | 19 of 21 |

### Ground coverage, the nine cities with mostly recorded floors

R² in cities not seen 0.13.

| Driver | Effect | 95% range | P | Lowest and highest without one city | Effective cities | Same direction |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +1.5% | −5.2 to +8.6 | 0.56 | +0.3 to +3.8 | 5.6 | 7 of 9 |
| Access to jobs | +7.8% | −4.8 to +21.9 | 0.11 | +3.2 to +11.0 | 4.9 | 4 of 9 |
| Rail station | +14.6% | +9.8 to +19.6 | 0.006 | +12.8 to +15.6 | 4.6 | 9 of 9 |
| Tram stop | +18.1% | +11.4 to +25.4 | 0.010 | +16.5 to +19.9 | 5.5 | 6 of 8 |
| Street junctions | +7.0% | +4.2 to +9.8 | 0.002 | +6.3 to +7.9 | 6.7 | 9 of 9 |
| Water | −18.8% | −26.1 to −10.7 | 0.002 | −21.1 to −16.9 | 6.8 | 9 of 9 |
| Park | −12.3% | −15.9 to −8.7 | <0.001 | −13.1 to −11.4 | 6.1 | 9 of 9 |

### Floor area = floors × coverage, all cities

| Driver | Floors | Coverage | Floor area | In logs: floors + coverage = floor area |
|---|---|---|---|---|
| Minutes to the main centre | +6.9% | +2.2% | +9.2% | +0.0663 +0.0216 = +0.0879 |
| Access to jobs | +9.6% | +21.7% | +33.4% | +0.0919 +0.1963 = +0.2883 |
| Rail station | +19.6% | +8.9% | +30.3% | +0.1793 +0.0850 = +0.2643 |
| Tram stop | +23.0% | +17.8% | +45.0% | +0.2073 +0.1641 = +0.3714 |
| Street junctions | −1.0% | +8.5% | +7.4% | −0.0098 +0.0815 = +0.0717 |
| Water | +3.6% | −18.1% | −15.2% | +0.0353 −0.2000 = −0.1647 |
| Park | +0.5% | −12.9% | −12.4% | +0.0047 −0.1376 = −0.1329 |

### Floor area per hectare, all cities

For information: the rule is about its two parts. R² in cities not seen 0.24. On floor area, every driver but the tram stop passes the four conditions.

| Driver | Effect | 95% range | P | Lowest and highest without one city | Effective cities | Same direction |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +9.2% | +0.7 to +18.4 | 0.032 | +7.4 to +12.0 | 16.1 | 17 of 21 |
| Access to jobs | +33.4% | +15.3 to +54.4 | 0.003 | +29.7 to +37.5 | 14.9 | 16 of 21 |
| Rail station | +30.3% | +22.6 to +38.4 | <0.001 | +28.0 to +31.5 | 9.9 | 18 of 21 |
| Tram stop | +45.0% | +30.6 to +60.9 | 0.006 | +41.3 to +47.9 | 5.6 | 12 of 17 |
| Street junctions | +7.4% | +5.3 to +9.7 | <0.001 | +7.1 to +8.0 | 17.7 | 21 of 21 |
| Water | −15.2% | −21.5 to −8.4 | 0.002 | −16.9 to −13.7 | 14.9 | 18 of 21 |
| Park | −12.4% | −16.4 to −8.3 | <0.001 | −13.1 to −11.0 | 12.6 | 16 of 21 |

### Average floors, other choices (effect in %)

| Driver | Main equation | Without the wider area | Every city counts the same | Mostly recorded floors | Poisson | Jobs within 15 min instead |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +6.9 | +7.4 | +6.4 | +2.8 | +10.5 | +6.2 |
| Access to jobs | +9.6 | +10.0 | +12.0 | +9.6 | +10.9 | +3.9 |
| Rail station | +19.6 | +19.2 | +19.6 | +20.7 | +23.3 | +19.5 |
| Tram stop | +23.0 | +22.1 | +23.9 | +39.1 | +31.0 | +22.5 |
| Street junctions | −1.0 | −1.0 | −0.4 | −1.7 | −2.0 | −1.0 |
| Water | +3.6 | +2.0 | +1.5 | +4.6 | +4.0 | +3.6 |
| Park | +0.5 | +0.1 | +1.5 | −0.5 | +1.5 | +0.4 |

### Ground coverage, other choices (effect in %)

| Driver | Main equation | Without the wider area | Every city counts the same | Mostly recorded floors | Poisson | Jobs within 15 min instead |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +2.2 | +2.3 | +3.0 | +1.5 | +2.6 | +1.9 |
| Access to jobs | +21.7 | +22.3 | +24.0 | +7.8 | +19.8 | +7.1 |
| Rail station | +8.9 | +8.5 | +9.0 | +14.6 | +5.9 | +8.7 |
| Tram stop | +17.8 | +20.8 | +17.6 | +18.1 | +15.6 | +17.1 |
| Street junctions | +8.5 | +8.5 | +8.7 | +7.0 | +6.8 | +8.4 |
| Water | −18.1 | −18.0 | −17.2 | −18.8 | −17.1 | −18.1 |
| Park | −12.9 | −12.7 | −12.1 | −12.3 | −12.4 | −13.0 |

### The rule, condition by condition

| Driver | Measured on | 1. Range excludes zero | 2. Three quarters of cities agree | 3. Same with recorded floors | 4. Same under every other choice | Result |
|---|---|---|---|---|---|---|
| Minutes to the main centre | floors | **no** | **no** (15 of 21) | yes | yes | fails |
|  | coverage | **no** | **no** (13 of 21) | yes | yes | fails |
| Access to jobs | floors | **no** | yes (16 of 21) | yes | yes | fails |
|  | coverage | yes | **no** (14 of 21) | yes | yes | fails |
| Rail station | floors | yes | yes (20 of 21) | yes | yes | **passes** |
|  | coverage | yes | **no** (15 of 21) | yes | yes | fails |
| Tram stop | floors | yes | yes (13 of 17) | yes | yes | **passes** |
|  | coverage | yes | **no** (11 of 17) | yes | yes | fails |
| Street junctions | floors | **no** | **no** (14 of 21) | yes | yes | fails |
|  | coverage | yes | yes (20 of 21) | yes | yes | **passes** |
| Water | floors | **no** | **no** (10 of 21) | yes | yes | fails |
|  | coverage | yes | yes (21 of 21) | yes | yes | **passes** |
| Park | floors | **no** | **no** (15 of 21) | **no** | **no** | fails |
|  | coverage | yes | yes (19 of 21) | yes | yes | **passes** |

### With and without Sydney (effect in %, with its 95% range)

About half of Sydney's "recorded" floor area rests on heights that were themselves estimated from imagery (section 2). Leaving it out changes one direction only, that of a park on floors, which is close to zero either way.

| Driver | Floors, nine cities | Floors, without Sydney | Coverage, nine cities | Coverage, without Sydney |
|---|---|---|---|---|
| Minutes to the main centre | +2.8 (−13.4 to +22.1) | +2.1 (−23.0 to +35.5) | +1.5 (−5.2 to +8.6) | +3.8 (−0.9 to +8.8) |
| Access to jobs | +9.6 (−24.8 to +59.7) | +12.5 (−39.5 to +109.3) | +7.8 (−4.8 to +21.9) | +3.2 (−4.7 to +11.7) |
| Rail station | +20.7 (+9.3 to +33.2) | +18.7 (+8.4 to +30.0) | +14.6 (+9.8 to +19.6) | +14.9 (+9.4 to +20.6) |
| Tram stop | +39.1 (+22.4 to +58.1) | +35.5 (+18.5 to +54.9) | +18.1 (+11.4 to +25.4) | +17.8 (+10.5 to +25.7) |
| Street junctions | −1.7 (−3.5 to +0.2) | −1.6 (−3.8 to +0.6) | +7.0 (+4.2 to +9.8) | +7.0 (+3.7 to +10.4) |
| Water | +4.6 (−1.4 to +11.1) | +3.9 (−3.7 to +12.0) | −18.8 (−26.1 to −10.7) | −18.5 (−27.4 to −8.5) |
| Park | −0.5 (−4.8 to +4.0) | +1.3 (−1.6 to +4.2) | −12.3 (−15.9 to −8.7) | −11.4 (−15.5 to −7.0) |

## 5. City by city

**How much each city weighs in each effect, in %.** It is the share of a driver's variation that the other drivers do not explain. "Effective cities" in section 4 sums this up: the station effect rests on the equivalent of ten equal cities, the tram effect on fewer than six.

| City | Minutes to the main centre | Access to jobs | Rail station | Tram stop | Street junctions | Water | Park |
|---|---|---|---|---|---|---|---|
| Bangkok | 6.5 | 11.0 | 4.8 | 0.8 | 7.9 | 10.8 | 2.7 |
| Cairo | 4.5 | 7.6 | 2.6 | 0.6 | 8.5 | 3.6 | 1.1 |
| Dhaka | 5.0 | 7.8 | 0.4 | 1.0 | 4.4 | 7.1 | 0.5 |
| Dubai | 4.7 | 2.2 | 1.0 | 3.1 | 4.7 | 3.0 | 2.1 |
| Dutch cities (4) | 5.8 | 3.8 | 3.8 | 34.6 | 8.2 | 8.1 | 7.3 |
| Houston | 3.9 | 0.9 | 0.1 | 6.8 | 3.7 | 5.0 | 5.8 |
| Istanbul | 2.9 | 1.7 | 3.9 | 14.7 | 4.0 | 2.7 | 3.6 |
| Kuala Lumpur | 9.5 | 6.7 | 4.2 | 0.0 | 6.4 | 6.0 | 4.2 |
| London | 3.3 | 6.2 | 17.2 | 5.3 | 5.7 | 5.4 | 15.0 |
| Manila | 2.9 | 5.6 | 1.3 | 0.0 | 4.0 | 6.7 | 0.7 |
| Nairobi | 3.6 | 3.0 | 0.4 | 0.6 | 2.8 | 0.3 | 0.6 |
| New York | 4.8 | 3.3 | 8.4 | 2.1 | 4.0 | 8.9 | 10.7 |
| Prague | 0.5 | 0.4 | 2.0 | 14.0 | 1.3 | 1.1 | 1.5 |
| Riyadh | 4.7 | 6.3 | 2.1 | 0.0 | 4.2 | 0.2 | 2.5 |
| Rome | 1.9 | 1.6 | 2.4 | 5.6 | 2.0 | 1.1 | 2.8 |
| Santiago | 3.2 | 3.0 | 3.5 | 1.0 | 4.2 | 1.3 | 3.0 |
| Seoul | 11.0 | 10.6 | 11.7 | 0.0 | 8.3 | 6.8 | 6.9 |
| Singapore | 1.3 | 0.7 | 3.1 | 0.0 | 2.1 | 3.1 | 3.0 |
| Sydney | 9.8 | 8.0 | 4.1 | 4.5 | 3.6 | 4.6 | 10.9 |
| São Paulo | 4.7 | 4.8 | 4.2 | 0.6 | 5.4 | 4.6 | 5.6 |
| Tokyo | 5.2 | 4.8 | 18.8 | 4.6 | 4.6 | 9.6 | 9.5 |

**Effect of each driver on floors, in each city alone, in %.** Single cities are noisy; the table serves to count directions. A dash means that the city has no such thing.

| City | Minutes to the main centre | Access to jobs | Rail station | Tram stop | Street junctions | Water | Park |
|---|---|---|---|---|---|---|---|
| Bangkok | +9.0 | +6.7 | +25.4 | −6.9 | −1.4 | +5.8 | +3.2 |
| Cairo | −0.1 | +29.0 | +9.2 | −11.5 | +3.4 | +20.1 | +17.3 |
| Dhaka | +4.0 | +6.6 | +8.3 | −8.9 | +0.6 | +7.5 | −2.7 |
| Dubai | +9.7 | +33.7 | +89.5 | +2.4 | +1.5 | +14.9 | +4.2 |
| Dutch cities (4) | +13.0 | −1.3 | +27.1 | +20.3 | +1.8 | −1.1 | −2.1 |
| Houston | +8.5 | +23.8 | +15.1 | +69.0 | −4.3 | −0.6 | +5.6 |
| Istanbul | −3.4 | +27.1 | +2.4 | +11.1 | −0.4 | −18.7 | +0.7 |
| Kuala Lumpur | +12.0 | +2.0 | +29.3 | – | −3.5 | −1.1 | +4.7 |
| London | +18.4 | −8.3 | +12.6 | +17.0 | −0.9 | +16.6 | −0.1 |
| Manila | +9.8 | +8.3 | +17.1 | – | −1.7 | −3.2 | +2.7 |
| Nairobi | +21.3 | +0.7 | −5.7 | +12.7 | −0.3 | −1.4 | +20.4 |
| New York | +33.5 | −16.9 | +17.0 | +32.3 | −4.9 | +6.8 | −4.1 |
| Prague | −7.0 | +12.2 | +10.5 | +45.2 | −1.3 | −17.3 | +12.7 |
| Riyadh | −6.2 | +2.6 | +4.4 | – | +0.5 | −11.7 | −0.3 |
| Rome | +30.0 | +17.7 | +3.7 | +5.9 | +5.3 | −19.2 | +7.5 |
| Santiago | +23.9 | −20.4 | +24.0 | −23.6 | −3.3 | +16.0 | +6.0 |
| Seoul | −13.7 | +38.4 | +28.1 | – | −2.2 | +9.5 | +3.6 |
| Singapore | −0.8 | +34.2 | +41.1 | +140.8 | +1.7 | −1.4 | +4.3 |
| Sydney | +7.3 | +0.6 | +44.3 | +62.7 | −2.3 | +8.9 | −7.7 |
| São Paulo | +12.6 | +21.3 | +25.8 | +31.2 | −3.6 | −3.6 | +0.5 |
| Tokyo | +28.6 | −2.1 | +19.5 | +13.3 | −3.4 | +1.8 | +2.7 |

**Effect of each driver on coverage, in each city alone, in %.**

| City | Minutes to the main centre | Access to jobs | Rail station | Tram stop | Street junctions | Water | Park |
|---|---|---|---|---|---|---|---|
| Bangkok | +1.8 | +32.5 | −2.2 | +30.6 | +9.2 | −16.2 | −11.6 |
| Cairo | −7.6 | +24.4 | +3.8 | −3.3 | +6.9 | −10.5 | −8.9 |
| Dhaka | −0.7 | +27.3 | −23.8 | −21.6 | +12.3 | −1.4 | −25.4 |
| Dubai | +10.7 | +3.0 | +21.2 | +66.2 | +4.6 | −33.0 | +7.2 |
| Dutch cities (4) | +21.4 | −22.6 | +15.4 | +29.0 | 0.0 | −10.4 | −17.5 |
| Houston | −0.8 | −6.6 | +38.4 | +16.9 | +5.2 | −31.6 | −3.2 |
| Istanbul | +1.4 | −20.7 | +5.3 | +12.0 | +17.7 | −15.3 | −5.8 |
| Kuala Lumpur | +0.4 | +7.3 | +0.5 | – | +9.8 | −21.5 | −9.2 |
| London | +7.0 | +1.1 | +12.8 | +25.7 | +10.3 | −2.9 | −14.4 |
| Manila | −5.8 | +61.9 | +3.3 | – | +11.0 | −14.0 | −12.6 |
| Nairobi | +0.8 | +68.9 | −4.1 | +26.4 | +12.1 | −8.5 | −9.8 |
| New York | +4.9 | +15.6 | +11.1 | −13.2 | +8.6 | −21.6 | −12.6 |
| Prague | +23.7 | −11.0 | +12.9 | +17.8 | +6.8 | −15.8 | −11.5 |
| Riyadh | −17.5 | +21.9 | −15.1 | – | +11.7 | −53.9 | +3.3 |
| Rome | +4.1 | −2.1 | +14.8 | +5.7 | +14.1 | −4.7 | −8.5 |
| Santiago | −6.3 | +41.1 | −1.2 | +18.4 | +10.9 | −26.3 | −23.9 |
| Seoul | +1.4 | +0.2 | +21.8 | – | +4.3 | −10.2 | −7.5 |
| Singapore | +10.9 | −38.4 | +17.6 | −79.2 | +5.8 | −21.9 | −11.5 |
| Sydney | −2.1 | +17.1 | +12.5 | +24.5 | +6.6 | −21.4 | −16.4 |
| São Paulo | +11.8 | −13.8 | −3.4 | −44.8 | +14.7 | −36.3 | −13.5 |
| Tokyo | −2.3 | +20.9 | +12.9 | −4.6 | +10.2 | −23.2 | −18.0 |

**Effect on floors without one city, in %, with its 95% range.** Bold: leaving out this city changes whether the range includes zero.

| Without | Minutes to the main centre | Access to jobs | Rail station | Tram stop | Street junctions | Water | Park |
|---|---|---|---|---|---|---|---|
| Bangkok | +6.8 (−0.7 to +14.9) | +10.6 (−3.0 to +26.0) | +19.4 (+14.2 to +24.8) | +23.4 (+12.7 to +35.1) | −1.0 (−2.4 to +0.5) | +3.3 (−1.2 to +8.0) | +0.4 (−2.2 to +3.0) |
| Cairo | **+7.6 (+0.1 to +15.5)** | +7.6 (−4.8 to +21.7) | +20.0 (+14.8 to +25.4) | +23.9 (+13.4 to +35.4) | **−1.3 (−2.5 to −0.2)** | +2.8 (−1.0 to +6.8) | +0.2 (−2.2 to +2.7) |
| Dhaka | +6.9 (−0.5 to +14.8) | +8.7 (−4.3 to +23.6) | +19.7 (+14.7 to +25.0) | +23.4 (+12.7 to +35.0) | −1.0 (−2.3 to +0.3) | +3.2 (−1.1 to +7.6) | +0.5 (−2.0 to +3.1) |
| Dubai | +7.0 (−0.4 to +14.9) | +9.0 (−3.4 to +23.1) | +19.2 (+14.3 to +24.4) | +24.1 (+12.8 to +36.6) | −1.1 (−2.4 to +0.3) | +3.1 (−1.0 to +7.4) | +0.5 (−2.1 to +3.2) |
| Dutch cities (4) | +6.6 (−0.9 to +14.6) | +10.3 (−2.4 to +24.6) | +19.4 (+14.2 to +24.7) | +24.5 (+9.3 to +41.8) | −1.2 (−2.5 to 0.0) | +4.1 (−0.2 to +8.5) | +0.8 (−2.0 to +3.6) |
| Houston | +6.8 (−0.4 to +14.5) | +9.1 (−3.0 to +22.8) | +19.6 (+14.6 to +24.9) | +20.3 (+11.2 to +30.2) | −0.9 (−2.2 to +0.5) | +3.7 (−0.6 to +8.2) | +0.2 (−2.3 to +2.8) |
| Istanbul | **+7.4 (+0.1 to +15.2)** | +8.8 (−3.5 to +22.7) | +20.5 (+15.4 to +25.8) | +24.8 (+13.5 to +37.4) | −1.0 (−2.3 to +0.3) | **+4.5 (+0.8 to +8.4)** | +0.6 (−2.0 to +3.3) |
| Kuala Lumpur | +6.1 (−1.4 to +14.2) | +10.7 (−2.4 to +25.5) | +19.3 (+14.2 to +24.7) | +22.8 (+12.3 to +34.3) | −0.8 (−2.1 to +0.5) | +3.9 (−0.4 to +8.3) | +0.3 (−2.3 to +2.9) |
| London | +6.2 (−0.8 to +13.7) | +11.8 (−0.3 to +25.4) | +21.0 (+15.8 to +26.5) | +23.2 (+12.2 to +35.2) | −1.0 (−2.3 to +0.4) | +3.0 (−1.1 to +7.3) | +0.5 (−2.5 to +3.5) |
| Manila | +6.7 (−0.5 to +14.5) | +9.4 (−3.3 to +23.7) | +19.7 (+14.6 to +25.0) | +23.0 (+12.6 to +34.3) | −0.9 (−2.3 to +0.4) | +4.2 (0.0 to +8.5) | +0.5 (−2.1 to +3.1) |
| Nairobi | +6.3 (−0.8 to +14.0) | +9.4 (−3.0 to +23.4) | +19.8 (+14.7 to +25.0) | +23.0 (+12.5 to +34.5) | −1.0 (−2.3 to +0.3) | +3.6 (−0.5 to +7.8) | +0.4 (−2.1 to +3.0) |
| New York | +6.8 (−0.6 to +14.7) | **+11.6 (+0.1 to +24.4)** | +20.4 (+14.9 to +26.2) | +21.7 (+11.6 to +32.7) | −0.8 (−2.1 to +0.5) | +2.8 (−1.2 to +7.0) | +0.7 (−2.1 to +3.6) |
| Prague | +6.9 (−0.2 to +14.4) | +9.6 (−2.6 to +23.3) | +19.8 (+14.7 to +25.2) | +21.1 (+10.6 to +32.6) | −1.0 (−2.3 to +0.3) | +3.8 (−0.3 to +8.0) | +0.3 (−2.2 to +2.9) |
| Riyadh | **+7.5 (+0.2 to +15.3)** | +10.8 (−1.9 to +25.2) | +20.0 (+14.9 to +25.4) | +23.1 (+12.7 to +34.5) | −1.1 (−2.4 to +0.3) | +3.6 (−0.4 to +7.8) | +0.5 (−2.1 to +3.2) |
| Rome | +6.7 (−0.5 to +14.3) | +9.7 (−2.7 to +23.6) | +19.9 (+14.8 to +25.3) | +24.2 (+12.9 to +36.6) | −1.1 (−2.4 to +0.2) | +4.0 (0.0 to +8.2) | +0.3 (−2.3 to +2.9) |
| Santiago | +6.3 (−0.9 to +13.9) | +10.8 (−1.5 to +24.8) | +19.4 (+14.2 to +24.7) | +23.9 (+13.1 to +35.6) | −0.9 (−2.2 to +0.5) | +3.7 (−0.5 to +8.0) | +0.3 (−2.2 to +2.9) |
| Seoul | **+9.8 (+5.4 to +14.5)** | +5.4 (−4.0 to +15.8) | +18.9 (+13.6 to +24.4) | +23.2 (+12.6 to +34.7) | −0.9 (−2.2 to +0.5) | +3.7 (−0.7 to +8.2) | +0.4 (−2.4 to +3.3) |
| Singapore | +7.1 (−0.1 to +14.8) | +9.5 (−2.8 to +23.3) | +18.9 (+14.1 to +24.0) | +23.2 (+12.7 to +34.6) | −1.0 (−2.3 to +0.3) | +3.8 (−0.4 to +8.1) | +0.4 (−2.2 to +3.1) |
| Sydney | +6.8 (−1.2 to +15.4) | +10.3 (−3.4 to +26.0) | +18.7 (+14.1 to +23.4) | +20.9 (+11.2 to +31.4) | −0.9 (−2.2 to +0.4) | +3.2 (−0.9 to +7.6) | +1.5 (−0.2 to +3.3) |
| São Paulo | +6.3 (−0.9 to +14.1) | +8.8 (−3.7 to +23.0) | +19.4 (+14.2 to +24.8) | +23.0 (+12.5 to +34.5) | −0.8 (−2.1 to +0.5) | +3.7 (−0.5 to +8.1) | +0.5 (−2.2 to +3.2) |
| Tokyo | +5.9 (−1.1 to +13.4) | +10.0 (−2.6 to +24.3) | +19.8 (+13.4 to +26.4) | +24.2 (+13.5 to +35.9) | −0.8 (−2.2 to +0.5) | +4.0 (−0.3 to +8.6) | +0.4 (−2.4 to +3.2) |

**Effect on coverage without one city, in %, with its 95% range.** No city changes any verdict.

| Without | Minutes to the main centre | Access to jobs | Rail station | Tram stop | Street junctions | Water | Park |
|---|---|---|---|---|---|---|---|
| Bangkok | +2.3 (−1.9 to +6.7) | +20.0 (+8.6 to +32.6) | +9.5 (+4.7 to +14.5) | +17.8 (+10.2 to +26.0) | +8.4 (+5.9 to +11.1) | −18.4 (−23.7 to −12.6) | −12.9 (−15.6 to −10.1) |
| Cairo | +2.3 (−2.0 to +6.7) | +21.6 (+10.2 to +34.2) | +9.0 (+4.1 to +14.1) | +17.7 (+10.1 to +25.8) | +8.6 (+6.0 to +11.3) | −18.3 (−23.3 to −13.1) | −12.9 (−15.6 to −10.1) |
| Dhaka | +1.9 (−2.0 to +6.1) | +19.2 (+8.8 to +30.7) | +9.1 (+4.2 to +14.2) | +18.2 (+11.4 to +25.6) | +8.4 (+5.9 to +10.9) | −19.5 (−23.6 to −15.1) | −12.7 (−15.4 to −9.9) |
| Dubai | +2.0 (−2.4 to +6.5) | +22.3 (+11.6 to +34.0) | +8.7 (+3.7 to +13.8) | +17.0 (+8.6 to +26.0) | +8.7 (+6.2 to +11.2) | −17.6 (−22.4 to −12.6) | −13.3 (−15.7 to −10.7) |
| Dutch cities (4) | +0.8 (−2.4 to +4.0) | +22.3 (+11.6 to +33.9) | +8.5 (+3.6 to +13.7) | +14.8 (+7.9 to +22.1) | +9.4 (+7.6 to +11.2) | −18.6 (−23.6 to −13.3) | −12.5 (−15.4 to −9.6) |
| Houston | +2.7 (−1.2 to +6.7) | +21.9 (+11.2 to +33.6) | +8.8 (+4.0 to +13.9) | +17.4 (+8.7 to +26.7) | +8.6 (+6.1 to +11.2) | −17.5 (−22.3 to −12.3) | −13.3 (−15.8 to −10.7) |
| Istanbul | +2.1 (−1.9 to +6.3) | +22.0 (+11.2 to +33.8) | +9.1 (+4.1 to +14.4) | +17.4 (+8.4 to +27.1) | +8.1 (+5.8 to +10.5) | −18.1 (−23.0 to −12.9) | −13.1 (−15.8 to −10.3) |
| Kuala Lumpur | +2.6 (−1.7 to +7.0) | +21.9 (+10.8 to +34.0) | +9.3 (+4.4 to +14.4) | +17.9 (+10.3 to +26.1) | +8.4 (+5.9 to +11.0) | −17.9 (−23.0 to −12.5) | −13.1 (−15.8 to −10.3) |
| London | +2.0 (−2.2 to +6.4) | +23.0 (+11.6 to +35.5) | +8.0 (+2.3 to +14.0) | +17.3 (+9.1 to +26.2) | +8.4 (+5.9 to +11.0) | −18.8 (−23.6 to −13.8) | −12.5 (−15.6 to −9.3) |
| Manila | +2.2 (−2.0 to +6.5) | +19.3 (+8.9 to +30.6) | +9.0 (+4.1 to +14.1) | +17.9 (+10.3 to +26.1) | +8.4 (+5.9 to +10.9) | −18.4 (−23.5 to −12.9) | −12.9 (−15.5 to −10.1) |
| Nairobi | +2.1 (−2.2 to +6.5) | +19.6 (+9.3 to +30.7) | +9.0 (+4.1 to +14.1) | +17.9 (+10.0 to +26.3) | +8.4 (+6.0 to +10.9) | −18.3 (−23.1 to −13.2) | −12.9 (−15.6 to −10.2) |
| New York | +2.3 (−2.0 to +6.9) | +22.8 (+12.0 to +34.6) | +8.8 (+3.5 to +14.3) | +18.3 (+10.7 to +26.4) | +8.5 (+6.0 to +11.0) | −17.7 (−23.0 to −12.0) | −12.9 (−15.9 to −9.8) |
| Prague | +2.1 (−1.9 to +6.2) | +21.9 (+11.3 to +33.6) | +8.8 (+3.8 to +14.0) | +17.7 (+8.9 to +27.2) | +8.5 (+6.1 to +11.0) | −18.1 (−23.0 to −13.0) | −12.9 (−15.6 to −10.1) |
| Riyadh | +3.2 (−0.4 to +6.9) | +22.4 (+11.3 to +34.5) | +9.5 (+4.9 to +14.3) | +18.1 (+10.4 to +26.2) | +8.3 (+5.9 to +10.8) | −18.1 (−22.9 to −13.0) | −13.3 (−15.8 to −10.7) |
| Rome | +2.0 (−1.9 to +6.0) | +22.5 (+11.9 to +34.1) | +8.7 (+3.7 to +13.9) | +18.7 (+11.8 to +26.0) | +8.4 (+6.0 to +10.8) | −18.2 (−23.1 to −13.1) | −13.1 (−15.7 to −10.3) |
| Santiago | +2.0 (−2.1 to +6.4) | +21.3 (+10.3 to +33.4) | +9.3 (+4.4 to +14.4) | +17.8 (+10.3 to +25.9) | +8.4 (+5.9 to +11.0) | −18.1 (−22.9 to −12.9) | −12.5 (−15.2 to −9.7) |
| Seoul | +2.0 (−2.5 to +6.8) | +23.3 (+12.4 to +35.2) | +7.7 (+2.6 to +13.1) | +17.6 (+10.3 to +25.3) | +8.9 (+6.3 to +11.4) | −18.5 (−23.5 to −13.2) | −13.2 (−15.9 to −10.4) |
| Singapore | +2.2 (−1.8 to +6.4) | +21.6 (+11.1 to +33.1) | +8.8 (+3.8 to +14.0) | +17.8 (+10.3 to +25.9) | +8.6 (+6.1 to +11.0) | −18.0 (−23.0 to −12.8) | −12.9 (−15.6 to −10.1) |
| Sydney | +2.5 (−1.7 to +6.9) | +21.6 (+10.2 to +34.1) | +8.7 (+3.7 to +14.1) | +17.4 (+9.7 to +25.7) | +8.6 (+6.1 to +11.1) | −18.0 (−23.1 to −12.6) | −12.4 (−15.3 to −9.4) |
| São Paulo | +2.0 (−2.2 to +6.4) | +23.3 (+12.1 to +35.5) | +10.0 (+5.7 to +14.4) | +18.6 (+11.3 to +26.4) | +8.1 (+5.8 to +10.4) | −16.8 (−21.1 to −12.3) | −12.8 (−15.6 to −9.9) |
| Tokyo | +2.4 (−1.8 to +6.8) | +21.9 (+10.9 to +34.0) | +7.9 (+2.1 to +13.9) | +19.1 (+12.8 to +25.8) | +8.4 (+5.9 to +11.0) | −17.6 (−22.8 to −12.1) | −12.3 (−15.0 to −9.4) |

## 6. How well do the drivers explain height in cities not seen?

| Measured on | R², ~10 ha (from the script) | R², sites of ~70 ha | Typical error, ~70 ha | Typical error if every site gets the average of its city |
|---|---|---|---|---|
| **Average floors** | 0.20 | 0.22 | 21% | 27% |
| Ground coverage | 0.16 | 0.15 | 20% | 23% |
| Floor area per hectare | 0.24 | 0.27 | 30% | 37% |

*The average level of the city is taken as known; everything else comes from the other cities. Every city set counts once. Sites of ~70 ha: 23,191 with at least five built hexagons, measured as in the accuracy tables of the model.*

- **About a fifth of the differences in height,** or four fifths of what the same drivers explain for floor area (0.20 against 0.24, and 0.22 against 0.27).
- **It depends a lot on the city,** from 0.40 in New York to nothing in Riyadh. In six city sets the drivers explain less than a tenth. Three of these have mostly estimated floors (Riyadh, Istanbul, Cairo), three mostly recorded ones (Seoul, Prague, Singapore), so the data alone do not explain it.
- **With only the two drivers that the rule keeps for height,** R² at ~10 ha falls from 0.197 to 0.164.

R² in each city when the equation has not seen it, ~10 ha:

| City | Floors | Coverage | Floor area |
|---|---|---|---|
| New York | 0.40 | 0.33 | 0.45 |
| Rome | 0.35 | 0.24 | 0.42 |
| Manila | 0.35 | 0.25 | 0.38 |
| Tokyo | 0.32 | 0.30 | 0.38 |
| London | 0.31 | 0.28 | 0.39 |
| Dutch cities (4) | 0.30 | −0.31 | −0.01 |
| Nairobi | 0.29 | 0.27 | 0.35 |
| Sydney | 0.22 | 0.17 | 0.21 |
| Bangkok | 0.22 | 0.26 | 0.33 |
| Dhaka | 0.22 | 0.36 | 0.37 |
| São Paulo | 0.21 | 0.24 | 0.31 |
| Kuala Lumpur | 0.20 | 0.10 | 0.17 |
| Santiago | 0.19 | 0.26 | 0.28 |
| Dubai | 0.17 | 0.01 | 0.14 |
| Houston | 0.12 | 0.06 | 0.07 |
| Prague | 0.07 | 0.11 | 0.21 |
| Singapore | 0.07 | −0.07 | 0.02 |
| Cairo | 0.05 | 0.06 | 0.19 |
| Seoul | 0.05 | 0.07 | 0.13 |
| Istanbul | 0.01 | 0.28 | 0.25 |
| Riyadh | 0.00 | 0.12 | 0.10 |

## 7. Looked at after the result

*Nothing in this section decided what is kept. It explains results that needed an explanation.*

**Position in the city matters for height, but two measures of it hide each other.** Within cities, minutes to the main centre and access to jobs move together (correlation −0.67, from −0.36 in Seoul to −0.90 in London). Tested together, they clearly matter: P = 0.0002 for floors, 0.0006 for coverage. With only one of them in the equation:

| Only one measure of position | Floors | Cities | Mostly recorded floors | Passes on floors | Coverage | Cities | Passes on coverage | R² for floors, cities not seen |
|---|---|---|---|---|---|---|---|---|
| Minutes to the main centre, without access to jobs | +9.7% (+4.4 to +15.2) | 17 of 21 | +5.1% | yes | +8.0% (+2.7 to +13.7) | 19 of 21 | yes | 0.195 |
| Access to jobs, without minutes | +17.5% (+8.5 to +27.2) | 20 of 21 | +12.7% | yes | +24.5% (+12.7 to +37.4) | 15 of 21 | no | 0.188 |

- One measure explains height about as well as both (R² 0.197 with both).
- The effect of a station on floors does not depend on the choice (+19.4% to +19.8%).
- With access to jobs alone, the tram stop drops to 12 of 17 cities and fails.
- Minutes go the other way in Seoul, Istanbul, Prague and Riyadh, access to jobs only in Riyadh. In Seoul our main centre is City Hall, in the historic centre, where [strict height limits protect the old city while the business district around Teheran-ro has few](https://scispace.com/papers/the-effect-of-building-height-regulation-in-seoul-4714wob1o93y) (abstract).

**Height falls away from the main centre in every city.** With nothing else in the equation, 1% more distance goes with 0.25% fewer floors (range 0.19 to 0.31, 21 of 21 city sets) and 0.22% less coverage. So about half of the fall in density is height and half is coverage.

**Parks and water take up land.** Measured on the land that is not water or park, a park nearby has no effect on coverage: −0.4%, range −3.0 to +2.4. Water keeps a smaller one, which still passes the four conditions: −7.7%, range −13.2 to −1.8.

**The station effect on floor area is larger than in the review, because of what left the equation.** It is +30.3% here. With stops within 800 m back in, it is +25.4%; with secondary centres as well, +21.6% (15.3 to 28.3). A better-served or more central place was partly described by those two.

## 8. Against the review and the research

| The review or the research says | This test says |
|---|---|
| Minutes to the main centre, access to jobs and the rail station: keep, if they pass | Only the rail station passes. The other two overlap, which the review does not mention |
| A station goes with +23% floor area (18 to 29%), as in the current model | +30% (23 to 38%) with the final list of drivers. The extra comes from the inputs that were removed, so it is no reason to credit a plan with more |
| The drivers alone reach an R² of 0.34 on sites of ~70 ha | 0.27 with the final list. The 0.34 still had stops, secondary centres and jobs within 15 minutes in it, as the review says. The [model in use](right_variables.md) reaches 0.36 without the density of the surroundings |
| Street junctions probably act on coverage, not height | Confirmed |
| Views and amenity may pay for height near water and parks | Not visible in average floors. In [Chicago](https://eprints.lse.ac.uk/84873), new buildings of five floors and more are over a third taller within 160 m of the river, and taller towards the lake. Our hexagons are about 350 m across and average all buildings, so this can be too coarse to see it. Worth repeating with the measure of tall buildings (task 3) |
| Height falls by about 0.25% for 1% more distance from the centre | The same: 0.25% (0.19 to 0.31). In [Chicago](https://eprints.lse.ac.uk/84873) it is 0.35%, for new buildings of five floors and more |
| Stations go with more floors | The same as in [Seoul](https://scispace.com/papers/ceoldoyeog-jeobgeunseongi-geoncugmul-gaebalmildoe-micineun-5aqia08758) (abstract), where the pattern holds for workplaces and not clearly for homes. Our test does not separate the two |
| If the drivers explain floors much less well than floor area, lean on the range of similar places | Four fifths as well, so not "much less". But both figures are low |
| Nine cities have mostly recorded floors | Eight. About half of Sydney's recorded floor area rests on estimated heights (section 2) |
| A driver that acts only on coverage belongs in the coverage equation; later, all outcomes use the same drivers | These two do not fit together. With different drivers, the effects on floors and coverage no longer add up exactly to floor area |
| The current model needs instruments | It does not. They served as [one of the checks](econometric_tests.md) |

## 9. What this does not show

- **These are associations, not causes.** Around [new stations in Kuala Lumpur](amenities_and_split_v09.md), floor area grew no faster than elsewhere (+0.1%, −5 to +5%). Timing had not been tested with this equation when this was written; [the test](height_timing.md) that followed does not settle it.
- **Ranges are probably a little narrow.** In the review's own simulation of this equation, the 95% range contained the true station effect in 83% of cases, and the average estimate was slightly low.
- **The effect of minutes to the main centre is probably too high.** In the same simulation it came back as +31% for a true +18%, because hidden causes cluster near the centre.
- **Fourteen effects are tested at once,** so one range in twenty could exclude zero by chance. The other three conditions guard against that. With a strict correction for fourteen tests (P below 0.0036), every driver that is kept would still pass except the tram stop on floors (P = 0.013).
- **Average floors hide towers.** A hexagon with one tower among low buildings has a modest average.
- **Floors are mostly estimated in 12 of the 21 city sets,** partly from ground coverage. The two drivers kept for height are at least as strong where floors are recorded.
- **Coverage results are for built-up places:** only hexagons with more than 5% coverage are in the sample.

**How the sources were read.** Ahlfeldt and McMillen on Chicago: the relevant sections of the full text. The two studies on Seoul: abstracts. MacKinnon, Nielsen and Webb on ranges with few groups: excerpts. The other papers behind the method of the review (Rüttenauer; Storm and Heckelei; Ahlfeldt and Barr; Ahlfeldt and others 2015; Santos Silva and Tenreyro) could not be opened from here. Nothing above rests on them, and how the review reads them has not been checked. Three of them have been read since: section 12.

## 10. Questions before the next step

*Answered on 23 December 2026. The decisions are at the top of section 11.*

1. **Which measure of position stays in the equation?** The rule keeps none, but a model without position would leave out something that clearly matters. *Suggested: minutes to the main centre.* It passes on height and on coverage and uses no building data. Against it: four cities go the other way, Riyadh and Seoul among them, and its effect is probably too high (section 9). *The alternative, access to jobs,* has the expected direction on height in 20 of 21 cities and sees other centres. Against it: it is estimated from building volumes, so partly from what the model explains, and it fails on coverage by one city. Either choice is made after seeing the results, so it should be fixed now and confirmed on cities that are added later.
2. **One list of drivers for height and coverage, or two?** *Suggested: one,* so that floors × coverage still gives floor area. Only what passed the rule is then read as an effect.
3. **A range instead of the single figure?** The corrections proposed for the note bring in a range, and the later masterplan tool also names similar places. Both would reverse an earlier decision for the tool. *Suggested: a range,* because the drivers leave most of the differences unexplained. Named places can wait.
4. **Later:** measure coverage on land that is not water or park; leave Sydney out of the cities with recorded floors; give a city with very few trams less than a full vote.

## 11. The final list, judged again

**23 December 2026, after the questions of section 10 were answered.** The decisions:

- **Position in the city** is minutes to the main centre. Access to jobs takes its place in a second run, as a check on every result.
- **One list of drivers** for every part, so that the effects still add up. Only the drivers that pass the rule are read as effects.
- **Three parts:** floor area = average floors × coverage of the usable land × share of usable land. Usable land leaves out water and parks of more than 5 ha.
- **Eight cities** count as mostly recorded, without Sydney.
- **The answer for a plan** is one central figure, always shown with its range.

These choices were made after seeing the results above. They have to be confirmed on cities that are added later.

| Driver | Average floors | Cities | Passes | Coverage of usable land | Cities | Passes | Share of usable land | Floor area |
|---|---|---|---|---|---|---|---|---|
| Minutes to the main centre | +9.7% (+4.4 to +15.2) | 17 of 21 | **yes** | +8.1% (+2.6 to +13.8) | 19 of 21 | **yes** | 0.0% | +18.5% |
| Rail station | +19.8% (+14.7 to +25.1) | 20 of 21 | **yes** | +7.9% (+3.3 to +12.8) | 15 of 21 | no | +1.2% | +30.8% |
| Tram stop | +23.4% (+13.1 to +34.6) | 13 of 17 | **yes** | +17.1% (+10.5 to +24.0) | 11 of 17 | no | +1.3% | +46.3% |
| Street junctions | −0.9% (−2.2 to +0.4) | 14 of 21 | no | +8.2% (+5.8 to +10.6) | 20 of 21 | **yes** | +0.4% | +7.7% |
| Water | +3.7% (−0.5 to +8.0) | 10 of 21 | no | −7.6% (−13.2 to −1.6) | 16 of 21 | **yes** | −11.3% | −15.0% |
| Park | +0.5% (−2.1 to +3.1) | 15 of 21 | no | −0.3% (−3.0 to +2.4) | 9 of 21 | no | −12.5% | −12.4% |

*Effect with its 95% range, leaving out one city at a time. The changes in each driver are those of section 3. R² in cities not seen: floors 0.20, coverage of usable land 0.14, share of usable land 0.23, floor area 0.23.*

**What changes:**

1. **Minutes to the main centre now passes, for floors and for coverage.** It failed before because access to jobs was in the same equation.
2. **The park drops out.** It has no effect on the coverage of usable land. All it did before was take up land, and that is now in the third part.
3. **The tram stop passes only with minutes in the equation.** With access to jobs in its place, 12 of 17 cities agree, one fewer than needed.

**Read as effects from here on:**

- on average floors: minutes to the main centre, rail station, tram stop;
- on coverage of usable land: minutes to the main centre, street junctions, water. Water only just passes, with 16 of 21 cities.

**The rail station does not pass for coverage:** 15 of 21 cities agree, and 16 are needed. By this rule, the part of a new station's credit that falls on coverage (0 to +5.5%) has no support of its own. *It was dropped on 23 December 2026: a new station gets 0 to +12%, on average floors only ([why](note_corrections.md#the-credit-for-a-new-station-row-3)).*

The effects on the share of usable land are mostly arithmetic: next to water or a park, part of the hexagon is water or park.

### The rule, condition by condition

| Driver | Measured on | 1. Range excludes zero | 2. Three quarters of cities agree | 3. Same with recorded floors | 4. Same under every other choice | Result | P | Before |
|---|---|---|---|---|---|---|---|---|
| Minutes to the main centre | floors | yes | yes (17 of 21) | yes | yes | **passes** | 0.002 | failed → **changes** |
|  | coverage | yes | yes (19 of 21) | yes | yes | **passes** | 0.003 | failed → **changes** |
| Rail station | floors | yes | yes (20 of 21) | yes | yes | **passes** | <0.001 | passed |
|  | coverage | yes | **no** (15 of 21) | yes | yes | fails | 0.023 | failed |
| Tram stop | floors | yes | yes (13 of 17) | yes | yes | **passes** | 0.009 | passed |
|  | coverage | yes | **no** (11 of 17) | yes | yes | fails | 0.006 | failed |
| Street junctions | floors | **no** | **no** (14 of 21) | yes | yes | fails | 0.16 | failed |
|  | coverage | yes | yes (20 of 21) | yes | yes | **passes** | <0.001 | passed |
| Water | floors | **no** | **no** (10 of 21) | yes | yes | fails | 0.077 | failed |
|  | coverage | yes | yes (16 of 21) | yes | yes | **passes** | 0.020 | passed |
| Park | floors | **no** | **no** (15 of 21) | yes | yes | fails | 0.75 | failed |
|  | coverage | **no** | **no** (9 of 21) | **no** | **no** | fails | 0.82 | passed → **changes** |

### Access to jobs instead of minutes, as a check

| Driver | Average floors | Cities | Passes | Coverage of usable land | Cities | Passes | Share of usable land | Floor area |
|---|---|---|---|---|---|---|---|---|
| Access to jobs | +17.5% (+8.5 to +27.2) | 20 of 21 | **yes** | +24.2% (+12.5 to +37.1) | 14 of 21 | no | +0.2% | +46.2% |
| Rail station | +19.4% (+14.3 to +24.6) | 20 of 21 | **yes** | +7.5% (+2.7 to +12.5) | 15 of 21 | no | +1.2% | +29.8% |
| Tram stop | +22.1% (+11.6 to +33.5) | 12 of 17 | no | +16.0% (+9.5 to +23.0) | 11 of 17 | no | +1.3% | +43.5% |
| Street junctions | −1.0% (−2.3 to +0.3) | 14 of 21 | no | +8.0% (+5.6 to +10.5) | 20 of 21 | **yes** | +0.4% | +7.4% |
| Water | +3.2% (−0.9 to +7.5) | 10 of 21 | no | −7.8% (−13.2 to −2.1) | 16 of 21 | **yes** | −11.3% | −15.6% |
| Park | +0.3% (−2.1 to +2.8) | 17 of 21 | no | −0.4% (−3.1 to +2.4) | 8 of 21 | no | −12.5% | −12.6% |

The station keeps its effect (+19.4% on floors) and access to jobs passes for floors, not for coverage. Apart from position itself, only the verdict on the tram stop depends on this choice.

### Other choices (effect in %)

Average floors:

| Driver | Main equation | Without the wider area | Every city counts the same | Mostly recorded floors (8 cities) | Poisson | Access to jobs instead |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +9.7 | +10.3 | +9.8 | +5.5 | +12.9 | +17.5 |
| Rail station | +19.8 | +19.3 | +19.7 | +18.8 | +23.5 | +19.4 |
| Tram stop | +23.4 | +22.8 | +24.3 | +35.6 | +31.6 | +22.1 |
| Street junctions | −0.9 | −0.9 | −0.3 | −1.5 | −2.0 | −1.0 |
| Water | +3.7 | +2.1 | +1.6 | +3.8 | +4.0 | +3.2 |
| Park | +0.5 | 0.0 | +1.6 | +1.3 | +1.5 | +0.3 |

Coverage of usable land:

| Driver | Main equation | Without the wider area | Every city counts the same | Mostly recorded floors (8 cities) | Poisson | Access to jobs instead |
|---|---|---|---|---|---|---|
| Minutes to the main centre | +8.1 | +8.6 | +9.4 | +4.9 | +7.6 | +24.2 |
| Rail station | +7.9 | +7.4 | +8.2 | +13.1 | +5.4 | +7.5 |
| Tram stop | +17.1 | +20.7 | +16.8 | +17.8 | +15.5 | +16.0 |
| Street junctions | +8.2 | +8.2 | +8.4 | +6.4 | +6.6 | +8.0 |
| Water | −7.6 | −7.6 | −6.6 | −8.9 | −8.1 | −7.8 |
| Park | −0.3 | −0.4 | +0.7 | +2.1 | −2.1 | −0.4 |

### How much each city weighs, and the effect without it

| Driver | Floors: lowest and highest without one city | Coverage: lowest and highest without one city | Effective cities | Largest weight |
|---|---|---|---|---|
| Minutes to the main centre | +8.8% (Tokyo) to +11.5% (Seoul) | +6.8% (Dutch cities (4)) to +9.2% (Riyadh) | 17.9 | New York, 8% |
| Rail station | +18.8% (Sydney) to +21.3% (London) | +6.8% (Seoul) to +9.0% (São Paulo) | 9.9 | Tokyo, 19% |
| Tram stop | +20.7% (Houston) to +25.2% (Istanbul) | +14.5% (Dutch cities (4)) to +18.2% (Tokyo) | 5.6 | Dutch cities (4), 35% |
| Street junctions | −1.3% (Cairo) to −0.7% (New York) | +7.8% (São Paulo) to +9.1% (Dutch cities (4)) | 17.7 | Cairo, 8% |
| Water | +2.8% (Cairo) to +4.6% (Istanbul) | −9.3% (Dhaka) to −6.1% (São Paulo) | 14.9 | Bangkok, 11% |
| Park | +0.2% (Houston) to +1.6% (Sydney) | −0.8% (Riyadh) to +0.6% (Tokyo) | 12.6 | London, 15% |

| City | Minutes to the main centre | Rail station | Tram stop | Street junctions | Water | Park |
|---|---|---|---|---|---|---|
| Bangkok | 5.2 | 4.8 | 0.8 | 7.9 | 10.8 | 2.7 |
| Cairo | 5.3 | 2.6 | 0.6 | 8.4 | 3.6 | 1.1 |
| Dhaka | 5.5 | 0.4 | 1.0 | 4.4 | 7.1 | 0.5 |
| Dubai | 4.5 | 1.0 | 3.1 | 4.7 | 3.0 | 2.1 |
| Dutch cities (4) | 4.9 | 3.8 | 34.6 | 8.2 | 8.1 | 7.3 |
| Houston | 5.7 | 0.1 | 6.8 | 3.7 | 5.0 | 5.8 |
| Istanbul | 2.1 | 3.9 | 14.7 | 4.0 | 2.7 | 3.6 |
| Kuala Lumpur | 6.3 | 4.2 | 0.0 | 6.4 | 6.0 | 4.2 |
| London | 4.0 | 17.2 | 5.3 | 5.7 | 5.4 | 15.0 |
| Manila | 5.8 | 1.3 | 0.0 | 4.0 | 6.7 | 0.7 |
| Nairobi | 5.2 | 0.4 | 0.6 | 2.8 | 0.3 | 0.6 |
| New York | 8.0 | 8.4 | 2.1 | 4.0 | 8.9 | 10.7 |
| Prague | 0.4 | 2.0 | 14.0 | 1.3 | 1.1 | 1.5 |
| Riyadh | 5.4 | 2.1 | 0.0 | 4.2 | 0.2 | 2.5 |
| Rome | 1.5 | 2.4 | 5.6 | 2.0 | 1.1 | 2.8 |
| Santiago | 4.0 | 3.5 | 1.0 | 4.2 | 1.3 | 3.1 |
| Seoul | 7.3 | 11.7 | 0.0 | 8.3 | 6.8 | 6.9 |
| Singapore | 1.1 | 3.1 | 0.0 | 2.1 | 3.1 | 3.0 |
| Sydney | 6.7 | 4.1 | 4.5 | 3.6 | 4.6 | 10.9 |
| São Paulo | 6.8 | 4.2 | 0.6 | 5.4 | 4.6 | 5.6 |
| Tokyo | 4.2 | 18.8 | 4.6 | 4.6 | 9.6 | 9.5 |

*Weights in %.* No single city drives a driver that passes. Leaving out Cairo gives street junctions a clear but small negative effect on floors (−1.3%), and leaving out Istanbul gives water a clear positive one (+4.6%). Neither passes the other conditions. The effect of the station in each city alone is left out here, because it is the subject of the [timing test](height_timing.md).

*Checked:* the three parts add up to floor area for every driver (largest gap in logs 4 × 10⁻¹⁵), and a separate calculation by plain least squares, refitted for every city left out, gives the same figures.

## 12. What three of the papers behind the review say

They could not be opened at first and were read afterwards.

| The review says | The paper says | So |
|---|---|---|
| Height falls by about 0.25% for each 1% of distance from the centre ([Ahlfeldt and Barr 2022](https://doi.org/10.1016/j.jue.2021.103419)) | About 0.25 in 1900 and in 2015. Across 125 cities it is 0.27: 0.33 for commercial and 0.26 for residential buildings. It is 0.35 in North America, but **0.12 in Asia and in Europe**. It is measured on the tallest building in each 1 km ring | Right. But it is about the tallest buildings, not average floors, and it differs a lot between parts of the world |
| The same form of equation is accurate for a place's own effect in most simulations ([Rüttenauer 2022](https://doi.org/10.1177/0049124119882467)) | It is accurate even if the links between neighbours are not described correctly. With a hidden cause that goes with the driver, it is biased, and so are the more complex forms, by nearly as much. *"Simply estimating a model using cross-sectional observational data hardly tells anything about the causal mechanisms"* | Right about the form. It is no protection against stations being placed where density already is, which is why the timing test matters |
| Two neighbourhood scales reduce bias from hidden factors ([Storm and Heckelei 2018](https://doi.org/10.1080/17421772.2018.1468571)) | They do if the hidden cause spreads over a larger area than the real interaction, and if the inner ring is not drawn too narrow. The gain vanishes if the hidden cause and the driver move together too closely. Neither can be seen in the data | Right, with conditions |

*How they were read:* Storm and Heckelei in full. Rüttenauer: the abstract, the simulation results and the conclusion. Ahlfeldt and Barr: the introduction, sections 5.2 and 5.3 and table 2. Still not opened: Ahlfeldt and others 2015, Santos Silva and Tenreyro 2006. MacKinnon, Nielsen and Webb: excerpts only.

## Reproduce

From `pipeline/`, with the tables of all cities in `data/` and after `model.py` and `centres.py`:

```bash
python3 checks/height_drivers.py
python3 checks/height_drivers_more.py rule cities unseen after
python3 checks/height_final.py rule cities
```
