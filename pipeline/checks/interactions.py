"""Does the equation need interactions or more fixed effects? Tested on the causes-first equation with the variables of docs/right_variables.md.

part "fixed"    the effects with a separate level for every city (in use), every ~36 km2, ~5 km2 or ~70 ha area, or compared with the
                neighbours (in use for what differs between neighbours); and a placebo test: metros that opened after the buildings
                (Riyadh, Dhaka) cannot have caused them, so a sound method finds nothing there
part "level"    which local level to add when predicting an empty site: none, its surroundings (in use), its ~5 or ~36 km2 area
part "pairs"    every pair of variables multiplied, and every variable squared: direction, significance with the correction for many tests
                (Benjamini & Hochberg 1995), accuracy in areas and in cities not seen
part "together" the pairs that pass, all at once
part "station"  a closer look at the one that matters for a plan: does a station add more in a centre? By age of the metro, and with the strength of
                the centre (its activity) held constant
part "traits"   does an effect depend on the city: its size, average density, rail network, or how old it is? Judged by city, on cities not seen

Run (after right_variables.py position): python3 checks/interactions.py fixed | level | pairs | together | station | traits
Output: data/out/interactions_<part>.json. About a minute each.
"""
import json
import multiprocessing as mp
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations_with_replacement as pairs_of
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, t as student

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
warnings.filterwarnings("ignore")
from right_variables import S, race, show

LOCAL = ["rail, by reach", "tram stop", "stops within 800 m", "junction density"]
BROAD = ["minutes to main centre by car", "distance to secondary centre", "jobs within 15 min by car"]
CENTRE = ["centre"]
ALL = [*LOCAL, *CENTRE, *BROAD]
around = lambda names: [f"{k}, around" for k in names]
r = race()
m = r.m
b, city = m.b, m.city
# a typical change, to express every effect in % GFA
STEP = {"rail, by reach": m.near(400) * np.log1p(40), "tram stop": m.near(400) - m.near(5000), "stops within 800 m": np.log(9 / 5), "junction density": np.log(1.5),
        "centre": 1., "minutes to main centre by car": np.log(20 / 30), "distance to secondary centre": np.log(3 / 5), "jobs within 15 min by car": np.log(2)}
percent = lambda v: round(float(100 * np.expm1(v)), 1)


def keep(extra=None):
    """Only the columns of the equation, plus new ones: name -> (values, has surroundings of its own)."""
    cols = [*ALL, *around(LOCAL), S]
    x = {v: r.x[v][:, [r.at[k] for k in cols]] for v in r.x}
    names = list(cols)
    for k, (v, local) in (extra or {}).items():
        v = v - pd.Series(v).groupby(city).transform("mean").to_numpy()
        names += [k, f"{k}, around"] if local else [k]
        for view, a in r.near.items():
            x[view] = np.column_stack([x[view], v, np.where(np.diff(a.indptr) > 0, a @ v, v)] if local else [x[view], v])
    average = pd.DataFrame(x[0]).groupby(city).transform("mean").to_numpy()
    r.x = {v: z - average for v, z in x.items()}
    r.names, r.at = names, {k: i for i, k in enumerate(names)}
    r.sums()


# ---------------------------------------------------------------- fixed effects

def estimate(names, group, rows=slice(None)):
    """Least squares with one level per group; standard errors clustered on ~36 km2 areas."""
    z = pd.DataFrame(np.column_stack([r.x[0][:, [r.at[k] for k in names]], r.y])[rows])
    z = (z - z.groupby(np.asarray(group)[rows]).transform("mean")).to_numpy()
    use = np.flatnonzero(z[:, :-1].std(axis=0) > 1e-6)
    X, y = z[:, use], z[:, -1]
    bread = np.linalg.pinv(X.T @ X)
    w = bread @ (X.T @ y)
    g = pd.DataFrame(X * (y - X @ w)[:, None]).groupby(b.r6.to_numpy()[rows]).sum().to_numpy()
    se = np.sqrt(np.diag(bread @ (g.T @ g) @ bread))
    return pd.DataFrame({"w": w, "se": se}, [names[i] for i in use])


