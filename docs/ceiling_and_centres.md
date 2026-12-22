# What counts as a centre, and a ceiling for a site

**22 December 2026, second version. The centre definition is in use (since methodology v1.4). The ceiling is a proposal: it is not in the tool. All figures are from v1.4, with fourteen variables.**

The first version of this note proposed one fixed factor (predicted GFA × 1.35) as the ceiling, and a repair of the old centre rule. The fixed factor was rightly questioned as weak and unlikely to hold everywhere. This version replaces both with published methods and tests them. How much more GFA goes with being a centre is in a [separate note](centre_premium.md).

**How the sources were read.** P = read in the relevant parts from a PDF supplied. A = abstract only. Points marked *(our reading)* are ours.

## Short answer

1. **A centre** is a ~70 ha site with significantly more shops, services and workplaces than its part of the city would suggest, or one in the busy core of the city. Both are published statistical tests. They replace two cut-offs we had chosen ourselves.
2. **Against official Dutch records the new definition is clearly better:** the sites it marks hold 1.6 times as much official office, shop and service floor area each (95% range 1.3 to 1.9). Against official lists of centres it does as well as the old one.
3. **1.35 was the spread of the model's own errors.** It was exceeded by 6% of places in London and 19% in Seoul, so it did not mean the same thing in each city.
4. **Its replacement depends on the city and the place.** It keeps its promise – one comparable place in ten is denser – in every city (10–12%) and for every kind of place tested (9–12%).
5. **It needs one more input from a masterplan:** whether the site is planned as a centre. That is where a robust centre definition matters.

## 1. How a centre is defined

**What is measured.** Activity: amenities plus workplaces per hexagon, from Overture places. Section 2 shows why activity and not network centrality.

**Two tests, one for each kind of centre:**

