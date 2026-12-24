# Cities with a new metro that could be added

**Task 7 of the height model, part 1, 24 December 2026.** On branch `claude/height-drivers`. This is a list to choose from. **Nothing is fitted for these cities, and none of their heights is compared with their stations.** The user chooses which ones to add before any fit.

*Section 1 was written and committed before the measures in it were taken.*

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
