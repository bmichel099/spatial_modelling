# Six lightly regulated cities, and the Dutch cities like the others (v2.0)

**22 December 2026.** Three decisions behind this version:

1. the four Dutch cities follow the same method as every other city;
2. they weigh less;
3. major cities are added where planning rules are less likely to have shaped where floor area sits.

## Short answer

- **Accuracy holds.** The typical error for a 70 ha site is 17.8% on the map and 18.9% for a masterplan (17.9% and 19.0% before, counted in the same way).
- **The new cities were predicted well before the model had seen them:** 16.9% off, against 19.0% for copying the surroundings.
- **Lighter rules do not reveal different drivers.** The same variables matter, by similar amounts. Streets seem to count for more there and stations for less, but six cities are too few to rule out chance.
- **The Dutch switch has a cost, in the observed figures.** Observed GFA there is now 11–24% higher than in v1.9 and noisier, so the measured error in those four cities rises. Against official data the predictions are typically 13–18% off, as good as elsewhere.
- **Dutch weight:** 5% of the regression, and one city out of 21 in every average instead of four out of 18.

## 1. Which cities, and why

The model has no variable for planning rules, because no worldwide data exist. In a city where rules decide what is built, part of what the model sees as "surroundings" or as an unexplained gap is a rule. Cities where rules bind less show more directly what the other variables do.

