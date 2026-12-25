# The spatial height model

**Task 7e of the height model, 25 December 2026.** On branch `claude/height-drivers`. It stands beside the [height model](height_model.md), which stays as it is. It changes neither the masterplan tool, nor the live model, v2.1.1, nor the map.

*Sections 1 to 11 were written and committed before anything was fitted to real heights.*

**How the sources were read.** F = full text, or the passage named here. A = abstract or search result only.

## 1. The question

A masterplan transforms its area. It may go beyond today's local heights and planning rules. So the question is not what stands next door, but **how tall a site of about 70 ha could be under its new spatial conditions**.

[Copying the neighbours](baseline.md) is the best rule for places that stay as they are, but it cannot answer this. This model splits the height of a place into two parts: what goes with its drivers, its neighbours' drivers and the main centres, and a **local component** that it shares with its neighbours for reasons the model does not know (planning rules, age, land prices). A project gets the first part and leaves the second behind.

**Nothing here is called a cause.** The data show where tall buildings stand, not what a new station would do. Spatial models only give "(conditional) correlations", and data from one point in time "hardly tells anything about the causal mechanisms" behind them ([Rüttenauer 2019](https://doi.org/10.1177/0049124119882467), F).

## 2. The equation

A spatial Durbin error model, on places of about 70 ha:

> ln h = level of the city + β·X + θ·WX + δ·Σ exp(−distance to each main centre ÷ κ) + u, with u = λ·Wu + ε

| Part | What it is |
|---|---|
| **h** | Average floors (the main outcome) or tall floors (the floors that the tallest tenth of the floor area reaches) |
| **X** | The seven drivers of the height model, a closed list: minutes by car to the largest main centre, rail station by the stations it reaches, tram stop, street junctions, water, park, slope. Average over the place, by usable land |
| **WX** | The same seven drivers of the neighbours: the average of the up to six places of the same city that share a border. **Their drivers, never their heights** |
| **Main centres** | The 41 published [prime locations](published_centres.md) in 18 cities, and the present centre in the six cities without one (Cairo, Dhaka, The Hague, Nairobi, Prague, Rome). Straight-line distance from the middle of the place. One δ and one κ for all centres and cities; κ is estimated, between 0.2 and 20 km. If it ends at a limit, we say that the data do not tell how far a centre reaches |
| **u** | The local component |
| **ε** | What is left. It has two spreads: one for places that hold a main centre, one for all others |

**Why this form.** Drivers of the neighbours keep a spillover local, and the error takes up what neighbours share for unknown reasons. In made-up data, models with neighbours' drivers (SLX, SDM, SDEM) are the most robust when the true form is not known ([Rüttenauer 2019](https://doi.org/10.1177/0049124119882467), F). Its author also finds that the simplest of them, without a spatial error, often gives better spillovers. So that one is a check here. Letting every centre count, with an effect that fades with distance, follows studies of cities with several centres ([Griffith and Wong 2007](https://scispace.com/papers/modeling-population-density-across-major-us-cities-a-32vuv96pn1), A; [Craig, Kohlhase and Perdue 2016](https://scispace.com/papers/empirical-polycentricity-the-complex-relationship-between-49snj2qyes), A).

**The places** are those of the baseline: 23,191 in 24 cities, each with at least 5 of 7 hexagons built. 93 of them have no neighbour. They say nothing about λ, so they are left out of the fit, but they are predicted.

## 3. Estimation and ranges

- **Maximum likelihood** with the exact determinant from the eigenvalues of W (method "eigen" of the [R package spatialreg](https://cran.r-project.org/web/packages/spatialreg/spatialreg.pdf), F).
- **Every city group counts the same.** The four Dutch cities are one group, which leaves 21.
- **95% ranges** come from leaving out one city group at a time (CV3, t with 20 degrees of freedom; 7 for the eight cities on their own), as in the height model.
- **A second estimate** as a check: maximum likelihood can be wrong if the spread of ε differs between places in ways the model does not know ([Kelejian and Prucha 2010](https://www.ifo.de/DocDL/cesifo1_wp2448.pdf), F, section 4). Their method of moments does not have this problem.

For every driver we give three figures: its own effect, that of the neighbours, and both together, each for the same change as in [height_coefficients.csv](../pipeline/height_coefficients.csv). We also count the city groups that point the same way on their own. For tall floors, the effects in the eight cities with mostly recorded floors are the main figures, as decided on 23 December. **The labels passes, borderline and fails are not given again.** This task decides nothing about drivers.

**With λ close to 1 the ranges must be read with care:** if neighbours are extremely alike, regressions can find links that are not there ([Müller and Watson, Spatial Unit Roots and Spurious Regression](https://scispace.com/papers/spatial-unit-roots-and-spurious-regression-3ppnav3s67kn), A). This is one more reason for test 5.

## 4. Two predictions from the same equation

| | Today | After a project |
|---|---|---|
| Drivers and centres | As they are | New drivers for the site and its neighbours, and a new centre if one is entered |
| Local component u | Predicted from what the equation leaves unexplained in all other places of the city (best linear prediction) | **Zero.** Also shown with half of today's u |

For today, this is the prediction that kriging uses, applied to a spatial model ([Goulard, Laurent and Thomas-Agnan 2017](https://scispace.com/papers/about-predictions-in-spatial-autoregressive-models-optimal-n94ug1izdc), A). For a place without data, setting the local component to zero is what the standard software does: "In the error model and Durbin error model, the signal is set to zero" ([spatialreg](https://cran.r-project.org/web/packages/spatialreg/spatialreg.pdf), F, `predict`). **Zero does not mean the highest possible.** It means: like the average place of the city with these conditions.

**Each prediction gives three figures.** The middle: half of such places are taller. The top tenth: one in ten is taller. The lowest tenth stands beside them. The two ends come from the leftovers in the *other* city groups, measured in units of their spread, by fits that have seen neither those groups nor the city in question. A place with a main centre has a wider spread.

**The level of the city** is the average leftover of its places. It always comes from the city itself, also when the city is left out of the fit: like the height model, this one explains differences within a city, not between cities. For test 1 we use the level of the baseline instead (expected and observed totals are equal), so that both are compared on the same terms.

**In the surroundings,** the drivers and the distance to the new centre change, and today's u stays.

There is no search for similar places, and no example is named.

## 5. The six tests

**The city that is tested is always left out.** Only test 5 uses all cities, because it judges an effect and not a prediction. Average floors decides. Tall floors are shown beside it with the same limits, except in test 1, where none was set.

| Test | Question | Passes if |
|---|---|---|
| **1. Today** | Is the prediction as good as copying the surroundings? | Typical error at most 11.5% on all sites and 13.9% in the eight cities with mostly recorded floors (copying: 11.0% and 13.4%) |
| **2. What is left over** | Do neighbours still share something in ε? | Moran's I of ε between −0.05 and 0.05 on average over the city groups |
| **3. Real centres** | The 46 places that hold a main centre, predicted as if new: do the middle and the top tenth hold? | 40 to 60% below the middle and 85 to 95% below the top tenth. Where the 95% range of chance is wider, that range counts |
| **4. New neighbourhoods, and stations** | The same for 1,126 new neighbourhoods, and for 122 places with a well-connected station in low surroundings | The same. Both must hold |
| **5. Made-up centres** | Could any place at this distance from the largest centre look like a centre? | At most 10 of 200 sets of made-up centres have an effect as large as the real one |
| **6. Finished projects** | 34 projects in 23 cities, predicted as if new | At least two thirds lie between the lowest and the top tenth, and the middle misses by less than copying the surroundings outside the project |

**Test 3** takes all 46 places together. Tokyo's centre does not stand in a place with five built hexagons.

**Test 4.** *New neighbourhoods* are those of the [validation](height_validation.md): mostly unbuilt in 2000. Their share is the average of the 11 city groups with at least 20 of them. *A well-connected station* reaches more other stations within 30 minutes than the median place with a station in its city. *Low surroundings* are among the lowest third of the city, in average floors from 0.6 to 1.4 km. These 122 places lie in 11 city groups, 56 of them in Seoul. Only one group has 20, so they are taken together.

**Test 5.** Only second and further centres can be moved: 23 centres in 13 cities. The largest centre of a city defines the distance. Each one moves to a random other place of its city, as far from the largest centre as the real one (within 10%, or half a kilometre) and as far from the middle of its place. Then everything is estimated again, κ and λ included. The effect compared is how much taller the equation makes the place in which such a centre stands. Beside it, without a verdict: the same with an effect of their own for the further centres. The idea of replacing the real pattern by a made-up one comes from [Conley and Kelly 2024](https://scispace.com/papers/the-standard-errors-of-persistence-2t57lbud63bn) (A).

**The 95% range of chance** in tests 3 and 4 is what 1,000 sets of heights drawn from the fitted model give at the same places. It allows for neighbours being alike.

**What a failure means**

| If this fails | We will say |
|---|---|
| Test 1 | For places that stay as they are, copying remains the better rule |
| Test 2 | Neighbours share something that this form does not capture, so the ranges cannot be trusted |
| Test 3 | The model cannot say how tall a new centre could be |
| Test 4, new neighbourhoods | The prediction for new places is off, in this direction and by this much |
| Test 4, stations | Nothing by itself, because a right model fails too (section 6). The three figures beside it tell |
| Test 5 | A new centre gets no credit: its effect cannot be told from chance |
| Test 6 | The range must not be used for a masterplan |

**Nothing is adjusted to make a test pass.** Only the user decides whether the model goes into the tool.

## 6. Known in advance: the station test cannot be passed

**Even a perfect model would fail the second half of test 4.** Places with low surroundings share a low local component with them. Choosing them by their low surroundings means choosing places that lie below the middle. With made-up heights that follow the equation exactly, about 97% of the places chosen in this way lie below the middle, against a limit of 60%.

We run the test as it was asked and report it. Beside it stand three things that a right model can meet:

1. **The same 122 places with today's u.** It already knows how low the neighbours are, so a right model gives 50% and 90%.
2. **Well-connected stations where the surroundings are *expected* to be low:** the lowest third by what the model expects of the six neighbours. No height plays a part in this choice, so a right model gives 50% and 90%. There are few such places, so the range of chance is wide.
3. **How far the 122 places lie from the middle,** next to what a right model would give for places chosen in the same way.

The first two have the limits of test 4, the third its 95% range of chance. **If all three hold, we say that the model is right about these stations and that the test as asked is too strict. If one does not, we say which one, and by how much.**

## 7. The finished projects

[finished_projects.geojson](../pipeline/checks/finished_projects.geojson) holds all 34 with outline, dates, sources and, for 13 of them, what disappointed. **No height was measured or looked at when the list was made.**

- **Chosen by type:** at least 10 ha (14 to 427 ha), planned as a whole, mostly built since 1990, at most two per city: 14 for homes, 13 mixed, 7 for offices. Utrecht has none.
- **Outlines** are official or mapped ones from Overture where they exist, else drawn by hand from streets and water on a map without heights.
- **Dates and descriptions** come from web searches. We read extracts, not every page in full.
- **The choice is not blind.** Some projects are famous for their towers, and everybody has a rough idea of them. They were listed for being well-known projects, and none was dropped for its height. Six of them hold a site that stood in our list of the [largest misses](baseline_misses.csv) of the height model: Muang Thong Thani, Bashundhara, Başakşehir, Canary Wharf, Filinvest City and the King Abdullah Financial District. So we had seen how far these lie from that model. We also give the result without them.

**How a project is measured.** *Observed:* floor area ÷ footprint of the buildings whose middle lies inside. *Drivers:* average of the hexagons of about 10 ha inside, by usable land. *Neighbours and copied surroundings:* the 900 m around the outline, as far as the surroundings of the baseline reach. *Spread:* that of the average of the places the project stands in. For projects well below 70 ha this is too narrow.

**The fit** leaves out all projects and every place within 2 km of one (932 places), and the city group of the project.

**Today's drivers and centres are used,** as if a masterplanner had entered them. Where a main centre stands in a project or within 500 m, we say so and also show the result without it.

## 8. Checks

One change at a time, on the same places. None of them replaces the model, whatever comes out.

| Check | What changes |
|---|---|
| Without the spatial error | u is plain noise (SLX) |
| With the heights of the neighbours | ρ·W ln h in the place of the spatial error (SDM). An effect then travels through the whole city |
| Other neighbours | Places up to two hexagons away; places up to three away, the closer the more |
| Size of a centre | Each centre counts by its share of the jobs in the city's centres, the largest as 1 |
| Local centres | Distance to a smaller centre as in [task 5d](smaller_centres.md), beside the seven drivers |
| Method of moments | λ and the coefficients estimated another way (section 3) |

One form **beats** another by the rule of the [baseline](baseline.md): its typical error is at least 1 point lower on average, and lower in at least three quarters of the city groups. For the local centres we also say whether the 95% range includes zero. **The list of drivers stays closed.**

## 9. The example

One site before and after a new station and a new centre. It is chosen by a rule, so that nobody picks a flattering one:

1. **The city** with the 12th lowest error of the 24 for today's prediction, or the next one if it has no such site.
2. **The site** has no open station within 2 km, has all six neighbours, and lies as far from the largest centre as the median of such sites.
3. **The station** stands in the middle of the site and reaches as many others as the median open station of the city.
4. **The centre** stands in the middle of the site.

The page shows the site as it is, with the station, with the centre and with both; each with today's u, half of it and none; and the change in the surroundings by distance. **The station counts with the effect of this equation.** That is not the credit of the masterplan tool, which stays at 0 to +12% on average floors.

## 10. Tried on made-up heights

Before any real height was used, we drew 20 sets of heights from the equation, with effects we had chosen ourselves. Every city group got its own effects (they differ by about half of their size), its own λ and its own spread.

| Question | Answer |
|---|---|
| Does the estimate find the true effects? | Yes. The average of the 20 sets is within 1 point of the true effect for every driver and for a main centre |
| Do the 95% ranges hold them? | In 90 to 100% of the sets, depending on the driver; for a main centre in 95% |
| Is something left over? | No: Moran's I is 0.00 |
| How often does a right model pass test 3? | In 17 of 20 sets. In the others too many centres rise above the top tenth, because the effect of a centre differs from city to city |
| And test 4, new neighbourhoods? | In 19 of 20 |
| And test 4, stations in low surroundings? | **In none.** On average 97% lie below the middle and 100% below the top tenth. With today's u it is 51% and 90% |
| And test 5? | With 10 sets in which further centres matter as much as the largest one, it finds them in all 10. With 10 sets in which they do not matter at all, it is never fooled (39 made-up patterns for each set) |


## 11. What was known before, and where this differs from the request

**Known before.** All figures of the [baseline](baseline.md): on average floors, copying the surroundings misses by 11.0% (13.4% in the eight cities), the height model by 20.3% (23.9%). The height model's effects: +20% for a station, +24% for a tram stop, +13% for 20 instead of 30 minutes to the main centre. New neighbourhoods had 11% more floors than the height model expects (−3 to +27%). Smaller centres go with +5%. In the live model of floor area, being a centre goes with +24%. **Not looked at:** any fit of this equation, any prediction for the places of tests 3 to 5, and the height of any finished project beyond the six named in section 7.

**Where we had to settle something**

| Point | What we do |
|---|---|
| Minutes | To the *largest* main centre, as asked. The height model uses the nearest one |
| Heights of the neighbours | Until now never an input. Today's prediction uses them, through u, as asked. The prediction after a project does not |
| Made-up centres | Can only stand in for the 23 further centres, not for the 24 largest |
| Stations in low surroundings | The limit cannot be met (section 6), so a fair version stands beside it |
| Istanbul and São Paulo | The two hilliest cities by the median slope of their built places. On coverage they pointed the other way for slope. We say what they do here |
