# Candidate study cities: what their records really contain

**Task 7d of the height model, stage 1, 25 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. This is a list to choose from: the user picks four or five cities, and one of them becomes the test city. **Nothing is fitted, no driver is added, and no model or map has changed.** *Decided afterwards: the model does not learn from study cities. The task ends with this list.*

**What we did not look at.** Land values and floors were never compared with each other, with the drivers or with the model, in any city. We read fields, years, coverage, licences and methods, and counted records. So this page does not use up a city as a test city.

**How the sources were read.** F = the data file or the provider's own page was opened. S = search result only: the statement stands in the summary of a page that could not be opened from here. All counts were made on 25 December 2026. This is a first look at the sources, not a check of the files.

## 1. The short answer

| City | Land value | Permitted height or floor area | Floors known | Year built known | Our sites covered* | Can we start? |
|---|---|---|---|---|---|---|
| **New York** | Real sales, 7,263 of them of vacant land (2016–2025). Prices in deeds since 2003. Tax value of every lot | Floor-area limit on 99.5% of lots | 99.7% | 99.9% | 46% | **Yes** |
| **Seoul** | Official price of every plot, every year since 1990 | Zoning map, and the floor-area ratio of each building. The limit of each zone still to be added | 98.8% | 94.6% | 56% | **After one map file** |
| **São Paulo** | Official value per m² in every property record, every year since 1995. Real sales since 2006 | Zoning map, not opened | In the register. How often is unknown | For 3.8 million properties in 2026 | 63% | **Only with files downloaded by hand** |
| **Tokyo** | Appraised price at 1,567 points, every year since 1983. Real sales, but only by district | Permitted floor-area ratio on every building | 90% | **Never** | 40% | **Yes** |
| **Houston** | Appraised value of nearly every plot, since 2005. Sale prices are secret | No zoning: the contrast to the others | Homes 100%, other buildings **11%** | 100% | 97% | **Yes** |
| **Sydney** | Official value of every property, on request only. Sales not for commercial use | Maximum floor space ratio and height | **None** | **None** | 100% | **No** |

*\* Share of the sites of about 70 ha of the [baseline](baseline.md) that lie inside the area the records cover: the five boroughs, the city of Seoul, the municipality of São Paulo, Tokyo's 23 wards, Harris County, New South Wales.*

1. **New York and Seoul have nearly everything:** floors, year, land value and limits. Seoul is better than expected: 116,909 buildings finished since 2006, and a land price for each plot in each year before.
2. **São Paulo should have it too, but the city's site refuses automated downloads.** So we could not check how often the number of floors is filled in.
3. **Tokyo has floors, limits and land prices, but no building age.** The field exists and is empty for all 159,631 buildings we sampled.
4. **Houston is the contrast without zoning.** Its weak point is the floors of buildings other than homes.
5. **Sydney lacks the basics.** No source gives the floors or the age of single buildings.

