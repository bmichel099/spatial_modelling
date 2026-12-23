"""How much more GFA comes with being a centre, and how should a masterplan get it?

The premium and the bounds use the tree model (tree_model.py) as the flexible first step that double machine learning asks for; the
rule and what it is compared with use the tool's regression (model.py).

part "premium"   GFA of centres against comparable places that are not centres. Comparable = same city, location, density around,
                 public transport, streets and main roads. Double machine learning (Chernozhukov et al. 2018): both the
                 density and the chance of being a centre are first predicted from those conditions, on areas not used in the
                 fit, and the premium is what remains. Intervals: ~36 km2 areas drawn again (sites near each other are alike).
                 Then: how much of it the model already gives through the amenities entered; step or slope; who gets more
part "bounds"    more buildings also hold more shops. The same share of sites is marked by activity per hectare (flatters centres) and
                 by activity per m2 of floor area (punishes them, since dense sites then need more); the truth lies between
part "accuracy"  what perfect knowledge of the GFA of centres could add to accuracy at most; and the rule for a masterplan (GFA as an
                 ordinary place, plus the premium of the city if it is a centre) on areas not used to set the premium
part "plan"      what a masterplan would get: ordinary sites given the amenities per hectare of their city's centres, nothing else
                 changed; and how many amenities per hectare make a centre in each city
part "sizes"     the same centre tests on ~9, 70, 190 and 360 ha around the same points
part "rule"      after "premium" and "plan": writes centre_rule.csv, the amenities per hectare that make a plan a centre in each city, and
                 centre_premium_by_city.csv, the premium of each city. Since v2.1.1 a plan gets the one premium of the equation
                 (model.py) instead, so the second file only serves the checks that compare the two
Run (after centres.py and ceiling.py fit): python3 checks/centre_premium.py premium | bounds | accuracy | plan | sizes | rule
Output: data/out/centre_premium_<part>.json, centre_rule.csv, checks/centre_premium_by_city.csv
"""
import json
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import OUT


def table():
    t = pd.read_parquet(OUT / "ceiling_sites.parquet")
    t = t[(t.how == "areas") & (t["size"] == "70 ha")].set_index("site")
    c = pd.read_parquet(OUT / "centres.parquet").set_index("r8")
    t = t.join(c[["sub_centre", "core", "centre", "chance", "amenities", "activity"]])
    t["cls"] = np.digitize(t.chance, [.06, .2])                  # few, some or most of the conditions of a centre; .09 on average
    t["y"], t["y_amen"], t["y_ctx"] = np.log(t.obs / t["no amenities"]), np.log(t.obs / t.model), np.log(t.obs / t.surroundings)
    t["dens"], t["low"] = t.obs / t.area, t.ctx.groupby(t.city).rank(pct=True) <= .5
    return t


def premium(t, y="y", who=None, d=None, runs=400):
    """Premium in %, with a 95% range. who: only these centres (other centres are left out)."""
    d = t.centre.astype(float) if d is None else d
    if who is not None:
        keep = who | ~t.centre
        t, d = t[keep], d[keep]
    demean = lambda v: v - v.groupby(t.city).transform("mean")
    a, e = demean(t[y]), demean(d - t.chance if y != "y_ctx" else d)
    s = pd.DataFrame({"n": a * e, "d": e * e}).groupby(t.block).sum().to_numpy()
    rng = np.random.default_rng(0)
    draws = [np.divide(*s[rng.integers(0, len(s), len(s))].sum(axis=0)) for _ in range(runs)]
    return [round(100 * (np.exp(v) - 1), 1) for v in (s[:, 0].sum() / s[:, 1].sum(), *np.quantile(draws, [.025, .975]))]


