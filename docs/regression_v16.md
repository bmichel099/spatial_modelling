# One regression for the map and for masterplans

**In use from v1.6 to v2.0; replaced in v2.1 by an equation that [starts from causes](causes_first.md). The old one is kept in `pipeline/model_v20.py`.**

**22 December 2026, methodology v1.6. Eighteen cities, 125,653 built hexagons. The table in section 1 was measured again for v1.8, after two improvements of observed GFA (a [10 m height map](access_prices_heights.md) and [measured floor heights](floor_height.md)): the effects hardly moved. The typical error of a 70 ha site is now 17.7% on the map and 18.4% for a masterplan with the centre rule. Sections 2 to 4 give the v1.6 figures.**

Until v1.5 the tool combined a regression on the surroundings with a machine-learning model (gradient-boosted decision trees). It is now one ordinary regression: every variable has one effect, the same in every city. The variables, the data and the centre rule have not changed.

**How the sources were read.** P = paper read in full. A = abstract only. Points marked *(our reading)* are ours.

## Short answer

1. **For a masterplan nothing is lost:** the typical error of a 70 ha site is 18.3%, against 18.1% with the trees.
2. **On the city map it costs 0.7 points:** 17.8% against 17.1%. In a city the model has never seen: 17.8% against 17.3%.
3. **Every number can now be read, questioned and compared with published studies.**
4. **The predictions hardly moved:** half of all hexagons changed by less than 4.4%.
5. **One finding to decide on:** junction density has a clear but small effect, and leaving it out would predict slightly better (section 3).

## 1. The equation

> GFA per hectare = level of the city × (GFA per hectare of the surroundings)^0.95 × one multiplier per variable

Every variable is the difference between the site and its surroundings (0.6–1.4 km away). A site that is like its surroundings gets their density, at the level usual in its city. (On the city map the power is 0.90 instead of 0.95.)

| Variable | Change | Masterplan | 95% range | Cities with the same direction | City map |
|---|---|---|---|---|---|
| Surroundings | 10% denser | × 1.10 | 1.09 – 1.10 | 18 of 18 | × 1.09 |
| Metro station | At 400 m, none before | × 1.12 | 1.10 – 1.14 | 17 of 17 | × 1.06 |
| Tram or light-rail stop | At 400 m, none before | × 1.11 | 1.07 – 1.15 | 9 of 14 | × 1.10 |
| Train station | At 400 m, none before | × 1.09 | 1.07 – 1.11 | 14 of 18 | × 1.03 |
| Stops within 800 m (mostly bus) | 8 instead of 4 | × 1.11 | 1.10 – 1.12 | 18 of 18 | × 1.06 |
| Junctions | 50% more than around | × 1.04 | 1.03 – 1.05 | 15 of 18 | × 1.01 |
| Main road | At 100 m instead of 500 m | × 0.96 | 0.95 – 0.97 | 14 of 18 | × 0.92 |
| Is a centre | Yes instead of no | × 1.26 on average; the city's own premium is used | 1.23 – 1.28 | 18 of 18 | – |
| Amenities per hectare | Twice as many | – | | | × 1.17 |

**Two versions of the same regression:**
- **City map:** amenities are known, so their number is used.
- **Masterplan:** a plan brings its own amenities. Their number is not read; it only decides whether the plan has a centre ([the centre rule](centre_premium.md), section 5).

**Why stations count for less on the map:** shops often come with a station. Once shops are counted, less is left for the station itself.

*Invented example, Kuala Lumpur.* A site would hold 500,000 m² as it stands. The plan adds a metro station at 400 m (× 1.10, the most that published studies support), 50% more junctions than around (× 1.04) and the amenities of a centre (× 1.29, the premium of Kuala Lumpur): 500,000 × 1.48 = about 740,000 m².

All coefficients, with standard errors: [`pipeline/coefficients.csv`](../pipeline/coefficients.csv).

## 2. What was gained and lost

All figures: areas the model has not seen, the site treated as empty, average over cities.

