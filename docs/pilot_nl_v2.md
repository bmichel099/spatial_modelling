# Dutch pilot – iteration 2: stronger drivers

**19 December 2026 – Amsterdam, Rotterdam, The Hague, Utrecht.** Follows [iteration 1](pilot_nl_v1.md). New code: `pipeline/s06_car_access.py` (regional accessibility) and `pipeline/archive/s10_compare.py` (driver comparison); `s07`/`s08` updated.

## 1. New drivers

| Driver | How | Group |
|---|---|---|
| Jobs reachable within 45 min by public transport / 30 min by car | Jobs proxy = GHSL non-residential building volume 2020 in H3 res-7 zones (≈5 km²) across the Randstad; destinations within 2.5 km of the origin excluded, so a place's own density never counts towards its own accessibility | public |
| Residents reachable within 45 min by public transport / 30 min by car | GHS-POP 2020, same method | public |
| Travel time to the city centre by public transport and by car | as below | public |
| Peak departures within 800 m (all modes) | GTFS, 07:00–09:00 | public |
| Rail departures within 1.2 km; distance to the nearest Intercity station | GTFS (trains labelled Intercity) | public |
| Planning era (median construction year) | 3D BAG; tested as a separate variant | control |

**Public transport network.** National GTFS feed (OVapi, via the Mobility Database copy on Google Cloud Storage, feed 1077). The model is frequency-based:
- each line-stop is a node;
- boarding costs half the 07:00–09:00 headway, capped at 15 min;
- in-vehicle time is the median scheduled time;
- transfers on foot between stops up to 400 m apart, plus 60 s;
- access walk up to 1 km; walking at 1.33 m/s with a 1.3 detour factor.

The feed copy is incomplete after mid-June 2026: HTM data stop on 19 June, GVB on 30 August, RET on 9 September. A November test date had almost no tram or metro trips, so the reference day is **Tuesday 9 June 2026**.

**Car network.** Overture roads (motorway to tertiary across the region, all streets in the study buffers), with exact junctions from Overture connectors. Free-flow speeds by road class (100 / 80 / 50 / 50 / 40 / 30 / 15 km/h); no congestion or one-way streets.

**Sanity checks.** Median travel time to the city centre is 43.5 min by public transport and 15.4 min by car; there are 40 peak departures per hour within 800 m at the median. From central Amsterdam, Utrecht Centraal is about 52 min door to door, against about 27 min in-vehicle, so waiting and access walks make public transport times conservative.

## 2. Model settings changed

The first-pass LightGBM settings (63 leaves, minimum 40 hexagons per leaf) memorised local patterns: with 2 km blocks held out, hexagon R² was about 0. Shallower, more penalised trees transfer far better:
- 15 leaves, at least 300 hexagons per leaf;
- 400 trees, learning rate 0.03, L2 penalty 5;
- 60% of drivers sampled per tree.

With the v1 drivers this raised hexagon R² for cities the model has seen from 0.02 to 0.17 and district R² from 0.31 to 0.39 (diagnostic run). For comparison, random (non-spatial) folds report a misleading 0.36 at hexagon level with the old settings, because neighbouring hexagons leak information. This is why spatial testing is required ([Ploton et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486894)).

## 3. Results

District FSI R² (H3 res 8, districts with ≥ 4 built hexagons), regularised model:

| Test | Drivers | Amsterdam | The Hague | Rotterdam | Utrecht | Mean |
|---|---|---|---|---|---|---|
| Seen city (2 km blocks held out) | v1 | 0.53 | 0.32 | 0.39 | 0.26 | 0.38 |
| | v2 (+ accessibility) | 0.55 | 0.32 | 0.42 | 0.27 | 0.39 |
| | v2 + planning era | 0.59 | 0.37 | 0.46 | 0.38 | **0.45** |
| Unseen city | v1 | 0.44 | 0.28 | 0.30 | 0.39 | 0.35 |
| | v2 | 0.49 | 0.27 | 0.31 | 0.37 | 0.36 |
| | v2 + planning era | 0.51 | 0.32 | 0.38 | 0.42 | **0.41** |
| Unseen city, level from satellite data | v2 | 0.45 | 0.28 | 0.27 | 0.44 | 0.36 |
| | v2 + planning era | 0.48 | 0.33 | 0.33 | 0.51 | 0.41 |

- Hexagon R² stays low: 0.09–0.13 for seen cities and about 0.2 for unseen cities. Single hexagons are not predictable from location; districts and sites are.
- Expected district GFA is close to actual on average (median ratio 1.03–1.11).
- **Transfer between cities is as good as within them.** Unseen-city scores roughly match seen-city scores, so the limit is how much the drivers explain, not how well they transfer.
- **Accessibility drivers add little** (+0.01) on top of the first-pass network and stop distances. In these cities, regional accessibility is high almost everywhere and varies smoothly.
- **Planning era adds the most** (+0.06). This supports the hypothesis from iteration 1 that Dutch density follows planning periods.
- **Constraining the levers** (more access never lowers density) makes no difference on average in unseen cities and costs 0.05 in The Hague. Constraints stay off for now.
- **Satellite calibration** no longer adds on average with the regularised model: level transfer between Dutch cities is already good (district ratio about 1.04). It should matter more between countries.

