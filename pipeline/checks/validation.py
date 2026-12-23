"""Does the published accuracy hold up, and where is the model weak? Empty ~70 ha sites, average over cities, areas not seen.

folds     other random divisions into training and test areas
gap       a 1.4 km gap between training and test areas, so no training hexagon has a test hexagon in its surroundings
          (Roberts et al. 2017, https://doi.org/10.1111/ecog.02881)
weights   every city counts equally in training, whatever its size; and the four Dutch cities left out
drivers   the model without one cause, or one group of causes, at a time
trees     the same variables in a flexible model (LightGBM), which finds curves and interactions by itself; with the causes alone (also
          in cities not seen), and with all
kinds     accuracy near the centre and at the edge, in centres, in dense and sparse places; observed against predicted difference from the
          surroundings
centres   the rule for a masterplan: a site is predicted as an ordinary place, and a centre gets the premium of its own city
          (centre_rule.csv) instead of the average weight; and whether a premium per city measured inside the equation does better

Run: python3 checks/validation.py folds | gap | weights | drivers | trees_causes | trees_all | trees_new_cities | kinds | centres     -> data/out/validation_<part>.json
About a minute each, the trees three.
"""
import json
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m
from base import OUT, RINGS, SET_OF, accuracy, area_folds, b, city, over_cities, sites, y

SIZE, VIEW = "70 ha", 8
x = {v: m.table(v) for v in (0, VIEW)}


def report(name, p):
    a = accuracy(p, SIZE)
    print(f"{name:46s} typical error {a['mean']['median_error']:.3f} | R2 {a['mean']['r2']:.3f} | fairness {a['fairness']:.2f}", flush=True)
    return {"typical_error": a["mean"]["median_error"], "r2": a["mean"]["r2"], "fairness": a["fairness"]}


def test(name, sums=None, folds=None, leave=()):
    p = m.held_out(x, m.Sums(x[0]) if sums is None else sums, VIEW, folds, leave)
    return {"all": report(name, p.sum(axis=1)), "causes alone": report(f"   {name}, causes alone", p[m.CAUSES].sum(axis=1))}


def folds():
    sums = m.Sums(x[0])
    return {f"division {s}": test(f"division into areas {s}", sums, area_folds(s)) for s in range(5)}


def gap():
    fold, p = area_folds(), []
    for k in np.unique(fold):
        test_rows = fold == k
        ring = set().union(*(h3.grid_disk(c, max(RINGS)) for c in b.r9[test_rows]))
        train = ~test_rows & ~b.r9.isin(ring).to_numpy()
        p.append(m.parts(x[VIEW][test_rows], m.solve(m.Sums(x[0], train).within())))
    return {"published division": test("published division"), "with a 1.4 km gap": report("with a 1.4 km gap", pd.concat(p).sort_index().sum(axis=1))}


def weights():
    sums, fold, out = m.Sums(x[0]), area_folds(), {}
    of_area = pd.Series(fold).groupby([city, b.r6]).first()[list(zip(sums.city, sums.r6))].to_numpy()
    size, region = pd.Series(sums.n).groupby(sums.city).transform("sum").to_numpy(), pd.Series(sums.city).map(SET_OF)
    ways = {"every hexagon weighs the same (the tool)": np.ones(len(sums.n)), "every city weighs the same": 1 / size, "without the Dutch cities": (region != "nl").to_numpy(float)}
    for how, w in ways.items():
        p = pd.concat([m.parts(x[VIEW][fold == k], m.solve(sums.within(w * (of_area != k)))) for k in np.unique(fold)]).sort_index()
        out[how] = report(how, p.sum(axis=1)) | {"effects": {k: round(100 * float(np.expm1(v * m.CHANGE[k][1])), 1) for k, v in m.solve(sums.within(w)).items()}}
    print(pd.DataFrame({k: v["effects"] for k, v in out.items()}).to_string())
    return out


def drivers():
    sums = m.Sums(x[0])
    drop = {"nothing": []} | {k: [k] for k in m.CAUSES} | {g.lower() + " (group)": v for g, v in m.GROUPS.items() if len(v) > 1}
    return {f"without {k}": test(f"without {k}", sums, leave=v) for k, v in drop.items()}


