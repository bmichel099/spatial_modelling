# Would the regression stand up to an academic review?

**23 December 2026. Twenty-four cities, 173,269 built hexagons, the equation of [v2.1](methodology.md). Nothing in the model changes; these are tests.**

**How the sources were read.** All from their abstracts only (A). Points marked *(our reading)* are ours.

## Short answer

1. **The effects survive every standard test of precision.** They stay clearly different from zero even when whole cities are treated as the unit of chance.
2. **Being next to dense places does not drive the other effects.** Treating the density of the surroundings as a result rather than a given lowers its own weight (0.96 to 0.79) and leaves stations, stops, streets and centres where they were. The 0.79 itself fails a test and should not be relied on (section 2).
3. **Three weak points a reviewer will raise:**
    - **Something unmeasured could still explain the station and stop effects.** It would need to matter 0.8 to 0.9 times as much as everything we do measure. The usual benchmark is 1.
    - **The centre premium depends on what counts as surroundings:** +16% with a nearer ring, +24% as in use, +32% to +38% with a wider one.
    - **The street effect is about land being built on, not about height.** Among places that are already well covered by buildings it disappears.

## 1. Precision

Nearby places are alike, so 173,269 hexagons are not 173,269 independent facts. The 95% ranges come from [redrawing whole areas](https://scispace.com/papers/bootstrap-based-improvements-for-inference-with-clustered-1m8x7cabov) (A), and get wider as those areas grow:

| More GFA for… | Effect | Areas of ~36 km² (in use, 1,076) | Areas of ~250 km² (252) | Whole cities (21) |
|---|---|---|---|---|
| Station at 400 m reaching 40 others | +22.8% | 20 to 26 | 20 to 26 | 17 to 28 |
| Tram stop at 400 m | +28.0% | 19 to 38 | 19 to 37 | 15 to 37 |
| 8 stops instead of 4 | +9.1% | 8 to 10 | 8 to 10 | 7 to 12 |
| 50% more junctions | +5.6% | 5 to 6 | 5 to 7 | 3 to 8 |
| Being a centre | +24.4% | 23 to 27 | 22 to 27 | 21 to 28 |
| 20 minutes to the main centre instead of 30 | +11.4% | 9 to 14 | 8 to 16 | 6 to 18 |
| Twice the jobs within 15 minutes | +11.6% | 10 to 13 | 9 to 13 | 8 to 15 |
| 2 km from a secondary centre instead of 4 | +5.9% | 5 to 8 | 4 to 8 | 3 to 10 |

**Which range to use?** The last column. The model is meant for cities it has not seen, and these ranges say how far an effect could differ with another set of cities. With 21 city sets they are approximate themselves. *(Until 23 December 2026 the narrower ranges were given as the main result.)*

**Is ~36 km² large enough for these 24 cities?** Yes. What the full model leaves unexplained is alike among direct neighbours (Moran's I 0.29) and no longer alike from the second ring on, about 700 m away (0.03 or less). Density itself is still alike 3.5 km away (0.27).

## 2. The density of the surroundings is itself a result

It is on both sides of the equation: a place depends on its neighbours, and they on it (the ["reflection problem"](https://scispace.com/papers/identification-of-endogenous-social-effects-the-reflection-rurdh6yhqn), A). The standard remedy is to use only the part of it that [the causes further away](https://scispace.com/papers/a-generalized-spatial-two-stage-least-squares-procedure-for-2q6js9kk1b) explain (A).

| Step 1 | Station | Tram stop | Stops | Junctions | Centre | Weight of the density around |
|---|---|---|---|---|---|---|
| As in use | +23% | +28% | +9% | +6% | +24% | 0.96 |
| All eight causes in one step | +22% | +28% | +9% | +6% | +22% | 0.96 |
| **The same, corrected for the two-way link** | **+22%** | **+29%** | **+9%** | **+6%** | **+23%** | **0.79** (±0.09) |
| Without the density of the surroundings | +17% | +31% | +9% | +5% | +52% | – |
| Without any surroundings | +59% | +14% | +17% | +3% | +50% | – |

- The correction rests on instruments that are strong enough (F = 28; a common minimum is 10), though they explain only 3% of what is left.
- **They are less far away than the method assumes, and they disagree** *(added on 23 December 2026)*. 51% of their weight lies within 1.4 km, 2% on the place itself. With eight instruments for one weight, it can be tested whether they agree. They do not (Hansen's J 33.8, P < 0.001, by areas of ~36 km²; 14.3, P = 0.046, by whole cities). The 0.79 is therefore not reliable.
- **The other effects do not depend on it.** For any weight between 0.4 and 1.1, a station goes with +21 to +22%, a tram stop with +28 to +31%, stops with +9%, junctions with +5.5% and a centre with +21 to +25%.
- So 0.96 describes how alike neighbours are. It is right for predicting, and too high as an effect of one on the other.
- Without the density of the surroundings, a centre looks worth +52%: centres sit in dense parts of the city.

## 3. Something we don't measure

How strong would an unmeasured cause have to be, compared with all measured ones, to bring an effect to zero? ([Oster 2019](https://scispace.com/papers/unobservable-selection-and-coefficient-stability-theory-and-1r9lpwnnl2), A; 1 is the usual benchmark.)

| | Alone | In the equation | Strength needed |
|---|---|---|---|
| Street junctions | +11% | +6% | 2.9 |
| Tram stop | +81% | +28% | 2.3 |
| Being a centre | +104% | +24% | 1.2 |
| Stops within 800 m | +33% | +9% | **0.9** |
| Rail station | +112% | +23% | **0.8** |

Stations and stops fall just short. Planning rules are the obvious candidate: they often allow more around stations. This is one more reason to credit a plan's station with less than the equation says ([limits](lever_evidence_v12.md)).

## 4. Other samples and settings

| | Hexagons | Station | Tram stop | Stops | Junctions | Centre | Main centre | Jobs | Secondary centre |
|---|---|---|---|---|---|---|---|---|---|
| **As in use** | 173,269 | +23% | +28% | +9% | +6% | +24% | +11% | +12% | +6% |
| Half or more of GFA from recorded floors or heights | 64,640 | +23% | +36% | +11% | +4% | +27% | +16% | +9% | +4% |
| The same without Sydney | 57,671 | +21% | +32% | +11% | +3% | +25% | +18% | +9% | +4% |
| Less than half | 108,629 | +19% | +20% | +8% | +7% | +22% | +8% | +13% | +6% |
| Nearest half to the main centre | 86,629 | +23% | +26% | +9% | +6% | +26% | +17% | +11% | +7% |
| Furthest half | 86,640 | +23% | +36% | +9% | +5% | +23% | +2% | +11% | +6% |
| Buildings cover more than 15% of the place | 126,615 | +20% | +17% | +6% | **−1%** | +23% | +16% | +7% | +3% |
| Buildings cover more than 15% of its *surroundings* | 152,619 | +23% | +27% | +9% | +6% | +23% | +11% | +10% | +4% |
| Units of ~70 ha | 23,191 | +22% | +22% | +9% | +3% | +29% | +13% | +12% | +5% |
| Surroundings 0.3–1.0 km away | 173,269 | +24% | +32% | +9% | +6% | **+16%** | +11% | +12% | +7% |
| Surroundings 0.9–1.7 km | 173,269 | +24% | +26% | +10% | +5% | **+32%** | +11% | +12% | +5% |
| Surroundings 1.2–2.4 km | 173,269 | +25% | +24% | +10% | +5% | **+38%** | +11% | +12% | +5% |
| Closeness fades twice as fast | 173,269 | +14% | +19% | +9% | +6% | +25% | +14% | +12% | +7% |
| Closeness fades half as fast | 173,269 | +36% | +34% | +9% | +6% | +24% | +8% | +11% | +5% |

- **Sydney does not belong with the recorded cities** *(added on 23 December 2026)*. Only 37% of its floor area is really recorded; another 34% rests on heights that were estimated from imagery. Without it, the effects are nearly the same.
- **No single city drives any effect.** Leaving out one city at a time, the station effect stays between +21% and +24%, and the centre between +24% and +26%.
- **Streets.** Choosing places by their own coverage means choosing by part of the result, which pulls effects towards zero. But only junctions vanish. More junctions go with land being built on at all, not with taller buildings *(our reading)*.
- **Centres.** With a nearer ring, part of the "surroundings" belongs to the centre itself; with a wider one, the comparison is with more ordinary places. +24% is a middle value, not a constant of nature.
- **Fading.** Accuracy is the same for all three speeds, so the data can't tell them apart. The credit a plan gets for a station is limited anyway (0 to +12%).

## 5. Shape of the errors

- **Logarithms are right:** GFA per hectare is strongly skewed (4.2), its logarithm hardly (0.0).
- **The spread of the errors is nearly even:** 0.53 in the least dense tenth of predictions, 0.49 in the densest.
- **From logs back to m²,** each city is scaled to its observed total. The factor is 1.13 on average, the same as the [standard correction](https://scispace.com/papers/smearing-estimate-a-nonparametric-retransformation-method-44woc2i3zm) gives (A, 1.14).

## 6. Are the densest places predicted too low?

**Not in general.** The figure given for v2.1, 82% of what is built in the densest tenth of sites, came from picking sites *after* seeing what was built. Such sites include those that are dense for reasons no model sees, so any model looks too low on them (the [forecaster's dilemma](https://doi.org/10.1214/16-STS588), A). The [same test on v1.6](dense_places_and_cities.md) gave the same answer.

| ~70 ha sites, areas not seen | GFA, predicted / built |
|---|---|
| The tenth that turned out densest | 81% |
| The same for a perfect model with the same scatter (simulated) | 80% |
| **The tenth that the model expects to be densest** | **100%** |
| The 1% that the model expects to be densest | 97% |
| The tenth with the densest surroundings | 99% |
| Centres | 97% |
| Centres in the densest quarter of surroundings | 95% |
| Centres in the least dense half | 102% |

A masterplan can only be judged the second way: its conditions are known beforehand, its outcome is not. Centres in already dense areas come out 5% low, which is worth keeping in mind.

**To repeat,** from `pipeline/`: `python3 checks/econometrics.py describe | steps | residuals | lag | stability | sample | dense | settings`, and `python3 checks/note_corrections.py instruments | recorded` for the points added on 23 December.
