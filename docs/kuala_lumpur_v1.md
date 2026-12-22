# Kuala Lumpur – first test outside the Netherlands

**21 December 2026.** Kuala Lumpur added to the v0.6 pipeline with worldwide data only. Code: the city-set switch in `pipeline/config.py` (`CITYSET=kl`), `pipeline/archive/s06b_truth_satellite.py` (satellite ground truth) and the shared steps (`s01`, `s03`–`s05`, `s07`, `s09`, `s11`, `s12`).

## 1. Data

| Item | Kuala Lumpur |
|---|---|
| Study area | GHSL urban centre around Dataran Merdeka: 1,336 km² (Klang Valley core); 76,405 res-10 / 11,000+ res-9 hexagons; 9,165 built res-9 sites |
| "Actual" density | [Google Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal/) 2023: building presence and height read at 4 m from 24 tiles; floor area at 3 m per storey. Heights above 100 m are cut off, and presence is an uncalibrated confidence. No land use |
| Cross-check | Median FSI 0.64 (Google) vs 1.06 (GHSL), rank correlation 0.62 at hexagon level. The GHSL/Google ratio (1.6×) matches GHSL's overestimate against official data in the Dutch cities (1.58×), which suggests Google's level is close to official scale |
| Streets and stops | Overture Maps: 284,103 street segments; 47 train, 770 metro (MRT, LRT, monorail), no tram, 8,920 bus stop points |
| Car access | GHSL jobs proxy and residents in 1,231 zones across the Klang Valley; median car time to centre 21 min (Dutch cities: 15 min) |

**Transport types made consistent.** Kuala Lumpur's LRT and monorail were first counted as tram and rail. The rule now follows the methodology's types for every city:
- metro = subway, grade-separated light rail and monorail;
- tram = street-level tram only;
- freight stations dropped.

This moved 172 Dutch light-rail stops (RandstadRail, Utrecht) from tram to metro, so the Dutch network measures were recomputed.

## 2. Two changes to the model (v0.6.1)

| Change | Why | Effect |
|---|---|---|
| Car access and distance to centre measured **relative to each city** (log access minus the city median; car time ÷ city median; distance ÷ city radius) | With absolute values, *every* Kuala Lumpur site had at least one driver outside the Dutch range, mostly "residents reachable by car" (94% of sites), because the Klang Valley is far larger. The joint model used it to tell the countries apart | Sites outside the Dutch range fall from 100% to 36%; Dutch accuracy changes by at most ±0.02 |
| **Station distances capped at 5 km** ("no station of this type nearby") | Without a cap, a city without trams was identified by its distance to trams in other cities | "Distance to tram stop" no longer dominates Kuala Lumpur |
| City level for satellite-data cities from their **own satellite data** (the same data used as "actual") | Keeps actual and expected on one scale | – |

## 3. Results (H3 resolution 9, R² of log FSI)

| City | Seen city (2 km blocks held out, one model for all cities) | Unseen city (trained on Dutch cities only) | Typical–achievable band |
|---|---|---|---|
| Amsterdam | 0.36 | 0.31 | 51% |
| The Hague | 0.31 | 0.26 | 58% |
| Rotterdam | 0.31 | 0.30 | 56% |
| Utrecht | 0.31 | 0.30 | 58% |
| **Kuala Lumpur** | **0.21** | **0.03** | 45% |

- **A model learned in Dutch cities does not transfer to Kuala Lumpur** (R² 0.03 with the v0.6.1 drivers; 0.01 with absolute drivers). The relationships themselves differ, not only the ranges.
- **With its own satellite data, location explains about a fifth of Kuala Lumpur's site-to-site variation**, against about a third in the Dutch cities. This fits the monocentric test (Kuala Lumpur R² 0.10 for distance alone on satellite data) and the literature on polycentric, developer-led growth ([Liotta et al. 2022](https://arxiv.org/abs/2111.02112)).
- **Strongest drivers in Kuala Lumpur:** stops within 800 m (14%), residents reachable by car (12%), distance to a park (9%), local street integration (8%). In the Dutch cities: stops within 800 m, distance to a tram stop, local street integration.
- **Data caveats:** satellite "actual" density cuts towers at 100 m and has no land use; part of the unexplained variation is measurement error.

## 4. What this means for the tool

1. The tool must be **trained with data from each region** it is used in. A Dutch-trained model gives meaningless expected values in Kuala Lumpur. For Dubai and Riyadh this means satellite ground truth for those cities, or comparable ones, must be in training.
2. In Kuala Lumpur the expected values are weaker guides. Comparables (the precedent finder) and the applicability flag matter more there.
3. Next candidates to improve Kuala Lumpur:
   - drivers that capture developer-led, highway-oriented growth (motorway interchange access, large-site/plot structure);
   - better tower heights than the 100 m cap.