def by_city(t, quiet=False):
    """Premium per city, pulled towards the average as far as its own data are uncertain (random effects, DerSimonian & Laird 1986)."""
    demean = lambda v: v - v.groupby(t.city).transform("mean")
    a, e, est = demean(t.y), demean(t.centre - t.chance), {}
    for k, i in t.groupby("city").groups.items():
        theta = (a[i] * e[i]).sum() / (e[i] ** 2).sum()
        score = (e[i] * (a[i] - theta * e[i])).groupby(t.block[i]).sum()
        est[k] = theta, np.sqrt((score ** 2).sum() * len(score) / (len(score) - 1)) / (e[i] ** 2).sum(), int(t.centre[i].sum())
    th, se, n = (np.array(v, float) for v in zip(*est.values()))
    w = 1 / se ** 2
    q = (w * (th - (w * th).sum() / w.sum()) ** 2).sum()
    tau2 = max(0, (q - len(th) + 1) / (w.sum() - (w ** 2).sum() / w.sum()))
    v = 1 / (se ** 2 + tau2)
    mean = (v * th).sum() / v.sum()
    pooled = mean + tau2 / (tau2 + se ** 2) * (th - mean)
    pc = lambda x: round(100 * (np.exp(x) - 1), 1)
    r = {k: {"own data": pc(th[j]), "range": [pc(th[j] - 1.96 * se[j]), pc(th[j] + 1.96 * se[j])], "pooled": pc(pooled[j]), "centres": int(n[j])} for j, k in enumerate(est)}
    if quiet:
        return r
    print(f"cities: average {pc(mean):+.1f}% [{pc(mean - 1.96 * v.sum() ** -.5):+.1f}, {pc(mean + 1.96 * v.sum() ** -.5):+.1f}], differences between cities: share not due to chance {max(0, 1 - (len(th) - 1) / q):.0%}, "
          f"a new city would fall in {pc(mean - 1.96 * tau2 ** .5):+.1f} to {pc(mean + 1.96 * tau2 ** .5):+.1f}%")
    print(pd.DataFrame(r).T.to_string())
    return r | {"average": pc(mean), "between cities (log points)": tau2 ** .5}


def part_premium():
    t, out = table(), {}
    say = lambda k, v, n: (out.__setitem__(k, {"premium": v, "n": int(n)}), print(f"{k:62s} {v[0]:+6.1f}%  [{v[1]:+.1f}, {v[2]:+.1f}]  n={int(n)}"))
    n = t.centre.sum()
    say("against the density around, nothing else compared", premium(t, "y_ctx"), n)
    say("against comparable places (premium of a centre)", premium(t), n)
    say("  of which not given by the amenities entered", premium(t, "y_amen"), n)
    for name, who in {"sub-centres": t.centre & ~t.core, "city cores": t.core, "in low-density surroundings": t.centre & t.low, "in dense surroundings": t.centre & ~t.low}.items():
        say(f"  {name}", premium(t, who=who), who.sum())
    d = pd.read_parquet(OUT / "model_cells.parquet", columns=["r9", "d_rail_m", "d_metro_m"])
    stops = d[["d_rail_m", "d_metro_m"]].min(axis=1).groupby([h3.cell_to_parent(x, 8) for x in d.r9]).min().reindex(t.index)
    new = pd.read_parquet(OUT / "ceiling_new.parquet").new.reindex(t.index).fillna(False).astype(bool)
    for name, use in {"among places with a train or metro within 800 m": stops <= 800, "among places without one": ~(stops <= 800),
                      "among neighbourhoods mostly built after 2000": new, "among older places": ~new}.items():
        say(f"  {name}", premium(t[use]), t.centre[use].sum())
    for k, name in enumerate(("conditions unlike a centre", "some conditions of a centre", "the conditions of a centre")):
        u = t[t.cls == k]
        say(f"  places with {name}", premium(u), u.centre.sum())
    out["by city"] = by_city(t)
    r = t.y[t.centre] - t.y.groupby(t.city).transform("mean")[t.centre]
    out["spread between centres, 10-90%"] = [round(100 * (np.exp(v) - 1)) for v in r.quantile([.1, .9])]
    print("single centres, 10-90%, against the expected density:", out["spread between centres, 10-90%"])
    # step or slope? Density above expectation by rank of amenities per hectare in the city, centres and others apart
    rank = t.amenities.groupby(t.city).rank(pct=True)
    y = t.y - t.y.groupby(t.city).transform("mean")
    band = pd.cut(rank, [0, .2, .4, .6, .7, .8, .85, .9, .95, .98, 1])
    g = pd.DataFrame({"y": y, "centre": t.centre, "band": band}).groupby(["band", "centre"], observed=True).y.agg(["mean", "size"]).unstack()
    out["slope"] = {str(k): {"others": round(100 * (np.exp(v["mean", False]) - 1), 1), "centres": None if not v.get(("size", True), 0) > 15 else round(100 * (np.exp(v["mean", True]) - 1), 1), "n centres": int(v.get(("size", True), 0) or 0)} for k, v in g.fillna(0).iterrows()}
    print("density above expectation by rank of amenities in the city:")
    for k, v in out["slope"].items():
        print("  ", k, v)
    return out


