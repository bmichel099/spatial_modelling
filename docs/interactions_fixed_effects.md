# Does the equation need interactions and fixed effects?

**23 December 2026. Twenty-four cities, 173,269 built hexagons, the causes-first equation with the [eight variables](right_variables.md) adopted in v2.1. Every accuracy figure is for empty sites of about 70 ha in areas the model has not seen, average over cities.**

**How the sources were read.** All from their abstracts only (A). Points marked *(our reading)* are ours.

## Short answer

1. **Fixed effects: yes, and they are already in.** Every city has its own level. Between neighbours, the density of the surroundings does the work of one fixed effect per neighbourhood. Adding more changes the local effects by almost nothing.
2. **Finer fixed effects across the board would do harm.** They would wipe out distance to the centre, jobs and secondary centres, which hardly vary inside a neighbourhood. And they can't be used for a new site: a site with nothing built has no fixed effect of its own.
3. **Interactions: no.** Seven of the 35 tested are real patterns, but all seven together leave the typical error where it is (18.8% to 18.9%).
4. **The equation already multiplies.** Each variable changes GFA by a percentage, so a station adds more floor area in a dense place than in a sparse one without any interaction.
5. **A flexible model that finds curves and interactions by itself confirms this.** It gains nothing on the final prediction, and next to nothing in cities it has not seen (section 2).
6. **One interaction is worth knowing for masterplans, not for the equation:** a well-connected station goes with +36% GFA in a centre, against +21% elsewhere. In the two cities where the metro came after the buildings there is no such difference.

## 1. Fixed effects

A fixed effect gives every group of places its own level, so that only differences inside the group are used. It protects against anything the group shares and we can't measure: planning rules, land value, history.

### What the equation has

| Level | How it is held constant |
|---|---|
| City | The average of the city is removed (a city fixed effect) |
| Neighbourhood | For stations, stops, streets and centres: the density of the surroundings and the same conditions there (0.6–1.4 km away) |

