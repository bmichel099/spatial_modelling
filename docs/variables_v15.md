# Which variables matter, by how much, and do they overlap?

**22 December 2026, methodology v1.5. Eighteen cities, 125,653 built hexagons. The shorter list is in use. The proposal in section 5 was adopted in v1.6 ([write-up](regression_v16.md)).**

The principle of the tool: find the variables of a regression that determine density, measure how much each one goes with it, and use that to predict what a masterplan could reach. So every variable has to matter, and no two should say the same thing. This note checks the model against that.

**How the sources were read.** A = abstract only. Points marked *(our reading)* are ours.

## Short answer

1. **Eight variables do the work of fourteen.** The typical error of a 70 ha site goes from 16.9% to 17.1%, a difference within the noise. In a city the model has never seen: from 17.0% to 17.3%.
2. **Six were dropped because they repeated others or changed nothing:** street integration, main-road length, jobs reachable by car, and distance to the centre, to water and to parks.
3. **No serious overlap is left.** The most overlapping variable went from a score of 6.0 to 2.2 (above 5 is usually called a problem).
4. **The surroundings and the amenities carry most of the prediction.** Stops, metro and junctions follow. Main roads work the other way: land next to one is less built.
5. **For a masterplan, one ordinary regression predicts as well as the more complex model of v1.5** (18.2% against 18.1%), and gives one clear effect per variable.

## 1. The eight variables

"Effect" is what goes with a change that a masterplan could make, everything else equal, from an ordinary regression (section 4). It is a pattern between existing places, not a proven cause.

| Variable | Change | GFA of the site | 95% range | Cities that agree on the direction | Overlap |
|---|---|---|---|---|---|
| Density of the surroundings (0.6–1.4 km) | 10% denser | +10% | +9% to +10% | 18 of 18 | 1.1 |
| Metro station | At 400 m, none before | +12% | +10% to +14% | 17 of 17 | 1.1 |
| Tram or light-rail stop | At 400 m, none before | +12% | +7% to +16% | 10 of 14 | 1.0 |
| Train station | At 400 m, none before | +9% | +7% to +10% | 13 of 18 | 1.0 |
| Stops within 800 m (mostly bus) | 8 instead of 4 | +11% | +10% to +12% | 18 of 18 | 1.4 |
| Junction density | 50% more than around | +4% | +3% to +5% | 15 of 18 | 1.3 |
| Main road | At 100 m instead of 500 m | −4% | −5% to −3% | 14 of 18 | 1.1 |
| **The site is a centre** (its amenities reach the level of a centre) | Yes instead of no | **+25%** | +23% to +28% | 18 of 18 | 1.1 |

