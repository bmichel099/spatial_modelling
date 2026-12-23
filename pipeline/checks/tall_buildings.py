"""Is floors_top10 right: the floors that the tallest tenth of the floor area reaches (s11_observed_gfa.py)?

example    made-up hexagons with a known answer
cities     average floors and tall floors in every city, how many places rest on known floors, and what the parts of buildings change
where_known  whether recorded floors are more common near the main centre and stations (after "cities" and model.py)
new_york   against the city's own records: floors and floor area of every plot (PLUTO, data/raw_nyc/pluto, checks/zoning.py)
sao_paulo  against laser heights: 60 areas of about 0.3 km2 (checks/ground_truth.py)
dutch      against laser heights of every building in the four Dutch cities (checks/dutch_official.py); needs CITYSET=nl
estimated  what if no floors were recorded? Buildings with recorded floors, against the estimates of the floor model that did not see
           their area (s10), in every city with enough of them
spread     a remedy, tested and not applied: give the estimates back the spread that they miss (after "estimated", which writes its input)
spread_real  the same, against the surveys of the Dutch cities and Sao Paulo; needs CITYSET=nl
picture    maps of average and tall floors in Dubai, Riyadh and Kuala Lumpur -> docs/images/tall_buildings.png

Run: python3 checks/tall_buildings.py example    (each part under two minutes)     -> data/out/tall_buildings_<part>.csv
"""
import glob
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h3
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.special import ndtr, ndtri

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s10_floor_model as s10
from config import DATA, SETS
from s11_observed_gfa import floors_of_tallest, with_parts

SIZES = {9: "10 ha", 8: "70 ha"}
FT2 = .09290304
EIGHT = "ldn", "nyc", "prg", "rom", "sel", "sgp", "hou", "nl"        # at least half of the floor area rests on recorded floors, without Sydney
SIMILAR = 500                        # buildings with the most similar estimates, whose errors are drawn from
DRAWS = 20


def example():
    """Buildings as (floors, share of the floor area of the hexagon), and the answer that must come out."""
    cases = {
        "40-floor tower with 15% of the floor area": ([(40, .15), (12, .25), (5, .60)], 40),
        "40-floor tower with 5%: the next building down": ([(40, .05), (12, .25), (5, .70)], 12),
        "exactly a tenth counts": ([(40, .10), (12, .30), (5, .60)], 40),
        "two towers reach a tenth together": ([(60, .04), (40, .07), (5, .89)], 40),
        "equal buildings": ([(6, .5), (6, .5)], 6),
    }
    names, rows = list(cases), [(name, *b) for name, (buildings, _) in cases.items() for b in buildings]
    order = np.random.default_rng(1).permutation(len(rows))                                          # the order of the rows must not matter
    hexagon, floors, share = (np.array([rows[k][c] for k in order]) for c in range(3))
    got = floors_of_tallest(hexagon, floors.astype(float), share.astype(float) * 50_000)
    for name in names:
        answer = cases[name][1]
        print(f"{'right' if got[name] == answer else 'WRONG'}  {name}: {got[name]:.0f} floors")
        assert got[name] == answer


def agreement(ours, true):
    """Typical error, level, and how much of a difference between two places we see (slope in logs), with its fit."""
    x, y = np.log(true), np.log(ours)
    b = np.cov(x, y)[0, 1] / x.var()
    return {"places": len(x), "typical error": float((ours / true - 1).abs().median()), "ours / true": float((ours / true).median()),
            "slope": float(b), "R2": float(np.corrcoef(x, y)[0, 1] ** 2)}


def buildings(s):
    """Every building of a city, whole in the hexagon of its middle: floors with and without its parts, floor area, source."""
    f = pd.read_parquet(s10.raw(s) / "floor_features.parquet", columns=["A", "inside", "r9", "r8"])
    floors = pd.read_parquet(s10.raw(s) / "storeys.parquet")
    f["j"], f["i"], f["src"] = np.arange(len(f)), np.arange(len(f)), floors.src
    f["average"], f["gfa"] = floors.storeys.astype(float), f.A * floors.storeys.astype(float)
    f = f[f.inside]
    return f, with_parts(f[["i", "j", "gfa"]], floors, s).join(f[["r9", "r8", "src"]], on="i")


