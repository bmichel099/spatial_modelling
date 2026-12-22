# Are dense places predicted too low, and should every city have its own multipliers?

**22 December 2026. Tests on v1.6; none of them changed the model. Repeated on the data of v1.7 and v1.8: the same conclusions, see the note in section 3.** All figures: empty sites of ~70 ha in areas the model has not seen.

**How the sources were read.** A = abstract only. Points marked *(our reading)* are ours.

## Short answer

1. **The "87%" for the densest tenth is mostly an effect of how it was counted.** A perfect model with the same scatter would score 84%. Counted the right way, the tenth of sites that the model expects to be densest is predicted at 100% on the map and 102% for a masterplan.
2. **The drivers are not weaker in our data because of dense places.** Stations, stops and centres go with the same extra GFA in the densest quarter of a city as elsewhere.
3. **There is a real risk, but it is in the data on towers.** In Dubai, Manila and Tokyo, dense sites with recorded floors are predicted about 20% too low, and those with estimated floors about 15–20% too high.
4. **The model predicts what is typical for the conditions.** One site in ten with a metro station and a centre is over 40% denser than predicted. Metro stations, train stations and centres count for more in those sites.
5. **One multiplier per variable is a choice, made for simplicity.** Cities do differ. Their own multipliers would lower the typical error by 0.2 points for a masterplan and 0.4 on the map.

## 1. Where the 87% comes from

