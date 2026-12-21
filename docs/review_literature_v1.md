# Critical review of the approach against the literature

**21 December 2026 – reviews methodology v0.5 and the Dutch pilot (iterations 1–2).** Tests: `pipeline/diagnostics/complexity_test.py`, `site_scale_test.py`, `review_tests.py`.

## 1. Where our approach sits

| Family | What it does | Data it needs | What we take from it |
|---|---|---|---|
| Monocentric / density gradients ([Duranton & Puga 2015](https://realestate.wharton.upenn.edu/working-papers/urban-land-use/); [Liotta et al. 2022](https://arxiv.org/abs/2111.02112)) | Density falls with distance to the centre; city-level calibration | Density by ring or tract | The baseline: explains 52–79% of ring averages but only 13–27% of district variation in the Dutch cities |
| Quantitative spatial models (QSMs) ([Ahlfeldt et al. 2015](https://personal.lse.ac.uk/sturmd/papers/Ahlfeldt-Redding-Sturm-Wolf-ECTA-2015.pdf); [Redding & Rossi-Hansberg 2017](https://www.nber.org/papers/w22655); [Tsivanidis, AER 2026](https://www.aeaweb.org/doi/10.1257/aer.20190874)), incl. the **IGC/LSE Cities Spatial Model** ([guide](https://www.theigc.org/publications/cities-spatial-model-quantitative-spatial-equilibrium-model-guide-urban-planning), [R package IGC.CSM](https://cran.r-project.org/web/packages/IGC.CSM/index.html)) | City-wide equilibrium of where people live and work, wages, floor prices and floor space. Location "fundamentals" (productivity, amenities, density of development) are *recovered* from data, then changed in scenarios (new BRT, upzoning) | Per zone: residents, workers, floor-space prices, land area, travel-time matrix, plus standard parameters | Market access as the key driver; floor-space supply elasticity as a guardrail for scenarios; equilibrium (redistribution) effects; separate residential and commercial floor space |
| Land-use–transport interaction (LUTI) / UrbanSim ([Wegener 2014](https://rd.springer.com/referenceworkentry/10.1007/978-3-642-23430-9_41); [Acheampong & Silva 2015](https://conservancy.umn.edu/items/a7d1963e-2c1d-49ab-b246-0981ff70a1c2); [Waddell 2002](https://nature.berkeley.edu/~penggong/PDFpapers/UrbanSim-JAPA.pdf)) | Simulate location choices and developers' decisions over time; development where it is profitable within zoning | Detailed zones, prices, zoning, travel model | Regulation as an explicit cap; development viability (price vs construction cost) |
| Machine-learning height mapping ([Milojevic-Dupont et al. 2020](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7725312/); [3D-GloBFP](https://essd.copernicus.org/articles/16/5357/2024/)) | Predict existing heights from surrounding built form and imagery | Footprints, imagery | Gradient boosting; but their inputs are outcomes, so not usable for planning |
| **Ours** | Reduced-form: predict floor space per land (FSI) from conditions that exist before development; transfer across cities; test spatially | Open global data (Overture, GHSL, GTFS where available) | – |

**Key distinction.** QSMs (including the CSM) do not predict density: they take observed density and prices as given and *explain* them, which is why they fit exactly. Our tool must predict density where it is not yet built, from conditions that exist beforehand, and it is tested out of sample. QSMs are richer in mechanism and need prices, jobs and commuting data per zone. Ours is data-light and transferable, but cannot represent equilibrium effects.

## 2. What is aligned with the literature (keep)

- **Outcome:** floor area per unit of land. This is the same as the "density of development" in [Ahlfeldt et al. 2015](https://personal.lse.ac.uk/sturmd/papers/Ahlfeldt-Redding-Sturm-Wolf-ECTA-2015.pdf) and the CSM, where floor space = φ × land^(1−μ).
- **Accessibility as the core driver:** QSMs show that market access summarises how transport changes a location's economic activity ([Tsivanidis](https://www.aeaweb.org/doi/10.1257/aer.20190874)).
- **Spatial testing and area of applicability** ([Ploton et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486894); [Meyer & Pebesma 2021](https://arxiv.org/abs/2005.07939)).
- **City calibration:** absorbs regulation and other unobserved city-wide factors, much as QSMs recover them as location fundamentals.
- **Space syntax / network centrality** ([Berghauser Pont et al. 2019](https://ideas.repec.org/a/sae/envirb/v46y2019i8p1549-1564.html)).

## 3. Over-complex: simplify

| Element | Test result | Recommendation |
|---|---|---|
| Fitting single hexagons (≈1.3 ha) | Site-scale fit (H3 res 9, ≈9 ha) raises district R² for seen cities from 0.39 to 0.50; unseen 0.36 → 0.35 | **Fit at site scale (res 9)**; keep res 10 only for display |
| 27 drivers (4 cumulative accessibility counts, several network radii and variants) | A lean, theory-led set of 13 keeps most of the accuracy: district R² 0.45 vs 0.50 seen, 0.33 vs 0.35 unseen; site R² 0.33 vs 0.35 and 0.25 vs 0.28 | **Lean set**, with gravity market access in place of cumulative counts. Small loss, clearer levers, easier worldwide |
| Full timetable network for every city | Added ≈0.01 R² in the Dutch cities | Keep a light version (stop frequency, time to centre); the full network only for transit scenarios |
| Lever constraints and separate quantile models for the band | Constraints did not help; band calibration is awkward | Drop constraints; use **intervals from spatial cross-validation residuals** at site scale |
| Gradient boosting vs linear model | Linear (compact set) transfers much worse to unseen cities: district R² 0.19 vs 0.32 | **Keep gradient boosting** (regularised); the complexity is earned |

## 4. Missing: what to add (in priority order)

1. **Regulation (zoning, FAR / height caps, airport safeguarding, heritage).** The biggest driver no global dataset covers. Ways in:
   - QSMs treat it as a cap on floor space: the Amman application includes maximum floor space by zone ([CSM guide](https://www.theigc.org/publications/cities-spatial-model-quantitative-spatial-equilibrium-model-guide-urban-planning));
   - UrbanSim builds within zoning ([Waddell 2002](https://nature.berkeley.edu/~penggong/PDFpapers/UrbanSim-JAPA.pdf));
   - removing zoning would raise New York's floor-space supply elasticity about fivefold, to 0.73 ([Rollet 2025](https://vrollet.github.io/files/city_structure.pdf)).

   *Proposal:* let users enter caps in Stream B; airport surfaces can be approximated worldwide from airport locations; and test Dutch zoning plans (open data) to measure how much regulation explains.
2. **A structural guardrail for scenarios.** Translate a lever's effect through prices: in the CSM, floor space = φ × land^(1−μ) with μ = 0.3, which implies a floor-space supply elasticity of μ/(1−μ) ≈ 0.43. This is in line with the 0.30 (residential) to 0.45 (commercial) height elasticity to land prices in [Ahlfeldt & McMillen](https://cepr.org/voxeu/columns/skyscrapers-and-land-values-evidence-chicago-costs-building-tall-cities). Scenario uplifts larger than such elasticities imply should be flagged.
3. **Equilibrium (redistribution) effects.** In QSMs, a new line moves activity across the city. Time savings capture only about 57.5% of TransMilenio's welfare gain ([Tsivanidis](https://www.aeaweb.org/doi/10.1257/aer.20190874)). Our site model is partial equilibrium.

   *Proposal:* keep the absorption check. For large transport scenarios in cities with zone data, run the open-source **IGC.CSM** package (MIT licence) as a companion model.
4. **Residential vs commercial floor space.** The CSM tracks both and their split; height responds differently by use ([Ahlfeldt & McMillen](https://eprints.lse.ac.uk/84873)). This fits the residential / office / mixed classes.
5. **Amenities.** QSMs recover amenities as a residual; amenity location shapes who lives where ([Brueckner, Thisse & Zenou 1999](https://econpapers.repec.org/RePEc:eee:eecrev:v:43:y:1999:i:1:p:91-107)). We only have water, parks and motorways. *Add* historic-core and heritage proximity, coast and schools from Overture/OpenStreetMap, all worldwide.
6. **City-level fundamentals for cross-country work:** income, population and growth (height rises about 18% when city income doubles, [Lall et al. 2021](https://documents1.worldbank.org/curated/en/551511618021559759/pdf/The-Evolution-of-City-Form-Evidence-from-Satellite-Data.pdf)). Needed once Kuala Lumpur, Dubai and Riyadh are added.
7. **Topography:** slope and ruggedness ([Saiz 2010](https://ideas.repec.org/a/oup/qjecon/v125y2010i3p1253-1296..html); the Kampala application in the CSM guide). Irrelevant in the Netherlands, needed elsewhere.

**Tested and not adopted:**
- *Planning era:* no worldwide proxy works (GHS-AGE adds nothing in the Dutch cities).
- *Training a "new development" model on recently built sites only* (stock is cumulative: [Harrison & Kain 1974](https://ideas.repec.org/a/eee/juecon/v1y1974i1p61-98.html); redevelopment cycles: [Henderson, Regan & Venables 2021](https://researchonline.lse.ac.uk/id/eprint/104720)): it does not make recently built sites more predictable (site R² 0.12 vs 0.11). It only removes a small level bias (predicted/actual 1.01 vs 0.97).

## 5. What the Cities Spatial Model teaches us specifically

- **Data it needs per zone** ([guide](https://www.theigc.org/publications/cities-spatial-model-quantitative-spatial-equilibrium-model-guide-urban-planning)): total area excluding protected land, residents, workers, average floor-space prices, and commuting times. Wages are inferred.
- **Default parameters** (package code): housing share 1 − α = 0.3, labour share β = 0.7, commuting elasticity θ = 7, travel-time cost ε = 0.01 per minute (decay ≈ 0.07 per minute), land share in floor space 1 − μ = 0.7, agglomeration λ = 0.01, amenity spillover η = 0.1548.
- **Scenarios** change commuting times, amenities, productivity or density of development (upzoning). The model has no time dimension (long-run only) and one representative household ([guide](https://www.theigc.org/publications/cities-spatial-model-quantitative-spatial-equilibrium-model-guide-urban-planning), p. 9).
- **Fit with our two streams:**
  - In Stream A, our expected-vs-actual gap is the reduced-form counterpart of the CSM's recovered "density of development": what is built relative to what market access supports.
  - In Stream B, the CSM is a complement, not a replacement: it needs prices, jobs and commuting data that most of your cities lack, but answers the city-wide question our site model cannot.

## 6. Proposed changes (methodology v0.6, for agreement)

1. Fit and report at site scale (H3 res 9); hexagons for display only.
2. Lean, theory-led driver set (13) with gravity market access; full set kept as a benchmark.
3. Regularised gradient boosting; intervals from spatial cross-validation residuals; no lever constraints.
4. Add worldwide amenity and constraint drivers (historic core, coast, schools, slope, airport surfaces) and city-level fundamentals for cross-country work.
5. Scenario guardrails: floor-space supply elasticity (~0.3–0.45), comparables, absorption check; regulation caps as user input.
6. Separate total density from the commercial share (resi / office / mixed).
7. IGC.CSM as an optional companion for large transport scenarios in data-rich cities.

## 7. Test results (Dutch cities, district FSI R², H3 res 8)

| Model | Seen city | Unseen city |
|---|---|---|
| Linear, distance to centre only | 0.16 | 0.07 |
| Linear, compact 11 drivers | 0.31 | 0.19 |
| LightGBM, compact 11, hexagon scale | 0.33 | 0.32 |
| LightGBM, all 27, hexagon scale | 0.39 | 0.36 |
| LightGBM, compact 11, site scale | 0.43 | 0.31 |
| LightGBM, lean 13 (gravity access), site scale | 0.45 | 0.33 |
| **LightGBM, all 27, site scale** | **0.50** | **0.35** |