def trees(which, cities=False):
    """How much do curves and interactions add? The equation against a plain regression and flexible trees, both fitted straight on density,
    which predicts better but credits a station with its place in the city; and trees fitted on what the equation leaves."""
    import lightgbm as lgb
    from tree_model import TREES
    fold = pd.factorize(pd.Series(city).map(SET_OF))[0] % 6 if cities else area_folds()             # six groups of whole cities
    sums, flat = m.Sums(x[0]), {v: t.rename(columns=lambda k: k.replace(",", "")) for v, t in x.items()}
    of_area = pd.Series(fold).groupby([city, b.r6]).first()[list(zip(sums.city, sums.r6))].to_numpy()
    names = [k.replace(",", "") for k in (m.CAUSES if which == "causes" else [*m.CAUSES, *m.AROUND])]
    of_part = lambda p: p[m.CAUSES].sum(axis=1) if which == "causes" else p.sum(axis=1)
    grow = lambda rows, target: lgb.LGBMRegressor(**TREES, n_jobs=2).fit(flat[0].loc[rows, names], target)
    pairs = lambda t: np.column_stack([t[names]] + [t[j] * t[k] for i, j in enumerate(m.CAUSES) for k in m.CAUSES[i:] if not j == k == "centre"])
    pairs = {v: pairs(t) for v, t in flat.items()}
    curves = lambda rows, target: lgb.LGBMRegressor(**TREES | dict(num_leaves=2, n_estimators=1500, learning_rate=.06), n_jobs=2).fit(flat[0].loc[rows, names], target)
    p = {k: np.zeros(len(b)) for k in ("the equation", "plain regression", "plain regression with 35 pairs and squares", "a free curve per variable", "trees", "the equation, then trees on the rest")}
    for k in np.unique(fold):
        i, w = fold == k, m.solve(sums.within(of_area != k))
        p["the equation"][i] = of_part(m.parts(x[VIEW][i], w))
        X = flat[0].loc[~i, names]
        p["plain regression"][i] = flat[VIEW].loc[i, names] @ np.linalg.lstsq(X, x[0].density[~i], rcond=None)[0]
        p["plain regression with 35 pairs and squares"][i] = pairs[VIEW][i] @ np.linalg.lstsq(pairs[0][~i] - pairs[0][~i].mean(axis=0), x[0].density[~i], rcond=None)[0]
        p["a free curve per variable"][i] = curves(~i, x[0].density[~i]).predict(flat[VIEW].loc[i, names])
        p["trees"][i] = grow(~i, x[0].density[~i]).predict(flat[VIEW].loc[i, names])
        p["the equation, then trees on the rest"][i] = p["the equation"][i] + grow(~i, x[0].density[~i] - of_part(m.parts(x[0][~i], w))).predict(flat[VIEW].loc[i, names])
    return {k: report(f"{which}{', new cities' if cities else ''}: {k}", v) for k, v in p.items()}


def trees_causes():
    return trees("causes")


def trees_all():
    return trees("all")


def trees_new_cities():
    return trees("causes", cities=True)


def kinds():
    out = {}
    p = m.held_out(x, m.Sums(x[0]), VIEW)
    s = sites(p.sum(axis=1), SIZE)
    s["error"], dens, ctx = (s.pred / s.obs - 1).abs(), s.obs / s.area, np.exp(s.ctx)
    rank = lambda v: v.groupby(s.city).rank(pct=True)
    minutes = rank(s.site.map(b.groupby("r8").t_main.mean()))
    centre = s.site.map(pd.read_parquet(OUT / "centres.parquet").set_index("r8").centre).astype(bool)
    groups = {"nearest third to the main centre": minutes <= 1 / 3, "middle third": (minutes > 1 / 3) & (minutes <= 2 / 3), "furthest third": minutes > 2 / 3, "centres": centre, "other places": ~centre,
              "densest tenth": rank(dens) > .9, "least dense tenth": rank(dens) <= .1, "1.5 times denser than the surroundings, or more": dens / ctx > 1.5}
    for name, i in groups.items():
        out[name] = {"typical error": over_cities(s.error[i].groupby(s.city[i]).median()), "middle site, predicted / observed": over_cities((s.pred / s.obs)[i].groupby(s.city[i]).median()),
                     "GFA, predicted / observed": over_cities(s.pred[i].groupby(s.city[i]).sum() / s.obs[i].groupby(s.city[i]).sum()), "sites": int(i.sum())}
        print(f"{name:50s}", {k: round(v, 2) for k, v in out[name].items()})
    lp, lo = np.log(s.pred / s.area) - s.ctx, np.log(dens) - s.ctx
    t = s.groupby(pd.qcut(lp, [0, .1, .25, .5, .75, .9, .95, .99, 1])).apply(lambda g: pd.Series({"sites": len(g), "predicted x surroundings": np.exp(lp[g.index].median()), "observed x surroundings": np.exp(lo[g.index].median()), "observed / predicted GFA": g.obs.sum() / g.pred.sum()})).round(2)
    print(t.to_string())
    return out | {"difference from the surroundings": t.reset_index(drop=True).to_dict("records")}


