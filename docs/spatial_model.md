# The spatial height model

**Task 7e of the height model, 25 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It stands beside the [height model](height_model.md), which stays as it is. It changes neither the masterplan tool, nor the live model, v2.1.1, nor the map.

*Sections 1 to 11 were written and committed before anything was fitted to real heights.* **Results: [sections 12 to 20](#12-the-answer-in-short), added afterwards.**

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

*Everything below was written after the results were seen. Sections 1 to 11 have not been changed.*

## 12. The answer in short

**By the rule of section 5, the range of this model must not be used for a masterplan.** The model describes places as they are just as well as copying the surroundings does. But new places are taller than it says, and finished projects are about twice as tall.

| Test | Average floors (this decides) | | Tall floors (beside it) | |
|---|---|---|---|---|
| **1. Today** | **Passes** | Typical error 10.9% (limit 11.5). In the eight cities 13.7% (limit 13.9) | No limit was set | 27.0% and 24.2% |
| **2. What is left over** | **Passes** | Moran's I 0.00 on average | **Passes** | −0.02 |
| **3. Real centres** | **Passes, at the very edge** | 41% below the middle, 80% below the top tenth. With one more centre above the top tenth, it would fail | **Fails** | 39% and 78% |
| **4. New neighbourhoods** | **Fails** | 36% below the middle (limits 40 to 60), 82% below the top tenth (85 to 95) | **Passes** | 44% and 87% |
| **4. Stations in low surroundings** | **Fails**, as known in advance | 87% and 96%. Two of the three fair figures do not hold either | **Fails**, as known in advance | 84% and 98%. All three fair figures hold |
| **5. Made-up centres** | **Passes** | 0 of 200 made-up sets have an effect as large as the real one | **Passes** | 0 of 200 |
| **6. Finished projects** | **Fails clearly** | 8 of 34 lie inside the range, 23 were needed. The middle misses by 50%, copying by 42% | **Fails** | 13 of 34. The middle misses by 52%, copying by 28% |

**Places that are new or special are taller than the model says.** Real centres stand 19% above its middle, new neighbourhoods 14%, finished projects at 2.1 times its middle on average. All 34 projects are taller than the middle, and 26 are taller than the top tenth. Only the stations in low surroundings lie the other way, and they were chosen for their low surroundings (section 6).

## 13. The coefficients

**Average floors, all 24 cities** (23,098 places, 21 city groups). In brackets the 95% range. After it, how many of the city groups that have the driver point the same way on their own.

![The effects of the drivers and of a main centre, with their 95% ranges](images/spatial_effects.png)

| Change | In the place itself | In its neighbours | **Both together** |
|---|---|---|---|
| 20 minutes to the largest main centre instead of 30 | +34% (+25 to +45), 21/21 | −17% (−24 to −9), 19/21 | **+12%** (+7 to +17), 17/21 |
| Rail station at 400 m that reaches 40 others | +20% (+12 to +30), 19/21 | +8% (−3 to +19), 10/21 | **+30%** (+20 to +40), 19/21 |
| Tram stop at 400 m | +28% (−2 to +68), 13/17 | −16% (−46 to +31), 8/17 | **+8%** (−13 to +33), 11/17 |
| 50% more street junctions | −1% (−3 to 0), 15/21 | 0% (−2 to +1), 11/21 | **−2%** (−4 to 0), 13/21 |
| Water at 400 m instead of 2 km | +1% (−5 to +7), 14/21 | +4% (−1 to +9), 12/21 | **+5%** (−1 to +10), 13/21 |
| Park at 400 m instead of 2 km | +3% (−1 to +7), 14/21 | +6% (−2 to +14), 11/21 | **+9%** (+1 to +18), 12/21 |
| Slope of 10% instead of 2% | +1% (−4 to +8), 11/21 | −2% (−8 to +4), 11/21 | **−1%** (−9 to +8), 10/21 |

**How to read it.** *Both together* is the figure to use: the change happens in the place and all around it. The two parts can hardly be told apart, because a place and its neighbours are so alike (for minutes, the correlation inside a city is 0.996). So the −17% of the neighbours does not mean that a centre near the neighbours lowers buildings. With λ at 0.70, neighbours are alike but far from identical, so the warning at the end of section 3 weighs less.

| Distance to a main centre | Average floors, all cities | Tall floors, eight cities | Tall floors, all cities |
|---|---|---|---|
| 0 km | **+66%** (+8 to +155), 15/21 | **+31%** (−29 to +143), 8/8 | +31% (−15 to +103), 14/21 |
| 1 km | **+19%** (+7 to +34), 15/21 | **+28%** (−30 to +133), 8/8 | +23% (−2 to +54), 14/21 |
| 2 km | **+6%** (−1 to +15), 15/21 | **+25%** (−30 to +124), 8/8 | +17% (+1 to +35), 14/21 |
| 5 km | **0%** (−1 to +1), 15/21 | **+19%** (−30 to +101), 8/8 | +7% (−6 to +22), 14/21 |
| 10 km | **0%** (0 to 0), 15/21 | **+12%** (−27 to +72), 8/8 | +2% (−5 to +9), 14/21 |

These figures come on top of the minutes. On average floors a centre reaches about 2 km. In the eight cities alone, the data hardly tell how far it reaches: κ lies anywhere between 1 and 24 km for average floors, and between 2 and 67 km for tall floors.

| Other parameters | Average floors, all cities | Tall floors, eight cities | Tall floors, all cities |
|---|---|---|---|
| λ: how alike neighbours are beyond their drivers | 0.70 (0.65 to 0.75) | 0.59 (0.48 to 0.68) | 0.61 (0.56 to 0.66) |
| κ: km over which the effect of a centre falls to 37% | 1.0 (0.4 to 2.1) | 11.3 (1.9 to 66.5) | 3.6 (0.6 to 20.9) |
| Spread of ε in places with a main centre, over that of others | 2.1 (1.5 to 2.8) | 1.2 (0.7 to 2.3) | 1.3 (1.0 to 1.7) |

**Tall floors.** The eight cities with mostly recorded floors give the main figures. Beside them, the eight cities for average floors.

| Change | Tall floors, eight cities: the place itself | **Tall floors, eight cities: both together** | Tall floors, all cities: both together | Average floors, eight cities: both together |
|---|---|---|---|---|
| 20 minutes to the largest main centre instead of 30 | +41% (+4 to +91), 7/8 | **+9%** (−5 to +24), 5/8 | +23% (+12 to +35), 18/21 | +4% (−8 to +17), 5/8 |
| Rail station at 400 m that reaches 40 others | +33% (+6 to +66), 8/8 | **+48%** (+17 to +87), 8/8 | +60% (+39 to +84), 19/21 | +36% (+20 to +55), 7/8 |
| Tram stop at 400 m | +14% (−14 to +52), 4/7 | **−10%** (−35 to +26), 2/7 | −9% (−33 to +26), 3/17 | +3% (−19 to +32), 5/7 |
| 50% more street junctions | +1% (−3 to +5), 5/8 | **+2%** (−3 to +6), 5/8 | −2% (−5 to +1), 11/21 | −2% (−5 to +1), 5/8 |
| Water at 400 m instead of 2 km | +6% (−7 to +20), 6/8 | **+12%** (−4 to +31), 7/8 | +7% (−2 to +17), 15/21 | +8% (+1 to +16), 7/8 |
| Park at 400 m instead of 2 km | +3% (−11 to +19), 4/8 | **+17%** (−2 to +40), 6/8 | +12% (+4 to +20), 13/21 | +18% (−1 to +40), 6/8 |
| Slope of 10% instead of 2% | −6% (−16 to +4), 5/8 | **−3%** (−18 to +14), 4/8 | +3% (−10 to +19), 13/21 | −7% (−18 to +4), 4/8 |

- **Rail stations are the clearest link:** +30% on average floors, +48% on tall floors in the eight cities, and almost every city group agrees.
- **Minutes to the largest centre** go with +12% in all cities, but in the eight cities the range includes zero.
- **Parks** go with +9%, but only 12 of the 21 city groups agree.
- **Tram stops, junctions and water:** nearly all ranges include zero, so they show no clear direction.
- **Slope:** −1% (−9 to +8) on average floors, so there is no direction to speak of. Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, pointed the other way on coverage. Here both have slightly lower buildings on slopes (−5% and −4%). On tall floors they do point the other way: −17% and −11%, against +3% in all cities.

**None of this says what a new station or centre would do.** Stations and offices are also put where buildings are already tall. The credit for a new station in the masterplan tool stays at 0 to +12% on average floors.

## 14. The first five tests

**1. Today.** As good as copying the surroundings, not better: 10.9% against 11.0%, and lower in 11 of the 21 city groups. In the eight cities it is 13.7% against 13.4%. Without what it takes from the neighbours' heights (u = 0), the error nearly doubles, to 20.3% (24.2%). That is about the error of the height model (20.3% and 23.9%).

**2. What is left over.** Nothing on average. In single cities there is something: Moran's I lies outside ±0.05 in 13 of the 24, from −0.21 in Prague, −0.15 in Seoul and −0.14 in Rome to +0.11 in Cairo and Riyadh. One λ for all cities is too much for the first three and too little for the last two.

**3. Real centres.** 19 of 46 lie below the middle and 37 below the top tenth. Chance allows 16 to 30 and 37 to 45, so the test passes with nothing to spare. Real centres are 19% taller than the middle, and by chance it would be at most 16%. With today's u, 50% and 89% lie below, and the gap is gone. So a new centre is probably predicted somewhat too low. On tall floors the test fails (39% and 78%): there, the model cannot say how tall a new centre could be.

**4. New neighbourhoods.** They are 14% taller than the middle (by chance −4 to +4%). Half of today's u leaves 9%, all of it 4%. On tall floors they pass, although they are 15% taller there too (by chance −7 to +7%).

**4. Stations in low surroundings.** The three fair figures of section 6, for average floors:

| Figure | Right model | Found | |
|---|---|---|---|
| The same 122 places with today's u | 40 to 60% below the middle, 85 to 95% below the top tenth | 51% and 82% | Does not hold: 3 points too few lie below the top tenth |
| Surroundings expected to be low (only 8 places) | 12.5 to 87.5% and 62.5 to 100% | 0% and 62.5% | Does not hold: all eight are taller than the middle, by 28% on average |
| Distance of the 122 places from the middle | 0.69 to 0.78 times the middle | 0.70 | Holds |

**5. Made-up centres.** In the equation, places with a real further centre stand 45% taller. With made-up centres at the same distance from the largest one it is 14% in the middle of the 200 sets, and 21% or more in one set of twenty. With an effect of their own, it is 68% for the real ones and 0% for the made-up ones. **So the pattern is not chance.** It still does not show that a new centre would make a place taller. The published centres were [found where offices are](published_centres.md), and offices cluster in tall buildings.

<details><summary><strong>Typical error of every city, average floors, %</strong></summary>

| City | Places | Today | Copying the surroundings | As if new (u = 0) |
|---|---|---|---|---|
| Bangkok | 1,789 | 5.6 | 6.3 | 10.4 |
| Riyadh | 1,207 | 6.3 | 6.1 | 13.7 |
| Manila | 1,133 | 6.6 | 7.1 | 12.1 |
| London | 1,924 | 7.2 | 7.5 | 13.0 |
| Dhaka | 715 | 7.6 | 8.1 | 16.4 |
| São Paulo | 1,800 | 7.8 | 8.4 | 14.8 |
| Santiago | 993 | 8.0 | 7.9 | 16.0 |
| New York | 1,560 | 9.3 | 10.3 | 30.6 |
| Utrecht | 132 | 9.6 | 11.4 | 14.7 |
| Sydney | 1,181 | 9.7 | 10.7 | 17.4 |
| Nairobi | 508 | 9.9 | 9.4 | 23.1 |
| Cairo | 886 | 10.0 | 9.4 | 22.2 |
| Houston | 1,242 | 10.4 | 9.9 | 22.9 |
| Tokyo | 2,061 | 10.6 | 11.6 | 16.8 |
| Amsterdam | 301 | 11.1 | 11.0 | 17.2 |
| Rotterdam | 364 | 11.3 | 11.9 | 14.4 |
| Dubai | 853 | 11.4 | 10.7 | 28.8 |
| Istanbul | 675 | 12.4 | 12.0 | 21.9 |
| Kuala Lumpur | 1,259 | 13.4 | 14.1 | 18.4 |
| Rome | 391 | 14.1 | 11.5 | 22.1 |
| The Hague | 340 | 14.3 | 15.3 | 26.5 |
| Prague | 248 | 15.5 | 16.8 | 22.2 |
| Singapore | 381 | 18.6 | 17.5 | 29.9 |
| Seoul | 1,248 | 23.5 | 22.6 | 35.4 |

</details>

## 15. The finished projects

![Observed average floors of the 34 projects against the range the model gives](images/spatial_projects.png)

**Average floors.** 8 of 34 lie inside the range, 26 above it, none below it. The middle misses by 50%, copying the 900 m around the project by 42%, and the model is closer in only 10 of 34. Half of today's u gives 48%, all of it 47%.

| Is it because ... | Answer |
|---|---|
| we already knew six of them? | No. Without them, 8 of 28 lie inside. The middle misses by 46%, copying by 40% |
| some disappointed? | No. 3 of 13 disappointing ones lie inside, and 5 of the 21 others |
| the heights are estimated? | No. Of the 26 with at least half of the floor area recorded, 5 lie inside |
| many are smaller than 70 ha? | Only partly. Of the 18 with 70 ha or more, 5 lie inside, and the typical one stands at 1.8 times the middle |

*From the lowest tenth to the top tenth, with the middle in bold. † holds a main centre or lies within 500 m of one. \* disappointed, for the reason given in [the list](../pipeline/checks/finished_projects.geojson).*

| Project | City | ha | **Observed** | Average floors expected | Inside? | Observed ÷ middle | 900 m around | Tall floors observed | Tall floors expected | Inside? |
|---|---|---|---|---|---|---|---|---|---|---|
| Riverside South | New York | 24 | **22.9** | 2.7 – **3.8** – 5.6 | above | 6.1 | 11.4 | 46.0 | 5.7 – **10.5** – 22.7 | above |
| Canary Wharf * | London | 36 | **17.1** | 2.6 – **3.5** – 5.1 | above | 4.8 | 6.8 | 45.0 | 4.8 – **8.6** – 17.3 | above |
| Rockwell Center | Manila | 20 | **15.7** | 2.6 – **3.5** – 5.0 | above | 4.5 | 4.0 | 55.0 | 5.0 – **8.7** – 17.0 | above |
| Shiodome Sio-Site | Tokyo | 28 | **22.1** | 4.7 – **5.9** – 7.9 | above | 3.7 | 9.7 | 48.0 | 13.2 – **20.5** – 35.3 | above |
| Jardim das Perdizes | São Paulo | 25 | **9.8** | 2.2 – **2.8** – 3.7 | above | 3.5 | 3.3 | 20.0 | 5.6 – **8.7** – 15.0 | above |
| Dubai Marina † | Dubai | 305 | **17.4** | 4.0 – **5.1** – 6.7 | above | 3.4 | 10.5 | 83.0 | 5.6 – **8.2** – 13.2 | above |
| King Abdullah Financial District * | Riyadh | 110 | **12.0** | 2.9 – **3.7** – 5.0 | above | 3.2 | 3.3 | 69.0 | 3.9 – **6.3** – 11.2 | above |
| Başakşehir, first stage | Istanbul | 23 | **12.6** | 3.3 – **4.3** – 5.8 | above | 3.0 | 5.9 | 15.0 | 4.5 – **7.2** – 13.0 | above |
| Maslak 1453 | Istanbul | 22 | **11.9** | 3.2 – **4.4** – 6.2 | above | 2.7 | 6.0 | 18.2 | 5.0 – **8.6** – 16.9 | above |
| Rhodes West | Sydney | 45 | **5.6** | 1.4 – **2.1** – 3.4 | above | 2.6 | 3.7 | 25.0 | 2.1 – **4.3** – 10.4 | above |
| Filinvest City * | Manila | 233 | **5.4** | 1.8 – **2.2** – 2.8 | above | 2.5 | 2.1 | 25.0 | 2.5 – **3.7** – 5.9 | above |
| Ciudad Empresarial * | Santiago | 69 | **5.1** | 1.7 – **2.3** – 3.3 | above | 2.2 | 2.2 | 15.6 | 2.8 – **5.0** – 9.9 | above |
| East Village | London | 30 | **6.8** | 2.3 – **3.1** – 4.3 | above | 2.2 | 4.5 | 29.0 | 3.8 – **6.4** – 12.2 | above |
| Nyayo Embakasi * | Nairobi | 78 | **3.5** | 1.3 – **1.7** – 2.3 | above | 2.1 | 1.7 | 4.5 | 2.3 – **3.6** – 6.4 | yes |
| BB Centrum (Brumlovka) | Prague | 14 | **6.7** | 2.4 – **3.2** – 4.4 | above | 2.1 | 3.8 | 17.0 | 5.2 – **8.6** – 16.3 | above |
| Bashundhara, blocks A to G | Dhaka | 180 | **5.2** | 2.0 – **2.5** – 3.3 | above | 2.1 | 3.3 | 6.9 | 2.5 – **3.8** – 6.3 | above |
| CityCentre † | Houston | 15 | **4.9** | 1.4 – **2.4** – 4.3 | above | 2.1 | 2.3 | 12.8 | 2.1 – **3.9** – 8.5 | above |
| International City * | Dubai | 386 | **5.9** | 2.5 – **3.1** – 4.0 | above | 1.9 | 3.4 | 11.0 | 3.3 – **4.8** – 7.6 | above |
| Daiba (Odaiba) * | Tokyo | 208 | **9.9** | 3.8 – **5.3** – 7.9 | above | 1.9 | 7.5 | 31.1 | 9.7 – **17.4** – 36.0 | yes |
| Desa ParkCity | Kuala Lumpur | 194 | **5.9** | 2.6 – **3.2** – 4.1 | above | 1.9 | 3.7 | 53.0 | 5.9 – **8.6** – 13.6 | above |
| Sengkang Town Centre | Singapore | 146 | **10.0** | 4.5 – **5.6** – 7.4 | above | 1.8 | 9.0 | 16.0 | 11.1 – **16.7** – 28.3 | yes |
| Porta di Roma * | Rome | 136 | **4.4** | 1.9 – **2.5** – 3.6 | above | 1.8 | 3.8 | 8.0 | 2.3 – **3.9** – 7.7 | above |
| Nuova Ponte di Nona * | Rome | 108 | **4.8** | 2.3 – **2.8** – 3.7 | above | 1.7 | 2.8 | 7.0 | 3.0 – **4.9** – 8.9 | yes |
| Arverne by the Sea * | New York | 44 | **3.8** | 1.5 – **2.4** – 4.1 | yes | 1.6 | 3.5 | 7.1 | 1.8 – **3.9** – 10.1 | yes |
| Muang Thong Thani * | Bangkok | 427 | **5.0** | 2.8 – **3.3** – 4.1 | above | 1.5 | 2.8 | 16.1 | 4.4 – **6.0** – 9.0 | above |
| Kop van Zuid-Entrepot | Rotterdam | 85 | **5.6** | 2.9 – **3.7** – 5.1 | above | 1.5 | 5.0 | 12.0 | 5.3 – **8.6** – 15.5 | yes |
| KL Sentral † | Kuala Lumpur | 32 | **12.5** | 6.8 – **8.9** – 12.4 | above | 1.4 | 5.9 | 61.2 | 26.7 – **41.3** – 71.1 | yes |
| Borneo-Sporenburg | Amsterdam | 63 | **4.2** | 2.2 – **3.0** – 4.5 | yes | 1.4 | 5.3 | 10.7 | 3.0 – **5.6** – 11.9 | yes |
| Cairo Festival City | Cairo | 259 | **3.3** | 2.0 – **2.6** – 3.4 | yes | 1.3 | 3.1 | 6.6 | 2.8 – **4.3** – 7.6 | yes |
| Eunpyeong New Town * | Seoul | 268 | **8.9** | 5.5 – **6.9** – 8.9 | yes | 1.3 | 5.4 | 19.0 | 11.8 – **17.4** – 28.0 | yes |
| Wateringse Veld | The Hague | 328 | **2.6** | 1.8 – **2.1** – 2.6 | yes | 1.2 | 2.5 | 6.0 | 2.8 – **3.8** – 5.7 | above |
| Digital Media City * | Seoul | 70 | **9.5** | 6.2 – **8.0** – 10.9 | yes | 1.2 | 8.4 | 22.0 | 15.1 – **24.0** – 42.9 | yes |
| Changi Business Park | Singapore | 65 | **5.8** | 3.7 – **4.9** – 6.9 | yes | 1.2 | 4.0 | 9.0 | 7.7 – **13.2** – 26.4 | yes |
| Newington | Sydney | 91 | **1.9** | 1.3 – **1.7** – 2.3 | yes | 1.1 | 3.0 | 2.8 | 1.7 – **2.8** – 5.1 | yes |

**Without their main centre,** the middle for average floors would be 4.4 instead of 5.1 for Dubai Marina, 6.7 instead of 8.9 for KL Sentral, and 1.8 instead of 2.4 for CityCentre. All three stand above the range either way.

## 16. One site before and after

**This shows how the equation works. After test 6, the figures must not be used to plan anything.**

The rule of section 9 gives Cairo (typical error 10.0% today) and a place 13.4 km from its largest centre, at [30.0676, 31.3722](https://www.openstreetmap.org/?mlat=30.0676&mlon=31.3722#map=14/30.0676/31.3722). The nearest open station is 3.5 km away. The new station reaches 40 others. Today the place has 3.5 floors on average, and 5.2 tall floors.

![The site as it is, with a station, with a centre and with both](images/spatial_example.png)

**Average floors:** lowest tenth – **middle** – top tenth.

| | A new place (u = 0) | Half of today's u | All of today's u |
|---|---|---|---|
| As it is | 1.8 – **2.5** – 3.5 | 2.1 – **2.6** – 3.4 | 2.2 – **2.7** – 3.5 |
| With a new station | 2.3 – **3.0** – 4.3 | 2.5 – **3.2** – 4.2 | 2.7 – **3.4** – 4.2 |
| With a new centre | 2.3 – **4.1** – 8.1 | 2.8 – **4.3** – 7.4 | 2.7 – **4.6** – 7.9 |
| With both | 2.9 – **5.0** – 9.9 | 3.4 – **5.3** – 9.1 | 3.3 – **5.6** – 9.7 |

**Tall floors**, in the same way.

| | A new place (u = 0) | Half of today's u | All of today's u |
|---|---|---|---|
| As it is | 2.4 – **4.2** – 8.5 | 2.8 – **4.5** – 8.1 | 3.1 – **4.9** – 8.2 |
| With a new station | 3.5 – **6.1** – 12.5 | 4.2 – **6.7** – 11.9 | 4.6 – **7.3** – 12.2 |
| With a new centre | 2.7 – **5.4** – 13.2 | 3.3 – **5.9** – 12.3 | 3.5 – **6.5** – 12.9 |
| With both | 4.0 – **8.0** – 19.6 | 4.8 – **8.8** – 18.2 | 5.2 – **9.5** – 19.0 |

**Change in the middle, by distance from the middle of the site:**

| | Average floors: station | centre | both | Tall floors: station | centre | both |
|---|---|---|---|---|---|---|
| The site | +22% | +66% | +103% | +48% | +31% | +93% |
| Next to it | +10% | +19% | +31% | +20% | +22% | +47% |
| 1.2 to 2 km | +3% | +8% | +11% | +5% | +17% | +24% |
| 2 to 3 km | +1% | +3% | +5% | +2% | +14% | +16% |
| 3 to 5 km | 0% | +1% | +1% | 0% | +9% | +9% |

With a new centre the range becomes much wider (2.3 to 8.1 floors), because real centres differ a lot from each other. The station counts here with the effect of this equation, +22%. The masterplan tool gives 0 to +12%.

## 17. The checks

**None of them changes the picture.** For average floors:

| Change | Typical error today, % | As if new, % | Station, both together | Main centres where they stand | Verdict |
|---|---|---|---|---|---|
| **The model** | **10.9** | **20.3** | **+30%** | **+48%** | |
| Without the spatial error (SLX) | 20.4 | 20.4 | +32% | +43% | Worse for today, no difference for a new place |
| With the heights of the neighbours (SDM) | 10.9 | 20.4 | +34% | +47% | No difference |
| Neighbours up to two hexagons away | 12.4 | 20.3 | +28% | +46% | Worse for today, no difference for a new place |
| Up to three away, the closer the more | 12.4 | 20.3 | +33% | +41% | The same |
| Centres count by their size | 10.9 | 20.4 | +30% | +29% | No difference |
| With distance to a smaller centre | 10.9 | 19.8 | +25% | +54% | No clear difference |
| Method of moments | – | – | +30% | +50% | λ is 0.67 instead of 0.70 |

- **The spatial error earns its place for today only.** It nearly halves the error where buildings already stand. For a new place it adds nothing. It is reassuring that the effects stay the same without it: a clear difference would point to a wrong equation ([Pace and LeSage 2008](https://repository.lsu.edu/finance_pubs/97), A).
- **A smaller centre goes with taller buildings:** +7.9% (6.4 to 9.4) at 2 km instead of 4, and +12.4% (9.4 to 15.5) on tall floors. The ranges exclude zero. For a new place the error falls by 0.5 points, in 15 of 21 city groups, which is less than the rule of section 8 asks for. The list of drivers stays closed.
- **Tall floors** give the same verdicts.

## 18. Looked at afterwards

These figures are in no rule. They help to read the failure of test 6.

- **It is not one odd city.** The average over the 23 cities with a project is 2.0 times the middle (95% range 1.8 to 2.4). One project in ten stands below 1.2 times, one in ten above 3.7 times.
- **The projects are at the very top of what exists.** Half of them are taller than 98.6% of ordinary places with the same conditions.
- **It is not only their small outlines.** 41 of the model's own places lie at least half inside a project. They stand at 1.6 times the middle, and 49% are inside the range.
- **The height model behind the masterplan tool has the same gap:** 1.5 times what it expects on these 41 places. Copying the surroundings gives 1.2, copying the next blocks 1.1.

## 19. What this means

**The middle answers another question than ours.** It is the average place that exists today under such conditions, with buildings of all ages. It is not how tall a project there could be. The top tenth is no limit either: 26 of 34 projects have passed it.

**Why are finished projects so much taller?** Three explanations, which this test cannot separate:

1. **The city is old, the project is new.** In Nairobi's formal core, about a third of the buildings were torn down within 12 years, and replaced by ones that are three times higher on average ([Henderson, Regan and Venables 2021](https://scispace.com/papers/building-the-city-from-slums-to-a-modern-metropolis-4t2pwl2nwz), A). In Chicago, the same difference in land prices went with a much larger difference in height for the commercial towers of 2000 than for those of 1900: an elasticity of 48% against 18% ([Ahlfeldt and McMillen](https://eprints.lse.ac.uk/84873), F). But being new is not enough: ordinary new neighbourhoods are only 14% taller than the middle.
2. **The project was planned as a whole.** Someone assembled the land and often got rules of its own. In a suburb of Toronto, neighbourhoods planned on new-urbanist lines reached 76% more homes per hectare than ordinary ones next to them ([Gordon and Vipond 2005](https://scispace.com/papers/gross-density-and-new-urbanism-comparing-conventional-and-3n6m7ja1zj), A). Our worldwide data hold nothing of this kind.
3. **We listed well-known projects,** and tall ones are better known. Part of the gap may come from our choice.

**What holds:** in every form we tried, stations go with 25 to 34% more floors and main centres with 29 to 54%. **What does not:** the height that the equation gives for a new place.

**Multiplying the model by two is no way out.** The projects stand at 1.1 to 6.1 times the middle, and our list was not drawn by a rule.

**Done on 26 December 2026:** [a larger list of projects, drawn by a rule and not by fame](planned_projects.md). The factor of two came mostly from our own list: 101 projects drawn by the rule stand at 1.2 times the middle, not at 2.1 times. But the equation still cannot give the height of a single project, and the work on it ends there.

## 20. How it was checked, and how to repeat it

**A second program** with its own code (dense matrices, another starting point) finds the same optimum and the same coefficients for both outcomes. It also gives the same predictions for Prague, Seoul and Cairo, each without its own city group; the same shares in tests 3 and 4; and the same example. The heights of six projects were measured again from the building outlines, with the same result.

**Limits.** Data from one point in time. Today's stations, streets and centres, also for projects that brought their own. For projects well below 70 ha the range is too narrow. Dates and descriptions of the projects come from extracts of web pages. Prime locations were found where offices are.

```
cd pipeline
python3 model_spatial.py places                       the table of places (a minute)
python3 model_spatial.py fit                          the coefficients (a minute) -> spatial_coefficients.csv
python3 checks/spatial_model.py tests projects after  tests 1 to 4 and 6, and section 18 (four minutes)
python3 checks/spatial_model.py centres               test 5 (seven minutes)
python3 checks/spatial_model.py checks example        sections 16 and 17 (six minutes)
python3 checks/spatial_page.py                        the page and the pictures
```

All coefficients with their ranges, for both outcomes and for all and eight cities: [spatial_coefficients.csv](../pipeline/spatial_coefficients.csv).
