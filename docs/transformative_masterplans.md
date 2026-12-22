# Can the tool predict a place that breaks away from its surroundings?

**22 December 2026 – tests and proposal. The proposal of two predictions has since been replaced by a simpler one: [one ceiling per site](ceiling_and_centres.md). The tests stand.** The question: masterplans create new centres through infrastructure and amenities. If the model leans on the density around the site, will it predict less than the masterplan could achieve?

**How the sources were read.** Four papers were read from the PDFs supplied (marked P). The others were read as abstracts (A). Points marked *(our reading)* are ours.

## Short answer

1. **The worry is right about the density next door.** Adding it would lower the average error, but it would under-predict exactly the places a masterplan aims for. It stays out.
2. **It is only partly right about the wider surroundings.** Once the model is told a place has the amenities and stations of a centre, it predicts it fairly, even in low-density surroundings. Dropping the surroundings makes such places come out 16% too high.
3. **What holds a masterplan's prediction down is something else: the limits we put on each lever.** They suit one change at a time. They were never meant for a whole new centre.
4. **Proposal:** two predictions for a site, each compared with the brief – *as the place works today*, and *working as a centre*. The distance between them is what the masterplan has to earn.

## 1. Why it is an economics question first

The model learns from cities as they stand. A prediction from the surroundings answers "what would be built here if this place carried on as it is?" A masterplan asks "what would be built here if it became something else?"

