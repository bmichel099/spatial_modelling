# Tall buildings: a second measure of height

**Task 3 of the height model, 23 December 2026.** Measured on branch `claude/height-drivers`. The live model, v2.1.1, and the map do not use it.

## The measure

An average hides towers. A 70 ha site with one 40-floor tower among houses can have an average of 3 floors. So every place now has two heights:

| | What it says |
|---|---|
| **Average floors** | floor area ÷ ground covered by buildings |
| **Tall floors** (`floors_top10`) | the floors that the tallest tenth of the floor area reaches |

To get tall floors, the buildings of a place are sorted by floors, highest first. The value is the number of floors of the building at which the running total reaches a tenth of the floor area. It is computed from the buildings each time, for hexagons of about 10 ha and for sites of about 70 ha, because it cannot be averaged from smaller hexagons.

## A remedy for estimated towers: how the result will be read

**Written before running it.** Where floors are not recorded, they are estimated, and an estimate is an average of what is likely. Estimates therefore vary less than real buildings, and a measure of the tallest buildings comes out too low. The literature on poverty maps has the same problem, and solves it by giving every estimate an error drawn from the known ones, many times over, and averaging the result.

The test uses buildings whose floors are recorded, but hides them. Errors are drawn from other cities only, so that the remedy works the same way in every city. It works if:

1. the level of tall floors (ours ÷ recorded, over all places) comes closer to one in at least three quarters of the cities, for both sizes;
2. the typical error over all places, as an average of the cities, does not rise by more than one point for either size;
3. where floors really are missing, the surveys agree: ours ÷ survey comes closer to one in the places of the Dutch cities and São Paulo whose tallest tenth is mostly estimated.

If one of the three fails, the remedy is not proposed. If it works, it is a proposal, and nothing changes before it is agreed.

Places with towers are shown too, but are no test: they are picked by their true value, so even a right measure comes out too low there.