| Kind | Test | Source |
|---|---|---|
| **Sub-centre** | The smooth pattern of activity across the city is drawn with a locally weighted regression on location, using the nearest 50% of sites. A site well above that pattern is a sub-centre: more than 1.64 local standard errors, the 10% significance level | [McMillen 2001](https://ideas.repec.org/a/eee/juecon/v50y2001i3p448-473.html) (A); settings as used for Paris by [Garcia-López, Hémet & Viladecans-Marsal](https://doi.org/10.2139/SSRN.2664538) (P) |
| **City core** | The city's hexagons are shuffled at random many times. A site busier than 99% of what shuffling gives is part of the core | [de Bellefon, Combes, Duranton, Gobillon & Gorin](https://scispace.com/papers/delineating-urban-areas-using-building-density-87b1tgoa2a) (A). Ours is a simplified version: we shuffle hexagons, they redistribute buildings |

The first test cannot see the core, because the smooth pattern peaks there. The Paris study has the same gap and sets the core by hand (the 20 arrondissements).

**How the methods compare:**

| Method | Share of sites marked | Official centres found / found or next door | Dutch official floor area held | Among the busiest sites in official data | Same map with 30% of places missing |
|---|---|---|---|---|---|
| Old rule: 2 × surroundings and top fifth | 7.7% | 68% / 89% | 18% on 6.2% of land | 28% | 92% |
| Sub-centre test only | 6.2% | 62% / 79% | 19% on 3.9% | 39% | 91% |
| City core test only | 3.5% | 45% / 55% | 20% on 3.4% | 45% | 96% |
| Threshold of [Prime Locations](https://www.aeaweb.org/doi/10.1257/aeri.20240193) (busier than 99.5% of the city) | 0.6% | 11% / 19% | 7% on 0.6% | 40% | 98% |
| **Both tests (in use)** | **7.5%** | **70% / 87%** | **26% on 5.6%** | **43%** | **92%** |

- **Official floor area** is office, shop, meeting, hotel, health and education floor area in the Dutch building register, for Amsterdam, Rotterdam, The Hague and Utrecht. It is independent of Overture.
- **"Among the busiest"**: if a method marks 20 sites in a city, how many are among the 20 with most official floor area per hectare?
- **Prime Locations looks for few, dominant centres** (2.3 per city in [their study of 125 cities](https://scispace.com/papers/prime-locations-dvn0eaar923j), P, December 2024 version). That is too few for a tool about new local centres. We used its threshold in our own code, not the authors' package.
- **The settings are not decisive.** With the nearest 30% or 70% of sites instead of 50%, the sub-centre test marks 6.0–6.4% of sites and finds 57–64% of official centres. A looser core test (5% instead of 1%) marks 11% of sites and finds 79%.

**What it changed on the map.** Only the Centre potential view, which was removed in v1.5: the question is how much GFA goes with being a centre, not where one could appear. Raffles Place, Tokyo Station and Seoul City Hall now count as centres. A centre is ranked above another place in 85 of 100 pairs (79 before). Most of that gain comes from the city cores, which are easy to predict. **Outside the cores it is 76 of 100**, so potential for a *new* sub-centre is no more certain than before.

## 2. Why activity and not network centrality

Every definition marks the same number of sites with the same simple rule. We count how many of 47 official centre locations each one finds:

- London: metropolitan and international centres of the [London Plan 2021](https://www.london.gov.uk/programmes-strategies/planning/london-plan/the-london-plan-2021-online/annex-1-town-centre-network) (names also in [this summary](https://en.wikipedia.org/wiki/London_Plan));
- Tokyo: Tokyo Station and the [seven sub-centres](https://japan-experience.com/all-about-japan/tokyo/attractions-excursions/fukutoshin);
- Seoul: [three downtowns](https://www.asiae.co.kr/en/article/2022030310265078933) and the [main centres named for development](https://www.asiae.co.kr/en/article/2026051209372828708);
- Singapore: Raffles Place and the [regional, sub-regional and fringe centres](https://www.ura.gov.sg/land-planning/planning-strategies/decentralisation/).

| Definition | Finds the centre | Finds it or the site next to it |
|---|---|---|
| Amenities only | 68% | 91% |
| **Activity: amenities + workplaces** | **64%** | **89%** |
| Workplaces only | 60% | 87% |
| Density itself | 60% | 91% |
| Rail network centrality | 60% | 74% |
| Lines and directions at stations | 51% | 70% |
| Near a train or metro | 32% | 47% |
| Street centrality (800 m walk) | 17% | 70% |
| Junctions per hectare | 17% | 77% |
| At random | 6% | 47% |

- **Activity finds almost four times as many centres as street centrality.** Adding street centrality to activity makes it worse (38%). The rail measures were helped by the test, because we located each centre by its main station.
- **Centrality is a cause, not the definition.** Central streets attract sub-centres ([Ozuduru, Webster & Chiaradia 2021](https://scispace.com/papers/associating-street-network-centrality-with-spontaneous-and-2cwzoae7qd), A). If centrality defined a centre, "would a better network create a centre?" would answer itself. The same goes for density.
- **Research uses the same kind of data:** sub-centres have been mapped from points of interest in [284 Chinese cities](https://scispace.com/papers/identifying-subcenters-with-a-nonparametric-method-and-4ss5lkxu77) (P).

## 3. What was wrong with 1.35

- **What it was.** We compared observed with predicted GFA on 16,842 sites. One site in ten had more than 1.35 times its prediction. That is all the number says.
- **It measured our errors.** A worse model would have given a *higher* ceiling.
- **It did not mean the same everywhere.** 6% of places in London were above it and 19% in Seoul; 15% of centres in low-density areas.

## 4. What replaces it

**The question is a known one.** Many places stay below what they could hold because of things we cannot measure, such as zoning, ownership or viability. Ecologists have the same problem with habitats. Their standard answer is **quantile regression**: estimate the top of the range directly, as it changes with the conditions, instead of the average plus a margin ([Cade, Terrell & Schroeder 1999](https://scispace.com/papers/estimating-effects-of-limiting-factors-with-regression-3z8e2qnqtc), A, cited 543 times). It has also been used for [efficiency limits in hotels](https://scispace.com/papers/quantile-estimation-of-frontier-production-function-79px55fn26) (A).

**It is then calibrated on the city.** On places left out of the fit, we check how often the limit is passed and correct it, city by city. This is conformal calibration ([Romano, Patterson & Candès 2019](https://scispace.com/papers/conformalized-quantile-regression-4bjwl70er7), A). It makes the "one in ten" hold without assuming a shape for the errors.

**The conditions** are those the tool already has (predicted density, stations, amenities, streets, main roads, jobs in reach, distance to the centre), plus two facts about a masterplan: it is new, and it is or is not planned as a centre.

**Tested on areas the method had not seen** (~70 ha, sites treated as empty). A good ceiling is passed by 10% of places everywhere:

| Method | Lowest and highest city | Lowest and highest kind of place | Error (lower is better) |
|---|---|---|---|
| Fixed 1.35 | 6% – 19% | 8% – 15% | 0.0524 |
| One factor per city | 10% – 11% | 9% – 16% | 0.0517 |
| Quantile regression | 5% – 16% | 9% – 19% | 0.0507 |
| Quantile regression, calibrated per city | 9% – 11% | 9% – 18% | 0.0503 |
| **The same, with "planned as a centre"** | **10% – 12%** | **9% – 12%** | **0.0500** |
| Quantile trees, calibrated per city | 9% – 11% | 10% – 15% | 0.0489 |

Kinds of place: centres, centres in low-density surroundings, near a station, built after 2000, low-density and dense surroundings, least and most dense fifth. The trees fit 2% better but are harder to explain, and we have not tried them with the centre input.

**How much it varies.** The ceiling as a multiple of the predicted GFA:

| City (middle value) | |
|---|---|
| Utrecht, London, São Paulo | 1.23 – 1.25 |
| The Hague, New York, Rotterdam, Manila, Tokyo, Nairobi, Sydney | 1.29 – 1.35 |
| Amsterdam, Rome, Riyadh, Singapore | 1.36 – 1.37 |
| Kuala Lumpur, Dubai, Prague | 1.43 – 1.49 |
| Seoul | 1.58 |

- **Within a city** it typically runs over a range of 0.2 to 0.4 (London 1.16 to 1.35, Seoul 1.39 to 1.76).
- **Planned as a centre:** +14% (90% range +10% to +19%), on top of what its amenities and stations add to the prediction.
- **A new neighbourhood:** +6% (+1% to +15%).
- **It does not copy the surroundings.** For centres the ceiling is 1.78 times the density around them, and 1.85 times in low-density areas. For other places it is 1.28 times.

**Rejected alternatives:**

- **Stochastic frontier**, the usual economic method for a maximum. It needs errors skewed towards low values. Ours lean the other way in 13 of 18 cities, a [known reason for the method to fail](https://scispace.com/papers/the-wrong-skewness-problem-in-stochastic-frontier-models-a-4kgox4wl5u) (A).
- **Economic height**, where the last floor pays for itself ([Ahlfeldt & Barr](https://scispace.com/papers/the-economics-of-skyscrapers-a-synthesis-4af4kc8n0z), A). This is the strongest theory, but it needs land prices and building costs, which have no free worldwide source. It could be added for a single project where you have them.

## 5. What a site would show

One comparison: **the brief, the ceiling and the difference.** The city map keeps observed, predicted and the difference.

- **Brief above the ceiling:** nine in ten comparable places in this city are less dense. Change the conditions (stations, streets, amenities, a centre or not) or the brief.
- **Brief below the ceiling:** comparable places have reached it. That is not the same as likely. The ceiling is a limit, not a target.
- **Height:** the ceiling is GFA for the whole site. Dividing by the share of the ground that is built gives the *average* number of storeys. A single tower can be higher.
- **"Planned as a centre" must be earned.** The plan should bring the activity of a centre as defined in section 1. The amenities entered should not go above what the city's own centres have.

## 6. What three planning papers add

| Paper | What it says | What it means here |
|---|---|---|
| [Owens, Rossi-Hansberg & Sarte 2017](https://www.nber.org/papers/w23146), Detroit (P, working paper) | The same neighbourhood can settle in two states, developed or vacant. Developers and residents each wait for the other. A credible guarantee of a minimum investment can move it | A ceiling shows what a place can hold. Reaching it takes scale and commitment at the start |
| [Tsivanidis](https://www.aeaweb.org/doi/10.1257/aer.20190874), Bogotá (P, 2023 draft; published figures may differ) | Building did not respond to the new bus rapid transit, because zoning did not change. In the model, a well-targeted sale of extra density would have raised the welfare gain by about 44% | Observed density includes the rules of the time. Where rules are tight, our ceiling is **too low** for what the market would build |
| [Yang 2026](https://doi.org/10.1016/j.cities.2026.107206), Shanghai (P) | Simulation of nine scenarios. Only scenarios that bring jobs and homes together at the sub-centre raise both land value and residents' welfare, and only some of those do | A centre is a combination, which supports activity over a single measure such as centrality |

## 7. Limits

- **Only for cities in the tool.** In a city whose own buildings are not used, between 4% and 21% of places pass the ceiling. It should not be shown there.
- **It is not a physical or legal maximum.** One comparable place in ten is denser. It says nothing about viability or permission.
- **Today's city, with today's rules.** It can be too low where rules are tight.
- **Data errors are part of it.** Part of the spread between places is error in observed GFA. The highest multiples include Dubai and Kuala Lumpur, where nearly all floors are estimated. In the four Dutch cities, with official data, it is 1.23 to 1.36.
- **Only ~70 ha was tested.** Smaller sites need a higher ceiling and larger ones a lower one.
- **The effects are associations.** Centres are denser than similar places. That does not prove that declaring a centre brings the density.
- **The official centres are few:** 47 in four cities, and planners partly choose them for their activity. We found the names through search summaries, as the planning sites could not be opened from here. The Seoul list mixes two plans, and Sydney was left out because its list could not be confirmed. Fourteen are still missed, among them Stratford, Osaki and Tampines.
- **Overture places are not jobs.** In the Dutch cities, activity and official floor area rank sites similarly (correlation 0.75), not identically.

Code: `pipeline/centres.py`, `pipeline/checks/centre_methods.py`, `centre_definition.py`, `ceiling.py` and `ceiling_methods.py`. Results are written to `data/out/`.
