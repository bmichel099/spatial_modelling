# Twelve cities and main roads – methodology v0.8

21 December 2026 · follows [accuracy review 2](accuracy_review_v2.md) · model v0.8, trained on twelve cities

> **Correction (v0.9):** the errors below for 70 ha sites and 5 km² areas are too low, because the surroundings used for the prediction included part of the site itself. Corrected figures are in [the v0.9 write-up](amenities_and_split_v09.md), section 2.

## 1. What changed

- **Four cities added:** Sydney, Tokyo, New York and Prague. The model is now trained on twelve cities in five world regions: Europe (four Dutch cities, London, Prague), the Gulf (Dubai, Riyadh), Asia (Kuala Lumpur, Tokyo), Australia (Sydney) and North America (New York).
- **Main-road density adopted** as a driver, with two measures: length of trunk, primary and secondary roads per km² within 800 m, and distance to the nearest one (capped at 5 km). Both come from Overture roads, so they cost no extra data. In Stream B they follow from the road layout the user enters. Script: `pipeline/s15_main_roads.py`.
- **Public-transport stops classified more carefully** (`pipeline/s04b_transit_modes.py`, applied to every city):
  - a station serving several modes now counts for each of them. Before, an interchange such as Amsterdam Amstel counted only as a metro station;
  - light rail that runs mostly on streets counts as tram, and segregated light rail as metro. "On streets" means at grade, within 12 m of a road centreline, with no metro track within 150 m. Re-classed: Sydney's light rail (124 stop points), Tokyo's Toden Arakawa and Tokyu Setagaya lines (34), New Jersey's Hudson–Bergen line (21), Utrecht's sneltram and RandstadRail (50).
- **A new accuracy measure:** each city is also scored by a model trained on *all other* cities. That is what a new city gets from the tool; before, "unseen" meant trained on the Dutch cities only.
- **The map loads one city at a time** (largest file 4.9 MB, London), so adding cities does not slow the first view.

## 2. The new cities

| | Prague | Sydney | Tokyo | New York |
|---|---|---|---|---|
| Study area | GHSL urban centre, 261 km² | GHSL urban centre, 1,401 km² | Urban centre within 25 km of Tokyo Station: 1,626 km² (of 5,005 km²) | Urban centre within 25 km of Midtown Manhattan: 1,619 km² (of 2,893 km²) |
| Built sites (≈9 ha) | 1,887 | 8,751 | 14,763 | 11,490 |
| Streets (Overture road segments) | 75,686 | 245,797 | 808,097 | 408,283 |
| Stop points: train / metro / tram / bus | 59 / 206 / 1,351 / 4,285 | 142 / 367 / 134 / 20,505 | 624 / 1,687 / 138 / 25,745 | 144 / 2,896 / 25 / 21,973 |
| Building footprints (Overture) | 190,642 | 1,065,201 | 4,171,715 | 1,852,813 |
| Storeys from floor counts / measured heights / GHSL heights (share of floor area) | 73% / 2% / 25% | 13% / 47% / 41% | 19% / 3% / 78% | 9% / 83% / 8% |
| Median density of built sites (FSI) | 0.46 | 0.34 | 1.23 | 0.54 |

- **"Actual" density** uses the footprint method of [accuracy review 1](accuracy_review_v1.md): Overture footprints × storeys, with storeys from floor counts, else measured height ÷ 3 m, else the [GHSL](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_H) average net building height ÷ 3 m. New York's footprints almost all carry measured heights; Tokyo's mostly rely on GHSL heights.
- **Tokyo and New York are clipped to 25 km from the centre.** Their urban centres are two to three times larger. Tokyo's street network alone took 3.5 hours of computing (325,000 junctions, 487,000 street segments for the angular analysis), against about 35 minutes for London.
- **Tokyo's street grid is unlike any other city's:** a median of 185 junctions within 800 m, against about 70 in London and New York. 6% of Tokyo sites fall outside the range of junction density seen in the other cities.
- **Pipeline changes for large cities** (`pipeline/s05_network.py`), giving identical values (checked on Prague: 71 of 71 measures unchanged):
  - only streets within 1 km of the study area are computed; the rest of the 3 km buffer still carries routes;
  - the junction-based and segment-based measures can run as two processes.

## 3. Accuracy

R² of log FSI for single 9 ha sites; "seen" = 2 km spatial-block cross-validation; "unseen" = a model that never saw the city, with the city's level set from its own data. Site errors are the median error of the expected total floor space, from the out-of-fold predictions.

