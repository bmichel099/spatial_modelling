# Literature review, third round: what other studies teach this tool (v1.2)

*December 2026. Follows the [first review](review_literature_v1.md), the [methods review](methods_review_v2.md) and the [theory review](theory_review_v1.md). The evidence on stations, streets and amenities has its [own page](lever_evidence_v12.md).*

**How the sources were read.** Journal sites cannot be opened from the working environment. Unless marked "full text", a paper was read as an abstract or summary, so its figures should be checked in the paper before they are quoted elsewhere.

## In short

| Question | Lesson | What we did |
|---|---|---|
| Is the accuracy test right? | Test the way the tool will be used | Kept: empty sites, and cities the model has never seen |
| Do new towns work? | Often, but transport and an economic base decide it | Centre likelihood stays a separate view |
| Is 3 m per floor right? | Not for offices and shops: about 4 m | **Changed** |
| Which satellite heights to trust? | Google's, where they exist, checked locally | **Changed:** Google's height ÷ 4 m where a city has hardly any recorded floors |
| Are estimated floors biased? | Estimates shrink towards the average | Confirmed: estimated floors show about 75–80% of the real differences. Reported as a limit |
| Would image embeddings help? | Little on average, and less in the Global South | Not added |
| Does "below prediction" mean room to grow? | Theory says partly | Not used that way: a test in Nairobi is inconclusive |

## 1. Comparable models of building density

