# Expected density tool – methodology

**Version 2.0 – draft for agreement (22 December 2026)**

This document records the methodology agreed so far for a tool that estimates the building density (GFA) a location can sustain, compares it with what exists, and tests masterplan briefs against it. It will be revised as the pilot produces evidence.

| Version | Change |
|---|---|
| 0.1 | Literature review, driver tiers, data sources, model outline |
| 0.2 | Within-city "expected", space syntax, embeddings, pilot cities, free tooling |
| 0.3 | Reframed around site-level GFA scenarios and the brief |
| 0.4 | Two streams, new-centre focus, high-level land use, Dubai / Riyadh / Kuala Lumpur, data-poor strategy |
| 2.0 | Six major cities where planning rules shape less of what is built (Houston, Santiago, Istanbul, Cairo, Bangkok, Dhaka) added after a blind test; the four Dutch cities follow the same method as every other city, official data serve as a check only, and they count as one city in every average (sections 7.4 and 8, agreed) ([write-up](cities_v20.md)); same model and variables |
| 1.9 | Buildings that the map draws in parts, such as a tower on a podium, get the average floors of their parts instead of the highest floor over the whole outline (section 7.4) ([write-up](building_parts.md)); observed GFA of all cities outside the Netherlands recomputed and the regression measured again: same variables, same effects |
| 1.8 | Recorded heights are turned into floors with the metres per floor measured in each city, for homes and for workplaces, instead of 3 m and 4 m; the Dutch cities follow the same rule (section 7.4) ([write-up](floor_height.md)); observed GFA of all cities recomputed and the regression measured again: same variables, same effects |
| 1.7 | A 10 m height map improves the estimated floors, and one factor per city brings them in line with recorded floors (section 7.4) ([write-up](access_prices_heights.md), section 4); all cities outside the Netherlands recomputed and the regression measured again: same variables, nearly the same effects. A model built on causes only was tested and not adopted ([write-up](causes_only.md)) |
| 1.6 | One ordinary regression replaces the machine-learning model, for the city map and for masterplans: one effect per variable, the same in all cities (sections 4.2 and 8, agreed). The trees stay as a background check ([write-up](regression_v16.md)) |
| 1.5 | Drivers cut from 14 to 8 so that each is meaningful and none repeats another (section 5) ([write-up](variables_v15.md)); a masterplan that works as a centre gets its city's centre premium (section 9, agreed) ([write-up](centre_premium.md)); the Centre potential view is removed from the map |
| 1.4 | Centres defined with two published statistical tests instead of fixed cut-offs, checked against official Dutch floor area (section 6); the proposed ceiling for a site now depends on the city and the place instead of one factor (section 9, not yet agreed); GFA predictions unchanged ([write-up](ceiling_and_centres.md)) |
| 1.3 | Stations that are planned, unfinished or closed no longer count (section 5); station density and rail-network centrality tested as drivers; regression, trees, random forest and neural networks compared on the same inputs (section 8) ([write-up](algorithms_and_stations_v13.md)) |
| 1.2 | São Paulo and Nairobi added (eighteen cities) after a blind test and checks against independent measurements; lever effects limited to what published studies support (section 9, [evidence](lever_evidence_v12.md)); 4 m per floor for workplaces and for Google heights (section 7.4); third literature round ([review](literature_review_v12.md)) ([write-up](cities_v12.md)) |
| 1.1 | Missing floor counts estimated building by building (section 7.4); centre potential added as a separate signal (section 6); model and code reviewed, drivers cut from 18 to 14 at no loss, tests tidied (sections 5 and 8) ([write-up](model_review_v11.md)) |
| 1.0 | Manila, Rome, Seoul and Singapore added (sixteen cities) after a blind test; Google 4 m heights, scaled to known floor counts, replace GHSL heights where available (Kuala Lumpur, Singapore, Manila) ([write-up](cities_v10.md)) |
| 0.9 | Prediction split into a baseline from the surroundings and an uplift from the site's own conditions; one output: observed GFA, predicted GFA and the difference (ranges, percentiles and the precedent finder removed); amenity density added as a driver and masterplan input; site errors corrected; levers checked against real change in Kuala Lumpur ([write-up](amenities_and_split_v09.md)) |
| 0.8 | Sydney, Tokyo, New York and Prague added (twelve training cities, five world regions); main-road density adopted as a driver (two measures); stations serving several modes counted for each mode; street-running light rail counted as tram ([write-up](cities_v08.md)) |
| 0.7.1 | London added (eight training cities); more cities tested: gains flatten after three or four similar cities, so add cities in new regions; GlobalBuildingAtlas tested as a benchmark only (non-commercial licence); main roads and terrain tested as drivers ([accuracy review 2](accuracy_review_v2.md)) |
| 0.7 | Dubai and Riyadh added (footprint-based ground truth); neighbourhood context (density of the surrounding area) added as a driver; accuracy reported by site size ([accuracy review](accuracy_review_v1.md)) |
| 0.6.1 | Kuala Lumpur added ([write-up](kuala_lumpur_v1.md)): car access and distance to centre measured relative to each city; station distances capped at 5 km; transport types applied consistently (metro includes LRT and monorail); satellite-data cities take their level from their own satellite data; one model trained on all cities with ground truth |
| 0.6 | Simplified ([review](review_literature_v1.md)): one global model with worldwide data only, H3 resolution 9 as the working unit, lean driver set, minimal user inputs (site boundary, optional brief, road layout and stations by type) |
| 0.5 | Lessons from the Dutch pilot ([iteration 1](pilot_nl_v1.md), [iteration 2](pilot_nl_v2.md)): regularised trees, lever constraints off for now, results only at site/district scale, regional accessibility drivers, planning era proposed as a control |

