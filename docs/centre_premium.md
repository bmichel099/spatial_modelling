# How much more GFA comes with being a centre?

**22 December 2026, second version: measured on eighteen cities, ~70 ha sites. The premiums and the test in section 5 are those of v1.8 ([corrected floor heights](floor_height.md)); they moved by three points at most. The rule in section 5 is agreed and part of the methodology, since v2.1.1 with one premium for all cities. It will be used once the site-testing tool is built; the city map does not need it.**

**v2.0 update: measured again on twenty-four cities** ([why](cities_v20.md)). The average stays at +30% (95% range 27% to 32%), from +5% in Riyadh to +53% in Sydney. In the six new cities it is +21% to +33%: Santiago +21%, Dhaka +25%, Bangkok +27%, Istanbul +27%, Cairo +28%, Houston +33%. The rule still gives centres the right GFA: the middle centre is predicted at 104% of what is built, and centres are 10% or more off in 4 of 24 cities. Current figures for every city are in `pipeline/checks/centre_premium_by_city.csv`; the tables below are those of v1.8.

**v2.1.1 update: one premium for all cities, +24%, replaces the premium per city (agreed).** The premiums per city were measured outside the equation, by comparing centres with similar places. The equation of v2.1 measures being a centre itself, at +24% (95% range 23% to 27%, the same direction in 24 of 24 cities). Four ways to treat a place we know is a centre, for empty ~70 ha sites in areas not seen:

| | Typical error, all sites | Middle centre, predicted / built | GFA of all centres, predicted / built | Cities where centres are 10% or more off |
|---|---|---|---|---|
| **One premium for all cities, +24% (in use)** | 18.8% | 106% | 97% | **6 of 24** |
| A premium per city, measured outside the equation, +5% to +53% (the rule until v2.1) | 18.6% | 109% | 100% | 12 of 24 |
| A premium per city, measured inside the equation, +8% to +33% | 18.7% | 106% | 98% | 6 of 24 |
| Not knowing that it is a centre | 19.2% | 92% | 86% | 5 of 24 |

- **One premium does as well as one per city** once it is measured inside the equation. The large differences between cities (Sydney +53%, Riyadh +5%) came partly from causes that the comparison did not hold constant *(our reading)*.
- The second row flatters itself a little: its premiums were measured on all places, including those tested.
- One premium needs nothing measured in a new city. The amenity level that makes a plan a centre would still come from the city.

To repeat, from `pipeline/`: `python3 checks/validation.py centres`.

The aim is not to find places that could become centres. It is to know how much more GFA goes with being one, so that a masterplan with the conditions of a centre is credited for it.

**How the sources were read.** P = read in the relevant parts from a PDF supplied. A = abstract only. Points marked *(our reading)* are ours.

## Short answer

1. **Centres hold about 30% more GFA than comparable places in the same city** (95% range 27% to 34%). Comparable means the same location, surroundings, public transport, streets and main roads.
2. **It differs by city:** from +5% in Riyadh to +54% in Sydney. Kuala Lumpur is +29% and Dubai +35%.
3. **It is an association and the top of the plausible range.** Shops also follow buildings. Measured in a way that penalises dense places, the premium is +7%.
4. **Entering a large number of amenities would overstate it.** The model can give an ordinary site +61%, twice what real centres show.
5. **The rule:** once a plan's amenities per hectare reach the level of the city's sub-centres, it gets the centre premium, and no more than that.

## 1. The premium