def part_bounds():
    import centres
    import model_v20 as m
    t, out = table(), {}
    c = pd.read_parquet(OUT / "centres.parquet").set_index("r8")
    dens = (m.b.gfa.groupby(m.b.r8).sum() / m.b.cell_area_m2.groupby(m.b.r8).sum()).reindex(c.index)
    share = c.groupby("city").centre.transform("mean")
    for name, v in {"busiest per hectare": c.activity, "busiest per floor area": c.activity / dens}.items():
        mark = v.groupby(c.city).rank(pct=True) > 1 - share
        u = t.assign(chance=centres.likelihood(mark, m.area_folds()).reindex(t.index))
        out[name] = {"premium": premium(u, d=mark.reindex(t.index).astype(float)), "also a centre": float(c.centre[mark].mean())}
        print(name, out[name], flush=True)
    return out


def part_accuracy():
    import model_v20 as m
    t, out, x = table(), {}, {k: m.terms(k) for k in (0, 8)}
    err = lambda p, i=slice(None): m.over_cities((np.exp(np.log(p) - np.log(t.obs)) - 1).abs()[i].groupby(t.city[i]).median())
    r2 = lambda p: m.over_cities({k: 1 - ((np.log(t.dens[i]) - np.log(p[i] / t.area[i])) ** 2).sum() / ((np.log(t.dens[i]) - np.log(t.dens[i]).mean()) ** 2).sum() for k, i in t.groupby("city").groups.items()})
    site = lambda p: m.sites(p, "70 ha").set_index("site").pred.reindex(t.index)
    ordinary = {0: x[0], 8: x[8].assign(centre=0.)}                                        # every site predicted as an ordinary place
    p = {"map": site(m.held_out(x, m.MAP, 8)), "unaware": site(m.held_out(x, [k for k in m.MASTERPLAN if k != "centre"], 8)),
         "one": site(m.held_out(x, m.MASTERPLAN, 8)), "ordinary": site(m.held_out(ordinary, m.MASTERPLAN, 8))}
    perfect = p["map"].where(~t.centre, t.obs)
    out = {"share of sites": float(t.centre.mean()), "share of GFA": float(t.obs[t.centre].sum() / t.obs.sum()), "typical error": err(p["map"]), "of centres": err(p["map"], t.centre), "of others": err(p["map"], ~t.centre),
           "r2": r2(p["map"]), "if every centre were predicted perfectly": [err(perfect), r2(perfect)],
           "centres, predicted / observed GFA": float(p["map"][t.centre].sum() / t.obs[t.centre].sum()), "same without amenities": float(p["unaware"][t.centre].sum() / t.obs[t.centre].sum()),
           "rank correlation of amenities with activity": float(np.mean([g.amenities.corr(g.activity, method="spearman") for _, g in t.groupby("city")]))}
    # the rule for a masterplan: amenities are not read; a centre gets the premium of its city, estimated on the other areas only
    premium_of = pd.Series(0., t.index)
    for k in t.fold.unique():
        i, r = t.fold == k, by_city(t[t.fold != k], quiet=True)
        premium_of[i] = np.log(1 + t.city[i].map(lambda c: r[c]["pooled"]) / 100)
    trees = np.log(t["no amenities"]) - premium_of * t.chance
    for name, v in {"not knowing that it is a centre": np.log(p["unaware"]), "the rule: ordinary place + premium of its city": np.log(p["ordinary"]) + premium_of * t.centre,
                    "one premium for all cities": np.log(p["one"]), "the rule with decision trees (v1.5)": trees + premium_of * t.centre, "amenities entered (the city map)": np.log(p["map"])}.items():
        v = np.exp(v + (np.log(t.obs) - v).groupby(t.city).transform("mean"))
        ratio = (v / t.obs)[t.centre]
        out[name] = {"typical error": err(v), "centres": err(v, t.centre), "r2": r2(v), "centres, predicted / observed GFA": float(v[t.centre].sum() / t.obs[t.centre].sum()),
                     "middle centre, predicted / observed": float(ratio.median()), "cities where centres are 10% or more off": int((ratio.groupby(t.city[t.centre]).median() - 1).abs().ge(.1).sum())}
    print(json.dumps(out, indent=1))
    return out


