# Theory review: which approach suits this tool, and what the literature includes that we do not

21 December 2026 · companion to the [methods review](methods_review_v2.md), which holds the tests

**How the sources were read.** Journal sites are not reachable from the working environment, so most papers below were read as abstracts, not in full. Four were supplied as PDFs and their main sections read: LandScan Mosaic, Stipek et al. (building height from outlines), Ahlfeldt & McMillen (tall buildings) and Garcia-López et al. (Paris regional rail). Points marked *(our reading)* are our own inference, not a finding of the cited paper.

## 1. The starting point: the tool asks two different questions

Kleinberg et al. separate [prediction problems from causal problems](https://scispace.com/papers/prediction-policy-problems-90ljnce7qn): deciding whether to carry an umbrella needs a good forecast of rain; deciding whether to pay for a rain dance needs proof that dancing causes rain. This tool has one of each.

| Question | Type | What makes a method suitable |
|---|---|---|
| A. What does this city normally build at a location like this? | Prediction | Accuracy on places the model has not seen |
| B. How much more could be built if we add a station, better streets or amenities? | Cause and effect | Evidence from real change, or an economic model of how land markets respond |

Most disagreement between the approaches disappears once they are matched to a question. **The current method suits question A. No version of it, nor GWR or a spatial-lag model, answers question B on its own.**

## 2. The approaches compared

| Approach | Question it was built for | Main assumption | Suits A? | Suits B? |
|---|---|---|---|---|
| Urban economics: bid-rent and the [Muth–Mills model](https://scispace.com/papers/chapter-20-the-structure-of-urban-equilibria-a-unified-3ct3tb1v4y) | Why buildings are tall in some places | Access raises land prices; high prices make height pay | As the source of the drivers | Direction of effects |
| Quantitative spatial models ([Ahlfeldt et al.](https://scispace.com/papers/the-economics-of-density-evidence-from-the-berlin-wall-3s5allgn9q)) | How a whole city rearranges after a change | People and firms settle into a new equilibrium | No: they take today's density as given | **Best in theory**; needs prices, jobs and commuting by zone |
| Land-use and transport models ([UrbanSim](https://scispace.com/papers/urbansim-modeling-urban-development-for-land-use-2v7n35hseb), [PECAS](https://scispace.com/papers/developing-and-applying-a-parcel-level-simulation-of-2jyasatw3x)) | How a region evolves year by year | Behaviour of households, firms and developers can be modelled | No | Yes, with heavy local data |
| Dasymetric mapping (LandScan, WorldPop) | Where a known population sits | The total is known; map layers show how to share it out | No: it needs the total we want to find | No |
| Spatial econometrics | How neighbouring places influence each other | The form of the influence is known | Partly: its useful part is already in the model | Rarely |
| GWR and MGWR | Where a relationship is stronger or weaker | Relationships change smoothly over space | No: needs observed data around every site | No |
| SLEUTH and cellular automata | Where and when a city spreads | Growth follows past rules | No | No, but useful for timing |
| Machine-learning regression (this tool) | What to expect at a place never seen | New places resemble the training places | **Yes** | No |

**Independent support for the choice.** A study of residential plots in [Recife, Brazil](https://scispace.com/papers/understanding-the-land-use-intensity-of-residential-35xwk13qnf) predicted floor area ratio from access, amenities, environment and policy. Tree-based machine learning explained significantly more than ordinary regression or locally weighted regression, and the effects were in line with urban economics but not straight lines. Our tests gave the same ranking. In [Beijing](https://scispace.com/papers/urban-intensity-in-theory-and-practice-empirical-determining-4kg94zrd), two districts were compared with the density that location theory predicts; the gaps were explained by history and particular policies.

## 3. Verdict on each approach raised

### LandScan and WorldPop
They solve the reverse problem. WorldPop [predicts a density surface and uses it to share out census counts](https://scispace.com/papers/disaggregating-census-data-for-population-mapping-using-4wtrwhb756); LandScan does so with [building use, floor counts and occupancy](https://scispace.com/papers/landscan-mosaic-enables-high-resolution-gridded-population-tcg4azenhi7b). We go from conditions to buildings; they go from buildings to people.

- **Use as a driver: no.** Population maps built from building data would feed buildings back into a model of buildings.
- **Two nuances they have and we do not:** (1) missing floor counts are estimated, not taken from coarse satellite heights; (2) LandScan Mosaic carries the uncertainty in use, floor counts and occupancy through to the result.
- **One nuance we should not copy:** rescaling to small census zones. If each district were forced to its observed GFA, the observed-minus-predicted difference would vanish by construction *(our reading)*. Rescaling to the city total is the right level here.
- **Day and night population** ([LandScan USA](https://scispace.com/papers/landscan-usa-a-high-resolution-geospatial-and-temporal-404yrmch9z) places workers and students by day) is theoretically sound for land use: offices fill by day, homes by night. The evidence is moderate: hourly phone data identified land use correctly [58% of the time in Singapore](https://scispace.com/papers/a-new-insight-into-land-use-classification-based-on-52x9r4o4gz), and less in mixed areas, which are the ones that matter most for a new centre.

### Spatial econometrics
- **Structure: we follow the recommended starting point.** Halleck Vega and Elhorst advise beginning with the [SLX model](https://scispace.com/papers/the-slx-model-3meigq1xtj) (neighbours' characteristics as drivers) when theory does not dictate another form. Ours goes one step further by adding the density of the surroundings itself. That helps prediction but blurs cause and effect (see the limit below).
- **A useful diagnostic:** Andersson and Gråsjö argue that leftover spatial pattern is [a sign that something economically important is missing](https://scispace.com/papers/spatial-dependence-and-the-representation-of-space-in-5fi4bzesdf), not a nuisance to filter out, and that accessibility measures capture much of it. Our leftover pattern falls from 0.33 to 0.22 (Moran's I) but not to zero. Regulation, land prices and building age are the likely candidates *(our reading)*.
- **Limit:** Gibbons and Overman argue that such models are often ["uninformative about the causal economic processes at work"](https://scispace.com/papers/mostly-pointless-spatial-econometrics-35wrnftv4r) and recommend natural experiments. This applies to our model too: neighbouring sites are dense together partly because they share rules, history and developers, so the effect of the surroundings predicts but does not explain.

### Geographically weighted regression
A tool for exploring, not for predicting. Its coefficients call for [caution in interpretation](https://scispace.com/papers/multicollinearity-and-correlation-among-local-regression-39mngt9fmw), although [this is contested](https://scispace.com/papers/geographically-weighted-regression-and-multicollinearity-3uzadujhum).

- **The nuance worth keeping** comes from [MGWR](https://scispace.com/papers/multiscale-geographically-weighted-regression-mgwr-4yzxw552bc): each driver works at its own spatial scale. We fix those scales in advance (800 m for local streets, 4.8 km for city streets). They could be checked against the data.

### SLEUTH and cellular automata
SLEUTH simulates urban spread and has been [applied to over 100 cities and regions](https://scispace.com/papers/a-decade-of-cellular-urban-modeling-with-sleuth-unresolved-3peba3lsqb). It is better at how much a city grows than [at where the growth lands](https://scispace.com/papers/performance-evaluation-of-the-sleuth-model-in-the-shenyang-4zi8p9i0sp).

- **Newer 3D versions support our choice.** They use the automaton for horizontal spread and hand height to machine learning: [random forest in Shenzhen](https://scispace.com/papers/three-dimensional-simulation-model-for-synergistically-n4m9q03s), [a neural network worldwide](https://scispace.com/papers/codes-for-meca-3d-model-to-produce-fu3d-dataset-q6kn7jtdzasv).
- **The nuance they have:** time. They say when land is likely to be built. We say nothing about when.

### Skewed data and logs
- **Logs are standard, with a known cost.** Coefficients of a log model [can mislead when the scatter varies](https://scispace.com/papers/the-log-of-gravity-1jfgclfxa6), and converting back from logs [introduces bias](https://scispace.com/papers/estimating-log-models-to-transform-or-not-to-transform-2m676hxceo). We correct the second on average for each city, by rescaling to its total, but not separately for dense and sparse places.
- **Logs cannot include empty land.** Results that mix zeros and positive values in a log-like scale [depend on the units chosen](https://scispace.com/papers/logs-with-zeros-some-problems-and-solutions-54zlhe4r73); whether land is built and how densely are two separate questions. We model only the second.
- **Tree models flatten extremes:** they tend to [overestimate low values and underestimate high ones](https://scispace.com/papers/evaluation-of-six-methods-for-correcting-bias-in-estimates-4m01t90qbd). The densest tenth of our hexagons is predicted at about 75%. The same paper tests corrections, and one (matching the predicted spread to the observed spread) is simple enough to try.

## 4. Nuances in the literature: have, partly, missing

| Nuance | Why it matters | Status | Could we add it? |
|---|---|---|---|
| Access to jobs and people | Core of every economic model of density | **Tested, left out** since v1.5: the density of the surroundings already carries it ([test](access_prices_heights.md)) | – |
| Several centres, not one | The main centre [still dominates, but the same logic extends to cities with several centres](https://scispace.com/papers/testing-for-monocentricity-49uyiaeikm) | **Partly**: through the surroundings and job access | See section 5 |
| Neighbour effects | Similar densities cluster | **Have** | – |
| Effects that bend and interact | Found in Recife and here | **Have** | – |
| Testing on unseen areas and cities | Avoids flattering results | **Have** | – |
| City-specific level | Income, regulation and construction cost differ by city | **Have**, through the city total | – |
| Results at several scales | Findings [change with the unit used](https://scispace.com/papers/the-modifiable-areal-unit-problem-in-multivariate-2lngba0mjx) | **Have**: 9 ha, 70 ha, 5 km² | – |
| Estimated floor counts | Better observed GFA | **Missing** | Yes, next |
| Uncertainty in the observed data | Weak in Riyadh, Tokyo, Seoul | **Partly**: described, not calculated | Internally, for checking |
| Land price and construction cost | The mechanism that turns access into height | **Tested, left out:** home prices and rents exist for 192 cities and do not improve the prediction ([test](access_prices_heights.md)). Construction cost is missing | – |
| Homes and offices respond differently | In Chicago in 2000, 10% higher land prices went with about 4.5% more height for [commercial buildings and 3% for residential](https://eprints.lse.ac.uk/84873) | **Missing**: one total GFA | Where land use is known |
| Zoning and height limits | In Chicago, zoning may matter [more than geography or transport](https://scispace.com/papers/zoning-and-the-economic-geography-of-cities-4m5k7xx9aj) for where commerce and industry locate | **Missing** | Only as a user input for a site |
| History and lock-in | Small past differences can have [lasting consequences](https://scispace.com/papers/persistence-and-path-dependence-in-the-spatial-economy-529c7zm7ky) | **Partly**, through the surroundings | No worldwide source of building age |
| Building later means building denser | On fringe land, [plots developed later are built more densely](https://scispace.com/papers/urban-spatial-development-a-real-options-approach-5f2jgl7crx) | **Missing**: we learn from all existing buildings | A test on Dutch data moved the level by about 4% |
| Several possible outcomes for a new centre | The same place may or may not become a centre | **Missing** | **Yes: section 5** |
| Growth moved, not created | See section 6 | **Missing** | As a caution, then a check |
| Timing and market absorption | When the GFA would be filled | **Missing** | Later, if needed |

## 5. The most important gap for the practice: new centres

The practice tries to create centres. Theory says these are a special case.

- Firms gain from being near each other. In Fujita and Ogawa's model this [generally produces several possible outcomes](https://scispace.com/papers/multiple-equilibria-and-structural-transition-of-non-474cf9s793) for the same conditions. A later study finds that what emerges [depends on how people bid and on the institutions around them](https://scispace.com/papers/fujita-and-ogawa-revisited-an-agent-based-modeling-approach-p21x3z1ry9).
- Work on edge cities stresses [coordination among firms](https://scispace.com/papers/urban-industrial-relocation-the-theory-of-edge-cities-2itl9unavh), which a masterplan can provide.
- In Los Angeles, centres grew more where [workers and the network were within easier reach](https://scispace.com/papers/network-accessibility-and-employment-centres-1sxev0899r).

**What this implies *(our reading)*.** A model that predicts one typical density averages the places that became centres with similar places that did not. It will always sit too low for the first group and too high for the second. This cannot be cured by more data of the same kind. It is not a bias against dense places, as an earlier version of this review suggested: grouped by what the model predicts, dense places come out right ([v1.1 write-up](model_review_v11.md), section 3).

**What would address it.** Ask two questions in sequence: how likely is a centre here, given access, competing centres and scale? And what density follows if one forms? The output stays one predicted GFA, and the first answer also says whether the site suits housing only or a true mixed-use centre. **Tested in v1.1:** the first question can be answered usefully and is now on the map as centre potential. Splitting the GFA prediction in two did not make it more accurate ([write-up](model_review_v11.md), section 2).

## 6. Levers: what can be claimed

- Models calibrated on a single point in time have known limits for testing policies. Three land-use and transport models applied to Sacramento [gave different answers](https://scispace.com/papers/comparisons-from-sacramento-model-test-bed-2e0sbpzvbr) to the same scenarios. Ours is also calibrated on one point in time.
- Evidence from real change is mixed. Around Paris's regional rail, each kilometre closer to a station raised employment growth by 2% and population growth by 1% on average between 1968 and 2010; [within 13 km of a station](https://doi.org/10.2139/SSRN.2664538) the figures are 12% and 8%. Population responded first; jobs showed no effect in the first part of the period. Across the 632 largest cities, subways had [no meaningful effect on city population](https://scispace.com/papers/subways-and-urban-growth-evidence-from-earth-30h1yp0ga5) and spread activity outwards.
- **Together these suggest that a station mostly moves growth within a city *(our reading)*.** A higher GFA on the site is then partly GFA not built elsewhere. The tool does not show this.

For question B, model results are therefore limited to what published before-and-after studies support (*done in v1.2: [evidence and limits](lever_evidence_v12.md)*).

## 7. What a difference between observed and predicted means

Jedwab, Barr and Brueckner use the same idea at country level: they compare actual tall-building stock with a benchmark and read the gap as [a measure of regulation](https://scispace.com/papers/cities-without-skylines-worldwide-building-height-gaps-and-8lklvkjam6). So a site below its prediction is not automatically a site with room to grow. The gap can be regulation, history, a missing driver or an error in the data. In China, height limits [vary in strictness even within Beijing](https://scispace.com/papers/measuring-the-stringency-of-land-use-regulation-the-case-of-3lxpwd2fik), so one city-wide correction would not remove it.

## 8. Recommendation

Keep the approach; do not switch to another family. Each family has a role:

- **Urban economics** chooses the drivers and sets limits on what is plausible.
- **Machine learning** makes the prediction.
- **Spatial econometrics** supplies the structure and the tests.
- **LandScan's method** improves the observed GFA.
- **Before-and-after studies** discipline the levers.

In order of value:

1. **Estimate missing floor counts**, because everything is measured against observed GFA. *Done in v1.1.*
2. **Model centres in two steps** (section 5), because that is the practice's main question. *Tested in v1.1: the likelihood is kept, the split of GFA is not.*
3. **Set limits on the levers from published studies** before the site tool is built. *Done in v1.2.*
4. **Quick checks:** the correction for flattened extremes (*v1.1: not needed*), and the distances at which each driver works.

Not recommended now: a quantitative spatial model (needs prices, jobs and commuting data by zone), SLEUTH, GWR, or population maps as drivers.
