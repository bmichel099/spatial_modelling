# Smaller centres and height

**Task 5d of the height model, 24 December 2026.** On branch `claude/height-drivers`. It changes neither the live model, v2.1.1, nor the map, nor the list of drivers.

*Sections 1 to 4 were written and committed before any fit.*

## 1. The question, and what we have already seen

Are buildings taller near a smaller centre, when the seven drivers of the [height model](height_model.md) are taken into account? This is a short check. **The list of drivers stays closed, whatever comes out.**

**Seen before writing this page**
- In the live model, a place 2 km from a secondary centre instead of 4 has [6% more floor area](methodology.md) (3 to 10), in 22 of 24 cities.
- In [task 1](height_drivers.md), smaller centres were added once, and only the effect of the station was read. On floor area it fell from +25.4% to +21.6%.
- Where the centres lie (sections 2 and 3). No heights were used for that.

**Not seen:** their effect on average floors, tall floors or coverage.

## 2. Does centres.py find the three places that the published list misses?

`centres.py` counts shops, other amenities and workplaces in Overture. It marks the areas of about 70 ha that stand out in their own city, by [two published tests](ceiling_and_centres.md).

| Place | Found? | Amenities / workplaces per hexagon | Rank among the areas of its city |
|---|---|---|---|
| Canary Wharf, London | **Yes**, a smaller centre of its own | 123 / 124 | 21 of 2,692 |
| Shinjuku, Tokyo | **Yes**, part of a smaller centre of seven areas | 455 / 55 | 9 of 2,397 |
| King Abdullah Financial District, Riyadh | **No.** It marks a shopping area next door instead (33 / 1) | 9 / 4 | 80 of 1,535 |

The district in Riyadh holds the building with the most recorded floors of the city (72), but Overture lists only 4 workplaces per hexagon there. So `centres.py` cannot be relied on to suggest a missing centre.

Of the 41 published centres in use, 34 stand in a centre of `centres.py`, and 37 stand in one or touch one.

## 3. What counts as a smaller centre

1. Centre areas that touch belong to one centre, as in `centres.py`.
2. A centre is a main one if a [main centre in use](published_centres.md) stands in it or touches it. All others are smaller centres. There are 863, from 4 in Utrecht to 91 in London, and 5.6% of all places lie in one.
3. The distance is the straight line from a place to the middle of the nearest area of a smaller centre. It enters like the minutes: as a logarithm, and in place only. The effect is shown for the same change as in the live model, 2 km instead of 4.

**Where the stored distance does not fit.** The live model treats only the centre nearest to the historic point as the main one. With the published centres, 13 business districts in eight cities (Dubai, Houston, Istanbul, Kuala Lumpur, Manila, Riyadh, Seoul and Sydney) would count twice: as a main centre and as a smaller one. So the distance is calculated again, only in `checks/smaller_centres.py`. The live model keeps its own.

## 4. The test, and how it will be read

- **The equation:** the seven drivers with the published centres, and this distance beside them. Average floors are the main outcome; tall floors and coverage are shown too. The rule, the labels and the eight other choices are [those of task 5c](published_centres.md#3-what-is-reported-and-how-it-will-be-read).
- **Without the centres themselves:** the fit is repeated without the places that lie in a smaller centre. The effect **remains** if at least three quarters of it are left (in logs) and its 95% range excludes zero.
- **The seven drivers:** we say that one depends on smaller centres if its effect changes by more than a quarter (in logs), or if its label changes.
- **Cities not seen:** how well the equation predicts with and without the distance. Reported, decides nothing.

| Result | What we will say |
|---|---|
| Passes, and remains without the centres themselves | Buildings near a smaller centre are taller, not only those in it |
| Borderline, and remains | The same, but not firm |
| Passes or is borderline, but does not remain | Only the centres themselves are taller |
| Fails | No clear pattern |

**Even a pass would be a description, not an effect,** for two reasons:
- Smaller centres are found by counting shops and offices, and tall places hold more of both. For the main centres, [made-up data](published_centres.md#9-is-closeness-flattered-yes-beyond-the-limits) showed that this makes closeness look too important. We do not repeat that test here, because no decision depends on it.
- The height model takes no input from shops, because they are not mapped evenly worldwide. This is why smaller centres left the list in the first place.

So a plan gets no credit for a new smaller centre, nor for a shorter trip to one.