def fixed():
    keep()
    groups = {"city": city, "36 km2": (pd.Series(city) + b.r6).to_numpy(), "5 km2": (pd.Series(city) + b.r7).to_numpy(), "70 ha": (pd.Series(city) + b.r8).to_numpy()}
    near = [*LOCAL, *CENTRE, *around(LOCAL), S]
    ways = {"one level per city": (ALL, "city"), "one level per ~36 km2": (ALL, "36 km2"), "one level per ~5 km2": (ALL, "5 km2"), "one level per ~70 ha": ([k for k in ALL if k != "centre"], "70 ha"),
            "against the neighbours (in use)": (near, "city"), "against the neighbours + one level per ~36 km2": (near, "36 km2")}
    after, later = np.isin(city, ["riyadh", "dhaka"]), np.isin(city, ["bangkok", "kuala_lumpur", "singapore", "manila", "cairo", "dubai", "istanbul"])
    who = {"placebo: opened after the buildings": after, "opened 1984-2009": later, "older systems": ~after & ~later}
    out = {}
    for name, (names, g) in ways.items():
        e = estimate(names, groups[g])
        out[name] = {"effects": {k: [percent(e.w[k] * STEP[k]), *sorted(percent((e.w[k] + q * e.se[k]) * STEP[k]) for q in (-1.96, 1.96))] for k in ALL if k in e.index}}
        z = {q: estimate(names, groups[g], i).loc["rail, by reach"] for q, i in who.items()}
        out[name]["station, by age of the metro"] = {q: [percent(v.w * STEP["rail, by reach"]), *(percent((v.w + s * v.se) * STEP["rail, by reach"]) for s in (-1.96, 1.96))] for q, v in z.items()}
        print(name, json.dumps(out[name]), flush=True)
    x = pd.DataFrame(r.x[0][:, [r.at[k] for k in ALL]], columns=ALL)
    left = {g: ((x - x.groupby(v).transform("mean")).var() / x.var()).round(2).to_dict() for g, v in groups.items() if g != "city"}
    out["share of the differences inside a city that is left inside an area"] = left
    print(pd.DataFrame(left).to_string())
    return out


def level():
    """The causes predict; then a local level is added: how much denser other places nearby are than their own causes justify."""
    keep()
    site, out, base = b.r8.to_numpy(), {}, None
    j = [r.at[k] for k in ALL]
    def area(res):
        c = pd.DataFrame({"a": (pd.Series(city) + b[res]).to_numpy(), "s": (pd.Series(city) + site).to_numpy()})
        return lambda v: ((t := pd.Series(v)).groupby(c.a).transform("sum") - t.groupby(c.s).transform("sum")).to_numpy() / np.maximum(c.groupby("a").a.transform("size") - c.groupby("s").s.transform("size"), 1).to_numpy()
    ways = {"none": [], "surroundings, 0.6-1.4 km (in use)": [(lambda v: r.near[0] @ v, lambda v: r.near[8] @ v)], "the rest of its ~5 km2 area": [(area("r7"),) * 2], "the rest of its ~36 km2 area": [(area("r6"),) * 2]}
    ways["surroundings and ~36 km2 area"] = ways["surroundings, 0.6-1.4 km (in use)"] + ways["the rest of its ~36 km2 area"]
    for name, parts in ways.items():
        res, loss, share = {}, {}, []
        for how, f in r.folds.items():
            p = np.zeros(len(b))
            for k in np.unique(f):
                i = f == k
                w = r.weights(r.gram[how, k], LOCAL, BROAD, CENTRE)
                cause = r.x[0][:, [r.at[q] for q in w.index]] @ w.to_numpy()
                missed = r.y - cause
                p[i] = cause[i]
                if parts:
                    fit, use = np.column_stack([a(missed) for a, _ in parts]), np.column_stack([a(missed) for _, a in parts])
                    q = np.linalg.lstsq(fit[~i], missed[~i], rcond=None)[0]
                    p[i] += use[i] @ q
                    share.append(q)
            res[how], loss[how] = r.score(p)
        base = loss if "in use" in name else base
        out[name] = res | {"weight": np.mean(share, axis=0).round(2).tolist() if share else []}
        out[name]["loss"] = loss
    for v in out.values():
        loss = v.pop("loss")
        for how in r.folds:
            v[how]["t against the one in use"] = r.better(loss[how], base[how])
    for k, v in out.items():
        print(f"{k:40s}", json.dumps(v, default=lambda z: round(float(z), 3)), flush=True)
    return out


# ---------------------------------------------------------------- interactions

def value(k):
    return r.x[0][:, r.at[k]]


def products():
    z = {}
    for u, v in pairs_of(ALL, 2):
        if u == v == "centre":
            continue
        z[f"{u} x {v}" if u != v else f"{u}, squared"] = (value(u) * value(v), not (u in BROAD and v in BROAD), u, v)
    return z


