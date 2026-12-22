# From building height to floors: metres per floor measured in every city

**22 December 2026, in use since methodology v1.8.** Where the map gives a building's height but not its number of floors, observed GFA needs a figure for metres per floor. Until v1.7 that was 3 m everywhere, or 4 m for workplaces. It is now measured in each city.

**How the sources were read.** P = paper read in full. A = abstract only. D = the provider's own documentation. Points marked *(our reading)* are ours.

*Since v1.9, buildings mapped in parts are counted differently, which brings New York closer to its records ([towers and stepped buildings](building_parts.md)). The figures below are those of v1.8.*

## Short answer

1. **Floor heights differ a lot between cities:** 2.9 m per floor for homes in London and Rome, 3.4 m in New York, 3.6 m in Tokyo and 4.0 m in Dubai. Workplaces take 3.4 to 4.9 m.
2. **The new figures are clearly better.** In parts of each city that were not used for measuring, the typical error falls from 13.6% to 10.1%.
3. **Observed GFA falls by about 10% in New York, São Paulo and the Dutch cities,** and by 4% or less elsewhere. London and Rome rise by 2%.
4. **New York is still 23% above the city's own records,** down from 37%. The pattern was right and stays right.
5. **The effects of the variables do not change,** and accuracy barely does (17.7% typical error on the map, 17.5% before). A masterplan's GFA in m² does change: it follows the level of its city.

## 1. What was wrong