- **One place can settle at more than one level.** Each builder's return depends on what the others build, so an area can stay empty despite sound fundamentals, until someone coordinates. That is the argument of [Rethinking Detroit](https://scispace.com/papers/rethinking-detroit-39szamxlvvpd) (A), which finds that guarantees to develop give better outcomes. A masterplanner plays that coordinating role *(our reading)*.
- **Levers work together.** Studies of one station measure one change with everything else as it was. A masterplan changes access, streets, amenities and permitted density at once.
- **But density does not follow from a plan alone.** In Chinese prefecture-level cities, areas around new high-speed stations [did not become the new centre of activity](https://scispace.com/papers/high-speed-rail-and-distribution-of-economic-activities-3gzvnq0yw0) (A).

The closest published model has the same problem. [Karmarkar et al. 2024](https://www.nature.com/articles/s42949-024-00171-y) (P) predict heights around new stations in India. Their strongest factor by far is the height of the neighbours: high-rise next to high-rise scores 8.6, being near a station about 1.4. They conclude that a station alone does not bring high-rise. The model was trained on a single new town.

## 2. Tests on our own data

70 ha sites in eighteen cities, treated as empty, in areas the model never saw. 1.00 means the predicted GFA equals the real one on average.

**Sites picked by their conditions**

| Sites | Number | Real density against surroundings | Surroundings only | Model | Model + next door | No surrounding density |
|---|---|---|---|---|---|---|
| All | 16,842 | 0.99 | 1.05 | 1.03 | 1.02 | 1.06 |
| Many amenities (top fifth) | 3,376 | 1.20 | 0.85 | 1.03 | 0.97 | 1.09 |
| Same, with a station within 800 m | 1,813 | 1.24 | 0.81 | 1.02 | 0.97 | 1.08 |
| **Same, in low-density surroundings** | 654 | 1.28 | **0.79** | **0.99** | **0.94** | **1.16** |

The last row is the closest to a new centre. Copying the surroundings misses a fifth of its GFA. The model gets it right. Adding next door takes 5 points off.

**Neighbourhoods built since 2000** (less than about a third of today's built surface existed in 2000, [GHSL](https://human-settlement.emergency.copernicus.eu/))

| Sites | Number | Real density against surroundings (lowest tenth, middle, highest tenth) | Surroundings only | Model | Model + next door |
|---|---|---|---|---|---|
| Mostly built before 1990 | 10,940 | 0.72 / 1.00 / 1.45 | 1.03 | 1.03 | 1.02 |
| Mostly built since 2000 | 585 | 0.64 / 0.99 / 1.49 | 1.06 | 1.01 | 1.01 |
| of which centres | 34 | 0.93 / 1.18 / 2.16 | 0.81 | 1.06 | 0.93 |

- **The typical new neighbourhood matches its surroundings.** About one in ten is 1.5 times as dense or more, the same as among older ones.
- **New neighbourhoods follow their surroundings less tightly.** The surroundings explain 45% of their differences in density, against 65% for older places. So there is more room to break away, in both directions.
- **Becoming a centre is not the norm.** 6% of the new neighbourhoods are centres, against 10% of the older ones.
- **What sets the dense ones apart** (1.5 times or more): twice as often within 800 m of a station (18% against 9%), three times as often a centre (16% against 5%), more jobs within reach and more amenities. They are not closer to the city centre.

**Overall accuracy, 70 ha**

| | Typical error | R² |
|---|---|---|
| Surroundings only | 20.1% | 0.58 |
| **Model** | **16.9%** | **0.70** |
| Model + next door | 15.6% | 0.73 |
| No surrounding density | 21.5% | 0.56 |

**Do not read the model by how it does on the densest places.** For sites that turned out twice as dense as their surroundings, the model predicts 52% of the real GFA, and every version falls short. Picking places by their result does that to any honest prediction. The fair test picks them by their conditions, as above.

## 3. What a site gets if it works as a centre

Every hexagon without a train or metro within 1 km and not a centre today (79,543), given the typical conditions of its own city's centres:

| Change | Model | With today's limits |
|---|---|---|
| Metro station at 400 m | +3% | +3% |
| Streets of a centre | +3% | +3% |
| Main roads of a centre | −1% | −1% |
| Amenities of a centre (from 0.4 to 3 per hectare) | +42% | +5% |
| **All four** | **+51%** (middle half +28% to +77%) | **+11%** |

- Against its surroundings, the typical site goes from 0.98 to **1.46**. Real centres stand at 1.31 in the middle, and one in ten is above 2.04.
- **+51% is not the effect of adding shops.** Shops follow people as well as attract them. It is the GFA that goes with *being* a centre: people, jobs, shops and buildings together.
- **+11% is what the changes would add one by one,** if the place did not become a centre.

## 4. What the four papers add

| Paper | What it says | What it means here |
|---|---|---|
| [Grimaldi, Mitnik & Zimmermann 2024](https://publications.iadb.org/publications/english/document/Infrastructure-Imprint-Metro-Proximity-and-Property.pdf), São Paulo Line 5 (P) | +16,900 m² per hexagon (same hexagons as ours) where the metro came within 2 km. The published "+50%" is against areas without the metro. Against the 82,300 m² the areas had before, it is **about +21%** *(our calculation)*. Building picked up about four years after the announcement, before any station opened, and kept growing | A growing city can go beyond our +10% station limit. The share of commercial properties rose by 3 points; their share of floor area did not change |
| [Garcia-López, Hémet & Viladecans-Marsal](https://hdl.handle.net/2445/112566), Paris 1968–2010 (P, 2016 working paper) | The effects are **percentage points**: a station adds about 4–5 points to a suburb's chance of being in a job centre, a regional express station 10–14 | Confirms our reading and our limit of +10 points. Fast, regional stations matter most |
| [Baum-Snow & Han](https://conference.nber.org/conf_papers/f138769.pdf), United States (P, 2020 draft) | Building responds about twice as strongly at the edge as in the centre (floor area 4.8 against 2.3), mainly because land is available. The draft's average of 3.0 was cut to [0.5 in the published version](https://econpapers.repec.org/RePEc:ucp:jpolec:doi:10.1086/728110) (A) | Use the published 0.5, and only the pattern from the draft: land available and permission to build decide how much a lever yields |
| [Karmarkar, Jana & Velaga 2024](https://www.nature.com/articles/s42949-024-00171-y), India (P) | Neighbours dominate; a station needs good roads as well | A warning against relying on neighbours, not a method to copy |

## 5. Proposal

**For the city maps:** no change. The surroundings stay, next door stays out.

**For a site, two predictions, each against the brief:**

1. **As the place works today** – the surroundings, plus each planned change within its limit.
2. **Working as a centre** – the same site with the conditions of a centre, using the masterplan's own stations, streets, roads and amenities, without the one-by-one limits.

**Then the conditions for the brief.** The tool runs backwards: which amenities, station and streets would a place with this GFA normally have? And how likely is a centre here ([centre potential](model_review_v11.md))? A brief above about twice the density of the surroundings is beyond what nine in ten existing centres have reached.

**The gap between the two is earned by things the data cannot see:** permission to build, enough size and pace for shops and jobs to follow, and employers who commit. In [Bengaluru](https://scispace.com/papers/faster-taller-better-transit-improvements-and-land-use-46z251szsw) the gains from the metro are several times larger where density limits are relaxed (A).

**Later, if needed:** a small economic model of each city, in which people, jobs and floor space respond to each other, as in [Ahlfeldt et al. 2015](https://scispace.com/papers/the-economics-of-density-evidence-from-the-berlin-wall-3s5allgn9q) (A) and, for planned centres around Paris, [Loumeau 2024](https://scispace.com/papers/accommodating-the-rise-in-urbanisation-are-new-towns-a-good-36uqf1qu2l) (A). It would show how much a centre draws from the rest of the city. It needs data on jobs and rents that do not exist worldwide.

## 6. Limits of these tests

- **Survivors only.** We see the centres that worked. The second prediction says what a successful centre holds, not that it will succeed.
- **Amenities and stations are today's,** also for the new neighbourhoods. The test shows the model reads such places correctly, not that it would have foreseen them in 2000.
- **Three quarters of the new neighbourhoods are in Riyadh, Kuala Lumpur and Dubai,** where most floor counts are estimated. Only 34 of them are centres, so that row is indicative.
- **Dates come from satellites** at 100 m, which are less reliable in deserts and for thinly built areas.

Code: `pipeline/checks/transformation.py`. Results: `data/out/transformation.json`.
