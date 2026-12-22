# Amenity density, split prediction and lever checks – methodology v0.9

21 December 2026 · follows [the twelve-city write-up](cities_v08.md)

## 1. What changed

- **One comparison per hexagon:** observed GFA, predicted GFA and the difference. Typical/achievable ranges, percentiles and the land-use view are gone from the map, and the precedent finder is dropped from the method.
- **The prediction is built in two steps:** a baseline from the density of the surroundings, then an uplift (or reduction) from the site's own public transport, street layout, main roads, amenities and location. The map shows both when you point at a hexagon.
- **Amenity density is a driver.** It is also something a masterplan sets, so it becomes an input for project testing.
- **Site errors are corrected.** The errors published with v0.8 were too low for larger sites, because the "surroundings" included part of the site. They now treat the site as empty.

Scripts: `pipeline/archive/features_r9.py`, `s07_amenities.py`, `s17_split_model.py`; tests in `pipeline/archive/` (`amenity_measures.py`, `levers_v09.py`, `kl_temporal.py`, `kl_before_after.py`).

## 2. Accuracy

Averages over twelve cities. Sites are treated as empty: surroundings come from outside the site, and the model has not seen the ~36 km² around it.

| | R², 70 ha site | Typical error, 70 ha | Typical error, 5 km² | R² of the uplift over the surroundings, 70 ha |
|---|---|---|---|---|
| Same density as the surroundings | 0.58 | 20% | 15% | 0 |
| Split model without amenities | 0.64 | 19% | 14% | 0.12 |
| **Split model with amenities (v0.9)** | **0.70** | **17%** | **12%** | **0.27** |
| City the model has never seen, without amenities | 0.63 | 19% | – | 0.09 |
| City the model has never seen, with amenities | 0.69 | 17% | – | 0.24 |

- For 80% of 70 ha sites, observed GFA is 0.72 to 1.37 times the prediction.
- Single 9 ha hexagons: R² 0.49, typical error 28%.
- **Centres are still under-predicted.** Sites at least twice as dense as their surroundings are predicted at 58% of their observed GFA (53% without amenities). **Correction (v1.1):** this figure was misleading, because it picks the sites on their outcome. Judged on what the model could know beforehand, dense places are not under-predicted ([v1.1 write-up](model_review_v11.md), section 3).

| Typical error by city | 9 ha | 70 ha | 5 km² |
|---|---|---|---|
| Amsterdam | 29% | 17% | 11% |
| Rotterdam | 28% | 16% | 10% |
| The Hague | 24% | 15% | 11% |
| Utrecht | 25% | 12% | 7% |
| London | 22% | 13% | 10% |
| Prague | 38% | 22% | 14% |
| Dubai | 36% | 22% | 20% |
| Riyadh | 27% | 18% | 13% |
| Kuala Lumpur | 39% | 24% | 16% |
| Tokyo | 22% | 15% | 10% |
| Sydney | 28% | 18% | 14% |
| New York | 23% | 15% | 13% |

Each city's predicted total is set equal to its observed total. The map therefore shows where in a city GFA is higher or lower than predicted, not whether the whole city is.

## 3. Amenity density

