# Expected density tool – methodology

**Version 2.1.1 – draft for agreement (23 December 2026)**

*Text corrected on 23 December 2026, so that it says no more than the tests support. A new station in a masterplan is credited with less: 0 to +12%, all of it height (section 9). The model and the values on the map are unchanged ([what changed, and why](note_corrections.md)).*

This document records the methodology agreed so far for a tool that estimates the building density (GFA) a location can sustain, compares it with what exists, and tests masterplan briefs against it. It will be revised as the pilot produces evidence.

| Version | Change |
|---|---|
| 0.1 | Literature review, driver tiers, data sources, model outline |
| 0.2 | Within-city "expected", space syntax, embeddings, pilot cities, free tooling |
| 0.3 | Reframed around site-level GFA scenarios and the brief |
| 0.4 | Two streams, new-centre focus, high-level land use, Dubai / Riyadh / Kuala Lumpur, data-poor strategy |
| 2.1.1 | A masterplan that has a centre gets one premium for all cities, +24%, measured in the equation, instead of one per city (section 9, agreed) ([test](centre_premium.md)); a new station gets 0 to +12%, all of it height, instead of up to +18% floor area (section 9, agreed); the city map does not change. Further tests of the regression for academic review ([write-up](econometric_tests.md)) |
| 2.1 | **The model starts from causes** (agreed): position in the city, public transport, streets and being a centre predict first; the surroundings count only for what their own causes do not explain. New variables: minutes to the main centre, jobs within 15 minutes by car, distance to a secondary centre, stations by how many others they reach. Amenities and main roads leave the equation; one equation serves the map and masterplans ([why](causes_first.md), [variables](right_variables.md), [interactions and fixed effects](interactions_fixed_effects.md)) |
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
2. **Only use drivers that can be known before development.** No variables that are themselves outcomes of density (population density, night lights, existing building form, land prices). Since v2.1 this includes amenities: shops follow residents, and counting them hides much of the effect of the stations they come with ([tests](causes_first.md)). Two things remain on the border: being a centre, which is recognised by its shops and workplaces, and jobs within reach, which leave out everything closer than 2.5 km.
3. **One readable regression.** Every variable has one effect that can be read, questioned and compared with published studies. A more flexible model runs in the background as a yardstick; the choice is looked at again if it predicts clearly better in cities it has not seen (v1.6).
4. **The same method in every city.** No city has data, rules or variables of its own, so that a new city can be added anywhere in the world. Official building data serve as a check only (v2.0): the Netherlands, New York and São Paulo have them.
5. **State uncertainty.** The output is one central figure, always shown with its range (agreed on 23 December 2026). The range is measured on sites of the same size (section 8). The city map still shows the typical error.

## 3. Spatial unit and outputs