---

## 1. Purpose

The practice plans new neighbourhoods – small to large – in existing cities, anywhere from the centre to the edge, and often aims to create a **new centre** there. The tool helps answer: *what density, and what kind of centre, can this location sustain – now, and under which conditions?*

It has two streams:

- **Stream A – City diagnostics (no project input).** For each city: which factors drive density, where actual density sits above or below what the city's own market delivers elsewhere, where existing centres are, and where conditions favour new ones. This stream tests whether the tool works before it is applied to any project.
- **Stream B – Project testing.** Upload a site boundary, the brief (GFA by land use) and the masterplan layout, plus any infrastructure (new station, road link). The tool returns the GFA the site sustains today and under the proposal, how likely a centre is there, and the conditions needed for the brief.

## 2. Principles

1. **Build on urban economics.** The structure follows established models of urban density: densities fall with distance from centres, with city-specific levels and gradients ([Bertaud & Malpezzi 2003](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf); [Liotta, Viguié & Lepetit 2022](https://arxiv.org/abs/2111.02112)), height responds to land value and construction cost ([Ahlfeldt & McMillen 2018](https://eprints.lse.ac.uk/84873); [Ahlfeldt & Barr 2022](https://researchonline.lse.ac.uk/id/eprint/112791)), and larger cities develop sub-centres ([McMillen & Smith 2003](https://ideas.repec.org/a/eee/juecon/v53y2003i3p321-338.html)).
2. **Only use drivers that can be known before development.** No variables that are themselves outcomes of density (population density, night lights, existing building form, land prices). One deliberate exception since v0.9: amenity density, because a masterplan sets it. It is partly an outcome of density, so its effect is read as a consistency check, not as a cause.
3. **One readable regression.** Every variable has one effect that can be read, questioned and compared with published studies. A more flexible model runs in the background as a yardstick; the choice is looked at again if it predicts clearly better in cities it has not seen (v1.6).
4. **The same method in every city.** No city has data, rules or variables of its own, so that a new city can be added anywhere in the world. Official building data serve as a check only (v2.0): the Netherlands, New York and São Paulo have them.
5. **State uncertainty.** The output is a single predicted GFA, always shown with the typical error for a site of that size.

## 3. Spatial unit and outputs

- **Unit:** H3 resolution 9 hexagons, used for the model, the map and all outputs: average area 105,333 m² (about 10.5 ha; about 9 ha at Dutch latitudes), average edge 200.8 m, roughly 350–400 m across (computed with h3-py; see the [H3 resolution table](https://h3geo.org/docs/core-library/restable)).
  - Why not resolution 10 (≈1.5 ha)? Single small hexagons are not predictable from location (Dutch pilot: R² 0.05–0.18).
  - At resolution 9: R² 0.27–0.31 in cities the model has seen, 0.25–0.28 in unseen cities ([review](review_literature_v1.md)).
  - Why not resolution 8 (≈74 ha)? It is more accurate (0.45–0.49 / 0.34–0.37) but too coarse to show where density goes within a masterplan. Site totals for large sites reach similar accuracy anyway, because they add up many resolution-9 cells.
- **Output per hexagon:** observed GFA, predicted GFA and the difference, in m² per hectare of land including streets and open space (10,000 m² per hectare = floor area ratio 1). Building data are collected at finer resolution and summed to resolution 9.
- **Main land use per hexagon** (kept in the data for project testing, not shown on the map since v0.9): residential / office / mixed-use, from the share of floor area in each use (threshold to be agreed, for example 75% for a single use). Industrial and logistics is a fourth class used in training only, so that low-rise sheds on city edges do not distort the office signal. Hotels count as mixed-use for now.
- **Study area per city:** the [GHSL urban centre](https://human-settlement.emergency.copernicus.eu/ghs_smod2023.php) (degree-of-urbanisation class 30, 2020) that contains the city centre. The largest metropolises are clipped to 25 km from the centre to keep the street-network computation feasible, so their outer edges are not covered: Tokyo, New York, Houston, São Paulo, Seoul, Manila, Bangkok, Dhaka, Cairo and Istanbul.
- **Site level:** total GFA (sum of hexagon FSI × hexagon area within the site), with the typical error measured for sites of that size as if they were empty (surroundings taken from outside the site only).

## 4. Defining "expected"

### 4.1 Common relationship, city-specific calibration

- **One model learns the common relationship** between density and its drivers from all pilot cities (how density responds to accessibility, transit, street network, centres, land constraints).
- **Each city gets its own level:** its predicted total GFA equals its observed total. City averages are removed before fitting (city fixed effects), using the training areas only (v1.1). There are no city-specific variables, slopes or modules: the same model and the same worldwide data apply to every city.
- "Expected" therefore means: *what this city's market typically delivers at a location with these characteristics.*

This mirrors standard practice in urban economics, where density and rent gradients are estimated city by city and compared across cities. Liotta et al. find that 100% of 192 cities show the expected negative density gradient, with polycentricity, informality and amenities flattening gradients ([arXiv](https://arxiv.org/abs/2111.02112)); Bertaud & Malpezzi find regulation and natural constraints are the most consistent drivers of how spread out cities are ([paper](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf)). In statistical terms: common effects plus a level (intercept) per city. Slopes are shared by all cities.

### 4.2 One prediction in two steps (v0.9)

- **Baseline:** the GFA per hectare that goes with the density of the surroundings (0.6–1.4 km away).
- **Uplift:** what the site's own public transport, street layout, main roads and amenities add or take away, each measured as the difference from the surroundings. Distances to stations and main roads stop at 5 km.
- **Predicted GFA = baseline + uplift parts.** The parts add up exactly, so the map can show how each prediction builds up.
- **Difference = observed − predicted GFA.** It replaces the typical / achievable range and the under-provision flag used until v0.8.

Since v1.6 both steps are terms of one regression (section 8), measured together.

### 4.3 Safeguards

1. **City-wide under-building is invisible by design.** A height-capped city looks "normal" against itself ([Bertaud & Brueckner 2005](https://ideas.repec.org/a/eee/regeco/v35y2005i2p109-125.html)). A global "market potential" view ([Jedwab, Barr & Brueckner 2022](https://ideas.repec.org/a/eee/juecon/v132y2022ics0094119022000833.html)) is a possible later layer.
2. **No coordinates or satellite embeddings in the expected model.** Since v0.7 the density of the *surrounding area* (0.6–1.4 km, the site and its immediate neighbours excluded) is a driver: it is known context for a new site and the largest accuracy gain. The consequence: gaps now show sites that differ from their surroundings, not whole districts that are under-built compared with the rest of the city.
3. **A gap is not automatically an opportunity.** Heritage areas, parks, airport safeguarding zones, recent construction and data errors are masked before gaps are flagged.

## 5. Drivers

**The principle.** The tool looks for the variables that determine density, measures how much each one goes with it, and uses that to predict the GFA a masterplan could reach. So every variable has to matter, and no two should say the same thing. From v1.5 the list is the shortest one that predicts as well as the full list, within its statistical noise (one-standard-error rule, from [Breiman et al. 1984](https://doi.org/10.1201/9781315139470)). One exception: distance to a train station stays, because it matters where amenities are not known. Tests, sizes and overlaps: [write-up](variables_v15.md).

Only drivers that can be computed for any city from worldwide open data are used, all from Overture Maps (streets, stops, amenities). There are **8 since v1.5**, down from 14. Public-transport timetables are not used: they added at most 0.04 R² in the Dutch pilot and are not available everywhere.

| Group | Variables (8) | Influenced by |
|---|---|---|
| Surroundings | Density of the surrounding area: mean log FSI of built hexagons 0.6–1.4 km away. Not a cause of density: it stands in for what cannot be measured everywhere, such as rules, land value and history | Fixed (existing city) |
| Public transport | Walking distance to the nearest train, metro and tram stop (capped at 5 km: "none nearby"); number of stops within 800 m, mostly bus | Public investment |
| Street layout | Junction density (800 m) | **Masterplan** |
| Main roads | Distance to the nearest trunk, primary or secondary road (capped at 5 km) | **Masterplan** / public investment |
| Amenities | Shops, food and drink, daily services, health, education and leisure per hectare (offices and hotels not counted) over the ~70 ha around the hexagon, relative to the city average | **Masterplan** (also partly an outcome of density) |
| Dropped in v1.5 | Street integration (repeats junction density); main-road length within 800 m (repeats distance to a main road); jobs reachable by car, distance to the centre, to water and to parks (no change in accuracy once the surroundings are known). A model built on causes only (access, street and rail centrality, geography), without surroundings or amenities, gets about half-way ([tests](causes_only.md)). Access to jobs was tested again in December 2026, by car and rail, with real travel times and with home prices: [still no change](access_prices_heights.md) | – |
| Dropped in v1.1 | Residents reachable by car, car time to the centre, city-scale street choice (4.8 km), distance to motorways: they repeated the others and added no accuracy ([write-up](model_review_v11.md), section 4) | – |
| Excluded | Population density, night lights, existing building form, land prices | – (outcomes, not drivers) |

**Public-transport types.** Four types are recognised in data and in user input:
1. Train: national or regional rail.
2. Metro: grade-separated, including MRT, light metro and monorail.
3. Tram, light rail or BRT: street-level with priority lanes.
4. Bus.

How stops are classified from Overture / OpenStreetMap (v0.8): a station that serves several modes counts for each of them (an interchange such as Amsterdam Amstel is both a train and a metro station). Light rail that runs mostly on streets (at grade, within 12 m of a road centreline, with no metro track within 150 m) counts as tram, for example Sydney's light rail or Tokyo's Toden Arakawa line; segregated light rail counts as metro.

Only open stations count (v1.3). OpenStreetMap also holds planned, unfinished and closed stations, but no working track beside them. A train or metro stop without passenger track within 150 m is therefore left out, or counted as tram if tram track is there ([write-up](algorithms_and_stations_v13.md), section 3).

Effects differ by type in the literature:
- commuter-rail stations show larger property-value effects than light rail or metro ([Debrezion, Pels & Rietveld 2007](https://link.springer.com/article/10.1007/s11146-007-9032-z));
- effects vary with rail type and with how long a line has been open ([Mohammad et al. 2013](https://ideas.repec.org/a/eee/transa/v50y2013icp158-170.html));
- Seoul's median-lane BRT led owners to replace houses with apartments, with land-price premiums up to 10% within 300 m for homes and over 25% within 150 m for non-residential uses ([Cervero & Kang 2011](https://ideas.repec.org/a/eee/trapol/v18y2011i1p102-116.html)).

Separate types are kept because the user's plans name the type and the types barely overlap ([write-up](variables_v15.md)); together they are worth about as much as one "nearest station" distance. BRT is hard to identify in Overture/OpenStreetMap, so existing BRT may be under-counted.

**Street layout.** Densities follow movement in the street grid ([Hillier 1996](https://discovery-pp.ucl.ac.uk/id/eprint/1403); [Berghauser Pont, Stavroulaki & Marcus 2019](https://ideas.repec.org/a/sae/envirb/v46y2019i8p1549-1564.html)). In the twenty-four cities, 50% more junctions than the surroundings goes with +5% GFA, in the same direction in 19 of them. The pattern is too small and uneven to improve the prediction: the model does slightly better without it ([tests](regression_v16.md), section 3). It stays in for now because the masterplan sets the street layout. Street grids and density were built together, so this is association, not proof of cause.

**Space syntax.** Angular integration at 800 m was in the model until v1.4. It overlaps strongly with junction density, so only one of the two is kept: junction density since v1.5 ([write-up](variables_v15.md)), because it needs no analysis of the whole network. In the regression, integration predicts slightly better than junctions, but no better than having neither ([tests](regression_v16.md), section 3). City-scale choice (NACH, designed to compare cities of different size: [Hillier, Yang & Turner 2012](https://discovery.ucl.ac.uk/id/eprint/1389938/)) was used until v1.0 and added nothing next to the other drivers. This says that integration adds nothing *on top of the other variables*, not that street centrality is unrelated to density: network centrality combined with built density has been shown to explain pedestrian movement across cities ([Berghauser Pont, Stavroulaki & Marcus 2019](https://ideas.repec.org/a/sae/envirb/v46y2019i8p1549-1564.html)). Measures are computed consistently for every city on Overture / OpenStreetMap networks (candidate tool: [cityseer](https://arxiv.org/abs/2106.15314); its angular measure to be checked against Depthmap definitions). The practice's internal space syntax models can later be used to check these values and to feed in proposed layouts. Internal data is never committed to this public repository.

## 6. Centres and land use

The practice aims to create new centres. The question is not where a centre could appear, but how much more GFA goes with being one, so that a masterplan with the conditions of a centre is credited for it (section 9).

1. **What counts as a centre.** Activity of a ~70 ha site: amenities plus workplaces (offices, professional, financial and public services, hotels) from Overture places, which stand in for jobs. A site is a centre if it passes one of two published tests:
   - **Sub-centre:** significantly more activity than its part of the city would suggest. The smooth pattern of the city comes from a locally weighted regression ([McMillen 2001](https://ideas.repec.org/a/eee/juecon/v50y2001i3p448-473.html)), with the settings and the 10% significance level used for Paris by [Garcia-López, Hémet & Viladecans-Marsal](https://doi.org/10.2139/SSRN.2664538).
   - **City core:** more activity than 99% of what random shuffling of the city would give ([de Bellefon et al.](https://scispace.com/papers/delineating-urban-areas-using-building-density-87b1tgoa2a)). The first test cannot see the core, because the smooth pattern peaks there.

   Centres are defined by activity and not by density or network centrality, so that the definition does not contain the answer. Tests: [write-up](ceiling_and_centres.md), sections 1 and 2.
2. **How much more GFA goes with it.** Centres are compared with places in the same city that have similar conditions, but are not centres: about 30% more GFA on average, from 5% in Riyadh to 53% in Sydney ([write-up](centre_premium.md)).
3. **On the city map nothing changes.** Amenities are known there, and they already tell the model whether a place is a centre. A two-step model (first the likelihood, then a separate density for centres and other places) predicts GFA no better ([write-up](model_review_v11.md), section 2). The Centre potential view (v1.1 to v1.4) was removed in v1.5.
4. **Limits.** The premium is an association: shops also follow buildings. It does not tell an office district from a mixed-use centre.

Height and land use are linked: height responds more to land value for commercial than for residential buildings ([Ahlfeldt & McMillen, VoxEU summary](https://cepr.org/voxeu/columns/skyscrapers-and-land-values-evidence-chicago-costs-building-tall-cities)). Office-led and mixed briefs are therefore expected to depend more on accessibility levers.

**Land-use labels:**

| Coverage | Source |
|---|---|
| Detailed (training) | Japan [PLATEAU](https://www.mlit.go.jp/plateaudocument/toc4/toc4_02/toc4_02_04/toc4_02_04_02/BuildingDetailAttribute_detailedUsage_xml) usage codes (housing 411, office 401101); Dutch [BAG](https://www.cbs.nl/nl-nl/longread/aanvullende-statistische-diensten/2022/transformaties-in-de-woningvoorraad-2021/bijlage-1) functions; New York building classes ([PLUTO](https://www.nyc.gov/assets/planning/download/pdf/data-maps/open-data/PLUTODD.pdf?r=22v2)) |
| Global | Residential vs non-residential per 10 m pixel, combined with height bands ([GHS-BUILT-C](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_C)); commercial vs industrial ([EULUC-Globe](https://zenodo.org/records/17476574)); hotels and businesses from [Overture places](https://docs.overturemaps.org/guides/places/taxonomy/); OpenStreetMap tags |

## 7. Data and the data-poor strategy

### 7.1 Building heights and volume

| Tier | Dataset | Coverage |
|---|---|---|
| Official | National / city 3D data: [3D BAG](https://3dbag.nl) (Netherlands), PLATEAU (Japan), PLUTO (New York), [BD TOPO](https://www.data.gouv.fr/datasets/61489083dc4223219e50cc35) (France) | Checks only since v2.0 (Netherlands, New York) |
| Satellite / modelled | [GHS-BUILT-H](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_H) and [GHS-BUILT-V](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_V) (100 m; volume 1975–2030 in five-year steps, later epochs projected) | Global |
| Satellite / modelled | [WSF 3D](https://geoservice.dlr.de/web/datasets/wsf_3d) (90 m) | Global |
| Satellite / modelled | [3D-GloBFP](https://essd.copernicus.org/articles/16/5357/2024/) (building level, 2020; R² 0.66–0.96 by region according to its authors) | Global. Tested in Dubai, Kuala Lumpur and Singapore and [not used](access_prices_heights.md): it hardly tells towers apart |
| Satellite / modelled | [Google Open Buildings 2.5D Temporal](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1) (annual 2016–2023, heights capped at 100 m) | Africa, South and South-East Asia, Latin America and the Caribbean – includes Kuala Lumpur, not the Gulf |
| Satellite / modelled | [Chen et al. 2025](https://zenodo.org/records/13285155) (10 m, reference year not stated on its page, CC BY 4.0) | Global: in use since v1.7 |
| Satellite / modelled | [GlobalBuildingAtlas](https://zenodo.org/records/18361667) (building level, worldwide; CC BY-NC 4.0) | Benchmark only: ranks Dutch sites less well than the tool's footprint method (0.75 vs 0.80), and finds [less than half of the floor area of towers](access_prices_heights.md) |
| Official, sampled | Environment Agency 1 m lidar ([OGL](https://environment.data.gov.uk/dataset/df4e3ec3-315e-48aa-aaaf-b5ae74d7b2bb)) | London check: dropped in v0.8 (not needed; the service was rate-limited) |
| Partial | [Microsoft building footprints](https://github.com/microsoft/globalmlbuildingfootprints) (heights for a subset only); [Overture buildings](https://docs.overturemaps.org/schema/reference/buildings/building/) `height` / `num_floors`; OpenStreetMap `building:levels` | Patchy, to be measured per city |

### 7.2 Practice cities: Dubai, Riyadh, Kuala Lumpur

| City | Best height data | Transit history useful for before/after tests | Main risk |
|---|---|---|---|
| Kuala Lumpur | Google annual heights 2016–2023, GHSL, 3D-GloBFP | MRT Kajang Line in full service from July 2017; Putrajaya Line phase 1 June 2022, full line 16 March 2023 ([Paul Tan](https://paultan.org/2023/03/03/mrt-putrajaya-line-fully-opens-march-16-3pm-57-7km-from-kwasa-damansara-to-putrajaya-sentral/)) – both inside the Google data window | Tower heights capped at 100 m in the Google data |
| Dubai | GHSL, WSF 3D, 3D-GloBFP; partial sources to be checked | Metro Red Line opened September 2009; Route 2020 extension from January 2021, reaching Expo in June 2021 ([Railway Gazette](https://www.railwaygazette.com/metro/dubai-red-line-metro-reaches-expo-2020/59273.article)) | Many supertall towers, where satellite heights are least reliable; master-developer decisions rather than market fundamentals shape density |
| Riyadh | GHSL, WSF 3D, 3D-GloBFP; partial sources to be checked | Metro opened December 2024 – January 2025 ([The National](https://thenationalnews.com/business/economy/2025/01/05/riyadh-metro-complete-and-operational-with-launch-of-orange-line)) – too recent for before/after density effects | Satellite-only heights; the metro cannot yet be used as evidence |

### 7.3 Testing the data-poor approach

1. **Degradation test.** In cities with official data (Dutch cities first), run the whole pipeline twice: once with official heights, once with satellite heights only. Compare driver rankings, expected-vs-actual maps and site GFA estimates. The difference measures what is lost in data-poor cities such as Dubai and Riyadh.
2. **Tall-building check.** Compare satellite heights with known heights of tall buildings in Dubai, Riyadh and Kuala Lumpur, to measure and, if needed, correct underestimation in towers.
3. **Before/after test in Kuala Lumpur (done in v0.9).** Compare growth in built volume around MRT stations opened in 2017 with similar areas that got no station, using Google's annual heights.

### 7.4 Observed GFA: floors of every building

Observed GFA is building outline × floors, worked out in the same way in every city (until v1.9 the Dutch cities used official data). The outlines come from Overture. The floors come from, in this order:

1. the parts of the building, where the map draws it in parts that cover at least 80% of the outline: the average floors over the outline, so that a tower does not count for the whole podium (v1.9, [how and why](building_parts.md));
2. the recorded floor count;
3. the recorded height ÷ the metres per floor of the city, one figure for homes and unknown uses (2.9 to 4.0 m) and one for offices, shops, industry, schools and hospitals (2.9 to 5.1 m). They are measured on the city's own buildings with both a counted number of floors and a measured height; cities with few such buildings move towards the average of all cities (v1.8, [how and why](floor_height.md));
4. an estimate by a second model, trained on buildings with known floors in all cities. Its inputs are the shape of the outline, the outlines around it, the building class and satellite heights (GHSL at 100 m; [Chen et al.](https://zenodo.org/records/13285155) at 10 m since v1.7; Google's 4 m heights where available), following [Stipek et al. 2024](https://doi.org/10.1038/s41598-024-66467-2) and [LandScan Mosaic](https://doi.org/10.1038/s41598-025-28125-z). Drivers of the density model are left out, so that its accuracy is not flattered. Since v1.7 one factor per city brings the total of the estimates in line with the city's own recorded floors. Riyadh has too few recorded floors for a factor, so it has none.

Where a city has hardly any recorded floors but is covered by Google's 4 m heights (Nairobi, Cairo), Google's height ÷ 4 m replaces the estimate. With each of the nine Google cities hidden in turn, this is closer to recorded floors than the model (typical error of a 70 ha site 21% against 24%; v2.0). One counted floor is 2.4 m of Google height in Dhaka and 4.4 m in Manila, so the total of such a city can be off by about a quarter. Cairo's is probably about a fifth too low.

Known weaknesses: buildings above 12 floors are still estimated too low (the 10 m map and the factor help, [tests](access_prices_heights.md)), and the use of most buildings is unknown, so many workplaces are still converted as if they were homes. Floors inside the roof are not counted. A tower on a podium is still counted too high where the map does not draw its parts. Tests: [building parts](building_parts.md), [floor heights](floor_height.md), [v1.1 write-up](model_review_v11.md), section 1, and [v1.2 write-up](cities_v12.md).

## 8. Models and validation

**The model** (`pipeline/model.py`): one ordinary regression, in use since v1.6 ([write-up](regression_v16.md)).

1. **Form:** the logarithm of GFA per hectare = level of the city + one weight per variable. In plain terms: the density of the surroundings, times one multiplier per variable.
2. **Variables:** those of section 5, each as the difference between the site and its surroundings. Distances count as closeness, which halves every 700 m for stations and every 350 m for main roads; stops, junctions and amenities count in proportion.
3. **Two versions:** the city map uses the number of amenities, because it is known. A masterplan uses "is it a centre?" instead (section 9).
4. **City level:** each city's predicted total GFA equals its observed total. The variables have the same weight in every city, by choice: weights by city would lower the typical error by 0.4 points for a masterplan and 0.6 on the map (`checks/city_multipliers.py`; first [test](dense_places_and_cities.md)). Only the centre premium of a masterplan differs by city (section 9).
5. **Uncertainty of each weight:** standard errors allow for neighbouring sites being alike (areas of ~36 km²). All weights are in `pipeline/coefficients.csv`.
6. **Parts:** the contribution of each group of variables is its weight times its value, turned into GFA parts that add up exactly to the prediction.

**Validation**

- **Never tested on what it has seen.** Predictions for a hexagon come from a model that was not given the ~36 km² around it, or, in the second test, the whole city. Random splits would overstate accuracy ([Ploton et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486894)).
- **Sites are treated as empty:** the density of the surroundings is taken from outside the site only.
- **Three benchmarks:** copying the surroundings, the model without amenities, and a machine-learning model on the same variables (`pipeline/tree_model.py`).
- **Robustness:** other divisions into training and test areas, a 1.4 km gap between them, equal city weights, leaving out one driver or group at a time, sites with recorded against estimated floors, and sites near the centre against sites at the city's edge (`pipeline/checks/`).
- **Observed GFA is checked too,** against a laser survey in São Paulo and a published study in Nairobi (v1.2).
- **Fairness:** observed differences from the surroundings are regressed on predicted ones ([Mincer & Zarnowitz 1969](https://www.nber.org/books-and-chapters/economic-forecasts-and-expectations-analysis-forecasting-behavior-and-performance/evaluation-economic-forecasts)). A slope of 1 means that differences are neither exaggerated nor understated.

**Accuracy of v2.0** (average over twenty-four cities, the four Dutch cities counted as one; by city on the [map](../web/))

| Typical error / R² | 9 ha hexagon | 70 ha site | 5 km² area |
|---|---|---|---|
| City map (amenities known) | 29.3% / 0.48 | 17.8% / 0.69 | 12.3% / 0.79 |
| The same, city never seen | 29.3% / 0.47 | 17.8% / 0.69 | 12.3% / 0.79 |
| Masterplan (is it a centre?) | 30.3% / 0.43 | 18.9% / 0.66 | 13.2% / 0.75 |
| Without amenities or centre | 30.5% / 0.42 | 19.4% / 0.64 | 14.0% / 0.73 |
| Copying the surroundings | 31.0% / 0.38 | 20.0% / 0.61 | 15.0% / 0.70 |
| *Yardstick: decision trees (v1.5), amenities known* | – | *16.9% / 0.71* | – |

Until v1.9 the Dutch cities counted as four. Counted as one, v1.9 stood at 17.9% on the map and 19.0% for a masterplan (70 ha), so accuracy has not changed ([write-up](cities_v20.md), section 6).

The regression captures 97% of what the trees can predict from the same variables. The masterplan row uses one centre effect for all cities; with each city's own premium the result is the same ([write-up](regression_v16.md), section 2).

**Other algorithms and inputs (tested in v1.3, with fourteen variables).** With the same inputs, regression, random forest, neural network and larger trees all landed within one point of each other (16.8–17.7% for a 70 ha site). Adding the density next door (~350 m) would lower the error to 15%, but would under-predict places that act as a centre in low-density surroundings, so it stays out ([tests](transformative_masterplans.md)); station density, lines meeting at a station and network centrality would not lower it ([write-up](algorithms_and_stations_v13.md)).

**At the edge of the city** the typical error of a 70 ha site is 18%, the same as near the centre. Sites beyond the last buildings have not been tested.

**More cities.** Accuracy on an unseen city rises quickly up to four training cities and little after that ([twelve-city write-up](cities_v08.md)). Further cities serve mainly to check the tool in unfamiliar places.

**Planned for project testing:** a flag for sites unlike anything in the training data ([Meyer & Pebesma 2021](https://arxiv.org/abs/2005.07939)), and the limits on lever effects in section 9.

## 9. Stream B – project testing

**Inputs (kept minimal):**
1. Site boundary (drawn on the map or uploaded) – required.
2. Brief: total GFA and main use (residential / office / mixed) – optional, to compare against.
3. Road layout: proposed street centrelines (GeoJSON, Shapefile or GeoPackage; no attributes needed) – optional.
4. Stations: points with a type (train / metro / tram-light rail-BRT / bus) – optional.
5. Amenities: one total number per hectare (shops, food and drink, services, health, education and leisure together; no offices or hotels) – optional (v0.9).

Without a road layout, the site is given a street network typical of the city's built-up areas, so that an empty greenfield site is not treated as unbuildable.

**Process:** replace the streets inside the site with the proposed layout, join it to the existing network, add proposed stations, recompute the drivers for the site, and predict. Only junctions, stops and walking distances are needed; street integration, which needs an angular analysis of the whole network, is not (v1.5).

**One prediction for a masterplan (agreed, v1.5).**

1. The tool predicts the site's GFA as an ordinary place, from its surroundings and the proposed stations, stops, junctions and main roads. Amenities are left out of this step, and so is the average chance that such a place is a centre.
2. If the plan's amenities per hectare reach the level of the city's sub-centres, the plan has a centre: the ~70 ha around it get the city's centre premium. Amenities have no other effect.
3. The result is one predicted GFA, compared with the brief.

The amenity level and the premium of every city are in `pipeline/centre_rule.csv`. The rule is not ready for Riyadh, Dubai, Nairobi, Cairo and Dhaka, where too few shops are mapped to compare a plan with (fewer than 0.3 amenities per hectare in an ordinary place) ([tests](centre_premium.md), section 5). The premium is an average of places that work as centres today, not a promise: shops also follow buildings, so it sits at the top of the plausible range.

**Limits on lever effects (v1.2).** The model learns from cities as they stand, so its lever effects are associations. Each effect is therefore kept within what published before-and-after studies support ([evidence and sources](lever_evidence_v12.md); values in `pipeline/lever_limits.csv`):

| Lever | Smallest | Largest |
|---|---|---|
| A station within 400 m (train, metro or tram) | 0 | +10% |
| Street layout, from few to many junctions | 0 | +10% |
| Main roads, from few to many | −5% | +5% |

The limits in the table suit one change at a time. **Proposed, not yet agreed:** one ceiling per site, compared with the brief: the density that one in ten comparable places passes, from a quantile regression calibrated on the city itself ([tests and recommendation](ceiling_and_centres.md), sections 3 to 5). It would replace these limits for a site, and the earlier idea of two predictions.

**Outputs:**
- predicted GFA in the current context (baseline) and under the proposal, with the part added by each lever;
- the brief's GFA, and the difference from the prediction;
- whether the plan has the amenities of a centre, and what that adds;
- distribution of density within the site;
- a flag where the site lies outside what the model has learned.

**Evidence on transit effects.** In Kuala Lumpur, GFA around stations opened in 2015–2017 grew no faster by 2023 than in similar places without one (+0.1%, 95% range −5% to +5%); on land with little built the gain was +13%, with a range that includes zero ([v0.9 write-up](amenities_and_split_v09.md), section 5). Station uplift is therefore shown as possible, not as confirmed. Scenario uplifts are checked against before/after evidence because station locations are not random: areas chosen for new Los Angeles stations already had unusually high employment density, with little change within five years of opening ([Cityscape](https://www.huduser.gov/Portal/periodicals/cityscpe/vol20num1/ch8.pdf)); São Paulo's Line 5 increased built floor area near stations, mostly through more buildings, with effects growing over time ([IDB](https://publications.iadb.org/publications/english/document/Infrastructure-Imprint-Metro-Proximity-and-Property.pdf)); across 632 cities, subways barely change overall population growth but spread development out ([Gonzalez-Navarro & Turner 2018](https://www.nber.org/papers/w24996)); highways decentralised US cities ([Baum-Snow 2007](https://ideas.repec.org/a/oup/qjecon/v122y2007i2p775-805..html)). Transit therefore mostly redistributes development within a city, and uplift builds over 10 years or more.

**Absorption check:** the brief expressed as years of the city's recent growth in built volume (GHS-BUILT-V). A location can justify a density that the city has no demand to fill, and the model cannot see this ([review](literature_review_v12.md), section 4).

**Amenity check:** whether the residents and workers in the brief could support the amenities entered. Otherwise a high amenity number raises the prediction without a basis.

## 10. Precedent finder (removed in v0.9)

The tool compares observed and predicted GFA only. It does not show comparable places.

## 11. Limitations

1. Regulation is a major driver with no global dataset; the city level absorbs its city-wide part, and differences within a city stay in the gaps. In New York, floor-area limits explain about 30% of what the tool misses, but they also largely record density that was already there ([test](zoning_new_york.md)).
2. Tall buildings without a recorded floor count are estimated too low (section 7.4) – the most relevant places for centres. In Dubai, Manila and Tokyo this probably pulls predictions for dense places down ([test](dense_places_and_cities.md), section 3).
3. Model relationships are associations; neighbouring sites also share unobserved causes. Scenario uplifts are checked against before/after evidence, not taken as causal. Amenity density is the least causal of them: shops follow residents as well as attract them.
4. In master-planned cities (Dubai, Riyadh), density partly reflects past developer and government decisions rather than market fundamentals.
5. The tool estimates what a location sustains, not market absorption, phasing or viability.
6. Global land-use detail is limited (high-level classes only).
7. Very large metropolises are clipped to 25 km from the centre (list in section 3) because of street-network computing time, so their outer edges are not yet covered.
8. Observed GFA is itself partly estimated (section 7.4), so part of every "error" is an error in the observation. Estimated floors also flatten real differences between places to about 75–80%, so effects may be understated where few floors are recorded. The *level* of a city can be off too: New York is still about a fifth above its official records after the corrections of v1.8 and v1.9, and São Paulo is uncertain by about 10% ([floor heights](floor_height.md)). Observed and predicted GFA are then off together, and so is a masterplan's GFA in m².
9. Footprints are needed for every city: GHSL volume alone gives density levels 1.5–2.6 times the footprint method's in the cities tested ([twelve-city write-up](cities_v08.md)).

## 12. Pilot and phasing

1. **Dutch cities (Amsterdam, Rotterdam, The Hague, Utrecht):** build the pipeline with official heights and land use; run the degradation test.
2. **Kuala Lumpur:** first practice city; satellite and annual heights; MRT before/after test.
3. **Dubai and Riyadh:** satellite-only diagnostics; tall-building check.
4. **London (v0.7.1):** footprint-based density (the planned lidar check was dropped).
5. **Tokyo, New York, Sydney, Prague (v0.8):** broaden the common relationship to five world regions.
6. **Manila, Rome, Seoul, Singapore (v1.0) and São Paulo, Nairobi (v1.2):** blind tests on unfamiliar cities, and the first cities in Latin America and Africa.
7. **Houston, Santiago, Istanbul, Cairo, Bangkok, Dhaka (v2.0):** major cities where planning rules shape less of what is built; the Dutch cities, no longer a pilot, move to the common method and count as one city in every average.
8. **Stream B:** site boundary, road layout and station inputs; scenarios. On hold until the levers are agreed.

No city-specific modules (local zoning data, timetables, equilibrium models such as the Cities Spatial Model) are added for now.

## 13. Tools

Free and open-source only. Public-transport timetables (GTFS) were tested in the Dutch pilot but are not part of the core model. The chain of scripts is described in the [pipeline guide](../pipeline/README.md). Google Earth Engine is free only for non-commercial use ([terms](https://earthengine.google.com/noncommercial)), so data are downloaded directly (GHSL on AWS, Overture on AWS, Google Open Buildings on Google Cloud Storage). Processing in Python (DuckDB, GeoPandas, h3, cityseer, LightGBM). The city map (Stream A) is a static map application hosted free on [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/about-github-pages). Project testing with a road layout needs a small Python server (free hosting options to be confirmed in phase 5).

## 14. Open points

- **Planning era:** not adopted. It helps with Dutch construction years, but the worldwide proxy (GHS-AGE) adds nothing ([pilot iteration 2](pilot_nl_v2.md), section 7).
- **Default street layout** for sites without a layout: proposed as the city's median street measures in built-up areas.
- **Hosting** of the project-testing server (Stream B).
- Single-use threshold for the main land-use class (proposed 75% of floor area).
- Format and coverage of the practice's internal space syntax data (on hold).
- Hindcasts on past projects (on hold).