**Our suggestion:** learn from **New York, Seoul, São Paulo and Houston**, keep **Tokyo as the test city**, and leave Sydney out ([reasons](#3-what-we-suggest-and-why)).

## 2. What each city can answer

Stage 2 tests four changes. The fourth, a distance effect for each city, needs no local records and uses all 24 cities.

| Change | New York | Seoul | São Paulo | Tokyo | Houston |
|---|---|---|---|---|---|
| **a. New buildings** (last 20 years) | **Yes.** 37,049 lots built since 2006, floors on 97%, 1,721 with 10 floors or more | **Yes.** 116,909 buildings, floors on 96%, 13,017 with 10 floors or more | Likely: floors and year are fields of the register | Only roughly: buildings that are missing in the 2020–2022 edition and appear in 2023 or 2025 | **Yes** for homes. Others have a year (42,255 records since 2006), but floors would come from the recorded heights we already use |
| **b. Planning limit** | **Yes,** per lot. Limits at the time of building need older versions from a site we cannot reach | **Yes,** once the limits of the city's ordinance are added. Plot area known for 99.5% of new buildings | Zoning still to be opened | **Yes,** per building | No limit exists. That is the point of it |
| **c. Land value before the building** | **Mostly.** Prices in deeds since 2003, sales with land area since 2016, tax values for 2010/11–2018/19 and 2023–2027 | **Yes,** every year since 1990 | **In steps.** One file a year, but new values only four times: laws of 2009, 2013, 2021 and 2025 | Prices since 1983, but not which building came when | **Yes,** files since 2005 (eight years checked) |
| **Homes and offices apart** | Yes | Yes | Yes | Yes | Yes |

**How the land value is made** matters, because a value that is calculated from the limit would make the test partly prove itself:

| City | Made from | Does it contain the limit, or the distance to a station? |
|---|---|---|
| New York, sales | What was paid | **Not calculated from it.** The cleanest source of the six, with the caution below |
| New York, tax value | "Estimated full market land value, determined as if vacant and unimproved" (F). How it is split from the building is not described anywhere we looked | Unknown. We found before that it [follows what is built](zoning_new_york.md). Use it only as a check |
| Seoul | The price of the most similar standard plot in the same zoning district, times a table of ratios for 19 features of the land, such as use, road and slope (S) | **Zoning: yes, in part.** Closeness to an underground station is not among the features, a study says; railway above ground lowers the price, for noise (S) |
| São Paulo | A map of values per block face, set by law. The map of 2013 was based on about 180,000 real sales (S) | Unknown: no published method found |
| Tokyo, appraised | Two appraisers per point, then a national committee (S) | **Probably considered.** The permitted ratio and the station distance are listed with every point (F) |
| Houston | A rate per neighbourhood from sales, adjusted for size, shape, view and terrain. Where land sales are few, the value is split off from that of built plots (F) | **No.** There is no zoning. But where it is split off, it may follow the building |
| Sydney | A representative plot per area, valued from sales with the buildings taken out, at the most valuable *permitted* use (F) | **Zoning: yes** (F) |

**Seoul needs a second opinion.** A link between land value and height there counts as evidence only if it also shows with New York's real sales, and in Houston, where there is no limit to copy.

**Even a real price contains the limit, through the market.** Buyers pay more for a plot that may be built higher. Two studies, of 2,720 plots in New York and of more than 50,000 land leases in China, use exactly this to [measure how strict a limit is](zoning_new_york.md#4-what-research-says) (F). So wherever limits exist, the limit of the plot has to stand next to the land value when change c is tested, even if change b is not kept on its own.

## 3. What we suggest, and why

**Learn from New York, Seoul, São Paulo and Houston.** They cover three continents, strict and no zoning, and the two best records of new buildings. São Paulo is the only one outside the rich world, and our question is about cities around the world.

**Keep Tokyo as the test city:**

- **It has what a test needs:** real floors and real limits on nearly every building. Tokyo is not one of our eight cities with recorded floors: tall floors there rest on known counts for [only 43%](tall_buildings.md#3-what-it-shows). So the test would mostly use floors that no model of ours has seen.
- **It costs the least.** Without the year of construction, Tokyo can teach the model little about new buildings.
- **It is a serious test.** The present model does fairly well there, with a [typical error of 16%](baseline.md). The new one has to beat that.

**Why not New York or Seoul as the test city?** New York's limits were already [studied here](zoning_new_york.md), so it is not unseen. Seoul would be the harder test, because the present model fails there (35%), but it has the best records of new buildings and past land prices. Setting it aside would cost the most.

**If São Paulo's files cannot be had,** three cities are left to learn from. "In at least three quarters of the cities" then means in all three, so a change is more likely to fail. Four plus a test city is better.

**Leave Sydney out.** A test of building height needs floors.

**A limit to accept.** The records of New York, Seoul, São Paulo and Tokyo stop at the city border. They cover 40% to 63% of our sites there, and none of the outer suburbs.

## 4. City by city

### New York

| | |
|---|---|
| **Opened** | The city's open data site: [lots with zoning](https://data.cityofnewyork.us/resource/64uk-42ks), [sales](https://data.cityofnewyork.us/resource/w2pb-icbu), tax values ([recent](https://data.cityofnewyork.us/resource/8y4t-faws), [older](https://data.cityofnewyork.us/resource/yjxr-fw8i)), [deeds](https://data.cityofnewyork.us/resource/bnx9-e6tj), [buildings](https://data.cityofnewyork.us/resource/5zhs-2jue) (F) |
| **Lots** | 858,312, of which 816,855 with floor area. Floors on 99.7% of these, year on 99.9%. Land value on 99.5% of all lots, limits for homes, offices and community use, floor area by use, coordinates. Version 26v3 of November 2026, updated every quarter |
| **Sales** | About 845,600 from 2016 to 2025, about 568,000 of them above $10,000. Lots listed as vacant land: 15,229, of which 7,263 above $10,000. With land area and coordinates. Sales at $0 are transfers without payment |
| **Older prices** | About two in three deeds since 2003 carry an amount, 939,487 in all. A deed also names the [type of property](https://data.cityofnewyork.us/resource/8h5j-fqxa), and vacant land is one of them. How many of those sales have a price was not counted |
| **Tax values** | 1.1 to 1.2 million records a year, for 2010/11–2018/19 and 2023–2027. The years in between were not found |
| **Licence** | None stated on the data. The city's terms say ["for informational purposes"](https://www.nyc.gov/html/data/terms.html) (S) |
| **Watch out** | The dictionary says that the year is right for the decade, not always for the year (F). For older buildings only |

### Seoul

| | |
|---|---|
| **Opened** | The city's open data site: [building register](https://data.seoul.go.kr/dataList/OA-22424/S/1/datasetView.do), [register of estates](https://data.seoul.go.kr/dataList/OA-22423/S/1/datasetView.do), [demolished buildings](https://data.seoul.go.kr/dataList/OA-22432/S/1/datasetView.do), [land prices](https://data.seoul.go.kr/dataList/OA-1180/F/1/datasetView.do) of 1995 and 2026, [zoning map](https://data.seoul.go.kr/dataList/OA-21136/S/1/datasetView.do) of 2023 and 2026 (F). **No account needed** |
| **Buildings** | 582,713, updated daily. Floors on 98.8%, main use on 100%, date finished on 94.6%, height on 56%, date of the permit on 69% (98% since 2006). Finished 1858–2026 |
| **Limits** | The zoning map has the zones but no floor-area ratio. The limits stand in the city's planning ordinance (not opened). The register gives the ratio of each building. A separate map has [maximum heights for 47 areas](https://data.seoul.go.kr/dataList/OA-22900/F/1/datasetView.do) (page opened) |
| **Plot area** | On 81% of the buildings finished since 2006. With the register of estates 99.5%, and 99.7% of those with 10 floors or more |
| **Demolished** | 386,289 records, nearly all since 2000. This shows what stood there before |
| **Land prices** | One file a year, 1990–2026, one price per m² per plot on 1 January: 889,356 plots in 2026, 969,738 in 1995. 98.5% of the buildings finished since 2006 stand on a plot with a price in 2026 |
| **Licence** | No limits on use |
| **Watch out** | **Neither file has coordinates.** The [national building map](https://www.data.go.kr/data/15083092/fileData.do) has them (free, name the source; page opened, file not). It is offered through another site that we cannot reach and that may ask for an account. Large projects merge old plots, so their earlier price has to be read from the old plots |
| **Real sales** | [Homes and buildings](https://data.seoul.go.kr/dataList/OA-21275/S/1/datasetView.do), daily. Sales of land alone are in a [national service](https://www.data.go.kr/data/15126466/openapi.do) that needs a free key |

The method behind the price: [Paju](https://www.paju.go.kr/www/petition/petition_11/petition_11_1.jsp) and the [ministry](https://www.molit.go.kr/USR/policyTarget/dtl.jsp?idx=530) (S). Stations: [a Korean study of 2024](https://koreascience.kr/article/JAKO202404861569320.pdf) (S). In 2026 the standard plots are set at [65.5% of the market value](https://biz.heraldcorp.com/article/10969700) (S). That does not matter as long as the share is the same everywhere.

### São Paulo

| | |
|---|---|
| **Opened** | The [record of the property tax register](https://metadados.geosampa.prefeitura.sp.gov.br/geonetwork/srv/api/records/b971efa1-aad5-42f3-ad28-18f1f4efe270) and its list of fields, the [page of the sales](https://prefeitura.sp.gov.br/web/fazenda/w/acesso_a_informacao/31501), and four open packages on Zenodo that use parts of the data (F). **No original file:** the city's site answers automated downloads with a refusal, and we do not go around it |
| **Register** | One file a year since 1995, one row per property: land value per m², plot area, floor area, footprint, **number of floors**, **year of construction**, use, 29 building standards, street and block. A researcher who used six of the files counts [2.2 million built properties with a year in 1996 and 3.8 million in 2026](https://zenodo.org/records/24801081) (F) |
| **On the map** | The same researcher publishes the [47,805 blocks](https://zenodo.org/records/24805826) with the keys of the register (F, CC BY 4.0). So every record can be placed in its block |
| **Land value** | A map of values per block face, set by law. New maps came with the laws of 2009 (F), 2013, [2021](https://prefeitura.sp.gov.br/w/noticia/lei-atualiza-valores-da-planta-generica-e-mais-de-1-1-milhao-de-imoveis-ficam-isentos-do-iptu-1) and [2025](https://prefeitura.sp.gov.br/web/casa_civil/w/c%C3%A2mara-municipal-aprova-revis%C3%A3o-da-planta-gen%C3%A9rica-de-valores) (S). The rule says every four years, but [2017 was skipped](https://saopaulo.sp.leg.br/antigo/wp-content/uploads/sites/61/2018/01/AP17130-2017Adm.pdf) (S). In between, all values rose by the same percentage (S). The map of 2013 was based on [about 180,000 sales](https://saopaulo.sp.leg.br/antigo/wp-content/uploads/2017/06/16.1.%5B2013.10.16%5D.02.14066.pdf) (S) |
| **A second land value** | The city also keeps a value for 179,590 block faces, to charge for extra floor area. The one for January 2026 is [open](https://zenodo.org/records/24071738) (F, CC BY-SA 4.0). It is updated every year, but in 2019 [by the same 2% everywhere](https://www.saopaulo.sp.leg.br/iah/fulltext/decretos/D59166.pdf) (S) |
| **Real sales** | One file a year, 2006–2026, one row per sale (F, page). An open summary counts [1.4 million homes sold](https://zenodo.org/records/23648478) (F). How many sales are of land alone is unknown |
| **Licence** | Map layers CC BY-SA 4.0, according to the user of one of them (F). What we publish from them has to carry the same licence |
| **Watch out** | How often floors are filled in, how the values are made, and the zoning limits are all unchecked. The year is called "corrected", and the list of fields does not say how |

### Tokyo

| | |
|---|---|
| **Opened** | [Official land prices](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-L01-2026.html) (file of 2025), [zoning 2019](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-A29-2019.html), and a sample of the [3D building models](https://www.geospatial.jp/ckan/dataset/plateau-tokyo23ku) of all 23 wards (F) |
| **Buildings** | 46 of 921 tiles of the 2025 edition, two per ward, 159,631 buildings. Floors on 90% (73% in Chuo, 94% in Meguro), 2,958 with 10 floors or more. Height, use and permitted floor-area ratio on 100%. **Year of construction on 0, in every ward** |
| **Editions** | 2020 for all wards, 2022, 2023 and 2025. The first two have heights but no floors |
| **Zoning** | Permitted floor-area ratio, 60% to 1,300%, and coverage. Two wards are missing in the file of 2019 (Suginami, Toshima), but not in the building models |
| **Land prices** | 1,567 points in the 23 wards, one for about every 40 ha, on 1 January. The years 1983–2026 are listed |
| **Real sales** | [Reported by buyers](https://www.reinfolib.mlit.go.jp/) since 2005, with price per m², land area, use and permitted ratio, but only the name of the district. They can't be tied to a plot, on purpose. A key is needed for automated access |
| **Licence** | Land prices CC BY 4.0 since 2019, commercial use allowed before. Building models: [name the source](https://www.mlit.go.jp/plateau/site-policy/) |

### Houston

| | |
|---|---|
| **Opened** | [Appraisal district of Harris County](https://hcad.org/hcad-online-services/pdata/): the files of 2026, the codebook, and the [appraisal report](https://hcad.org/assets/uploads/pdf/2026-Mass-Appraisal-Report.pdf) (F) |
| **Homes** | 1,318,782, year on 100%, 368,464 since 2006, floors on nearly all |
| **Other buildings** | 147,506, year on 100%, but **floors on only 15,849 (11%)**. More for the largest ones: 46% above 250,000 sq ft. 382 have 10 floors or more |
| **A way around** | Our own building data give a height for 93% of the buildings above 1,000 m². Floors can be worked out from it, as today, and the year taken from the register |
| **Land** | 2,525,582 lines on 1,609,194 accounts, 94% with a value, with unit price and adjustments. Files checked for 2005, 2006, 2010, 2015, 2018, 2020, 2024 and 2026. The fields of 2005 and 2026 are the same |
| **Real sales** | None. The report says that sale prices are confidential by law (F) |
| **Licence** | None stated. The page says that the files are for users to import into their own applications (F) |
| **Watch out** | Private deed restrictions do part of zoning's work ([sources](cities_v20.md)) and are not in the files |

### Sydney

| | |
|---|---|
| **Opened** | The state's pages on [how land is valued](https://www.nsw.gov.au/housing-and-construction/land-values-nsw/why-land-values/how-land-valued-nsw) and [who may use the sales](https://www.nsw.gov.au/housing-and-construction/land-values-nsw/how-to-find-property-sales-information), its [planning maps](https://mapprod3.environment.nsw.gov.au/arcgis/rest/services/Planning/Principal_Planning_Layers/MapServer), and the list of all 190 datasets of the City of Sydney (F) |
| **Land value** | 2.7 million parcels every year. In bulk [only on request](https://www.nsw.gov.au/housing-and-construction/land-values-nsw/how-to-find-land-values-nsw), from 2017 |
| **Real sales** | Since 1990, but for **non-commercial use only**. A practice needs a licence |
| **Limits** | Floor space ratio (29,469 areas), height (30,873) and zoning (23,358) in Greater Sydney. Today's version only |
| **Floors and age** | **None for single buildings.** The City of Sydney has a survey of floor area by block (2007–2022), but only 25 of our 1,181 sites lie in that council |

## 5. Where the brief and the data differ

| The brief says | What we found |
|---|---|
| Seoul's register needs a free account | It doesn't: the city offers it as one file. But the map that places the buildings may need one |
| Seoul: official land price of each plot | True, but partly made from the zoning district (S) |
| Tokyo: check how often the year is filled in | Never, in 159,631 buildings of all 23 wards |
| Tokyo: reported sales | They exist, but can't be tied to a plot |
| Houston: check the floors of commercial buildings | Known for 11%, and for 46% of the largest |
| Houston: appraised land values | True. Real sales can't be used as a check, because they are secret |
| São Paulo: check how often the land values are revised | Four times since 2009: in 2009, 2013, 2021 and 2025 (S). In between, all values rose by the same percentage |
| Sydney: land value of each property | On request only. Sales are not for commercial use |
| Sydney: a few recorded floors | None in the official sources we opened |
| New York: tax values follow what is built, so sales are needed | We agree. The method behind the tax value is not described |

## 6. What would help

| For | What is needed | How |
|---|---|---|
| **Seoul** | The national building map for the city | Download by hand, perhaps with a free account |
| **São Paulo** | The property tax register of about seven years between 1996 and 2026, and the sales files | Download by hand: the register from the city's map portal, where a visitor has to type a code from a picture, and the sales from the [finance department](https://prefeitura.sp.gov.br/web/fazenda/w/acesso_a_informacao/31501). The register is large: 3.8 million rows in 2026 |
| **São Paulo** | Plots and zoning | Access to the city's map service from here |
| **New York** | Older versions of the lots file, for the limit at the time of building | Access to the city's planning site from here |

New York, Tokyo and Houston need nothing to start.

## 7. How this can be repeated

The counts come from single reads of the public files and services named above, on 25 December 2026. "Built since 2006" means a year of 2006 or later. New York was counted through the city's own data service, and São Paulo's sales from a published table. Seoul, Houston and Tokyo's prices and zoning were counted in the full files, and Tokyo's buildings in a random sample of two tiles per ward. Scripts that load the chosen cities follow in stage 2, one for each source, with its version and date.