**Measure.** One total: shops, food and drink, daily services, health, education and leisure per hectare, over the ~70 ha around each hexagon, relative to the city average. Source: [Overture places](https://docs.overturemaps.org/guides/places/), open places with a confidence of at least 0.5. Offices, business services and hotels are left out (agreed 21 December 2026); leaving hotels out does not change accuracy.

- **One number is enough.** Six separate groups score the same as the total (R² at 70 ha 0.692 and 0.693).
- **It is not only the hexagon's own shops.** Leaving the hexagon itself out and counting only its direct neighbours keeps most of the gain (R² at 70 ha 0.67, against 0.63 without amenities and 0.69 with the full measure).
- **It has to be local.** Amenities 0.6–1.4 km away add nothing.
- **Coverage differs by country.** Amenities per 10,000 m² of GFA run from 0.3 in Riyadh and 0.6 in Dubai to 3.9 in London. That is mostly a difference in mapping, so counts are only compared within a city.

| Amenities per hectare (~70 ha around a hexagon) | Lower quarter | Middle | Upper quarter | Top tenth |
|---|---|---|---|---|
| Amsterdam | 0.4 | 0.9 | 1.8 | 4.2 |
| London | 0.5 | 1.0 | 2.2 | 4.2 |
| Kuala Lumpur | 0.2 | 0.6 | 1.4 | 2.9 |
| Dubai | 0.0 | 0.2 | 0.6 | 1.6 |
| Riyadh | 0.0 | 0.2 | 0.4 | 0.9 |
| Tokyo | 0.5 | 1.1 | 2.8 | 6.9 |

**Does it improve accuracy in every city?** 70 ha sites, without and with amenities:

| City | R² | Typical error |
|---|---|---|
| Amsterdam | 0.64 → 0.68 | 17% → 17% |
| Rotterdam | 0.57 → 0.62 | 17% → 16% |
| The Hague | 0.63 → 0.67 | 15% → 15% |
| Utrecht | 0.50 → 0.60 | 15% → 12% |
| London | 0.76 → 0.82 | 16% → 13% |
| Prague | 0.52 → 0.66 | 27% → 22% |
| Dubai | 0.60 → 0.66 | 24% → 22% |
| Riyadh | 0.69 → 0.70 | 17% → 18% |
| Kuala Lumpur | 0.50 → 0.55 | 25% → 24% |
| Tokyo | 0.75 → 0.79 | 15% → 15% |
| Sydney | 0.62 → 0.73 | 22% → 18% |
| New York | 0.85 → 0.89 | 18% → 15% |

- R² rises in all twelve cities. The typical error falls in ten; it rises slightly in The Hague (14.9% to 15.2%) and Riyadh (16.9% to 18.0%).
- **Riyadh gains nothing.** It has the thinnest coverage, with an eighth or less of the amenities per floor area mapped in Amsterdam, London or New York. When the model has not seen Riyadh, amenities make it slightly worse (error 17.2% to 18.8%).
- The gain is measured with the amenities that exist today. For a planned site it holds only if the planned number is realistic.

**How circular is it?** Partly, and the data cannot separate the two directions:
- Density brings shops: residential development shapes local retail ([CEPR DP16371, Montevideo](https://repec.cepr.org/repec/cpr/ceprdp/DP16371.pdf)), and amenities respond to who lives in an area ([Amsterdam, NBER 32304](https://nber.org/system/files/working_papers/w32304/w32304.pdf)).
- Shops also raise demand to live nearby, but modestly. House prices within half a mile of a new Walmart rose 2–3% ([Pope & Pope 2015](https://econpapers.repec.org/RePEc:eee:juecon:v:87:y:2015:i:c:p:1-13), as [reported by ABC News](https://www.goodmorningamerica.com/news/story/economists-find-walmart-stores-increase-nearby-home-prices-16560451)). In New York, some kinds of retail raise prices and others lower them ([Ghorbani & Meltzer 2024](https://ideas.repec.org/a/oup/jecgeo/v24y2024i2p193-218..html)).

So the amenity figure should be read as a consistency check: "places with this many amenities usually carry this much GFA". It does not show that adding shops creates that GFA.

## 4. Lever sizes

Predicted change in GFA for hexagons in the outer half of each city with no train or metro station within 2 km (21,977 hexagons; median, and the middle half in brackets).

| Change | Amenities held fixed | Amenities left out of the model |
|---|---|---|
| Metro station at 400 m | +4% (+2 to +5%) | +17% (+13 to +20%) |
| Train station at 400 m | 0% (−2 to +1%) | +9% (+5 to +14%) |
| Tram stop at 400 m | +2% (−2 to +5%) | +6% (+4 to +8%) |
| Street layout, lower to upper quarter | +8% (+3 to +14%) | +16% (+10 to +25%) |
| Main roads, lower to upper quarter | −7% (−11 to −4%) | −2% (−6 to 0%) |
| Amenities doubled | +10% (+7 to +15%) | – |
| Amenities, lower to upper quarter | +37% (+30 to +46%) | – |

- **A station and its amenities cannot be tested separately.** Most of what a station goes with in existing cities runs through the shops and services around it. If a user adds a station and leaves amenities unchanged, the tool shows only the small remainder.
- **More main road goes with slightly less GFA** once surroundings and amenities are known. One possible reason is that heavy roads take up land.

## 5. Do the levers hold up against real change? Kuala Lumpur, 2016–2023

Test: did GFA grow faster around new stations than in similar places without one? Data: [Google Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal/), June 2016 and June 2023. New stations: the [MRT Kajang line](https://en.wikipedia.org/wiki/Kajang_line) (December 2016 and July 2017) and the [LRT extensions](https://www.thestar.com.my/news/nation/2016/06/30/new-lrt-line-from-putra-heights-begins-today/) (completed June 2016). Hexagons within 800 m are compared with hexagons more than 2 km from any station, of similar 2016 density and distance to the centre.

| Hexagons near | Number | Extra GFA growth, 2016–2023 | 95% range |
|---|---|---|---|
| **New stations** | 565 | **+0.1%** | −5% to +5% |
| – with little built in 2016 | 188 | +13% | −5% to +33% |
| – already built up in 2016 | 377 | −1% | −6% to +4% |
| Older stations | 611 | −7% | −18% to +5% |
| Stations opened 2022–23 | 159 | +6% | −3% to +17% |
| Planned stations not open by 2023 | 142 | −7% | −13% to 0% |

- **No extra growth on average** six to seven years after opening. The effect may need longer, and part of it may have come before 2016, when the lines were already under construction.
- **On land with little built, the direction fits** the model's +13 to +17%, but the range includes zero. This is the case closest to a new neighbourhood.
- **The data can see change:** around Tun Razak Exchange, built since 2016, GFA per hectare went from 560–6,900 m² to 11,000–24,200 m².

This matches the evidence elsewhere: little change within five years around new Los Angeles stations ([Cityscape](https://www.huduser.gov/Portal/periodicals/cityscpe/vol20num1/ch8.pdf)), and effects that grow over time in São Paulo ([IDB](https://publications.iadb.org/publications/english/document/Infrastructure-Imprint-Metro-Proximity-and-Property.pdf)).

## 6. What this means for project testing

1. **Baseline GFA from the surroundings:** ready to use, with the errors above.
2. **Amenity and street inputs:** usable as a consistency check of the brief against existing places.
3. **Station uplift:** not confirmed. Show it as a possible effect on undeveloped land over ten years or more, not as GFA the station will deliver.
4. **Stations and amenities should be entered together.** A station without a matching amenity programme will show almost no uplift.
