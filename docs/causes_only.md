# Could the model do without the surroundings and the amenities?

**22 December 2026. A test on the data of v1.7; the model has not changed.** All figures: empty sites of ~70 ha that the model has not seen, average over eighteen cities.

**How the sources were read.** P = paper read in full. A = abstract only. Points marked *(our reading)* are ours.

**The question.** The density of the surroundings and the amenities explain much of what the tool predicts, but they look more like results of density than causes. Would an ideal model leave them out, use access, centrality and other causes instead, and predict as well?

## Short answer

1. **In principle, yes. With the data that exist worldwide, not yet.** A model built on causes only gets about half-way: it is typically 27% off, against 35% when nothing is known about a site and 18.5% with the tool. It explains about a third of the differences between sites (R² 0.33–0.36), against 0.64.
2. **The two variables are not the same kind of thing.**
    - **Amenities on the site** are largely a result of density. They are already left out for masterplans: a plan only gets credit for having a centre.
    - **The density around the site** is there before the masterplan. The plan does not cause it. It stands in for causes nobody measures worldwide: planning rules, land prices, history.
3. **Without it, the levers would be exaggerated.** A new metro station would be credited with 31–75% more GFA, against 12% now. Before-and-after studies support about 10% at most ([evidence](lever_evidence_v12.md)).
4. **It would not serve transformative masterplans better.** In low-density surroundings, places with a station and a centre come out 12% too low without the centre rule, or 21% too high with it. The tool is 5% too low.
5. **Recommendation: keep both as they are.** To replace the surroundings, the missing causes are needed, above all planning rules. A [test in New York](zoning_new_york.md) confirms it: limits close most of the gap there, but they largely record density that was already there.

## 1. How far do causes alone get?

Causes were added group by group, 39 variables in all, with the same kind of regression as the tool. Everything is measured worldwide.

| What the model knows | Typical error / R², areas not seen | Cities not seen |
|---|---|---|
| Nothing but the city's average | 35.5% / −0.05 | 35.5% / −0.05 |
| Stations, stops, junctions, main roads | 28.9% / 0.26 | 29.1% / 0.25 |
| + access: jobs and people by car and rail, distance to the centre | 27.6% / 0.31 | 28.0% / 0.29 |
| + centrality in the street and rail networks | 27.5% / 0.32 | 28.1% / 0.31 |
| + geography: water, parks, slope, height | 27.4% / 0.33 | 27.8% / 0.31 |
| + the same conditions around the site (**all causes**) | **26.5% / 0.36** | **27.2% / 0.33** |
| All causes, in a flexible model (decision trees) | 23.9% / 0.46 | 27.2% / 0.34 |
| All causes + is it a centre? | 25.3% / 0.41 | 26.0% / 0.38 |
| All causes + amenities | 22.0% / 0.53 | 22.7% / 0.51 |
| Only the density of the surroundings | 19.7% / 0.59 | 19.7% / 0.59 |
| All causes + surroundings + is it a centre? | 18.4% / 0.65 | 18.5% / 0.64 |
| **The tool, masterplan** (surroundings, six causes, is it a centre?) | **18.5% / 0.64** | **18.5% / 0.64** |
| **The tool, city map** (surroundings, six causes, amenities) | **17.5% / 0.68** | **17.5% / 0.68** |

- **Stations, stops, streets and main roads do most of the work** among the causes. Access and centrality add a little; geography almost nothing.
- **The limit is the variables, not the method.** A flexible model does better in cities it knows, but not in a new city.
- **One number about the surroundings beats 39 numbers about causes.**
- **Once the surroundings are known, the other causes add nothing** (18.4% against 18.5%). That is why they are not in the tool.
- **How built-up the surroundings were in 1975** is a middle way: it is older than most of today's buildings, so today's density did not cause it. It helps a little (25.9% / 0.39).
- **Home prices do not close the gap either.** In the ten cities where they are open, they bring the error of the site variables from 27.2% to 26.2%, against 18.0% with the tool ([test](access_prices_heights.md)).

## 2. What is in the density of the surroundings?

The density of the surroundings was split into the part that the causes explain and the rest.

- **The causes explain 53% of it** with a regression, 66% with a flexible model. So a good part of what looks like "copying the neighbours" is access, stations and streets in another form.
- **The rest is worth at least as much for the site as the explained part.** 10% more of the unexplained part goes with 10% more GFA on the site; 10% more of the explained part goes with 7–8% more.

This is why the surroundings are hard to replace: the part that the measured causes miss is the part that matters most. It is most likely rules, land value, history and ownership *(our reading)*.

**The model can be turned around with the same result.** Let the causes predict first, and use the surroundings only for what the causes miss there. That version is closer to the idea of an ideal model, and it is just as accurate: 18.4% / 0.64 with the centre. But it needs 40 variables instead of eight, and its station effects are the exaggerated ones of section 3. So it is not worth the complexity.

## 3. What would happen to the levers and to masterplans?

**Extra GFA that goes with each change:**

| Change | Site variables only | All causes, no surroundings | All causes + surroundings | The tool, masterplan |
|---|---|---|---|---|
| Metro station at 400 m, none before | +75% | +31% | +12% | +12% |
| Train station at 400 m, none before | +38% | +21% | +9% | +9% |
| Tram stop at 400 m, none before | +17% | +17% | +15% | +12% |
| 8 stops instead of 4 | +19% | +11% | +11% | +11% |
| 50% more junctions than around | +2% | −2% | −2% | +4% |
| Main road at 100 m instead of 500 m | +4% | −2% | −2% | −4% |

Metro lines were built through places that were already dense. Without the surroundings, the regression gives the station credit for all of that.

**Sites that resemble masterplans** (total predicted ÷ total observed, and typical error):

