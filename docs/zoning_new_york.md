# Are planning rules the missing cause? A test in New York

**22 December 2026. A test on the data of v1.7; the model has not changed.** Figures are for empty sites of ~70 ha that the model has not seen (704 sites, five boroughs), unless stated otherwise.

**How the sources were read.** A = abstract only. D = the data provider's own documentation. Points marked *(our reading)* are ours.

**The question.** A model built only on causes gets [about half-way to the tool](causes_only.md). Planning rules looked like the most important missing cause. New York publishes the floor area ratio allowed on each of its 858,313 plots ([PLUTO, version 26v3](https://data.cityofnewyork.us/resource/64uk-42ks)), so there the gap can be measured.

## Short answer

1. **Yes, rules close most of the gap.** With floor-area limits added, a causes-only model closes two-thirds to nearly all of its distance to the tool, depending on how it is measured. The limits alone predict almost as well as the whole tool (16% error against 15%).
2. **But the limits largely record density that was already there.** They explain 81% of the differences between buildings from before 1945, which are older than the limits. So they are not a clean cause either.
3. **For new buildings they do bind.** Since 2010, a 10% higher limit goes with 9% more floor area, whatever stood there before.
4. **A metro station works mostly through the rules.** Near a station, buildings since 2010 are 22% denser. With the same limit, only 4% denser.
5. **Nothing to add to the tool.** The density of the surroundings already carries most of this information, and no worldwide source of limits exists. But this is a condition to state for a brief: a station brings more GFA where the allowed density rises with it.
6. **A side finding needs a decision: New York's observed GFA is about a third too high** (section 5). The pattern is right, the level is not.

## 1. How much of the gap do the limits close?

"Allowed" is the highest of the residential, commercial and manufacturing limits on each plot, added up per hexagon. Typical error / R²:

| What the model knows | Learned in New York | The same, on official floor area | Learned in all 18 cities |
|---|---|---|---|
| Limits only | 16.1% / 0.82 | 15.3% / 0.83 | – |
| All 39 causes | 21.5% / 0.71 | 28.3% / 0.72 | 36.8% / 0.58 |
| **All causes + limits** | **17.2% / 0.82** | **18.2% / 0.85** | **18.8% / 0.80** |
| Density of the surroundings only | 15.8% / 0.84 | 18.7% / 0.82 | – |
| **The tool, masterplan** | **15.1% / 0.86** | **17.8% / 0.84** | **14.9% / 0.86** |
| The tool, masterplan + limit | 12.0% / 0.90 | 13.4% / 0.89 | 11.8% / 0.90 |
| *Share of the gap closed by the limits (error)* | *67%* | *96%* | *82%* |

- **The tool without limits does as well as causes with limits.** One number about the surroundings stands in for the rules quite well.
- **Limits would still improve the tool in New York,** from 15% to 12%. They explain about 30% of what the tool misses there. So where New York is less dense than predicted, the reason is partly a rule, not weak demand.
- **The higher limit for schools and hospitals does not help** (18.8% error instead of 17.2%), so it was left out.
- **Assessed land value adds little** to the causes (21.0%) or to the tool (14.9%). Together with the limits it brings the causes to 13.9%. But the city's assessments follow what is built, so this is not clean evidence *(our reading)*.
- **A simple cap does not help.** Taking the lower of the prediction and the limit leaves the error at 22% against official floor area.

## 2. Cause or record?

Floor area ratio of plots by year of construction, against today's limit on the same plots:

| Built | Differences explained by today's limit | By the density of the surroundings | Middle plot: share of the limit used |
|---|---|---|---|
| Before 1945 | 81% | 75% | 66% |
| 1945–1960 | 68% | 66% | 62% |
| 1961–1999 | 61% | 62% | 74% |
| 2000–2009 | 75% | 71% | 81% |
| 2010 and later | 86% | 68% | 91% |

Today's system [dates from 1961](https://scispace.com/papers/skyscraper-zoning-new-york-s-pioneering-role-2hxm30lhy2) (A), and many limits are more recent. They cannot have caused buildings from before 1945. They were drawn around them. (An earlier law, from 1916, already limited the shape of buildings.)

**What do new buildings follow: the limit, or what stood there before 1961?** With both in one regression, and the tool's variables held equal:

| Built | 10% higher limit | 10% denser older buildings | Explained without / with the limit |
|---|---|---|---|
| 1961–1999 | +3.4% | +3.0% | 68% / 70% |
| 2000–2009 | +5.4% | +1.8% | 76% / 80% |
| 2010 and later | +9.0% | +2.1% | 78% / 88% |

- **For new buildings the limit counts by itself,** more so the more recent they are.
- **A caution:** the data hold today's limits, not those of the year of construction. Some areas were rezoned for the very buildings that followed, which makes the recent link look stronger.

## 3. What happens to the station effect?

| Metro station at 400 m, none before | Limits not held equal | Same limits |
|---|---|---|
| All buildings, tool's variables (learned in New York) | +15% (9 to 22%) | +6% (2 to 11%) |
| Buildings since 2010 | +22% | +4% (0 to 9%) |

Planners allow more near stations, and buildings follow. This fits other evidence:

- In [Bengaluru](http://dx.doi.org/10.22617/WPS230480-2), the gain from the metro more than doubles when floor-area limits near stations are loosened.
- In [Amsterdam](https://doi.org/10.1177/00420980261483896), a new metro line did not raise housing density on average.

**For a brief,** the tool's station effect (+12%, capped at +10%) means "a station, and rules that let density follow". Without the second part, expect less *(our reading)*.

## 4. What research says

- **Limits hold density down where demand is high.** In New York, land value reacts most to the limit [in Manhattan, and less with distance from the centre](https://scispace.com/papers/the-effect-of-far-floor-area-ratio-regulations-on-land-4y17bg6aa6) (A). Chinese cities show the same [between cities](https://scispace.com/papers/measuring-the-stringency-of-land-use-regulation-the-case-of-3lxpwd2fik) (A) and [within Guangzhou](https://scispace.com/papers/assessing-the-stringency-of-land-use-regulation-in-a-high-ffarlpyiqog5) (A).
- **Rules follow land use as well as shaping it.** Early zoning [took its cues from what was there](https://scispace.com/papers/the-long-run-impact-of-zoning-in-us-cities-1pz99cutao), and the two then evolved together (A). Ignoring this [misleads about the effect of zoning](https://scispace.com/papers/an-econometric-analysis-of-land-development-with-endogenous-27kcngw0st) (A, Wisconsin). Section 2 shows the same for New York.
- **Raising limits does not always bring buildings.** A review finds [mixed results](https://scispace.com/papers/zoning-change-upzonings-downzonings-and-their-impacts-on-kycafsqr) (A). In New York, areas where limits were raised [did see more housing built](https://scispace.com/papers/upzoning-and-gentrification-heterogeneous-impacts-of-on6k06karlwb) (A).

## 5. Side finding: observed GFA in New York is too high

PLUTO also gives the floor area of every building, which allows an independent check.

- **Level:** the tool's observed GFA is 37% above the city's figure, in dense and less dense places alike.
- **Pattern:** right. The two agree closely from site to site (correlation 0.97; typical difference 14% once the totals are equal).
- **Cause:** 89% of New York's floor area comes from recorded *heights*, divided by 3 m per floor. Where both are recorded there, a floor takes 3.7 m, roof included.
- **Research agrees that one figure does not fit all.** There is [no consensus on the right one](https://scispace.com/papers/comparison-of-precise-and-approximated-building-height-3nb8betv), and above 4 m is best in Tokyo's commercial and industrial areas (A). Floor heights [differ between cities and uses](https://scispace.com/papers/four-seasonal-composite-sentinel-2-images-for-the-large-5917p8ygqm) (A).

**Which cities are affected?** Only those where most floors come from heights:

| City | Share of known floor area from heights | Metres per floor, measured | Observed GFA too high by about |
|---|---|---|---|
| New York | 89% | 3.7 | 16% from this cause (37% in all) |
| São Paulo | 94% | 3.8 (many typed-in heights, so uncertain) | up to 20% |
| Sydney | 75% | 3.6 | 12% |
| Riyadh | 25% (1% of outlines) | 4.7 (81 buildings only) | unclear |
| London | 67% | 3.2 | 4% |
| Rome | 66% | 3.1 | 2% |
| All others | 0–11% | – | 2% or less |

**The remedy** is one rule for all cities: divide by the metres per floor measured in the city itself, instead of 3 m. In New York it cuts the excess by more than half (from 33% to 15% in the building-by-building comparison). Different figures for low and tall buildings do no better (17%). What remains is probably garages, roofs and floor area that the city does not count; PLUTO calls its own figure a [rough estimate](https://data.cityofnewyork.us/resource/64uk-42ks) (D).

**What it changes and what not.** Every prediction is scaled to its own city's total, so both observed and predicted GFA would drop together in these cities. The effects of the variables and the accuracy should barely move. But a masterplan's GFA in New York, Sydney or São Paulo is overstated until this is fixed.

**Judged on official floor area, the tool is less accurate in New York:** 22% typical error for a masterplan and 20% for the map, instead of 15% and 14% on our own figures.

## 6. Limits of this test

- **One city.** New York has precise limits on every plot. Elsewhere rules may be looser, or negotiated project by project.
- **37 areas only.** A regression with 39 causes is unstable in one city, which is why the version learned in all 18 cities is shown too.
- **Bonuses are not in the data:** the limits leave out extra floor area for plazas or affordable housing (D). That is one reason why new buildings exceed them by 20% in total.
- **Comparisons between places, not proof.** They show what goes together after holding other things equal.

Code: `pipeline/checks/zoning.py`, `pipeline/checks/floor_height.py`.