- **Amenities appear as "is a centre"**, because that is how a masterplan uses them ([the centre rule](centre_premium.md), section 5). On the city map their number is known and used directly: twice the amenities goes with +17% GFA.
- **With the number of amenities known, stations look smaller:** metro +6%, train +2%. Much of what goes with a station comes through the shops around it. Holding shops fixed would hide that part ([overadjustment, Schisterman et al. 2009](https://scispace.com/papers/overadjustment-bias-and-unnecessary-adjustment-in-2n2ydsa7x6), A). This is one more reason to leave the number of amenities out for a masterplan.
- **These sizes are plausible.** Published before-and-after studies support up to [+10% for a station and for street layout, and −5% to +5% for main roads](lever_evidence_v12.md). Metro and tram are slightly above that limit, the others within it.
- **Trains and trams are the least certain.** In 5 of 18 and 4 of 14 cities the pattern runs the other way. They stay because a plan names the type of station, and the types barely overlap.

**The surroundings are not a cause.** They stand in for what cannot be measured everywhere: rules, land value, history. Without them the error rises from 17.5% to 21.3%. Comparing a place with what is around it is a published way to deal with such missing factors ([Druckenmiller & Hsiang 2018](https://scispace.com/papers/accounting-for-unobservable-heterogeneity-in-cross-section-3tf21lmwyf), A).

## 2. The six that were dropped

Rule: the shortest list whose error is within one standard error of the full list (one-standard-error rule, from [Breiman et al. 1984](https://doi.org/10.1201/9781315139470)). All tests are on areas the model has not seen, with the site treated as empty.

| Dropped | Why |
|---|---|
| Street integration (800 m) | Says nearly the same as junction density (correlation 0.90). Of the two, junction density predicts better |
| Main-road length within 800 m | Repeats the distance to a main road. Its effect points the same way in only 9 of 18 cities, that of distance in 14 (16 and 18 once amenities are known) |
| Jobs reachable by car | No change in accuracy: the surroundings already tell |
| Distance to the centre | The same |
| Distance to water, distance to parks | A real but small pattern for single hexagons (3–4% for a typical difference); no gain in accuracy for a site |

**Two of these were chosen on purpose earlier:** main-road density was asked for, and integration comes from space syntax. Both describe something real. They add nothing *once the others are known*.

Leaving variables out one at a time, least useful first:

| Left in the model | Typical error | R² | Rise in squared error (standard error) |
|---|---|---|---|
| All fourteen | 16.9% | 0.70 | – |
| Without centre distance, jobs, train, integration, main-road length | 17.0% | 0.70 | +0.1% (0.3) |
| … and without park, water, metro | 17.0% | 0.70 | +0.7% (0.4) |
| … and without main road | 17.1% | 0.70 | +1.3% (0.5) |
| … and without tram | 17.2% | 0.69 | +2.7% (0.6) |
| Surroundings, junctions and amenities only | 17.4% | 0.68 | +5.0% (0.6) |

The lists compared directly:

| List | Typical error | R² | Rise in squared error (standard error) |
|---|---|---|---|
| Fourteen variables (v1.4) | 16.9% | 0.700 | – |
| **Eight variables (v1.5)** | **17.0%** | **0.699** | **+0.2% (0.4)** |
| Main-road length instead of distance | 17.2% | 0.697 | +0.5% (0.5) |
| No main-road variable | 17.1% | 0.697 | +0.7% (0.5) |
| Integration instead of junctions | 17.1% | 0.695 | +1.5% (0.5) |
| Only surroundings and amenities | 17.6% | 0.679 | +6.6% (0.8) |

(The published figure for v1.5 is 17.1%: refitting moves the last digit.) In cities the model has never seen the picture is the same: the eight variables raise the squared error by 0.4% (0.4), only surroundings and amenities by 4.1% (0.7).

- **The train is the exception to the rule.** Strictly it could go, because amenities already carry its effect. Where amenities are not known, as in a masterplan, it matters (table in section 1).
- **Where amenities are not known the cut costs slightly more:** 19.3% against 19.0%, or +1.6% squared error (0.4). We accept that for a list half as long.

## 3. Overlap

Overlap is measured with the variance inflation factor: 1 means that a variable says something entirely its own. Above 5 is often called a problem, though such cut-offs are only rules of thumb ([O'Brien 2007](https://scispace.com/papers/a-caution-regarding-rules-of-thumb-for-variance-inflation-24tjiqe7j6), A).

| | Fourteen variables | Eight variables |
|---|---|---|
| Street integration | 6.0 | – |
| Junction density | 5.4 | 1.4 |
| Density of the surroundings | 2.3 | 2.0 |
| Amenities | 2.3 | 2.2 |
| All others | 1.1 – 2.0 | 1.1 – 1.7 |

**One variable, two forms.** The model reads each variable twice: its own value, and the difference from the surroundings. That is one variable compared with its context, not two (a form recommended as a starting point in spatial econometrics, [Halleck Vega & Elhorst 2015](https://scispace.com/papers/the-slx-model-3meigq1xtj), A). Using only one form was tested on the fourteen variables: it raises the squared error by 5% to 7%.

## 4. The ordinary regression

Log density of a hexagon on the variables above, within cities. Each enters once, as the difference from its surroundings. Distances become closeness (halved every 700 m for stations and every 350 m for main roads). Standard errors allow for neighbouring sites being alike (areas of ~36 km²).

| 70 ha site, area not seen | Typical error | R² | City never seen |
|---|---|---|---|
| Surroundings only | 20.0% | 0.59 | 20.1% / 0.59 |
| + stations, stops, junctions, main road | 19.5% | 0.62 | 19.4% / 0.62 |
| + is a centre (for a masterplan) | 18.8% | 0.64 | 18.9% / 0.64 |
| + number of amenities instead (for the map) | 17.8% | 0.68 | 17.8% / 0.68 |
| *Model of v1.5 (gradient-boosted trees), with amenities* | *17.1%* | *0.70* | *17.3% / 0.69* |

## 5. Does everything still fit the principle?

| Part of the method | Fits? | Why |
|---|---|---|
| Eight variables | Yes | Each one matters and none repeats another |
| Density of the surroundings | Justified exception | Not a cause, but the best stand-in for rules, land value and history |
| Centre rule | Yes | It is one more variable: is the site a centre, yes or no, and how much GFA goes with it |
| Centre potential view | No | It answered another question. Removed |
| Gradient-boosted trees | Only partly | They gain 0.7 points on the map and nothing for a masterplan, and give no single effect per variable |
| A ceiling for a site | No | It adds a second output next to the predicted GFA. Not in the tool; we suggest leaving it out |

**Proposal, adopted in v1.6: use the one ordinary regression for both the map and masterplans.** The figures below are those of the proposal; the final ones are in the [v1.6 write-up](regression_v16.md).

- **For a masterplan it is as good:** 18.2% typical error against 18.1% for the trees with the centre rule, measured the same way ([table](centre_premium.md), section 5).
- **On the map it costs 0.7 points** (17.8% against 17.1% for a 70 ha site; 29.7% against 28.7% for a single hexagon).
- **It is easier to defend.** Every number in section 1 can be read, questioned and compared with published studies.
- **It behaves predictably where a masterplan is unlike existing places.** In a comparison across scientific data sets, simple linear models did as well as complex ones when predicting outside what they had seen ([Muckley et al. 2023](https://scispace.com/papers/interpretable-models-for-extrapolation-in-scientific-machine-4p401zm0hr), A).

*Invented example:* a site that would hold 500,000 m² as it stands. A metro station at 400 m (× 1.12), 50% more junctions than around (× 1.04) and the amenities of a centre (× 1.25) give 500,000 × 1.46 = about 730,000 m².

## 6. Limits

- **Patterns, not causes.** Stations are often built where density is already expected, and shops follow residents. The limits from published studies stay in place ([evidence](lever_evidence_v12.md)).
- **The centre effect is the largest and the least causal.** Measured in a way that penalises dense places it is +7% instead of +30% ([write-up](centre_premium.md), section 2).
- **About 30% of the differences between sites stay unexplained** (R² 0.70). None of the dropped or tested variables closes that gap.
- **Findings from single cities can differ.** In Atlanta, for example, street and land-use measures had [mixed effects on building density](https://scispace.com/papers/building-density-of-parcels-and-block-faces-from-a-dszsqdm9fg) (A), depending on scale and use.

Code: `pipeline/checks/variables.py`. Results are written to `data/out/variables_*.json`.