def places(s):
    """Per size: the hexagons of a city with about 5% of the land covered or more, with their average and tall floors (s11), tall floors
    without the parts of buildings (no_parts) and with every building whole in one hexagon (middle), and which share of the tallest
    tenth rests on known floors."""
    f, t = buildings(s)
    truth = pd.read_parquet(DATA / f"out_{s}" / "hex_floors.parquet")
    for res, size in SIZES.items():
        h, cell = truth[truth.res == res].set_index("hexagon"), f"r{res}"
        h["middle"] = floors_of_tallest(t[cell].to_numpy(), t.floors.to_numpy(), t.gfa.to_numpy())
        h["no_parts"] = floors_of_tallest(f[cell].to_numpy(), f.average.to_numpy(), f.gfa.to_numpy())
        top = t[t.floors >= h.middle.reindex(t[cell]).to_numpy()]
        h["known"] = (top.gfa * ~top.src.isin(["model", "google"])).groupby(top[cell]).sum() / top.gfa.groupby(top[cell]).sum()
        yield res, size, h[h.foot > (5e3 if res == 9 else 3.5e4)].dropna()


def city(s):
    out, every = [], []
    for res, size, h in places(s):
        every.append(h.reset_index()[["hexagon", "res", "floors", "floors_top10", "known"]].assign(set=s))
        tall = h.floors_top10 >= h.floors_top10.quantile(.95)
        out.append({"city": s10.NAMES[s], "size": size, "places": len(h), "average floors": h.floors.median(), "tall floors": h.floors_top10.median(),
                    "tallest 5% of places": h.floors_top10.quantile(.95), "highest": h.floors_top10.max(), "rest on known floors": (h.known >= .5).mean(),
                    "same among the tallest 5%": (h.known[tall] >= .5).mean(), "ln tall / average, spread": np.log(h.floors_top10 / h.floors).std(),
                    "changed by parts": ((h.middle / h.no_parts - 1).abs() > .1).mean(), "same tallest 5%": ((h.middle / h.no_parts - 1).abs() > .1)[tall].mean(),
                    "split at the edges instead of whole": (h.floors_top10 / h.middle - 1).abs().median()})
    return out, pd.concat(every)


def cities():
    with ProcessPoolExecutor(2) as pool:
        got = list(pool.map(city, SETS))
    pd.concat([every for _, every in got]).to_parquet(DATA / "out" / "tall_buildings_places.parquet", index=False)
    t = pd.DataFrame([r for rows, _ in got for r in rows])
    t.to_csv(DATA / "out" / "tall_buildings_cities.csv", index=False)
    print(t.set_index(["size", "city"]).sort_index(level=0, sort_remaining=False).round(2).to_string())


def where_known():
    """Are recorded floors more common near the main centre and near rail stations? Towers are then measured better there than elsewhere.
    Share of the 10 ha hexagons whose tallest tenth rests on known floors, for the quarter of each city that is nearest and farthest."""
    import model as m
    from base import SET_OF, b
    from base import city as name
    known = pd.read_parquet(DATA / "out" / "tall_buildings_places.parquet").query("res == 9").set_index("hexagon").known
    t = pd.DataFrame({"set": [SET_OF[k] for k in name], "known": known.reindex(b.r9).to_numpy()})
    for k in ("minutes to main centre", "rail station"):
        t[k] = m.OWN[k].groupby(name).rank(pct=True).to_numpy()
    t = t.dropna().assign(known=lambda d: d.known >= .5)
    out = pd.DataFrame({label: t[q].groupby("set").known.mean() for label, q in {
        "near the main centre": t["minutes to main centre"] <= .25, "far from it": t["minutes to main centre"] > .75,
        "near stations": t["rail station"] > .75, "far from them": t["rail station"] <= .25}.items()})
    out["eight cities"] = out.index.isin(EIGHT)
    out.to_csv(DATA / "out" / "tall_buildings_where_known.csv")
    print(out.sort_values("eight cities").round(2).to_string() + "\n" + out.groupby("eight cities").mean().round(2).to_string())


