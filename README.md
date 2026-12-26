# spatial_modelling

**[Open the city map](web/)** – observed and predicted floor area (GFA) for twenty-four cities: Amsterdam, Rotterdam, The Hague, Utrecht, London, Prague, Rome, Istanbul, Dubai, Riyadh, Cairo, Nairobi, Dhaka, Bangkok, Kuala Lumpur, Singapore, Manila, Seoul, Tokyo, Sydney, New York, Houston, São Paulo and Santiago.

The tool estimates how much floor area a location can sustain, from worldwide data only, and compares it with what is built. It is made for masterplanning: which conditions – position in the city, public transport, streets, being a centre – go with which density? One regression covers all cities, with the same data and rules in each, on hexagons of about 10 ha (H3 resolution 9): every variable has one effect that can be read and questioned.

## Documents

**Start here**
- [Methodology v2.1.1](docs/methodology.md) – what the tool does and why
- [Do stations, access and the centre drive density?](docs/causes_first.md) – v2.1: why the tool gave train stations so little effect, and the equation that starts from causes
- [Do we have the right variables?](docs/right_variables.md) – v2.1: jobs, secondary centres, population and network position tested against each other in 24 cities, and the eight variables in use
- [Interactions and fixed effects](docs/interactions_fixed_effects.md) – v2.1: which fixed effects are in the equation, why no more are needed, and why interactions are left out
- [Would the regression stand up to an academic review?](docs/econometric_tests.md) – precision, the two-way link with the surroundings, unmeasured causes, other samples and settings
- [Which came first, the station or the density?](docs/chicken_and_egg.md) – two papers, a test in our own cities, and what it means for explaining density and for masterplans
- [Six lightly regulated cities, and the Dutch cities like the others](docs/cities_v20.md) – v2.0: why these cities, how well they were predicted blind, whether the variables count for more where rules bind less, and what the Dutch switch changed
- [Could the model do without the surroundings and the amenities?](docs/causes_only.md) – tests of a model built on causes only: access, centrality, geography
- [Are planning rules the missing cause?](docs/zoning_new_york.md) – floor-area limits tested in New York, and a check of its observed GFA
- [Dense places, and multipliers by city](docs/dense_places_and_cities.md) – tests: dense places are not predicted too low in general, but towers are under-recorded in some cities; what city-specific multipliers would add
- [From building height to floors](docs/floor_height.md) – v1.8: metres per floor measured in every city instead of 3 m, how it is done step by step, and how it was tested
- [Towers and stepped buildings](docs/building_parts.md) – v1.9: floors from the parts of a building, one rule for all cities, checked against official floor area in New York; what was not transferable
- [Access to jobs, prices and building heights](docs/access_prices_heights.md) – tests: access, travel times and prices add nothing once the surroundings are known; a finer height map improves observed GFA (in use since v1.7)
- [One regression](docs/regression_v16.md) – v1.6 to v2.0: the switch from machine learning to one regression, and what research says about the choice
- [Which variables matter](docs/variables_v15.md) – v1.5: eight variables instead of fourteen, how much each one goes with density, and whether they overlap
- [What counts as a centre, and a ceiling for a site](docs/ceiling_and_centres.md) – the centre definition in use and how it was tested; a ceiling that depends on the city and the place (proposal).
- [How much more GFA comes with being a centre](docs/centre_premium.md) – the premium of a centre by city, and the rule that gives it to a masterplan (agreed).
- [Transformative masterplans](docs/transformative_masterplans.md) – does the model copy local density, and how does it treat a place that becomes a centre (tests).
- [Algorithms and stations](docs/algorithms_and_stations_v13.md) – v1.3: why a more modern algorithm adds little, whether interchanges matter, stations not yet open removed
- [São Paulo, Nairobi and limits on the levers](docs/cities_v12.md) – accuracy by city, checks against independent data, known weaknesses
- [How much can a lever change density?](docs/lever_evidence_v12.md) – published evidence on stations, streets, main roads and amenities

