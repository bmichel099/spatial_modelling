# Do stations, access and the centre drive density? A model that starts from causes

**22 December 2026. A test and a proposal on the data of v2.0. Adopted in v2.1, with the [final list of variables](right_variables.md); the equation in use is described in the [methodology](methodology.md), section 8.** A [later review](chicken_and_egg.md) of what came first, station or density, supports the method and changes two points: distance to the centre instead of jobs within reach by car, and about +18% instead of +24% for a masterplan's station (since 23 December 2026: 0 to +12%). The [list of variables](right_variables.md) was then tested against all plausible alternatives and changed again. All figures: twenty-four cities, the four Dutch ones counted as one in averages of accuracy.

**How the sources were read.** P = paper read in full. A = abstract only. Points marked *(our reading)* are ours.

**The question.** Version 2.0 found that train stations add nothing to accuracy, and we suggested dropping them. That goes against theory and practice: transport gives access to jobs and workers, and that is what makes density possible. Is something wrong with the model?

## Short answer

1. **Yes, in what it says about causes, though not in what it predicts.** "Adds nothing to accuracy" was the wrong test. A variable can matter and still add no accuracy, because the density of the surroundings already contains its effect.
2. **Three things hid the effect of stations:**
    - **Amenities** took about two thirds of it. Shops follow stations, so holding shops constant removes the effect that runs through them.
    - **The surroundings** were counted as if they had the new station already. That halved the credit for a station that is new to an area.
    - **Station quality** was ignored. A lone long-distance stop, or even a freight yard, counted as much as a hub.
3. **Corrected, a station that is new to the area goes with +15% GFA if it reaches 10 other stations within half an hour, and +24% if it reaches 40.** The direction is the same in 21 of 24 cities. For train stations alone it was 14.
4. **The position in the network matters more than the type of rail.** Once it is known, "train" or "metro" adds little.
5. **Distance to the centre and access to jobs matter too.** On its own, distance to the centre explains about 15% of the density differences inside cities. The surroundings hid it, because neighbours are equally far from the centre.
6. **A model that starts from causes predicts as well as the tool:** 18.7% typical error for a ~70 ha site against 18.9%. Causes alone are not enough: 29%.
7. **Proposal:** switch to that model, for the map and for masterplans, without amenities per hectare (section 5).

## 1. Where the effect of a station went

Extra GFA for a site that gets a station at 400 m where the nearest was 5 km away. In brackets: 95% range, sites near each other counted as alike.

| What is held constant | Train station | Metro station |
|---|---|---|
| Stops, streets, main roads | +32% (25 to 39) | +69% (60 to 78) |
| + distance to the centre, jobs by car and rail | +22% (16 to 29) | +44% (36 to 53) |
| **+ amenities on the site** | **+7% (3 to 11)** | **+18% (13 to 23)** |
| + how built-up the surroundings were in 1975 (no amenities) | +23% (17 to 30) | +43% (35 to 52) |
| + density and conditions of the surroundings (no amenities) | +20% (15 to 24) | +26% (22 to 31) |
| + density of the surroundings and amenities | +4% (1 to 7) | +9% (6 to 13) |

