# What drives building height, and what drives ground coverage?

**23 December 2026. A test on the data of v2.1.1. It changes neither the model nor the map.** It follows a review of the model that proposes to explain building height (average floors) instead of floor area, with one equation and without the density of the surroundings.

*Sections 1 and 2 were written and committed before the test was run. The results follow from section 3.*

## 1. The rule for keeping a driver

Floor area per hectare = average floors × ground coverage. In logs, the effect of a driver on floor area is therefore exactly its effect on floors plus its effect on coverage.

A driver stays in the height equation if all four hold for **average floors**:

1. its 95% range excludes zero;
2. at least three quarters of the cities that have it agree on the direction;
3. the direction is the same in the cities with mostly recorded floors;
4. the direction is the same under every other choice in the last table of the script: without the wider area, every city counting the same, mostly recorded floors only, a Poisson model, and jobs within 15 minutes instead of access to all jobs.

A driver that fails on floors but passes on **coverage** belongs in the coverage equation. A driver that fails on both leaves.

**Where the rule leaves room, this is how it is applied:**

- **Coverage** has to pass the same four conditions, measured on coverage. The script prints its last table for floors only, so the same table is made for coverage with the script's own functions (`checks/height_drivers_more.py`).
- **The range decides, not the P-value.** The range leaves out one city at a time (CV3, t with G − 1 degrees of freedom). If the wild bootstrap P-value is above 0.05 although the range excludes zero, the driver passes and is marked *borderline*.
- **Cities** are the 21 city sets. The four Dutch cities count as one, so three quarters means at least 16 of 21.
- **One city drives a result** if leaving it out reverses the direction or brings zero into the 95% range.
- **Expected directions.** Closer to the main centre, more jobs within reach, a station, a tram stop, water and a park: taller. More street junctions: more coverage; no expectation for height. A driver that passes the rule against its expected direction is reported as such, because the review also asks for a reason in urban economics.
- **Nothing is added, dropped or redefined after seeing the results.** Anything that looks worth changing is listed as a question.

## 2. What was checked before running

The tables of all 24 cities exist (21 files, the four Dutch cities share one), with 173,269 built hexagons and no missing value in any input. All files, columns and functions that the script needs exist under the names it uses.

Five points differ from how the review describes them, or limit what the test can show:

| Point | What the repository holds | What is done about it |
|---|---|---|
| "Nine cities with mostly recorded floors" | "Recorded" also counts recorded **heights** divided by metres per floor. In six of the nine (New York, Houston, London, Sydney, Amsterdam, Rome) heights supply more than counted floors. In **Sydney**, 34 of the 71 points are heights that Microsoft estimated from imagery, so only 37% is really recorded | The script runs as written, with nine cities. The result without Sydney is shown next to it |
| Height and coverage are measured separately | Where floors are not recorded, the floor model estimates them from, among others, the ground coverage and the size of the buildings within 50 to 500 m. In the other 12 city sets, "floors" therefore partly repeats coverage | Condition 3 of the rule matters more than the review suggests |
| The last table of the script | Covers floors only | Repeated for coverage |
| Reporting standard: weight of each city, effect without each city | The script prints only the lowest and highest effect without one city | Printed city by city |
| R² in unseen cities | The script measures hexagons of about 10 ha. The review quotes sites of about 70 ha | Both are given |

Water means water bodies above 10 ha (rivers, lakes, harbours, sea; no canals) and parks are those above 5 ha. Both distances are straight lines to the nearest edge.