There is no worldwide ranking of cities by how strictly they regulate. The closest is a ranking of countries by the tall buildings they lack ([Jedwab, Barr and Brueckner](https://scispace.com/papers/cities-without-skylines-worldwide-building-height-gaps-and-8lklvkjam6)). So cities were picked from published studies of each city, one per region that was thin or missing, provided that the open map covers their buildings, shops and stations.

| City | What published studies say | What to keep in mind |
|---|---|---|
| **Houston** | The only major city in North America without zoning ([Qian 2011](https://scispace.com/papers/shaping-urban-form-without-zoning-investigating-three-3pucntah1b)) | Private deed restrictions and subdivision rules do part of zoning's work ([Mixon 2010](https://scispace.com/papers/four-land-use-vignettes-from-unzoned-houston-2jvmxlpetz), [Gray and Millsap 2020](https://scispace.com/papers/subdividing-the-unzoned-city-an-analysis-of-the-causes-and-1y7krjdx7z)) |
| **Santiago** | Limits on floor area and height are not measurably tighter than what the market would build ([González Ugalde](https://scispace.com/papers/the-stringency-of-urban-regulation-evidence-from-chile-19hqi4svpy)) | Rules differ by municipality and have tightened after protests against towers ([Vicuña and De Dios 2024](https://scispace.com/papers/planificacion-urbana-y-accesibilidad-factores-clave-en-los-1iheiyd2njl0)) |
| **Istanbul** | Building without permission is the norm rather than the exception; 1.8 million structures were pardoned in 2018 ([Erensü 2023](https://scispace.com/papers/pardoning-kacak-politics-of-building-amnesties-and-the-1l5we9rf)) | Large redevelopment areas follow plans |
| **Bangkok** | Developers were described as unconstrained by zoning ([Dowall 1992](https://scispace.com/papers/a-second-look-at-the-bangkok-land-and-housing-market-pz6ghwg066)), and private developers dominate ([Moore 2022](https://scispace.com/papers/field-theory-capitals-and-the-development-and-marketing-of-1qf0pv6z)) | Floor-area limits have since been introduced ([Rugkhapan 2016](https://scispace.com/papers/unseeing-chinatown-universal-zoning-planning-abstraction-and-3doqpnlswg)) |
| **Cairo** | Informal areas house more than 60% of the population ([Tarbush 2012](https://scispace.com/papers/cairo-2050-urban-dream-or-modernist-delusion-y8n618jsqg)); informal developers build towers despite the ban ([Tawakol 2015](https://scispace.com/papers/speculative-informal-housing-provision-and-its-socio-spatial-5d8m06p4ci)) | The new desert towns are planned by the state |
| **Dhaka** | Building often breaks the land-use plan ([Nahrin 2008](https://scispace.com/papers/violation-of-land-use-plan-and-its-impact-on-community-life-54ldgx9gn9), [Rahman et al. 2021](https://scispace.com/papers/does-building-development-in-dhaka-comply-with-land-use-3igqm2vw4q)) | Floor-area rules came in 2008 ([Kushol et al. 2013](https://scispace.com/papers/effect-of-street-morphology-on-microclimate-in-residential-j4uwms4adg)) |

These sources were read as abstracts. "Lightly regulated" is a judgement from them, not a measurement.

Not chosen: **Chicago** (zoned, and New York and Houston already cover North America), **Jakarta** (floor area above the limit is [negotiated](https://scispace.com/papers/space-grabs-colonizing-the-vertical-city-3mvk3pbw69), but South-East Asia already has four cities), **Lagos** and **Karachi** (too few stations, bus stops or shops on the open map).

## 2. The blind test

The six cities were predicted by a model trained on the eighteen others only. Each city's total is set to its observed total, so this tests *where* floor area sits, not how much there is. Typical error for a 70 ha site:

| | Bangkok | Cairo | Dhaka | Houston | Istanbul | Santiago | Average |
|---|---|---|---|---|---|---|---|
| Copying the surroundings | 16.1% | 21.3% | 22.3% | 17.9% | 21.6% | 14.6% | 19.0% |
| **Map, city never seen** | **14.0%** | **18.6%** | **17.3%** | **19.7%** | **17.5%** | **14.6%** | **16.9%** |
| Map, after learning from it | 14.0% | 18.3% | 17.3% | 19.3% | 17.4% | 14.7% | 16.8% |
| **Masterplan, city never seen** | **14.8%** | **18.5%** | **19.6%** | **18.1%** | **19.2%** | **15.0%** | **17.5%** |

- **Learning from the city itself adds almost nothing.** The relationships carry over to cities on four continents that the model had not seen.
- **Two exceptions.** In Santiago the model does no better than copying the surroundings. In Houston it does slightly worse on the map, and equally well for a masterplan.

## 3. Do the variables work differently where rules bind less?

`checks/regulation.py` compares the six cities with the others. What each change goes with, in the masterplan version:

| Change | Six cities | Other cities | How often would six random cities differ as much? |
|---|---|---|---|
| Surroundings 10% denser | +9.6% | +9.5% | 51% |
| Train station at 400 m, none before | −2% | +9% | 51% |
| Metro station at 400 m, none before | +6% | +12% | 4% |
| Tram stop at 400 m, none before | +10% | +10% | 81% |
| 8 stops within 800 m instead of 4 | +8% | +11% | 5% |
| 50% more junctions than around | +8% | +4% | 24% |
| A main road at 100 m instead of 500 m | −1% | −4% | 52% |
| The site is a centre | +22% | +26% | 30% |

The first two columns pool all hexagons of a group. The last column compares cities one by one and draws groups of six at random (the Dutch count as one). It is the stricter test, because cities differ for many reasons besides rules.

- **The drivers are the same ones.** A model that learned only from the other cities predicts the six as well as one that learned from all (17.5% for a masterplan).
- **The variables explain slightly more there:** 50% of the density differences between hexagons of a city, against 47% elsewhere (54% against 52% on the map). Rules do not seem to hide much of what the variables do.
- **Public transport counts for less, streets perhaps for more.** With eight variables tested, a value below 5% turns up by chance in about one table out of three, so this is a hint, not a finding. Several of these cities also have few stations, and Houston, Cairo and Dhaka have few bus stops on the map.
- **What this does not show.** In New York, floor-area limits [explain about 30% of what the tool misses](zoning_new_york.md). The six cities do not contradict that: less regulated places have other unexplained differences, such as who owns the land and whether building there is legal.

## 4. The Dutch cities on the same method

Floors and outlines now come from the open map, as everywhere else. Official data only serve as a check (`checks/dutch_official.py`).

| 70 ha sites | Observed GFA against official | Typical difference, same total | Map error, v1.9 | Map error, v2.0 |
|---|---|---|---|---|
| Amsterdam | +23% | 15% | 18.7% | 23.8% |
| The Hague | +11% | 11% | 18.6% | 20.2% |
| Rotterdam | +13% | 13% | 15.2% | 19.5% |
| Utrecht | +16% | 14% | 12.3% | 19.8% |

- **Why it is higher.** Heights on the Dutch map run to the top of the roof. In areas where most floors come from such heights, there are about 19% more floors than in the official data. Where they come from our own estimates, the difference is 3%.
- **No special rule for it.** Six ways of turning height into floors were tried in the eleven cities with enough measurements. The rule in use is off by 10.1%, the best alternative by 9.4%, and a separate allowance for the roof by 11.9%. None is clearly better everywhere, so the rule stays.
- **The predictions did not get worse, the yardstick did.** Compared with the official floor area, predicted GFA (map view, same totals) is off by 15% in Amsterdam, 16% in The Hague, 18% in Rotterdam and 13% in Utrecht. That is closer than to our own observed GFA in three of the four.
- **In these four cities the model no longer beats copying the surroundings** when it is scored on our own observed GFA.

This also shows what to expect elsewhere: the observed figure alone is typically 13% off for a 70 ha site, once the totals are equal.

## 5. How much the Dutch cities weigh

- **In the regression:** 8,826 of 173,269 hexagons, or 5% (7% before).
- **In every average:** the four count as one city, so 1 of 21 instead of 4 of 18.
- **In the average centre premium** they still count as four. Counting them as one would raise the average by less than one point.

Every hexagon has the same weight in the regression. That is the standard choice unless there is a specific reason for weights ([Solon, Haider and Wooldridge 2015](https://scispace.com/papers/what-are-we-weighting-for-52cq1qlzef)); comparing weighted and unweighted results is the recommended check:

| 70 ha sites | Map | Masterplan |
|---|---|---|
| Every hexagon the same (in use) | 17.8% | 18.9% |
| Every city the same, the Dutch as one | 17.9% | 18.9% |
| Without the Dutch cities | 17.8% | 18.9% |

The Dutch cities can be left out without any effect on the results. They stay because they are useful as a check: they are among the few places with an official register.

## 6. Accuracy of v2.0

Averages over cities, the four Dutch cities counted as one, in both versions:

| Typical error / R², 70 ha | v1.9, 18 cities | v2.0, the same 18 | v2.0, six new | **v2.0, all 24** |
|---|---|---|---|---|
| City map | 17.9% / 0.70 | 18.1% / 0.69 | 16.8% / 0.70 | **17.8% / 0.69** |
| Masterplan | 19.0% / 0.66 | 19.4% / 0.65 | 17.5% / 0.68 | **18.9% / 0.66** |
| Copying the surroundings | 20.1% / 0.61 | 20.4% / 0.61 | 19.0% / 0.63 | **20.0% / 0.61** |

- **Six more cities do not make the model more accurate.** That matches [earlier tests](cities_v08.md): the gain flattens after about four cities. They make it more general.
- **Dense places:** the densest tenth of sites still comes out at 87% of what is built, as in v1.9.
- **Train stations add nothing.** Without them the error is the same (17.7% on the map, 18.8% for a masterplan). The effect is positive in 11 of 24 cities on the map and in 15 of 24 for a masterplan. Metro stations are positive in 20 and 22 of 23.

## 7. Limits of the new cities

- **Floors are mostly estimated.** Recorded floors cover 94% of floor area in Houston, but only 17% in Istanbul, 12% in Santiago, 7% in Bangkok, 6% in Dhaka and 4% in Cairo.
- **Cairo's total is probably too low, perhaps by a fifth.** It has too few recorded floors, so floors come from Google's satellite heights ÷ 4 m, as in Nairobi. On the 2,391 Cairo buildings with counted floors, that rule finds 79% of the floor area. The rule still has the lowest error of the four tested in cities with Google heights (21% for 70 ha, against 22–24%). A masterplan's GFA in Cairo would be too low by the same share.
- **How good the estimates are.** With whole areas hidden, the floor area of a 70 ha site is typically 9% off in Houston and Santiago, 11% in Bangkok, 13% in Dhaka and 17% in Istanbul. Tests use buildings with counted floors. Towers above 12 floors are found for 66% of their floor area in Bangkok and Istanbul.
- **Thin map coverage of shops.** The centre premium is not ready for Cairo and Dhaka, as for Dubai, Riyadh and Nairobi: ordinary places there have fewer than 0.3 mapped amenities per hectare.
- **Few bus stops** are mapped in Houston and Dhaka (0.8 per km², against 13–15 in Istanbul and Santiago).
- **Cut at 25 km from the centre:** Houston, Istanbul, Cairo, Bangkok and Dhaka. Santiago is complete.
- **Studies were read as abstracts.** González Ugalde on Santiago is the one that would be most useful in full.

Run: `run_city.sh` for each city, then `run_model.sh`; tests: `checks/new_cities.py`, `checks/regulation.py`, `checks/dutch_official.py`, `checks/validation_v20.py weights`.