Comparing a place with its peers instead of giving each small area a fixed effect is a [published alternative](https://scispace.com/papers/fixed-effects-versus-peers-environmental-valuation-and-1anuvs7mgg) (A). It treats the same bias, and keeps what varies at a coarser scale, which small-area fixed effects absorb.

### What happens with other levels

More GFA for the same change, by the level that is held constant:

| Held constant | Station reaching 40 others | Tram stop | 8 stops, not 4 | 50% more junctions | Centre | Station opened after the buildings (Riyadh, Dhaka) |
|---|---|---|---|---|---|---|
| City only | +33% | +7% | +13% | +3% | +43% | **+30%** (9 to 55) |
| Areas of ~36 km² | +24% | +13% | +10% | +4% | +35% | +9% (−8 to 30) |
| Areas of ~5 km² | +24% | +22% | +9% | +5% | +24% | +3% (−10 to 18) |
| Areas of ~70 ha | +26% | +36% | +8% | +6% | – | −1% (−15 to 15) |
| **City and surroundings (in use)** | **+23%** | **+28%** | **+9%** | **+6%** | **+24%** | **−10%** (−21 to 4) |
| The same, plus areas of ~36 km² | +23% | +29% | +9% | +6% | +28% | −10% |

- **The last column is a test of honesty.** Those metros opened after most buildings around them, so they can't have caused the density. A city level alone fails: it finds +30%. No version with a finer level finds a clear gain, ours included. That alone does not show that the effect elsewhere is real ([timing test](height_timing.md)).
- **Adding fixed effects on top of ours changes nothing** for stations, stops and streets.
- **Tram stops are the least certain:** +7% to +36% depending on the level.

### Why not everywhere

Share of the differences inside a city that is left inside an area:

| | ~36 km² | ~5 km² | ~70 ha |
|---|---|---|---|
| Rail station | 55% | 33% | 12% |
| Distance to a secondary centre | 52% | 17% | 3% |
| Jobs within 15 minutes | 23% | 10% | 4% |
| Minutes to the main centre | 12% | 3% | 1% |

So the citywide variables are measured across the city, after the local ones. Estimates are known to be [sensitive to the scale of fixed effects](https://scispace.com/papers/an-alternative-to-the-standard-spatial-econometric-2r51tyatav) (A), and variables that act at different scales [need controls at different scales](https://scispace.com/papers/an-embarrassment-of-riches-confronting-omitted-variable-bias-3tgnj5op3p) (A).

**What this says about jobs.** With a level for every ~36 km² area, twice the jobs within 15 minutes goes with +1%, not +12%. One reason is our measure, which leaves out jobs closer than 2.5 km. The safe reading: jobs within reach describe where in the city density is high. They are not something a single plan can claim to add.

### When predicting an empty site

A new site has no fixed effect, so the model has to borrow a local level from somewhere:

| Local level taken from | Typical error | R² |
|---|---|---|
| Nowhere: causes alone | 28.1% | 0.37 |
| The rest of its ~36 km² area | 23.1% | 0.51 |
| The rest of its ~5 km² area | 20.6% | 0.59 |
| **The surroundings, 0.6–1.4 km away (in use)** | **18.8%** | **0.66** |
| The surroundings and the ~36 km² area | 18.8% | 0.66 |

## 2. Interactions

An interaction lets the effect of one variable depend on another, for example a station that counts for more in a centre.

**Method.** All 28 pairs of the eight variables and 7 squares (the centre has none: it is yes or no). An interaction passes only if it is significant after [correcting for 35 tests](https://scispace.com/papers/controlling-the-false-discovery-rate-a-practical-and-431ouqffk6) (A), has the same direction in at least three quarters of the cities, and improves what the causes predict in areas and in cities not seen. That is strict on purpose: many published interactions [turn out to be fragile](https://scispace.com/papers/how-much-should-we-trust-estimates-from-multiplicative-2iebxgso2y) (A).

**Result: 18 of 35 are significant, 7 pass every test.**

| Interaction | What it says | R² of the causes (0.367 without) | Final prediction |
|---|---|---|---|
| Minutes to the centre, squared | Distance matters close in, hardly at all far out | 0.374 | 18.8% |
| Tram stop × junctions | Trams go with density only where streets are fine | 0.372 | 18.9% |
| Centre × minutes to the main centre | A centre is worth +29% near the main centre, +21% far out | 0.371 | 18.8% |
| Station × centre | A station counts for more in a centre (see below) | 0.370 | 18.8% |
| Tram stop × stops | Trams go with more density where there are other stops | 0.370 | 18.8% |
| Stops, squared | Extra stops count for a little more where there are many already | 0.369 | 18.8% |
| Stops × junctions | Stops count for more where streets are fine | 0.369 | 18.9% |
| **All seven together** | Three of the seven lose their meaning | 0.379 | **18.9%** |
| All 35 together | | 0.380 | 18.7% |

- **Real, but too small to matter.** The surroundings already carry these patterns, so the final prediction does not move.
- **They overlap.** Put together, three of the seven are no longer distinguishable from zero.
- **They would make the tool harder to read:** a station would no longer have one effect but one per kind of place.

### What would a model find that looks for curves and interactions by itself?

Decision trees on the same variables find any curve and any combination, not only pairs. R² for empty sites of about 70 ha:

| | Causes alone, areas not seen | Causes alone, **cities not seen** | Causes and surroundings, areas not seen |
|---|---|---|---|
| **The equation (in use)** | 0.367 | 0.357 | 0.658 |
| Plain regression, one step | 0.389 | 0.372 | 0.662 |
| Plain regression with all 35 pairs and squares | 0.409 | 0.386 | 0.663 |
| A free curve for each variable | 0.402 | 0.366 | 0.659 |
| Decision trees | **0.470** | 0.375 | 0.665 |
| The equation, then trees on what is left | 0.467 | 0.376 | 0.670 |

- **Inside known cities the trees explain clearly more from causes alone** (0.47 against 0.37). **In a new city almost all of that gain disappears** (0.38 against 0.36). So they mostly learn where the dense parts of known cities are, not a rule that holds elsewhere *(our reading)*.
- **Once the surroundings are known, there is little left to find:** the typical error moves from 18.8% to 18.4% at best.
- **The plain regression predicts slightly better than ours from causes alone.** It mixes both scales, so it credits a station with the place it was put in ([why we don't](chicken_and_egg.md)). We accept that small loss to get effects a masterplan can use.

### Do effects depend on the city?

Eight variables against four traits of the city (size, average density, share of the city near a station, share built over by 1975): **none of the 32 is significant** after the correction. With 21 independent cities this test is weak, and research warns that [effects between levels are unreliable with few groups](https://scispace.com/papers/how-many-countries-for-multilevel-modeling-a-comparison-of-1pdpdh45yb) (A). It agrees with our [earlier test](dense_places_and_cities.md): separate multipliers per city would gain 0.2 points.

### Station and centre: a closer look

This one is close to what a masterplan does, so we tested it further. More GFA for a station that reaches 40 others:

| | Outside a centre | In a centre | Difference |
|---|---|---|---|
| All cities | +21% | +36% | Clear (t = 5.3) |
| Older rail systems | +24% | +40% | Clear (t = 4.5) |
| Metros opened 1984–2009 | +14% | +31% | Clear (t = 3.4) |
| Metros opened after the buildings (Riyadh, Dhaka) | −9% | −11% | None |

- It is not just that bigger centres have stations: with the number of shops and workplaces held constant, the difference remains (+31% against +12%).
- Published work points the same way: around stations in [Seoul](https://scispace.com/papers/ceoldoyeog-jeobgeunseongi-geoncugmul-gaebalmildoe-micineun-5aqia08758) (A) and [Shanghai](https://scispace.com/papers/exploring-synergistic-effect-in-metro-station-areas-a-case-qpx5hvk2st) (A), access and what is built work together.
- **We keep it out of the equation.** It improves nothing in the prediction, and crediting it would lift a plan's station above what the evidence supports ([0 to +12%](note_corrections.md#the-credit-for-a-new-station-row-3)). For design it backs a familiar principle: put the station and the centre in the same place.

## What this does not settle

- These are patterns between existing places, not proof of cause.
- The test of honesty rests on two cities.

**To repeat,** from `pipeline/`: `python3 checks/interactions.py fixed | level | pairs | together | station | traits` and `python3 checks/validation.py trees_causes | trees_new_cities | trees_all`.