def new_york():
    """The same measure from the city's records: floors of the tallest building on every plot, and floor area of the plot."""
    d = pd.concat([pd.read_csv(p, low_memory=False, usecols=["latitude", "longitude", "bldgarea", "numfloors"]) for p in sorted(glob.glob(str(s10.raw("nyc") / "pluto" / "b*.csv")))])
    d = d[(d.bldgarea > 0) & (d.numfloors > 0) & d.latitude.notna()]
    out = []
    for res, size, h in places("nyc"):
        cell, gfa = np.array([h3.latlng_to_cell(*p, res) for p in zip(d.latitude, d.longitude)]), d.bldgarea.to_numpy() * FT2
        h["official"], h["official_gfa"] = floors_of_tallest(cell, d.numfloors.to_numpy(), gfa), pd.Series(gfa).groupby(cell).sum()
        h = h[(h.official_gfa / h.gfa).between(.5, 1.5)]                                              # New Jersey has no records
        for group, q in (("all", h), ("official 13-30 floors", h[h.official.between(12.5, 30)]), ("official above 30", h[h.official > 30])):
            for what, ours in (("tall floors", q.floors_top10), ("without the parts of buildings", q.no_parts)):
                out.append({"size": size, "group": group, "what": what} | agreement(ours, q.official))
    t = pd.DataFrame(out)
    t.to_csv(DATA / "out" / "tall_buildings_new_york.csv", index=False)
    print(t.round(2).to_string(index=False))


def sao_paulo_areas():
    """The same measure from laser heights, per tile of the survey. Both get the same total, so that metres turn into floors."""
    d = pd.read_parquet(s10.raw("sao") / "lidar_heights.parquet").dropna(subset="lidar_h").query("lidar_h >= 2").set_index("row")
    f, t = buildings("sao")
    f = f.join(d[["lidar_h", "tile"]], how="inner")
    t = t[t.i.isin(f.index)].join(f.tile, on="i")
    f["laser"] = f.lidar_h * f.gfa.sum() / (f.A * f.lidar_h).sum()                                                    # metres -> floors of ours
    h = pd.DataFrame({"laser": floors_of_tallest(f.tile, f.laser, f.A * f.laser), "ours": floors_of_tallest(t.tile, t.floors, t.gfa), "A": f.groupby("tile").A.sum()})
    h["known"] = f.gfa.where(f.src != "model", 0).groupby(f.tile).sum() / f.groupby("tile").gfa.sum()
    return h[h.A > 1e4], t


def sao_paulo():
    h, _ = sao_paulo_areas()
    out = pd.DataFrame([{"group": g} | agreement(q.ours, q.laser) for g, q in (("all", h), ("above 12 floors", h[h.laser > 12]), ("mostly estimated floors", h[h.known < .5]), ("mostly known floors", h[h.known >= .5])) if len(q) > 3])
    out.to_csv(DATA / "out" / "tall_buildings_sao_paulo.csv", index=False)
    print(out.round(2).to_string(index=False))
    print(h.sort_values("laser", ascending=False).head(12).round(2).to_string())


def dutch_places():
    """The same measure from the national laser survey: roof height of every building / metres per floor."""
    import geopandas as gpd

    import dutch_official as official
    from config import CRS_LOCAL
    b = official.buildings()
    use, (home, work) = official.main_use(b), official.metres_per_floor(b)
    industry = (use == "industry") | ((use == "unknown") & (b.b3_opp_grond > official.LARGE_M2))
    floors = np.maximum(1, b.height / np.select([industry, use == "work"], [official.INDUSTRY_FLOOR_M, work], home)).to_numpy()
    middle, gfa = gpd.GeoSeries(b["shape"], crs=CRS_LOCAL).centroid.to_crs(4326), b.b3_opp_grond.to_numpy() * floors
    for res, size, h in places("nl"):
        cell = np.array([h3.latlng_to_cell(y, x, res) for x, y in zip(middle.x, middle.y)])
        h["official"], h["official_gfa"] = floors_of_tallest(cell, floors, gfa), pd.Series(gfa).groupby(cell).sum()
        yield res, size, h[(h.official_gfa / h.gfa).between(.4, 1.6)]


def dutch():
    out = []
    for _, size, h in dutch_places():
        for group, q in (("all", h), ("tallest tenth mostly known", h[h.known >= .5]), ("tallest tenth mostly estimated", h[h.known < .5]),
                         ("official above 12 floors", h[h.official > 12]), ("the same, mostly estimated", h[(h.official > 12) & (h.known < .5)])):
            out.append({"size": size, "group": group} | agreement(q.floors_top10, q.official))
    t = pd.DataFrame(out)
    t.to_csv(DATA / "out" / "tall_buildings_dutch.csv", index=False)
    print(t.round(2).to_string(index=False))


