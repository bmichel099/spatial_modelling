# Two cities the model has never met, and the timing test with four cities

**Task 7b of the height model, 24 December 2026.** On branch `claude/height-drivers`. It changes neither the equation of the [height model](height_model.md), nor the live model, v2.1.1, nor the map.

*Sections 1 to 5 were written and committed before any height of the two cities was looked at.*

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

**Main centres.** Jakarta's is the [published prime location](https://github.com/Ahlfeldt/AABPL-toolkit) (F), the only one in its study area. Hyderabad is not on that list. Its two centres are the office districts that hold [about 91% of the city's office space](https://addressadvisors.com/market-insights/hyderabad-commercial-real-estate-market-dynamics-q1-2026) (S), placed where OpenStreetMap puts their names ([1](https://www.openstreetmap.org/node/2926946739), [2](https://www.openstreetmap.org/node/10724816503)) (F). They lie 14 and 16 km from Charminar. Minutes go to the nearest centre, as in [published centres](published_centres.md). For Hyderabad, every result is also shown with the historic centre.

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
