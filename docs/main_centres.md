# One rule for the main centre of every city

**Task 5b of the height model, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map.

*Sections 1 to 5 were written and committed before the rule was applied to any city, and before any fit.*

**How the sources were read.** F = full text or data. A = abstract only.

## 1. Why, and what we have already seen

Minutes to the main centre is one of the seven drivers of the [height model](height_model.md). Most of our main centres are historic squares. In eight of the 18 cities that can be compared, they lie more than 2 km from the largest business centre published by [Ahlfeldt, Albers and Behrens](https://sites.google.com/view/ahlfeldt/toolkits-and-webtools/prime-locations) (F).

Before writing this page we had seen:
- the distances between the present centres and the published prime locations ([height_model.md, section 10](height_model.md#10-the-main-centres));
- the effects of all seven drivers with the present centres;
- how many places of each category Rome has, without their location.

We had not counted business services around any point, and had not fitted anything with another centre.

## 2. The rule, the same in every city

1. **What is counted.** Business services in Overture places (release 2026-12-16.0): professional, financial, legal, technical, design, media and real estate services, and company offices. These are the workplace categories of `centres.py`, without hotels and government offices. As everywhere in this project, a place counts if it is open and its confidence is at least 0.5.
2. **Where.** Around the middle of every hexagon (H3 resolution 9, about 10 ha) of the study area, built or not, within 750 m in a straight line. Places up to 3 km outside the study area count too, so that a circle at the edge is complete.
3. **The business centre** is the hexagon with the highest count. If several tie, it is the one closest to the average position of those that tie.

**Never used:** height, floor area, building volume, or anything measured on buildings.

The radius of 750 m and the idea of counting services come from the [prime locations paper](https://sites.google.com/view/ahlfeldt/toolkits-and-webtools/prime-locations) (F), which counts accountants, consultancies, insurers, investment banks and law firms from Google Places within 750 m to estimate jobs.

**Two differences from that paper, noted before we look.** It gives every kind of firm a weight that stands for its number of jobs, and adds the head offices of large companies; we count every place once. And its list holds only services that are sold beyond the neighbourhood; ours also holds, for example, estate agents. So our count can favour areas with many small firms.

## 3. The test of the location, before any fit

- **Accepted** if the business centre lies within 2 km of the largest published prime location in **at least 14 of the 18** covered cities. The distance is measured to the middle of the prime location, as in task 5, where the present centres reach 10 of 18.
- **If it is not accepted,** the present centres stay, we report the result and stop. No variant is tried.
- **The other six cities** (The Hague, Prague, Rome, Nairobi, Cairo and Dhaka) have no published location. The place found there is listed for the user to judge. It does not count in the test.

*What the test can show.* Both sides count firms on a map, so agreement means that our rule finds the same place as a published method. It is no proof that either is right.

## 4. What changes, and what is reported

**Study areas stay as they are.** `s01_study_area.py` uses the present centre to choose the urban area, and in 11 cities to draw a circle around it. The business centre is a new field, and only the minutes to it are calculated: same roads, speeds and method as today. As a check, the minutes to the present centre are calculated again in the same run and must equal the stored ones. The live model and the map keep the present centres.

**Both versions are reported,** for all seven drivers and all three outcomes.
- *Main figure:* minutes to the business centre.
- *Other choice:* minutes to the present, mostly historic centre. It joins the list of [other choices](height_model.md#3-how-the-rest-is-measured-and-what-counts-as-good), so a driver passes or is borderline only if both versions point the same way.
- Which version fits better decides nothing. We report how well both predict, and that is all.

All other rules stay: the closed list of drivers, the three labels, the two extra conditions for tall floors, and no change to the credit of a new station (0 to +12% on average floors, nothing on coverage).

## 5. Is closeness to the business centre flattered?

Offices cluster where buildings are tall. So a centre found by counting offices may be chosen partly for its height, and closeness then looks more important than it is.

**5a. Without the middle.** The fit is repeated without the places within 2 km of the business centre (straight line). The surroundings of the remaining places are still measured on all places.
- The effect **remains** if at least three quarters of it are left (in logs) and its 95% range excludes zero. This is the wording we use for the [test with 1975](height_model.md#3-how-the-rest-is-measured-and-what-counts-as-good).
- If it does not, we say that closeness matters mainly next to the centre itself, and that we cannot tell for sites further out.

**5b. Made-up data.** The design is that of [height_model.md, section 4](height_model.md#4-the-test-on-made-up-data), for average floors, with these differences:
- Every round draws hidden causes and gives every place its height *before* the centre plays a role: hidden causes plus the effects of the other six drivers, which stay where they are.
- The centre is then placed in the **tallest area** of the city: the 70 ha area with the highest average before the centre, among those with at least five built hexagons.
- The minutes to this new centre are calculated on the real roads, as for the real centre.
- The true effect of 20 instead of 30 minutes is **zero** in one set of 300 rounds and **+10%** in another. Both use the same draws, and the effects differ between cities as much as in the fitted model.
- The equation is fitted as if nothing were known.

**The limits, set in the brief.** If the average error is above **2 points** with a true effect of zero, or above **2.5 points** with +10%, minutes to the business centre are reported as a **description and not as an effect**. That means:
- we say "places closer to the business centre are taller", never that being closer makes them taller;
- the driver stays in the equation, because the list is closed, and because a site has to be compared with places at a similar distance;
- a plan gets no credit for making a place closer to the centre.

**Beside it, without a say in the verdict:**
- the same rounds fitted without the places within 2 km of the made-up centre, to see whether test 5a would notice the problem;
- how tall the area of the real business centre is among the areas of its city. The made-up case is the most extreme there is, and this shows how far from it the real cities are.

---

*Everything below was written after the rule was applied.*

## 6. The result: not accepted

**The rule lands within 2 km of the largest prime location in 13 of the 18 cities. It needed 14.** So the present centres stay, and the work stopped here: no minutes were calculated again, nothing was fitted, and sections 4 and 5 were not carried out. The results of the [height model](height_model.md) stand as they are.

No other category, radius or weight was tried. A second calculation with separate code finds the same places and the same distances. (In São Paulo two hexagons 340 m apart are almost tied, and it picks the other one; the city passes with either.)

| City | Place found | Services within 750 m | From the present centre | To the largest prime location | Present centre to it |
|---|---|---|---|---|---|
| **Santiago** | [Barrio La Bolsa](https://www.openstreetmap.org/?mlat=-33.4417&mlon=-70.6496#map=15/-33.4417/-70.6496) | 946 | 0.4 km | **5.5 km** | 5.3 km |
| **Dubai** | [Business Bay](https://www.openstreetmap.org/?mlat=25.1839&mlon=55.2662#map=15/25.1839/55.2662) | 740 | 9.4 km | **3.8 km** | 5.6 km |
| **Amsterdam** | [Spui](https://www.openstreetmap.org/?mlat=52.3696&mlon=4.8877#map=15/52.3696/4.8877) | 2,008 | 0.5 km | **3.5 km** | 4.0 km |
| **London** | [Mayfair and Soho](https://www.openstreetmap.org/?mlat=51.5124&mlon=-0.1409#map=15/51.5124/-0.1409) | 7,405 | 1.1 km | **3.2 km** | 2.4 km |
| **Tokyo** | [Kanda](https://www.openstreetmap.org/?mlat=35.6951&mlon=139.7723#map=15/35.6951/139.7723) | 2,207 | 1.6 km | **2.7 km** | 1.3 km |
| Bangkok | [Si Lom](https://www.openstreetmap.org/?mlat=13.7268&mlon=100.5312#map=15/13.7268/100.5312) | 697 | 4.6 km | 1.8 km | 5.4 km |
| Istanbul | [Mecidiyeköy](https://www.openstreetmap.org/?mlat=41.0643&mlon=28.9952#map=15/41.0643/28.9952) | 1,182 | 5.6 km | 1.7 km | 7.3 km |
| São Paulo | [Old centre, by Largo da Memória](https://www.openstreetmap.org/?mlat=-23.5482&mlon=-46.6379#map=15/-23.5482/-46.6379) | 1,977 | 0.5 km | 1.3 km | 1.5 km |
| Kuala Lumpur | [City Centre (KLCC)](https://www.openstreetmap.org/?mlat=3.1545&mlon=101.7130#map=15/3.1545/101.7130) | 512 | 2.3 km | 0.7 km | 1.7 km |
| New York | [Midtown](https://www.openstreetmap.org/?mlat=40.7526&mlon=-73.9837#map=15/40.7526/-73.9837) | 15,701 | 0.5 km | 0.6 km | 1.0 km |
| Singapore | [Raffles Place](https://www.openstreetmap.org/?mlat=1.2826&mlon=103.8487#map=15/1.2826/103.8487) | 990 | 0.9 km | 0.6 km | 0.3 km |
| Utrecht | [Janskerkhof](https://www.openstreetmap.org/?mlat=52.0924&mlon=5.1243#map=15/52.0924/5.1243) | 873 | 0.3 km | 0.5 km | 0.7 km |
| Riyadh | [Olaya](https://www.openstreetmap.org/?mlat=24.7020&mlon=46.6800#map=15/24.7020/46.6800) | 158 | 8.5 km | 0.4 km | 8.2 km |
| Manila | [Makati](https://www.openstreetmap.org/?mlat=14.5561&mlon=121.0204#map=15/14.5561/121.0204) | 1,658 | 6.0 km | 0.3 km | 5.7 km |
| Houston | [Downtown](https://www.openstreetmap.org/?mlat=29.7599&mlon=-95.3637#map=15/29.7599/-95.3637) | 2,362 | 0.6 km | 0.3 km | 0.5 km |
| Sydney | [City, near Wynyard](https://www.openstreetmap.org/?mlat=-33.8681&mlon=151.2064#map=15/-33.8681/151.2064) | 4,947 | 0.6 km | 0.3 km | 0.3 km |
| Rotterdam | [Centrum, near Schouwburgplein](https://www.openstreetmap.org/?mlat=51.9197&mlon=4.4769#map=15/51.9197/4.4769) | 1,283 | 0.4 km | 0.3 km | 0.6 km |
| Seoul | [Euljiro 1-ga](https://www.openstreetmap.org/?mlat=37.5646&mlon=126.9814#map=15/37.5646/126.9814) | 395 | 0.4 km | 0.3 km | 0.2 km |

Names are the nearest districts in Overture divisions; the links open the exact place in OpenStreetMap. The five cities in bold fail.

## 7. The six cities without a published location

They are not part of the test. The places are listed to be judged by eye.

| City | Place found | Services within 750 m | From the present centre |
|---|---|---|---|
| Rome | [Piazza Giovine Italia, north of the Vatican](https://www.openstreetmap.org/?mlat=41.9122&mlon=12.4598#map=15/41.9122/12.4598) | 2,874 | **2.7 km** from Piazza Venezia |
| Cairo | [Downtown, by Talaat Harb Square](https://www.openstreetmap.org/?mlat=30.0505&mlon=31.2401#map=15/30.0505/31.2401) | 425 | 0.8 km from Tahrir Square |
| The Hague | [Willemspark](https://www.openstreetmap.org/?mlat=52.0854&mlon=4.3088#map=15/52.0854/4.3088) | 846 | 0.7 km from the Binnenhof |
| Dhaka | [Paltan](https://www.openstreetmap.org/?mlat=23.7312&mlon=90.4146#map=15/23.7312/90.4146) | 1,214 | 0.6 km from Zero Point |
| Prague | [Senovážné náměstí](https://www.openstreetmap.org/?mlat=50.0849&mlon=14.4274#map=15/50.0849/14.4274) | 931 | 0.5 km from Old Town Square |
| Nairobi | [City Square, business district](https://www.openstreetmap.org/?mlat=-1.2854&mlon=36.8219#map=15/-1.2854/36.8219) | 1,627 | 0.1 km from the present centre |

## 8. Why it fails, and what it does get right

**It finds a business centre, but not always the largest.**

- *Three failures sit on a smaller prime location.* In London, Santiago and Amsterdam the place found is within 0.5 km of the second largest. The published method gives each firm a weight for its jobs and adds head offices, and then the City (20% of the jobs of this kind, against 2% for the West End), El Golf (37% against 21% for the old centre) and Zuid (7% against 4%) come first. We count every firm once, which favours areas with many small firms. Section 2 named this risk before the count.
- *Two are in between.* In Dubai the rule leaves Al Fahidi for Business Bay, but that is still 3.8 km from the largest, around Emirates Towers. In Tokyo it finds Kanda, at the north-eastern edge of the only prime location, which is large (9 km²).
- *Four of the eight distant centres are put right:* Riyadh, Istanbul, Manila and Bangkok. London, Tokyo and, slightly, Santiago get further away.

**Three limits of the test itself**

- **The middle or the outline?** We wrote "to the middle of the prime location" before the count, in line with the 10 of 18 in the brief. Measured to the *outline*, it would be 15 of 18, and 11 for the present centres. Tokyo and London would then pass. This was seen after the result, so it changes nothing.
- **Eighteen cities are few.** 13 of 18 is 72%; the share in all such cities could be anywhere from 49% to 88% (95% range). So the test can tell a good rule from a bad one, but hardly 13 from 14.
- **Thin maps.** Riyadh has 158 services at its busiest point and Seoul 395, against 15,701 in New York. Both land in the right place here, but fewer places on the map make the result less certain.

## 9. What could come next

**Decided on 24 December 2026: neither of the two below.** Our own rule and the idea of testing it on 107 other cities are dropped. The height model uses the published prime locations in the 18 cities that have them, and the present centres in the other six. The result is in [published centres](published_centres.md). What follows is what we proposed at the time.

1. **Keep the present centres and go on to task 6.** Minutes then mean "to the present, mostly historic centre", with the list of [distant centres](height_model.md#10-the-main-centres) beside every result. In Dubai, Riyadh, Istanbul, Manila, Bangkok and Santiago closeness says little about access to today's largest business centre.
2. **Come back to it in task 7, with one better rule and cities nobody here has looked at.** The published data cover 125 cities, 107 of them not among ours. That allows an honest split: our 18 cities show what to improve (above all, that a firm should count by its likely number of jobs, as in the paper), and the 107 others are the test. The rule and the limit are fixed before the count, there is one attempt, and its result is final. It needs only places and the outline of the urban area, no building data.

We suggest the first now and the second in task 7. Task 6 corrects the height data, which does not depend on the centre, and the model can be fitted again in a minute if the centre changes later.

*Why not simply test the same rule on the 107 cities?* After 13 of 18, the chance that it reaches the same limit there (84 of 107) is only about one in four (beta-binomial, starting from no opinion about the rule).

What we would *not* do: change the weights, the radius or the yardstick now and test again on the same 18 cities. After seeing where the rule fails, a change that passes would prove nothing.

## 10. Where this differs from the brief

Nothing in the brief turned out to be wrong. One phrase can be read in two ways: "within 2 km of the largest published prime location" does not say whether to its middle or its outline (section 8).

## How to repeat it

From `pipeline/`: `python3 checks/business_centre.py` (a few seconds). It holds the rule and the test; no model reads its result. `config.py` is unchanged.

Prime locations: Ahlfeldt, G. M., Albers, T. N. H. and Behrens, K., "Prime Locations", American Economic Review: Insights; data under the MIT licence, commit `05c4b40`. Places and district names: Overture Maps, release 2026-12-16.0.