def recorded(s):
    """Buildings with recorded floors (known), and the estimate of a floor model that did not see their area (guess)."""
    models = [lgb.Booster(model_file=s10.MODELS / f"{k}.txt") for k in range(s10.FOLDS)]
    factor = json.loads((s10.MODELS / "factor.json").read_text())
    f = s10.load(s)
    f["fold"] = s10.area_fold(f.r7.to_numpy())
    f = s10.usable(f)
    if len(f) < s10.FEWEST or s not in factor:
        return None
    f = f[f.r8.isin(pd.Series(f.r8.unique()).sample(frac=min(1, 150_000 / len(f)), random_state=1))]      # whole 70 ha sites
    guess = np.zeros(len(f))
    for k in range(s10.FOLDS):
        q = (f.fold == k).to_numpy()
        if q.any():
            guess[q] = np.where(f.cls[q] == s10.ONE_FLOOR, 1, np.maximum(1, factor[s] * s10.floors(models[k], f[q])))
    return pd.DataFrame({"set": s, "A": f.A.to_numpy(float), "known": f.known.to_numpy(float), "guess": guess, "r9": f.r9.to_numpy(), "r8": f.r8.to_numpy()})


def judge(f, tall, average=None):
    """Tall floors (and average floors) of the places of one city, as estimated, against the recorded floors of the same buildings."""
    s, out = f.set.iat[0], []
    for res, size in SIZES.items():
        cell = f[f"r{res}"].to_numpy()
        g = f.assign(t=f.A * f.known, e=f.A * f.guess).groupby(cell)[["A", "t", "e"]].sum()
        g["true"], g["n"] = floors_of_tallest(cell, f.known.to_numpy(), (f.A * f.known).to_numpy()), f.groupby(cell).size()
        g = g[(g.n >= 10) & (g.A > (5e3 if res == 9 else 3e4))]
        high = g.true > 12
        for what, a, b in [("average floors", g.e / g.A, g.t / g.A)] * (average is not None) + [(k, v[res].reindex(g.index), g.true) for k, v in tall.items()]:
            row = {"set": s, "size": size, "what": what} | agreement(a, b)
            if high.sum() >= 10:
                row |= {"places with towers": int(high.sum()), "ours / true there": float((a / b)[high].median())}
            if (a > 12).sum() >= 10:                                                                 # chosen by our value instead of the true one
                row |= {"ours / true where ours is above 12": float((a / b)[a > 12].median())}
            out.append(row)
    return out


def table(rows, name, order):
    t = pd.DataFrame(rows)
    t.to_csv(DATA / "out" / f"tall_buildings_{name}.csv", index=False)
    print(t.set_index(order).sort_index().round(2).to_string())
    for label, q in (("average of the cities", t), ("average of the cities with mostly recorded floors", t[t.set.isin(EIGHT)])):
        print(f"\n{label}\n" + q.drop(columns="set").groupby(["size", "what"]).mean().round(2).to_string())
    return t


def plain(f):
    return {res: floors_of_tallest(f[f"r{res}"].to_numpy(), f.guess.to_numpy(), (f.A * f.guess).to_numpy()) for res in SIZES}


def estimated():
    cities = [f for f in map(recorded, SETS) if f is not None]                                        # one by one: large cities fill the memory
    pd.concat(cities).to_parquet(DATA / "out" / "tall_buildings_recorded.parquet", index=False)
    table([r for f in cities for r in judge(f, {"tall floors": plain(f)}, average=True)], "estimated", ["size", "what", "set"])


def errors(pool):
    """What the estimates miss, from buildings with recorded floors. Among the 500 with the most similar estimates: recorded / estimated
    floors, from low to high, with a mean of one, so that averages stay as they are. And how alike these errors are within 10 ha."""
    p = pool.sort_values("guess", kind="stable").iloc[len(pool) % SIMILAR:]
    known, guess = (p[c].to_numpy().reshape(-1, SIMILAR) for c in ("known", "guess"))
    ratio = known / guess / (known.sum(1) / guess.sum(1))[:, None]
    order = ratio.argsort(1, kind="stable")
    score = np.empty(ratio.shape)
    np.put_along_axis(score, order, np.broadcast_to(ndtri((np.arange(SIMILAR) + .5) / SIMILAR), ratio.shape), 1)
    z = pd.DataFrame({"z": score.ravel(), "cell": p.r9.to_numpy()}).groupby("cell").z.agg(["size", "mean", "var"]).query("size > 1")
    n, k = z["size"].sum(), len(z)
    within, mean = (z["var"] * (z["size"] - 1)).sum() / (n - k), (z["size"] * z["mean"]).sum() / n
    between = (z["size"] * (z["mean"] - mean) ** 2).sum() / (k - 1)
    alike = (between - within) / (between + ((n - (z["size"] ** 2).sum() / n) / (k - 1) - 1) * within)    # intraclass correlation (one-way ANOVA)
    return guess.max(1), np.take_along_axis(ratio, order, 1), float(np.clip(alike, 0, 1))