| Study | What it predicts | Finding |
|---|---|---|
| [Recife, Brazil](https://scispace.com/papers/understanding-the-land-use-intensity-of-residential-35xwk13qnf) | Floor area ratio of residential plots | Tree-based machine learning beats ordinary and local regression |
| [Beijing](https://scispace.com/papers/urban-intensity-in-theory-and-practice-empirical-determining-4kg94zrd) | Floor area ratio of plots | Business and shopping services, land price and travel cost matter; schools and clinics do not |
| [Wuhan](https://scispace.com/papers/development-of-urban-space-pattern-prediction-models-based-y6r1yhr21ot2) | Floor area ratio of zones | Average error of 0.59 in floor area ratio |
| [Sri Lanka](https://scispace.com/papers/a-modeling-framework-to-analyze-the-relationship-between-3xkhg1gy4h) | Density, from land use and access | R² above 0.70 in three urban areas |
| [Bergen, Norway](https://scispace.com/papers/strategies-for-integrated-densification-with-urban-qualities-gqoh6u1gng) | Where a city can densify | Combines street integration, public transport, density and mix, then adds property rights and plans |
| [Seoul](https://scispace.com/papers/seoulsi-gaebalmildoe-yeonghyangeul-micineun-yosoyi-byeonhwae-109jltwvlx) | Development density, 2002 and 2011 | Zoning, share of roads, population and land price matter in both years |

The closest study to this tool's purpose models [how built volume grows around new stations](https://scispace.com/papers/modelling-volumetric-growth-of-emerging-urban-areas-around-2wggpm99lu) in new towns in India, 20 years ahead. It learns from growth over time, where ours learns from cities as they stand. We could only read its summary, so it is on the list in section 7.

- **What we share:** access, streets and amenities as drivers, and tree-based machine learning.
- **What they have and we do not:** land price and zoning. Neither exists worldwide as open data.
- **A useful complement: sharing GFA out inside a site.** A 2025 method takes a fixed total floor area and [gives more of it to the blocks with better street access](https://scispace.com/papers/from-accessibility-to-allocation-an-integrated-workflow-for-udyb86zvumbs), then does the same for land uses. Our tool predicts the total for a site, so the two fit together. Its summary reports no check against real districts.
- **What we have and they do not report:** a test on another city. None of the summaries we could read mentions one.

## 2. Testing accuracy

- **Test as you will use it.** Splitting a map into random points flatters a model, and holding out large areas can [make it look worse than it is](https://scispace.com/papers/moving-beyond-spatial-and-random-cross-validation-in-2r40mme5af1s). The advice is to imitate the real use. Ours is an empty site next to a built-up area, or a city the model has not seen, and both are tested.
- **Moving between cities costs accuracy.** A study that infers building types from outlines kept [86% of its accuracy](https://scispace.com/papers/quantifying-the-cross-city-transferability-of-morphology-wqb1uk0wctre) in another European city. Ours loses less, because it starts from the density of the surroundings.
- **The cleanest test is a place chosen after the model was fixed.** Air-pollution models built the same way as ours looked better in their own tests [than at independent sites](https://scispace.com/papers/evaluation-of-land-use-regression-models-for-no2-and-2eyol0bec5) across 20 European areas, partly because [their drivers were picked on the same data](https://scispace.com/papers/a-new-technique-for-evaluating-land-use-regression-models-4t418k9yev). Our 14 drivers were fixed before São Paulo and Nairobi were added, so those two are such a test ([results](cities_v12.md)).
- **Published scores near 0.9 are not comparable with ours.** Models that simulate the growth of cities in three dimensions report R² of [0.86](https://scispace.com/papers/three-dimensional-simulation-model-for-synergistically-n4m9q03s), [0.91](https://scispace.com/papers/integrating-ssps-and-multi-model-ensembles-in-exploring-50unyxuqv1) and [0.92](https://scispace.com/papers/hybrid-scp-ca-scp-deep-learning-model-for-scp-3d-scp-urban-fz0ne12g1mzy) for building height. The first works on 30 m cells in one city and holds back 20% of them. Its summary does not say whether those cells sit next to cells it learned from; if they do, the score is flattered *(our reading)*. None of the three summaries mentions a test on another city.
- **Know when a place is too unusual.** A standard method flags places [whose conditions are unlike anything the model learned from](https://scispace.com/papers/predicting-into-unknown-space-estimating-the-area-of-17juhqhm3w). This suits masterplans, which can combine conditions no existing place has. We suggest it for the site tool, as a warning rather than another number.
- **Explaining is easier than forecasting.** In Lyon, access explained density well in each year studied, yet [did not predict how density changed](https://scispace.com/papers/urban-growth-and-accessibility-interest-and-limits-of-2qlt8u8eri) between 1990 and 2006. Our Nairobi test points the same way (section 6).
- **"What if" questions need their own evidence.** A review of land-change models finds their use for causal questions [still underdeveloped](https://scispace.com/papers/review-of-counterfactual-land-change-modeling-for-causal-24pnuinq) and recommends several models and repeated testing. In Shenzhen, a method built for causal questions found that turning industrial land into housing [added 3.7 floors on average](https://scispace.com/papers/inferring-the-heterogeneous-effect-of-urban-land-use-on-1v475tdmbp). It needs building data for two dates, which few cities publish. This is why the tool limits its lever effects with outside evidence instead of trusting the model alone.

## 3. New towns and new centres

This is the literature closest to the practice's own aim.

- **They can work.** Five new towns around Paris are credited with [18% more metropolitan population and 11% more output](https://scispace.com/papers/accommodating-the-rise-in-urbanisation-are-new-towns-a-good-36uqf1qu2l) by 2015. The study checks this against 314 new towns worldwide.
- **Planned centres did better in Beijing.** Most planned subcentres [became real job centres](https://scispace.com/papers/polycentric-development-and-the-role-of-urban-polycentric-52b7lo70ig), and gained more jobs than unplanned ones. An earlier study found the plan [hardly mattered statistically](https://scispace.com/papers/characteristics-and-formation-mechanisms-of-polycentric-4qunxh312u): in 2008 centres had formed close to the core, where activity and transport already were, and those planned in the outer suburbs lagged behind.
- **A plan alone is not enough.** In Melbourne, designated activity centres showed [little evidence of faster job concentration](https://scispace.com/papers/activity-centre-policy-effects-on-employment-clustering-a-1xrexz4jd8) after five years. In Queensland, employment centres in masterplanned communities depended on [economic conditions beyond the developer's control](https://scispace.com/papers/evaluating-employment-centres-in-master-planned-communities-boo343qxnuwf). Around Chinese high-speed stations, activity [did not shift towards the station](https://scispace.com/papers/high-speed-rail-and-distribution-of-economic-activities-3gzvnq0yw0).
- **What helped.** A comparison of 16 new cities points to [anchor institutions, transport, supportive policy and private partners](https://scispace.com/papers/creating-a-successful-new-city-development-within-a-city-2m6vwcs7).

- **Mixing uses does not make shops viable by itself.** In three Canadian cities, shops in new mixed-use suburbs [often struggled](https://scispace.com/papers/where-is-the-cafe-the-challenge-of-making-retail-uses-viable-2xkb6arm8l), because residents drove to malls. Sites with passing trade did better, such as those next to a station. In Shanghai, a metro station within 500 m was [the strongest success factor](https://scispace.com/papers/appraisal-of-mixed-use-developments-through-multiple-q5pzrubcxx) for shops in mixed-use projects.
- **Types of centre need more than one measure.** A study of German city regions sorts centres with [socioeconomic, built-form, accessibility and land-use data](https://scispace.com/papers/towards-a-typology-of-urban-centers-and-subcenters-evidence-465bk15w18) on a 1 km grid. We have worldwide data for only some of these, which is why our centre likelihood does not try to tell a business district from a mixed-use centre.
- **Floor area alone does not bring amenities.** For planned floor area, the link with amenities is [clear at a large scale and weaker at walking scale](https://scispace.com/papers/compact-city-and-urban-planning-correlation-between-density-4v9fgtghgd): amenities cluster in other places than the density. Allocating more GFA to a plot is not a way to get shops there.
- **Lasting centres hold more than shops.** Across 26 outer London centres, [services, offices and small industry](https://scispace.com/papers/the-spatial-signature-of-suburban-active-centres-4mgftqk783) also kept them active, along streets connected at several scales. This supports counting workplaces as well as amenities when we define a centre.
- **Offices often do without a centre.** In 13 large US markets, [about 37% of office space](https://scispace.com/papers/beyond-edge-city-office-geography-in-the-new-metropolis-3akk1wzi0f) sits scattered outside any centre, more than in downtowns. An office brief at the edge does not prove that a centre will form.
- **Distance matters.** In a simulation of Shanghai, new subcentres [10–20 km from the existing core](https://scispace.com/papers/modelling-spatial-trade-offs-in-urban-sub-centre-planning-a-mxngvthj3edr) raised land values most. Those further out did more for residents' welfare but returned less money. No scenario with jobs and homes out of balance did well on both.
- **Economic simulations have limits at this scale.** For small areas, the effects such models predict are [small next to the randomness of individual choices](https://scispace.com/papers/spatial-economics-for-granular-settings-roogw3zrsj). This supports checking against real cases instead of adding a full economic simulation.

**In the practice's own cities:**

- **Dubai builds ahead of demand.** Dubai Marina was laid out from 2003 for more than 100,000 residents and [had 28,361 in 2014](https://scispace.com/papers/the-role-of-mega-projects-in-redefining-housing-development-3qvmhis7d6). The same study estimates 40% oversupply in the upper market, and names isolated compounds and missing schools and services as limits. Observed GFA there shows what was built, not what is occupied.
- **The Dubai Metro raised commercial values far more than homes:** [about 76% against 13%](https://scispace.com/papers/the-effect-of-the-dubai-metro-on-the-value-of-residential-2g7529rzoy) at 700–900 m from a station. A station may therefore change what a site is suited to more than how much is built there *(our reading)*.
- **Riyadh already has a land-use model.** The [Riyadh PECAS model](https://scispace.com/papers/housing-travel-and-energy-spatial-temporal-simulation-of-ks1cdzlmtzwr) simulates housing, jobs and travel. It finds that New Murabba's location away from the centre could raise car travel by 6% compared with market-led growth. It answers questions about travel that ours cannot, but needs detailed local data and serves one city.
- **Kuala Lumpur.** On the city's edge, the effect of station-area policies [depends on how long they have been in place](https://scispace.com/papers/transport-policies-transit-oriented-and-development-4hz85pmo8k).

**For the tool:** transport and streets are in the model. Anchors, policy and partners are not, and cannot come from a map. A high centre likelihood is a necessary condition, not a promise *(our reading)*.

## 4. How far building can follow demand

- Beijing's rail investment brought denser development [only where rules allowed it](https://scispace.com/papers/urban-rail-investment-and-transit-oriented-development-in-4g87v6eg8h).
- In São Paulo, redevelopment is likelier where [more floor area is allowed but unused](https://scispace.com/papers/where-does-the-city-grow-residual-floor-area-and-the-bwddmf2i4ysp), and where plots are less fragmented.
- Dutch cities are less dense than land prices would justify, because [buildings last](https://scispace.com/papers/are-current-cities-dense-enough-a-case-study-for-the-3x1h16gjol).
- In Markham, near Toronto, planning could [only moderately speed up or slow down](https://scispace.com/papers/municipal-visions-market-realities-does-planning-guide-2uwlueq2ld) what the market was already doing.
- New edge areas in 59 US cities [kept getting denser for about two decades](https://scispace.com/papers/density-of-development-in-newly-urbanized-areas-over-time-20074moye5), faster where the city itself grew faster.

- Across more than 1,550 cities, growth has shifted [from spreading out to building up](https://scispace.com/papers/global-urban-structural-growth-shows-a-profound-shift-from-15cp03zrbinv) since the 1990s, most of all in Asia. Another estimate puts built volume in 2018 at [2.4 times that of 1995](https://scispace.com/papers/mapping-global-built-up-height-dynamics-using-temporally-22wj9llymaty), with the Global South growing twice as fast as the North.

**For the tool:**
- Predictions describe mature places. A new neighbourhood will reach its predicted density late, not at opening.
- The model learns from everything that stands today, old and new. Where new buildings are taller than old ones, as in much of Asia, it may understate what a new district would be built at *(our reading, not tested)*.

### The limit the tool does not know: how much the city can absorb

A location can justify a density without the city having the demand to fill it. The tool compares places within a city, so it cannot see this.

- **Centres.** Across about 9,000 US cities, the number of job subcentres [rises with population](https://scispace.com/papers/modeling-the-polycentric-transition-of-cities-3dwkg0kay2). In Chicago's region they form at [highway interchanges, along rail lines and in former satellite towns](https://scispace.com/papers/employment-subcenters-in-chicago-past-present-and-future-443lt1wi3o). A city has room for a limited number.
- **Sizes are very uneven.** In 359 US metropolitan areas, job centres differ in size [far more than the cities themselves](https://scispace.com/papers/the-size-distribution-of-employment-centers-within-the-us-1hfg1d3rjs): a few are large and most are small.
- **Speed.** In nine Australian projects of more than 3,000 homes each, average output was [34% of the best rate reached](https://scispace.com/papers/whats-the-rush-new-housing-market-absorption-rate-metrics-wjh06z50), because developers release homes at the pace the market takes them.
- **Occupancy.** In a new district of Xiamen, homes with better access to jobs were [more likely to be occupied](https://scispace.com/papers/study-on-the-effect-of-job-accessibility-and-residential-1w5b8fwn). Stations built far out in shrinking Chinese cities brought [land supply but hardly any activity](https://scispace.com/papers/remote-high-speed-rail-stations-urban-land-supply-and-the-2vttuf8ziazw).
- **Amenities need customers.** In Korea a convenience store needs [about 1,400–1,600 residents, a department store 370,000–500,000](https://scispace.com/papers/estimation-of-effective-population-size-for-maintaining-11t6pu826m).

**Suggestions for the site tool, when it is built.** Neither needs a new driver:
- show the brief's GFA next to the floor area the city adds in a year;
- check that the residents and workers in the brief could support the amenities entered. Otherwise a high amenity number raises the predicted GFA without a basis.

## 5. Measuring floor area

- **Metres per floor.** A survey of Tokyo finds [3.3 m for flats, 3.6 m for houses, 4.1 m for offices and 4.4 m for shops](https://scispace.com/papers/optimal-floor-height-to-estimate-building-height-from-the-rtayz2aoh51d). Our own data agree (section 6).
- **Floor counts are hard above five floors.** A Dutch model of floor counts reaches [94.5% accuracy up to five floors](https://scispace.com/papers/inferring-the-number-of-floors-for-residential-buildings-k9o8dmdj), but gains little above that, because few tall buildings are available to learn from. Ours has the same weakness.
- **Google's heights.** Tested in Nairobi, Kathmandu and Quito, they were [better than another image-based model in two of three cities, but too high](https://scispace.com/papers/narrowing-the-gap-for-city-building-height-predictions-lbqfo6vnvcbj). The authors advise a local check.
- **Outlines.** Among seven global datasets, Overture, which we use, [matches reference outlines best](https://scispace.com/papers/a-comparative-assessment-of-global-building-and-settlement-ytx2kz96es2m). A newer comparison of four products ranks [two others first on built area](https://scispace.com/papers/global-building-area-estimation-products-how-accurate-are-ea9dmotdffs2), so the evidence is mixed. It also finds all four less accurate in Africa and Asia, and most of them in very dense areas.
- **Estimates shrink towards the average.** Machine-learning maps make high values too low and low values too high, which [weakens effects measured from them](https://scispace.com/papers/debiasing-machine-learning-predictions-for-causal-inference-4ycloifc6n52).
- **Embeddings.** Across 31 cities, ready-made satellite embeddings improved on simple image features by [about 0.01, not clearly different from zero](https://scispace.com/papers/how-reliable-are-geospatial-foundation-model-embeddings-for-qf48u4uuj26j), and one of them did worse in the Global South. This settles an idea raised at the start of the project: not worth adding now.

## 6. Our own tests

**Heights in São Paulo against a laser survey** (56 areas of about 0.3 km², 42,000 buildings, [public survey](https://registry.opendata.aws/pmsp-lidar/), mostly 2017–2018)

| Source | Level | Typical error per area, same total | Correlation |
|---|---|---|---|
| Google heights | 16% too high | **7%** | **0.97** |
| Heights recorded on the map | 11% too low | 8% | 0.95 |
| GHSL, the global satellite layer | 63% too high | 21% | 0.61 |

**Metres per floor.** One counted floor equals 3.6–4.3 m of Google height, weighted by floor area, in all five cities Google covers: São Paulo 3.6, Kuala Lumpur 3.7, Nairobi 3.8, Singapore 4.2, Manila 4.3. Dividing by 4 m is therefore a fair rule for all of them. In São Paulo it means about 3.4 m of measured height per floor.

**Is observed GFA right?** Two independent checks, after giving both sides the same total:

| | Typical error | Correlation | Measured height per floor of ours |
|---|---|---|---|
| São Paulo, 53 areas of about 0.3 km², laser survey | **7%** | 0.96 | 3.4 m |
| Nairobi, 455 sites of 70 ha, [published study](https://zenodo.org/records/3948449) for 2015 | **20%** | 0.93 | 3.3 m |

- 3.3–3.4 m per floor is a normal floor height, so the level is right as well.
- In São Paulo, buildings above 40 m keep 94% of their measured height. The survey covers the city proper, where 81% of the sampled floor area has recorded heights; further out, more is estimated.
- Part of Nairobi's difference is real: the city has built since 2015, and the study outlines buildings its own way (coverage alone differs by 11%).

**Which rule for a city without recorded floors?** Each Google-covered city was hidden in turn (typical error of floor area, 70 ha site):

| | Kuala Lumpur | Singapore | Manila | São Paulo | Average |
|---|---|---|---|---|---|
| Our floor model, learned elsewhere | 14% | 29% | 15% | 31% | 22% |
| **Google height ÷ 4 m** | 19% | 13% | 15% | 9% | **14%** |

**Does a gap foretell growth?** For 1,476 hexagons of Nairobi, the [published volumes for 2004 and 2015](https://zenodo.org/records/3948449) allow a test. Among places equally dense in 2004, those the model expected to be denser did grow slightly more, but the effect is too uncertain to rely on (0.13, standard error 0.07). A gap between observed and predicted GFA is a reason to look, not a forecast.

**How much do estimated floors shrink real differences?** Between hexagons, estimated floors vary by about 75% as much as real ones, and between 70 ha sites by 79%. Dubai is the weak case, at 45%. Google's heights ÷ 4 m keep 87–92%. Two consequences:
- lever effects on density may be understated in cities where most floors are estimated;
- such cities look easier to predict than they are.

The estimates themselves are fair: where the model expects more floors, there are more, by close to the right amount.

## 7. Papers we would like to read in full

Read since this review, from PDFs supplied:

- Karmarkar et al. 2024 (India), Grimaldi et al. 2024 (São Paulo), Garcia-López et al. 2016 (Paris) and the 2020 draft of Baum-Snow and Han: see [transformative masterplans](transformative_masterplans.md), section 4.
- Owens, Rossi-Hansberg and Sarte 2017 (Detroit), Yang 2026 (Shanghai) and the 2023 draft of Tsivanidis (Bogotá): see [one ceiling, and what counts as a centre](ceiling_and_centres.md), section 4.
- Tsai 2014 (Taipei), Chen, Hasan, Jiang and Parkhomenko 2023 with its appendix (Bengaluru) and Claassens et al. 2026 (Amsterdam): see [a model built on causes only](causes_only.md), section 5.
- Brueckner, Fu, Gu and Zhang 2017 (China) and Moon 2019 (New York): see [floor-area limits in New York](zoning_new_york.md), section 4.
- Usui 2022 (Tokyo): see [floor heights](floor_height.md), sections 1 and 3.
- Commandeur 2012 (TU Delft thesis, abstract only; found for v1.9), on splitting outlines into parts of different height: see [towers and stepped buildings](building_parts.md), section 1.
- Saiz 2010, and Krause and Seidel 2024: see [terrain, scarce land and airports](terrain_airports.md#9-what-two-papers-add-read-in-full), section 9.
- Che et al. 2024 with its supplement (3D-GloBFP, building heights worldwide): see [better building heights](access_prices_heights.md), section 4.

Still wanted, most useful first:

1. [Chen et al. 2025](https://doi.org/10.1016/j.habitatint.2025.103617), the paper behind the 10 m height map: it should say which buildings the map learned from.
2. [Belmiro et al. 2023](https://scispace.com/papers/understanding-the-land-use-intensity-of-residential-35xwk13qnf) (Recife): the closest model to ours, with planning rules among its variables.
3. [Krause and Seidel 2020](https://scispace.com/papers/land-scarcity-and-urban-density-within-cities-457x0z41uxlp), the working paper: land scarcity and density inside cities. The published version of 2024 has been read and no longer contains this part.

Not available to us in full, so used from their abstracts only: [Loumeau 2024](https://scispace.com/papers/accommodating-the-rise-in-urbanisation-are-new-towns-a-good-36uqf1qu2l) on new towns, and the [published version of Baum-Snow and Han](https://econpapers.repec.org/RePEc:ucp:jpolec:doi:10.1086/728110).


