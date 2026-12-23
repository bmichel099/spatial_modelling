# Terrain, scarce land and airport limits

**Task 4 of the height model.** It changes neither the live model, v2.1.1, nor the map.

*Sections 1 to 3 were written and committed before any effect was measured, and before anything was tested on tall floors.*

**How the sources were read.** F = full text or data. A = abstract only. S = only an excerpt in a search result.

## 1. What is tested

| Input | How it is measured | How it enters the equation | Expected direction, and why |
|---|---|---|---|
| **Slope** | [Copernicus GLO-30](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) (F). The lowest tenth of each block of 270 m counts as the ground, because the source includes buildings and trees. Slope between blocks, averaged over the hexagon | ln(1 + slope in %), in place, in the surroundings and in the wider area, like the other inputs that differ between neighbours. Shown for 10% instead of 2% | Fewer floors and less coverage: steep land [curtails development](https://scispace.com/papers/the-geographic-determinants-of-housing-supply-2ibn0eqwoo) (A) |
| **Land lost** | Share of the land within 2 km that is water (above 10 ha, Overture) or steeper than 15%, on the same blocks. No parks: that was the older definition in `checks/causes.py` | As a share, once, like minutes to the main centre, because it already is an average of the surroundings. Shown for 20 points more | Taller: scarce land is worth more |
| **Airport limit** | Runways from Overture (theme base, type infrastructure, subtype airport, class runway) | **Not a driver.** A cap or a warning, by section 3 | – |

The terrain data are [free of charge and may be adapted](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N40_00_W074_00_DEM/INFO/eula_F.pdf) (F); the licence does not exclude commercial use.

**A doubt about land lost, noted before the test.** The study closest to our question looks at density within Norwegian cities. It finds that scarce land goes with taller buildings, but [through the supply of each type of land in the whole city, "rather than through local geography"](https://scispace.com/papers/land-scarcity-and-urban-density-within-cities-457x0z41uxlp) (A). If that holds elsewhere, land lost within 2 km will show no effect even though scarcity matters.

## 2. The rule for each input

Each input is added on its own to the final list of drivers: minutes to the main centre, rail station, tram stop, street junctions, water and park. It is then judged on three outcomes, in this order:

1. **Average floors, the main outcome.** The [four conditions of the driver rule](height_drivers.md#1-the-rule-for-keeping-a-driver), unchanged: the 95% range excludes zero; at least three quarters of the cities agree on the direction; the direction is the same in the eight cities with mostly recorded floors; and it is the same under every other choice (without the wider area, every city counting the same, the eight cities only, Poisson, access to jobs instead of minutes).
2. **Tall floors.** The same four conditions and two more, set by the review: in the eight cities, the effect has the same direction, and at least half the size it has in all cities (compared in logs). The effect in the eight cities is the main figure, and the one in all cities stands beside it. The reason: estimated towers come out too low, and floors are recorded more often near stations and centres ([tall buildings](tall_buildings.md)). The first added condition repeats the third of the four, so the new one is the size.
3. **Coverage of the usable land.** The four conditions.

**What follows.** An input that passes on one of the three joins the one list of drivers for the height model (task 5), and is read as an effect only where it passed. An input that passes on none is left out.

**Checks that are reported but do not change the verdict:**

- both inputs in the equation at once;
- land lost with water taken out of the drivers, because the two overlap;
- slope from a second worldwide terrain model, from which buildings and trees were removed ([GEDTM30](https://zenodo.org/records/25388087), 240 m, CC BY 4.0) (F). If tall buildings leak into the first one, the effect of slope will be larger there;
- slope after cutting off every rise of the ground narrower than five blocks (*added after the terrain was checked and before any effect was measured, see below*);
- whether an input improves the prediction in cities the equation has not seen, and what it does to the effects of the other drivers.

If one of the first four reverses the direction, the input is reported as passing by the rule but not safe to read as an effect.

**Addition of 23 December, before any effect was measured.** The terrain was first checked against the bare-earth survey of the United States in New York and Houston. Tall buildings leak into the ground level even with the lowest tenth of each block, and into the second model just as much (section 4). So there is a third slope: the same blocks, after a [morphological opening](https://scispace.com/papers/a-progressive-morphological-filter-for-removing-nonground-7e7ke2dekk) (A), the standard way to take buildings out of laser surveys. It leaks least but also loses small hills, so it stays a check and not the input. The leak works in one direction: it makes tall places look steeper. So:

- if slope goes with *fewer* floors, the leak has hidden part of the effect, and the direction is safe;
- if slope goes with *more* floors, the effect may only be the leak. It then counts only if the third slope also gives a 95% range above zero.

The effects of the other drivers on tall floors come out of the same equations. They belong to task 5 and are not printed.

## 3. The rule for the airport limit

**The limit.** International standards set a flat surface [45 m above the airport, within 4 km of the larger runways](https://issuu.com/igli1975/docs/603670_annex14/54) (S). Fukuoka applies it as law: [54.1 m within 4 km](https://scispace.com/papers/estimating-the-effect-of-land-use-regulation-on-land-price-3hjl3mxkyl) (A). For runways under about 1,200 m the same standard uses 2 to 2.5 km. So the test uses runways of at least 1,200 m, and gives the result for all runways beside it. The elevation of the airport is the highest part of its runway in the terrain data. What is allowed at a place is that elevation plus 45 m, minus the ground at the place.

**The buildings.** In the eight cities, all buildings within 4 km whose height is recorded or whose floors are counted (floors × metres per floor of the city). Heights that Microsoft estimated from imagery are left out. For buildings in parts, the highest part counts.

**When are there too many?** Nearly all buildings are low, so a share of all buildings would say nothing. What matters are the buildings tall enough for the limit to concern them: those above 30 m, about ten floors. A cap is used only if both hold:

1. over the eight cities together, no more than 5% of the recorded buildings above 30 m within 4 km stand more than 5 m above the limit (5 m is one to two floors, the likely error of a height);
2. the same holds in at least three quarters of the cities that have such buildings.

A cap that is wrong more often than one time in twenty would forbid heights that are already being built. If either fails, the tool shows a warning near runways and applies no cap.

**With and without.** The equation is fitted again without the places within 4 km of a runway of at least 1,200 m. An effect depends on them if its verdict changes or if it moves by more than a quarter.