def part_plan():
    """The map version of the regression, given other amenities: why a plan's amenities are not simply entered."""
    import model_v20 as m
    b, t, w = m.b, table(), m.fit(m.terms(0), m.MAP)
    centre, around = b.r8.map(t.centre).fillna(False).to_numpy(bool), b.amen - b.dif8_amen
    typical = lambda v: v.where(centre).groupby(m.city).transform("median").to_numpy()
    changes = {"typical centre of the city": typical(b.amen), "as much above its surroundings as centres are": (around + typical(b.dif8_amen)).to_numpy(), "as its surroundings": around.to_numpy()}
    p = pd.DataFrame({"now": 0.} | {k: w["amenities"] * (v - b.amen) for k, v in changes.items()}, index=b.index)
    s = p.groupby(b.r8).mean().join(b.groupby("r8").agg(ha=("am_ha", "mean"))).join(t[["city", "centre", "low", "cls", "sub_centre", "core"]], how="inner")
    pc = lambda v: [round(100 * (np.exp(q) - 1), 1) for q in v.quantile([.5, .1, .9])]
    out, o = {}, s[~s.centre & (s.ha.groupby(s.city).rank(pct=True) < .8)]
    for k in list(changes)[:2]:
        out[f"ordinary site, amenities of a {k}" if "typical" in k else f"ordinary site, amenities {k}"] = pc(o[k] - o.now)
    c = s[s.centre]
    for name, g in {"real centres": c, "sub-centres": c[~c.core], "cores": c[c.core], "centres where few would be expected": c[c.cls == 0], "centres in low-density surroundings": c[c.low]}.items():
        out[f"{name}, now against amenities as their surroundings"] = pc(g.now - g["as its surroundings"])
    for k, v in out.items():
        print(f"{k:95s} {v[0]:+6.1f}%   (10-90%: {v[1]:+.0f} to {v[2]:+.0f})")
    ha = {k: {"typical centre": round(float(g.ha[g.centre].median()), 1), "sub-centre outside the core": round(float(g.ha[g.centre & ~g.core].median()), 1), "quietest tenth of centres": round(float(g.ha[g.centre].quantile(.1)), 1), "typical other place": round(float(g.ha[~g.centre].median()), 1)} for k, g in s.groupby("city")}
    print(pd.DataFrame(ha).T.to_string())
    return out | {"amenities per hectare": ha}