**Method.** Double machine learning ([Chernozhukov et al. 2018](https://scispace.com/papers/double-debiased-machine-learning-for-treatment-and-2gs92qs6t2), A). It is built for this kind of question: the effect of one thing (being a centre) when many others differ too. Density and the chance of being a centre are both predicted first from the site's conditions, on areas the model has not seen. The premium is what remains. Ranges come from redrawing whole areas of ~36 km², because neighbouring sites resemble each other.

| Centres compared with other places in the same city | More GFA | 95% range | Centres |
|---|---|---|---|
| Against the density around them only | +36% | +33% to +40% | 1,434 |
| **Against comparable places** | **+30%** | **+27% to +34%** | 1,434 |
| Sub-centres | +28% | +25% to +31% | 751 |
| City cores | +37% | +30% to +44% | 683 |
| In low-density surroundings | +35% | +31% to +40% | 431 |
| Train or metro within 800 m | +33% | +30% to +37% | 1,026 |
| No train or metro within 800 m | +25% | +20% to +31% | 408 |
| Neighbourhoods mostly built after 2000 | +25% | +13% to +41% | 36 |
| Where a centre would not be expected | +33% | +27% to +41% | 215 |

- **The premium is similar everywhere.** Location mostly decides *whether* a centre is likely. Once there is one, the extra density is about the same.
- **Single centres vary widely:** from 18% below to 86% above what their location suggests (middle 80%). The premium is an average.

**By city.** Few centres make a city's own figure uncertain, so each is pulled towards the average as far as its data are uncertain (random effects, the standard way to combine studies; [Riley et al. 2011](https://scispace.com/papers/interpretation-of-random-effects-meta-analyses-3wqyseoko4), A). About 86% of the differences between cities are more than chance.

| City | Premium used | Its own data (95% range) | Centres |
|---|---|---|---|
| Riyadh | +5% | +4% (0 to +9) | 102 |
| The Hague | +19% | +13% (−4 to +33) | 29 |
| Amsterdam | +19% | +15% (−1 to +33) | 29 |
| Rotterdam | +20% | +18% (+6 to +30) | 26 |
| São Paulo | +25% | +25% (+15 to +35) | 124 |
| Singapore | +25% | +24% (+11 to +38) | 28 |
| Seoul | +27% | +26% (+17 to +36) | 175 |
| Kuala Lumpur | +29% | +29% (+17 to +42) | 94 |
| Tokyo | +30% | +30% (+24 to +36) | 184 |
| Utrecht | +31% | +31% (+13 to +52) | 8 |
| Nairobi | +33% | +33% (+20 to +48) | 39 |
| Dubai | +35% | +38% (+15 to +65) | 94 |
| London | +35% | +36% (+28 to +44) | 157 |
| Manila | +36% | +38% (+24 to +53) | 95 |
| New York | +37% | +39% (+24 to +55) | 67 |
| Rome | +40% | +42% (+29 to +57) | 53 |
| Prague | +44% | +51% (+30 to +76) | 31 |
| Sydney | +54% | +59% (+44 to +76) | 99 |

In a city that is not in the tool, it would most likely lie between +5% and +61%.

## 2. How much of it is caused by the centre?

- **More buildings also hold more shops.** Part of the premium runs that way.
- **Two bounds.** Marking the same number of sites by activity per hectare gives +32%. Marking them by activity per m² of floor area, which penalises dense places, gives +7% (+5% to +10%). The truth lies between.
- **Published before-and-after studies support less:** at most [+5% for each doubling of amenities](lever_evidence_v12.md). In Kuala Lumpur, going from an ordinary place (0.7 per ha) to a sub-centre (2.1) or a typical centre (4.6) would be +8% to +14% *(our reading)*.
- **So the premium describes a place that works as a centre,** with the jobs, investment and permissions that come with it. It is not what adding shops alone would bring.

## 3. Why a better definition does not make predicted GFA more accurate

- **The definition is not an input.** It decides which places are called centres. The model predicts from the amenities per hectare, and these rank sites almost exactly as the centre definition does (correlation 0.99).
- **So the model already knows.** With amenities, it predicts 95% of the GFA of centres. Without them, 83%.
- **Centres are few:** 9% of sites and 17% of GFA. Even if every centre were predicted perfectly, the typical error would fall only from 17.7% to 15.4%.
- **Being a centre moves the average, not each case.** One centre can be far above or below it (section 1), and nothing in the data says which.

It matters for a masterplan instead, because there the amenities do not exist yet.

## 4. Why ~70 ha, and does it have to be?

No. It is a choice: one hexagon of the coarser H3 grid, seven of the map's hexagons, like a circle of about 470 m radius. The tests work at any size:

| Size | Places marked | Official centres found | Dutch official floor area, against the average | Premium |
|---|---|---|---|---|
| 9 ha | 6% | 54% | 4.8 × | +42% |
| **70 ha** | **7%** | **69%** | **4.3 ×** | **+26%** |
| 190 ha | 9% | 69% | 3.5 × | +14% |
| 360 ha | 11% | 81% | 3.2 × | +7% |

(The premium at 70 ha differs slightly from section 1 because all sizes are measured here with the same simpler method.)

- **Smaller is sharper but misses more centres.** Larger dilutes the centre with the housing around it.
- **Published studies use other sizes:** a circle of 750 m radius, 177 ha, in [Prime Locations](https://scispace.com/papers/prime-locations-dvn0eaar923j) (P), whose centres average 260 ha; [subdistricts in China](https://scispace.com/papers/identifying-subcenters-with-a-nonparametric-method-and-4ss5lkxu77) (P); [1 km² squares in Germany](https://scispace.com/papers/towards-a-typology-of-urban-centers-and-subcenters-evidence-465bk15w18) (A).
- **For a masterplan:** the premium belongs to the ~70 ha around the centre, not to the whole site.

## 5. The rule for a masterplan

**One rule and no new input.** The amenities per hectare already entered decide.

1. The tool predicts the GFA of the site as an ordinary place, from its surroundings, stations, stops, junctions and main roads.
2. If the plan's amenities per hectare reach the level of the city's sub-centres, the centre premium is added to the ~70 ha around the centre: +24% in every city (until v2.1, the city's own).
3. The result is one predicted GFA, compared with the brief.

*Invented example, Kuala Lumpur:* 500,000 m² as an ordinary place. The plan has 2.5 amenities per hectare, above the 2.1 of the city's sub-centres: 500,000 × 1.24 = 620,000 m². With 1 per hectare it stays at 500,000.

**Why not let the model read the amenities directly?** Because an unusual entry gives an unusual answer:

| An ordinary site is given… | Predicted GFA |
|---|---|
| the amenities of a typical centre of its city | +55% (+29% to +102%) |
| as many more than its surroundings as real centres have | +26% (+8% to +51%) |
| **the premium rule** | **+24%** (until v2.1: +5% to +54%, by city) |

A typical centre is often in the core: 8 amenities per hectare in Amsterdam, against 2 in its other centres and 1 elsewhere.

**Tested on areas not used to set the premium:**

| | Middle centre, predicted against observed | Cities where centres are off by 10% or more | Typical error, all sites | R² |
|---|---|---|---|---|
| Not knowing that it is a centre | 84% | 14 of 18 | 18.6% | 0.62 |
| **Premium rule** | **105%** | **1 of 18** | **18.4%** | **0.64** |
| One premium for all cities | 102% | 5 of 18 | 18.3% | 0.64 |
| Amenities entered, as on the city map | 97% | 4 of 18 | 16.8% | 0.68 |
| *Premium rule with decision trees (v1.5)* | *103%* | *2 of 18* | *18.0%* | *0.65* |

(City levels are set slightly differently here than in the published accuracy, 17.7%. Sections 1 to 4 use the trees as first step.) One premium for all cities is as accurate overall, but misses the centres of more cities. The city map should keep reading amenities, because there they are known.

**Amenities per hectare in each city** (mapped shops, restaurants, services and so on; no offices or hotels):

| City | Ordinary place | Sub-centre | Typical centre | | City | Ordinary place | Sub-centre | Typical centre |
|---|---|---|---|---|---|---|---|---|
| Amsterdam | 1.0 | 2.0 | 8.0 | | Prague | 0.8 | 1.8 | 4.9 |
| Dubai | 0.2 | 1.1 | 2.4 | | Riyadh | 0.2 | 0.5 | 1.0 |
| The Hague | 0.7 | 2.0 | 3.6 | | Rome | 1.2 | 2.2 | 8.9 |
| Kuala Lumpur | 0.7 | 2.1 | 4.6 | | Rotterdam | 0.7 | 1.8 | 4.1 |
| London | 1.1 | 3.5 | 4.8 | | São Paulo | 1.3 | 3.9 | 7.8 |
| Manila | 0.9 | 2.6 | 5.1 | | Seoul | 0.8 | 2.6 | 5.6 |
| Nairobi | 0.1 | 0.6 | 0.6 | | Singapore | 0.9 | 2.8 | 7.6 |
| New York | 1.1 | 4.7 | 7.2 | | Sydney | 0.4 | 2.2 | 2.6 |
| | | | | | Tokyo | 1.1 | 4.7 | 8.4 |
| | | | | | Utrecht | 1.0 | 1.8 | 3.7 |

## 6. What the two papers add

| Paper | What it does | What it means here |
|---|---|---|
| [Ahlfeldt, Albers & Behrens, Prime Locations](https://scispace.com/papers/prime-locations-dvn0eaar923j) (P, December 2024 version) | Finds clusters busier than 99.5% of circles drawn at random in the city: 286 in 125 cities, 2.3 per city, on 0.26% of the land. It says that tests such as McMillen's find places that dominate their *area*, not the *city* | Confirms the need for two tests: one for local centres, one for the core. Their centres are far rarer than the ones a neighbourhood plan aims for |
| [Long, Song & Chen 2021](https://scispace.com/papers/identifying-subcenters-with-a-nonparametric-method-and-4ss5lkxu77) (P) | Maps centres in 284 Chinese cities from points of interest. A sub-centre must stand out from its surroundings *and* be among the busiest of the city | The same kind of data as ours. We accept either condition, not both, because a new local centre need not be among the busiest of its city |

Neither paper measures how much more floor space a centre has. We found no published figure for it to compare with.

## 7. Limits

- **Mapped places are not all places.** Coverage is thin in Riyadh, Nairobi and Dubai, so their amenity levels are too low to compare with a plan where every shop is counted. This has to be solved before the rule is used there.
- **Few new neighbourhoods are centres** (36), so their premium is uncertain.
- **Centres are defined on today's activity.** Part of it follows from the density (section 2).
- **The Dutch check** uses the building register of four cities, and the official centres are 47 in four other cities.

The amenity level per city is in `pipeline/centre_rule.csv`, the premium in `pipeline/coefficients.csv` ("centre"). Code: `pipeline/checks/centre_premium.py`. Results are written to `data/out/centre_premium_*.json`.
