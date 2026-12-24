# Errors in the height data

**Task 6 of the height model, 24 December 2026.** On branch `claude/height-drivers`. It changes neither the live model, v2.1.1, nor the map, nor the list of drivers.

*Sections 1 to 5 were written and committed before any effect was measured on estimated floors. Two readings were made more precise in a second commit, also before any effect: which estimates count when a city is hidden, and what a range that includes zero means.*

**How the sources were read.** F = full text. E = abstract and an automatic extract of the full text. A = abstract only.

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
4. **The corrected effect** is the effect in all 24 cities, measured on estimated floors everywhere, plus the correction ([Lu, Bates and Wang 2024](https://scispace.com/papers/quantifying-uncertainty-in-area-and-regression-coefficient-42jhywirbapv), E).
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
