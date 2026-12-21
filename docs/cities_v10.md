# Manila, Rome, Seoul and Singapore – methodology v1.0

21 December 2026 · follows [the v0.9 write-up](amenities_and_split_v09.md) · model v1.0, trained on sixteen cities

## 1. What changed

- **Four cities added:** Manila, Rome, Seoul and Singapore. The model now covers sixteen cities in five world regions.
- **A blind test.** Before the four cities entered the training data, they were predicted by a model trained on the twelve earlier cities only (section 3).
- **Better building heights where Google has data.** Kuala Lumpur, Singapore and Manila now use one method: building footprints with known floor counts, and Google's 4 m heights for the rest (section 4). This changes Kuala Lumpur's observed GFA.
- **Small corrections:** three stations of Manila's MRT-3 and one of London's DLR are kept as metro. The rule that separates trams from metro read them as street-level trams, because the map has no tunnel tag there.

The model itself is unchanged from v0.9: same drivers, same settings, one model for all cities.

## 2. The new cities

| | Manila | Rome | Seoul | Singapore |
|---|---|---|---|---|
| Study area | Urban centre within 25 km of the centre, 1,107 km² (of about 2,540 km²) | Whole urban centre, 510 km² | Urban centre within 25 km of City Hall, 1,394 km² (of about 2,350 km²) | Urban centre up to the national border, 437 km² |
| Building footprints (Overture) | 2,750,201 | 249,780 | 672,177 | 281,723 |
| Street segments (Overture) | 295,515 | 119,180 | 252,166 | 91,406 |
| Amenities counted | 149,596 | 101,027 | 156,765 | 69,626 |
| Storeys from floor counts / measured heights / satellite heights (share of floor area) | 19% / 0% / 81% (Google) | 20% / 47% / 33% (GHSL) | 52% / 1% / 47% (GHSL) | 54% / 2% / 44% (Google) |

- **Singapore** is one satellite urban centre together with Johor Bahru in Malaysia. The study area, and the jobs and residents reachable by car, stop at the border, because the two are separate property markets.
- **Seoul and Manila** are clipped to 25 km from the centre, like Tokyo and New York.

## 3. Accuracy

_Pending: filled in once the street networks of Manila and Seoul are computed._

## 4. Observed GFA: which satellite heights to trust

Most cities have floor counts for only part of their buildings. The rest need satellite heights, and the two free sources differ a lot. Checked building by building against known floor counts (`pipeline/diagnostics/building_height_check.py`; Seoul, Rome and Prague also use measured heights at 3 m per storey):

| Correlation with known floor counts (logs) | Buildings checked | GHSL (100 m average) | Google Open Buildings 2.5D (4 m) |
|---|---|---|---|
| Singapore | 32,760 | 0.17 | **0.87** |
| Kuala Lumpur | 41,992 | 0.33 | **0.81** |
| Manila | 31,275 | 0.48 | **0.77** |
| Seoul | 91,209 | 0.22 | not covered |
| Rome | 157,488 | 0.46 | not covered |
| Prague | 102,520 | 0.39 | not covered |

- **GHSL flattens the skyline.** In Singapore it gives 5.5 storeys to buildings that have 1–2, and 7.5 to buildings that have 20–30.
- **Google reads high,** by about a quarter in Kuala Lumpur and almost half in Singapore and Manila at 3 m per storey. The storey height is therefore set from each city's own buildings with known floor counts: 3.73 m in Kuala Lumpur, 4.35 m in Singapore, 4.43 m in Manila. The same rule applies wherever Google has data ([Africa, South and South-East Asia, Latin America and the Caribbean](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1)).
- **Effect in Kuala Lumpur:** the observed floor area ratio around KLCC rises from 2.8 to 5.3 and at the TRX towers from 2.0 to 4.7, because Google's own footprints miss much of the towers and its heights stop at 100 m. Kuala Lumpur's total falls by 11%.
- **Not fixed:** Riyadh, Tokyo, Seoul and partly Dubai still lean on GHSL. Their observed GFA is smoother than reality, which also flatters their accuracy. A newer global height map, [TEMPO](https://arxiv.org/abs/2511.12104) by Microsoft (100 m release for the end of 2023), is a candidate; its data licence still has to be checked.

**Plausibility of the overall level.** Observed GFA per resident ([GHS-POP](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php) 2020):

| Manila | Seoul | London | Singapore | Rome | New York | Prague | Kuala Lumpur | Tokyo |
|---|---|---|---|---|---|---|---|---|
| 27 m² | 71 m² | 71 m² | 85 m² | 89 m² | 95 m² | 103 m² | 105 m² | 118 m² |

- **Seoul looks right:** official statistics give [1,997 million m² for the whole capital region](https://eiec.kdi.re.kr/policy/materialView.do?num=287574), about 77 m² per resident for roughly 26 million people.
- **Singapore's level is probably too high.** The Building and Construction Authority reports that [123 million m² was more than 43% of all GFA at the end of 2020](https://www1.bca.gov.sg/resources/past-articles/building-a-greener-future/), which implies about 285 million m². This method gives 497 million. Definitions may differ: car parks and open ground floors under housing blocks are counted here. The map compares places within a city, so this affects the level shown, not the pattern.
- Both official figures come from search results; the pages themselves could not be opened from the working environment.

## 5. Limits

- Seoul, Manila, Tokyo and New York stop 25 km from the centre, so their outer edges are not covered.
- Rome's and Seoul's historic areas and Seoul's greenbelt are regulated in ways no worldwide dataset describes.
- Amenity coverage differs by country, so amenities are only compared within a city.
