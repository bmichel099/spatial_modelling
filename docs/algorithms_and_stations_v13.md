# Algorithms and stations – v1.3

22 December 2026. Two questions from the practice:

1. Why does the type of regression add so little, when spatial modelling has advanced so much?
2. Does the model account for station density, and for places where many lines meet?

**In short**

- **Algorithm:** given the same inputs, five algorithms from ordinary regression to a neural network land within one point of each other (typical error 16.8–17.7% for a 70 ha site). What is missing is information, not mathematics.
- **Recent advances do help, through what the model gets to see.** Buildings read from satellite images by deep learning are already in. A finer view of the surroundings is not, and would cut the error from 16.9% to about 15%. Nearly all of that comes from one number: the density next door.
- **Interchanges:** places where three or more lines meet are twice as dense as places on one line. The model already captures this through the density around them and the amenities. Adding the number of lines, station density or network centrality does not improve the prediction.
- **Where lines meeting does show, modestly, is the chance of a new centre:** +15 points for a station where two lines meet, +12 for one on a single line.
- **An error found on the way:** v1.2 counted stations that are planned, unfinished or closed, mainly in Singapore, Manila and Dubai. This is corrected. Average accuracy is unchanged.

All figures are averages over the eighteen cities. "Typical error" is the median gap between predicted and observed GFA for a 70 ha site treated as empty, in an area the model has not seen.

## 1. The same inputs, different algorithms

| Algorithm | Typical error | R² |
|---|---|---|
| Copying the surroundings (no algorithm) | 20.1% | 0.58 |
| Ordinary regression | 17.6% | 0.68 |
| Neural network | 17.7% | 0.69 |
| Random forest | 16.9% | 0.70 |
| **Boosted trees (the tool)** | **16.9%** | **0.70** |
| Boosted trees with 20 times the capacity | 16.8% | 0.70 |

The five algorithms lie within one point of each other. The tool's trees beat the regression by 0.7 points. So "adds little" is accurate, and "adds nothing" would be wrong.

### More detail about the surroundings does help

