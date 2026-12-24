# Checks

Run from `pipeline/`, after `model.py` (and `centres.py` for those on centres).

| Script | Question |
|---|---|
| `validation.py` | Do accuracy and the choice of variables hold up? Other area divisions, a gap between training and test areas, equal city weights, one variable or group left out at a time, a flexible model as yardstick (also in new cities), centre against edge, dense against sparse places, one premium for centres or one per city |
| `interactions.py` | Does the equation need more fixed effects, or interactions between variables? (No: the fixed effects that matter are in, and interactions add nothing to the prediction) |
| `econometrics.py` | What a reviewer would ask for: descriptive statistics, all coefficients with errors clustered three ways, what is left in space, the density of the surroundings as an endogenous variable, unmeasured causes, other samples, units and settings, dense places ([write-up](../../docs/econometric_tests.md)) |
| `validation_v20.py` | The same questions as `validation.py` for the equation of v1.6 to v2.0 |
| `variables.py` | Which variables matter, by how much, and do they overlap? Drops them one at a time and compares short lists (with the trees, when the list was cut); shows the regression step by step, and tries every dropped variable again in it |
| `levers.py` | What does a station, a tram stop, more junctions or a centre go with, and what is a masterplan credited with, with and without a new station (`lever_limits.csv`)? |
| `centres_two_steps.py` | Would a separate model for centres predict GFA better? (No) |
| `recorded_floors.py` | Is accuracy as good where floors are recorded as where they are estimated? (Yes) |
| `floor_model.py` | How far off are estimated floors, in a known and in a new city, and against Google heights? Do they flatten real differences? Would a correction for building size help in every city? (No) |
| `dutch_official.py` (data: `dutch_download.py`) | Is observed GFA right in the four Dutch cities, against the official 3D model and building register? |
| `ground_truth.py` | Is observed GFA right where independent measurements exist? São Paulo against a laser survey, Nairobi against a published study |
| `regulation.py` | Do the variables work differently in cities where planning rules shape less of what is built? (Broadly the same; streets perhaps more, stations less, but six cities are too few to be sure) |
| `new_cities.py` | How well are cities predicted before the model has learned anything from them? |
| `later_growth.py` | Does a gap between observed and predicted density foretell growth? Nairobi, 2004 to 2015 |
| `algorithms.py` | Would a more modern algorithm predict better from the same inputs? Regression, trees, random forest, neural network and a simplified graph neural network, under strict and lenient tests |
| `station_drivers.py` | Do the number of stations around, the lines meeting there and the part of the network within 30 minutes improve the prediction? (Not the prediction; the part of the network reached is in the equation since v2.1 because it describes a station better than its type) |
| `dense_places.py` | Are dense places predicted too low, and do drivers count for more there? (Not in general; where towers have no recorded floors, probably yes) |
| `city_multipliers.py` | How much do multipliers differ between cities, and would city-specific ones predict better? (They differ; the gain is small) |
| `job_access.py` | Do jobs within reach by car or rail, rush-hour travel times, home prices or rents improve the regression? (No, once the surroundings are known) |
| `height_map_test.py` | Does an open 10 m height map improve the estimated floors? (Yes, in use since v1.7) |
| `building_parts_test.py` | Do the parts of a building give the right floor area? New York, against official floor area (Yes: typical error 35% to 14%) |
| `height_products.py` | Would a worldwide dataset with a height per building improve our floors? 3D-GloBFP and GlobalBuildingAtlas, on counted floors (No: both are far too low on towers) |
| `causes.py` | Could the model do without the density of the surroundings and the amenities, and use only causes: access, centrality, geography? (Not yet: it gets about half-way) |
| `causes_first.py` | Where does the effect of a station go, and can causes lead the model? (Amenities hide two thirds of it; stations weighted by how much of the network they reach work best; a model that starts from causes is as accurate as the tool) |
| `order_of_events.py` | Which came first, the station or the density? (Across a city, places near brand-new metros look as dense as near old ones: that is placement. Between neighbours, new metros show no gain and older ones do; whether that gain is an effect is not settled, see `height_timing.py`) |
| `height_drivers.py` | What drives height (average floors), and what drives ground coverage? One equation from drivers alone, without the density of the surroundings (Rail stations and tram stops go with height; street junctions, water and parks only with coverage; minutes to the main centre and access to jobs hide each other) |
| `height_drivers_more.py` | The same test in more detail: the rule for keeping a driver, coverage, the weight of every city and the result without it, sites of ~70 ha, and what was looked at after the result |
| `height_final.py` | The final list of drivers, judged again by the same rule: one measure of position, coverage on land that is not water or park, eight cities with recorded floors (Minutes to the main centre now passes; the park drops out) |
| `height_timing.py` | Do rail stations make buildings taller, or were they put next to tall buildings? Compares Riyadh and Dhaka, where the metro opened after the buildings, with the other cities (Not settled. How each result is read was written down first: [height_timing.md](../../docs/height_timing.md)) |
| `tall_buildings.py` | Are the floors of the tallest tenth of a place right? (Yes where floors are recorded; towers about 30% too low where they are estimated. Giving estimates their missing spread back failed the test: [tall_buildings.md](../../docs/tall_buildings.md)) |
| `height_terrain.py` | Do slope, land lost to water or slopes, and airports matter for height? (Slope only for coverage, where it is borderline: Istanbul and São Paulo, the two hilliest cities, point the other way; land lost for nothing; a quarter of the tall buildings near runways exceed the common limit, so no cap: [terrain and airports](../../docs/terrain_airports.md)) |
| `height_model.py` | Checks on the height model (`../model_height.py`): the same result from the older scripts, tall against average floors, access to jobs instead of minutes, land built over in 1975, the range of a site, every city, the main centres ([the height model](../../docs/height_model.md)) |
| `business_centre.py` | Could one rule, counting business services, find the main centre of every city? (13 of 18 within 2 km of the largest published prime location, 14 needed: not adopted, no model uses it) ([main centres](../../docs/main_centres.md)) |
| `published_centres.py` | Published business centres instead of the present, mostly historic ones: what changes? (Closeness goes with +13% instead of +9% on average floors; the other drivers hardly move) ([published centres](../../docs/published_centres.md)) |
| `centre_simulation.py` | Offices cluster where buildings are tall. Does closeness to a centre found by its offices then look more important than it is? Made-up heights with the centre in the tallest area (Yes: +4.6% where the truth is zero, so closeness is a description and not an effect) ([published centres](../../docs/published_centres.md#9-is-closeness-flattered-yes-beyond-the-limits)) |
| `smaller_centres.py` | Do smaller centres matter for height, and does `../centres.py` find Canary Wharf, Shinjuku and the King Abdullah Financial District, which the published list misses? (+5% average floors at 2 km instead of 4, about a third of it from the centres themselves; it finds the first two, not the third) ([smaller centres](../../docs/smaller_centres.md)) |
| `height_errors.py` | Preparation for the next line: recorded and estimated floors of every building and place, with estimates by floor models that did not see the area, that never saw the 10 m height map, or that saw no building of the city ([errors in the height data](../../docs/height_errors.md)) |
| `height_correction.py` | How much do errors in the height data change the effects of the height model? (Little: a station goes with +20% on average floors before and +18% after, on tall floors with +39% before and +35 to +37% after) ([errors in the height data](../../docs/height_errors.md)) |
| `height_validation.py` | How well does the height model work in cities, world regions and new neighbourhoods it has not seen, and against two simple rules? (Typical error 20% on average floors, 27% with the average of the city, 21% with distance to the main centre alone.) Also gives the 80% range for the masterplan tool, in three groups (`../height_ranges.csv`) ([how well it works](../../docs/height_validation.md)) |
| `metro_candidates.py` | Which cities with a new metro would help to tell a real station effect from placement? Measures for twelve candidates, and the chance that the timing test finds the gap (69% today, 89% with Hyderabad and Jakarta, if all of the effect is real) ([the list](../../docs/new_metro_cities.md)) |
| `height_simulation.py` | If we knew the true effects, would the equation find them? Made-up heights in the real cities, with stations as today, anywhere, and in areas that are already tall ([the height model](../../docs/height_model.md#4-the-test-on-made-up-data)) |
| `note_corrections.py` | The figures behind the corrections to the text of v2.1.1: the range for one site, the instruments for the density of the surroundings, New York against official floor area, recorded floors without Sydney ([write-up](../../docs/note_corrections.md)) |
| `right_variables.py` | Do we have the right variables? (Jobs within 15 minutes and secondary centres were missing, closeness to a main road should go, population adds nothing next to jobs. The final prediction does not change) |
| `zoning.py` | Do floor-area limits close the gap of a causes-only model, and do they cause density or record it? New York only. (They close most of it; they do both) |
| `floor_height.py` | How to turn a recorded height into floors? Six rules tried in unseen areas, against New York's property records and the Dutch register, and our Tokyo figures against a published study (one figure per city for homes and one for workplaces, in use since v1.8) |
| `transformation.py` | Does the model copy its surroundings? Places that act as a centre in low-density surroundings, neighbourhoods built since 2000, and what a site gets with the conditions of a centre |
| `ceiling.py` | One ceiling per site from a fixed factor: first test. Its part `fit` prepares the predictions for the next check |
| `ceiling_methods.py` | What should replace the fixed factor: city factor, quantile regression, trees, conformal calibration, stochastic frontier? |
| `centre_definition.py` | What to measure for a centre: activity, street centrality, stations or density? Compared on 47 official centres |
| `centre_methods.py` | How to mark centres from activity: four published methods, on official centres, official Dutch floor area and with missing data |
| `centre_premium.py` | How much more GFA comes with being a centre, by city; the amenity level that makes a plan a centre (writes `centre_rule.csv`); does the size of a centre matter? |

`validation.py`, `interactions.py`, `econometrics.py`, `levers.py` and `new_cities.py` test the model in use. The others were made with an earlier one and still use it: `model_v20.py` (v1.6 to v2.0), or `tree_model.py` (until v1.5) for algorithms, stations, transformation and ceilings.

Accuracy for a city the model has never seen is part of `model.py` ("new city"). `floor_model.py` needs only steps 8–10, and `ground_truth.py` steps 8–11 plus the data named in the script.
