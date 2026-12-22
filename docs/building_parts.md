# Towers and stepped buildings: floors from the parts of a building

**22 December 2026, in use since methodology v1.9.** The aim was better data on towers, first for Dubai. The condition was that the method must work the same way in every city.

**How the sources were read.** A = abstract only. D = the provider's own documentation.

## Short answer

1. **We found an error in how towers were counted.** A tower on a podium was counted as if the tower covered the whole podium. For the Empire State Building that gave 785,000 m² of floor area; it is now 225,000 m². The [city's records](https://data.cityofnewyork.us/resource/64uk-42ks) say 261,000 m².
2. **The correction is the same everywhere.** Many tall buildings are drawn on the open map as several parts, each with its own floors or height. The source covers the world and one rule applies to all cities.
3. **It is right where it can be checked.** Against New York's official floor area, the typical error of these buildings falls from 35% to 14%. For buildings above 30 floors it falls from 69% to 13%.
4. **The model hardly changes,** because few buildings are involved: the typical error of a 70 ha masterplan site goes from 18.8% to 18.7%, and in Dubai from 20.9% to 20.1%. The effects of the variables stay the same.
5. **Two other ideas failed the "works everywhere" test** and are not used: a correction for the size of a building, and each city's own building data.

## 1. What was wrong

Observed GFA is building outline × floors. For a building with steps, the map often gives the outline of the podium and the floors of the tower. Multiplying the two fills the air above the podium with floors. This is a known flaw of extruding outlines; the known remedy is to [split the outline into parts of different height](https://scispace.com/papers/footprint-decomposition-combined-with-point-cloud-1miiy84s8w) (A).

The opposite also happens: a shopping centre is recorded with one floor while the towers on top are drawn as parts. Manila had several of those.

## 2. The rule

[Overture Maps](https://docs.overturemaps.org/guides/buildings/) gives the parts of buildings worldwide (D). For every building with parts:

1. Every point of the outline gets the highest part above it.
2. The floors of the building are the average over the outline. A part with only a height is converted with the metres per floor of the city ([floor heights](floor_height.md)).
3. The rule applies if the parts cover at least 80% of the outline. Otherwise nothing changes.

*Example with an invented building.* A podium of 5,000 m² has 4 floors. A tower of 1,000 m² on it reaches 40 floors. Before: 5,000 × 40 = 200,000 m². Now: 4,000 × 4 + 1,000 × 40 = 56,000 m².

## 3. Does it work?

**Against official floor area in New York.** The city publishes the [floor area of every plot](https://data.cityofnewyork.us/resource/64uk-42ks). 2,710 buildings with parts stand alone on their plot:

| | Buildings | Typical error: before → now | Total against official: before → now |
|---|---|---|---|
| All | 2,710 | 35% → **14%** | +31% → **+8%** |
| 1–6 floors | 1,424 | 29% → **15%** | +48% → **+33%** |
| 7–12 floors | 301 | 23% → **14%** | +22% → **−5%** |
| 13–30 floors | 525 | 38% → **12%** | +18% → **+1%** |
| Above 30 floors | 439 | 69% → **13%** | +38% → **+11%** |

- **The 80% limit is not critical.** Parts that cover 50–80% of the outline would also improve the result (55% → 30%). Below 50% they would make it worse (23% → 40%), so a limit is needed.
- **By site:** in the densest tenth of New York's 70 ha sites, the typical error against official floor area falls from 15% to 12%. Over all sites it falls from 30% to 28%, and the total from 25% to 22% too high.

**In parts of a city that the floor model has not seen,** estimated floors improve as well, because the model now learns from correct towers. Each version is compared with its own recorded floors, so part of the gain comes from a cleaner yardstick:

| | v1.8 | v1.9 |
|---|---|---|
| Dubai, typical error of a 70 ha site | 31% | **28%** |
| Average of thirteen cities, 70 ha site | 12% | 12% |
| Average, floor area of towers above 12 floors that is found | 63% | **67%** |

## 4. What it changes

| City | Buildings with usable parts | Observed GFA | Densest tenth of sites | 70 ha sites that change by more than 10% |
|---|---|---|---|---|
| Dubai | 236 | −4% | −7% | 35 of 1,177 |
| New York | 3,613 | −2% | −4% | 36 of 1,969 |
| Manila | 459 | +5% | +4% | 24 of 1,320 |
| Singapore | 2,501 | 0% | +1% | 18 of 497 |
| Seoul | 1,428 | 0% | 0% | 13 of 2,147 |
| Tokyo | 15,737 | −1% | −1% | 10 of 2,324 |
| London | 3,675 | +1% | +1% | 9 of 2,499 |
| Kuala Lumpur | 105 | +1% | 0% | 5 of 1,515 |
| Sydney, Rome, Prague, São Paulo, Nairobi | 38–775 | 0% to +1% | 0% to +1% | 0 to 6 per city |
| Riyadh | 1 | 0% | 0% | 2 of 1,436 |

The Dutch cities keep their official outlines and roof heights. Their parts are only used to teach the floor model.

**For a masterplan,** the change matters next to well-known towers: two Dubai sites hold less than half of the floor area shown before. The effects of the variables and the premium of a centre (29.6% on average, 29.7% before) stay within a point.

## 5. Ideas that do not transfer

**A correction for the size of a building.** An earlier test suggested that it could cut Dubai's error from 32% to 25% *([building heights](access_prices_heights.md), section 4)*. Tried in thirteen cities, on areas not used for it:

| Typical error, 70 ha site | Dubai | Average of 13 cities | Cities that get worse |
|---|---|---|---|
| In use: one factor per city | 27.8% | 11.7% | – |
| Learned from the city's own buildings, flexible | **24.9%** | 12.0% | 8 |
| Learned from the city's own buildings, five sizes | 27.0% | 11.3% | 5 |
| Learned from the other cities | 30.9% | 13.0% | 9 |

It helps Dubai because of Dubai's own pattern, and that pattern does not hold elsewhere. The five-size version gains 0.4 points, too little for an extra step.

**A city's own building register.** Dubai's open data could fill gaps there, but Riyadh, Kuala Lumpur or the next city would each need another source and another method.

## 6. What remains

- **Riyadh gains nothing.** Only one building there has usable parts, and 99% of its floor area is still estimated.
- **It depends on volunteers.** Parts are drawn for well-known towers first. A tower on a podium without parts is still counted too high.
- **Very tall towers with only a height** can come out too high: one Seoul tower of about 500 m gets 168 floors, which is far too many.
- **The next city benefits automatically:** the step is part of `run_city.sh`.

Code: `pipeline/building_parts.py`, `pipeline/checks/building_parts_test.py`, `pipeline/checks/floor_model.py size`.