The tool sees its surroundings as one average, 0.6–1.4 km away. The idea behind the newest spatial models, such as [graph neural networks](https://scispace.com/papers/sign-scalable-inception-graph-neural-networks-39fliqk8xf), is to look at them in detail. We gave the algorithms every driver and density ring by ring, from next door to about 3 km away, leaving out the site itself:

| Algorithm | One average (today) | Ring by ring |
|---|---|---|
| Ordinary regression | 17.6% / 0.68 | 16.3% / 0.72 |
| Neural network on rings (a simplified graph neural network) | 17.7% / 0.69 | 15.7% / 0.73 |
| Boosted trees (the tool) | 16.9% / 0.70 | **15.0% / 0.75** |

This gain is larger than any gain from switching algorithm. What helps, with the tool's own trees:

| Added to the tool | Areas not seen | Cities not seen |
|---|---|---|
| Nothing (today) | 16.9% / 0.70 | 17.0% / 0.69 |
| Density next door (~350 m) | 15.3% / 0.74 | 15.5% / 0.74 |
| Density of every ring | 15.4% / 0.74 | 15.4% / 0.74 |
| Drivers of every ring, without densities | 16.9% / 0.70 | 17.0% / 0.70 |
| Everything | 15.0% / 0.75 | 15.2% / 0.75 |

**What the two measures are,** for a typical 70 ha site (seven hexagons):

| | Surroundings (today) | Next door (tested) |
|---|---|---|
| Which hexagons | All within about 1.4 km of the site, about 84 | Only those touching the site, about 12 |
| What it says | What kind of district is this? | What stands directly across the street? |
| Match with the site's own density (1 = perfect) | 0.81 | 0.86 |

Both leave out the site itself. The touching hexagons are part of the surroundings too, but count for only about one in seven there. On the map, where every hexagon is predicted by itself, the surroundings start at 0.6 km and leave the touching hexagons out. In about a third of sites the two differ by more than 20%.

**One number does nearly all of it: the density next door.** It also helps in the outer third of the city, where the error falls from 17.5% to 15.9%. This is less a triumph of a new method than the oldest rule of geography: near things are alike.

It has a price, which is why v0.7 left the immediate neighbours out. The more a prediction leans on the density next door, the more the map only shows how a place differs from its neighbours, and the less room is left for stations, streets and amenities to matter. On open land there may be no neighbour to look at. The effect on the levers has not been tested yet.

In a first run of this test the reference density included part of the site being predicted, which made the regression and the neural network look better than they are. The figures above are from the corrected test.

## 2. Why the algorithm adds so little

**Four reasons.**

1. **The main relationship is simple.** Density follows the density around a place and its amenities, smoothly and in proportion. Urban economics expects this: rents, land prices and density [fall smoothly from centres](https://www2.lawrence.edu/fast/finklerm/Complete%20Spatial%20Distribution%20of%20Population%20in%2050%20World%20Ci.pdf). On a logarithmic scale that is close to a straight line, which an ordinary regression already captures. Flexible methods earn their keep where effects bend, jump or depend on each other.
2. **What is left is not in the data.** Zoning, heritage, land ownership, the year a district was built and single developers' choices all shape density. No worldwide dataset describes them. One study attributes [19–43% of housing prices in Israel](https://scispace.com/papers/regulation-and-frontier-housing-supply-2glhjo0i) to regulation, and more in dense, central places. No algorithm can recover what the inputs do not contain.
3. **The most important spatial information is already an input.** Much of recent spatial modelling is about letting a model see what is around a place. This tool hands it over directly: the average density 0.6–1.4 km away is its starting point, and copying it alone reaches R² 0.58. There is more to gain from a finer view of the surroundings (section 1), with any algorithm.
4. **Our data are a table, not images or time series.** Deep learning made its leaps on images, text and long sequences. On tables of measurements, [tree-based models still do better](https://scispace.com/papers/why-do-tree-based-models-still-outperform-deep-learning-on-27mescii), and that is what this tool uses.

**One reason that applies elsewhere, but hardly here.** Many published scores come from random splits, where the model has seen the hexagon next door. For house prices, [tree-based methods look too good](https://scispace.com/papers/accounting-for-spatial-autocorrelation-in-algorithm-driven-2rzhispv) when tested that way. We expected the same and tested it (single 9 ha hexagons, R²):

| | Random split | Areas not seen |
|---|---|---|
| Ordinary regression | 0.451 | 0.450 |
| Boosted trees | 0.493 | 0.489 |
| Random forest | 0.496 | 0.487 |
| Neural network | 0.483 | 0.470 |

The flexible methods do lose more, but at most 0.013. The strict test is still the right one, but it does not explain why the algorithm matters so little.

**Others find the same.** Across 597 variables in 25 geographical datasets, [three machine-learning methods gave only marginal gains](https://scispace.com/papers/three-common-machine-learning-algorithms-neither-enhance-s1k8u7cc) over regression. Satellite embeddings, tested on 31 cities, gained [about 0.01, not clearly different from zero](https://scispace.com/papers/how-reliable-are-geospatial-foundation-model-embeddings-for-qf48u4uuj26j). There are counter-examples: for single housing plots in Recife, [random forests explained floor area ratio much better](https://scispace.com/papers/understanding-the-land-use-intensity-of-residential-35xwk13qnf) than regression. That study includes planning rules and plot features, which is where thresholds and interactions live.

### Where recent progress does help this tool

The advances are in the inputs and the tests, not in the last calculation:

| Advance | Where it is used here | What it brought |
|---|---|---|
| Building outlines and heights read from satellite images by deep learning | [Google Open Buildings](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1) heights, and machine-detected outlines in [Overture](https://docs.overturemaps.org/guides/buildings/) | Observed GFA in cities with no official data |
| Machine learning to fill missing building data ([Stipek et al. 2024](https://doi.org/10.1038/s41598-024-66467-2)) | Floor-count model | Error of a 70 ha site 15%, against 45% with coarse satellite heights ([v1.1](model_review_v11.md)) |
| Testing on unseen areas ([Ploton et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486894)) | Every accuracy figure | Honest numbers |
| Explainable trees (SHAP) | The build-up shown for every hexagon | Each prediction can be read as baseline plus parts |

**What would change the picture:** new information rather than a new method. Candidates are planning rules (allowed floor area), land prices, and real public-transport travel times to jobs. None exists worldwide in open form today. *(Corrected on 22 December 2026: open travel times and home prices for 192 cities were found since, and they [do not improve the prediction](access_prices_heights.md).)* The practice's own space syntax analyses would be a useful test.

## 3. Do interchanges and station density drive density?

**What the model had so far:** the walking distance to the nearest train, metro and tram stop, and the number of stops within 800 m. It did not know how many lines meet at a station, or how much of the network can be reached from it.

### New measures

Built from track layout alone (`pipeline/checks/station_network.py`), because line names are missing for most tracks (only 36% of Kuala Lumpur's metro tracks have one):

| Measure | What it says |
|---|---|
| Stations | Train and metro stations within 1.6 km |
| Lines | Most track directions at one station within 800 m: 2 on a single line, 4 where two lines cross, 6 for three |
| Reach | Stations within 30 minutes, changes and the walk included (closeness in the network) |
| Betweenness | Share of the network's quickest trips that pass through |

The best-connected stations are the expected ones: Shinjuku, Ikebukuro and Ginza in Tokyo, London Bridge and Bank, Outram Park and Marina Bay in Singapore. In London, stations that list one line average 2.5 directions, and those that list five or more 4.3. The measure is still rough: lines that share tracks count once, and some junctions used mainly by freight count too.

### Interchanges are much denser, but the surroundings already show it

Hexagons within 800 m of a train or metro station, compared with those at a station on one line:

| Best station within 800 m | Hexagons | Density | …with the same surroundings | …and the same other drivers | …and the same amenities |
|---|---|---|---|---|---|
| One line | 28,916 | 1.00 | 1.00 | 1.00 | 1.00 |
| A branch | 6,089 | 1.14 | 1.02 | 1.01 | 1.01 |
| Two lines cross | 5,325 | 1.37 | 1.01 | 1.00 | 0.97 |
| Three or more lines | 2,030 | **1.98** | **1.06** | 1.03 | 1.00 |

Places where three or more lines meet are twice as dense as places on one line. The idea is right. But the whole district around such a station is dense, and the model already knows the density 0.6–1.4 km away. Within the same surroundings, the difference shrinks to 6%, and it disappears once amenities are known.

### Adding the measures does not improve the prediction

| Typical error / R², 70 ha site | Areas not seen | Cities not seen | Without amenities |
|---|---|---|---|
| Model as it is | 16.9% / 0.700 | 17.0% / 0.692 | 18.9% / 0.640 |
| + stations within 1.6 km | 16.9% / 0.700 | 17.1% / 0.691 | 19.1% / 0.640 |
| + lines meeting | 16.9% / 0.701 | 17.0% / 0.692 | 19.0% / 0.641 |
| + reach in 30 minutes | 17.0% / 0.700 | 17.0% / 0.691 | 19.0% / 0.640 |
| + betweenness | 16.8% / 0.701 | – | – |
| + all of them | 16.9% / 0.700 | 17.2% / 0.692 | 19.0% / 0.639 |

Differences this small are noise. In cities the model has not seen, each measure helps in fewer than half of the eighteen.

**What if the model knew nothing about the surroundings or amenities?** This is closest to open land, where neither exists yet. It then has only transport, streets, roads and position to go by:

| Location only | Typical error / R² | Better than without it |
|---|---|---|
| Model without network measures | 25.7% / 0.432 | |
| + stations within 1.6 km | 25.5% / 0.430 | 8 of 18 cities |
| + lines meeting | 25.5% / 0.431 | 10 of 18 |
| + reach in 30 minutes | **24.8% / 0.440** | 13 of 18 |
| + all of them | 25.0% / 0.443 | 14 of 18 |

Here **reach** helps a little. How much of the network a place can reach says more than how many lines cross there, as studies in Bangkok and four other cities also find (below). The gain is small, and it disappears as soon as the surroundings are known.

### Centres: having a station matters more than how many lines it has

Share of 70 ha sites that are centres today (at least twice as busy as their surroundings, and among the busiest fifth of the city):

| Best station within 800 m of the site | Share that are centres |
|---|---|
| No station | 4.9% |
| One line | 12.1% |
| A branch | 13.3% |
| Two lines cross | 15.7% |
| Three or more lines | 14.9% |

A station goes with two to three times as many centres. A second line adds a little, and a third nothing more, partly because a centre must stand out from its surroundings and big hubs sit in districts that are busy throughout. Adding the network measures does not help the tool recognise centres (score 0.787 without the number of lines and 0.786 with it; in cities not seen, 0.774 and 0.772; 0.5 is chance, 1 is perfect).

### What a second line adds on a new site

For 13,838 hexagons in the outer half of nine cities, more than 2 km from any train or metro station, a model with the network measures was asked about two cases: a new metro station on one line, and one where two lines meet. Reach was set to what is typical for each kind of station in that city's outer half.

| | On one line | Where two lines meet |
|---|---|---|
| Predicted GFA, amenities unchanged | +3.6% | +3.4% |
| Predicted GFA, amenities following | +15% | +15% |
| Chance of becoming a centre | +12 points | **+15 points** |

So the second line does not show up in how much floor area a place carries, but does show up, modestly, in its chance of being a centre. The chance of a centre is higher here than the +9 points in the lever table, because the model and the set of cities differ. These are patterns between existing places, before the [limits from published studies](lever_evidence_v12.md), not proven effects.

### What published studies say

Read as abstracts unless stated.

| Study | Finding |
|---|---|
| [Tokyo station areas](https://scispace.com/papers/an-application-of-the-node-place-model-to-explore-the-3vhfg7cdbq) | Train time to the centre and the number of train connections, together with jobs, structure development around stations. Government policy matters too |
| [3,540 metro stations in China](https://scispace.com/papers/the-capitalization-and-urbanization-effect-of-subway-2vdbo6v46r) | The more central a station in the network, the higher land prices around it |
| [Bangkok](https://scispace.com/papers/influence-of-urban-railway-network-centrality-on-residential-3piettadzw) | Apartment prices are explained best when closeness in the rail network is included. Major interchanges are candidates for new subcentres |
| [Beijing](https://scispace.com/papers/effect-of-metro-transfer-stations-on-office-space-2hpej9d24y) | Office buildings are twice as dense within 500 m of transfer stations (237 per km²) as within 1,500 m (118). Some new transfer stations opened inside existing office districts and strengthened them |
| [Seoul buildings](https://scispace.com/papers/ceoldoyeog-jeobgeunseongi-geoncugmul-gaebalmildoe-micineun-5aqia08758) | Closeness to a station goes with more floor area for workplaces and shops, with no clear pattern for homes |
| [Paris, 1968–2018](https://scispace.com/papers/transportation-and-urban-spatial-structure-evidence-from-48tow5301s) | A railway station raises the chance that a municipality belongs to a job subcentre by 19–41%, a station on the fast regional network (RER) by 53–76% |
| [Hangzhou](https://scispace.com/papers/impact-of-metro-network-expansion-on-housing-prices-near-fbl9j8l5wfhw) | When the network grows, homes within 500 m of *existing* stations gain 2.4% |
| [Vancouver and Los Angeles](https://scispace.com/papers/measuring-and-decomposing-the-impact-new-rapid-transit-lines-rtmj5wmi7w4m) | The same effect: +4% to +9% in Vancouver, +2% and not significant in Los Angeles |
| [Santiago, São Paulo, Singapore, Barcelona](https://scispace.com/papers/subway-expansion-job-accessibility-improvements-and-home-3fjk9cqc) | Jobs within reach explain price gains better than "a station nearby" |
| [London, 1871–2001](https://scispace.com/papers/density-and-dispersion-the-co-development-of-land-use-and-14a40678i3) | Stations brought people to the suburbs, and people brought stations. In the centre, rail brought offices and pushed residents out |
| [New York](https://scispace.com/papers/developing-densely-estimating-the-effect-of-subway-growth-on-1tyysgetv9) | The subway grew densest where the city was already built. Earlier station density predicts later density only weakly |

So the network matters for land values and for where centres form. It is much harder to show that it raises density by itself, because lines are led to places that are already dense.

### Recommendation

- **Leave the GFA model as it is.** The network measures add nothing once the surroundings are known, and each would be one more thing to explain.
- **If the site tool should tell an interchange from a single stop, do it through the chance of a centre,** not through GFA, and by a few points only. Reach is the better measure: it can be computed from where the station is drawn on the network, so it asks nothing extra of the user. The evidence for this is weak, since the measures do not help recognise the centres of today.

## 4. An error found and corrected: stations that are not open

Checking the network measures showed that v1.2 counted stations that are planned, under construction, closed or part of heritage lines. OpenStreetMap, on which Overture builds, holds them as stations, but there is no working track beside them.

| City | Stop points without working track | What they are |
|---|---|---|
| Singapore | 140 of 900 | Mostly stations of lines being built |
| Manila | 45 of 242 | The unfinished subway and the suspended national railway line |
| Dubai | 16 of 211 | The unfinished Blue Line |
| Tokyo | 20 of 2,311 | Tram stops marked as rail, now counted as tram |
| Sydney 11, Rome 10, London 8, Prague 3, São Paulo 2, Riyadh 1 | | Heritage and miniature railways, closed stations, a funicular |
| The Dutch cities, Kuala Lumpur, New York, Seoul, Nairobi | 0 | |

**The rule now:** a train or metro stop counts only with passenger track within 150 m. It becomes a tram stop if only tram track is there.

**What it changes:** the map now shows 4,202 stations instead of 4,322. Accuracy is the same (16.9%, R² 0.70), and in most cities predictions move by less than 1%. In Singapore, 5% of hexagons move by more than 5%, and 0.7% by more than 10%. The published accuracy figures were not affected, but distances to stations in parts of Singapore, Manila and Dubai were wrong.

For a masterplan this matters more than the averages suggest: a station that is not open yet must be a scenario, not part of today's context.

## Reproduce

From `pipeline/`: `python3 checks/algorithms.py honest|context|rings|lenient`, then `CITYSET=<city> python3 checks/station_network.py` for every city and `python3 checks/station_drivers.py table|area|city|area_no_amenities|area_location_only|centres|lever`.