- **Amenities are the main culprit.** Where they enter, the effect of a train station falls by two thirds, in every version.
- **It is not ordinary overlap.** The correlation between amenities and closeness to a train station is only 0.24 inside cities (metro 0.47). The problem is the order of events: station first, shops after. A variable on the path from cause to result [should not be held constant](https://scispace.com/papers/overadjustment-bias-and-unnecessary-adjustment-in-2n2ydsa7x6) (A), also known as a ["bad control"](https://scispace.com/papers/a-crash-course-in-good-and-bad-controls-in4g7lgi) (A).
- **The surroundings are less of a problem than we thought.** With them, a train station new to the area still goes with +20%.

**A correction.** For masterplans, the tool gave +7.5% for a train station and +10.4% for a metro station "where there was none before". Those figures assume that the surroundings, about 1 km away, get the station too, while their density stays as it is. For a station that is new to the whole area, the same equation gives **+16% and +23%**.

## 2. Which stations?

**By city, train stations point in opposite directions:** +35% to +64% in London, New York, Seoul, Sydney, Tokyo, Utrecht and Rotterdam, but negative in Houston, Dubai, Riyadh, Cairo, Prague and Manila. The map data explain part of it: Houston's three "train stations" are one passenger station and two freight yards, Dubai has one point, and Riyadh four stops outside its metro network.

**A better measure is how much of the network a station reaches:** the number of stations within 30 minutes by rail, on a logarithmic scale, times closeness to the site. It needs only tracks and stations, so it works in any city.

| How rail is described | Same direction | Typical error, 70 ha |
|---|---|---|
| Closeness to a train station, and to a metro station | 14 of 24, and 21 of 23 | 19.5% |
| Closeness to any station | 21 of 24 | 19.5% |
| **Closeness × stations reached** | **21 of 24** | **19.4%** |

(Causes first, without a centre.) With all three in one equation, the network measure keeps its effect (22 of 24), while train and metro fall to about +3% and +4%.

So one variable can replace two. It also describes what a masterplan does when it creates a node: a station where lines cross reaches more of the network than one at the end of a line.

## 3. Distance to the centre and access to jobs

**What each group explains of the density differences inside cities,** hexagons of ~9 ha, average over cities (shares that add up, averaged over all orders of entry):

| Group | Share |
|---|---|
| Stations and stops | 12% |
| Jobs within reach by car and rail | 9% |
| Distance to the centre | 6% |
| Junction density | 6% |
| Main road | 2% |
| **All causes together** | **34%** |

- **On its own, distance to the centre explains 15%.** It shares most of that with access and stations, which are better near the centre.
- **It differs a lot between cities:** 38% in New York and 37% in Manila, but 1% in Riyadh and Singapore and 3% in Seoul, which have many centres or strong planning *(our reading)*.
- **Why the tool gave it no effect.** The tool compares a site with places about 1 km away. They are equally far from the centre and reach the same jobs, so nothing is left to compare. The effect sits inside the density of the surroundings.
- **Jobs within reach by car is the better single measure** next to stations and streets (R² 0.282, against 0.262 to 0.271 for distance to the centre). It also works in cities with several centres. Entering both adds almost nothing (0.284).

This agrees with research. Density falls with distance to the centre [in all of 192 cities studied](https://scispace.com/papers/testing-the-monocentric-standard-urban-model-in-a-global-p4corh4m7pg5) (A), while the fit has [fallen by nearly half in US cities since 1970](https://scispace.com/papers/the-negative-exponential-decline-of-density-in-large-urban-3dqudn2d1t) as jobs spread to several centres (A).

## 4. Can causes lead without losing accuracy?

**Yes, if the surroundings keep one role: showing what the causes miss.**

> GFA = level of the city × what the site's causes justify × how much denser its surroundings are than *their* causes justify

The last factor stands for what nobody measures worldwide: planning rules, land prices, history.

How the effects are measured:
- **Stations, stops, streets and main roads** differ between neighbours, so they are measured between neighbours. That removes most of the unmeasured local differences.
- **Access to jobs** is shared by neighbours, so it is measured across the city.

Separating the two is standard for data in groups ([within-between models](https://scispace.com/papers/explaining-fixed-effects-random-effects-modelling-of-time-irpupsg64q), A). Economic models of cities also keep an [unexplained local level](https://scispace.com/papers/the-economics-of-density-evidence-from-the-berlin-wall-3s5allgn9q) next to the causes (A).

| Model | Areas not seen | Cities not seen |
|---|---|---|
| Causes only | 29.3% / R² 0.31 | 29.6% / 0.30 |
| Only the density of the surroundings | 19.9% / 0.61 | |
| The tool, masterplan | 18.9% / 0.66 | 18.9% / 0.66 |
| **Proposed: causes first, with a centre** | **18.7% / 0.66** | **18.9% / 0.66** |
| The tool, map (with amenities) | 17.8% / 0.69 | 17.8% / 0.69 |
| Causes first, with amenities | 17.5% / 0.70 | 17.5% / 0.69 |

**Sites that resemble masterplans** (predicted ÷ observed GFA; causes first with separate train and metro stations):

| Sites | Number | Causes only | The tool | Causes first |
|---|---|---|---|---|
| Built after 2000, with a station or a centre | 129 | 0.82 | 0.98 | 0.96 |
| Station and centre in low-density surroundings | 290 | 0.95 | 0.95 | 0.95 |
| Densest tenth of sites | 2,331 | 0.62 | 0.84 | 0.82 |

- **Causes explain about half of what the model explains** (R² 0.31 of 0.66).
- **Very dense places remain too low.** Starting from causes does not solve that.

## 5. Proposal

**One equation for the map and for masterplans, seven variables instead of eight or nine:**

| Variable | Change | Extra GFA | Same direction |
|---|---|---|---|
| Rail station, by how much of the network it reaches | new at 400 m, reaches 10 others | +15% | 21 of 24 |
| | reaches 40 others | +24% | |
| | reaches 150 others | +33% | |
| Tram stop | new at 400 m | +28% | 15 of 20 |
| Stops within 800 m | 8 instead of 4 | +10% | 24 of 24 |
| Junction density | 50% more | +6% | 18 of 24 |
| Main road | at 100 m instead of 500 m | −4% | 19 of 24 |
| Jobs within reach by car | 10% more | +7% | 20 of 24 |
| The site is a centre | yes | +25% (then each city's own premium for a plan; one for all since v2.1.1) | 24 of 24 |

plus the density of the surroundings, only for what these causes leave open.

1. **Amenities per hectare leave the equation.** They stay as the test of whether a plan has a centre, as agreed. **Cost:** the map's typical error goes from 17.8% to about 18.7%.
2. **Rail by network reach replaces train and metro.** Trams and bus stops stay separate.
3. **Jobs within reach comes back,** as the measure of position in the city (now replaced by distance to the centre, see the note at the top). It adds no accuracy; it shows how much of a place's density comes from its position.
4. **A plan's station is credited in full** when it is new to the area.
5. **For a masterplan, the equation then answers the practice's question:** is the density of the area low because access is poor, which the plan can change, or for other reasons, which it cannot change alone?

## 6. What this does not prove

These are still comparisons between places at one moment. Stations also go where density is. Research on the order of events is mixed:

| Study | Finding |
|---|---|
| [London, 1871–2001](https://scispace.com/papers/density-and-dispersion-the-co-development-of-land-use-and-14a40678i3) (P) | Both ways, about equally strong, in the suburbs: new stations led to more people, and more people to more stations. No significant effect in the centre |
| [Berlin, 1875–1935](https://scispace.com/papers/die-zentralitat-war-schon-da-die-bedeutung-des-offentlichen-1u303zguyu) (A) | The area of the later western centre had excellent rail access before the centre emerged |
| [Paris region](https://hdl.handle.net/2445/112566) (P) | A station raised a suburb's chance of joining a job centre by 4–5 points, a regional express station by 10–14 |
| [New York, 1910–1950](https://scispace.com/papers/developing-densely-estimating-the-effect-of-subway-growth-on-1tyysgetv9) (P) | The subway mostly followed commercial development; new stations were also followed by more shops and offices, not by more homes |
| [138 subway systems](https://scispace.com/papers/subways-and-urban-growth-evidence-from-earth-30h1yp0ga5) (A) | Almost no effect on the growth of the city as a whole; activity spreads out from the centre |
| [Bogotá](https://www.aeaweb.org/doi/10.1257/aer.20190874) (P, 2023 draft) | Better access raised home and commercial property prices, but not the amount of building, because zoning did not change |
| [Houston](https://scispace.com/papers/the-effect-of-light-rail-transit-on-land-use-development-in-4ezt1vo4zo) (A) | Without zoning: more commercial building along the first light rail line after 4 to 10 years; little on the newer lines, and little dense housing |

**Together** *(our reading)*: access creates the demand; floor area follows where rules and land allow it, and it takes time. Before-and-after studies of built-up areas therefore find little. A masterplan can change the rules and the land at the same moment, so its effect should lie above those studies. The figures of section 5 are the upper part of the plausible range, not a promise.

The [limits for levers](lever_evidence_v12.md) hold any station at +10%. That is below the figures above. It should be settled with evidence before the site tool is built:

**A before-and-after test in our own cities.** Google's building heights cover 2016 to 2023 in most of our cities outside Europe, North America and Japan. The earlier test covered [Kuala Lumpur only](amenities_and_split_v09.md) (no significant change; +13% on land with little built, but the range includes zero). The same test for every station opened since 2016, compared with places that get one later, would show what a station adds, separately for open and built-up land. It needs a worldwide source of opening dates, which we do not have yet.

## 7. Limits

- Street centrality (space syntax type) exists for eighteen cities only and is not in the proposal. In [earlier tests](causes_only.md) it added little.
- Jobs are estimated from the volume of non-residential buildings. Jobs also go where density is, so the +7% for access is an upper figure. Jobs within 2.5 km are left out to limit this.
- Travel times by rail are estimated from tracks and stations, without timetables. A line with one train an hour counts as much as one with twenty.
- Trams: 15 of 20 cities, the least certain effect.

**To repeat:** `pipeline/checks/causes_first.py`; the data come from `pipeline/station_network.py`, `job_access.py measure` and `causes.py prepare`, which now also cover the six cities of v2.0.