| Sites | Number | Causes only | Causes + centre | The tool |
|---|---|---|---|---|
| All | 16,842 | 0.99 / 25% | 0.99 / 24% | 0.99 / 17% |
| Mostly built after 2000 | 585 | 0.95 / 31% | 0.95 / 30% | 0.96 / 19% |
| Built after 2000, with a station or a centre | 81 | 0.83 / 26% | 0.97 / 29% | 0.96 / 22% |
| Station and centre in low-density surroundings | 252 | 0.88 / 22% | 1.21 / 30% | 0.95 / 18% |
| Densest tenth of surroundings | 1,693 | 0.79 / 26% | 0.83 / 24% | 1.01 / 18% |

(Typical error here is over all sites together, so it differs slightly from the average over cities in section 1.)

- **The surroundings do not hold such places down in the tool:** new places with a station or a centre are predicted within 5% in total.
- **Without the surroundings, dense districts would be predicted about a fifth too low.** Those are the places the practice mostly works in.
- **A caution:** only 81 sites are both new and have a station or a centre.
- **An [earlier test](transformative_masterplans.md)** dropped the surroundings but kept the amenities. There, centres with a station in low-density surroundings came out 16% too high. Here both are dropped.

## 4. What research says

**On leaving variables out**
- A variable that is itself a result of the thing you want to measure should not be held constant: it [hides part of the effect](https://scispace.com/papers/how-conditioning-on-posttreatment-variables-can-ruin-your-20mas7kytz) (A). That is the case against the amenities on the site, and for the masterplan version without them.
- Dropping such a variable is [not automatically better either](https://scispace.com/papers/difference-in-differences-with-bad-controls-5ki2jjvmt4lk) (A): its value *before* the change can be the right control. The density of the surroundings is that kind of variable: it is there before the masterplan *(our reading)*.
- When an important cause is missing, the variables that remain [take over its effect](https://scispace.com/papers/omitted-variable-biases-of-ols-and-spatial-lag-models-3rwdfia9fz), more so when neighbouring places resemble each other (A). That is what happens to the metro in section 3.
- Using the wider surroundings to stand in for missing causes, separately from what happens close by, is a [published remedy](https://scispace.com/papers/reducing-omitted-variable-bias-in-spatial-interaction-models-7mhj37wwq4wk) (A).

**On whether density itself is a cause**
- Partly yes. Berlin's division and reunification show that people and firms gain from [others being close by](https://scispace.com/papers/the-economics-of-density-evidence-from-the-berlin-wall-3s5allgn9q), and that this fades within a short distance (A).
- Density also outlives its first cause. Places near former tram stops in Los Angeles are [still denser decades later](https://scispace.com/papers/vestiges-of-transit-urban-persistence-at-a-micro-sale-3kpa3bi1no), through zoning and the pull of what was already built (A).

**On how the best economic models deal with what they cannot explain**
- They do not explain it either. The [Bengaluru model](http://dx.doi.org/10.22617/WPS230480-2) has commuting, jobs, wages and floor-area limits for 198 wards, and still gives each ward its own unexplained levels, set so that the model reproduces the city as it is (P). The density of the surroundings does the same job here, with one number *(our reading)*.

**On the missing causes**
- **Rules:** floor-area limits hold buildings below what the market would build: at about [62% of it for housing in Chinese cities](https://scispace.com/papers/measuring-the-stringency-of-land-use-regulation-the-case-of-3lxpwd2fik), by an amount that differs between cities (P), and at about [61–70% in New York](https://scispace.com/papers/the-effect-of-far-floor-area-ratio-regulations-on-land-4y17bg6aa6) (P). But rules also [follow density](https://scispace.com/papers/quantifying-land-use-regulation-and-its-determinants-1x1zdyea) (A, Switzerland), so they are not a pure cause either.
- **Land price:** in Chicago, 10% dearer land went with buildings [about 4.5% taller for offices and 3% for homes](https://eprints.lse.ac.uk/84873) in 2000 (P). No open worldwide source of land prices was found. Prices of homes exist for 192 cities and [did not help](access_prices_heights.md).

## 5. What the new papers add

| Paper | What it does | Use for this tool |
|---|---|---|
| [Tsai 2014](https://doi.org/10.1177/0042098013506048), Taipei (P) | Fixes the total floor area first (planned population × floor area per person), then shares it over the blocks in proportion to predicted land value. Adding three metro stations gave nearly the same plan | It shares out a given total. It cannot say how much a site can carry. A possible later step: sharing the predicted GFA inside a site |
| [Chen, Hasan, Jiang and Parkhomenko 2023](http://dx.doi.org/10.22617/WPS230480-2), Bengaluru (P) | Economic model of the city. The metro alone raises welfare by 1.3%, and by 3.4% with looser floor-area limits near stations | A station pays off when the rules let buildings follow. The model needs wages, commuting and rules by ward |
| [Claassens et al. 2026](https://doi.org/10.1177/00420980261483896), Amsterdam (P) | Before and after the North–South metro line, with jobs within 30 minutes. House prices +2.1%; housing density unchanged on average, with a clear rise around one station of five | Supports keeping the metro effect capped at +10%. The authors expect density to follow planning decisions, slowly |

Papers still wanted: [literature review](literature_review_v12.md), section 7.

## 6. Limits of this test

- Centrality comes from open maps of streets and rail, access from estimated travel times, and jobs from building volumes, not from job counts. Better data could lift the causes-only model, by an amount we cannot tell.
- The space syntax measures of the practice were not used. Street centrality at 800 m and 4.8 km was measured with a comparable method.
- "Surroundings" are 0.6–1.4 km away. They hold the results of past causes too, which is why they predict so well.
- These are comparisons between places as they stand, not proof of what a change would cause.

Code: `pipeline/checks/causes.py`.