**The height model and the masterplan tool** (not in the map)
- [What drives height, and what drives ground coverage?](docs/height_drivers.md) – average floors and coverage explained separately, without the density of the surroundings
- [Did the station come before the height?](docs/height_timing.md) – a timing test of the station effect: not settled
- [Tall buildings](docs/tall_buildings.md) – a second measure of height, the floors that the tallest tenth of the floor area reaches: right where floors are recorded, too low where they are estimated
- [Terrain, scarce land and airport limits](docs/terrain_airports.md) – slope goes with less ground coverage but not with height (borderline: Istanbul and São Paulo, the two hilliest cities, point the other way); land lost to water or slopes shows nothing; near runways a warning, not a cap
- [The height model](docs/height_model.md) – average floors, tall floors and ground coverage from seven drivers: which effects hold, the range for a site, and a test on made-up data that shows what happens if stations were placed where buildings are already tall
- [One rule for the main centre of every city](docs/main_centres.md) – counting business services finds the largest business centre in 13 of 18 cities, one short of what was needed: not adopted
- [Published business centres as main centres](docs/published_centres.md) – all effects with the present and the published centres side by side; closeness to a centre goes with taller buildings, but made-up data show that its size cannot be trusted, so it is a description and not an effect
- [Smaller centres](docs/smaller_centres.md) – buildings near a smaller centre are about 5% taller, in every city; about a third of this comes from the centres themselves. The list of drivers stays as it is
- [Errors in the height data](docs/height_errors.md) – many floors are estimated, not recorded. Correcting for this hardly changes the effects, with or without the 10 m height map; the corrected effects stand beside the main result
- [How well the height model works](docs/height_validation.md) – tested on cities and world regions it has not seen, on recorded floors only and on new neighbourhoods, against two simple rules: right to about 20% on average floors, hardly better there than distance to the main centre alone; it fails in Seoul, Istanbul, Singapore, Cairo and Prague
- [Cities with a new metro that could be added](docs/new_metro_cities.md) – twelve candidates, and how much each would help to tell a real station effect from placement
- [Hyderabad and Jakarta](docs/two_new_cities.md) – two cities that played no part in the model. On average floors it is right to about 16% and 9% there, but it fails on tall floors in Jakarta. The timing test of the station effect, repeated with them, is still not settled: Jakarta has 45% more floors next to its new metro stations, Hyderabad 6%
- [The baseline an improved height model has to beat](docs/baseline.md) – copying the height of the next blocks misses by 12% in the eight cities with recorded floors, the height model by 24%, distance to a main centre alone by 25%. With observed against expected floors for every city on [one page](docs/baseline.html), and the [240 largest misses](docs/baseline_misses.csv) with a likely reason
- [Candidate study cities](docs/study_cities.md) – what the public records of New York, Seoul, São Paulo, Tokyo, Houston and Sydney really hold on land values, planning limits, floors and building age, how the land values are made, and which cities we suggest. Nothing is fitted
- [The masterplan tool](docs/masterplan_tool.md) – a site boundary and a plan go in, one page in plain language comes out: expected floors, coverage and floor area with their ranges, what a new station or new streets could add, what finished projects reached against the buildings around them, similar places, and how well the model works in that city. In 8 of the 24 cities it works on every measure, in Seoul on none
- [The spatial height model](docs/spatial_model.md) – one equation with drivers, main centres and what neighbours share, to ask how tall a new place could be. It describes places as they are as well as copying the surroundings does (typical error 11%), but 34 finished projects stand twice as high as it expects and only 8 lie inside its range, so the range must not be used for a masterplan. All results on [one page](docs/spatial_model.html)
- [Finished projects in the spatial height model](docs/planned_projects.md) – 101 planned projects, drawn by a rule and not by fame, in the same equation. They stand at 1.2 times what it expects on average (the well-known ones at 1.9 times), but single ones at 0.3 to 5.0 times. Two of four tests fail, both by little, so worldwide data cannot give the height of a project. All results on [one page](docs/planned_projects.html)
- [Corrections to the text of v2.1.1](docs/note_corrections.md) – what the text claimed beyond the tests, and what it says now

**Background**
- Literature: [latest review](docs/literature_review_v12.md), [theory review](docs/theory_review_v1.md) and [first review](docs/review_literature_v1.md)
- [Methods review](docs/methods_review_v2.md): LandScan, WorldPop, spatial econometrics, skewed densities

**Earlier versions**
- [v1.1](docs/model_review_v11.md) floors, centres and model review · [v1.0](docs/cities_v10.md) Manila, Rome, Seoul, Singapore · [v0.9](docs/amenities_and_split_v09.md) amenities, split prediction, lever checks · [v0.8](docs/cities_v08.md) Sydney, Tokyo, New York, Prague
- [Accuracy review 1](docs/accuracy_review_v1.md) and [2](docs/accuracy_review_v2.md) · [Kuala Lumpur](docs/kuala_lumpur_v1.md) · Dutch pilot [1](docs/pilot_nl_v1.md) and [2](docs/pilot_nl_v2.md)

## Code

- `pipeline/` – from raw data to predictions; [step-by-step guide](pipeline/README.md)
- `pipeline/checks/` – tests of the current model
- `web/` – the map: one static page and its data. It is published at https://bmichel099.github.io/spatial_modelling/web/ on every push to `main`
- `data/` is not in the repository: the scripts download everything from public sources

Python packages: duckdb, geopandas, h3, rasterio, lightgbm, scikit-learn, scipy, shapely, pyproj, pyarrow, cityseer.
