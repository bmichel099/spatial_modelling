# Two cities the model has never met, and the timing test with four cities

**Task 7b of the height model, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the equation of the [height model](height_model.md), nor the live model, v2.1.1, nor the map.

*Sections 1 to 5 were written and committed before any height of the two cities was looked at.*

**Results, added after the run ([section 6](#6-the-results-in-short)):**

- **The timing test does not settle whether stations make buildings taller.** A new station keeps its credit of 0 to +12% on average floors, with +6% in the central figure.
- **The two new cities disagree.** Next to stations of its new metro, Jakarta has 45% more floors and Hyderabad only 6%. Together they are level with the other cities (+24% against +26%). By our rule that points to placement: metros this new cannot have made most of the buildings taller. Riyadh and Dhaka pointed the other way (+4%).
- **Jakarta decides the answer.** Without it, the other three cities would have supported the credit. It stays in, because it was chosen before any result.
- **On average floors, the height model works in both cities.** Its typical error is 16% in Hyderabad and 9% in Jakarta.

**How the sources were read.** F = full text or data. A = abstract only. S = search result only: the figure stands in the summary of the page, which could not be opened from here.

## 1. What is done, and what had been seen before

The metros of Hyderabad and Jakarta opened after most of their buildings ([how they were chosen](new_metro_cities.md)). Neither city played any part in choosing the drivers of the height model or in fitting it. That allows two tests:

1. **Does the model work in a city it has never met?** It predicts both cities as it is.
2. **Do stations make buildings taller, or were they put next to tall buildings?** The [timing test](height_timing.md) is repeated with four cities instead of two: Riyadh, Dhaka, Hyderabad and Jakarta.

**Fixed in advance**

- Both cities are added at once. No third one is added later because of the result.
- The model is not fitted again with them.
- The answer can support the credit for a new station (0 to +12% on average floors) or remove it. It cannot raise it.

**Already seen**

- Everything in the first timing test. Next to a metro station, Riyadh and Dhaka had 3% more floors, and the other cities 27%. **So only the two new cities are a blind test.**
- The effect of all rail stations together in every present city, with the present equation. The metro alone had not been seen with this equation.
- For the two new cities: streets, stations, centres, slopes, and how many buildings have recorded floors. **No height or number of floors, neither on its own nor next to a station.**
- The rules were tried on made-up floors, and the script on shuffled data of other cities, before they were fixed.

## 2. The two cities

| | Hyderabad | Jakarta |
|---|---|---|
| Metro opened | Nov 2017 – Feb 2020 | Mar 2019 – Sept 2026 |
| New metro stations on our map | 57 | 46 (metro 13, light rail 29, airport train 4) |
| Older railway stations on our map | 46 | 64 |
| Buildings with recorded floors, share of ground area | 1% | 5% |
| Buildings mapped, against what satellites see | 74% | 90% |
| **Main centres** | HITEC City (Madhapur) and the Financial District (Nanakramguda) | Its published prime location (51_1) |
| Historic centre | Charminar | Merdeka Square |

**Data.** The same steps and sources as for every other city. The floor model is used as it is and learns nothing from the two cities. As everywhere, metres per floor are measured in the city itself as far as it has enough recorded buildings.

**Main centres.** Jakarta's is the [published prime location](https://github.com/Ahlfeldt/AABPL-toolkit) (F), the only one in its study area. Hyderabad is not on that list. Its two centres are the office districts that hold [about 91% of the city's office space](https://addressadvisors.com/market-insights/hyderabad-commercial-real-estate-market-dynamics-q1-2026) (S, since confirmed on the page itself, Q1 2026), placed where OpenStreetMap puts their names ([1](https://www.openstreetmap.org/node/2926946739), [2](https://www.openstreetmap.org/node/10724816503)) (F). They lie 14 and 16 km from Charminar. Minutes go to the nearest centre, as in [published centres](published_centres.md). For Hyderabad, every result is also shown with the historic centre.

**How they compare with the 24 cities.** Jakarta lies inside what the model has seen. Hyderabad lies just outside: its typical place is further from a main centre (24 minutes by car, against 14 to 23 in the other cities), has more street junctions, and was built later (the least land built over in 1975). So we expect the model to do less well there.

## 3. How the model is scored

By the rules of the [validation](height_validation.md), with the stored equation and the stored ranges:

- **Sites of about 70 ha.** Average floors is the main outcome. Tall floors, coverage of usable land and floor area per usable land stand beside it.
- **Four scores:** typical error, R², slope, and the share of sites inside the 80% range.
- **Two simple rules beside it:** the city average, and distance to the main centre alone.
- **It fails in a city** if its typical error on average floors is not lower than that of the city average, if it explains less than 10% of the differences, or if fewer than 65% of the sites lie inside the range.

**What to compare with,** for average floors in cities the equation has not seen: typical error 20.3% (distance alone 20.8%, city average 27.2%), R² 0.26, and 85% of the sites inside the range.

**The scores are flattered.** Nearly all floors in both cities are estimated. Estimated floors [differ less than real ones](height_errors.md), so they are easier to predict. In the eight cities with recorded floors, the typical error was 23.9%.

## 4. The timing test with four cities

**What is measured.** In every city on its own: how many more floors go with a metro station at 400 m that reaches 40 others, with the other drivers held constant. Every city counts once.

**The idea.** A metro that was not open yet cannot have made buildings taller. If places next to the new stations have just as many extra floors as elsewhere, the extra floors elsewhere are probably placement too.

### The words

The four cities are compared with every possible group of four among the 22 cities with a metro. There are 7,315 such groups. (The Dutch cities count as one. Nairobi has no metro.)

| Word | Meaning |
|---|---|
| **As large** | The average of the four is at least three quarters of the average of the other 18 |
| **Clearly smaller** | All three hold: |
| | **1.** Fewer than 5% of all groups of four lie as far below the other cities |
| | **2.** The average of the four is at most three quarters of the average of the six other cities with few recorded floors (Bangkok, Cairo, Istanbul, Kuala Lumpur, Manila, Santiago), because estimated floors flatten differences |
| | **3.** The two new cities on their own are smaller than elsewhere, and also at most three quarters of the average of those six |
| **Not clear** | Anything else |

**Condition 3 is stricter than the brief,** which only asks that the two new cities are smaller than elsewhere. Riyadh and Dhaka are so low that they pull the four down almost whatever the new cities show. This is what the two new cities would have to show, if all others stay as in the first test (metro alone):

| Extra floors in the two new cities, on average | Our rule | The brief word for word |
|---|---|---|
| Up to +15% | Clearly smaller | Clearly smaller |
| +15 to +22% | Not clear | Clearly smaller |
| +22 to +39% | Not clear | Not clear |
| +39% or more | As large | As large |

The other cities with few recorded floors show +20%. So by the brief's wording, two new cities that look just like them would count as support. We work out both. If only the brief's wording says "clearly smaller", the answer is "not settled", and we say so.

### The five versions

The same word is needed in all five. Otherwise it is "not clear".

| Version | Why |
|---|---|
| 1. The equation of the height model, with metro and train stations apart | Only the metro came after the buildings |
| 2. Access to jobs instead of minutes to the main centre | The agreed check on every result |
| 3. Historic centres in every city | The choice of centre should not decide the answer |
| 4. Land built over in 1975 and 2000 held constant | Stations may be placed differently in the four cities |
| 5. The first version, every gap divided by its error | A small or noisy city can look extreme by chance ([MacKinnon and Webb 2016](https://scispace.com/papers/randomization-inference-for-difference-in-differences-with-3xnlniaala), A) |

### The answer

It is read on average floors only, because the credit is on average floors only.

| Answer | When | What a plan gets for a new station | What the tool says |
|---|---|---|---|
| **(a)** | As large | Nothing | The extra floors near stations mostly show where stations were placed. A new station gets no extra height |
| **(b)** | Clearly smaller, and it remains | 0 to +12%, with +6% in the central figure, as now | The timing test supports this credit. Four cities are support, not proof |
| **(c)** | Anything else | The same as in (b) | The timing test does not settle whether the extra floors near stations are an effect or placement |

**It remains** if, over the 21 city sets of the model, the metro effect keeps at least three quarters of its size when the land built over in 1975 and 2000 is held constant, and its range excludes zero.

**The two new cities come first.** They are the only blind evidence. So we first say what they show on their own, whatever the answer is: the same comparison, with all pairs among 20 cities, leaving out Riyadh and Dhaka. If they point the other way than Riyadh and Dhaka, we say that next to the answer.

**Shown beside the answer. This decides nothing:**

- the rule of the first test, word for word, with four cities;
- older railway stations in the same cities. If estimated floors hid the effect of stations, it should be hidden there too;
- the historic centre in Hyderabad only, and all rail stations together;
- coverage of usable land and floor area.

### What differs from the first test

| | First test | Now | Why |
|---|---|---|---|
| Equation | Six drivers, historic centres | The seven drivers and the centres of the height model | This is the model that would give the credit |
| Stations | All rail stations in four of the five versions | The metro alone in all five | 14 of the 31 stations in Dhaka, 46 of 103 in Hyderabad and 64 of 110 in Jakarta are on older railways. They say nothing about timing |
| Comparison | 210 pairs of cities | 7,315 groups of four | Four cities instead of two |
| "Clearly smaller" | Conditions 1 and 2 | Condition 3 added | From the brief, made stricter |

**Reading the metro alone is not a neutral choice.** In the first test, it was the only one of the five versions in which Riyadh and Dhaka were "clearly smaller" on floors. That is why the first test's own rule is shown next to the answer.

## 5. What the test can and cannot show

**How often would it give each answer, if we knew the truth?** We tried the test 4,000 times on made-up floors, with the real streets, stations and centres. The hidden causes have the size and pattern of the real errors of the model. The effect of a station differs between cities as much as in the first test. No floor of the two new cities is used. The 21 city sets stand as the first test saw them, so only the two new cities are open.

| If, in the two new cities, the extra floors near a metro station are really | "As large" | "Clearly smaller" | "Not clear" | "Clearly smaller" by the brief word for word | The two new cities alone: "as large" | "Clearly smaller" |
|---|---|---|---|---|---|---|
| as many as elsewhere: all placement | 10% | **7%** | 83% | 12% | 71% | 0% |
| as many, but flattened by estimated floors | 3% | **22%** | 75% | 29% | 45% | 1% |
| half as many | 0% | **49%** | 50% | 57% | 18% | 8% |
| none: elsewhere, all of it is an effect | 0% | **91%** | 9% | 92% | 1% | 46% |

- **"Clearly smaller" is support, not proof.** It comes in 91 of 100 cases if all of the extra floors are an effect. But it also comes in 7 of 100 if none of them are, and in 22 of 100 if estimated floors flatten the differences in the two new cities. By the brief's wording these two are 12 and 29.
- **It says little about the size of the effect.** If half of the extra floors are an effect, the test says "clearly smaller" in about half of the cases.
- **The two new cities alone are a weaker test, but a cleaner one.** They give a wrong "clearly smaller" in at most 1 of 100 cases and a right one in 46. "As large" would speak against a full effect: it comes in 1 of 100 cases if all of the extra floors are an effect, and in 71 if none are. "Not clear" would be no evidence for either side.
- **If nothing had been seen before,** our rule would say "clearly smaller" in 87 of 100 cases if all is an effect, and in 2 if none is. The first test's own rule: 73 and 2.

**Limits**

- **Zero credit is almost out of reach.** Riyadh and Dhaka are so low that the two new cities would need about +39% to make the four "as large". So the test can support the credit, but it can hardly remove it. This is another reason to look at the two new cities on their own first.
- **It is a second look.** Adding data after an unclear first result raises the chance of a false alarm, typically from 5% to between 6 and 9% ([Sagarin, Ambler and Lee 2014](https://scispace.com/papers/an-ethical-approach-to-peeking-at-data-2sq3nfqsn1), A).
- **Four is still few.** A related test works well from [four new cities and a similar number of others](https://scispace.com/papers/permutation-inference-with-a-finite-number-of-heterogeneous-3ulbtbyq) on (Hagemann 2023, A). Ours is simpler and does not have that guarantee.
- **Estimated floors can hide an effect.** Predicted values pull towards the average, and can bias an effect in [any direction](https://scispace.com/papers/a-warning-about-using-predicted-values-from-regression-3m4p06u4ip) (Ogburn et al. 2021, A). Conditions 2 and 3 guard against this only as far as the six other cities are estimated in the same way.
- **Some buildings may have reacted already.** Hyderabad's metro opened first in 2017, and developers can build before a line opens. Jakarta's rules for extra floor area have been [linked to the growth of mass transit](https://scispace.com/papers/contested-volumetric-space-fl-oor-area-uplift-policy-in-2g1v360r) (Herlambang et al. 2022, A). Early building makes the four cities look more like the others. It cannot cause a wrong "clearly smaller".
- **Planning rules differ.** Hyderabad is reported to have had [no general cap on floor area since 2006](https://www.mdpi.com/2073-445X/14/12/2382) (S). Its heights may follow demand more freely than in most of our cities.
- **Stations are not placed alike everywhere.** In Riyadh and Dhaka they stand on land that was emptier than the land next door ([first test](height_timing.md#5-what-the-test-can-and-cannot-show)). Version 4 and "it remains" take care of this only in part.

## 6. The results in short

*Run on 24 December 2026, after sections 1 to 5 were committed. The rules were not changed.*

1. **The timing test is not settled, with four cities either.** They have +14% extra floors next to a metro station, against +26% in the other 18. That can still be chance: 752 of the 7,315 possible groups of four are as low (10%, and fewer than 5% were needed). All five versions say "not clear". **The credit for a new station stays as it is.**
2. **The two new cities on their own say "as large", in all five versions:** +24% against +26%. In our trials ([section 5](#5-what-the-test-can-and-cannot-show)), this came out in 71 of 100 cases if all of the extra floors are placement (45 if estimated floors flatten the differences), in 18 if half of them are an effect, and in 1 if all of them are. **They point the other way than Riyadh and Dhaka** (+4%, "clearly smaller" in four of five versions).
3. **But the two disagree, and Jakarta decides the answer.** Jakarta has +45%, Hyderabad +6%. Without Jakarta, the other three would say "clearly smaller" in all five versions ([section 10](#10-looked-at-after-the-result)). That is no reason to leave it out: it was chosen before any result.
4. **On average floors, the height model works in both cities it had never met.** Its typical error is 16% in Hyderabad and 9% in Jakarta, against 23% and 16% with the city average. In Hyderabad, distance to the main centres alone does as well. In Jakarta it does not.
5. **It fails on tall floors in Jakarta,** and on average floors in Hyderabad if Charminar is taken as the main centre.
6. **Nothing changes in the model or on the map.** No more cities are added to this test.

## 7. Does the model work in a city it has never met?

**With the main centres of section 2:**

| | City | Typical error: model | Distance alone | City average | R²: model | Distance alone | Slope | Inside the 80% range |
|---|---|---|---|---|---|---|---|---|
| **Average floors** | Hyderabad | **16.1%** | 15.9% | 23.1% | 0.39 | 0.40 | 1.15 | 92% |
| | Jakarta | **9.4%** | 11.0% | 16.1% | 0.39 | 0.26 | 0.98 | 96% |
| | *Unseen cities before* | *20.3%* | *20.8%* | *27.2%* | *0.26* | *0.22* | *0.97* | *85%* |
| **Tall floors** | Hyderabad | **28.6%** | 28.9% | 37.9% | 0.27 | 0.31 | 0.95 | 92% |
| | Jakarta | **82.7%** | 82.6% | 103.7% | 0.01 | −0.03 | 1.60 | 79% |
| | *Unseen cities before* | *51.6%* | *52.7%* | *67.6%* | *0.12* | *0.08* | *1.09* | *80%* |
| **Coverage of usable land** | Hyderabad | **20.4%** | 26.4% | 24.3% | 0.25 | −0.25 | 1.21 | 80% |
| | Jakarta | **13.7%** | 16.8% | 19.4% | 0.38 | 0.17 | 1.27 | 89% |
| | *Unseen cities before* | *20.5%* | *21.7%* | *23.4%* | *0.15* | *0.07* | *0.80* | *80%* |
| **Floor area per usable land** | Hyderabad | **26.6%** | 33.1% | 34.3% | 0.31 | 0.04 | 0.98 | 86% |
| | Jakarta | **18.7%** | 20.9% | 25.0% | 0.45 | 0.40 | 1.00 | 92% |
| | *Unseen cities before* | *30.0%* | *30.4%* | *38.1%* | *0.28* | *0.21* | *0.92* | *81%* |

*Unseen cities before:* the averages of the [validation](height_validation.md#7-the-scores) over the 24 cities.

- **Average floors: yes, in both.** None of the three signs of failure shows. The error is 30% lower than with the city average in Hyderabad and 41% lower in Jakarta. In the 24 cities it was 25% lower.
- **Most of it is distance again.** In Hyderabad, distance to the main centres alone is as good as the model. In Jakarta the other drivers help (9.4% against 11.0%). For coverage they help in both.
- **We expected the model to do less well in Hyderabad. On average floors, it did not.**
- **Tall floors fail in Jakarta.** The model explains about 1% of the differences there, and 10% were needed. Jakarta has a few places with many towers and a wide low-rise city around them: in half of its sites, the tallest tenth of the floor area reaches no more than 3 floors. The towers raise the level of the whole city, so the model expects too much in most places. A tool that shows Jakarta would have to say that its tall floors cannot be used.

**The scores are flattered, for two reasons.** Only 4% of the floor area in Hyderabad and 12% in Jakarta has recorded floors. The rest is estimated, and estimates differ less than real floors. And the main centres of Hyderabad are today's office districts. Offices cluster where buildings are tall, so closeness to them [looks more important than it is](published_centres.md#9-is-closeness-flattered-yes-beyond-the-limits).

**With the historic centre:**

| | City | Typical error: model | Distance alone | City average | R²: model | Distance alone | Slope | Inside the 80% range |
|---|---|---|---|---|---|---|---|---|
| **Average floors** | Hyderabad | **20.2%** | 22.2% | 23.1% | −0.10 | −0.36 | 0.31 | 83% |
| | Jakarta | **8.8%** | 9.4% | 16.1% | 0.38 | 0.28 | 0.93 | 95% |
| **Tall floors** | Hyderabad | **36.4%** | 36.1% | 37.9% | −0.28 | −0.49 | 0.03 | 86% |
| | Jakarta | **81.9%** | 81.6% | 103.7% | 0.01 | −0.02 | 1.49 | 81% |
| **Coverage of usable land** | Hyderabad | **18.2%** | 21.5% | 24.3% | 0.36 | 0.11 | 1.17 | 85% |
| | Jakarta | **14.1%** | 17.0% | 19.4% | 0.37 | 0.17 | 1.21 | 89% |
| **Floor area per usable land** | Hyderabad | **29.8%** | 32.3% | 34.3% | 0.06 | −0.15 | 0.60 | 80% |
| | Jakarta | **17.3%** | 17.9% | 25.0% | 0.45 | 0.42 | 0.95 | 92% |

- **In Hyderabad the centre decides.** With Charminar the model fails on average floors: it explains none of the differences (R² −0.10, and 0.10 was needed). On tall floors it is worse still (−0.28). Only coverage gets better.
- **In Jakarta it hardly matters:** the two centres are 4 km apart.
- **For the masterplan tool:** in a city without a published centre, the result depends on the centres that the user enters. The tool should ask for the business centres of today, and say how much hangs on them. *([It does](masterplan_tool.md#8-centres), since 24 December 2026.)*

## 8. The timing test

### The two new cities on their own

They come first, because they are the only cities not seen before.

| Version | Hyderabad and Jakarta | The other 18 | The six with few recorded floors | Pairs as low | Word |
|---|---|---|---|---|---|
| 1. The equation of the height model, metro and trains apart | +24.0% | +25.7% | +21.0% | 93 of 190 (49%) | as large |
| 2. Access to jobs instead of minutes | +23.6% | +24.6% | +20.2% | 98 of 190 (52%) | as large |
| 3. Historic centres in every city | +23.0% | +26.9% | +21.2% | 81 of 190 (43%) | as large |
| 4. Land built over earlier held constant | +23.4% | +25.5% | +20.8% | 90 of 190 (47%) | as large |
| 5. Version 1, every gap divided by its error | +24.0% | +25.7% | +21.0% | 91 of 190 (48%) | as large |

**The word is "as large", and they point the other way than Riyadh and Dhaka.** But the average hides two very different cities. Jakarta's +45% is the third highest of all 22. Hyderabad's +6% is the fifth lowest, close to Riyadh (+6%) and Dhaka (+3%), and its range ends below the average elsewhere.

### The four cities

| Version | The four | The other 18 | The six with few recorded floors | Groups of four as low | Word |
|---|---|---|---|---|---|
| 1. The equation of the height model, metro and trains apart | +13.6% | +25.7% | +21.0% | 752 of 7,315 (10%) | not clear |
| 2. Access to jobs instead of minutes | +12.2% | +24.6% | +20.2% | 717 of 7,315 (10%) | not clear |
| 3. Historic centres in every city | +12.9% | +26.9% | +21.2% | 548 of 7,315 (7%) | not clear |
| 4. Land built over earlier held constant | +14.4% | +25.5% | +20.8% | 931 of 7,315 (13%) | not clear |
| 5. Version 1, every gap divided by its error | +13.6% | +25.7% | +21.0% | 853 of 7,315 (12%) | not clear |

**The answer is (c), not settled.** Condition 1 fails in every version: too many other groups of cities are as low.

- **By the brief word for word:** the same answer. Our stricter condition 3 made no difference.
- **By the rule of the first test:** the same answer. Three of its five versions say "clearly smaller" and two say "not clear". Four of the five count all rail stations. That pulls the new cities down, because older railway stations in Hyderabad and Jakarta go with hardly any extra floors. This says nothing about timing.
- **It remains:** yes. Over the 21 city sets of the model, the metro effect is +21.5%, and +21.9% (+15.8 to +28.3) with earlier building held constant. This would only have mattered for answer (b).

### Every city

![Extra floors near a metro station in every city](images/metro_floors_by_city.png)

| City | Metro station, with its range | Access to jobs instead | Historic centres | Earlier building held constant | Older railway stations |
|---|---|---|---|---|---|
| **Metro newer than most buildings, first seen now** | | | | | |
| Hyderabad | +5.9% (−5 to +18) | +8.3% | +5.6% | +5.2% | −3.8% (−14 to +7) |
| Jakarta | +45.2% (+18 to +78) | +41.1% | +43.3% | +44.7% | +3.5% (−8 to +17) |
| **Metro newer than most buildings, seen before** | | | | | |
| Riyadh | +5.6% (−5 to +17) | +4.8% | +4.5% | +5.4% | – |
| Dhaka | +2.6% (−22 to +35) | −1.0% | +2.6% | +6.7% | +8.5% (−18 to +43) |
| **Other cities with few recorded floors** | | | | | |
| Bangkok | +39.3% (+30 to +49) | +37.9% | +38.2% | +40.4% | −1.7% (−8 to +6) |
| Cairo | +9.8% (−3 to +24) | +10.0% | +9.8% | +10.8% | +6.1% (−9 to +24) |
| Istanbul | +1.5% (−10 to +14) | +0.8% | +1.2% | +1.4% | +6.9% (−16 to +37) |
| Kuala Lumpur | +35.7% (+22 to +51) | +36.0% | +36.6% | +34.1% | +11.6% (−3 to +28) |
| Manila | +18.3% (−3 to +44) | +16.6% | +20.4% | +18.0% | unclear |
| Nairobi | – | – | – | – | −4.4% (−17 to +11) |
| Santiago | +26.2% (+13 to +41) | +24.4% | +25.7% | +24.4% | +2.6% (−16 to +26) |
| **Other cities** | | | | | |
| Dubai | +84.3% (+15 to +194) | +86.4% | +94.0% | +85.5% | – |
| Dutch cities (4) | +29.6% (+17 to +44) | +29.1% | +29.4% | +29.5% | +16.4% (+4 to +30) |
| Houston | +15.4% (−50 to +167) | +11.0% | +29.9% | +10.7% | −21.1% (−78 to +182) |
| London | +12.3% (+9 to +16) | +11.7% | +12.0% | +11.8% | +10.0% (+6 to +14) |
| New York | +13.7% (+5 to +23) | +11.1% | +12.9% | +14.1% | +17.9% (+5 to +32) |
| Prague | +31.7% (+6 to +64) | +31.7% | +31.7% | +30.6% | −17.8% (−31 to −2) |
| Rome | +2.9% (−12 to +20) | +1.7% | +2.9% | +3.1% | +7.8% (−8 to +27) |
| São Paulo | +32.4% (+16 to +51) | +29.1% | +31.5% | +31.2% | +16.7% (+5 to +29) |
| Seoul | +22.8% (+14 to +32) | +22.6% | +22.8% | +26.0% | +46.4% (+26 to +70) |
| Singapore | +39.3% (+23 to +58) | +38.8% | +39.3% | +41.0% | unclear |
| Sydney | +47.7% (+3 to +111) | +46.9% | +49.1% | +48.0% | +42.6% (+27 to +60) |
| Tokyo | +22.1% (+16 to +28) | +21.1% | +21.8% | +22.2% | +15.2% (+11 to +20) |

*A station at 400 m that reaches 40 others, against none, on average floors. Ranges: 95%, from leaving out one area of about 36 km² at a time. "Unclear": the range is too wide to say anything. The averages are taken in logs, so that one very high city counts for less.*

### Coverage and floor area

These decide nothing, because the credit is on average floors only.

| Measured on | The four | Of these, the two new ones | The other 18 | Groups of four as low | The five versions, our rule | The brief word for word |
|---|---|---|---|---|---|---|
| Coverage of usable land | −7.7% | −3.9% | +7.6% | 13 of 7,315 | "clearly smaller" in 3 and "not clear" in 2 | "clearly smaller" in 3 and "not clear" in 2 |
| Coverage of usable land, earlier building held constant | +1.4% | +4.4% | +4.9% | 1,072 of 7,315 | "not clear" | "not clear" |
| Floor area | +2.9% | +19.7% | +37.1% | 27 of 7,315 | "not clear" in 5 | "clearly smaller" in 4 and "not clear" in 1 |
| Floor area, earlier building held constant | +14.0% | +29.5% | +33.2% | 366 of 7,315 | "not clear" | "not clear" |

- **The ground covered is clearly lower in the four cities, but this is about where the stations were put.** Once the land built over in 1975 and 2000 is held constant, the gap is no longer clear. The [first test](height_timing.md#6-results) said the same.
- **Floor area:** by the brief's wording, four of five versions would say "clearly smaller". The fifth, with earlier building held constant, does not. So this would not be settled either.

## 9. What it means for a masterplan

- **The credit stays:** 0 to +12% on average floors for a new station, with +6% in the central figure, and nothing on coverage. The result without the station always stands next to it.
- **What the tool says:** "The timing test does not settle whether the extra floors near stations are an effect or placement."
- **Does the range still fit? Yes.** It is a [working limit](note_corrections.md#the-credit-for-a-new-station-row-3), not an estimate. If stations had been placed alike everywhere, the test's own estimate of the effect would be +11%, with a range from −6% to +31%. (With Riyadh and Dhaka alone, the first test gave +14%, −10% to +44%.) From the two new cities alone, it would be +1% (−20% to +28%).
- **A full effect looks unlikely.** If all of the +26% were an effect, the two new cities would have said "as large" in only 1 of 100 trials.
- **We would give the result without the station as much weight as the central figure.** The +6% is the middle of the range: a judgement, not a measurement.
- **What could settle it:** following the same places before and after their stations opened (task 11 of the plan). Both new cities have yearly building heights from 2016 to 2023, so they can serve again there.

**This does not show that stations have no effect.** It shows, in Jakarta, that many extra floors can stand next to stations before the stations could have caused most of them.

## 10. Looked at after the result

*This decides nothing. It is here to understand the result.*

**Does one city decide the answer? Yes, Jakarta.**

| Without | The other three | The other 18 | Groups of three as low | The five versions |
|---|---|---|---|---|
| Riyadh | +16.4% | +25.7% | 278 of 1,330 | "not clear" in all |
| Dhaka | +17.5% | +25.7% | 323 of 1,330 | "not clear" in all |
| Hyderabad | +16.3% | +25.7% | 273 of 1,330 | "not clear" in all |
| **Jakarta** | **+4.7%** | +25.7% | **11 of 1,330** | **"clearly smaller" in all** |

So in three of the four cities, a metro that is newer than the buildings goes with few extra floors, and in one it goes with many. Leaving Jakarta out would be choosing the answer: it was picked before any result.

- **It is not only the size of its figure.** If every city counts by its place in the order instead, 830 of the 7,315 groups of four are as low (11%), which is still "not clear".
- **It is not one part of the city.** Without any one area of about 36 km², Jakarta stays between +35% and +52%. Hyderabad stays between +3% and +9%.

**Which stations in Jakarta?**

| New stations | Extra floors next to a station | Average floors within 500 m |
|---|---|---|
| Metro line, 13 stations, opened in March 2019 | +69% (−1 to +188) | 5.9 |
| Light rail and airport train, 33 stations | +30% (+7 to +57) | 3.3 |
| *Whole study area* | | *2.5* |

The metro line serves [Sudirman and Thamrin](https://scispace.com/papers/analisis-kualitas-pelayanan-pada-mrt-dan-bus-transjakarta-c47gp76184ei) (Ayawaila and Tambunan, A), streets of the central business district. Sudirman was [known for its many tall buildings](https://scispace.com/papers/identifikasi-fasad-arsitektur-tropis-pada-gedung-gedung-5asmkb1vma) already in 2015 (Dananjaya and others, A), four years before the line opened. That is what placement looks like. But we cannot rule out that some towers were built because the line was coming: construction began in [2013](new_metro_cities.md#6-sources-for-stations-and-dates).

**What stood on the land before?** In all four cities, the land near the new stations was *less* built over than the land next door. In the other 18 it was slightly *more*:

| Land built over near a metro station, against next door, in percentage points | Hyderabad | Jakarta | Riyadh | Dhaka | The other 18 |
|---|---|---|---|---|---|
| in 1975 | −3.4 | −4.1 | −3.2 | −4.2 | +1.3 |
| in 2000 | −4.3 | −4.4 | −4.0 | −6.2 | +1.1 |

On its own, only Jakarta's figure for 2000 is clear (standard error 1.3 points). But all four point the same way. So these new metros were placed differently from the older ones, and the comparison is not a clean one. Holding earlier building constant corrects for this only in part.

**Do estimated floors hide the effect in Hyderabad?** We cannot tell. Its older railway stations show nothing either (−4%). But they show little in the other cities with few recorded floors too: +3% on average, without Manila, whose figure is too uncertain to use.

## 11. Where this differs from the brief, and what stays open

- **Condition 3 is stricter than the brief** (section 4). It made no difference to the answer.
- **The metro is read alone in all five versions.** The first test read all rail stations in four of them. Its own rule gives the same answer.
- **The two main centres of Hyderabad** stand where OpenStreetMap puts the names of the districts. The share of office space in them came from a search summary. It has since been confirmed on the source page (Q1 2026).
- **"As large" for the four cities was almost out of reach,** as section 5 says. The test could hardly have removed the credit.
- **Some of Jakarta's stations are very new.** The last ones opened in September 2026. They are counted, because a station that was not open cannot have made buildings taller.
- **The model was not fitted again** with the two cities. That is a separate decision.

## 12. Checks

- **Separate code** gives the same effect in every city (within 0.001 points), the same number of groups, also without one city, and the same 48 scores. All figures in the tables of sections 7 and 8 were read back from this page and agree with the result files. It also reproduces the first timing test on the 24 cities.
- **The stored equation** is the one fitted on the 24 cities: the same fit gives the same weights within 0.000001.
- **A second run** gives identical results.
- **Unchanged:** the model, its ranges, the list of cities, the live model and the map.

**How to repeat it:** from `pipeline/`, `python3 checks/two_new_cities.py get hyd` and `get jkt` (about 20 minutes each), then `rehearse`, `scores`, `timing`, `later` and `picture`. The results are in `data/out/two_new_cities_*.csv`.