| City | Built sites | Seen | Unseen: trained on all other cities | Unseen: trained on Dutch cities only | Within typical–achievable range | Error, 10 ha site | Error, 70 ha site (share within ±25%) | Error, 5 km² |
|---|---|---|---|---|---|---|---|---|
| Amsterdam | 2,288 | 0.41 | 0.40 | 0.39 | 43% | 30% | 15% (69%) | 8% |
| Rotterdam | 2,719 | 0.36 | 0.34 | 0.35 | 46% | 33% | 24% (54%) | 13% |
| The Hague | 2,504 | 0.37 | 0.37 | 0.32 | 51% | 24% | 14% (78%) | 6% |
| Utrecht | 994 | 0.30 | 0.31 | 0.31 | 47% | 27% | 13% (73%) | 8% |
| London | 14,370 | 0.59 | 0.58 | 0.50 | 55% | 26% | 17% (67%) | 9% |
| **Prague** | 1,887 | 0.36 | 0.36 | 0.32 | 33% | 42% | 26% (49%) | 11% |
| Dubai | 6,570 | 0.41 | 0.40 | 0.32 | 36% | 36% | 23% (55%) | 10% |
| Riyadh | 8,865 | 0.51 | 0.48 | 0.42 | 48% | 27% | 16% (67%) | 8% |
| Kuala Lumpur | 9,165 | 0.32 | 0.31 | 0.23 | 37% | 39% | 23% (54%) | 10% |
| **Tokyo** | 14,763 | 0.58 | 0.56 | 0.45 | 58% | 24% | 17% (67%) | 9% |
| **Sydney** | 8,751 | 0.49 | 0.48 | 0.35 | 51% | 32% | 22% (55%) | 11% |
| **New York** | 11,490 | 0.71 | 0.69 | 0.58 | 57% | 27% | 20% (62%) | 11% |

Across all twelve cities, 50% of sites fall inside their typical–achievable range, as designed; the median error for a 70 ha site is 18% (13–26% by city).

- **New York is the best-predicted city (0.71),** then London and Tokyo (0.58–0.59). New York is also the city with the most measured heights (92% of floor area), so its "actual" density is the most reliable of the footprint cities.
- **Tokyo's score may be flattered,** as Riyadh's is: 78% of its floor area uses smooth GHSL heights (section 6).
- **Prague is the hardest new city** (0.36; 26% error at 70 ha), at the level of the Dutch cities. Its historic core is mostly within range (24 of 36 judged sites within 1.2 km of the Old Town Square).
- **A city the model has never seen is predicted almost as well as one it has:** for the four new cities, the unseen score is 0.00–0.02 below the seen score. "Unseen" still uses the density of the city's own surrounding areas, which the tool measures for any city.

**What drives expected density (share of attributions, all twelve cities):**

| Group | Share | Largest drivers |
|---|---|---|
| Surroundings | 52% | Density of the surrounding area (0.6–1.4 km) |
| Street layout | 21% | Local street integration 8.7%, junction density 4.0%, city-scale choice 3.9%, distance to a main road 2.4%, main roads within 800 m 1.7% |
| Public transport | 12% | Stops within 800 m 4.1%, distance to metro 3.6%, to a train station 3.5%, to a tram stop 0.8% |
| Amenities and constraints | 11% | Distance to a park 4.3%, to a motorway 3.8%, to water 3.4% |
| Centre and car access | 4% | Jobs reachable by car 2.1%, distance to centre 1.0% |

By city, public transport ranks highest in New York (distance to metro 5.1%) and Tokyo (distance to a train station 4.4%), and trams in Prague (5.9%). These are associations learned from existing cities, not proven effects of building a station.

## 4. Does the model still improve as cities are added?

For each city, a model is trained on k of the other eleven cities (up to four random combinations per k) and scored on the held-out city (R² of log FSI at res 9, city level removed). Script: `pipeline/diagnostics/learning_curve.py`.

| Training cities | 1 | 2 | 3 | 4 | 6 | 8 | 11 |
|---|---|---|---|---|---|---|---|
| Mean R², 12 held-out cities | 0.32 | 0.39 | 0.41 | 0.43 | 0.44 | 0.44 | 0.44 |
| The 8 earlier cities | – | – | – | – | 0.40 | – | 0.41 |
| The 4 new cities | 0.40 | 0.46 | 0.48 | 0.51 | 0.51 | 0.52 | 0.52 |

