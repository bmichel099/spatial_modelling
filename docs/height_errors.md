# Errors in the height data

**Task 6 of the height model, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map, nor the list of drivers.

*Sections 1 to 5 were written and committed before any effect was measured on estimated floors. Two readings were made more precise in a second commit, also before any effect: which estimates count when a city is hidden, and what a range that includes zero means.*

**How the sources were read.** F = full text. E = abstract and an automatic extract of the full text. A = abstract only. *The paper behind the correction was read in full after the results (section 13); its links here were updated then.*

## 1. The problem, and what we have already seen

Only some buildings have recorded floors. The [floor model](methodology.md) estimates the others from their outline and from satellite heights. An estimate is a likely average, so estimated floors differ less from place to place than real ones do.

Published work warns about this. Effects measured on filled-in outcomes are [wrong even in very large samples](https://scispace.com/papers/regression-with-an-imputed-dependent-variable-387jaocq) (A). Machine-learning estimates [shrink towards the average, and effects shrink with them](https://scispace.com/papers/debiasing-machine-learning-predictions-for-causal-inference-41wrrbg0xczb) (A). Satellite maps of lost forest [miss most where most is lost](https://scispace.com/papers/debiasing-estimates-of-global-forest-cover-loss-umwoy4lfwmby) (A).

**Seen before writing this page**
- On the same recorded buildings ([task 3](tall_buildings.md)), estimated floors show about 80% of the differences between places on average floors, and about 70% on tall floors (in logs). A true doubling of tall floors shows as about 1.6 times.
- Floors are recorded more often near stations and centres. For tall floors, that makes a station look about [2 to 6% better](tall_buildings.md) than it is.
- On floor area, an [earlier test](dense_places_and_cities.md) compared places with recorded floors to other places with estimated ones. Being a centre went with +29% in the first and +22% in the second. Stations showed no clear difference.

**Not seen:** any effect of a driver measured twice on the same buildings, on recorded and on estimated floors.

## 2. The correction

1. **Two values per building.** In the eight cities where at least half of the floor area rests on recorded floors, every building with recorded floors gets a second value: what the floor model estimates for it when its area (about 5 km²) was left out of the learning. This is known as [cross-prediction](https://scispace.com/papers/cross-prediction-powered-inference-40a3rv9t0o) (A). Heights that Microsoft estimated from images do not count as recorded.
2. **The places to compare** are those where buildings with recorded floors make up at least half of the outlines and half of the buildings. The floor model learns from the same places. Average and tall floors are calculated twice there, from the same buildings: once with recorded and once with estimated floors.
3. **The correction** is the effect on recorded floors minus the effect on estimated floors, in logs, with the equation of the [height model](published_centres.md): seven drivers, published centres.
4. **The corrected effect** is the effect in all 24 cities, measured on estimated floors everywhere, plus the correction ([Lu, Kluger, Bates and Wang](https://arxiv.org/abs/2407.13659), F).
5. **Ranges:** all parts are calculated again without each city in turn, together. The 95% range uses the t value for eight cities, because only eight tell how wrong the estimates are.

**Where the brief and the paper differ.** The brief adds the correction to "the effect in all cities". Our data are a mix: recorded floors where they exist, estimates elsewhere. In the paper, the first term uses estimates for every place, also where the truth is known. If the correction is added to the mix, the recorded part is corrected for errors that it does not have. **So we read the paper's form, and show the brief's form as written beside it.**

Coverage is not corrected, because the floor model does not estimate outlines.

## 3. With and without the 10 m height map

The floor model uses an open [10 m height map](https://zenodo.org/records/13285155). We do not know which buildings that map learned from. If it learned from buildings in the eight cities, its estimates are better there than elsewhere, and the correction comes out too small.

So everything is done twice. The second time, the floor model learns from the same buildings, with the same areas left out, but without the map, and all estimates in all cities are made again.

## 4. Does the correction hold in other cities?

The method assumes that recorded buildings are a random sample. Ours are not: they come from eight cities, and from the better-mapped places in them. Three tests:

- **Hide a city.** Each of the eight cities in turn is treated as if none of its floors were recorded. Its effects on estimated floors are corrected with the other seven, and compared with its effects on recorded floors. For a driver, the correction **carries over** if it brings the effect closer to the recorded one in at least three quarters of the cities (6 of 8; for tram stops 6 of 7). We read this with the same estimates as the main correction, and show it beside with estimates that saw no building of the city.
- **Poorer estimates.** In a city without any recorded floors, estimates are worse than in the eight. So the correction is measured again with a floor model that saw no building of the city. This is the high end.
- **Other ways to measure it:** every city counts the same; all places and buildings of the eight cities instead of the well-recorded ones; each of the eight left out; without Nairobi and Cairo, where floors come from Google heights, whose errors the eight cities do not show.

Before all this, made-up floors with a known answer check the calculation itself.

## 5. How the result will be read

For every driver that passes or is borderline on the outcome (minutes to a main centre, rail station and tram stop, on both average and tall floors):

| Corrected effect ÷ today's effect (in logs) | What we will say |
|---|---|
| More than four thirds | Errors in the heights hide part of the effect |
| Between three quarters and four thirds | The errors matter little |
| Less than three quarters | Part of the effect comes from the errors |

- **Today's effect** is the one in all 24 cities, also for tall floors, because this is the figure that rests on estimates. The main figure of tall floors, from the eight cities, stands beside it.
- **If the range of the change includes zero,** we add that the change is not clear. If the range of the corrected effect includes zero, we add that the corrected effect is not clearly different from zero. Neither shows that an effect is an error: with eight cities, ranges are wide.
- **If the correction does not carry over,** we say so and do not rely on it.
- **With or without the map:** if the two corrected effects differ by less than a quarter (in logs), it does not matter here what the map learned from. If they differ more, we read the one without the map.
- **Drivers that fail** (junctions, water, park and slope on floors) get no such reading. We only say if the range of a corrected effect excludes zero, because errors may then hide an effect.

**Nothing is replaced.** The corrected effects stand beside the main result. The main figures, the labels, the closed list and the credit of a new station (0 to +12% on average floors) stay as they are, whatever comes out. Whether a masterplan should later use the corrected effects is a separate decision.

*Everything below was written after the effects were measured.*

## 6. The results in short

1. **Errors in the height data hardly change the effects.** On average floors, places 20 instead of 30 minutes from a main centre are 13% taller before and after the correction. A station goes with +20% before and +18% after.
2. **Tall floors do not need a larger correction,** against what the brief and we expected. A station goes with +39% before and +35 to +37% after. Two errors nearly cancel out (section 8).
3. **The 10 m height map makes no difference here.** With and without it, the corrected effects differ by at most 6% (in logs).
4. **The correction is a check, not a better figure.** On tall floors it carries over to a city that was left out, for closeness and for stations. On average floors it does not, because there is no shared error to remove.
5. **Nothing changes** in the model, the list of drivers, the labels or the credit of a new station.

## 7. Each effect before and after

| | Today | Corrected, with the map | Corrected, without the map | Corrected ÷ today (in logs) | What the rule says | Carries over? |
|---|---|---|---|---|---|---|
| **Average floors** | | | | | | |
| 20 minutes from a main centre instead of 30 | +13.3% (9.3 to 17.4) | +12.6% (5.8 to 19.8) | +13.4% (9.3 to 17.8) | 0.95 / 1.01 | Errors matter little | No: 3 and 3 of 8 cities |
| A rail station at 400 m that reaches 40 others, instead of none | +20.0% (14.9 to 25.3) | +18.5% (8.9 to 28.8) | +18.1% (6.4 to 31.2) | 0.93 / 0.91 | Errors matter little | No: 1 and 2 of 8 |
| A tram stop at 400 m, instead of none | +23.9% (14.0 to 34.7) | +29.5% (15.6 to 45.1) | +29.9% (15.7 to 46.0) | 1.21 / 1.22 | Errors matter little | No: 4 and 4 of 7 |
| **Tall floors** | | | | | | |
| 20 minutes from a main centre instead of 30 | +24.0% (16.4 to 32.0) | +24.6% (10.7 to 40.2) | +25.8% (15.3 to 37.3) | 1.02 / 1.07 | Errors matter little | **Yes:** 6 and 6 of 8 |
| A rail station at 400 m that reaches 40 others, instead of none | +39.2% (29.8 to 49.3) | +36.6% (25.0 to 49.3) | +35.4% (21.3 to 51.0) | 0.94 / 0.92 | Errors matter little | **Yes:** 6 and 6 of 8 |
| A tram stop at 400 m, instead of none | +37.9% (22.4 to 55.3) | +46.1% (25.4 to 70.2) | +49.6% (27.2 to 76.0) | 1.18 / 1.26 | Errors matter little | No: 4 and 5 of 7 |

Below, "closeness", "station" and "tram stop" are short for these three changes.

- **None of the changes is clear.** Every range of a change includes zero. For a station on average floors it runs from −9 to +7 points at its widest.
- **Most corrected ranges are wider,** because only eight cities tell how wrong the estimates are.
- **The eight cities alone,** which give the main figure of tall floors: closeness +16.4% before and +17% after, a station +32.2% and +30 to +31%, a tram stop +45.8% and +54%. *(Added after the results were seen; it decides nothing.)*

**The four drivers that fail on height** still show nothing firm:

| Corrected with / without the map | Average floors: today | Corrected | Tall floors: today | Corrected |
|---|---|---|---|---|
| Street junctions | −1.0% | −0.6 / −0.4% | −0.1% | +1.6 / +2.0% |
| Water | +3.7% | +1.9 / +3.9% | +4.8% | +2.2 / +5.9% |
| Park | +0.7% | +3.3 / +3.0% | +0.8% | +2.0 / +1.6% |
| Slope | +0.1% | +4.3 / +3.2% | 0.0% | +5.6 / +3.9% |

Only the park on average floors comes near: its range just excludes zero with the map (+0.2 to +6.6) and just includes it without (−0.2 to +6.2). One such case among 16 figures is no sign of a hidden effect. Slope matters for ground coverage, not for height; there, Istanbul and São Paulo, the two hilliest cities, point the other way.

## 8. Why tall floors change so little

**Estimates shrink the effects less than they shrink single differences.** Share that estimated floors show of what recorded floors show on the same buildings, in logs, with / without the map:

| | Average floors | Tall floors |
|---|---|---|
| Any difference between two places | 77 / 76% | 66 / 62% |
| The effect of closeness | 109 / 99% | 94 / 84% |
| The effect of a station | 107 / 98% | 87 / 80% |
| The effect of a tram stop | 82 / 81% | 77 / 71% |

So estimates mostly miss what is particular to a building, and less what goes with its location.

**On tall floors, uneven recording pulls the other way.** For a station, with / without the map:

1. With estimated floors everywhere: +33 / +30%.
2. Today, with recorded floors where they exist: +39%. Towers near stations have recorded floors more often, which makes a station look better.
3. Corrected: +37 / +35%.

This supports the decision after [task 3](tall_buildings.md) not to correct for uneven recording alone. That estimates shrink the effects also fits theory: if an outcome is the best guess of the true value, [effects are pulled towards zero](https://scispace.com/papers/bias-from-classical-and-other-forms-of-measurement-error-3nsv6wd794) (E). The paper behind our correction shows both sides on simulated maps ([Lu, Kluger, Bates and Wang](https://arxiv.org/abs/2407.13659), F). A map that pulls high values down and low values up shrinks the effects. Purely random errors in the outcome do not change them. So only the pull towards the middle matters here, not every wrong floor count.

## 9. Does the correction hold in another city?

Cities in which it brings the effect closer to the one on recorded floors, with / without the map:

| | Same estimates as the main correction (this decides) | Estimates that saw no building of the city |
|---|---|---|
| Average floors, closeness | 3 / 3 of 8 | 4 / 2 of 8 |
| Average floors, station | 1 / 2 of 8 | 4 / 4 of 8 |
| Average floors, tram stop | 4 / 4 of 7 | 2 / 5 of 7 |
| Tall floors, closeness | **6 / 6 of 8** | 1 / 5 of 8 |
| Tall floors, station | **6 / 6 of 8** | 3 / 4 of 8 |
| Tall floors, tram stop | 4 / 5 of 7 | 4 / 6 of 7 |

- **On average floors** the errors differ from city to city, in both directions. For a station, the effect on recorded floors is between 5 points lower and 5 points higher than on estimated ones (without the map 9 lower to 7 higher).
- **On tall floors** they mostly point one way: in seven of eight cities, a station's effect is 1 to 12 points larger on recorded floors. Houston is the exception. Only 0.4% of the places compared there are within 1 km of a rail station, so its figure means little. (Singapore has only 1.2%, and none near a tram.)
- **With poorer estimates it no longer carries over** for closeness and stations, not even on tall floors. For the cities with few recorded floors, the correction is a rough guide.
- **Never read one city alone.** Houston's station effect on tall floors is −10% on recorded and +33% on estimated floors.

## 10. Other ways to measure it

Corrected effects in %, with / without the map:

| | Closeness | Station | Tram stop |
|---|---|---|---|
| **Average floors, main correction** | 12.6 / 13.4 | 18.5 / 18.1 | 29.5 / 29.9 |
| Estimates that saw no building of the city | 10.9 / 12.8 | 15.2 / 15.4 | 32.8 / 32.0 |
| Every city counts the same | 11.9 / 12.4 | 20.0 / 20.4 | 28.2 / 29.1 |
| All places and buildings of the eight cities | 12.9 / 13.4 | 19.5 / 19.0 | 25.5 / 26.8 |
| Without Nairobi and Cairo | 12.5 / 13.3 | 18.8 / 18.4 | 30.3 / 30.8 |
| Each of the eight left out: lowest to highest | 11.3–14.3 / 13.2–14.6 | 16.5–21.6 / 16.2–22.7 | 24.9–31.4 / 25.3–32.7 |
| **Tall floors, main correction** | 24.6 / 25.8 | 36.6 / 35.4 | 46.1 / 49.6 |
| Estimates that saw no building of the city | 22.2 / 25.8 | 33.7 / 33.2 | 49.5 / 52.1 |
| Every city counts the same | 25.6 / 26.6 | 37.3 / 37.4 | 37.8 / 39.7 |
| All places and buildings of the eight cities | 23.9 / 24.9 | 37.5 / 36.2 | 38.1 / 41.8 |
| Without Nairobi and Cairo | 24.3 / 25.4 | 37.5 / 36.1 | 46.9 / 50.5 |
| Each of the eight left out: lowest to highest | 21.8–27.8 / 24.5–28.7 | 35.3–39.3 / 33.9–39.9 | 39.5–49.7 / 43.0–53.9 |

For closeness and stations, every figure stays between three quarters and four thirds of today's effect. For trams one goes just beyond: 53.9% on tall floors, 1.34 times today's effect.

**Is the calculation itself right?** On made-up floors with known effects, estimates that keep 60% of every difference, and recorded floors only where we have them, it finds the truth. Average of 40 draws:

| | True | Mix of recorded and estimated | Corrected | The brief's form | The 95% range holds the truth in |
|---|---|---|---|---|---|
| Closeness | 10% | 6.3% | 10.0% | 10.4% | 98% of draws |
| Station | 20% | 13.2% | 19.9% | 21.7% | 100% |
| Tram stop | 20% | 14.5% | 21.1% | 23.7% | 98% |
| Park | 0% | −0.2% | −0.2% | −0.3% | 100% |

A second calculation with its own inputs and its own equation gives the same corrected effects to four decimals.

## 11. What it means

- **For the model:** errors in the heights are no reason to change or distrust the effects. The corrected ones stand beside the main result.
- **For a masterplan:** a new station keeps its 0 to +12% on average floors, +6% in the central figure, always beside the result without it. A tram, water and slope get no credit, and closeness stays a description.
- **It says nothing about the level.** Where floors are estimated, [towers still come out too low](tall_buildings.md). The correction is about differences between places.
- **For task 7, the range of a site.** On average floors, the 80% range holds 74% of the sites in the eight cities with recorded floors and 84% in the others. On tall floors it holds 84% and 78%. We do not know why; estimated average floors vary only about 9% less than recorded ones. The brief already plans a separate test on these eight cities, and this shows why it is needed. *(Not part of the rules above.)*

## 12. Where this differs from the brief

- **The formula.** The brief adds the correction to today's effect, which already holds recorded floors. That corrects part of the data twice (section 2), and on made-up floors it overshoots (section 10). The full paper confirms that its first term uses estimates only (section 13). In the brief's form the effects are, with / without the map:

| | Closeness | Station | Tram stop |
|---|---|---|---|
| Average floors | +12.0 / +13.1% | +19.0 / +19.7% | +32.6 / +33.6% |
| Tall floors | +25.4 / +27.3% | +42.9 / +44.4% | +54.7 / +59.7% |

  Only trams would be read differently: 1.32 and 1.35 times today's effect on average floors, 1.36 and 1.46 on tall floors, so "errors hide part of the effect" in three of four cases.
- **"Tall floors need it more"** is not confirmed (section 8).

## 13. Checked against the full paper

*Read in full on 24 December 2026, after the results above. The paper has changed since its first version: it is now by Lu, Kluger, Bates and Wang, "Regression coefficient estimation from remote sensing maps" ([version 7, July 2025](https://arxiv.org/abs/2407.13659), F).*

**The tuned version.** The paper goes one step beyond the form we used. It multiplies the two terms on estimated floors by a factor that makes the range as narrow as possible (its equation 1 and Appendix B):

> corrected effect = effect on recorded floors + factor × (effect on estimates everywhere − effect on estimates in the places compared)

- **A factor of 1 is our form.** It assumes that the *errors* of the estimates are alike in all cities.
- **A factor of 0 uses recorded floors only.** It assumes that the *effects* are alike in all cities.
- If the recorded places were a random sample, any factor would give the right answer, and the paper's the most precise one. Ours are not a random sample, so our form stays the main one.

**How it will be read, written before running it:** with the bands of section 5. If a driver falls in the same band as in our form, the tuned version says the same. If not, we say which one and why. Nothing is replaced. From how closely estimates follow recorded floors (already seen, section 8) we expect factors of about 0.9 and little change.

**The result: the tuned version says the same.** Every driver falls in the same band, and no effect moves by more than 3 points. With / without the 10 m height map:

| | Our form | Tuned version | Factor |
|---|---|---|---|
| Average floors, closeness | +12.6 / +13.4% | +12.4 / +13.0% | 0.98 / 0.91 |
| Average floors, station | +18.5 / +18.1% | +18.5 / +18.1% | 0.94 / 0.88 |
| Average floors, tram stop | +29.5 / +29.9% | +30.8 / +32.5% | 0.98 / 0.94 |
| Tall floors, closeness | +24.6 / +25.8% | +24.2 / +25.1% | 0.93 / 0.88 |
| Tall floors, station | +36.6 / +35.4% | +35.9 / +34.4% | 0.95 / 0.89 |
| Tall floors, tram stop | +46.1 / +49.6% | +48.4 / +52.6% | 1.05 / 1.02 |

**We keep a weight of 1** (decided on 24 December 2026). The paper weights the parts that rest on estimates, to narrow the ranges. We do not, for three reasons: our recorded cities are not a random sample, the weighted version says the same, and a fixed weight is simpler to explain.

The park on average floors, the only doubtful case in section 7, stays on the edge: with the map, its range now runs from just below zero to +6.0%. A second calculation by another route gives the same figures.

**What the paper asks for, and where we stand**

| The paper (F) | Our correction |
|---|---|
| The first term uses estimates for every place, also where the truth is known | Done. The brief's form differs here (section 12) |
| The model behind the estimates must not have learned from the places compared, nor have been tuned on them. Otherwise errors look too small | Done for the floor model: it never saw the area, and its settings have not changed since its first version. **Unknown for the 10 m height map,** which is why everything is repeated without it |
| The recorded places must be a random sample | **Not met.** So the paper's guarantee does not hold for us, and the correction stays a check |
| Ranges by drawing the places again at random. The paper says that this ignores that neighbours are alike | We leave out whole cities in turn, which allows for it |
| A map that fits very well can still give wrong effects | So the good fit of the floor model proves nothing about the effects. This is why the check was needed |

## 14. Limits

- **Eight cities stand for 24.** They give 26,013 places to compare, 58% of them in New York and Houston. Singapore gives only 495. Most of the other cities have few recorded floors, so nothing can be checked there.
- **Recorded buildings are not a random sample,** and the method asks for one ([Lu, Kluger, Bates and Wang](https://arxiv.org/abs/2407.13659), F). If whether floors are recorded depends on how tall a building is, [every method of this kind can be wrong](https://scispace.com/papers/demystifying-prediction-powered-inference-61amr0h1pkhm) (E), also one that uses recorded floors only.
- **Nairobi and Cairo** use Google heights, whose errors the eight cities do not show. Without the two, the results are nearly the same.
- **Recorded floors have errors too.** We take them as true.

## How to repeat it

From `pipeline/`: `python3 checks/height_errors.py learn` and `learn_cities` (about ten minutes), then `buildings` and `hexagons` for every city set (about 35 minutes for all, three at a time), then `python3 checks/height_correction.py example correct carry others` (about three minutes).