The figure took the sites that turned out densest, and asked whether they had been predicted that high. Such sites are dense partly for reasons no model sees. By picking them afterwards, the unusual cases are collected on one side. This is known as the [forecaster's dilemma](https://scispace.com/papers/forecaster-s-dilemma-extreme-events-and-forecast-evaluation-30te2yg9f3) (A): judging forecasts only on extreme outcomes discredits good forecasts. The [recommended check](https://scispace.com/papers/preventing-the-forecaster-s-evaluation-dilemma-364q8r2pdi) (A) is to group by what was predicted.

| Predicted ÷ observed GFA | City map | Masterplan |
|---|---|---|
| **Picked by outcome:** the tenth that turned out densest (middle site) | 0.87 | 0.84 |
| The same for a perfect model with the same scatter (simulated) | 0.84 | 0.82 |
| **Picked by prediction:** the tenth expected to be densest (total GFA) | **1.00** | **1.02** |
| The 5% expected to be densest | 0.98 | 1.03 |
| The 1% expected to be densest | 0.92 | 1.03 |
| Tenth with the densest surroundings | 0.99 | 1.01 |
| Metro within 800 m and a centre | 0.95 | 1.03 |
| Centre in low-density surroundings (lower half of the city) | 0.95 | 0.99 |

- **For a masterplan, only the second kind of question can be asked:** its conditions are known, its outcome is not. There is no general shortfall.
- **On the map, centres are 5% low** and the top 1% is 8% low.
- **Correcting the 87% to 100% would be a mistake.** It would predict every dense place too high, just to match the exceptions.

## 2. Do drivers count for more in dense places?

| Extra GFA for a masterplan | Densest quarter of surroundings | Other places |
|---|---|---|
| Metro station at 400 m | +12% | +12% |
| Train station at 400 m | +9% | +8% |
| 8 stops instead of 4 | +12% | +11% |
| 50% more junctions | +4% | +4% |
| Centre | +26% | +27% |

None of these differences is larger than chance. Letting every driver change with the density of the surroundings does not improve the prediction (18.8% before and after). On the map, amenities are the exception: twice as many go with 20% more GFA in dense places and 16% elsewhere.

**But drivers do count for more in places that turn out dense for their conditions.** A quantile regression (Koenker and Bassett 1978) gives the effect for sparse, usual and dense outcomes separately:

| Extra GFA for a masterplan | Usual outcome (middle) | Dense outcome (top tenth) |
|---|---|---|
| Metro station at 400 m | +10% | +16% |
| Train station at 400 m | +8% | +15% |
| Tram stop at 400 m | +9% | +19% |
| Centre | +20% | +33% |
| 8 stops instead of 4 | +9% | +9% |
| 50% more junctions | +5% | −3% |

*Our reading:* a station or a centre raises what is possible by more than it raises what is usual. The regression in use lies between the two columns (metro +12%, centre +25%).

**For all sites,** the middle one is 4% less dense than predicted; one in ten is 38% denser or more. With a metro station and a centre: 8% less dense, and one in ten is 42% denser or more. A masterplan with a deliberately dense brief is a bet on that upper part. The tool can say that a brief is above what is typical. It cannot say that it is impossible.

## 3. The real risk: towers missing from observed GFA

The tenth of sites expected to be densest, masterplan version, by how their floors are known:

| Predicted ÷ observed | Floors mostly recorded | Floors mostly estimated |
|---|---|---|
| New York, London, São Paulo, The Hague, Rotterdam, Utrecht | 0.99–1.02 | few such sites |
| Sydney (52 / 41), Seoul (62 / 24) | 1.01, 0.96 | 1.06, 1.32 |
| Amsterdam, Prague, Rome (22–30 sites each) | 1.12–1.19 | few such sites |
| **Dubai** (35 / 39 sites) | **0.82** | **1.14** |
| **Manila** (25 / 68) | **0.76** | **1.21** |
| **Tokyo** (36 / 132) | **0.80** | **1.14** |
| Kuala Lumpur (8 / 99) | 0.95 | 1.04 |
| Riyadh (0 / 121) | cannot be tested | 1.01 |

- **Where floors are well recorded across the city, dense places are not predicted too low:** right in six cities, and too high in Amsterdam, Prague and Rome.
- **In Dubai, Manila and Tokyo the two halves disagree.** The likely reason: estimated floors miss part of the towers, so observed GFA is too low there. The model learns from it.
- **Part of the gap is selection:** mappers record the floors of towers first, so sites with recorded floors are the denser ones.
- **It also flattens a driver.** A centre goes with 29% more GFA where floors are recorded and 22% where they are estimated (ten cities; larger than chance). Stations show no clear difference.
- **The [10 m height map](access_prices_heights.md), in use since v1.7, does not close this gap.** The same table on the new data: Dubai 0.80 / 1.17, Manila 0.77 / 1.23, Tokyo 0.80 / 1.12. The map improves estimated floors on average, but towers are still smoothed out, and part of the gap is the selection above. What would help is local data: official floor counts or a 3D model of the city.

## 4. Typical or average density?

The regression works on logarithms, which describes the typical site. A masterplan's GFA is a total, for which the average matters. [The standard alternative](https://scispace.com/papers/the-log-of-gravity-1jfgclfxa6) (A) is the same equation fitted to the average (Poisson).

| | In use | Poisson |
|---|---|---|
| Map: typical error / R² | 17.8% / 0.677 | 17.5% / 0.685 |
| Masterplan (one centre effect): typical error / R² | 18.8% / 0.636 | 19.0% / 0.642 |
| Tenth expected to be densest, map / masterplan | 1.00 / 1.02 | 0.99 / 0.99 |
| Metro / train station, masterplan | +12% / +9% | +14% / +11% |
| Centre | +25% | +24% |
| 50% more junctions | +4% | 0% |

It gives stations slightly more, junctions nothing, and about the same accuracy. It would not make the tool more complex. No reason to switch now; worth repeating after the heights are improved.

## 5. One multiplier for all cities

**What already differs by city:** the level (each city's total is matched), and the premium for a centre in a masterplan (from +6% to +52%). The multipliers of stations, stops, junctions, main roads and surroundings are the same everywhere.

**Why it was built like this:** simplicity, no special treatment of single cities, and a tool that also works where few data exist. A city that is not in the data has no multipliers of its own.

**Do cities differ?** Yes. Of the differences between cities, 75–95% are more than chance (masterplan version, [random-effects meta-analysis](https://doi.org/10.1016/0197-2456(86)90046-2)).

| Extra GFA, masterplan | One for all | What 8 of 10 new cities would show |
|---|---|---|
| Surroundings 10% denser | +9.5% | +9% to +10% |
| Metro station at 400 m | +12% | +4% to +21% |
| Train station at 400 m | +9% | −2% to +15% |
| Tram stop at 400 m | +12% | −10% to +29% |
| 8 stops instead of 4 | +11% | +6% to +19% |
| 50% more junctions | +4% | −2% to +11% |
| Main road at 100 m instead of 500 m | −4% | −13% to +4% |
| Centre | +25% | +16% to +37% |

Studies of land and property prices find the same: the effect of rail [varies a lot between places and types of service](https://scispace.com/papers/a-meta-analysis-of-the-impact-of-rail-projects-on-land-and-1mtin1y66p) (A).

**Would city-specific multipliers predict better?** The change is in squared error, with its standard error in brackets.

| 70 ha site | Map | Masterplan |
|---|---|---|
| One for all (in use) | 17.8% | 18.8% |
| Each city its own | 17.4%, −2.3% (1.3) | 18.6%, −1.5% (1.0) |
| Partial pooling: the common multiplier, moved towards the city's own where its data are clear | 17.4%, −3.6% (1.0) | 18.6%, −2.2% (0.8) |
| One per world region | 17.6%, −1.7% (0.5) | 18.9%, −0.3% (0.3) |

- **Partial pooling is the method [recommended for groups like these](https://scispace.com/papers/multilevel-hierarchical-modeling-what-it-can-and-cannot-do-289plh4ylm)** (A), and was used to pool [15 US regions](https://scispace.com/papers/varying-influences-of-the-built-environment-on-household-45tfok7pbi) (A). The gain is small but real. The same source warns against reading such multipliers as causes.
- **It helps 11 of 18 cities:** most Prague, Rome, The Hague, Seoul and Riyadh. Dubai, Kuala Lumpur, London and New York do not change. Rotterdam, Singapore and Utrecht get worse.
- **A city's own data can mislead.** Alone, Dubai would give a train station −41% and Singapore a tram stop −76%. Those are the places of a few lines, not effects.

**What it means for a masterplan.** *Invented example:* metro at 400 m, 50% more junctions, 8 stops instead of 4, and a centre, before the limits from published studies.

| GFA multiplied by | Lowest city | Middle | Highest city |
|---|---|---|---|
| Same multipliers, centre premium by city (in use) | 1.39 (Riyadh) | 1.68 | 1.97 (Sydney) |
| Partial pooling | 1.33 (Riyadh) | 1.65 | 1.87 (Prague) |

By city the two differ by 0–15%, most in Sydney (1.97 or 1.67).

**Recommendation: keep one multiplier for all cities.** The gain is 0.2 points for a masterplan, and the largest city difference that matters, the centre, is already included. If a project depends on a single driver, such as a new metro line, its effect should be read as a range: +4% to +21%, not +12% exactly. The limit for a plan is +10% in any case ([evidence](lever_evidence_v12.md)).

## 6. Limits

- The perfect model is simulated with the model's own errors, so it shows what scatter alone does, not that nothing is missing.
- The split by recorded floors rests on few sites in some cities (numbers in brackets in section 3).
- All effects compare places as they stand. They do not prove what a change would cause.

## 7. Run it

From `pipeline/`: `python3 checks/dense_places.py groups|drivers|quantiles|form|recorded` and `python3 checks/city_multipliers.py spread|accuracy|plan` (under a minute each).