def with_spread(floors, A, near, cells, missing, which=None):
    """Tall floors per place: the average over draws in which every estimated building gets the error of a building with a similar estimate."""
    edges, ratio, alike = missing
    rng, group = np.random.default_rng(1), np.searchsorted(edges[:-1], floors)
    near, total = np.unique(near, return_inverse=True)[1], dict.fromkeys(cells, 0)
    for _ in range(DRAWS):
        z = np.sqrt(alike) * rng.standard_normal(near.max() + 1)[near] + np.sqrt(1 - alike) * rng.standard_normal(len(floors))
        drawn = np.maximum(1, floors * ratio[group, np.minimum(SIMILAR - 1, (ndtr(z) * SIMILAR).astype(int))])
        drawn = drawn if which is None else np.where(which, drawn, floors)
        for name, cell in cells.items():
            total[name] = total[name] + floors_of_tallest(cell, drawn, A * drawn) / DRAWS
    return total


def spread_city(s):
    d = pd.read_parquet(DATA / "out" / "tall_buildings_recorded.parquet")
    f, missing = d[d.set == s], errors(d[d.set.isin(EIGHT) & (d.set != s)])                           # errors from other cities only
    again = with_spread(f.guess.to_numpy(), f.A.to_numpy(), f.r9.to_numpy(), {res: f[f"r{res}"].to_numpy() for res in SIZES}, missing)
    return judge(f, {"tall floors, as now": plain(f), "tall floors, spread added": again}), missing[2]


def spread():
    cities = pd.read_parquet(DATA / "out" / "tall_buildings_recorded.parquet", columns=["set"]).set.unique()
    with ProcessPoolExecutor(3) as pool:
        got = list(pool.map(spread_city, cities))
    print("errors alike within 10 ha (0 to 1):", np.round(sorted({a for _, a in got}), 2))
    t = table([r for rows, _ in got for r in rows], "spread", ["size", "what", "set"])
    for column in ("ours / true", "ours / true there"):
        q = np.log(t.dropna(subset=column).pivot(index=["size", "set"], columns="what", values=column)).abs()
        closer = (q["tall floors, spread added"] < q["tall floors, as now"]).groupby("size").agg(["sum", "size"])
        print(f"\ncities where '{column}' comes closer to one\n" + closer.to_string())