Observed GFA is building outline × floors. In New York, 82% of floor area belongs to buildings with a recorded height but no floor count. Dividing those heights by 3 m gave a total [a third above the city's own records](zoning_new_york.md).

Research does not support one figure for all cities:

- There is [no consensus on the right figure](https://scispace.com/papers/comparison-of-precise-and-approximated-building-height-3nb8betv); 3 m and 4 m are both in common use. On 1.64 million buildings in Tokyo, 3.56 m fits best overall: 3.0–3.4 m in districts of taller housing, 3.5–3.9 m in districts of houses, and more than 4 m in commercial and industrial districts (P).
- In a survey of Tokyo, homes take 3.3–3.6 m, offices 4.1 m and [shops 4.4 m](https://scispace.com/papers/optimal-floor-height-to-estimate-building-height-from-the-rtayz2aoh51d) (A).
- Floor heights [differ between functions, cities and periods](https://scispace.com/papers/four-seasonal-composite-sentinel-2-images-for-the-large-5917p8ygqm) (A).

## 2. How it is done, step by step

**Step 1 – Find the buildings that can teach us.** In every city, some buildings have both a counted number of floors and a height. About 575,000 can be used in all, from more than 400,000 in Tokyo to only a handful in Riyadh, Nairobi and Prague.

**Step 2 – Leave out heights that nobody measured.** Some people type in floors × 3 instead of measuring, which would only confirm the 3 m. We leave out:
- heights in whole or half metres;
- heights that are the same multiple of the floors in more than 3% of a city's buildings;
- heights that Microsoft estimated from images;
- sheds, garages and glasshouses, which always count as one floor;
- anything below 2 m or above 8 m per floor, which is almost always a mistake.

**Step 3 – Divide, by city and by group.** For homes (and buildings of unknown use) and for workplaces separately:

> metres per floor = sum of (outline × height) ÷ sum of (outline × floors)

Large buildings therefore count for more, as they do in GFA. This is a *ratio estimate*, the standard way to get a total right. The figure includes the roof and tall ground floors, because the recorded heights do too.

*Example with two invented buildings.* A house of 100 m² is 9 m tall with 2 floors. A block of 1,000 m² is 32 m tall with 10 floors. (100 × 9 + 1,000 × 32) ÷ (100 × 2 + 1,000 × 10) = 32,900 ÷ 10,200 = 3.2 m per floor.

**Step 4 – Allow for cities with few buildings.** Every figure has a margin of error, taken from how much it varies between areas of about 5 km². A city keeps its own figure as far as it is precise, and moves towards the average of all cities as far as it is not. This is [random-effects meta-analysis](https://scispace.com/papers/fixed-and-random-effects-models-in-meta-analysis-16tuok7pc2), the usual way to combine studies of different size (A). Riyadh, Nairobi, Prague and Kuala Lumpur have too few buildings and get the average.

**Step 5 – Apply it.** Floors = height ÷ the city's figure, and at least 1. A counted number of floors always goes first. Buildings with neither are still estimated by the second model, which has learned again from the corrected floors.

**The figures in use** (`pipeline/floor_heights.csv`):

| City | Buildings used | Homes: measured | **Homes: in use** | Workplaces: measured | **Workplaces: in use** | Observed GFA against v1.7 |
|---|---|---|---|---|---|---|
| London | 34,500 | 2.91 ± 0.04 | **2.92** | 3.41 ± 0.14 | **3.42** | +2% |
| Rome | 5,664 | 2.92 ± 0.06 | **2.92** | 3.40 ± 0.15 | **3.42** | +2% |
| Seoul | 3,338 | 3.18 ± 0.14 | **3.19** | 4.56 ± 0.29 | **4.53** | −1% |
| Sydney | 6,476 | 3.20 ± 0.10 | **3.21** | 3.49 ± 0.20 | **3.51** | −3% |
| Singapore | 85 | 3.36 ± 0.39 | **3.37** | 5.61 ± 1.11 | **4.88** | −2% |
| New York | 18,384 | 3.39 ± 0.09 | **3.39** | 4.45 ± 0.16 | **4.44** | −10% |
| Dutch cities | 94,898 | 3.40 ± 0.06 | **3.40** | 3.92 ± 0.10 | **3.92** | −8% to −12% |
| São Paulo | 1,179 | 3.42 ± 0.33 | **3.41** | 4.09 ± 0.36 | **4.10** | −10% |
| Tokyo | 410,051 | 3.63 ± 0.05 | **3.63** | 4.75 ± 0.10 | **4.75** | −4% |
| Manila | 527 | 3.79 ± 0.15 | **3.77** | 4.26 ± 0.27 | **4.25** | −3% |
| Dubai | 155 | 3.99 ± 0.16 | **3.96** | too few | **4.12** | −1% |
| Kuala Lumpur | 36 | too few | **3.38** | too few | **4.12** | −1% |
| Riyadh | 1 | too few | **3.38** | too few | **4.12** | −1% |
| Prague | 3 | too few | **3.38** | too few | **4.12** | −1% |
| Nairobi | 2 | too few | **3.38** | too few | **4.12** | 0% |

"Measured" is the city's own figure with its 95% margin; "in use" is after step 4. The last column also includes the estimated floors, which were learned again.

## 3. Does it work?

**Areas not used for measuring.** Each figure was measured in one half of a city's areas and tried in the other half:

| Rule | Typical error, 9 ha hexagon (average of nine cities) |
|---|---|
| Before: 3 m, workplaces 4 m | 13.6% |
| One figure per city | 11.5% |
| **Homes and workplaces per city (in use)** | **10.1%** |
| Also by height of the building | 9.8% |
| Also by height and size | 9.2% |
| A fixed part for roof and ground floor, plus metres per floor | 11.9% |

- **Seven of nine cities improve.** São Paulo (10% to 17%) and Seoul (7% to 9%) get worse for a typical place, although their total comes closer to the counted one.
- **Finer rules gain less than one point,** so the simple one is used.
- **A separate roof does not help.** [Usui 2022](https://scispace.com/papers/comparison-of-precise-and-approximated-building-height-3nb8betv) also splits height into a fixed part (roof, tall ground floor) and a part per floor (P). It works better in the Dutch cities (11% instead of 13%) and slightly better in New York, but worse in the other seven cities. It was not adopted.

**Tokyo against the published study.** The formula of [Usui 2022](https://scispace.com/papers/comparison-of-precise-and-approximated-building-height-3nb8betv), applied to our 410,051 Tokyo buildings, gives the same 3.56 m per floor as the paper (P). The pattern is the same too:

| Our Tokyo buildings | Paper's formula | Our formula |
|---|---|---|
| Homes, 1–3 floors | 3.58 m | 3.79 m |
| Homes, 4–14 floors | 3.29 m | 3.45 m |
| Workplaces | 4.27 m | 4.75 m |
| All | 3.56 m | 3.84 m |

- **Why our figure is higher:** the paper looks for the figure that predicts *heights* best. We need the one that gives the right *floor area*, so large buildings count for more. With 3.56 m, the floor area of these buildings would come out 8% too high.
- **Not fully independent:** the heights on the open map may come from the same national survey as the paper's *(our reading)*. Its floor counts come from the city government.
- **The study is about one city,** and says itself that others need checking.

**São Paulo against a laser survey.** In 49 buildings with counted floors, the city's [public laser survey](https://registry.opendata.aws/pmsp-lidar/) measures 4.0 m per floor, homes and workplaces together. One of our floors used to take 3.4 m of that laser height and now takes 3.8 m. That supports the correction, but the sample is small.

**New York against the city's own records.** The total for ~70 ha sites was 37% above the property records and is now 23% above. In the densest tenth of sites it was 35% above and is now 22%. The pattern was already right and stays so (typical difference 14% once the totals are equal, correlation 0.97). None of the other rules in the table above does better than 16% (building by building, where the rule in use gives 20%). What remains is probably attics, roofs, garages and floor area the city does not count; New York calls its own figure a [rough estimate](https://data.cityofnewyork.us/resource/64uk-42ks) (D).

**The Dutch cities against registered floor area.** Every home and workplace there has a registered usable area (in the national [register of addresses and buildings](https://service.pdok.nl/lv/bag/wfs/v2_0?request=GetCapabilities&service=WFS)), which is smaller than gross area:

| Usable ÷ gross floor area | Before | Now |
|---|---|---|
| Homes | 0.67 | 0.77 |
| Industry | 0.79 | 0.79 |
| Other workplaces | 0.66 | 0.72 |

One Dutch municipality [assumes 0.75 to 0.85](https://gemeenteraad.bloemendaal.nl/Documenten/03-Definitief-rapport-Herijken-afkoopsom-sociale-woningbouw-Bloemendaal-bijlagen-2019006982.pdf) for homes (read from a search summary). The new figures fall inside that range and the old ones did not. They also follow the register slightly better from place to place (5.6% against 6.0% typical difference per 70 ha).

**Since v2.0** the Dutch cities use heights from the open map instead of the 3D BAG, like every other city ([why and what it costs](cities_v20.md)). The next paragraph describes v1.8 and v1.9.

**What changed for the Dutch cities.** Their floor counts came from the 3D BAG. Those are [estimates by a model](https://scispace.com/papers/inferring-the-number-of-floors-for-residential-buildings-k9o8dmdj) (A), and give 20% more floor area than the floors people counted on the same buildings. Attics are the likely reason *(our reading)*: OpenStreetMap [does not count floors inside the roof](https://wiki.openstreetmap.org/wiki/Key:building:levels) (D). All cities now follow that definition. Industry keeps 6 m per floor, which the register confirms.

## 4. What it changes

**Levels change, patterns do not.** Every prediction is scaled to its own city's total, so observed and predicted GFA move together.

| | v1.7 | v1.8 |
|---|---|---|
| Typical error of a 70 ha site, city map | 17.5% | 17.7% |
| The same, masterplan | 18.5% | 18.8% |
| A metro station at 400 m (masterplan) | +12.0% | +12.1% |
| Being a centre (masterplan, average) | +25.4% | +25.6% |

- **Accuracy is slightly lower because of The Hague and Utrecht** (16% to 18% and 11% to 12% on the map). Leaving attics out makes The Hague fit the register slightly less well (13% typical difference, 12% before). Amsterdam is unchanged; Rotterdam and Utrecht fit better. We kept one rule for all cities.
- **For a masterplan,** the same site and the same plan now give about 10% less GFA in New York, São Paulo or a Dutch city, and about the same as before in Dubai, Riyadh and Kuala Lumpur.

## 5. What remains uncertain

- **A single building can still be wrong.** Dividing height by a fixed figure gets [fewer than 70% of Dutch homes exactly right](https://scispace.com/papers/inferring-the-number-of-floors-for-residential-buildings-k9o8dmdj) (A). Over a hexagon or a site the errors largely cancel.
- **The use of most buildings is unknown,** so many workplaces are still converted as if they were homes.
- **Attics are left out,** so homes with a lived-in attic have somewhat more floor area than shown.
- **São Paulo's level is uncertain** by about 10%. The city's tax register held [547 million m² of floor area in 2021](https://prefeitura.sp.gov.br/w/noticia/mais-de-65-da-area-construida-na-cidade-tem-uso-residencial) (read from a search summary; the page cannot be opened from here), but it covers a different area than our map.

Code: `pipeline/s10_floor_model.py` (step `heights`), `pipeline/checks/floor_height.py`.
