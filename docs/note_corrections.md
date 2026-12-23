# Corrections to the text of version 2.1.1

**23 December 2026. The model, its figures and the city map are unchanged. What changes is what the text says about them: in the note for peer review, on the [methodology page](methodology.md) and on the pages behind it.**

## Short answer

1. **A new station:** the [timing test](height_timing.md) does not settle whether the extra floor area near stations is an effect or placement. The text said that comparing neighbours *passes* such a test. It now says "not settled", and a masterplan's station gets a range from 0 to +18% instead of "at most +18%".
2. **Ranges:** the main ranges now come from whole cities, because the model is meant for cities it has not seen. They are about twice as wide, except for tram stops.
3. **A masterplan's result:** one central figure with its range, instead of one figure alone.
4. **All figures behind the corrections were calculated again.** They hold, with two small changes: 1,972 centres instead of 1,974, and the instruments of the note's section 7.2 can not only be tested, they fail.

## What was corrected

In the note, every row is one suggestion, to be accepted or rejected.

| | The text said | It now says | Where |
|---|---|---|---|
| 1 | Comparing neighbours finds no station effect where the metro opened after the buildings, so it passes the test | It finds −15% there (−25 to −3), on floors that are almost all estimated. A stricter test does not settle whether the extra floor area near stations is an effect or placement | Note: abstract, 1, 8, 8.2 to 8.4, 9, 10. Methodology 4.2, 9, 11 |
| 2 | The effect grows with the age of the system, and is larger on land that was still open in 1975 | In the stricter test, neither difference is clear | Note 8.2 |
| 3 | A masterplan's station gets +18% at most | 0 to +18% | Note 9, 11. Methodology 9 |
| 4 | Ranges come from areas of 36 km², which is wide enough | Whole cities give the main ranges. The narrower ones only hold for these 24 cities | Note: abstract, 5.4, 5.5, 6.1, 7.1, 11. Methodology 5, 8 |
| 5 | R² is 0.66 for a 70 ha site | The same, next to what stands behind it: copying the surroundings alone reaches 0.61, the causes alone 0.37 in areas and 0.36 in cities not seen | Note: abstract, 6.2. Methodology 8 |
| 6 | The answer for a masterplan is one predicted GFA | One central figure with its range. The difference from the surroundings is first reduced by about a fifth: +55% becomes about +41% | Note 6.2, 9. Methodology 2, 3, 8, 9 |
| 7 | Being a centre: an upper limit | It could be entirely reverse causality, so a masterplan's centre is a scenario | Note 8.3, 9, 10. Methodology 6, 9 |
| 8 | Minutes to the main centre: a cause in the long run | An association. It is measured across the city, which is the way of measuring that fails for stations | Note 8.3. Methodology 8 |
| 9 | Street junctions: partly a cause | An association. Their timing has not been tested | Note 8.3 |
| 10 | The instruments are conditions more than 1.4 km away, which cannot be tested | 51% of their weight lies within 1.4 km. They can be tested, and they disagree. The effects of stations, stops, streets and centres hardly depend on them | Note: abstract, 7.2, 11 |
| 11 | The floor model uses no variable of the density equation, so its errors are not built to fit | Building volume from the same satellite source (GHSL) feeds both the floor estimates and the measure of jobs | Note 4.4. Methodology 7.4 |
| 12 | Observed GFA is compared with New York's records | The same, and the model's own error there: 22% against official floor area, 15% against our observed GFA | Note 4.4. Methodology 8 |
| 13 | 23,201 sites, of which 1,974 are centres | 23,191 and 1,972 | Note 4.5 |
| 14 | Sydney is a city with mostly recorded floors | Only 37% of its floor area is really recorded. Another 34% rests on heights that were estimated from imagery | Note 7.3, A.2 |

- **Rows 1, 8 and 9 follow one rule:** nothing is called a cause unless a test of timing supports it.
- **Rows 2 and 9 go beyond the review** that asked for these corrections. They follow from the same rule and the same test.

The same claims were corrected on the pages on [the order of events](chicken_and_egg.md), [econometric tests](econometric_tests.md) and [fixed effects](interactions_fixed_effects.md).

**Still to correct, once agreed:** the notes under the city map. They give 19% to 37% for a tram stop (whole cities: 15% to 37%), and say that a masterplan's station would be credited with 18%.

## The figures behind them

### The range for one site (row 6)

Observed ÷ predicted GFA, sites of ~70 ha treated as empty, average over 21 city sets:

| Share of sites below | 5% | 10% | 25% | 50% | 75% | 90% | 95% |
|---|---|---|---|---|---|---|---|
| Areas not seen | 0.60 | 0.67 | 0.80 | 0.96 | 1.15 | 1.39 | 1.57 |
| Cities not seen | 0.60 | 0.67 | 0.80 | 0.96 | 1.15 | 1.39 | 1.57 |

- **Eight in ten sites lie between 33% below and 39% above their prediction,** half of them between 20% below and 15% above.
- **The middle site is 4% below,** because every city is scaled to its total, and a few very dense sites hold much of it.
- **Reducing differences by a fifth makes them fair on average, not more accurate.** The typical error goes from 18.8% to 19.0%, R² stays at 0.66, and the range stays nearly the same (33% below to 37% above). A predicted +55% becomes 1.55^0.79 = 1.41.

### The station in Riyadh and Dhaka (row 1)

| Test | A station that reaches 40 others, floor area |
|---|---|
| The equation in use | −9% (−20 to +4) |
| [Timing test](height_timing.md), both cities together | −10% (−21 to +3) |
| The same, earlier building held constant | −1% (−11 to +10) |

The −15% in row 1 is for a metro station at 400 m instead of 5 km, in the equation proposed on 22 December.

### The instruments (row 10)

The density of the surroundings is itself an outcome. The standard remedy explains it by the conditions around the surroundings. "Around the surroundings" reaches back: on a full grid, 51% of the weight lies within 1.4 km of the place, 2% on the place itself.

Each of the eight instruments gives its own estimate of the same weight. If all were valid, they would agree:

| Instrument: conditions around the surroundings | Weight of the density around |
|---|---|
| Jobs, tram stops, stops, stations | 0.80, 0.81, 0.76, 0.73 |
| Centres, secondary centres | 0.67, 0.48 |
| Street junctions | 1.56 |
| Minutes to the main centre | 0.01 |
| **All together** | **0.79** |

They do not agree (Hansen's J with 7 degrees of freedom: 33.8 by areas of 36 km², P < 0.001; 14.3 by whole cities, P = 0.046). With 21 city sets the second figure is approximate. Junctions and minutes are also very weak instruments.

**This changes nothing for the effects.** Whatever weight between 0.4 and 1.1 is used, a station goes with +21 to +22%, and a centre with +21 to +25%.

### New York (row 12)

704 sites of ~70 ha in the five boroughs, areas not seen, both sides scaled to the same total:

| Compared | Typical difference |
|---|---|
| Model against official floor area | 22% |
| Model against our observed GFA | 15% |
| Our observed GFA against official floor area | 13% |

The first two are the same as [measured with version 1.7](zoning_new_york.md).

### The number of sites (row 13)

Ten sites on the border between The Hague and Rotterdam have at least five built hexagons in total, but fewer than five in each city. The accuracy tables count by city and leave them out (23,191). The definition of centres looks at both sides together, so its count included them (23,201). Two of the ten are centres.

## To repeat

From `pipeline/`, after `model.py`, `centres.py` and `checks/zoning.py prepare`:

```bash
python3 checks/note_corrections.py sites range instruments recorded new_york late_metros
```
