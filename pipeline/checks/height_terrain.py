"""Do slope, scarce land and airports matter for height? The rules were written first: docs/terrain_airports.md, sections 1 to 3.

Measured by ../terrain_airports.py. Drivers, equation, ranges and the four conditions are those of height_final.py, unchanged.

measure   what was measured in every city, and how far it overlaps with the drivers already in the list
survey    New York and Houston: the slopes against the bare-earth survey of the USGS, by height of the buildings
slope     the rule: slope on average floors, then tall floors (two more conditions), then coverage; the checks that go with it
lost      the same for land lost within 2 km
cities    slope: the weight and the own effect of every city, and the effect without it
airports  the eight cities: how many recorded buildings within 4 km of a runway are taller than the limit allows?
papers    how much land is built at all, by slope, and how much of the differences lies within cities: to set beside two papers
flagged_floors, flagged_coverage     the final list of drivers with and without the places within 4 km of a runway

Run from pipeline/, after terrain_airports.py for every city:  python3 checks/height_terrain.py <part>       (about a minute each)
Output: data/out/terrain_<part>.csv
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from config import DATA, OUT, SETS
from s10_floor_model import NAMES

EIGHT = ["nl", "ldn", "nyc", "prg", "rom", "sel", "sgp", "hou"]                                       # mostly recorded floors
SLOPE, BARE, OPEN, LOST = "slope", "slope, second model", "slope, opened", "land lost"
pd.set_option("display.width", 220)


def terrain():
    return pd.concat([pd.read_parquet(DATA / f"out_{s}" / "terrain_r9.parquet") for s in SETS]).drop_duplicates("r9").set_index("r9")


def measure():
    import height_final as hf
    from base import b, city
    t = terrain().reindex(b.r9).reset_index(drop=True)
    sets = pd.Series(hf.sets)
    print("built hexagons without a value:", int(t.drop(columns=["limit_m", "limit_any_m"]).isna().any(axis=1).sum()), "of", len(t))
    g = t.groupby(sets.to_numpy())
    share = lambda k, v: (t[k] > v).groupby(sets.to_numpy()).mean() * 100
    same = pd.Series({k: np.corrcoef(np.log1p(v.slope), np.log1p(v.slope_bare))[0, 1] for k, v in g})
    out = pd.DataFrame({"slope, median %": g.slope.median(), "above 5%": share("slope", 5), "above 15%": share("slope", 15), "agreement of the two slope models (r)": same,
                        "land lost, average": 100 * g.lost_2km.mean(), "of it steep": 100 * g.steep_2km.mean(), "land lost, highest tenth": 100 * g.lost_2km.quantile(.9),
                        "within 4 km of a runway": 100 * g.limit_m.apply(lambda v: v.notna().mean()), "of any length": 100 * g.limit_any_m.apply(lambda v: v.notna().mean())})
    print(out.rename(index=NAMES).round(2).to_string())
    out.rename(index=NAMES).to_csv(OUT / "terrain_measure.csv")
    new = pd.DataFrame({SLOPE: np.log1p(t.slope), LOST: t.lost_2km})
    old = hf.hm.hd.own[hf.FINAL]
    r = pd.DataFrame({k: {d: np.mean([np.corrcoef(new[k][city == c], old[d][city == c])[0, 1] for c in np.unique(city) if old[d][city == c].std() > 1e-9 and new[k][city == c].std() > 1e-9]) for d in old} for k in new})
    print("\noverlap with the drivers in the list, average correlation within a city\n" + r.round(2).to_string())


def survey():
    """The bare-earth survey of the USGS (1 arc-second), treated exactly like Copernicus: slope between blocks of 270 m. The survey has no
    buildings, so its blocks are plain averages."""
    import rasterio
    import terrain_airports as step
    from scipy.ndimage import grey_opening
    out = []
    for s, tiles in {"nyc": ["n41w074", "n41w075", "n42w074", "n42w075"], "hou": ["n30w095", "n30w096", "n31w095", "n31w096"]}.items():
        f, url = step.Frame(s), "/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/{0}/USGS_1_{0}.tif"
        with rasterio.Env(**step.GDAL):
            true = step.blocks(f.mosaic(url.format(n) for n in tiles), lambda v: v.mean(2))
        t = pd.read_parquet(DATA / f"out_{s}" / "terrain_r9.parquet").assign(survey=f.average(step.slope(true)), survey_open=f.average(step.slope(grey_opening(true, size=step.OPENING))), survey_steep=f.average(100. * (step.slope(true) > step.STEEP)))
        t = t.join(pd.read_parquet(DATA / f"out_{s}" / "hex_floors.parquet").query("res == 9 and foot > 0").set_index("hexagon")[["floors_top10"]], on="r9").dropna(subset=["floors_top10"])
        t["tall floors"] = pd.cut(t.floors_top10, [0, 3, 6, 12, 30, 200], labels=["up to 3", "3-6", "6-12", "12-30", "above 30"])
        g = t.groupby("tall floors", observed=True)
        r = pd.DataFrame({"places": g.size(), "survey, median slope %": g.survey.median(), "Copernicus": g.slope.median(), "GEDTM30": g.slope_bare.median(), "Copernicus, opened": g.slope_open.median(), "survey, opened": g.survey_open.median(),
                          "steep land, survey %": g.survey_steep.mean(), "steep land, Copernicus %": 100 * g.steep.mean()})
        e = np.log1p(t[["slope", "slope_bare", "slope_open"]]).sub(np.log1p(t.survey), axis=0)
        leak = {k: np.polyfit(np.log(t.floors_top10), e[k], 1)[0] for k in e}                         # 0 = the error of the slope has nothing to do with height
        fit = {k: np.corrcoef(np.log1p(t[k]), np.log1p(t.survey))[0, 1] for k in e}
        print(f"\n{NAMES[s]}: " + "; ".join(f"{k}: agreement with the survey r = {fit[k]:.2f}, leak {leak[k]:+.3f}" for k in e) + f"\n{r.round(2).to_string()}", flush=True)
        out.append(r.assign(city=NAMES[s]))
    pd.concat(out).to_csv(OUT / "terrain_survey.csv")


def setup():
    """The two new inputs and tall floors, added to what height_final.py holds."""
    import height_final as hf
    from base import b
    hm, hd, t = hf.hm, hf.hm.hd, terrain().reindex(b.r9).reset_index(drop=True)
    step = np.log(11 / 3)                                                                             # ln(1 + 10%) - ln(1 + 2%)
    hd.own = hd.own.assign(**{SLOPE: np.log1p(t.slope), BARE: np.log1p(t.slope_bare), OPEN: np.log1p(t.slope_open), LOST: t.lost_2km})
    hd.LOCAL = [*hf.LOCAL, SLOPE, BARE, OPEN]
    hd.CHANGE.update({SLOPE: ("a slope of 10% instead of 2%", step), BARE: ("the same, second model", step), OPEN: ("the same, opened", step), LOST: ("20 points more land lost within 2 km", .2)})
    tall = pd.concat([pd.read_parquet(DATA / f"out_{s}" / "hex_floors.parquet").query("res == 9") for s in SETS]).drop_duplicates("hexagon").set_index("hexagon").floors_top10
    b["tall"] = tall.reindex(b.r9).to_numpy() * b.foot
    assert b.tall.notna().all() and (b.tall > 0).all()
    hm.RATIO["tall floors"] = ("tall", "foot")
    hm.Y["tall floors"] = hm.within(np.log(b.tall / b.foot).to_frame())[:, 0]
    return hf, hm, t


def judge(hf, hm, outcome, drivers):
    """The four conditions of the driver rule, as in height_final.py: access to jobs in the place of minutes is one of the other choices."""
    t, others, r = hm.judge(outcome, drivers)
    swap = [hf.CHECK[0] if k == hf.FINAL[0] else k for k in drivers]
    others["access to jobs instead"] = hm.pc(hm.fit(hm.design(swap), hm.Y[outcome], draws=1)["beta"], swap)
    t["4 choices"] = (np.sign(others).T == np.sign(t["effect %"])).T.all(axis=1)
    t["passes"] = t[["1 range", "2 cities", "3 recorded", "4 choices"]].all(axis=1)
    return t, others, r


def drivers(chosen):
    hf, hm, _ = setup()
    rows, others = [], {}
    base = {o: judge(hf, hm, o, hf.FINAL) for o in (hf.FLOORS, hf.COVER)}
    plain = {o: hm.fit(hm.design(hf.FINAL), hm.Y[o], draws=1)["r2"] for o in (hf.FLOORS, "tall floors", hf.COVER)}
    for new in chosen:
        names = [*hf.FINAL, new]
        for outcome in (hf.FLOORS, "tall floors", hf.COVER):                                          # the order of the rule
            t, o, r = judge(hf, hm, outcome, names)
            eight = hm.summary(hm.fit(hm.design(names), hm.Y[outcome], hm.RECORDED), names).loc[new]
            size = np.log1p(eight["effect %"] / 100) / np.log1p(t.loc[new, "effect %"] / 100)
            half = size >= .5
            row = {"input": new, "outcome": outcome, **t.loc[new].to_dict(), "eight cities %": eight["effect %"], "eight low": eight.low, "eight high": eight.high, "eight same": f"{eight.same:.0f} of {eight.of:.0f}",
                   "eight / all": size, "R2 unseen": r, "R2 without it": plain[outcome]}
            row["passes"] = bool(t.loc[new, "passes"] and (half if outcome == "tall floors" else True))
            # checks that do not change the verdict
            both = [*hf.FINAL, SLOPE, LOST]
            check = {"both inputs together": hm.pc(hm.fit(hm.design(both), hm.Y[outcome], draws=1)["beta"], both)[both.index(new)]}
            if new == LOST:
                dry = [k for k in names if k != "water"]
                check["without water in the list"] = hm.pc(hm.fit(hm.design(dry), hm.Y[outcome], draws=1)["beta"], dry)[-1]
            else:
                for other in (BARE, OPEN):
                    v = hm.summary(hm.fit(hm.design([*hf.FINAL, other]), hm.Y[outcome], draws=1), [*hf.FINAL, other]).loc[other]
                    check |= {other: v["effect %"], f"{other}, low": v.low, f"{other}, high": v.high}
            others[new, outcome] = o.loc[new].to_dict() | check
            rows.append(row | {f"check: {k}": v for k, v in check.items()})
            print(f"\n{new.upper()} on {outcome}: " + "; ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in row.items() if k not in ("input", "outcome")), flush=True)
            if outcome != "tall floors":                                                              # the other drivers on tall floors belong to task 5
                now = pd.DataFrame({"without it": base[outcome][0]["effect %"], "with it": t["effect %"], "passed": base[outcome][0].passes, "passes": t.passes}).loc[hf.FINAL]
                print(f"the other drivers on {outcome}, %\n{now.round(1).to_string()}")
                for k in now.index[now.passed != now.passes]:
                    for name, (v, w) in {"without it": base[outcome][:2], "with it": (t, o)}.items():
                        print(f"  {k}, {name}: " + "; ".join(f"{c} {x:.2f}" if isinstance(x, float) else f"{c} {x}" for c, x in v.loc[k].items()) + " | other choices " + str(w.loc[k].round(1).to_dict()))
    print("\nTHE SAME UNDER OTHER CHOICES, %\n" + pd.DataFrame(others).T.round(1).to_string())
    for new in chosen:
        pd.DataFrame([r for r in rows if r["input"] == new]).to_csv(OUT / f"terrain_drivers_{new.replace(' ', '_')}.csv", index=False)


def recorded_tops(s):
    """Buildings whose height is measured or whose floors are counted, with the height of their highest part in metres."""
    from s10_floor_model import metres_per_floor, raw
    f = pd.read_parquet(raw(s) / "floor_features.parquet", columns=["A", "cls", "ml", "count", "height", "r9", "r8", "x", "y"])
    per_floor = metres_per_floor(f.cls, s)
    per_floor = np.where(np.isfinite(per_floor), per_floor, per_floor[np.isfinite(per_floor)].min())
    part = pd.read_parquet(raw(s) / "building_levels.parquet").groupby("row")[["floors", "height"]].max()
    part = part.reindex(range(len(f))).fillna(0)
    by_count = np.fmax(f["count"], part.floors.to_numpy()) * per_floor
    measured = np.fmax(f.height.where(f.ml != 1, 0), part.height.to_numpy())
    odd = (by_count > 0) & (measured > 0) & ~(measured / by_count).between(.6, 2.5)                    # a count and a height that do not fit: the lower one, in favour of the limit
    f["top"] = np.where(odd, np.minimum(by_count, measured), np.where(measured > 0, measured, by_count))
    f["how"] = np.where((measured > 0) & ~odd, "height", "floors")
    return f[(f.top > 0) & (f.top < 850)]


def airports():
    rows, by_airport, rings, strict = [], [], [], []
    for s in EIGHT:
        t = pd.read_parquet(DATA / f"out_{s}" / "terrain_r9.parquet").set_index("r9")
        f = recorded_tops(s).join(t[["ground_m", "limit_m", "limit_any_m", "runway_m"]], on="r9", how="inner")
        for name, limit in {"runways of 1,200 m or more": f.limit_m, "all runways": f.limit_any_m}.items():
            q = f[limit.notna()].assign(over=lambda d: d.top - limit[limit.notna()])
            high = q[q.top > 30]
            rows.append({"city": NAMES[s], "runways": name, "recorded buildings": len(q), "above 30 m": len(high), "above the limit": int((q.over > 0).sum()), "by more than 5 m": int((q.over > 5).sum()),
                         "above 30 m and 5 m over": int((high.over > 5).sum()), "their height is measured": int((high[high.over > 5].how == "height").sum()), "tallest, m": q.top.max() if len(q) else np.nan,
                         "sites with a building above 30 m": high.r8.nunique(), "of them 5 m over": high[high.over > 5].r8.nunique()})
        r = gpd.read_parquet(DATA / f"raw_{s}" / "runways.parquet").query("length_m >= 1200")
        near = f[f.limit_m.notna() & (f.top > 30)]
        for name, q, over in (("as in the rule", near, 5), ("only where the ground leaves 30 m or more", near[near.limit_m >= 30], 5), ("only measured heights", near[near.how == "height"], 5),
                              ("only counted floors", near[near.how == "floors"], 5), ("more than 10 m above the limit", near, 10), ("within 2.5 km only", near[near.runway_m <= 2500], 5)):
            strict.append({"reading": name, "city": NAMES[s], "n": len(q), "over": int((q.top - q.limit_m > over).sum())})
        if len(near):
            d = np.stack([gpd.GeoSeries.from_xy(near.x, near.y).distance(g) for g in r.geometry])
            near = near.assign(airport=r.airport.fillna("no name").to_numpy()[d.argmin(0)], km=d.min(0) / 1000, over=near.top - near.limit_m)
            for a, v in near.groupby("airport"):
                top = v.loc[v.over.idxmax()]
                by_airport.append({"city": NAMES[s], "airport": a, "above 30 m": len(v), "5 m over": int((v.over > 5).sum()), "highest, m": top.top, "allowed there, m": top.limit_m, "km from the runway": top.km})
        high = f[f.top > 30]
        ring = pd.cut(high.runway_m, [-1, 4000, 8000, 1e9], labels=["within 4 km", "4-8 km", "further"])
        rings.append((high.top > 50).groupby(ring, observed=False).agg(["size", "mean"]).assign(city=NAMES[s]))
    t = pd.DataFrame(rows)
    total = t.groupby("runways").sum(numeric_only=True).assign(city="all eight").reset_index()
    t = pd.concat([t, total]).sort_values("runways", kind="stable")
    t["share, %"] = 100 * t["above 30 m and 5 m over"] / t["above 30 m"].where(t["above 30 m"] > 0)
    for name, v in t.groupby("runways"):
        print(f"\n{name.upper()}\n{v.drop(columns='runways').round(1).to_string(index=False)}")
    main = t[(t.runways == "runways of 1,200 m or more") & (t["above 30 m"] > 0)].set_index("city")["share, %"]
    each = main.drop("all eight")
    print(f"\ncondition 1: {main['all eight']:.1f}% stand more than 5 m above the limit, 5% allowed | condition 2: {(each <= 5).sum()} of {len(each)} cities within 5%, {int(np.ceil(.75 * len(each)))} needed"
          f" -> {'a cap' if main['all eight'] <= 5 and (each <= 5).mean() >= .75 else 'a warning, no cap'}")
    print("\nBY AIRPORT\n" + pd.DataFrame(by_airport).round(1).to_string(index=False))
    q = pd.DataFrame(strict).query("n > 0")
    q["share"] = 100 * q.over / q.n
    q = q.groupby("reading", sort=False).agg(buildings=("n", "sum"), over=("over", "sum"), cities=("n", "size"), within_5=("share", lambda v: int((v <= 5).sum())))
    print("\nSTRICTER READINGS, buildings above 30 m\n" + q.assign(share=(100 * q.over / q.buildings).round(1)).to_string())
    k = pd.concat(rings).rename_axis("distance").reset_index()
    k["tall"] = k["size"] * k["mean"].fillna(0)
    print("\nof the recorded buildings above 30 m, share above 50 m, by distance from the runway (a limit that binds would make it small within 4 km)\n" +
          (100 * k.pivot(index="city", columns="distance", values="mean")).round(0).to_string() + "\nall eight " + str((100 * k.groupby("distance", observed=False).tall.sum() / k.groupby("distance", observed=False)["size"].sum()).round(1).to_dict()))
    t.to_csv(OUT / "terrain_airports.csv", index=False)
    pd.DataFrame(by_airport).to_csv(OUT / "terrain_airports_each.csv", index=False)


def judge_rows(hf, hm, outcome, rows):
    """The four conditions for the final list on some of the places only. City averages are removed again, from these places."""
    from base import b, city
    names, (top, bottom) = hf.FINAL, hm.RATIO[outcome]
    group = pd.Series(np.where(rows, city, "-"))
    centre = lambda v: v - pd.DataFrame(v).groupby(group.to_numpy()).transform("mean").to_numpy().reshape(v.shape)
    y, Z, narrow, jobs = centre(hm.Y[outcome]), centre(hm.design(names)), centre(hm.design(names, False)), centre(hm.design(hf.CHECK))
    f = hm.fit(Z, y, rows, draws=1)
    t, effect = hm.summary(f, names), lambda f: hm.pc(f["beta"], names)
    hm.hd.b = b.assign(gfa=b[top], foot=b[bottom])
    others = pd.DataFrame({"without the wider area": effect(hm.fit(narrow, y, rows, draws=1)), "every city counts the same": effect(hm.fit(Z, y, rows, equal=True, draws=1)),
                           "mostly recorded floors": effect(hm.fit(Z, y, rows & np.asarray(hm.RECORDED), draws=1)), "Poisson": hm.pc(hm.hd.poisson(Z, rows), names),
                           "access to jobs instead": hm.pc(hm.fit(jobs, y, rows, draws=1)["beta"], hf.CHECK)}, index=names)
    hm.hd.b = b
    sign = np.sign(t["effect %"])
    t["passes"] = ((t.low > 0) | (t.high < 0)) & (t.same / t.of >= .75) & (np.sign(others).T == sign).T.all(axis=1)
    return t


def flagged(outcome):
    hf, hm, near = setup()
    out, everywhere = [], np.ones(len(near), bool)
    a = judge_rows(hf, hm, outcome, everywhere)
    for name, v in {"runways of 1,200 m or more": near.limit_m, "all runways": near.limit_any_m}.items():
        away = v.isna().to_numpy()
        c = judge_rows(hf, hm, outcome, away)
        r = pd.DataFrame({"all places": a["effect %"], "low": a.low, "high": a.high, "same": a.same, "passes": a.passes, "without them": c["effect %"], "low ": c.low, "high ": c.high, "same ": c.same, "of": c.of, "passes ": c.passes})
        r["change of the effect, %"] = 100 * (np.log1p(r["without them"] / 100) / np.log1p(r["all places"] / 100) - 1)
        out.append(r.assign(outcome=outcome, runways=name))
        print(f"\n{outcome.upper()}, {name}: {100 * (1 - away.mean()):.1f}% of the built hexagons are within 4 km\n{r.round(1).to_string()}", flush=True)
    pd.concat(out).to_csv(OUT / f"terrain_flagged_{outcome.split()[0]}.csv")


def cities():
    """Slope: the weight of every city, its own effect, and the effect without it."""
    hf, hm, _ = setup()
    names, sets, out = [*hf.FINAL, SLOPE], hm.sets, []
    Z, j = hm.design(names), len(hf.FINAL)
    xx = {k: Z[sets == k].T @ Z[sets == k] for k in np.unique(sets)}
    A = np.linalg.pinv(sum(xx.values()))
    for outcome in (hf.FLOORS, "tall floors", hf.COVER):
        y = hm.Y[outcome]
        f = hm.fit(Z, y, draws=1)
        t = pd.DataFrame({"weight %": {k: 100 * A[j] @ q @ A[j] / A[j, j] for k, q in xx.items()},
                          "own effect %": {k: hm.pc(np.linalg.pinv(q) @ (Z[sets == k].T @ y[sets == k]), names)[j] for k, q in xx.items()},
                          "without it %": dict(zip(np.unique(sets), hm.pc(f["without"], names)[:, j]))})
        ends = {k: hm.summary(hm.fit(Z, y, sets != k, draws=1), names).loc[SLOPE] for k in xx} if outcome == hf.COVER else {}
        t["low"], t["high"] = pd.Series({k: v.low for k, v in ends.items()}, dtype=float), pd.Series({k: v.high for k, v in ends.items()}, dtype=float)
        print(f"\nSLOPE, {outcome}\n{t.rename(index=NAMES).sort_values('weight %', ascending=False).round(1).to_string()}", flush=True)
        out.append(t.assign(outcome=outcome))
    pd.concat(out).to_csv(OUT / "terrain_cities.csv")


def papers():
    """Two figures to set beside Saiz (2010) and Krause & Seidel (2024): how much land is built at all, by slope; and how much of the
    differences in floors and coverage lies within cities. Descriptions, no test."""
    import h3
    import height_final as hf
    from base import b
    d = []
    for s in SETS:
        m = pd.read_parquet(DATA / f"out_{s}" / "hex_truth.parquet", columns=["h3", "foot", "cell_area_m2", "water_share", "parks_share"])
        m["land"] = m.cell_area_m2 * (1 - m.water_share - m.parks_share).clip(lower=0)
        m = m.groupby([h3.cell_to_parent(x, 9) for x in m.h3])[["foot", "cell_area_m2", "land"]].sum()
        d.append(m[m.land > .5 * m.cell_area_m2].assign(set=s))                                        # at least half of it is neither water nor park
    d = pd.concat(d).join(terrain().slope)
    d["built"], d["slope %"] = d.foot > .05 * d.cell_area_m2, pd.cut(d.slope, [-1, 2, 5, 10, 15, 1e9], labels=["up to 2", "2-5", "5-10", "10-15", "above 15"])      # 5%: what the model counts as built
    g = d.groupby("slope %", observed=False)
    each = d.pivot_table(index=d.set.map(NAMES), columns="slope %", values="built", aggfunc=["mean", "size"], observed=False)
    enough = each["size", "above 15"] >= 30
    print("LAND THAT IS BUILT AT ALL, by slope\n" + pd.DataFrame({"places": g.size(), "built, %": 100 * g.built.mean(), "coverage where built, %": d[d.built].groupby("slope %", observed=False).apply(lambda v: 100 * (v.foot / v.land).mean()),
                                                                 f"built, %, average of the {enough.sum()} cities with 30 such places": 100 * each["mean"][enough].mean()}).round(1).to_string())
    print((100 * each["mean"][enough]).round(0).assign(**{"places above 15": each["size", "above 15"][enough]}).to_string())
    steep = d.slope > 15
    print(f"land steeper than 15%: {100 * d.land[steep].sum() / d.land.sum():.1f}% of the land, {100 * d.foot[steep].sum() / d.foot.sum():.2f}% of the ground covered by buildings")
    parts, group = {"average floors": b.gfa / b.foot, "coverage of usable land": b.foot / b.usable_m2, "floor area per ha": b.gfa / b.cell_area_m2}, np.asarray(hf.sets)
    L = pd.DataFrame({k: np.log(v.to_numpy()) for k, v in parts.items()})
    W = L - L.groupby(group).transform("mean")
    print("\nDIFFERENCES BETWEEN PLACES, in logs\n" + pd.DataFrame({"within cities, %": 100 * W.var() / L.var(), "share of the differences in floor area within cities, %": 100 * W.cov()["floor area per ha"] / W.var()["floor area per ha"]}).round(0).to_string() +
          f"\naverage floors and coverage move together within cities: r = {W.corr().iloc[0, 1]:.2f}")


if __name__ == "__main__":
    steps = {"measure": measure, "survey": survey, "slope": lambda: drivers([SLOPE]), "lost": lambda: drivers([LOST]), "cities": cities, "airports": airports, "papers": papers,
             "flagged_floors": lambda: flagged("floors"), "flagged_coverage": lambda: flagged("coverage of usable land")}
    for part in sys.argv[1:]:
        steps[part]()