def premiums(sums, keep, draws):
    """The effect of being a centre between neighbours, for each city by itself, then pulled towards the average of all cities as far as the
    city's own figure is uncertain (redrawing its ~36 km2 areas)."""
    names, rng, own, var = [k for k in m.CAUSES if k not in m.BROAD], np.random.default_rng(0), {}, {}

    def effect(times):
        g = sums.within(times)
        has = [k for k in names if g.loc[k, k] > 1e-6]
        return np.nan if g.loc["centre", "centre"] < 1e-3 else m.least_squares(g, m.DENSITY, [*has, *(f"{k}, around" for k in has if k in m.LOCAL), "density, around"])["centre"]

    for c in np.unique(sums.city):
        areas = np.flatnonzero((sums.city == c) & keep)
        times = lambda drawn: np.bincount(areas[drawn], minlength=len(keep)).astype(float)
        own[c] = effect(times(np.arange(len(areas))))
        var[c] = np.nanvar([effect(times(rng.integers(len(areas), size=len(areas)))) for _ in range(draws)])
    own, var = pd.Series(own), pd.Series(var)
    between = max(1e-6, own.var() - var.mean())
    mean = (own / (var + between)).sum() / (1 / (var + between)).sum()
    return (own / var + mean / between) / (1 / var + 1 / between)


def centres():
    fold, sums, inside = area_folds(), m.Sums(x[0]), pd.Series(0., index=b.index)
    of_area = pd.Series(fold).groupby([city, b.r6]).first()[list(zip(sums.city, sums.r6))].to_numpy()
    for k in np.unique(fold):
        inside[fold == k] = pd.Series(city)[fold == k].map(premiums(sums, of_area != k, 60)).to_numpy()
    own = np.log1p(pd.read_csv(Path(m.__file__).with_name("centre_rule.csv"), index_col=0).extra_gfa)
    p = m.held_out(x, sums, VIEW)
    is_centre = m.OWN.centre.to_numpy()
    ways = {"every centre gets the average weight (the map)": p.sum(axis=1), "the premium of its own city (a masterplan)": p.drop(columns="centre").sum(axis=1) + is_centre * pd.Series(city).map(own).to_numpy(),
            "a premium per city, measured inside the equation": p.drop(columns="centre").sum(axis=1) + is_centre * inside,
            "not knowing that it is a centre": m.held_out(x, sums, VIEW, leave=["centre"]).sum(axis=1)}
    out = {}
    for name, v in ways.items():
        s = sites(v, SIZE)
        c, r = s.site.map(pd.Series(is_centre).groupby(b.r8).first()) > 0, s.pred / s.obs
        middle = r[c].groupby(s.city[c]).median()
        out[name] = report(name, v) | {"error in centres": over_cities((r - 1).abs()[c].groupby(s.city[c]).median()), "middle centre, predicted / observed": over_cities(middle),
                                       "GFA of all centres, predicted / observed": over_cities(s.pred[c].groupby(s.city[c]).sum() / s.obs[c].groupby(s.city[c]).sum()), "cities where centres are 10% or more off": int((middle - 1).abs().ge(.1).sum())}
        print("   ", {k: round(q, 3) for k, q in out[name].items()})
    out["premium by city, inside the equation"] = np.expm1(premiums(sums, np.ones(len(sums.n), bool), 200)).round(3).to_dict()
    print("   premium by city, inside the equation", out["premium by city, inside the equation"])
    return out


if __name__ == "__main__":
    for part in sys.argv[1:]:
        res = globals()[part]()
        (OUT / f"validation_{part}.json").write_text(json.dumps(res, indent=1, default=float))