- **Unit:** H3 resolution 9 hexagons, used for the model, the map and all outputs: average area 105,333 m² (about 10.5 ha; about 9 ha at Dutch latitudes), average edge 200.8 m, roughly 350–400 m across (computed with h3-py; see the [H3 resolution table](https://h3geo.org/docs/core-library/restable)).
  - Why not resolution 10 (≈1.5 ha)? Single small hexagons are not predictable from location (Dutch pilot: R² 0.05–0.18).
  - At resolution 9: R² 0.27–0.31 in cities the model has seen, 0.25–0.28 in unseen cities ([review](review_literature_v1.md)).
  - Why not resolution 8 (≈74 ha)? It is more accurate (0.45–0.49 / 0.34–0.37) but too coarse to show where density goes within a masterplan. Site totals for large sites reach similar accuracy anyway, because they add up many resolution-9 cells.
- **Output per hexagon:** observed GFA, predicted GFA and the difference, in m² per hectare of land including streets and open space (10,000 m² per hectare = floor area ratio 1). Building data are collected at finer resolution and summed to resolution 9.
- **Main land use per hexagon** (kept in the data for project testing, not shown on the map since v0.9): residential / office / mixed-use, from the share of floor area in each use (threshold to be agreed, for example 75% for a single use). Industrial and logistics is a fourth class used in training only, so that low-rise sheds on city edges do not distort the office signal. Hotels count as mixed-use for now.
- **Study area per city:** the [GHSL urban centre](https://human-settlement.emergency.copernicus.eu/ghs_smod2023.php) (degree-of-urbanisation class 30, 2020) that contains the city centre. The largest metropolises are clipped to 25 km from the centre to keep the street-network computation feasible, so their outer edges are not covered: Tokyo, New York, Houston, São Paulo, Seoul, Manila, Bangkok, Dhaka, Cairo and Istanbul.
- **Site level:** total GFA (sum of hexagon FSI × hexagon area within the site), with the range measured for sites of that size as if they were empty (surroundings taken from outside the site only).

## 4. Defining "expected"

### 4.1 Common relationship, city-specific calibration

- **One model learns the common relationship** between density and its drivers from all pilot cities (how density responds to accessibility, transit, street network, centres, land constraints).
- **Each city gets its own level:** its predicted total GFA equals its observed total. City averages are removed before fitting (city fixed effects), using the training areas only (v1.1). There are no city-specific variables, slopes or modules: the same model and the same worldwide data apply to every city.
- "Expected" therefore means: *what this city's market typically delivers at a location with these characteristics.*

This mirrors standard practice in urban economics, where density and rent gradients are estimated city by city and compared across cities. Liotta et al. find that 100% of 192 cities show the expected negative density gradient, with polycentricity, informality and amenities flattening gradients ([arXiv](https://arxiv.org/abs/2111.02112)); Bertaud & Malpezzi find regulation and natural constraints are the most consistent drivers of how spread out cities are ([paper](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf)). In statistical terms: common effects plus a level (intercept) per city. Slopes are shared by all cities.

### 4.2 One prediction: causes first (v2.1)

> Predicted GFA = average place in the city × what the causes justify × what the surroundings show beyond their own causes

- **Average place:** the level of the city.
- **Causes:** position in the city, public transport, street layout, being a centre. Each has one effect. "Causes" is the name for what could come before density. No test of timing has shown yet that any of them does (section 11).
- **Surroundings** (0.6–1.4 km away): if they are denser or less dense than their own causes explain, so is the site, by about the same percentage. This stands in for what has no worldwide source: planning rules, land value, history. A low-density area with poor access is no longer held against a plan that brings access.
- **Parts:** each step becomes a part in m² per hectare. The parts add up exactly, so the map can show how each prediction builds up.
- **Difference = observed − predicted GFA.** It replaces the typical / achievable range and the under-provision flag used until v0.8.

Until v2.0 the prediction started from the density of the surroundings, and the site counted only where it differed from them. That hid every cause that a site shares with its surroundings: both are equally far from the centre, and a station serves both.

### 4.3 Safeguards

1. **City-wide under-building is invisible by design.** A height-capped city looks "normal" against itself ([Bertaud & Brueckner 2005](https://ideas.repec.org/a/eee/regeco/v35y2005i2p109-125.html)). A global "market potential" view ([Jedwab, Barr & Brueckner 2022](https://ideas.repec.org/a/eee/juecon/v132y2022ics0094119022000833.html)) is a possible later layer.
2. **No coordinates or satellite embeddings in the expected model.** The density of the *surrounding area* (0.6–1.4 km, the site and its immediate neighbours excluded) is known context for a new site and the largest accuracy gain: without it the typical error of a 70 ha site is 28% instead of 19%. The consequence: gaps show sites that differ from their surroundings, not whole districts that are under-built compared with the rest of the city.
3. **A gap is not automatically an opportunity.** Heritage areas, parks, airport safeguarding zones, recent construction and data errors are masked before gaps are flagged.

## 5. Drivers

**The principle.** The tool looks for the variables that determine density, measures how much each one goes with it, and uses that to predict the GFA a masterplan could reach. So every variable has to matter, and no two should say the same thing. About 40 candidates that can be measured worldwide were tested against each other for v2.1; each one kept has a reason in urban economics and the same direction in most cities ([tests](right_variables.md)).

Only data that exist for any city are used: Overture Maps (streets, stops, shops, offices) and GHSL (buildings). Public-transport timetables are not: they added at most 0.04 R² in the Dutch pilot and are not available everywhere.

| Group | Variables (8) | More GFA for | 95% range, whole cities | Same direction in | Influenced by |
|---|---|---|---|---|---|
| Position in the city | Minutes by car to the main centre | 20 minutes instead of 30: +11% | 6 to 18 | 20 of 24 cities | Fixed (roads can change it) |
| | Jobs within 15 minutes by car (GHSL non-residential volume, not counting what is closer than 2.5 km) | Twice as many: +12% | 8 to 15 | 19 of 24 | Fixed (roads can change it) |
| | Distance to the nearest secondary centre | 2 km instead of 4: +6% | 3 to 10 | 22 of 24 | Fixed |
| Public transport | Nearest train or metro station, counted by how many stations it reaches within 30 minutes | At 400 m, reaching 40 others: +23% | 17 to 28 | 20 of 24 | Public investment |
| | Tram or light-rail stop | At 400 m: +28% | 15 to 37 | 15 of 20 | Public investment |
| | Stops within 800 m, mostly bus | 8 instead of 4: +9% | 7 to 12 | 24 of 24 | Public investment |
| Street layout | Junctions within 800 m | 50% more: +6% | 3 to 8 | 18 of 24 | **Masterplan** |
| Being a centre | Clearly more shops, services, offices and hotels than around, or than chance would give (section 6) | Yes: +24% | 21 to 28 | 24 of 24 | **Masterplan** |

The ranges say how far an effect could differ with another set of cities (section 8). They cover chance, not hidden causes.

The surroundings are not in this table because they are not a cause (section 4.2). If they are 10% denser than their causes explain, the prediction is 9.7% higher.

**What was left out, and why**

| | |
|---|---|
| Left in v2.1 | Amenities per hectare: they follow density. Distance to a main road: its effect was small and changed direction between cities. Train and metro as separate variables: how well a station is connected says more than its label |
| Tested for v2.1, not added | Population within reach (repeats jobs), centrality in the road network, jobs within 30 minutes, distance to water and parks, slope, motorways ([tests](right_variables.md)); interactions and further fixed effects ([tests](interactions_fixed_effects.md)) |
| Dropped in v1.5 | Street integration (repeats junction density); main-road length |
| Dropped in v1.1 | City-scale street choice (4.8 km) |
| Excluded | Population density, night lights, existing building form, land prices: outcomes, not causes |

**Public-transport types.** Four types are recognised in data and in user input. Train and metro count as one variable in the equation, by the stations they reach; tram stops as another; all types together in the stops within 800 m:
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

A station in a dense network goes with much more density than a lone one: +15% if it reaches 10 others, +23% if it reaches 40. The label says less: train stations alone go with more density in only 14 of 24 cities ([tests](causes_first.md)). BRT is hard to identify in Overture/OpenStreetMap, so existing BRT may be under-counted.

**Street layout.** Densities follow movement in the street grid ([Hillier 1996](https://discovery-pp.ucl.ac.uk/id/eprint/1403); [Berghauser Pont, Stavroulaki & Marcus 2019](https://ideas.repec.org/a/sae/envirb/v46y2019i8p1549-1564.html)). In the twenty-four cities, 50% more junctions goes with +6% GFA, in the same direction in 18 of them. The pattern does not improve the prediction ([tests](regression_v16.md), section 3). It stays in for now because the masterplan sets the street layout. Street grids and density were built together, so this is association, not proof of cause.

**Space syntax.** Angular integration at 800 m was in the model until v1.4. It overlaps strongly with junction density, so only one of the two is kept: junction density since v1.5 ([write-up](variables_v15.md)), because it needs no analysis of the whole network. In the regression, integration predicts slightly better than junctions, but no better than having neither ([tests](regression_v16.md), section 3). City-scale choice (NACH, designed to compare cities of different size: [Hillier, Yang & Turner 2012](https://discovery.ucl.ac.uk/id/eprint/1389938/)) was used until v1.0 and added nothing next to the other drivers. This says that integration adds nothing *on top of the other variables*, not that street centrality is unrelated to density: network centrality combined with built density has been shown to explain pedestrian movement across cities ([Berghauser Pont, Stavroulaki & Marcus 2019](https://ideas.repec.org/a/sae/envirb/v46y2019i8p1549-1564.html)). Measures are computed consistently for every city on Overture / OpenStreetMap networks (candidate tool: [cityseer](https://arxiv.org/abs/2106.15314); its angular measure to be checked against Depthmap definitions). The practice's internal space syntax models can later be used to check these values and to feed in proposed layouts. Internal data is never committed to this public repository.

## 6. Centres and land use

The practice aims to create new centres. The question is not where a centre could appear, but how much more GFA goes with being one, so that a masterplan with the conditions of a centre is credited for it (section 9).

1. **What counts as a centre.** Activity of a ~70 ha site: amenities plus workplaces (offices, professional, financial and public services, hotels) from Overture places, which stand in for jobs. A site is a centre if it passes one of two published tests:
   - **Sub-centre:** significantly more activity than its part of the city would suggest. The smooth pattern of the city comes from a locally weighted regression ([McMillen 2001](https://ideas.repec.org/a/eee/juecon/v50y2001i3p448-473.html)), with the settings and the 10% significance level used for Paris by [Garcia-López, Hémet & Viladecans-Marsal](https://doi.org/10.2139/SSRN.2664538).
   - **City core:** more activity than 99% of what random shuffling of the city would give ([de Bellefon et al.](https://scispace.com/papers/delineating-urban-areas-using-building-density-87b1tgoa2a)). The first test cannot see the core, because the smooth pattern peaks there.

   Centres are defined by activity and not by density or network centrality, so that the definition does not contain the answer. Tests: [write-up](ceiling_and_centres.md), sections 1 and 2.
2. **How much more GFA goes with it.** Centres are compared with places in the same city that have similar conditions, but are not centres: about 30% more GFA on average, from 5% in Riyadh to 53% in Sydney ([write-up](centre_premium.md)).
3. **In the tool** a centre gets the same premium in every city, +24%, on the city map and in a masterplan. It is measured in the same equation as the other causes, so it leaves out what they explain. A two-step model (first the likelihood, then a separate density for centres and other places) predicts GFA no better ([write-up](model_review_v11.md), section 2). The Centre potential view (v1.1 to v1.4) was removed in v1.5.
4. **Limits.** The premium is an association, and it could be entirely reverse causality: shops and offices follow buildings, so a dense place may simply end up looking like a centre. Its timing has not been tested. It does not tell an office district from a mixed-use centre.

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
4. an estimate by a second model, trained on buildings with known floors in all cities. Its inputs are the shape of the outline, the outlines around it, the building class and satellite heights (GHSL at 100 m; [Chen et al.](https://zenodo.org/records/13285155) at 10 m since v1.7; Google's 4 m heights where available), following [Stipek et al. 2024](https://doi.org/10.1038/s41598-024-66467-2) and [LandScan Mosaic](https://doi.org/10.1038/s41598-025-28125-z). The variables of the density model are left out, but the two are not fully separate: building volume from the same satellite source (GHSL) feeds both the estimated floors and the measure of jobs. Jobs closer than 2.5 km are not counted, so the volume of a place is never on both sides. Since v1.7 one factor per city brings the total of the estimates in line with the city's own recorded floors. Riyadh has too few recorded floors for a factor, so it has none.

Where a city has hardly any recorded floors but is covered by Google's 4 m heights (Nairobi, Cairo), Google's height ÷ 4 m replaces the estimate. With each of the nine Google cities hidden in turn, this is closer to recorded floors than the model (typical error of a 70 ha site 21% against 24%; v2.0). One counted floor is 2.4 m of Google height in Dhaka and 4.4 m in Manila, so the total of such a city can be off by about a quarter. Cairo's is probably about a fifth too low.

Known weaknesses: buildings above 12 floors are still estimated too low (the 10 m map and the factor help, [tests](access_prices_heights.md)), and the use of most buildings is unknown, so many workplaces are still converted as if they were homes. Floors inside the roof are not counted. A tower on a podium is still counted too high where the map does not draw its parts. Tests: [building parts](building_parts.md), [floor heights](floor_height.md), [v1.1 write-up](model_review_v11.md), section 1, and [v1.2 write-up](cities_v12.md).

## 8. Models and validation

**The model** (`pipeline/model.py`): one linear equation in logarithms, estimated by ordinary least squares, in use since v2.1.

1. **Form:** the logarithm of GFA per hectare = level of the city + one weight per cause + what the surroundings show beyond their own causes. In plain terms: one multiplier per cause.
2. **Each cause is measured where it varies.** Neighbours share their position in the city, but not their station. So public transport, streets and centres are measured *between neighbours*, with the density of the surroundings and the same conditions there held constant. The three position variables are measured *across the city*, on what the first step leaves. Then follows the weight of the surroundings. Measuring the station across the city instead would credit it with the place it was put in ([tests](chicken_and_egg.md)). The position variables can only be measured that way, so their figures are associations.
3. **Fixed effects:** every city has its own level; between neighbours, the surroundings do the work of one level per neighbourhood. More levels change nothing ([tests](interactions_fixed_effects.md)).
4. **No interactions.** Each effect is a percentage, so effects multiply already. Extra interactions improve the prediction by next to nothing, and by almost nothing in cities the model has not seen ([tests](interactions_fixed_effects.md)).
5. **One equation** for the city map and for masterplans (two until v2.0). A plan's station and centre follow two rules (section 9).
6. **The same weights in every city,** by choice: weights by city would add little ([test](dense_places_and_cities.md)). Since v2.1.1 this includes the centre premium of a masterplan.
7. **Units:** closeness to a station or tram stop halves every 700 m (every 530 m in a straight line for stations, as a walk is 1.3 times as long); minutes, jobs, stops, junctions and stations reached count in proportion.
8. **Uncertainty:** the 95% ranges come from redrawing whole cities 500 times (21 sets, the four Dutch cities as one) and repeating all three steps, because the model is meant for cities it has not seen. Redrawing areas of ~36 km² gives narrower ranges, which only say how well the effects are known for these 24 cities. Standard errors by whole cities are two to four times as large, except for the tram stop, where they are about the same ([both ranges](econometric_tests.md), section 1). `pipeline/coefficients.csv` holds the weights, with the narrower ranges.

**Validation**

- **Never tested on what it has seen.** Predictions for a hexagon come from a model that was not given the ~36 km² around it, or, in the second test, the whole city. Random splits would overstate accuracy ([Ploton et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486894)).
- **Sites are treated as empty:** the density of the surroundings is taken from outside the site only.
- **Benchmarks:** copying the surroundings, the causes alone, a plain regression and a machine-learning model on the same variables (`checks/validation.py`).
- **Robustness:** other divisions into training and test areas, a 1.4 km gap between them, equal city weights, leaving out one driver or group at a time, sites with recorded against estimated floors, and sites near the centre against sites at the city's edge (`pipeline/checks/`).
- **Observed GFA is checked too,** against a laser survey in São Paulo and a published study in Nairobi (v1.2).
- **Fairness:** observed differences from the surroundings are regressed on predicted ones ([Mincer & Zarnowitz 1969](https://www.nber.org/books-and-chapters/economic-forecasts-and-expectations-analysis-forecasting-behavior-and-performance/evaluation-economic-forecasts)). A slope of 1 means that differences are neither exaggerated nor understated. For a 70 ha site it is 0.79 (0.85 for a masterplan in v2.0): where the model predicts 10% more than the surroundings, about 8% more is observed. A masterplan's difference from its surroundings is therefore reduced by about a fifth (section 9).

**Accuracy of v2.1** (average over twenty-four cities, the four Dutch cities counted as one; by city on the [map](../web/))

| Typical error / R² | 9 ha hexagon | 70 ha site | 5 km² area |
|---|---|---|---|
| **The model** | 30.2% / 0.43 | **18.8% / 0.66** | 13.0% / 0.76 |
| The same, city never seen | 30.3% / 0.43 | 18.8% / 0.66 | 13.1% / 0.76 |
| Causes alone | 38.7% / 0.24 | 28.1% / 0.37 | 21.7% / 0.48 |
| Copying the surroundings | 31.0% / 0.38 | 20.0% / 0.61 | 15.0% / 0.70 |
| *v2.0, city map (with amenities)* | *29.3% / 0.48* | *17.8% / 0.69* | *12.3% / 0.79* |
| *v2.0, masterplan* | *30.3% / 0.43* | *18.9% / 0.66* | *13.2% / 0.75* |

- **Much of this accuracy comes from the surroundings.** Copying them reaches an R² of 0.61 by itself, for a 70 ha site. The causes alone reach 0.37 in areas and 0.36 in cities the model has not seen.
- **The range for a single site is wide.** For eight in ten sites of 70 ha, what is built lies between 33% below and 39% above the prediction; for half of them, between 20% below and 15% above. It is the same in cities not seen ([figures](note_corrections.md)).
- **The true error is larger, because observed GFA is partly estimated.** In New York the model is 22% off the official floor area of a 70 ha site, and 15% off our own observed GFA ([figures](note_corrections.md)).
- **For a masterplan nothing changes from v2.0. The city map loses one point,** because it no longer counts shops and services. That is the price of an equation made of causes.
- **Dense places are not predicted too low in general.** The tenth of sites that the model expects to be densest comes out at 100% of what is built. The tenth that *turned out* densest comes out at 81%, as it would in a perfect model with the same scatter (80%) ([test](econometric_tests.md)).
- **The equation captures nearly all there is to learn from these variables:** decision trees on the same variables reach 18.8% / 0.67, and 18.4% / 0.67 when added on top of it.

**Other algorithms and inputs (tested in v1.3, with fourteen variables).** With the same inputs, regression, random forest, neural network and larger trees all landed within one point of each other (16.8–17.7% for a 70 ha site). Adding the density next door (~350 m) would lower the error to 15%, but would under-predict places that act as a centre in low-density surroundings, so it stays out ([tests](transformative_masterplans.md)); station density, lines meeting at a station and network centrality would not lower it ([write-up](algorithms_and_stations_v13.md)).

**At the edge of the city** the typical error of a 70 ha site is 18%, about the same as near the centre (19%). Sites beyond the last buildings have not been tested.

**More cities.** Accuracy on an unseen city rises quickly up to four training cities and little after that ([twelve-city write-up](cities_v08.md)). Further cities serve mainly to check the tool in unfamiliar places.

**Planned for project testing:** a flag for sites unlike anything in the training data ([Meyer & Pebesma 2021](https://arxiv.org/abs/2005.07939)), and the limits on lever effects in section 9.

## 9. Stream B – project testing

*Beside this, and not part of the live model: the [masterplan tool](masterplan_tool.md) of the height model. A site boundary and a plan go in, one page per site comes out. It explains average floors and ground coverage instead of floor area, without the density of the surroundings, amenities or a centre premium. The rules below belong to v2.1.1.*

**Inputs (kept minimal):**
1. Site boundary (drawn on the map or uploaded) – required.
2. Brief: total GFA and main use (residential / office / mixed) – optional, to compare against.
3. Road layout: proposed street centrelines (GeoJSON, Shapefile or GeoPackage; no attributes needed) – optional.
4. Stations: points with a type (train / metro / tram-light rail-BRT / bus) – optional.
5. Amenities: one total number per hectare (shops, food and drink, services, health, education and leisure together; no offices or hotels) – optional (v0.9).

Without a road layout, the site is given a street network typical of the city's built-up areas, so that an empty greenfield site is not treated as unbuildable.

**Process:** replace the streets inside the site with the proposed layout, join it to the existing network, add proposed stations, recompute the variables for the site, and predict. A new station needs its line, so that the stations it reaches can be counted.

**One central figure for a masterplan, with its range (agreed, v1.5 and 23 December 2026).**

1. The tool predicts the site's GFA as an ordinary place, from its position in the city, the proposed stations, stops and junctions, and what the surroundings show beyond their own causes. Being a centre is left out of this step. A station that is new to the area is not averaged with the surroundings, which do not have one; the table below limits what it adds.
2. If the plan's amenities per hectare reach the level of the city's sub-centres, the plan has a centre: the ~70 ha around it get the centre premium, +24% in every city. Amenities have no other effect. This is a scenario, not a finding: whether the plan becomes a centre is a judgement, and the premium could be entirely reverse causality (section 6).
3. The difference from the surroundings is reduced by about a fifth, because the model overstates such differences (section 8). A predicted +39% becomes about +30%.
4. The result is one central figure with its range, compared with the brief. For eight in ten sites of 70 ha, what is built lies between about a third below and about 40% above it (section 8).
5. If the plan has a new station, the central figure counts it at +6%, and the result without the station always stands next to it (agreed on 23 December 2026).

The amenity level of every city is in `pipeline/centre_rule.csv`. The rule is not ready for Riyadh, Dubai, Nairobi, Cairo and Dhaka, where too few shops are mapped to compare a plan with (fewer than 0.3 amenities per hectare in an ordinary place) ([tests](centre_premium.md), section 5). The premium is an average of places that work as centres today, not a promise: shops also follow buildings, so +24% is the top of the plausible range, and the bottom is zero. One premium for all cities fits real centres better than the premium per city used until v2.1, and needs nothing measured in a new city ([test](centre_premium.md)).

**Limits on lever effects.** The model learns from cities as they stand, so its effects are associations. Two of them are limited by what the evidence supports (`pipeline/lever_limits.csv`):

| Lever | The equation says | A masterplan is credited with | Why |
|---|---|---|---|
| Train or metro station at 400 m that reaches 40 others | +23% | **0 to +12%**, all of it height. Central figure: +6% | Top: the height in the level of metros opened since the mid-1980s in seven of our cities (+18% floor area, about two thirds of it height) ([review](chicken_and_egg.md)). Bottom: the [timing test](height_timing.md) does not settle whether the extra floor area near stations is an effect or placement, so it can be nothing. Ground coverage gets nothing. Reasons below |
| Street layout, 50% more junctions | +6% | at most +10% | Published studies ([evidence](lever_evidence_v12.md)) |
| Tram stop, 8 stops instead of 4, being a centre | +28%, +9%, +24% | at most the same | No comparable studies: read them as the upper end, because trams, buses and shops also follow density. For the centre, that could be all of it. In the height model that is being prepared, a plan gets no credit for a tram stop (agreed on 23 December 2026) |

**Why a new station gets less than before** (agreed on 23 December 2026; until then 0 to +18% of floor area):

- **Nothing for ground coverage.** On coverage, the station fails the rule for keeping a driver: 15 of 21 city sets agree, and 16 are needed. Almost half of the effect goes away once the land built over by 1975 and 2000 is held constant (+7.9% becomes +4.3%).
- **0 to +12% for average floors.** This is the part of the old limit that was height. It is a working limit, not an estimate. If stations had been placed alike everywhere, the timing test's own estimate would be +14%, with a range from −10% to +44%.
- **The same on floor area.** Floor area is floors times coverage, so with nothing on coverage a station adds 0 to +12% there too.
- **+6% in the central figure.** The middle of the range is a judgement, not a finding. That is why the result without the station always stands next to it.

**Worked example.** A plan adds a station at 400 m that reaches 40 others, 50% more junctions, and the amenities of a centre. The estimates of the equation would multiply to +61%. The plan is credited with +30%, or +24% without the station:

| | Without the station | **Central figure** | Top of the station's range |
|---|---|---|---|
| Multiplied | 1.06 × 1.24 = +31% | 1.06 × 1.06 × 1.24 = +39% | 1.12 × 1.06 × 1.24 = +47% |
| **Reduced by about a fifth** | **+24%** | **+30%** | **+36%** |
| Eight in ten sites of 70 ha | −15% to +70% | −15% to +75% | −10% to +85% |

*Compared with the same site without these changes; ranges to the nearest 5%. The reduction applies to the station as well, so it adds about 5% here. With neither the station nor the centre, about +5% is left (`pipeline/checks/levers.py`).*

The prediction is a long-run level: if stations add density, they do so over decades.

The limits in the table suit one change at a time. **Proposed, not yet agreed:** one ceiling per site, compared with the brief: the density that one in ten comparable places passes, from a quantile regression calibrated on the city itself ([tests and recommendation](ceiling_and_centres.md), sections 3 to 5). It would replace these limits for a site, and the earlier idea of two predictions.

**Outputs:**
- predicted GFA in the current context (baseline) and under the proposal, as a central figure with its range, with the part added by each lever;
- if the plan has a new station, the same figure without it, next to the first;
- the brief's GFA, and the difference from the prediction;
- whether the plan has the amenities of a centre, and what that adds;
- distribution of density within the site;
- a flag where the site lies outside what the model has learned.

**Evidence on transit effects.** The timing test compares Riyadh and Dhaka, where the metro opened after the buildings, with the other 19 city sets. Next to their stations (at 400 m, reaching 40 others) there is 12% less floor area than in places next door; in the other cities there is 34% more. Once earlier building is held constant, the gap could be chance. **The test does not settle whether the extra floor area near stations is an effect or placement** ([timing test](height_timing.md)). Repeated on 24 December 2026 with Hyderabad and Jakarta added, it still does not ([two new cities](two_new_cities.md)). In Kuala Lumpur, GFA around stations opened in 2015–2017 grew no faster by 2023 than in similar places without one (+0.1%, 95% range −5% to +5%); on land with little built the gain was +13%, with a range that includes zero ([v0.9 write-up](amenities_and_split_v09.md), section 5). Station uplift is therefore shown as possible, not as confirmed. Scenario uplifts are checked against before/after evidence because station locations are not random: areas chosen for new Los Angeles stations already had unusually high employment density, with little change within five years of opening ([Cityscape](https://www.huduser.gov/Portal/periodicals/cityscpe/vol20num1/ch8.pdf)); São Paulo's Line 5 increased built floor area near stations, mostly through more buildings, with effects growing over time ([IDB](https://publications.iadb.org/publications/english/document/Infrastructure-Imprint-Metro-Proximity-and-Property.pdf)); across 632 cities, subways barely change overall population growth but spread development out ([Gonzalez-Navarro & Turner 2018](https://www.nber.org/papers/w24996)); highways decentralised US cities ([Baum-Snow 2007](https://ideas.repec.org/a/oup/qjecon/v122y2007i2p775-805..html)). Transit therefore mostly redistributes development within a city, and uplift builds over 10 years or more.

**Absorption check:** the brief expressed as years of the city's recent growth in built volume (GHS-BUILT-V). A location can justify a density that the city has no demand to fill, and the model cannot see this ([review](literature_review_v12.md), section 4).

**Amenity check:** whether the residents and workers in the brief could support the amenities entered. Otherwise a high amenity number raises the prediction without a basis.

## 10. Precedent finder (removed in v0.9)

The tool compares observed and predicted GFA only. It does not show comparable places. *The [masterplan tool](masterplan_tool.md#6-similar-places) of the height model does show ten named examples (agreed on 24 December 2026). They help to judge a proposed height and do not enter the figures.*

## 11. Limitations

1. Regulation is a major driver with no global dataset; the city level absorbs its city-wide part, and differences within a city stay in the gaps. In New York, floor-area limits explain about 30% of what the tool misses, but they also largely record density that was already there ([test](zoning_new_york.md)).
2. Tall buildings without a recorded floor count are estimated too low (section 7.4) – the most relevant places for centres. In Dubai, Manila and Tokyo this probably pulls predictions for dense places down ([test](dense_places_and_cities.md), section 3).
3. Model relationships are associations; neighbouring sites also share unobserved causes. Scenario uplifts are checked against before/after evidence, not taken as causal. Only stations have been put to a test of timing, and it does not settle the question ([timing test](height_timing.md)). Being a centre is the least causal of them: shops and offices follow residents as well as attract them. The effect of jobs within reach is a citywide pattern, not something one plan can claim to add ([test](interactions_fixed_effects.md)).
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