def spread_real():
    """The same remedy on the buildings whose floors really are estimated, against the surveys of the Dutch cities and Sao Paulo."""
    d, out = pd.read_parquet(DATA / "out" / "tall_buildings_recorded.parquet"), []
    for s in ("nl", "sao"):
        areas, t = (None, buildings("nl")[1]) if s == "nl" else sao_paulo_areas()
        cells = {res: t[f"r{res}"].to_numpy() for res in SIZES} if s == "nl" else {"tile": t.tile.to_numpy()}
        t["foot"] = t.gfa / t.floors
        again = with_spread(t.floors.to_numpy(), t.foot.to_numpy(), t.r9.to_numpy(), cells, errors(d[d.set.isin(EIGHT) & (d.set != s)]), t.src.eq("model").to_numpy())
        for res, size, h, true, now in ((r, z, h, h.official, h.floors_top10) for r, z, h in dutch_places()) if s == "nl" else (("tile", "30 ha", areas, areas.laser, areas.ours),):
            few = h.known < .5
            for group, q in (("all", true > 0), ("tallest tenth mostly estimated", few), ("the same, true above 12 floors", few & (true > 12))):
                for what, ours in (("as now", now), ("spread added", again[res].reindex(h.index))):
                    out.append({"set": s, "size": size, "group": group, "what": what} | agreement(ours[q], true[q]))
    t = pd.DataFrame(out)
    t.to_csv(DATA / "out" / "tall_buildings_spread_real.csv", index=False)
    print(t.round(2).to_string(index=False))


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Patch
    from PIL import Image
    side, ink, grey = 32_000, "#191919", "#666666"                                                  # metres shown; text colours
    steps, colours = [2.5, 4.5, 9.5, 19.5, 39.5], np.array(["#cce3fd", "#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"])
    names = ["1–2", "3–4", "5–9", "10–19", "20–39", "40 or more"]
    maps = {"dxb": (25.158, 55.262, {"Downtown": (25.197, 55.274, 6, 4.5), "Marina": (25.080, 55.140, 0, 5.5)}),      # middle; labels: place, km to the text
            "ruh": (24.715, 46.690, {"KAFD": (24.763, 46.640, -6.5, 4.5), "Olaya": (24.700, 46.680, -6.5, 4.5)}),
            "kl": (3.120, 101.680, {"KLCC": (3.157, 101.712, -6.5, 4.5), "TRX": (3.142, 101.719, 6, -5.5)})}
    plt.rcParams["font.family"] = ["Liberation Sans", "DejaVu Sans"]
    fig, axes = plt.subplots(2, 3, figsize=(12, 9.6), facecolor="white")
    fig.subplots_adjust(left=.035, right=.995, top=.855, bottom=.105, wspace=.03, hspace=.04)
    for (s, (lat, lon, labels)), column in zip(maps.items(), axes.T):
        h = pd.read_parquet(DATA / f"out_{s}" / "hex_floors.parquet").query("res == 9 and foot > 2500")
        metres = lambda y, x: ((np.asarray(x) - lon) * 111_320 * np.cos(np.radians(lat)), (np.asarray(y) - lat) * 110_574)
        outline = [np.column_stack(metres(*np.array(h3.cell_to_boundary(c)).T)) for c in h.hexagon]
        for ax, value, label in zip(column, ("floors", "floors_top10"), ("Average floors", "Tall floors")):
            fill = colours[np.digitize(h[value], steps)]
            ax.add_collection(PolyCollection(outline, facecolors=fill, edgecolors=fill, linewidths=.3))
            ax.set(xlim=(-side / 2, side / 2), ylim=(-side / 2, side / 2), aspect="equal", xticks=[], yticks=[])
            ax.spines[:].set_color("#e7e7e7")
            if s == "dxb":
                ax.set_ylabel(label, fontsize=14, color=ink, fontweight="bold")
            if value == "floors":
                ax.set_title(s10.NAMES[s], fontsize=14, color=ink)
            for name, (y, x, right, up) in labels.items():
                x, y = metres(y, x)
                ax.annotate(name, (x, y), (x + right * 1000, y + up * 1000), fontsize=11, color=ink, ha="center",
                            bbox=dict(boxstyle="round,pad=.2", fc="white", ec="none", alpha=.85), arrowprops=dict(arrowstyle="-", color=ink, lw=.8, shrinkB=3))
    axes[1, 2].plot([side / 2 - 6_500, side / 2 - 1_500], [-side / 2 + 1_500] * 2, color=ink, lw=2)
    axes[1, 2].text(side / 2 - 4_000, -side / 2 + 2_000, "5 km", ha="center", fontsize=10, color=ink)
    fig.text(.035, .955, "Tall floors show the centres that an average hides", fontsize=19, color=ink, fontweight="bold")
    fig.text(.035, .915, "Per hexagon of about 10 ha. Average floors: floor area ÷ ground covered by buildings. Tall floors: the floors that the tallest tenth of the floor area reaches.", fontsize=11.5, color=grey)
    fig.legend([Patch(color=c) for c in colours], names, title="Floors", ncols=6, loc="lower left", bbox_to_anchor=(.03, .035), frameon=False, fontsize=11, title_fontsize=11, alignment="left", handlelength=1.4)
    fig.text(.035, .018, "Floors that are not recorded on the open map are estimated. In Riyadh that is almost all of the floor area, so towers that nobody recorded come out too low there.", fontsize=10.5, color=grey)
    path = Path(__file__).resolve().parents[2] / "docs" / "images"
    path.mkdir(exist_ok=True)
    fig.savefig(path / "tall_buildings.png", dpi=170)
    Image.open(path / "tall_buildings.png").convert("RGB").quantize(64).save(path / "tall_buildings.png", optimize=True)     # a quarter of the size


if __name__ == "__main__":
    globals()[sys.argv[1]]()