def groups_with(names, all_products):
    """The equation with some products added."""
    return LOCAL + [k for k in names if all_products[k][1]], BROAD + [k for k in names if not all_products[k][1]], CENTRE


def one(job):
    name, u, v, is_local, base = job
    eq = (LOCAL + [name] * is_local, BROAD + [name] * (not is_local), CENTRE)
    res, _ = r.test(*eq, base)
    e, w = r.effect(*eq, name), r.weights(r.full, *eq)
    q = lambda k: [m.over_cities(pd.Series(value(k)).groupby(city).quantile(p)) for p in (.1, .9)] if k != "centre" else [0 - value(k).mean(), 1 - value(k).mean()]
    main, other = (u, v) if u in [*LOCAL, *CENTRE] or v in BROAD else (v, u)          # read as: the effect of the first where the second is low and high
    lo, hi = q(other)
    d = 2 if u == v else 1
    e |= {"of": main, "where low / high": other, "effect where low": percent((w[main] + d * w[name] * lo) * STEP[main]), "effect where high": percent((w[main] + d * w[name] * hi) * STEP[main])}
    return name, {"accuracy": res} | e


def run(jobs):
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        return dict(ex.map(one, jobs))


def pairs():
    keep()
    z = products()
    keep({k: v[:2] for k, v in z.items()})
    base, loss = r.test(LOCAL, BROAD, CENTRE)
    show("without interactions", base)
    out = run([(k, u, v, loc, loss) for k, (_, loc, u, v) in z.items()])
    t = pd.DataFrame({k: {"t": v["t"], "same": v["same direction"], "vif": v["vif"], "of": v["of"], "where": v["where low / high"], "low": v["effect where low"], "high": v["effect where high"],
                          **{f"t {q}": a["t"] for q, a in v["accuracy"].items()}, **{f"r2 {q}": a["r2"] for q, a in v["accuracy"].items()}} for k, v in out.items()}).T
    p = 2 * norm.sf(t.t.astype(float).abs())
    order = np.argsort(p)
    t["significant"] = False
    ok = np.flatnonzero(p[order] <= .05 * np.arange(1, len(p) + 1) / len(p))
    t.iloc[order[: ok.max() + 1] if len(ok) else [], t.columns.get_loc("significant")] = True
    share = t.same.map(lambda s: int(s.split("/")[0]) / int(s.split("/")[1]))
    t["passes"] = t.significant & (share >= .75) & (t["t causes, areas"] > 2) & (t["t causes, cities"] > 2) & (t["t all, areas"] > -2) & (t["t all, cities"] > -2)
    show_t = t.copy()
    for c in show_t.columns[show_t.columns.str.startswith(("t", "r2", "vif"))]:
        show_t[c] = show_t[c].astype(float).round(3 if c.startswith("r2") else 1)
    print(show_t.sort_values("t causes, areas", ascending=False).to_string())
    print("significant after the correction:", int(t.significant.sum()), "of", len(t), "| pass everything:", list(t.index[t.passes]))
    return {"base": base, "pairs": json.loads(t.to_json(orient="index")), "accuracy": {k: v["accuracy"] for k, v in out.items()}}


def together():
    passed = [k for k, v in json.loads((m.OUT / "interactions_pairs.json").read_text())["pairs"].items() if v["passes"]]
    keep()
    z = products()
    keep({k: v[:2] for k, v in z.items()})
    base, loss = r.test(LOCAL, BROAD, CENTRE)
    out = {"without interactions": base}
    show("without interactions", base)
    sets = {"all that pass": passed} | {f"only {k}": [k] for k in passed} | {"all 35 pairs and squares": list(z)}
    for name, names in sets.items():
        eq = groups_with(names, z)
        out[name], _ = r.test(*eq, loss)
        show(name[:52], out[name])
        if len(names) < 9 and names:
            e = {k: r.effect(*eq, k) for k in names}
            print("     ", {k: (round(v["t"], 1), v["same direction"]) for k, v in e.items()}, flush=True)
            out[name]["effects"] = e
    return out


