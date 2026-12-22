"""What should count as a centre: activity, street centrality, stations, or density?

Every definition marks the same number of ~70 ha sites per city, with the same rule: top fifth of the city, and furthest above
its surroundings. They are compared on official centres, which none of them has seen (located by their main station):
London Plan 2021 metropolitan and international centres, Tokyo's centre and seven sub-centres, Seoul's downtowns and
metropolitan centres, Singapore's downtown, regional, sub-regional and fringe centres.
part "definitions"   share of official centres found; overlap between definitions
part "thresholds"    how much today's definition depends on its two cut-offs
Run: python3 checks/centre_definition.py      -> data/out/centre_definition.json
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import centres
import model as m
from config import DATA

OFFICIAL = {
    "london": ("ldn", ["Bromley South", "East Croydon", "Ealing Broadway", "Harrow-on-the-Hill", "Hounslow Central", "Ilford", "Kingston", "Romford",
                       "Stratford", "Sutton", "Uxbridge", "Wood Green", "Shepherd's Bush", "Canary Wharf", "Oxford Circus", "Knightsbridge"]),
    "tokyo": ("tyo", ["東京", "新宿", "渋谷", "池袋", "上野", "浅草", "錦糸町", "亀戸", "大崎", "国際展示場"]),
    "seoul": ("sel", ["시청", "강남", "여의도", "용산", "잠실", "마곡나루", "창동", "노원", "디지털미디어시티", "가산디지털단지", "대림", "청량리", "왕십리"]),
    "singapore": ("sgp", ["Raffles Place", "Woodlands", "Jurong East", "Tampines", "Bishan", "Serangoon", "Paya Lebar", "Newton", "Novena"]),
}


def official():
    rows = []
    for town, (key, names) in OFFICIAL.items():
        t = gpd.read_parquet(DATA / f"raw_{key}" / "overture_transit.parquet").to_crs(4326)
        t = t[t["mode"] != "bus"]
        for n in names:
            q = t[t.name.fillna("").str.match(rf"^{n}(역|駅|\b|$)")]
            q = q[~q.name.str.contains("North|East|West|International", regex=True)] if n in ("Woodlands", "Tampines", "Stratford") else q
            assert len(q), n
            rows.append((town, n, h3.latlng_to_cell(q.geometry.y.median(), q.geometry.x.median(), 8)))
    return pd.DataFrame(rows, columns=["city", "name", "r8"])


def signals():
    """Per site: each signal inside it and in its surroundings (0.6-1.4 km, outside the site)."""
    b = m.b
    net = pd.concat([pd.read_parquet(f / "station_network_r9.parquet") for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9")
    amenities, workplaces = centres.count_places()
    d = pd.DataFrame({"r9": b.r9, "r8": b.r8, "city": b.city, "amenities only": b.r9.map(amenities).fillna(0), "workplaces only": b.r9.map(workplaces).fillna(0),
                      "street centrality, walking (800 m)": b.integ_800, "junctions per hectare": b.node_density_800,
                      "near a train or metro": -np.log(b[["d_rail_m", "d_metro_m"]].min(axis=1).clip(100, 5000)),
                      "rail network centrality": b.r9.map(net.between_800).fillna(0), "lines and directions at stations": b.r9.map(net.directions_800).fillna(0),
                      "density itself": b.log_fsi})
    d["activity (today)"] = d["amenities only"] + d["workplaces only"]
    if "integ_4800" in b:
        d["street centrality, city (4.8 km)"] = b.integ_4800
    names = [c for c in d if c not in ("r9", "r8", "city")]
    row, v = {x: i for i, x in enumerate(d.r9)}, d[names].to_numpy(float)
    rows = []
    for s, g in d.groupby("r8"):
        near = set().union(*(h3.grid_disk(x, max(m.RINGS)) for x in g.r9)) - set(h3.cell_to_children(s, 9))
        near = [row[z] for z in near if z in row]
        rows.append((s, g.city.iloc[0], len(g), *np.nanmean(v[g.index], axis=0), *(np.nanmean(v[near], axis=0) if near else np.nanmean(v[g.index], axis=0))))
    t = pd.DataFrame(rows, columns=["r8", "city", "n", *names, *[f"{k}|around" for k in names]]).set_index("r8")
    return t[t.n >= 3], names


def mark(t, own, around, count, share=True):
    """Top fifth of the city on its own value, then the `count` sites per city furthest above their surroundings."""
    ok = own >= own.groupby(t.city).transform(lambda v: v.quantile(.8))
    gap = (own - around).where(ok)
    return gap.groupby(t.city).rank(ascending=False, method="first") <= t.city.map(count)


def found(flag, off):
    """Share of official centres whose site is marked, and whose site or a neighbour is marked."""
    on = set(flag.index[flag])
    return [float(np.mean([x in on for x in off.r8])), float(np.mean([bool(on & set(h3.grid_disk(x, 1))) for x in off.r8]))]


if __name__ == "__main__":
    t, names = signals()
    off = official()
    off = off[off.r8.isin(t.index)]
    s = centres.find_centres().reindex(t.index)
    count = s.centre.groupby(t.city).sum()
    logs = {k for k in names if "only" in k or "activity" in k or "lines" in k}
    level = {k: np.log(t[k] + .5) if k in logs else t[k] for k in names}
    around = {k: np.log(t[f"{k}|around"] + .5) if k in logs else t[f"{k}|around"] for k in names}
    z = lambda v: (v - v.groupby(t.city).transform("mean")) / v.groupby(t.city).transform("std")
    for new, pair in {"activity + street centrality": ("activity (today)", "street centrality, walking (800 m)"),
                      "activity + near a station": ("activity (today)", "near a train or metro")}.items():
        level[new], around[new] = (sum(z(d[k]) for k in pair) for d in (level, around))
    flags = {k: mark(t, level[k], around[k], count) for k in level}
    flags["today's exact rule"] = s.centre.fillna(False).astype(bool)
    out = {"official centres": off.groupby("city").size().to_dict(), "definitions": {}}
    any_site = pd.Series(np.random.default_rng(0).random(len(t)), index=t.index)
    flags["at random"] = any_site.groupby(t.city).rank() <= t.city.map(count)
    dens = np.exp(t["density itself"] - t["density itself|around"])
    print(len(off), out["official centres"], "sites marked in every definition:", int(count.sum()))
    for k, f in flags.items():
        a = found(f, off)
        same = float((f & flags["today's exact rule"]).sum() / f.sum())
        out["definitions"][k] = {"official centres marked": a[0], "marked, or next to": a[1], "by city": {c: found(f, g)[0] for c, g in off.groupby("city")},
                                 "also centres today": same, "density/surroundings": float(dens[f].median())}
        print(f"{k:40s} marked {a[0]:.0%} | or next to {a[1]:.0%} | also centres today {same:.0%} | density/surroundings {dens[f].median():.2f} |", {c: f"{found(f, g)[0]:.0%}" for c, g in off.groupby("city")})
    print("missed by today's rule:", off[~off.r8.map(flags["today's exact rule"])][["city", "name"]].values.tolist())
    out["thresholds"] = {}
    now = flags["today's exact rule"]
    for times in (1.5, 2, 2.5, 3):
        for top in (.7, .8, .9):
            f = ((s.activity + .5) / (s.around + .5) >= times) & (s.activity >= s.groupby("city").activity.transform(lambda v: v.quantile(top)))
            a = found(f, off)
            out["thresholds"][f"{times}x, top {1 - top:.0%}"] = r = {"share of sites": float(f.mean()), "official": a, "overlap with today": float((f & now).sum() / (f | now).sum()), "density/surroundings": float(dens[f].median())}
            print(f"{times}x, top {1 - top:.0%}: {r['share of sites']:.1%} of sites | official {a[0]:.0%} / {a[1]:.0%} | overlap {r['overlap with today']:.0%} | density/surroundings {r['density/surroundings']:.2f}")
    # the city's core is busy all around, so it cannot stand out from its surroundings: count the busiest sites as well
    out["or among the busiest"] = {}
    for top in (.02, .03, .05):
        busiest = s.activity >= s.groupby("city").activity.transform(lambda v: v.quantile(1 - top))
        f = now | busiest
        a = found(f, off)
        out["or among the busiest"][f"{top:.0%}"] = r = {"share of sites": float(f.mean()), "official": a, "density/surroundings": float(dens[f].median()), "by city": {c: found(f, g)[0] for c, g in off.groupby("city")}}
        print(f"today's rule, or busiest {top:.0%} of the city: {r['share of sites']:.1%} of sites | official {a[0]:.0%} / {a[1]:.0%} | density/surroundings {r['density/surroundings']:.2f} |", {k: f"{v:.0%}" for k, v in r["by city"].items()})
        last = off[~off.r8.map(f)][["city", "name"]].values.tolist()
    print("still missed at 5%:", last)
    (m.OUT / "centre_definition.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
