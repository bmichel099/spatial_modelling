# One rule for the main centre of every city

**Task 5b of the height model, 24 December 2026.** On branch `claude/height-drivers`. It changes neither the live model, v2.1.1, nor the map.

*Sections 1 to 5 were written and committed before the rule was applied to any city, and before any fit.*

**How the sources were read.** F = full text or data. A = abstract only.

## 1. Why, and what we have already seen

Minutes to the main centre is one of the seven drivers of the [height model](height_model.md). Most of our main centres are historic squares. In eight of the 18 cities that can be compared, they lie more than 2 km from the largest business centre published by [Ahlfeldt, Albers and Behrens](https://sites.google.com/view/ahlfeldt/toolkits-and-webtools/prime-locations) (F).

Before writing this page we had seen:
- the distances between the present centres and the published prime locations ([height_model.md, section 9](height_model.md));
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