def station():
    name = "rail, by reach x centre"
    act = b.r8.map(pd.read_parquet(m.OUT / "centres.parquet").set_index("r8").activity)
    act = np.log(act.fillna(0) + .5).to_numpy()
    keep({name: (value("rail, by reach") * value("centre"), True), "activity": (act, True)})
    after, later = np.isin(city, ["riyadh", "dhaka"]), np.isin(city, ["bangkok", "kuala_lumpur", "singapore", "manila", "cairo", "dubai", "istanbul"])
    who = {"all cities": np.ones(len(b), bool), "placebo: opened after the buildings": after, "opened 1984-2009": later, "older systems": ~after & ~later}
    c, out = value("centre"), {}
    lo, hi = c[c < c.mean()].mean(), c[c > .5].mean()
    for how, more in {"the equation": [], "+ activity of the place": ["activity", "activity, around"]}.items():
        for g, i in who.items():
            e = estimate([*LOCAL, *CENTRE, name, *around([*LOCAL, name]), S, *more], city, i)
            z = STEP["rail, by reach"]
            out[f"{how} | {g}"] = {"station outside a centre": percent((e.w["rail, by reach"] + lo * e.w[name]) * z), "station in a centre": percent((e.w["rail, by reach"] + hi * e.w[name]) * z),
                                   "t of the difference": round(float(e.w[name] / e.se[name]), 1), "centres with a station within 800 m": int((i & (c > .5) & (np.minimum(b.d_rail_m, b.d_metro_m) < 800)).sum())}
            print(f"{how} | {g}", out[f"{how} | {g}"], flush=True)
    return out


def traits():
    """Every variable multiplied by a trait of its city. Few cities, so judged with one value per city set (clustered) and on cities not seen."""
    keep()
    sets = pd.Series(city).map(m.SET_OF).to_numpy()
    c75 = pd.concat([pd.read_parquet(f / "causes_r9.parquet", columns=["r9", "built_1975"]) for f in m.FOLDERS.values()]).drop_duplicates("r9").set_index("r9").built_1975.reindex(b.r9).to_numpy()
    by = lambda v: pd.Series(v).groupby(city).transform("mean").to_numpy()
    lone = np.minimum(b.d_rail_m, b.d_metro_m)
    trait = {"size of the city": np.log(by(np.ones(len(b))) * pd.Series(1., b.index).groupby(city).transform("sum").to_numpy()), "average density": by(m.y), "share within 800 m of a station": by((lone < 800).astype(float)), "built over in 1975": by(np.nan_to_num(c75))}
    scale = lambda v: (v - np.mean(u := np.unique(v))) / np.std(u)
    z = {f"{k} x {q}": (value(k) * scale(v), k not in BROAD, k, q) for k in ALL for q, v in trait.items()}
    keep({k: v[:2] for k, v in z.items()})
    base, loss = r.test(LOCAL, BROAD, CENTRE)
    out = {}
    for name, (_, loc, k, q) in z.items():
        eq = (LOCAL + [name] * loc, BROAD + [name] * (not loc), CENTRE)
        res, _ = r.test(*eq, loss)
        w = r.weights(r.full, *eq)
        names = [*eq[0], *CENTRE, *around(eq[0]), S] if loc else eq[1]
        y = r.y if loc else r.y - r.x[0][:, [r.at[a] for a in [*LOCAL, *CENTRE]]] @ w[[*LOCAL, *CENTRE]].to_numpy()
        X = r.x[0][:, [r.at[a] for a in names]]
        e, bread = y - X @ np.linalg.lstsq(X, y, rcond=None)[0], np.linalg.pinv(X.T @ X)
        g = pd.DataFrame(X * e[:, None]).groupby(sets).sum().to_numpy()
        n = len(g)
        t = float(w[name] / np.sqrt((bread @ (g.T @ g) @ bread)[names.index(name)][names.index(name)] * n / (n - 1)))
        out[name] = {"t": t, "p": float(2 * student.sf(abs(t), n - 1)), "effect, low": percent((w[k] - w[name]) * STEP[k]), "effect, high": percent((w[k] + w[name]) * STEP[k]), "accuracy": res}
    t = pd.DataFrame({k: {a: v[a] for a in ("t", "p", "effect, low", "effect, high")} | {f"t {q}": v["accuracy"][q]["t"] for q in v["accuracy"]} for k, v in out.items()}).T.sort_values("p")
    ok = np.flatnonzero(t.p.to_numpy() <= .05 * np.arange(1, len(t) + 1) / len(t))
    print(t.round(3).to_string(), "\nsignificant after the correction:", list(t.index[: ok.max() + 1]) if len(ok) else "none")
    return out


if __name__ == "__main__":
    part = sys.argv[1]
    (m.OUT / f"interactions_{part}.json").write_text(json.dumps(globals()[part](), indent=1, default=float))
