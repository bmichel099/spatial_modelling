# São Paulo and Nairobi, limits on the levers, and better floor heights – methodology v1.2

*December 2026 · follows the [v1.1 review](model_review_v11.md) · model trained on eighteen cities*

## In short

INSHORT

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

BLIND

ALLCITIES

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

LEVERS

## 6. Does a gap foretell growth?

Not reliably. In Nairobi, places the model expected to be denser in 2004 did grow slightly more by 2015 than equally dense places, but the effect is too uncertain to rely on (GROWTH). A gap is a reason to look closer, not a forecast.

## 7. Limits

- São Paulo, like Tokyo, New York, Seoul and Manila, stops 25 km from the centre, so its outer edge is not covered.
- Nairobi's heights all come from satellite images, and its amenity data are thin.
- In Nairobi, informal settlements close to the centre stay low because [insecure land rights hold back redevelopment](https://scispace.com/papers/building-the-city-from-slums-to-a-modern-metropolis-4t2pwl2nwz). The model does not know about land rights and will read such places as below their potential.
- Land rules and heritage are still not in the model.
