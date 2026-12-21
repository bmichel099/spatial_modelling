# Expected density tool – methodology

**Version 1.0 – draft for agreement (21 December 2026)**

This document records the methodology agreed so far for a tool that estimates the building density (GFA) a location can sustain, compares it with what exists, and tests masterplan briefs against it. It will be revised as the pilot produces evidence.

| Version | Change |
|---|---|
| 0.1 | Literature review, driver tiers, data sources, model outline |
| 0.2 | Within-city "expected", space syntax, embeddings, pilot cities, free tooling |
| 0.3 | Reframed around site-level GFA scenarios and the brief |
| 0.4 | Two streams, new-centre focus, high-level land use, Dubai / Riyadh / Kuala Lumpur, data-poor strategy |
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

The practice plans new neighbourhoods – small to large – on the edge of the core urban area of existing cities, and often aims to create a **new centre** there. The tool helps answer: *what density, and what kind of centre, can this location sustain – now, and under which conditions?*

It has two streams:

- **Stream A – City diagnostics (no project input).** For each city: which factors drive density, where actual density sits above or below what the city's own market delivers elsewhere, and where existing centres are. This stream tests whether the tool works before it is applied to any project.
- **Stream B – Project testing.** Upload a site boundary, the brief (GFA by land use) and the masterplan layout, plus any infrastructure (new station, road link). The tool returns the GFA the site sustains today and under the proposal, the type of centre the conditions support, and the conditions needed for the brief.

## 2. Principles

