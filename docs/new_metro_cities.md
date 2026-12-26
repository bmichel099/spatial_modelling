# Cities with a new metro that could be added

**Task 7 of the height model, part 1, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. This is a list to choose from. **Nothing is fitted for these cities, and none of their heights is compared with their stations.** The user chooses which ones to add before any fit.

*Section 1 was written and committed before the measures in it were taken.*

**Since then:** Hyderabad and Jakarta were chosen, without Doha, and tested on the same day. The timing test is still not settled ([the result](two_new_cities.md#6-the-results-in-short)). The rest of this page is as it was before the choice.

**In short: we suggest Hyderabad and Jakarta, with Doha as an optional third.** They would raise the chance of finding a real station effect from 69% to 89% (91% with Doha), if all of today's extra floors near metro stations are a real effect. If only half of them are, no group of cities settles it ([section 3](#3-what-the-cities-add-to-the-test)). The reasons are in [section 4](#4-what-we-recommend).

**How the sources were read.** F = full text or data. S = search result only: the figure stands in the summary of the page, which could not be opened from here.

## 1. What is measured, and how

**Why these cities.** The [timing test](height_timing.md) asks whether stations make buildings taller, or were put where tall buildings stood already. It compares cities whose metro opened after their buildings with all others. There are only two such cities so far, Riyadh and Dhaka, so it could not decide.

**Which cities are on the list.** The first metro opened in 2017 or later, at least 13 stations are open, and the city is not one of the 24. The four named in the brief are on it (Hyderabad, Doha, Lahore, Jakarta), and eight more were found by search. One of them is in China (Xiamen), to see whether buildings there are mapped at all: [almost half of the new metros since 2010 are in China](https://cms.uitp.org/wp/wp-content/uploads/2025/05/20250506_Global-Metro-Figures_Statistics-Brief_WEB-1.pdf) (S).

Study areas, streets, stations and buildings come from the same steps and sources as for the 24 cities. A station is part of the new metro if the map has a metro stop within 250 m of it. All others are older railways.

| Measure | How |
|---|---|
| **Stations and opening dates** | As published (S), next to the number we find on the map in our study area |
| **Recorded floors** | Share of the ground area of buildings with a recorded number of floors or a recorded height. Heights estimated by Microsoft do not count. The same measure is given for the present cities |
| **Buildings mapped** | Ground area of all mapped buildings ÷ the built-up surface that satellites see in 2020 (GHSL). A low figure means that buildings are missing from the map |
| **Older than the metro** | Share of today's built-up land that was already built over when the first section opened, within 800 m of the new stations and in the whole study area. Two sources: GHSL (every five years to 2025, a straight line in between), and Google's yearly building layer (2016 to 2023) where it exists |
| **Published business centre** | Whether the city is on the [list of prime locations](https://github.com/Ahlfeldt/AABPL-toolkit) that gives our main centres (F) |
| **Height data** | Whether Google's 4 m building heights exist there. Without them, floors rest on coarser satellite data |

**A limit to know first.** GHSL has [images up to 2018 only; later years are extrapolated](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_S) (S). Neither source sees a building that replaced another one on the same land. So both make a city look older than its buildings are.

### The chance of finding a real station effect

**Step 1: how well could the effect be measured there?** This depends on the layout of the stations: how much hexagons differ in closeness to a metro station from their own neighbours, once older railways are taken out. For the present cities we know both this layout and the error of the measured effect. A line through them (both in logs) gives the error to expect in a new city. We say how closely the line fits.

**Step 2: how often would the test then find the gap?** We draw 100,000 made-up results:

- Elsewhere, metro stations go with the extra floors seen today. In the cities with a new metro, they go with less, because the real effect has had no time to appear there.
- Every city scatters around this by its own error and by the real spread between cities.
- The test is the one used so far: every city counts once, one-sided, 5%.

**Two cases,** because nobody knows how much of today's extra floors is a real effect: all of it, or half of it.

We use metro stations apart from older railways, since only the metro is new. The brief's starting point of about 50% took all rail stations together. We give today's figure for both.

### Which cities we would recommend

A city is recommended if all of this holds:

1. **Its buildings are mapped:** the share mapped is at least that of the lowest present city.
2. **Its buildings are older than the metro:** at least 90% of the land built over near the new stations was built over when the first section opened. Where both sources exist, the lower one counts.
3. **It helps:** on its own it raises the chance by at least 5 points, if all of the extra floors are a real effect.
4. **No more than two cities from one country,** so that the habits of one country do not decide the result.

Of these, we recommend the smallest group that brings the chance to 80%. If none does, we say so.

**Already seen when this was written:** how many stations and buildings each download contained and who drew the buildings; and the chances worked out in [height_timing.md](height_timing.md) and in trials with the errors of four present cities. No measure of the table above had been taken for any candidate.

*Sections 2 to 7 were added after the measures, on the same day.*

## 2. The list

Twelve cities, the best first. **Bold: named in the brief.**

| City | New metro stations: published / on our map | Older railway stations on our map | Opened, first – latest | Recorded floors | Older than the metro | Published business centre | Chance with this city |
|---|---|---|---|---|---|---|---|
| **Hyderabad** | 57 / 57 | 46 | Nov 2017 – Feb 2020 | 1% | 99% | no | 82% |
| Pune | 47 / 50 | 12 | Mar 2022 – Nov 2026 | 2% | 98% | no | 81% |
| Xiamen | 73 / 67 | 5 | Dec 2017 – June 2021 | 1% | 98% | no | 81% |
| **Jakarta** | 42 / 46 | 64 | Mar 2019 – Sept 2026 | 5% | 97% | yes | 81% |
| Ahmedabad | 54 / 36 | 20 | Mar 2019 – Jan 2026 | 9% | 99% | no | 80% |
| Nagpur | 38 / 38 | 6 | Mar 2019 – Dec 2024 | 1% | 99% | no | 80% |
| **Doha** | 37 / 38 | 0 | May – Dec 2019 | 7% | 99% | no | 79% |
| Hanoi | 20 / 29 | 23 | Nov 2021 – Aug 2024 | 4% | 100% | no | 78% |
| **Lahore** | 26 / 26 | 14 | Oct 2020 | 4% | 100% | no | 78% |
| Quito | 15 / 17 | 2 | Dec 2023 | 11% | 100% | no | 77% |
| Taichung | 18 / 18 | 12 | Apr 2021 | 9% | 100% | yes | 77% |
| Tel Aviv | 34 / 14 | 26 | Aug 2023 | 12% | 100% | no | 75% |

- **Recorded floors:** share of the ground area of buildings. In the present cities it runs from 1% (Riyadh) to 81% (New York).
- **Older than the metro:** share of the land built over near the new stations that was already built over when the first section opened. The lower of the two sources.
- **Chance:** of finding the gap, if all of the extra floors at a metro station are a real effect. **Today it is 69%.**

**How good the data would be:**

| City | Buildings mapped | Google heights | Older than the start of construction | Older than the metro, whole city: GHSL / Google | Expected standard error of the station effect |
|---|---|---|---|---|---|
| Hyderabad | 74% | yes | 97% | 97% / 89% | 8% |
| Pune | 74% | yes | 98% | 99% / 96% | 10% |
| Xiamen | 63% | no | 95% | 96% / – | 10% |
| Jakarta | 90% | yes | 99% | 99% / 94% | 11% |
| Ahmedabad | 61% | yes | 99% | 99% / 96% | 12% |
| Nagpur | 62% | yes | 99% | 98% / 97% | 13% |
| Doha | 61% | no | 93% | 98% / – | 15% |
| Hanoi | 74% | yes | 93% | 98% / 97% | 16% |
| Lahore | 66% | yes | 99% | 99% / 95% | 18% |
| Quito | 75% | yes | 99% | 100% / 100% | 19% |
| Taichung | 60% | no | 89% | 99% / – | 20% |
| Tel Aviv | 73% | no | 98% | 100% / – | 22% |

- **Buildings mapped:** all are above the lowest present cities, Seoul (45%) and Cairo (53%).
- **Older than the start of construction** was not planned in section 1. It is the same measure as "older than the metro", near the new stations and from GHSL, but for the year in which construction began. It matters because developers can build before a metro opens.
- **Standard error:** in the present cities it runs from 2% (London) to 35% (Houston).

## 3. What the cities add to the test

**Today.** With Riyadh and Dhaka alone, the test would find the gap in 69 of 100 cases if all of the extra floors at a metro station are a real effect, and in 28 of 100 if half of them are.

**Why more than the 50% in the brief?** Metro stations alone go with more extra floors than all rail stations together (+27% against +22% in the cities with older metros). And we now use the errors of Riyadh and Dhaka themselves instead of an average that Houston and Dubai push up. For all rail stations together, the same calculation gives 59%.

**With more cities:**

| Cities added | All of it is real | Half of it is real |
|---|---|---|
| None | 69% | 28% |
| Hyderabad | 82% | 36% |
| Hyderabad and Pune | 89% | 43% |
| **Hyderabad and Jakarta** | **89%** | **43%** |
| Hyderabad and Doha | 87% | 42% |
| Hyderabad and Lahore | 86% | 42% |
| Hyderabad, Jakarta and Doha | 91% | 48% |
| Hyderabad, Pune, Jakarta and Doha | 94% | 52% |
| The best six (these four, Xiamen and Hanoi) | 96% | 58% |

**If only half of the extra floors are a real effect, no group gives a clear answer.** Even six cities would find it in little more than half of the cases.

**What the test says so far.** For metro stations alone it already points to a real effect: +3% in Riyadh and Dhaka against +27% elsewhere ([section 6 of the timing test](height_timing.md#6-results)). But the rule asked every version of the test to agree, and they did not. New cities would confirm this or overturn it.

## 4. What we recommend

**All twelve cities pass the four conditions of section 1,** as long as no more than two of the four Indian cities are taken.

**By the rule written beforehand, Hyderabad alone is enough:** it brings the chance to 82%. The brief asks for at least two cities, so a second one is needed.

**We suggest Hyderabad and Jakarta.** The second city hardly matters for the chance: it is 88 or 89% with Pune, Xiamen, Jakarta, Ahmedabad or Nagpur. So we looked at what the chance does not show. This goes beyond the rule:

- Jakarta is in another country, so the answer would not rest on India alone.
- Its buildings are the most completely mapped (90%).
- It has a published business centre. Ten of the twelve have none, and we would have to place it by hand, as in six of the present cities.

**Doha is the natural third** (91% with it). It has no older railway to confuse the picture, and it is a Gulf city like Dubai and Riyadh. Its buildings are less completely mapped (61%), and Google has no heights there.

## 5. What to know before choosing

- **Hardly any floors are recorded in any of them** (1 to 12%). Heights would nearly all be estimates, and estimates shrink differences. The extra floors near stations would then look smaller in the new cities, just as they would if the effect is real. So the timing test has a second condition: the new cities are also compared with others that have few recorded floors. It hardly changes the chances above.
- **Hyderabad's first section opened nine years ago.** If the effect is real, some of it may have appeared already, which would make the gap smaller. Pune is the cleanest here: its lines opened between 2022 and 2026.
- **Jakarta's 46 stations are of different kinds.** 13 belong to the metro (the number in the brief), 29 to two light rail systems, and 4 to the people mover of the airport. Five of them opened only in September 2026. It also has the most older railway stations (64).
- **Doha's building boom ran alongside its metro.** Of the built-over land near the stations today, 7% was added after construction began. Four of the 38 stations on the map are not on the metro but on the tram in Lusail.
- **Some stations on our map are wrong.** In Hanoi, 9 of 29 stand on the old railway and are not metro stations, so its chance is flattered. In Pune, the map has 3 more than are open.
- **Some stations lie outside our study area:** 18 of Ahmedabad's 54, in Gandhinagar, and some of Xiamen's. In Tel Aviv, only stops off the street count as metro. The others count as tram stops.
- **"Older than the metro" is about land, not buildings.** A tower that replaced a low building does not show.

**Before any fit:** the rules for the repeated test have to be written and committed first, as for the first one.

## 6. Sources for stations and dates

All read as search results (S).

| City | Stations and opening | Start of construction |
|---|---|---|
| Hyderabad | [57 stations](https://en.wikipedia.org/wiki/List_of_Hyderabad_Metro_stations), 29 November 2017 to 7 February 2020 | [April 2012](https://themetrorailguy.com/?p=4810) |
| Pune | [6 March 2022](https://www.railwaygazette.com/projects-and-planning/first-sections-of-pune-metro-inaugurated/61104.article); [30 stations on two lines](https://housing.com/news/all-you-need-to-know-about-the-pune-metro-key-facts); [Line 3 in November 2026 with 17 of its 23 stations](https://www.railjournal.com/regions/asia/pune-metro-line-3-opens-for-passenger-services/) | [May 2017](https://themetrorailguy.com/pune-metro-phase-1-project-information-route-map-fares-tenders-updates/) |
| Xiamen | [31 December 2017](https://www.railwaygazette.com/metro/xiamen-metro-opens/45725.article); [73 to 77 stations, depending on the source](https://en.wikipedia.org/wiki/Xiamen_Metro) | [April 2014](https://en.wikipedia.org/wiki/Line_1_(Xiamen_Metro)) |
| Jakarta | [Metro, 13 stations, 24 March 2019](https://setkab.go.id/en/president-jokowi-inaugurates-indonesias-first-mrt/); [light rail to the suburbs, 18 stations, August 2023](https://pwc.com/id/en/media-centre/infrastructure-news/august-2023/inaugurated-today-lrt-serves-the-public-right-away.html); [city light rail, 11 stations since 16 September 2026](https://rri.co.id/en/archipelago/2736307/jakarta-lrt-extends-route-to-manggarai-hub) | [October 2013](https://www.thejakartapost.com/news/2013/10/10/jokowi-leads-mrt-ground-breaking-ceremony) |
| Ahmedabad | [4 March 2019 and later sections](https://en.wikipedia.org/wiki/List_of_Ahmedabad_Metro_stations); [last section on 11 January 2026, 54 stations](https://deshgujarat.com/2026/01/11/pm-modi-inaugurates-sachivalaya-mahatma-mandir-route-of-ahmedabad-gandhinagar-metro/) | [March 2015](https://deshgujarat.com/2015/03/14/ground-breaking-ceremony-of-metro-rail-project-in-ahmedabadlive-video) |
| Nagpur | [8 March 2019](https://railwaygazette.com/projects-and-planning/first-metro-line-in-nagpur-inaugurated/48180.article); [last station in December 2024](https://www.nagpurtoday.in/services-of-nagpur-metro-start-at-indora-square-station/) | May 2015 |
| Doha | [Red Line 8 May 2019](https://www.aljazeera.com/news/2019/05/08/qatar-rolls-out-first-ever-landmark-metro-for-public/); [all three lines by 10 December 2019](https://thepeninsulaqatar.com/article/10/12/2019/All-Doha-Metro-lines-open-for-public); [37 stations](https://www.railwaygazette.com/metro/first-phase-of-doha-metro-completed/55328.article) | [2013](https://www.railwaygazette.com/qatar-breaks-ground-on-doha-metro/37404.article) |
| Hanoi | [Line 2A, 12 stations, 6 November 2021](https://www.railwaygazette.com/urban/2021/11/08/first-metro-line-opened-in-hanoi/); [Line 3, 8 stations, 8 August 2024](https://e.vnexpress.net/news/news/traffic/vietnam-s-second-metro-line-to-start-running-thursday-4778523.html) | September 2010 |
| Lahore | [26 stations, 25 October 2020](https://www.railwaygazette.com/metro/lahore-joins-the-metro-club/57648.article) | October 2015 (same source) |
| Quito | [15 stations, 1 December 2023](https://www.railwaygazette.com/metro/high-altitude-underground-metro-fully-opens/65459.article) | [January 2016](https://www.wikiwand.com/en/articles/Quito_Metro) |
| Taichung | [18 stations, 25 April 2021](https://www.urbanrail.net/as/tw/taichung/taichung.htm) | October 2009 (same source) |
| Tel Aviv | [34 stations, 10 of them underground, 18 August 2023](https://www.railwaygazette.com/urban-rail/tel-aviv-light-rail-red-line-opens/64766.article) | 2011 |

**Found but not measured:** [Kochi](https://www.thenewsminute.com/kerala/kochi-metro-services-now-extend-from-aluva-to-tripunithura) (25 stations) and [Lucknow](https://www.railwaygazette.com/45119.article) (21), both smaller than the four Indian cities above. Thessaloniki and Ho Chi Minh City were set aside earlier because they have only 13 and 14 stations.

## 7. Checks

- **Buildings.** They come from a faster route than usual. In Prague and Riyadh it gives exactly the same buildings as the usual one (145,124 and 546,270) and the same share of recorded floors.
- **Layout of the stations.** Treated as candidates, Riyadh and Prague get the same layout as in the model, within about 1%.
- **Expected error.** In 20 present city sets, the layout explains 75% of the differences in error (in logs). The error falls with the layout as theory says it should (power −0.51, theory −0.5). The real error can easily be one and a half times higher or lower, and the chances take this into account.
- **Chances.** Separate code gives the same figures within 1 point. Counting pairs of cities, as in the first timing test, instead of the t-test gives up to 2 points less.
- **False alarms.** If nothing is real, the test still sees a gap in 5 to 7% of the cases.

**How to repeat it:** from `pipeline/`, `python3 checks/metro_candidates.py get hyd` (and the other codes), then `measure` and `chance`. The results are in `data/out/metro_candidates*.csv`.