| 70 ha site | Regression | Trees (v1.5) |
|---|---|---|
| City map: typical error / R² | 17.8% / 0.68 | 17.1% / 0.70 |
| City never seen | 17.8% / 0.68 | 17.3% / 0.69 |
| Masterplan with the centre rule | 18.3% / 0.64 | 18.1% / 0.65 |
| Middle centre, predicted against observed | 105% | 103% |
| Cities where centres are off by 10% or more | 1 of 18 | 2 of 18 |
| Densest tenth of sites, predicted against observed (see the note below) | 87% | 89% |
| Least dense tenth | 133% | 129% |
| Sites 1.5 times denser than their surroundings, or more | 72% | 72% |

- **The regression captures 97% of what the trees can predict** from the same variables, or 81% of what they gain on simply copying the surroundings. Using machine learning as such a yardstick is a [published method](https://scispace.com/papers/measuring-the-completeness-of-theories-1mdpci6lzv) (A).
- **Both miss the extremes in the same way.** Sites that turned out very dense were predicted too low and very open ones too high. That comes from what the variables cannot see (rules, history, ownership), not from the choice of model.
- **Note, added later the same day:** the 87% picks sites by their outcome, which makes any model look too low; a perfect one would score 84%. The sites *predicted* to be densest come out at 100% on the map and 102% for a masterplan ([test](dense_places_and_cities.md)).
- **Differences from the surroundings are slightly exaggerated:** where the map predicts 10% more than the surroundings, about 9% more is observed.

**By city** (typical error of a 70 ha site on the map):

| City | Regression | Trees | | City | Regression | Trees |
|---|---|---|---|---|---|---|
| Amsterdam | 19% | 19% | | Prague | 23% | 22% |
| Dubai | 23% | 23% | | Riyadh | 18% | 16% |
| The Hague | 16% | 15% | | Rome | 16% | 15% |
| Kuala Lumpur | 23% | 23% | | Rotterdam | 16% | 16% |
| London | 14% | 13% | | São Paulo | 12% | 12% |
| Manila | 16% | 15% | | Seoul | 26% | 25% |
| Nairobi | 19% | 18% | | Singapore | 17% | 17% |
| New York | 16% | 15% | | Sydney | 19% | 18% |
| | | | | Tokyo | 16% | 15% |
| | | | | Utrecht | 11% | 11% |

**It holds up** under five other divisions into training and test areas (17.7–17.8%), with a 1.4 km gap between them (17.8%), and with every city given the same weight (18.0%). At the edge of the city the error is 18.1%, near the centre 17.7%.

## 3. Does the variable list still hold?

The list was cut from fourteen to eight with the trees, so every choice was tested again with the regression.

- **The six dropped variables stay out.** Adding any of them back changes the squared error by between −0.6% and +0.3%. The best of them, street integration, measures the same thing as junction density.
- **Leaving out one variable at a time, for a masterplan** (all: 18.8%, R² 0.636): without stops 19.3% / 0.625; without metro 19.1% / 0.630; without train or tram 19.0% / 0.634; without main roads 19.0% / 0.635.
- **Junction density is the exception:**

| Street layout measured by | Masterplan, squared error | City map, squared error | Effect for a masterplan, from few to many (25th to 75th percentile) |
|---|---|---|---|
| Junction density (in use) | – | – | +5%, 15 of 18 cities |
| Street integration instead | −1.3% (0.4) | −0.4% (0.2) | +6%, 16 of 18 cities |
| Nothing | −1.2% (0.5) | −0.7% (0.2) | – |

(Standard error in brackets. Negative = predicts better than the version in use.)

**In plain words:** places with more junctions than their surroundings are denser, in most cities. But the pattern is too small and too uneven to improve the prediction. Most of the harm comes from sites with far fewer junctions than around them, such as campuses and industrial land. Limiting extreme values or using another form did not solve it.

**It stays for now,** because the street layout is something a masterplan sets, the effect is plausible ([published range: +6% to +14%](lever_evidence_v12.md)) and the typical error is the same without it (18.8%). By the principle "only variables that matter", it could also go. That is a choice for the practice.

## 4. What research says about regression or machine learning

**It depends on the question.** Explaining and predicting are [different goals that call for different models](https://scispace.com/papers/to-explain-or-to-predict-1wxih4kis9) (A). Machine learning suits questions where [only the prediction matters](https://scispace.com/papers/prediction-policy-problems-90ljnce7qn) (A). Here the effect of each variable matters as much, because a masterplan changes the variables *(our reading)*.

**For one regression**
- It is the usual form in this field: a [study of tall buildings in Chicago](https://eprints.lse.ac.uk/84873) relates the logarithm of height to the logarithm of land price (P). A [study of Seoul](https://scispace.com/papers/ceoldoyeog-jeobgeunseongi-geoncugmul-gaebalmildoe-micineun-5aqia08758) relates station access to building density with a linear model (A).
- For decisions that matter, models that can be read are [preferred to explaining a black box afterwards](https://scispace.com/papers/stop-explaining-black-box-machine-learning-models-for-high-fjuswfvzg1) (A). A [comparison of readable and black-box models](https://scispace.com/papers/challenging-the-performance-interpretability-trade-off-an-2lz9ghdwomfa) finds no strict trade-off with accuracy (A).
- When important variables are missing, as rules and land prices are here, [simple forms were found to work best](https://scispace.com/papers/on-the-choice-of-funtional-form-for-hedonic-price-functions-kfp40nl84p) (A).

**Against it**
- With large samples and controls for location, [flexible forms do better again](https://scispace.com/papers/specification-of-hedonic-price-functions-guidance-for-cross-38qvifn0pb) (A).
- In Recife, a random forest [explained floor area ratios better than a regression](https://scispace.com/papers/understanding-the-land-use-intensity-of-residential-35xwk13qnf) (A), and a [review of 70 property valuation studies](https://scispace.com/papers/data-mining-and-machine-learning-approaches-for-real-estate-4rix1bh5gq4f) also favours machine learning (A).
- Effects of the built environment are [often not straight lines](https://scispace.com/papers/applying-gradient-boosting-decision-trees-to-examine-non-123w9usrpu) (A, driving distance in Oslo). The regression allows for this partly: stations and main roads fade with distance, and numbers count as proportions.

Our own test agrees with both sides: the trees do predict better here, but by a margin too small to give up one readable effect per variable.

**An earlier choice is reversed.** In the Dutch pilot, regression did much worse than trees in cities it had not seen (R² 0.19 against 0.32). Since then the density of the surroundings and the amenities were added, and the gap has almost closed.

## 5. What stays of the trees

- **A yardstick.** `checks/validation_v20.py trees` reports what the regression misses. If the gap grows when cities or variables are added, the choice should be looked at again.
- **The first step of the centre premium,** where the published method (double machine learning) asks for flexible predictions ([write-up](centre_premium.md)).
- **The floor-count model** ([methodology](methodology.md), section 7.4) is a separate model and has not changed.

## 6. Limits

- **A regression does not prove cause and effect,** and nor did the trees. This is a [known weakness of comparing places as they stand](https://scispace.com/papers/mostly-pointless-spatial-econometrics-35wrnftv4r) (A). The limits from before-and-after studies stay in place ([evidence](lever_evidence_v12.md)).
- **One effect for all cities is an average.** The train and tram effects point the other way in 5 of 18 and 4 of 14 cities. How much cities differ, and what their own multipliers would add, is [tested here](dense_places_and_cities.md).
- **The centre rule is slightly generous:** the middle centre is predicted 5% too high.
- **The theoretical ideal is a full [economic model of the city](https://scispace.com/papers/the-economics-of-density-evidence-from-the-berlin-wall-3s5allgn9q)** (A). It needs land prices, jobs and commuting data by zone, which we have not found openly for cities worldwide.

Code: `pipeline/model_v20.py` (the regression), `pipeline/tree_model.py` (the yardstick). Tests: `checks/validation_v20.py`, `checks/variables.py additions`, `checks/centre_premium.py accuracy`.
