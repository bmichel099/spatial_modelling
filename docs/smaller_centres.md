# Smaller centres and height

**Task 5d of the height model, 24 December 2026.** Done on branch `claude/height-drivers`, merged into main on 26 December 2026. It changes neither the live model, v2.1.1, nor the map, nor the list of drivers.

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

## 5. The result

**Buildings are a little taller near a smaller centre, in every city. About a third of this comes from the centres themselves.** The list of drivers stays as it is.

| 2 km from a smaller centre instead of 4 | All cities | Cities that agree | Eight cities with recorded floors | Label | Without the centres themselves | Part that is left (in logs) |
|---|---|---|---|---|---|---|
| **Average floors** | **+5.3%** (3.1 to 7.5) | 21 of 21 | +5.5% (−0.3 to +11.7) | passes | +3.4% (0.9 to 5.8), 19 of 21 | 64% |
| Tall floors | +7.9% (5.6 to 10.3) | 21 of 21 | **+7.3%** (0.3 to 14.8) | passes | +4.9% (2.5 to 7.4), 18 of 21 | 63% |
| Coverage of usable land | +4.4% (0.9 to 8.1) | 17 of 21 | +3.2% (−1.1 to +7.6) | passes | +2.7% (−0.8 to +6.4), 14 of 21 | 63% |

The main figure of each outcome is in bold. All eight other choices point the same way; on average floors they lie between +3.9% and +5.7%.

**Read by the table in section 4,** all three outcomes pass but do not remain: 75% had to be left without the centres themselves, and 63 to 64% is. For that case we wrote "only the centres themselves are taller". For height this turns out to be too strong: in all cities together, what is left is still above zero, for average and for tall floors. The eight cities with recorded floors point the same way, but there the range includes zero (+3.7%, −2.6 to +10.4, on average floors; +4.8%, −2.5 to +12.5, on tall floors). For coverage, what is left is not clearly above zero in either.

**The seven drivers hardly move.** With smaller centres in the equation, on average floors:

| | Without | With |
|---|---|---|
| 20 minutes from a main centre instead of 30 | +13.3% | +14.2% |
| A rail station at 400 m that reaches 40 others, instead of none | +20.0% | +18.8% |
| A tram stop at 400 m, instead of none | +23.9% | +22.8% |

- No effect changes by more than a quarter, except five on the three outcomes that are below 1% with or without.
- Three labels change, each by one or two cities: a tram stop on average floors (13 to 14 of 17 cities) and on tall floors (13 to 15) would pass instead of being borderline, and a station on coverage (15 to 14 of 21) would fail. By our rule these three depend on smaller centres. Nothing follows from it, because the list is closed and a plan gets no credit for any of the three.

**Cities not seen.** On average floors, R² for places of about 70 ha rises from 0.26 to 0.28, and the typical error falls from 20.3% to 19.9%.

## 6. What it means

- **The list stays closed.** Leaving smaller centres out does little harm: the other effects are nearly the same without them.
- **For a masterplan:** no credit for a new smaller centre, nor for a shorter trip to one. The pattern does not tell what came first, the centre or the tall buildings.
- **A missing main centre** has to be added by the user of the masterplan tool, as decided for task 9. The list of `centres.py` can suggest Canary Wharf or Shinjuku, but not a new district like the one in Riyadh, and it would suggest 863 places in all.

## 7. Limits

- The centres come from Overture, which is more complete in some cities than in others. Each city is compared with itself only.
- The distance is a straight line, as in the live model, not minutes.
- We did not run made-up data for smaller centres (section 4).

**To repeat it:** from `pipeline/`, `python3 checks/smaller_centres.py where effects predict` (about two minutes).