def part_sizes():
    import centres
    import model_v20 as m
    from centre_definition import official
    t = table()
    count = pd.read_parquet(OUT / "activity_r9.parquet").set_index("r9")
    inside, b = set(m.cells.r9), m.b
    all_sites = b.groupby("r8").city.first()
    disk = {k: [[x for x in h3.grid_disk(h3.cell_to_center_child(s, 9), k) if x in inside] for s in all_sites.index] for k in range(4)}
    fits = {k: centres.smoother(g.index) for k, g in all_sites.groupby(all_sites)}
    off, nl = official(), pd.read_parquet(OUT / "official_activity_nl.parquet").set_index("r9").official_m2.to_dict()
    r9 = pd.read_parquet(OUT / "ceiling_sites.parquet")
    r9 = r9[(r9.how == "areas") & (r9["size"] == "9 ha")].set_index("site")
    obs, exp = r9.obs.to_dict(), r9["no amenities"].to_dict()
    out = {}
    for what in ("activity", "amenities"):
        c = count[what].to_dict()
        for k, windows in disk.items():
            a = pd.Series([np.mean([c.get(x, 0) for x in w]) if w else 0. for w in windows], index=all_sites.index)
            size, flag = 3 * k * (k + 1) + 1, pd.Series(False, index=a.index)
            for name, g in all_sites.groupby(all_sites):
                v = np.array([c.get(x, 0) for x in m.cells.r9[m.cells.city == name]], float)
                rng = np.random.default_rng(0)
                chance = np.quantile([rng.permutation(v)[: size * (len(v) // size)].reshape(-1, size).mean(axis=1) for _ in range(30)], .99)
                flag[g.index] = (centres.above_surface(a[g.index].to_numpy(), fits[name]) > 1.64) | (a[g.index].to_numpy() > chance)
            y = pd.Series([np.log(sum(obs[x] for x in w if x in obs) / sum(exp[x] for x in w if x in obs)) if any(x in obs for x in w) else np.nan for w in windows], index=a.index)
            u = t.assign(y=y.reindex(t.index), d=flag.reindex(t.index).astype(float)).dropna(subset=["y"])
            chance_k = u.chance * u.d.groupby(u.city).transform("mean") / u.centre.groupby(u.city).transform("mean")
            on = [set(w) for w, f in zip(windows, flag) if f]
            covered = set().union(*on) if on else set()
            dutch = all_sites.isin(["amsterdam", "rotterdam", "den_haag", "utrecht"])
            floor = pd.Series([np.mean([nl.get(x, 0) for x in w]) if w else 0. for w in windows], index=a.index)[dutch]
            hit = floor[flag[dutch]].mean() / floor.mean()
            r = {"share of places": float(flag.mean()), "official centres inside a marked place": float(np.mean([h3.cell_to_center_child(x, 9) in covered for x in off.r8])),
                 "Dutch official floor area per ha, marked / average": float(hit), "premium": premium(u.assign(chance=chance_k), d=u.d)}
            out[f"{what}, {[9, 70, 190, 360][k]} ha"] = r
            print(f"{what:10s} {[9, 70, 190, 360][k]:4d} ha: {r['share of places']:.1%} marked | official centres {r['official centres inside a marked place']:.0%} | Dutch floor area x{hit:.1f} | premium {r['premium']}", flush=True)
    return out


FEWEST = .3                                          # amenities per hectare of an ordinary place: below, too few are mapped to compare a plan with


def part_rule():
    read = lambda p: json.loads((OUT / f"centre_premium_{p}.json").read_text())
    size, ha = read("premium")["by city"], read("plan")["amenities per hectare"]
    r = pd.DataFrame({k: {"amenities_per_ha": v["sub-centre outside the core"], "extra_gfa": round(size[k]["pooled"] / 100, 3), "ready": v["typical other place"] >= FEWEST} for k, v in ha.items()}).T.rename_axis("city")
    r.drop(columns="extra_gfa").to_csv(Path(__file__).resolve().parents[1] / "centre_rule.csv")
    r[["extra_gfa"]].to_csv(Path(__file__).with_name("centre_premium_by_city.csv"))
    print(r.to_string())
    return r.to_dict("index")


if __name__ == "__main__":
    part = sys.argv[1]
    res = {"premium": part_premium, "bounds": part_bounds, "accuracy": part_accuracy, "plan": part_plan, "sizes": part_sizes, "rule": part_rule}[part]()
    (OUT / f"centre_premium_{part}.json").write_text(json.dumps(res, indent=1))
