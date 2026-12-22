# São Paulo and Nairobi, limits on the levers, and better floor heights – methodology v1.2

*December 2026 · follows the [v1.1 review](model_review_v11.md) · model trained on eighteen cities*

## In short

- **São Paulo and Nairobi are in,** the first cities in Latin America and Africa. Predicted blind, a 70 ha site is typically 13% off in São Paulo and 19% in Nairobi, better than copying the surroundings (14% and 23%).
- **Average accuracy is unchanged at 17%.** The new cities show that the model travels. They do not make it more accurate elsewhere.
- **It is as accurate at the edge of a city as near its centre** (17%), as long as there is something built around the site.
- **Observed GFA holds up against independent measurements:** 7% typical error against a laser survey in São Paulo, 20% against a published study in Nairobi.
- **Lever effects now have limits.** A metro station, better streets and twice the amenities together add 18% GFA, instead of 27%.
- **A gap between observed and predicted GFA does not reliably foretell growth.**

## 1. Why these two cities

The aim was to add the two cities that would test the model hardest and fill its largest gaps.

| | São Paulo | Nairobi |
|---|---|---|
| Gap it fills | No city in Latin America | No city in Africa |
| What is new for the model | Several competing centres, a very large tower stock, land rules that cap floor area | No metro, informal settlements next to high-rise tenements, amenity data are thin |
| Independent check of observed GFA | The city's [public laser survey](https://registry.opendata.aws/pmsp-lidar/) | [Published building volumes for 2004 and 2015](https://zenodo.org/records/3948449) |
| Other use | A [before-and-after study](https://scispace.com/papers/infrastructures-imprint-metro-proximity-and-property-kn905bpr3wdr) of metro Line 5 | A test of whether a gap foretells growth |

Nairobi is also a stand-in for places with hardly any building data, which matters for a practice working worldwide.

| | São Paulo | Nairobi |
|---|---|---|
| Study area | Urban centre within 25 km of the centre, 1,544 km² | Whole urban centre, 566 km² |
| Building outlines (Overture) | 4,561,853 | 1,151,175 |
| Amenities counted | 288,665 | 17,281 |
| Floors: counted / from recorded heights / estimated (share of floor area) | 3% / 46% / 51% | 11% / 0% / 88% from Google heights |

## 2. Accuracy

### The blind test

Each city was first predicted by a model that had learned nothing from it. The list of drivers was fixed before the two cities were added, so this is the cleanest test so far.

| Typical error / R², 70 ha site | Copying the surroundings | **Blind prediction** | After training on the city |
|---|---|---|---|
| São Paulo | 14% / 0.65 | **13% / 0.75** | 13% / 0.76 |
| Nairobi | 23% / 0.70 | **19% / 0.77** | 19% / 0.78 |

- **The model travels.** On two new continents, the blind prediction beats copying the surroundings at every scale, and is almost as good as after training on the city.
- **The test covers where floor area sits within a city, not how much there is.** Each city's total is set to its observed total.
- **São Paulo looks easy partly because half of its floors are estimated.** Estimated floors flatten real differences (section 4).

### All eighteen cities

| Typical error / R², average of the cities | 9 ha hexagon | 70 ha site | 5 km² area |
|---|---|---|---|
| **Model v1.2** | 28% / 0.49 | **17% / 0.70** | 12% / 0.79 |
| City never seen | 29% / 0.48 | 17% / 0.69 | – |
| Without amenities | 30% / 0.43 | 19% / 0.64 | 14% / 0.72 |
| Copying the surroundings | 31% / 0.34 | 20% / 0.58 | 15% / 0.66 |

**Two more cities did not make the model more accurate elsewhere.** In the sixteen earlier cities, the error of a 70 ha site is 17.0%, against 17.1% in v1.1, and part of that tiny change comes from the new floor heights. What the two cities add is evidence that the model works in unfamiliar places. More data of the same kind will not raise accuracy much.

| 70 ha site | Error | | Error | | Error |
|---|---|---|---|---|---|
| Utrecht | 12% | Tokyo | 15% | Sydney | 18% |
| São Paulo | 13% | Rotterdam | 15% | Nairobi | 19% |
| London | 13% | Rome | 15% | Prague | 22% |
| The Hague | 14% | Riyadh | 16% | Dubai | 22% |
| Manila | 14% | Singapore | 16% | Kuala Lumpur | 23% |
| New York | 15% | Amsterdam | 17% | Seoul | 25% |

**Riyadh is the one city where the model does no better than copying the surroundings** (16% against 15%). Its amenity data are thin and nearly all its floors are estimated.

### At the edge of the city

The practice always plans at the edge, so this version tests it separately. Each city's 70 ha sites are split into three equal groups by distance to the centre.

| 70 ha site, average of the cities | Near the centre | In between | At the edge |
|---|---|---|---|
| **Typical error** | 17% | 16% | **17%** |
| Typical error in a city never seen | 17% | 17% | 18% |
| Copying the surroundings | 21% | 20% | 20% |
| Predicted total against observed | 100% | 100% | 99% |
| R² | 0.70 | 0.56 | 0.46 |

- **The model is as accurate at the edge as near the centre,** and does not lean high or low there.
- **It tells edge sites apart less well** (lower R²). Densities differ less there, so there is less to explain.
- **At the edge it does not beat copying the surroundings in four cities:** The Hague (18% against 14%), Kuala Lumpur (22% against 21%), Rotterdam and Riyadh (no difference).
- **"Edge" means the outer third of what is built today.** A site beyond the last buildings has almost no built surroundings to start from. That case is still untested, and any figure for such a site should be read with more care.

## 3. Is observed GFA right?

The model learns from observed GFA, so its quality matters as much as the model's.

| Check, after giving both sides the same total | Typical error | Correlation |
|---|---|---|
| São Paulo, 53 areas of about 0.3 km², laser survey | 7% | 0.96 |
| Nairobi, 455 sites of 70 ha, published study for 2015 | 20% | 0.93 |

- **The levels are right too:** one of our floors equals 3.4 m of measured height in São Paulo and 3.3 m in Nairobi.
- **Towers hold up in São Paulo:** buildings above 40 m keep 94% of their measured height.
- **Nairobi's difference is partly real,** because the city has built since 2015.

Run with `pipeline/checks/ground_truth.py`.

## 4. Two changes to how floors are set

1. **Offices, shops, industry, schools and hospitals: recorded height ÷ 4 m** instead of 3 m. A Tokyo survey finds [4.1 m for offices and 4.4 m for shops](https://scispace.com/papers/optimal-floor-height-to-estimate-building-height-from-the-rtayz2aoh51d), and our own data agree. Observed GFA based on recorded data falls by about 2% in London, New York and Sydney, more in office districts.
2. **Cities with hardly any recorded floors: Google's height ÷ 4 m** instead of our floor model. Tested on four cities, each hidden in turn, the typical error of a 70 ha site falls from 22% to 14%. Only Nairobi uses it today. Google covers [Africa, South and South-East Asia, Latin America and the Caribbean](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1), so it does not help Riyadh or Dubai.

**The floor estimates as a whole**, tested on thirteen city sets by hiding whole areas (`pipeline/checks/floor_model.py`):

| Typical error of floor area | 10 ha hexagon | 70 ha site |
|---|---|---|
| Satellite heights alone (GHSL) | 49% | 45% |
| Estimate, city not in the training | 31% | 28% |
| **Estimate, as used** | **17%** | **15%** |

- **Towers are still too low:** 58% of the floor area above 12 floors is captured.
- **Estimated floors flatten real differences:** between hexagons they vary about 75% as much as real floors do (Dubai 45%). Effects measured in cities with few recorded floors are therefore likely understated.

## 5. Limits on the lever effects

Each lever's effect is now kept within what published before-and-after studies support ([evidence and sources](lever_evidence_v12.md)).

| Lever, for a site without a station within 2 km | What the model says | **Within the limits** |
|---|---|---|
| Metro station at 400 m | +4% | **+4%** |
| Train station at 400 m | 0% | **0%** |
| Better street layout | +9% | **+9%** |
| More main roads | –7% | **–5%** |
| Amenities doubled | +11% | **+5%** |
| Metro, streets and amenities together | +27% | **+18%** |

The limits are for the site tool, once it is built. They do not change the maps.

## 6. Does a gap foretell growth?

Not reliably. In Nairobi, places the model expected to be denser in 2004 did grow slightly more by 2015 than equally dense places, but the effect is too uncertain to rely on (elasticity 0.13, standard error 0.07, from 57 areas). A gap is a reason to look closer, not a forecast.

## 7. Limits

- São Paulo, like Tokyo, New York, Seoul and Manila, stops 25 km from the centre, so its outer edge is not covered.
- Nairobi's heights all come from satellite images, and its amenity data are thin.
- In Nairobi, informal settlements close to the centre stay low because [insecure land rights hold back redevelopment](https://scispace.com/papers/building-the-city-from-slums-to-a-modern-metropolis-4t2pwl2nwz). The model does not know about land rights and will read such places as below their potential.
- Land rules and heritage are still not in the model.
