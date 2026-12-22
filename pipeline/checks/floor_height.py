"""Metres per floor: which rule turns a building's height into floors best, where the map gives the height but not the floors?

Rules, all measured on buildings with a counted number of floors and a measured height (s10: measured, own_figure):
  before                3 m, and 4 m for workplaces, in every city
  one figure            one per city
  homes, workplaces     one per city for each of the two groups                     <- used by the tool (floor_heights.csv)
  by height             the same within height classes (a roof and a tall ground floor weigh more on a house than on a tower)
  by height and size    the same within height and outline-size classes
  fixed part            height = fixed part (roof, tall ground floor) + metres per floor x floors, for each of the two groups; the form of
                        Usui 2022 (https://scispace.com/papers/comparison-of-precise-and-approximated-building-height-3nb8betv, equations 8-12),
                        weighted by outline

unseen     every rule is measured in one half of a city's ~5 km2 areas and tried in the other half: total floor area and typical error
           per 9 ha hexagon, against the counted floors. Cities with at least 300 such buildings.
tokyo      our Tokyo buildings under the formula of Usui 2022 (equation 5: the metres per floor that predict heights best), which found 3.56 m
           on 1.64 million buildings
new_york   floor area of the whole city against its own property records (PLUTO, see checks/zoning.py)
dutch      floor area against the registered usable floor area of all units (BAG). Usable area is smaller than gross area, so the ratio
           should be below 1; the better the rule, the less the ratio varies from place to place.

Run: python3 checks/floor_height.py unseen | tokyo | new_york | dutch    (up to 1 minute each)      Output: data/out/floor_height_<part>.json
"""
import glob
import json
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA, WORK_CLASSES  # noqa: E402
from s10_floor_model import HEIGHTS, HOMES, NAMES, ONE_FLOOR, ORDER, WORK, measured, raw  # noqa: E402

HEIGHT_CLASSES, SIZE_CLASSES, FEWEST = [0, 5, 7.5, 10, 13, 20, 40, 1000], [0, 80, 150, 300, 1000, 1e9], 100
COLUMNS = ["A", "count", "height", "inside", "ml", "cls", "r9", "r8", "r7"]


def ratio(g):
    return (g.A * g.height).sum() / (g.A * g["count"]).sum()


def groups(f):
    return pd.DataFrame({"work": f.cls.isin(WORK_CLASSES), "tall": pd.cut(f.height.clip(.1), HEIGHT_CLASSES, labels=False),
                         "size": pd.cut(f.A, SIZE_CLASSES, labels=False)}, index=f.index)


def fixed_part(g):
    """Metres per floor and fixed part in metres: least squares of height on floors, weighted by outline."""
    w, n = g.A / g.A.sum(), g["count"].astype(float)
    n0, h0 = (w * n).sum(), (w * g.height).sum()
    per_floor = (w * (n - n0) * (g.height - h0)).sum() / (w * (n - n0)**2).sum()
    return per_floor, h0 - per_floor * n0


def rules(q, f):
    """Floors of the buildings f under every rule, measured on the buildings q. Groups with few buildings use the next wider group."""
    gq, gf, wider = groups(q), groups(f), pd.Series(ratio(q), f.index)
    per_floor = {"before": pd.Series(np.where(gf.work, 4., 3.), f.index), "one figure": wider}
    for name, keys in (("homes, workplaces", ["work"]), ("by height", ["work", "tall"]), ("by height and size", ["work", "tall", "size"])):
        figure = {k: ratio(g) for k, g in q.groupby([gq[k] for k in keys]) if len(g) >= FEWEST}
        figure = {k if isinstance(k, tuple) else (k,): v for k, v in figure.items()}
        wider = pd.Series([figure.get(k, np.nan) for k in zip(*(gf[k] for k in keys))], f.index).fillna(wider)
        per_floor[name] = wider
    out = {name: np.maximum(1, f.height / v) for name, v in per_floor.items()}
    line = {w: fixed_part(q[gq.work == w] if (gq.work == w).sum() >= FEWEST else q) for w in (False, True)}
    out["fixed part"] = np.maximum(1, (f.height - gf.work.map(lambda w: line[w][1])) / gf.work.map(lambda w: line[w][0]))
    return out


def unseen():
    rows = []
    for s in ORDER:
        q = measured(pd.read_parquet(raw(s) / "floor_features.parquet", columns=COLUMNS))
        if len(q) < 300:
            continue
        areas = q.r7.unique()
        half = q.r7.map(dict(zip(areas, np.random.default_rng(0).permutation(len(areas)) % 2)))
        parts = [rules(q[half != k], q[half == k]) for k in (0, 1)]
        for name in parts[0]:
            t = pd.DataFrame({"r9": q.r9, "n": 1, "true": q.A * q["count"], "rule": q.A * pd.concat([p[name] for p in parts]).reindex(q.index)})
            g = t.groupby("r9").sum().query("n >= 5")
            rows.append({"city": NAMES[s], "rule": name, "total": t.rule.sum() / t.true.sum(), "typical error": (g.rule / g.true - 1).abs().median()})
    t = pd.DataFrame(rows).pivot(index="city", columns="rule", values=["total", "typical error"]).reindex(columns=list(parts[0]), level=1)
    print(t.round(3).to_string(), "\naverage error\n", t["typical error"].mean().round(3).to_string())
    return {k: t[k].round(3).to_dict() for k in ("total", "typical error")}


