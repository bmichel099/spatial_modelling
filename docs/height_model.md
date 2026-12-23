# The height model

**Task 5 of the height model, 23 December 2026.** On branch `claude/height-drivers`. It changes neither the live model, v2.1.1, nor the map.

*Sections 1 to 4 were written and committed before the model was fitted.*

**How the sources were read.** F = full text or data. A = abstract only.

## 1. What is fixed before the fit

**The list of drivers is closed:** minutes to the main centre, rail station, tram stop, street junctions, water, park and slope. Nothing is added or removed because of what this task shows. Land lost within 2 km is left out.

**One equation, three outcomes.** Average floors is the main outcome. Tall floors (the floors that the tallest tenth of the floor area reaches) and coverage of usable land use the same drivers. Each driver enters in place; those that differ between neighbours also enter as the average of the surroundings (0.6 to 1.4 km) and of the wider area (about 36 km²). The height or density of a place and its surroundings is never an input.

**Three labels.** They replace all earlier wording.

| Label | When | What it means |
|---|---|---|
| **Passes** | All conditions hold, and more cities agree than the minimum | Read as an effect |
| **Borderline** | All other conditions hold, and the number of agreeing cities is exactly the minimum or one below it | Neither passed nor failed. Stays in the equation; a plan gets no credit for it |
| **Fails** | Anything else | Stays in the equation; not read as an effect |

The conditions are those of [height_drivers.md](height_drivers.md#1-the-rule-for-keeping-a-driver): the 95% range excludes zero; at least three quarters of the cities agree on the direction; the eight cities with mostly recorded floors point the same way; so does every other choice. The minimum is 16 of 21 cities, or 13 of the 17 with trams. So 15 or 16 cities (12 or 13 for trams) is borderline, and it takes 17 (14) to pass.

**What a plan is credited with does not change here.** A new station gets 0 to +12% on average floors, +6% in the central figure, and nothing on coverage. Borderline drivers get nothing.

**Slope never stands alone.** Wherever its effect on coverage is reported, this goes with it: Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, point the other way.

**Near runways** (within 4 km of one of 1,200 m or more) the tool gives a warning. It gives the height left above the ground only where that is at least 30 m. Elsewhere it only says that the airport's limits must be checked.

## 2. How the results on tall floors will be read

**What we have already seen.** On tall floors, only slope and land lost have been measured (task 4). The effects of the other six drivers have not been looked at.

**The rule** has two more conditions for tall floors, set in task 4: in the eight cities with mostly recorded floors, the effect has the same direction and at least half the size (in logs) it has in all cities. The main figure is the one of the eight cities; the one of all cities stands beside it.

| Result | What we will say |
|---|---|
| Passes on tall and on average floors | It goes with taller buildings, towers included |
| Passes on tall floors only | It goes with towers, not with average height. For water and parks this would fit the idea that views pay for height. It gets no credit in a plan before it is confirmed in new cities (task 7) |
| Passes on average floors only | It goes with average height. For towers we cannot tell, because tall floors are measured less well. We will not say that towers do not respond |
| Fails, and both ranges (all cities, eight cities) lie within −10% to +10% | No effect of a size that matters |
| Fails, and a range is wider than that | We cannot tell |
| Meets the rule, but the range of the eight cities includes zero | The direction is supported, the size is not |

**"Stronger on towers than on average floors"** will only be said if the effect on the ratio of the two (tall ÷ average floors) has a 95% range that excludes zero, in all cities and in the eight.

**Nothing on tall floors changes a credit.** The timing test covers average floors only, so a new station adds nothing extra to tall floors, whatever comes out.

## 3. How the rest is measured, and what counts as good

| Part | How | Good if |
|---|---|---|
| **Level of a city** | One factor per city makes predicted average floors (total floor area ÷ total footprint) equal to the observed. Tall floors: the average weighted by footprint. Coverage: total footprint ÷ total usable land. For 70 ha, tall floors get their own factor, because they cannot be averaged from smaller places | Exact |
| **Range of a site** | Sites of about 70 ha, predicted by an equation that has not seen their city. The 80% range runs from the lowest to the highest tenth of observed ÷ predicted, every city counting the same. To check it, the range for each city comes from the *other* cities only, from equations that saw neither | On average over the cities, 75 to 85% of sites fall inside. If not, that is the result; the range is not adjusted to fit |
| **Spread between cities** | Each effect is estimated in each city alone, with an error from its areas of about 5 km². They are combined by a [random-effects model](https://doi.org/10.1016/0197-2456(86)90046-2), which gives the [range to expect in a new city](https://scispace.com/papers/interpretation-of-random-effects-meta-analyses-3wqyseoko4) (A), 95% | Reported, no threshold |
| **Other choices** | Access to jobs instead of minutes, equal weight for every city, Poisson, without the wider area, recorded floors only | Part of the rule |
| **History** | The share of land already built over in 1975 (GHSL), in place, in the surroundings and in the wider area, held constant. Never used to predict | The station effect "remains" if at least three quarters of it are left and its range excludes zero, as in [height_timing.md](height_timing.md). On average floors we have seen a close relative of this test there, so only the result on tall floors is new |
| **Main centres** | Distance from each main centre in `config.py` to the published [prime locations](https://sites.google.com/view/ahlfeldt/toolkits-and-webtools/prime-locations) of the city: to the nearest and to the largest | Cities more than 2 km apart are listed. No centre is moved |

## 4. The test on made-up data

The question: if we knew the true effects, would this equation find them, and would its 95% ranges contain them?

- **The cities stay real:** the same hexagons, streets, water, parks, slopes and trams. Only the heights are made up, from known effects plus hidden causes.
- **The true effects:** minutes +10%, rail station +20%, tram stop +20%, junctions +8%, water −8%, park 0, slope −9%. These are the sizes seen so far, on floors for the first three and on coverage for the last four. The equation is linear, so the choice hardly matters for the result.
- **They differ between cities,** as much as the fitted model says they do.
- **The hidden causes** have the size of the real errors in each city, and their pattern in space: neighbours share them, and more so the closer they are.
- **Three placements of stations:**
  1. *As today:* stations stay where they are, and hidden causes fall independently of them. 500 rounds.
  2. *Anywhere:* every station moves to a built place drawn at random in its city. 300 rounds.
  3. *In tall areas:* half of the stations move to the tenth of areas (70 ha) that is tallest before any station is built. The other half go anywhere. 300 rounds.
- **Counted:** the average error of every effect, and how often its 95% range contains the truth. For the station also without the surroundings in the equation, to show what they contribute.

**How it will be read.** An effect is measured well if its average error is at most a quarter of the true effect (2 points for the park) and its range contains the truth in at least 90% of the rounds. In placement 3 we expect some error, because no equation without a timing test can remove placement altogether. Its size says how much of the station effect could be placement. It does not change the credit of 0 to +12%, which already starts at nothing.

**What this test cannot show.** It has no hidden cause that is tied to the main centre, such as an old and protected core. So a good score for minutes does not prove that minutes are free of such causes. The review that led to this model did test that: with a true effect of +18%, the equation returned about +31%.