1. **Build on urban economics.** The structure follows established models of urban density: densities fall with distance from centres, with city-specific levels and gradients ([Bertaud & Malpezzi 2003](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf); [Liotta, Viguié & Lepetit 2022](https://arxiv.org/abs/2111.02112)), height responds to land value and construction cost ([Ahlfeldt & McMillen 2018](https://eprints.lse.ac.uk/84873); [Ahlfeldt & Barr 2022](https://researchonline.lse.ac.uk/id/eprint/112791)), and larger cities develop sub-centres ([McMillen & Smith 2003](https://ideas.repec.org/a/eee/juecon/v53y2003i3p321-338.html)).
2. **Only use drivers that can be known before development.** No variables that are themselves outcomes of density (population density, night lights, existing building form, land prices). One deliberate exception since v0.9: amenity density, because a masterplan sets it. It is partly an outcome of density, so its effect is read as a consistency check, not as a cause.
3. **Machine learning must beat the economics baseline on unseen cities.** A flexible model is only used if it outperforms the classic density-gradient model in leave-city-out tests.
4. **Test where the truth is known before trusting it where it is not.** Every step is validated in cities with official building data before being applied to data-poor cities.
5. **State uncertainty.** The output is a single predicted GFA, always shown with the typical error for a site of that size.

## 3. Spatial unit and outputs

- **Unit:** H3 resolution 9 hexagons, used for the model, the map and all outputs: average area 105,333 m² (about 10.5 ha; about 9 ha at Dutch latitudes), average edge 200.8 m, roughly 350–400 m across (computed with h3-py; see the [H3 resolution table](https://h3geo.org/docs/core-library/restable)).
  - Why not resolution 10 (≈1.5 ha)? Single small hexagons are not predictable from location (Dutch pilot: R² 0.05–0.18).
  - At resolution 9: R² 0.27–0.31 in cities the model has seen, 0.25–0.28 in unseen cities ([review](review_literature_v1.md)).
  - Why not resolution 8 (≈74 ha)? It is more accurate (0.45–0.49 / 0.34–0.37) but too coarse to show where density goes within a masterplan. Site totals for large sites reach similar accuracy anyway, because they add up many resolution-9 cells.
- **Output per hexagon:** observed GFA, predicted GFA and the difference, in m² per hectare of land including streets and open space (10,000 m² per hectare = floor area ratio 1). Building data are collected at finer resolution and summed to resolution 9.
- **Main land use per hexagon** (kept in the data for project testing, not shown on the map since v0.9): residential / office / mixed-use, from the share of floor area in each use (threshold to be agreed, for example 75% for a single use). Industrial and logistics is a fourth class used in training only, so that low-rise sheds on city edges do not distort the office signal. Hotels count as mixed-use for now.
- **Centre type per district or site:** residential neighbourhood / local mixed-use centre / sub-centre / CBD-level centre (section 6).
- **Study area per city:** the [GHSL urban centre](https://human-settlement.emergency.copernicus.eu/ghs_smod2023.php) (degree-of-urbanisation class 30, 2020) that contains the city centre. For the largest metropolises (Tokyo, New York) it is clipped to 25 km from the centre to keep the street-network computation feasible, so their outer edges are not covered.
- **Site level:** total GFA (sum of hexagon FSI × hexagon area within the site), with the typical error measured for sites of that size as if they were empty (surroundings taken from outside the site only).

## 4. Defining "expected"

### 4.1 Common relationship, city-specific calibration

- **One model learns the common relationship** between density and its drivers from all pilot cities (how density responds to accessibility, transit, street network, centres, land constraints).
- **Each city gets its own level:** its predicted total GFA equals its observed total (v0.9; before, the Dutch cities took their level from satellite data). There are no city-specific variables, slopes or modules: the same model and the same worldwide data apply to every city.
- "Expected" therefore means: *what this city's market typically delivers at a location with these characteristics.*

This mirrors standard practice in urban economics, where density and rent gradients are estimated city by city and compared across cities. Liotta et al. find that 100% of 192 cities show the expected negative density gradient, with polycentricity, informality and amenities flattening gradients ([arXiv](https://arxiv.org/abs/2111.02112)); Bertaud & Malpezzi find regulation and natural constraints are the most consistent drivers of how spread out cities are ([paper](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf)). In statistical terms it is a multilevel model: common effects plus city-level intercepts and slopes.

### 4.2 One prediction in two steps (v0.9)

- **Baseline:** the GFA per hectare that goes with the density of the surroundings (0.6–1.4 km away).
- **Uplift:** what the site's own public transport, street layout, main roads, amenities and location add or take away, each measured as its own value and as the difference from the surroundings.
- **Predicted GFA = baseline + uplift parts.** The parts add up exactly, so the map can show how each prediction builds up.
- **Difference = observed − predicted GFA.** It replaces the typical / achievable range and the under-provision flag used until v0.8.

### 4.3 Safeguards

1. **City-wide under-building is invisible by design.** A height-capped city looks "normal" against itself ([Bertaud & Brueckner 2005](https://ideas.repec.org/a/eee/regeco/v35y2005i2p109-125.html)). A global "market potential" view ([Jedwab, Barr & Brueckner 2022](https://ideas.repec.org/a/eee/juecon/v132y2022ics0094119022000833.html)) is a possible later layer.
2. **No coordinates or satellite embeddings in the expected model.** Since v0.7 the density of the *surrounding area* (0.6–1.4 km, the site and its immediate neighbours excluded) is a driver: it is known context for a new site and the largest accuracy gain. The consequence: gaps now show sites that differ from their surroundings, not whole districts that are under-built compared with the rest of the city.
3. **A gap is not automatically an opportunity.** Heritage areas, parks, airport safeguarding zones, recent construction and data errors are masked before gaps are flagged.

## 5. Drivers

Only drivers that can be computed for any city from worldwide open data are used (18 since v0.9): Overture Maps (streets, stops, amenities, water, parks) and GHSL (jobs proxy, residents). Public-transport timetables are not used in the core model: they added at most 0.04 R² in the Dutch pilot and are not available everywhere.

| Group | Variables (18) | Influenced by |
|---|---|---|
| Surroundings | Density of the surrounding area: mean log FSI of built sites 0.6–1.4 km away (v0.7) | Fixed (existing city) |
| Market access | Jobs and residents reachable by car, gravity-weighted, relative to the city's median (v0.6.1) (≈7% less weight per minute, as in the [IGC Cities Spatial Model](https://cran.r-project.org/web/packages/IGC.CSM/index.html) defaults); jobs proxy = GHSL non-residential volume, destinations within 2.5 km excluded | Public investment (roads) |
| Centre | Car travel time (÷ city median) and straight-line distance (÷ city radius) to the city centre | Fixed / public investment |
| Public transport | Walking distance to the nearest train, metro and tram stop (capped at 5 km: "none nearby"); number of stops within 800 m | Public investment |
| Street network | Local integration (angular, 800 m), junction density (800 m), city-scale choice (NACH, 4.8 km) | **Masterplan** (local) / public (city-scale) |
| Main roads (v0.8) | Length of trunk, primary and secondary roads per km² within 800 m; distance to the nearest one (capped at 5 km) | **Masterplan** / public investment |
| Amenities (v0.9) | Shops, food and drink, daily services, health, education and leisure per hectare (offices and hotels not counted) over the ~70 ha around the hexagon, relative to the city average | **Masterplan** (also partly an outcome of density) |
| Setting | Distance to large water, large parks and motorways | Fixed / masterplan |
| Excluded | Population density, night lights, existing building form, land prices | – (outcomes, not drivers) |

**Public-transport types.** Four types are recognised in data and in user input:
1. Train: national or regional rail.
2. Metro: grade-separated, including MRT, light metro and monorail.
3. Tram, light rail or BRT: street-level with priority lanes.
4. Bus.

How stops are classified from Overture / OpenStreetMap (v0.8): a station that serves several modes counts for each of them (an interchange such as Amsterdam Amstel is both a train and a metro station). Light rail that runs mostly on streets (at grade, within 12 m of a road centreline, with no metro track within 150 m) counts as tram, for example Sydney's light rail or Tokyo's Toden Arakawa line; segregated light rail counts as metro.

Effects differ by type in the literature:
- commuter-rail stations show larger property-value effects than light rail or metro ([Debrezion, Pels & Rietveld 2007](https://link.springer.com/article/10.1007/s11146-007-9032-z));
- effects vary with rail type and with how long a line has been open ([Mohammad et al. 2013](https://ideas.repec.org/a/eee/transa/v50y2013icp158-170.html));
- Seoul's median-lane BRT led owners to replace houses with apartments, with land-price premiums up to 10% within 300 m for homes and over 25% within 150 m for non-residential uses ([Cervero & Kang 2011](https://ideas.repec.org/a/eee/trapol/v18y2011i1p102-116.html)).

In the Dutch data, separate types add no accuracy over one "nearest station" distance (R² 0.32 / 0.26 vs 0.32 / 0.27). The fitted lever sizes still differ (rail +20%, metro and tram +14% for a stop moving from 2 km to 400 m). Types are kept because the cost is low and other cities differ. BRT is hard to identify in Overture/OpenStreetMap, so existing BRT may be under-counted.

**Street layout.** Densities follow movement in the street grid ([Hillier 1996](https://discovery-pp.ucl.ac.uk/id/eprint/1403); [Berghauser Pont, Stavroulaki & Marcus 2019](https://ideas.repec.org/a/sae/envirb/v46y2019i8p1549-1564.html)). In the Dutch data, removing the street-network measures costs 0.03–0.04 R², and moving local layout from the 25th to the 75th percentile goes with +9% expected FSI. Street grids and density were built together, so this is association, not proof of cause.

**Space syntax.** Normalised angular choice and integration (NACH/NAIN) were designed to compare cities of different size ([Hillier, Yang & Turner 2012](https://discovery.ucl.ac.uk/id/eprint/1389938/)); network centrality combined with built density has been shown to explain pedestrian movement across cities ([Berghauser Pont, Stavroulaki & Marcus 2019](https://ideas.repec.org/a/sae/envirb/v46y2019i8p1549-1564.html)). Measures are computed consistently for every city on Overture / OpenStreetMap networks (candidate tool: [cityseer](https://arxiv.org/abs/2106.15314); its angular measure to be checked against Depthmap definitions). The practice's internal space syntax models can later be used to check these values and to feed in proposed layouts. Internal data is never committed to this public repository.

## 6. Centres and land use

The practice aims to create new centres, so centres are modelled explicitly.

1. **Identify existing centres in each city.** Clusters of high non-residential floor-area density, following the sub-centre identification literature ([McMillen & Smith 2003](https://ideas.repec.org/a/eee/juecon/v53y2003i3p321-338.html), which find the number of sub-centres rises with population and commuting costs), using floor area in place of employment.
2. **Classify districts** into residential neighbourhood / local mixed-use centre / sub-centre / CBD-level centre, from intensity (relative to the city) and main land use.
3. **Model centre potential** from conditions that exist *before* a centre forms – accessibility (transit node, road junction, city-scale integration), the population and jobs within reach, and distance from competing centres. Distance to the site's own future centre is not used as a driver, as that would be circular.
4. **Output for a site:** how closely its conditions resemble each centre type, and which levers would move it up the hierarchy (for example from "residential neighbourhood" to "mixed-use sub-centre").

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
| Official | National / city 3D data: [3D BAG](https://3dbag.nl) (Netherlands), PLATEAU (Japan), PLUTO (New York), [BD TOPO](https://www.data.gouv.fr/datasets/61489083dc4223219e50cc35) (France) | Pilot cities with official data |
| Satellite / modelled | [GHS-BUILT-H](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_H) and [GHS-BUILT-V](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_V) (100 m; volume 1975–2030 in five-year steps, later epochs projected) | Global |
| Satellite / modelled | [WSF 3D](https://geoservice.dlr.de/web/datasets/wsf_3d) (90 m) | Global |
| Satellite / modelled | [3D-GloBFP](https://essd.copernicus.org/articles/16/5357/2024/) (building level, 2020; R² 0.66–0.96 by region) | Global |
| Satellite / modelled | [Google Open Buildings 2.5D Temporal](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1) (annual 2016–2023, heights capped at 100 m) | Africa, South and South-East Asia, Latin America and the Caribbean – includes Kuala Lumpur, not the Gulf |
| Satellite / modelled | [GlobalBuildingAtlas](https://zenodo.org/records/18361667) (building level, worldwide; CC BY-NC 4.0) | Benchmark only: ranks Dutch sites less well than the tool's footprint method (0.75 vs 0.80) |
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

## 8. Models and validation

1. **Baseline:** a density-gradient regression (log FSI on distance to the centre) with a level per city, as the benchmark the main model must beat.
2. **Main model (v0.9):** a baseline with one slope on the density of the surroundings, then one global gradient-boosted tree model (LightGBM) for the uplift, on the drivers in section 5 and their differences from the surroundings, fitted at H3 resolution 9, with:
   - shallow, heavily regularised trees (15 leaves, ≥ 50 sites per leaf), which transfer far better between places than deeper trees in the Dutch pilot;
   - [monotone constraints](https://lightgbm.readthedocs.io/en/latest/Parameters.html#monotone_constraints) on the transport, street and road levers are off: they lower accuracy (R² at 70 ha 0.67 against 0.69). Only amenities are constrained (more amenities never lower the prediction), which costs nothing;
   - driver attributions (SHAP), grouped into public transport, street layout, main roads, amenities and location.
3. **City level:** each city's predicted total GFA equals its observed total. Nothing else is city-specific.
4. **Training cities:** one model trained on every city with ground truth (official or satellite/footprint): sixteen since v1.0, in five regions. Before neighbourhood context was added, a Dutch-trained model did not transfer to Kuala Lumpur (R² 0.03). Accuracy on an unseen city rises from 0.32 (one training city) to 0.43 (four) and stays at 0.44 from six to eleven. A training city from the same region matters only for close twins (the Dutch cities, Dubai and Riyadh: up to 0.03); New York and Sydney score 0.69 and 0.48 with no city from their region. With twelve cities, a new city is predicted almost as well as a trained one, so further cities serve mainly to check the tool in unfamiliar city types ([twelve-city write-up](cities_v08.md)).
5. **Validation:**
   - site errors measured as if the site were empty: surroundings from outside the site, and a model that has not seen the ~36 km² around it (v0.9; the v0.7–v0.8 errors for 70 ha and 5 km² were too low);
   - leave-city-out and spatial-block cross-validation, never random splits ([Ploton et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486894));
   - area of applicability for every site ([Meyer & Pebesma 2021](https://arxiv.org/abs/2005.07939));
   - the degradation, tall-building and before/after tests in section 7.3;
   - estimated effects compared with published magnitudes, for example average building height rising about 18% when city income doubles ([Lall, Lebrand & Soppelsa 2021](https://documents1.worldbank.org/curated/en/551511618021559759/pdf/The-Evolution-of-City-Form-Evidence-from-Satellite-Data.pdf)).

## 9. Stream B – project testing

**Inputs (kept minimal):**
1. Site boundary (drawn on the map or uploaded) – required.
2. Brief: total GFA and main use (residential / office / mixed) – optional, to compare against.
3. Road layout: proposed street centrelines (GeoJSON, Shapefile or GeoPackage; no attributes needed) – optional.
4. Stations: points with a type (train / metro / tram-light rail-BRT / bus) – optional.
5. Amenities: one total number per hectare (shops, food and drink, services, health, education and leisure together; no offices or hotels) – optional (v0.9).

Stations and amenities are entered together: in existing cities most of what goes with a station runs through the shops and services around it, so a station without amenities shows almost no uplift ([v0.9 write-up](amenities_and_split_v09.md), section 4).

Without a road layout, the site is given a street network typical of the city's built-up areas, so that an empty greenfield site is not treated as unbuildable.

**Process:** replace the streets inside the site with the proposed layout, join it to the existing network, add proposed stations, recompute the drivers for the site and a 3–5 km buffer, and predict. Recomputing street measures needs Python (cityseer) on a small server; it cannot run in a static web page.

**Outputs:**
- predicted GFA in the current context (baseline) and under the proposal, with the part added by each lever;
- the brief's GFA, and the difference from the prediction;
- centre type the conditions support;
- distribution of density within the site;
- a flag where the site lies outside what the model has learned.

**Evidence on transit effects.** In Kuala Lumpur, GFA around stations opened in 2015–2017 grew no faster by 2023 than in similar places without one (+0.1%, 95% range −5% to +5%); on land with little built the gain was +13%, with a range that includes zero ([v0.9 write-up](amenities_and_split_v09.md), section 5). Station uplift is therefore shown as possible, not as confirmed. Scenario uplifts are checked against before/after evidence because station locations are not random: areas chosen for new Los Angeles stations already had unusually high employment density, with little change within five years of opening ([Cityscape](https://www.huduser.gov/Portal/periodicals/cityscpe/vol20num1/ch8.pdf)); São Paulo's Line 5 increased built floor area near stations, mostly through more buildings, with effects growing over time ([IDB](https://publications.iadb.org/publications/english/document/Infrastructure-Imprint-Metro-Proximity-and-Property.pdf)); across 632 cities, subways barely change overall population growth but spread development out ([Gonzalez-Navarro & Turner 2018](https://www.nber.org/papers/w24996)); highways decentralised US cities ([Baum-Snow 2007](https://ideas.repec.org/a/oup/qjecon/v122y2007i2p775-805..html)). Transit therefore mostly redistributes development within a city, and uplift builds over 10 years or more.

**Absorption check:** the brief expressed as years of the city's recent growth in built volume (GHS-BUILT-V).

## 10. Precedent finder (removed in v0.9)

The tool compares observed and predicted GFA only. It does not show comparable places.

## 11. Limitations

1. Regulation is a major driver with no global dataset; the city calibration absorbs it, and known caps can be entered as constraints.
2. Satellite heights are weakest for tall buildings – the most relevant places for centres.
3. Model relationships are associations; scenario uplifts are checked against before/after evidence, not taken as causal. Amenity density is the least causal of them: shops follow residents as well as attract them.
4. In master-planned cities (Dubai, Riyadh), density partly reflects past developer and government decisions rather than market fundamentals.
5. The tool estimates what a location sustains, not market absorption, phasing or viability.
6. Global land-use detail is limited (high-level classes only).
7. Very large metropolises are clipped to 25 km from the centre (Tokyo, New York, Seoul, Manila) because of street-network computing time, so their outer edges are not yet covered.
8. Footprints are needed for every city: GHSL volume alone gives density levels 1.5–2.6 times the footprint method's in the cities tested ([twelve-city write-up](cities_v08.md)).

## 12. Pilot and phasing

1. **Dutch cities (Amsterdam, Rotterdam, The Hague, Utrecht):** build the pipeline with official heights and land use; run the degradation test.
2. **Kuala Lumpur:** first practice city; satellite and annual heights; MRT before/after test.
3. **Dubai and Riyadh:** satellite-only diagnostics; tall-building check.
4. **London (v0.7.1):** footprint-based density (the planned lidar check was dropped).
5. **Tokyo, New York, Sydney, Prague (v0.8):** broaden the common relationship to five world regions.
6. **Stream B:** site boundary, road layout and station inputs; scenarios. On hold until the levers are agreed.

No city-specific modules (local zoning data, timetables, equilibrium models such as the Cities Spatial Model) are added for now.

## 13. Tools

Free and open-source only. Public-transport timetables (GTFS) were tested in the Dutch pilot but are not part of the core model. Google Earth Engine is free only for non-commercial use ([terms](https://earthengine.google.com/noncommercial)), so data are downloaded directly (GHSL on AWS, Overture on AWS, Google Open Buildings on Google Cloud Storage). Processing in Python (DuckDB, GeoPandas, h3, cityseer, LightGBM). The city map (Stream A) is a static map application hosted free on [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/about-github-pages). Project testing with a road layout needs a small Python server (free hosting options to be confirmed in phase 5).

## 14. Open points

- **Planning era:** not adopted. It helps with Dutch construction years, but the worldwide proxy (GHS-AGE) adds nothing ([pilot iteration 2](pilot_nl_v2.md), section 7).
- **Default street layout** for sites without a layout: proposed as the city's median street measures in built-up areas.
- **Hosting** of the project-testing server (phase 5).

- Single-use threshold for the main land-use class (proposed 75% of floor area).
- Format and coverage of the practice's internal space syntax data (on hold).
- Hindcasts on past projects (on hold).