## 4. Driver importance (SHAP, v2, model on all four cities)

| Driver | Group | Share |
|---|---|---|
| Peak public-transport departures within 800 m | public | 11.5% |
| Local through-movement (betweenness, 800 m) | masterplan | 9.0% |
| Distance to tram stop | public | 6.4% |
| Normalised angular choice, 4.8 km (NACH) | public | 5.8% |
| Public transport time to the city centre | public | 4.7% |
| Tram stops within 800 m | public | 4.5% |
| Local integration (angular, 800 m) | masterplan | 4.4% |
| City-scale closeness (4.8 km) | public | 4.3% |
| Distance to Intercity station | public | 4.3% |
| other 18 drivers | | 45.1% |

By group: **public investment 70%**, **masterplan 24%**, **fixed 6%**.

**Caution on the top driver.** Service frequency partly follows density, since operators run more buses and trams where more people live and work. Its importance is therefore partly reverse causation. In scenarios, "add frequency" must be checked against before/after evidence (methodology v0.4, section 9) and the precedent finder, not read straight off the model.

## 5. What this means

1. **Use the model at site/district scale only.** About 40–45% of district-level variation is explained in the Dutch cities, and expected GFA is unbiased on average.
2. **Planning era should become an explicit control.** For a new neighbourhood the tool would predict "density for a location like this, built in the current planning period". Training stays on the existing stock, but each area's period is accounted for. This is a methodology change that needs agreement.
3. **The Netherlands is a hard case for location-based models.** Regulation and polycentricity flatten density gradients ([Bertaud & Malpezzi 2003](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf); [Liotta et al. 2022](https://arxiv.org/abs/2111.02112)). A less planning-dominated market such as Kuala Lumpur is the natural next test.
4. **Gap maps are still not shown.** With about 55% of district variation unexplained, most gaps would still be model error.

## 6. Why a monocentric model alone predicts poorly (`pipeline/archive/monocentric_test.py`, `ring_vs_district.py`)

Model: ln(density) = a − b × distance to the CBD (negative exponential), fitted per city.

| | Amsterdam | The Hague | Rotterdam | Utrecht |
|---|---|---|---|---|
| R² on 1 km ring averages (official FSI) | 0.79 | 0.61 | 0.52 | 0.68 |
| Density decline per km | 7% | 5% | 5% | 8% |
| R² on districts (official FSI) | 0.27 | 0.16 | 0.13 | 0.22 |
| R² on districts (official height) | 0.36 | 0.37 | 0.13 | 0.32 |

Same test on satellite data (GHSL), district FSI R² with the stated CBD (best single centre in brackets):

| Amsterdam | Rotterdam | The Hague | Utrecht | Kuala Lumpur (KLCC) | Dubai (DIFC) | Riyadh (Olaya) |
|---|---|---|---|---|---|---|
| 0.05 (0.09) | 0.01 (0.02) | 0.01 (0.02) | 0.04 (0.09) | 0.10 (0.10) | 0.01 (0.02) | 0.03 (0.06) |

(Rotterdam and The Hague share one GHSL urban centre, so the same districts are tested against two CBDs.)

- **The gradient exists on average.** Averaged over 1 km rings, distance explains 52–79% of density, which is how classic density-gradient studies measure it.
- **Between districts at the same distance, density varies far more than the gradient.**
- **Satellite noise weakens the signal further.**
- **Dubai and Riyadh show almost no single-centre structure.**
- **The full driver model explains about twice as much as the pure gradient** at district scale (0.36–0.45).

Consistent with: polycentricity flattening gradients ([Liotta et al. 2022](https://arxiv.org/abs/2111.02112)); density reflecting when each area was built ([Harrison & Kain 1974](https://ideas.repec.org/a/eee/juecon/v1y1974i1p61-98.html)); and regulation ([Bertaud & Malpezzi 2003](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf)).

## 7. Can planning era be measured worldwide? (`pipeline/archive/global_era_test.py`)

Worldwide proxy tested: [GHS-AGE R2025A](https://registry.opendata.aws/ghs-age/) (100 m). For each cell it gives the period in which half of the 2020 built surface was first reached: before 1975, then five-year bands to 2010–2020.

| Era variable | District R², seen city | District R², unseen city |
|---|---|---|
| none (v2) | 0.39 | 0.36 |
| 3D BAG construction year (Dutch only) | 0.43 | 0.41 |
| GHS-AGE (worldwide) | 0.39 | 0.37 |

GHS-AGE adds nothing in the Dutch cities:
- it cannot separate anything built before 1975, labelling 67% of built hexagons "mostly pre-1975" against 38% by 3D BAG;
- it correlates only 0.40 with actual construction year.

Shares of built cells by GHS-AGE period inside the urban centres:

| City | Before 1975 | 1975–2000 | 2000–2020 |
|---|---|---|---|
| Amsterdam | 59% | 26% | 16% |
| Kuala Lumpur | 30% | 46% | 24% |
| Dubai | 31% | 42% | 27% |
| Riyadh | 43% | 21% | 36% |

More of the stock in the practice cities postdates 1975, so GHS-AGE may carry more signal there. But 31% "before 1975" in Dubai looks too high, so the layer needs checking before use. **Decision: era stays out of the core model until a worldwide proxy is shown to work.**