**Does a training city from the same region matter?** Each city scored by a model trained on all other cities, and by one trained only on cities outside its region:

| City (region) | All other cities | Outside its region only | Difference |
|---|---|---|---|
| Amsterdam (Europe) | 0.41 | 0.39 | −0.02 |
| The Hague (Europe) | 0.37 | 0.34 | −0.03 |
| Rotterdam (Europe) | 0.38 | 0.35 | −0.03 |
| Utrecht (Europe) | 0.31 | 0.29 | −0.03 |
| London (Europe) | 0.58 | 0.57 | 0.00 |
| Prague (Europe) | 0.36 | 0.36 | 0.00 |
| Dubai (Gulf) | 0.40 | 0.39 | −0.01 |
| Riyadh (Gulf) | 0.48 | 0.45 | −0.03 |
| Kuala Lumpur (Asia) | 0.31 | 0.30 | 0.00 |
| Tokyo (Asia) | 0.56 | 0.56 | 0.00 |
| New York, Sydney | 0.69, 0.48 | no other city in the region | – |

- **Gains flatten after about four training cities;** the curve is flat from six to eleven.
- **The four new cities barely changed accuracy for the eight earlier ones** (0.40 with six others, 0.41 with all eleven).
- **A same-region city matters only for close twins:** the Dutch cities for each other, and Dubai for Riyadh (up to 0.03). London, Prague, Kuala Lumpur and Tokyo lose nothing without a city from their region, and New York and Sydney score well with none.
- **Implication:** with twelve cities in five regions, the model appears to transfer to a new city about as well as to a trained one. More cities are now worth adding mainly to *check* the tool in places unlike any covered so far (e.g. Chinese, South Asian, African or Latin American cities), rather than to raise accuracy in covered regions.

## 5. Main roads

Effect of the two main-road measures, R² of log FSI at res 9 (city level removed), mean over twelve cities. Script: `pipeline/diagnostics/main_roads_effect.py`.

| Drivers | Seen | Unseen (all other cities) |
|---|---|---|
| Without main roads | 0.452 | 0.438 |
| **v0.8, with main roads** | **0.456** | **0.444** |
| Cities improved | 9 of 12 (the others within 0.002) | 11 of 12 (Utrecht unchanged) |

A small but consistent gain, as in the eight-city test ([accuracy review 2](accuracy_review_v2.md), +0.005 to +0.007). Together the two measures carry 4.1% of the attributions. Their value for the tool is mainly as a lever: a masterplan's road hierarchy changes them directly.

## 6. Limitations

1. **Tokyo's and New York's outer edges are not covered** (25 km clip), although edges are where the practice works. Covering Tokyo's whole urban centre would take roughly three times the street-network computing; it can be done later in parts.
2. **Tokyo's "actual" density rests mainly on satellite heights** (78% of floor area), and its level could not be checked against official data from here:
   - the Tokyo Metropolitan Government's land-use survey reports a floor area ratio of 177.8% of building land for the 23 wards in 2011 ([Tokyo Metropolitan Government](https://www.toshiseibi.metro.tokyo.lg.jp/about/chousa/tochi_c/tochi_3)). That figure excludes roads and parks, so it is not comparable with the tool's gross density, and the survey's totals are not reachable from this environment;
   - in the Dutch check, the same method, with GHSL heights for 62% of floor area, ran 12% high against official data ([accuracy review 2](accuracy_review_v2.md)). Tokyo may run similarly high;
   - Japan's official 3D city model, [PLATEAU](https://www.mlit.go.jp/plateau/), is the natural check.
3. **GHSL alone would set very different levels:** in the new cities, density from GHSL volume alone is 1.5–2.6 times the footprint method's (medians of 1.5 ha cells: Prague 0.89 vs 0.48, Sydney 0.94 vs 0.36, Tokyo 1.92 vs 1.27, New York 1.16 vs 0.56). In the Netherlands GHSL ran 56% above official data. Footprints are therefore needed for any new city; GHSL alone is not enough to set its level.
4. **Stop classification has a few known errors:** in Sydney some light-rail stops next to train or metro stations (Central, Circular Quay) stay "metro"; in London one DLR station (Beckton Park) is counted as tram.
5. **Unchanged from earlier versions:** regulation, heritage and building era are not in the model; about half of site-to-site variation remains unexplained.