def tokyo():
    q = measured(pd.read_parquet(raw("tyo") / "floor_features.parquet", columns=COLUMNS))
    work, n, out = q.cls.isin(WORK_CLASSES), q["count"], {}
    for name, k in (("all", n > 0), ("homes, 1-3 floors", ~work & (n <= 3)), ("homes, 4-14 floors", ~work & n.between(4, 14)), ("workplaces", work)):
        g = q[k]
        out[name] = {"buildings": len(g), "best for heights (Usui)": (g.height * g["count"]).sum() / (g["count"].astype(float)**2).sum(), "best for floor area (ours)": ratio(g)}
    print(pd.DataFrame(out).T.round(2).to_string())
    return pd.DataFrame(out).round(3).to_dict()


def new_york():
    f = pd.read_parquet(raw("nyc") / "floor_features.parquet", columns=COLUMNS)
    z = pd.read_parquet(DATA / "out_nyc" / "zoning_r9.parquet").query("lot > 3e4 and floor > 0")
    storeys = pd.read_parquet(raw("nyc") / "storeys.parquet").storeys.astype(float)
    q, f = measured(f), f[f.inside & f.r9.isin(z.index)]
    by_height = (f["count"] == 0) & (f.height > 0)
    site, out = pd.Series([h3.cell_to_parent(x, 8) for x in z.index], z.index), {}
    for name, v in rules(q, f).items():
        fl = storeys[f.index].where(~by_height, v).where(~(by_height & (f.cls == ONE_FLOOR)), 1)
        t = pd.DataFrame({"tool": (f.A * fl).groupby(f.r9).sum().reindex(z.index).fillna(0), "official": z.floor, "n": 1}).groupby(site).sum().query("n >= 5")
        top = t[t.official >= t.official.quantile(.9)]
        out[name] = {"total": t.tool.sum() / t.official.sum(), "densest tenth": top.tool.sum() / top.official.sum(),
                     "typical difference per 70 ha, same total": (t.tool / t.tool.sum() / (t.official / t.official.sum()) - 1).abs().median()}
    print(pd.DataFrame(out).T.round(3).to_string())
    return pd.DataFrame(out).round(3).to_dict()


def dutch():
    def read(folder, columns):
        d = pd.concat([x for x in map(pd.read_parquet, glob.glob(str(DATA / "raw" / folder / "*.parquet"))) if len(x)], ignore_index=True)
        return d[columns].drop_duplicates("identificatie")
    b = read("bag3d", ["identificatie", "b3_h_70p", "b3_h_maaiveld", "b3_bouwlagen", "b3_opp_grond", "cx", "cy"]).set_index("identificatie").apply(pd.to_numeric, errors="coerce")
    b["height"] = b.b3_h_70p - b.b3_h_maaiveld
    b.index = b.index.str.replace("NL.IMBAG.Pand.", "", regex=False)
    v = read("vbo", ["identificatie", "status", "oppervlakte", "gebruiksdoel", "pandidentificatie"])
    v = v[v.status.str.contains("in gebruik|Verbouw", case=False, na=False)].assign(m2=lambda d: pd.to_numeric(d.oppervlakte, errors="coerce"))
    v = v[v.m2.between(1, 100_000)]
    purpose, building = v.gebruiksdoel.astype(str), v.pandidentificatie.astype(str).str.split(",").str[0].str.strip()
    b["usable"] = v.groupby(building).m2.sum()
    b = b[(b.height > 1.5) & (b.b3_opp_grond > 0) & b.usable.notna()]
    share = lambda mask: v.m2.where(mask, 0).groupby(building).sum().reindex(b.index) / b.usable > .5
    home = share(purpose.str.contains("woonfunctie"))
    industry = share(purpose.str.startswith("industriefunctie")) & ~home
    m = pd.read_csv(HEIGHTS).query("set == 'nl'").set_index("use").metres_per_floor
    lon, lat = Transformer.from_crs("EPSG:28992", "EPSG:4326", always_xy=True).transform(b.cx.to_numpy(), b.cy.to_numpy())
    site, out = np.array([h3.latlng_to_cell(y, x, 8) for y, x in zip(lat, lon)]), {}
    floors = lambda homes, work, plant: np.maximum(1, b.height / np.select([home, industry], [homes, plant], work))
    before = b.b3_bouwlagen.where(b.b3_bouwlagen > 0, np.maximum(1, np.round(b.height / np.select([home, industry], [2.9, 6.], 3.6))))
    for name, fl in (("before", before), ("measured, industry 6 m", floors(m[HOMES], m[WORK], 6.)), ("measured, industry as workplaces", floors(m[HOMES], m[WORK], m[WORK]))):
        gross = b.b3_opp_grond * fl
        t = pd.DataFrame({"gross": gross, "usable": b.usable}).groupby(site).sum().query("usable > 70_000")
        r = np.log(t.usable / t.gross)
        part = lambda k: b.usable[k].sum() / gross[k].sum()
        out[name] = {"usable / gross": part(b.index), "homes": part(home), "industry": part(industry), "other": part(~home & ~industry),
                     "typical difference per 70 ha, same ratio": np.abs(np.exp(r - r.median()) - 1).median(), "spread": r.std()}
    print(pd.DataFrame(out).T.round(3).to_string())
    return pd.DataFrame(out).round(3).to_dict()


if __name__ == "__main__":
    part = sys.argv[1]
    (DATA / "out" / f"floor_height_{part}.json").write_text(json.dumps(globals()[part](), indent=1))
