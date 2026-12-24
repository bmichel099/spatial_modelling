"""Hyderabad and Jakarta, two cities that played no part in the height model, and whose metros opened after most of their buildings.
What is tested and how every result is read was written first: docs/two_new_cities.md. The model is not fitted with them.

get CODE   everything the model needs to know about a city, with the same steps as for every other city (run_city.sh, run_model.sh)
rehearse   the timing test on made-up floors: real streets, stations and centres, and effects that we choose. How often does it give each answer?
           Uses no height of the two cities
scores     both cities predicted by the present height model (height_coefficients.csv), as cities it has never met
timing     the timing test of height_timing.py with four cities whose metro opened after the buildings, every city shown, and its answer
later      what was looked at after the result, to understand it. It decides nothing
picture    the extra floors near a metro station in every city -> docs/images/metro_floors_by_city.png

The two cities are not in config.py, so that the live model, the floor model and the map stay as they are: this script adds them for its own runs
only. Their floors come from the floor model as it is. Nothing is learned from them.

Run from pipeline/:  python3 checks/two_new_cities.py get hyd      (about 20 minutes a city)      -> data/raw_hyd, data/out_hyd
                     python3 checks/two_new_cities.py rehearse | scores | timing | later | picture    -> data/out/two_new_cities_<part>.csv ("later" only prints)
"""
import itertools
import json
import runpy
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PIPELINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PIPELINE), str(Path(__file__).resolve().parent)]

import config
from metro_candidates import CANDIDATES, RADIUS_KM, use

ADDED = ["hyd", "jkt"]
# main centres: the published prime location of Jakarta; the two office districts of Hyderabad, entered by hand (place names of OpenStreetMap)
CENTRES = {"hyd": {"HITEC City": (78.383454, 17.450806), "Financial District": (78.338635, 17.412983)}, "jkt": {"prime location 51_1": (106.82154, -6.2138)}}
for _k in ADDED:
    _c = CANDIDATES[_k]
    config.SETS[_k] = dict(crs=_c["crs"], cities={_k: {"name": _c["name"], "centre": _c["centre"], "max_radius_km": RADIUS_KM}}, bbox=_c["bbox"])


# ---------------------------------------------------------------- the usual steps

BEFORE_FLOORS = ["s04_network", "s05_main_roads", "s06_car_access", "s07_amenities", "s08_buildings", "building_parts", "google_heights", "s09_floor_inputs", "height_map"]
STEPS = [*BEFORE_FLOORS, "floors", "s11_observed_gfa", "s12_drivers", "terrain", "earlier land", "centres"]   # study area, streets and stations: metro_candidates.py


def floor_model():
    """s10_floor_model.py with the five models as they are, and with metres per floor and factor of the two cities in files of their own."""
    import s10_floor_model as f
    f.HEIGHTS, f.MODELS = config.DATA / "floor_models_new_cities/floor_heights.csv", config.DATA / "floor_models_new_cities"
    return f


def floors(code):
    """Floors of every building, by the rules of s10: metres per floor measured in the city as far as it is precise, one factor if at least 1,000
    recorded buildings can be used, else Google height / 4 m where Google covers the city."""
    present, models = pd.read_csv(PIPELINE / "floor_heights.csv"), config.DATA / "floor_models"
    f = floor_model()
    f.MODELS.mkdir(exist_ok=True)
    for k in range(f.FOLDS):
        shutil.copy(models / f"{k}.txt", f.MODELS)
    q, rows = f.measured(pd.read_parquet(f.raw(code) / "floor_features.parquet")), []
    for what, g in ((f.HOMES, q[~q.cls.isin(config.WORK_CLASSES)]), (f.WORK, q[q.cls.isin(config.WORK_CLASSES)])):
        own, se = f.own_figure(g)
        every = pd.concat([present[present.use == what][["own", "se"]], pd.DataFrame({"own": [own], "se": [se]})], ignore_index=True)
        rows.append([code, f.NAMES[code], what, len(g), own, se, f.combine(every.own, every.se).iloc[-1]])
    others = pd.read_csv(f.HEIGHTS) if f.HEIGHTS.exists() else present
    pd.concat([others[others.set != code], pd.DataFrame(rows, columns=present.columns)]).to_csv(f.HEIGHTS, index=False)
    at = f.MODELS / "factor.json"
    factor = json.loads((at if at.exists() else models / "factor.json").read_text())
    factor.pop(code, None)
    known = f.usable(f.load(code))
    if len(known) >= f.FEWEST:
        import lightgbm as lgb
        s = known.sample(min(len(known), 100_000), random_state=1)
        estimated = np.mean([f.floors(lgb.Booster(model_file=f.MODELS / f"{k}.txt"), s) for k in range(f.FOLDS)], axis=0)
        factor[code] = float((s.A * s.known).sum() / (s.A * estimated).sum())
    at.write_text(json.dumps(factor, indent=1))
    print(code, "recorded buildings that can be used", len(known), "| factor", factor.get(code), flush=True)
    f.predict(code)


def centres(code):
    """Minutes by car to the main centres above and to the historic centre, as in main_centres.py."""
    import main_centres as mc
    rows = [{"lies_in": code, "id": k, "rank": i + 1, "lon": x, "lat": y, "used": True} for i, (k, (x, y)) in enumerate(CENTRES[code].items())]
    mc.LIST = config.OUT / "main_centres.csv"
    pd.DataFrame(rows).to_csv(mc.LIST, index=False)
    mc.minutes()


def get(code, steps=STEPS):
    use(code)
    for step in steps:
        print("==", CANDIDATES[code]["name"], step, flush=True)
        if step == "floors":
            floors(code)
        elif step == "terrain":
            import terrain_airports
            terrain_airports.main(code)
        elif step == "earlier land":
            import causes
            causes.prepare()
        elif step == "centres":
            centres(code)
        else:
            if step == "s11_observed_gfa":
                floor_model()                                                                         # its metres per floor
            sys.argv = [step, code]
            runpy.run_path(str(PIPELINE / f"{step}.py"), run_name="__main__")


# ---------------------------------------------------------------- the timing test

NEW = ["ruh", "dac", *ADDED]                                                                          # metro opened after the buildings
FEW = ["bkk", "cai", "ist", "kl", "mnl", "nbo", "scl"]                                                # other cities with less than a fifth of their floors recorded
METRO, TRAIN, RAIL, EARLIER = "metro station", "train station", "rail station", ["built over in 1975", "built over in 2000"]
FLOORS, WORDS = "average floors", ["as large", "clearly smaller", "not clear"]


def closeness(stations, places):
    """How close every place is to its best station: on foot, times the log of the number of stations it reaches, as in the model."""
    from model import WALK, near
    from scipy.spatial import cKDTree
    d, j = cKDTree(stations[["x", "y"]]).query(places[["x", "y"]], k=np.arange(1, min(8, len(stations)) + 1))
    return (near(WALK * d) * np.log1p(stations.reach.to_numpy()[j])).max(axis=1)


class Timing:
    """The effect of a station in every city alone, by version of the test. It is a weighted sum of the logs of the floors of its places, so the weights are
    worked out once, and the same weights serve real and made-up floors. A station is at 400 m and reaches 40 others."""

    def __init__(self):
        import model_height as mh
        from metro_candidates import stations
        self.mh, b = mh, mh.b
        self.step, self.names, self.part = mh.CHANGE[RAIL][1], mh.NAMES, [np.flatnonzero(mh.sets == k) for k in mh.NAMES]
        own = mh.OWN.assign(**{METRO: 0., TRAIN: 0.})
        for k, i in zip(self.names, self.part):
            st = stations(k)
            for name, q in ((METRO, st[st.metro]), (TRAIN, st[~st.metro])):
                if len(q):
                    own.loc[i, name] = closeness(q, b.loc[i])
        land = mh.read("causes_r9.parquet", "r9").reindex(b.r9)
        self.own = own.assign(**{k: land[k.replace(" over in ", "_")].to_numpy() for k in EARLIER})
        minutes, others = mh.DRIVERS[0], [k for k in mh.NEARBY if k != RAIL]
        historic, apart = self.own.assign(**{minutes: mh.PRESENT[minutes]}), [minutes, METRO, TRAIN, *others]
        old, first = self.own.assign(**{minutes: np.where(mh.sets == "hyd", historic[minutes], self.own[minutes])}), [k for k in others if k != "slope"]
        # the versions that decide, all reading the metro; the first also with every gap divided by its error
        self.versions = {"the height model, metro and trains apart": (apart, self.own, METRO), "access to jobs instead of minutes": ([mh.JOBS, *apart[1:]], self.own, METRO),
                         "historic centres in every city": (apart, historic, METRO), "land built over earlier held constant": (apart + EARLIER, self.own, METRO)}
        self.deciding = [*self.versions, "gap divided by its error"]
        # shown beside them, and the versions of the first test word for word: its equation, and all rail stations in four of the five
        self.versions |= {"historic centre in Hyderabad only": (apart, old, METRO), "older railway stations": (apart, self.own, TRAIN), "all rail stations together": (mh.DRIVERS, self.own, RAIL),
                          "first test: all rail stations": ([minutes, RAIL, *first], historic, RAIL), "first test: access to jobs": ([mh.JOBS, RAIL, *first], historic, RAIL),
                          "first test: metro alone": ([minutes, METRO, TRAIN, *first], historic, METRO), "first test: land built over earlier": ([minutes, RAIL, *first, *EARLIER], historic, RAIL)}
        self.first = [*(v for v in self.versions if v.startswith("first test")), "first test: gap divided by its error"]
        self.designs, self.weights, self.left = {}, {}, {}
        for v, (drivers, own, key) in self.versions.items():
            X, j = mh.design(drivers, own=own), drivers.index(key)
            self.designs[v], self.weights[v] = (X, drivers), [self.row(X[i], j) for i in self.part]
        for v in (self.deciding[0], self.first[0], "older railway stations"):                         # the versions that get an error
            self.left[v] = [self.without_areas(self.designs[v][0][i], self.versions[v][0].index(self.versions[v][2]), i) for i in self.part]

    def row(self, X, j):
        """Weights of the places of a city in the effect of driver j; none if the city has no such station."""
        xx = X.T @ X
        has = np.flatnonzero(np.diag(xx) > 1e-6)
        return X[:, has] @ np.linalg.pinv(xx[np.ix_(has, has)])[:, np.flatnonzero(has == j)[0]] * self.step if j in has else None

    def without_areas(self, X, j, i):
        """The same weights when one area of ~36 km2 is left out, one row per area."""
        town, area, out = self.mh.city[i], self.mh.b.r6.to_numpy()[i], []
        for g in pd.unique(pd.Series(town + area)):
            keep = town + area != g
            Z = pd.DataFrame(X[keep])
            w = self.row((Z - Z.groupby(town[keep]).transform("mean")).to_numpy(), j) if keep.any() else None
            if w is not None:
                out.append(np.zeros(len(i)))
                out[-1][keep] = w
        return np.array(out)

    def effects(self, y, version):
        """Effect in every city, in logs. y: logs of the outcome, one column per draw."""
        return np.array([np.full(y.shape[1], np.nan) if w is None else w @ y[i] for w, i in zip(self.weights[version], self.part)]).T

    def errors(self, y, version=None):
        """Standard errors of the effect in every city: one area of ~36 km2 left out at a time."""
        out, version = np.full((y.shape[1], len(self.names)), np.nan), version or self.deciding[0]
        for k, (i, w, left) in enumerate(zip(self.part, self.weights[version], self.left[version])):
            if w is not None:
                G = len(left)
                out[:, k] = np.sqrt((G - 1) / G * ((left @ y[i] - w @ y[i]) ** 2).sum(0))
        return out


def reading(own, names, se=None, new=NEW, among=None, fresh=ADDED):
    """The words of docs/two_new_cities.md, section 4, for every draw (row) of the effects of the cities (columns): by our rule, and by the brief word for word.
    new: the cities whose metro opened after the buildings; among: all cities of the comparison; fresh: the ones never seen before, which must be smaller on their own as well."""
    use = [k for k, c in enumerate(names) if (among is None or c in among) and not np.isnan(own[:, k]).all()]
    v, names = own[:, use], [names[k] for k in use]
    at = lambda who: [names.index(c) for c in who if c in names]
    n, groups = len(at(new)), np.array(list(itertools.combinations(range(len(names)), len(at(new)))))
    k, of, mine = len(names) - n, len(groups), np.flatnonzero((groups == sorted(at(new))).all(1))[0]
    member, low = np.zeros((len(names), of)), np.zeros(len(v), int)
    member[groups, np.arange(of)[:, None]] = 1
    for rows in np.array_split(np.arange(len(v)), 1 + len(v) * of // 4_000_000):
        part, total = v[rows] @ member, v[rows].sum(1, keepdims=True)
        gap = part / n - (total - part) / k
        if se is not None:
            q = se[rows][:, use] ** 2
            gap /= np.sqrt(q @ member / n ** 2 + (q.sum(1, keepdims=True) - q @ member) / k ** 2)
        low[rows] = (gap <= gap[:, [mine]] + 1e-12).sum(1)
    average = lambda who: v[:, at(who)].mean(1)
    four, rest, few = average(new), average([c for c in names if c not in new]), average([c for c in FEW if c not in new])
    brief = (low / of < .05) & (four <= .75 * few) & (average(fresh) < rest if fresh else True)
    ours = brief & (average(fresh) <= .75 * few if fresh else True)
    word = lambda smaller: np.where(four >= .75 * rest, WORDS[0], np.where(smaller, WORDS[1], WORDS[2]))
    return pd.DataFrame({"new": four, "others": rest, "few recorded floors": few, "groups as low": low, "of": of, "word": word(ours), "word by the brief": word(brief)})


def words(t, own, se, versions, **how):
    """The word of every version (columns) for every draw (rows), by our rule and by the brief word for word. own: effects per version; se: errors of the first of
    these versions, which the last one divides the gap by."""
    q = {v: reading(own[v], t.names.tolist(), **how) for v in versions[:-1]} | {versions[-1]: reading(own[versions[0]], t.names.tolist(), se, **how)}
    return [pd.DataFrame({v: r[k] for v, r in q.items()}) for k in ("word", "word by the brief")]


def agree(q):
    """The word of all versions if they say the same, else "not clear"."""
    return np.where(q.eq(q.iloc[:, 0], axis=0).all(axis=1), q.iloc[:, 0], WORDS[2])


def gap(own, names, new, among=None):
    """The new cities against the others in %, with its 95% range: one effect per city and t with K - 2, as in height_timing.py (Donald and Lang 2007)."""
    from scipy.stats import t as student
    v = pd.Series(own, names).dropna()
    v = v if among is None else v[v.index.isin(among)]
    a, r = v[v.index.isin(new)], v[~v.index.isin(new)]
    n, k = len(a), len(r)
    reach = student.ppf(.975, n + k - 2) * np.sqrt((n * a.var(ddof=0) + k * r.var(ddof=0)) / (n + k - 2) * (1 / n + 1 / k))
    return 100 * np.expm1([a.mean() - r.mean(), a.mean() - r.mean() - reach, a.mean() - r.mean() + reach])


def made_up(t, rounds, seed=0):
    """Logs of average floors with no station effect at all: what the other drivers go with, plus hidden causes with the size and the pattern in space of the real
    errors (height_simulation.py). Everything comes from the 21 city sets of the model; the two new cities get errors as large as in the cities with few recorded floors."""
    import height_simulation as hs
    mh, known = t.mh, ~np.isin(t.mh.sets, ADDED)
    X, drivers = t.designs[t.deciding[0]]
    beta = mh.solve(*(q.sum(0) for q in mh.sums(X, mh.Y[:, [0]], known)))[:, 0]
    error = np.where(known, mh.Y[:, 0] - X @ beta, 0)
    beta[[drivers.index(METRO), drivers.index(TRAIN)]] = 0
    every, hs.part = hs.part, [i for k, i in zip(t.names, t.part) if k not in ADDED]
    hidden = hs.Hidden(error)
    size = dict(zip([k for k in t.names if k not in ADDED], hidden.sd))
    hs.part, hidden.at = every, []
    for i in every:
        p = ((hs.xy_km[i] - hs.xy_km[i].min(0)) / hs.GRID).round().astype(int)
        hidden.at.append((p, p.max(0) + 1))
    hidden.sd = np.array([size.get(k, np.mean([size[c] for c in FEW])) for k in t.names])
    rng = np.random.default_rng(seed)
    return np.column_stack([X @ beta + hidden.draw(rng) for _ in range(rounds)])


def rehearse(rounds=400, spreads=10):
    """How often would the test give each answer, if we knew the truth? Two starting points: nothing seen yet, and the 21 city sets as the first test saw them, so
    that only the two new cities are open. Every round of made-up floors serves "spreads" draws of how much the effect differs between cities."""
    t, rng = Timing(), np.random.default_rng(1)
    names, first = list(t.names), pd.read_csv(config.DATA / "out/height_timing_after.csv").query("version == 'metro and train stations apart' and outcome == 'floors' and effect == effect").set_index("place")
    y, X = made_up(t, rounds), t.designs[t.deciding[0]][0]
    base, se = {v: np.repeat(t.effects(y, v), spreads, 0) for v in t.versions}, {v: np.repeat(t.errors(y, v), spreads, 0) for v in t.left}
    old = [k for k in names if k in first.index and k not in NEW]

    def random_effects(q):
        w = 1 / q.se ** 2
        Q, c = (w * (q.effect - (w * q.effect).sum() / w.sum()) ** 2).sum(), w.sum() - (w ** 2).sum() / w.sum()
        return q.effect.mean(), np.sqrt(max(0, (Q - len(q) + 1) / c))
    mean, tau = random_effects(first.loc[old])
    print(f"elsewhere {len(old)} city sets, {100 * np.expm1(mean):+.1f}% at a metro station, real spread between cities {tau:.3f} | error expected in the new cities",
          dict(zip(ADDED, se[t.deciding[0]][:, [names.index(k) for k in ADDED]].mean(0).round(3).tolist())))
    # a true effect of a metro or a train station shows in a version as much as its column does there
    shows = {v: [t.effects(X[:, [j]], v)[0] / t.step for j in (1, 2)] for v in t.versions}
    few, part, out = np.array([k in FEW for k in names]), np.array([k in NEW for k in names]), []
    seen = np.array([first.effect.get(k, np.nan) if k not in ADDED else np.nan for k in names])
    flat = np.where(few | part, first.effect[[k for k in FEW if k in first.index]].mean(), first.effect[[k for k in old if k not in FEW]].mean())      # estimated floors flatten differences
    for truth, share, middle in (("as much as elsewhere", 1, mean), ("as much as elsewhere, but flattened by estimated floors", 1, flat), ("half as much", .5, mean), ("nothing", 0, mean)):
        size = (rounds * spreads, len(names))
        metro, train = np.where(part, share, 1) * middle + tau * rng.standard_normal(size), mean + tau * rng.standard_normal(size)
        for start in ("nothing seen yet", "the 21 as seen in the first test"):
            own = {v: base[v] + metro * m + train * r for v, (m, r) in shows.items()}
            if start != "nothing seen yet":
                own = {v: np.where(np.isnan(seen), o, seen) if t.versions[v][2] == METRO else o for v, o in own.items()}
            ours, brief = words(t, own, se[t.deciding[0]], t.deciding)
            alone = words(t, own, se[t.deciding[0]], t.deciding, new=ADDED, among=[k for k in names if k not in ("ruh", "dac")], fresh=[])[0]
            rows = {"the rule: all five versions agree": agree(ours), "first version only": ours.iloc[:, 0], "the brief word for word: all five agree": agree(brief), "the two new cities alone: all five agree": agree(alone)}
            if start == "nothing seen yet":                                                           # all rail stations in four of its five versions; what was seen of them is not repeated here
                rows["the first test's own rule"] = agree(words(t, own, se[t.first[0]], t.first)[1])
            out += [{"start": start, "in the four cities a metro station really goes with": truth, "rule": k, **{w: 100 * (np.asarray(q) == w).mean() for w in WORDS}} for k, q in rows.items()]
    out = pd.DataFrame(out)
    print("\nHOW OFTEN THE TEST GIVES EACH ANSWER, in %\n" + out.round(1).to_string(index=False))
    out.to_csv(config.DATA / "out/two_new_cities_rehearsal.csv", index=False, float_format="%.5g")


# ---------------------------------------------------------------- results

def recorded_share(code):
    """Share of the floor area whose floors are recorded on the map, in %; the rest is estimated."""
    at = config.DATA / f"raw_{code}"
    f = pd.read_parquet(at / "floor_features.parquet", columns=["A", "inside"]).join(pd.read_parquet(at / "storeys.parquet"))[lambda d: d.inside]
    gfa = f.A * f.storeys
    return 100 * gfa[f.src.isin(["parts", "floors", "height"])].sum() / gfa.sum()


def scores():
    """The present model in two cities it has never met, by the rules of docs/height_validation.md: sites of 70 ha, against the city average and distance alone."""
    import model_height as mh
    from base import r2
    known, D = ~np.isin(mh.sets, ADDED), mh.DRIVERS
    stored = pd.read_csv(PIPELINE / "height_coefficients.csv").dropna(subset=["where"]).set_index(["outcome", "where", "driver"]).coefficient
    order = [("in place", k) for k in D] + [(w, k) for w in ("surroundings", "wider area") for k in mh.NEARBY]
    beta = np.array([[stored[o, w, k] for o in mh.OUTCOMES] for w, k in order])
    again = mh.fit(*mh.sums(mh.design(), mh.Y, known))[0]
    print(f"weights as fitted on the 24 cities; the same fit now gives them within {np.abs(beta - again).max():.1e} | recorded floors, % of floor area", {k: round(recorded_share(k), 1) for k in ADDED})
    limits = pd.read_csv(PIPELINE / "height_ranges.csv").query("size == '70 ha' and used").set_index(["outcome", "expected floors"])[["low", "high"]]
    AREA, average, out = "floor area per usable land", np.ones((len(mh.b), len(mh.OUTCOMES))), []
    for centre, own in {"main centres": mh.OWN, "historic centre": mh.PRESENT}.items():
        rules = {"height model": mh.expected(mh.design(own=own), beta), "distance alone": mh.expected(mh.design(D[:1], own=own), mh.fit(*mh.sums(mh.design(D[:1]), mh.Y, known))[0]), "city average": tuple(average.T)}
        for rule, (floors, cover, tall) in rules.items():
            t, o, p, _ = mh.places("70 ha", floors, cover, tall)
            o[AREA], p[AREA] = o[mh.FLOORS] * o[mh.COVER], p[mh.FLOORS] * p[mh.COVER]
            third = np.ceil(3 * p[mh.FLOORS].groupby(t.city).rank(pct=True)).clip(1, 3).map({1: "low", 2: "middle", 3: "high"})
            for k in (*mh.OUTCOMES, AREA):
                for c in ADDED:
                    i = t.city == c
                    x, y = np.log(p[k][i]), np.log(o[k][i])
                    row = {"city": CANDIDATES[c]["name"], "centre": centre, "outcome": k, "rule": rule, "sites": int(i.sum()), "typical error %": 100 * (np.exp(x - y) - 1).abs().median(), "R2": r2(y, x)}
                    if rule == "height model":
                        low, high = (third[i].map(limits.loc[k][w]) for w in ("low", "high"))
                        row |= {"slope": np.cov(x, y)[0, 1] / x.var(), "inside the range %": 100 * (o[k][i] / p[k][i]).between(low, high).mean()}
                    out.append(row)
    out = pd.DataFrame(out)
    t = out[out.rule == "height model"].drop(columns="rule").set_index(["city", "centre", "outcome"])
    for rule in ("distance alone", "city average"):
        t[f"error, {rule}"] = out[out.rule == rule].set_index(["city", "centre", "outcome"])["typical error %"]
    t["fails"] = [", ".join(w for w, bad in {"no better than the average": r["typical error %"] >= r["error, city average"], "explains under 10%": r.R2 < .1, "range too narrow": r["inside the range %"] < 65}.items() if bad) for _, r in t.iterrows()]
    print("\nTWO CITIES THE MODEL HAS NEVER MET\n" + t.round(2).to_string())
    out.to_csv(config.DATA / "out/two_new_cities_scores.csv", index=False, float_format="%.6g")


def remains(t):
    """With the land built over in 1975 and 2000 held constant, does the metro effect over the 21 city sets of the model keep three quarters of its size, and does its range exclude zero?"""
    from scipy.stats import t as student
    mh, known, got = t.mh, ~np.isin(t.mh.sets, ADDED), []
    for v in (t.deciding[0], "land built over earlier held constant"):
        X, drivers = t.designs[v]
        beta, se, _ = mh.fit(*mh.sums(X, mh.Y[:, [0]], known))
        got.append((beta[1, 0] * t.step, se[1, 0] * t.step * student.ppf(.975, len(t.names) - len(ADDED) - 1)))
    (before, _), (after, reach) = got
    return before, after, reach, after >= .75 * before and after > reach


def timing():
    """Every city, the comparison in every version, and the answer. Average floors decide; coverage of usable land and floor area are for information."""
    from scipy.stats import t as student
    t, percent = Timing(), lambda v: 100 * np.expm1(v)
    names, mh, main, old = list(t.names), t.mh, t.deciding[0], t.first[0]
    groups = {"four cities": {}, "the two new cities": dict(new=ADDED, among=[c for c in names if c not in ("ruh", "dac")], fresh=[]),
              "Riyadh and Dhaka": dict(new=["ruh", "dac"], among=[c for c in names if c not in ADDED], fresh=[])}
    each, read = [], []
    for outcome, y in {FLOORS: mh.Y[:, [0]], mh.COVER: mh.Y[:, [2]], "floor area": mh.within(np.log(mh.b[["gfa"]].div(mh.b.cell_area_m2, axis=0)))}.items():      # floor area per hexagon, as in the first test
        own, se = {v: t.effects(y, v) for v in t.versions}, {v: t.errors(y, v) for v in t.left}
        limit = lambda v, side: percent(own[v][0] + side * student.ppf(.975, np.maximum([len(a) for a in t.left[v]], 2) - 1) * se[v][0])
        each.append(pd.DataFrame({"outcome": outcome, "city": names, "error (log)": se[main][0]} | {v: percent(q[0]) for v, q in own.items()}
                                 | {f"{v}: {side}": limit(v, k) for v in (main, "older railway stations") for side, k in (("low", -1), ("high", 1))}))
        for v in [*t.deciding, *t.first, *(k for k in t.versions if k not in t.deciding + t.first)]:
            base, by_error = {t.deciding[-1]: (main, se[main]), t.first[-1]: (old, se[old])}.get(v, (v, None))
            for g, how in groups.items():
                r = reading(own[base], names, by_error, **how).iloc[0].to_dict()
                wide = gap(own[base][0], names, how.get("new", NEW), how.get("among"))
                read.append({"outcome": outcome, "version": v, "cities": g} | {k: percent(r[k]) for k in ("new", "others", "few recorded floors")} | dict(zip(["gap", "gap low", "gap high"], wide)) | {k: r[k] for k in ("groups as low", "of", "word", "word by the brief")})
    each, read = pd.concat(each), pd.DataFrame(read)
    each.to_csv(config.DATA / "out/two_new_cities_timing.csv", index=False, float_format="%.6g")
    read.to_csv(config.DATA / "out/two_new_cities_reading.csv", index=False, float_format="%.6g")
    order = [*NEW, *sorted(set(names) - set(NEW), key=lambda k: (k not in FEW, k))]
    print("A STATION AT 400 m THAT REACHES 40 OTHERS, average floors, every city, in %\n" + each[each.outcome == FLOORS].drop(columns=["outcome", "error (log)"]).set_index("city").loc[order].round(1).T.to_string())
    print("\nTHE COMPARISON, in %\n" + read.round(1).to_string(index=False))
    before, after, reach, stays = remains(t)
    print(f"\nDOES IT REMAIN? metro stations, 21 city sets of the model: {percent(before):+.1f}% -> {percent(after):+.1f}% ({percent(after - reach):+.1f} to {percent(after + reach):+.1f}) with earlier land held constant, {100 * after / before:.0f}% left: {stays}")
    means = {WORDS[0]: "(a) a new station gets no credit", WORDS[1]: "(b) the credit stays, and the test supports it" if stays else "(c) not settled, the credit stays", WORDS[2]: "(c) not settled, the credit stays"}
    for rule, versions, g, k in [("THE ANSWER", t.deciding, "four cities", "word"), ("the brief word for word", t.deciding, "four cities", "word by the brief"), ("the first test's own rule", t.first, "four cities", "word by the brief"),
                                 ("the two new cities alone", t.deciding, "the two new cities", "word"), ("Riyadh and Dhaka alone", t.deciding, "Riyadh and Dhaka", "word")]:
        said = read[(read.outcome == FLOORS) & (read.cities == g)].set_index("version")[k].loc[versions]
        word = said.iloc[0] if said.nunique() == 1 else WORDS[2]
        print(f"{rule}: {', '.join(said)} -> {word}" + (f" -> {means[word]}" if "alone" not in rule else ""))


def later():
    """Looked at after the result. It decides nothing: does one city make the answer, does one part of a city make its figure, what stood near the new stations
    before, and which stations of Jakarta go with the extra floors?"""
    import geopandas as gpd
    from metro_candidates import stations
    from scipy.spatial import cKDTree
    from scipy.stats import t as student
    t, percent = Timing(), lambda v: 100 * np.expm1(v)
    mh, b, names, main, y = t.mh, t.mh.b, list(t.names), t.deciding[0], t.mh.Y[:, 0]
    own = pd.Series(t.effects(y[:, None], main)[0], names).dropna()
    place = own.rank()
    groups = np.array([sum(g) for g in itertools.combinations(place, len(NEW))])
    print(f"place among the {len(own)} cities, 1 = fewest extra floors: {place[NEW].astype(int).to_dict()} | groups of four with places as low: {(groups <= place[NEW].sum()).sum()} of {len(groups)}")
    each, se = {v: t.effects(y[:, None], v) for v in t.versions}, t.errors(y[:, None])
    for c in NEW:
        how = dict(new=[k for k in NEW if k != c], among=[k for k in names if k != c], fresh=[k for k in ADDED if k != c])
        q, (said, _) = reading(each[main], names, **how).iloc[0], words(t, each, se, t.deciding, **how)
        print(f"without {c}: {percent(q.new):+.1f}% against {percent(q.others):+.1f}%, {q['groups as low']} of {q.of} groups of three as low | the five versions: {', '.join(said.iloc[0])}")
    for c in ADDED:
        k = names.index(c)
        left = percent(t.left[main][k] @ y[t.part[k]])
        print(f"{c}: {percent(own[c]):+.1f}%, without any one area of ~36 km2 {left.min():+.1f} to {left.max():+.1f}%")
    land = t.effects(100 * mh.within(mh.read("causes_r9.parquet", "r9").reindex(b.r9)[["built_1975", "built_2000"]].reset_index(drop=True)), main)
    land = pd.DataFrame(land.T, names, ["built over in 1975", "in 2000"]).dropna()
    print("\nland near a metro station against the land next door, in percentage points\n" + pd.concat([land.loc[NEW], land.drop(NEW).mean().rename("the others").to_frame().T]).round(1).to_string())
    i, st = t.part[names.index("jkt")], stations("jkt")
    line = gpd.read_parquet(config.DATA / "raw_jkt/overture_transit.parquet").query("`class` == 'subway_station'").geometry
    line = st.metro & (cKDTree(np.c_[line.x, line.y]).query(st[["x", "y"]])[0] <= 100)
    kinds = {"metro line": st[line], "light rail and airport train": st[st.metro & ~line]}
    drivers = [mh.DRIVERS[0], *kinds, TRAIN, *(k for k in mh.NEARBY if k != RAIL)]
    X = mh.design(drivers, own=t.own.assign(**{k: pd.Series(closeness(q, b.loc[i]), i).reindex(b.index, fill_value=0) for k, q in kinds.items()}))[i]
    floors = lambda use: b.gfa[i][use].sum() / b.foot[i][use].sum()
    print(f"\nJakarta by kind of new station; average floors in the whole study area {floors(slice(None)):.1f}")
    for k, q in kinds.items():
        effect, left = t.row(X, drivers.index(k)) @ y[i], t.without_areas(X, drivers.index(k), i) @ y[i]
        reach = student.ppf(.975, len(left) - 1) * np.sqrt((len(left) - 1) / len(left) * ((left - effect) ** 2).sum())
        print(f"{k}, {len(q)} stations: {percent(effect):+.1f}% ({percent(effect - reach):+.1f} to {percent(effect + reach):+.1f}) | average floors within 500 m {floors(cKDTree(q[['x', 'y']]).query(b.loc[i, ['x', 'y']])[0] < 500):.1f}")


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from PIL import Image
    plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 13})
    v, name = "the height model, metro and trains apart", {k: next(iter(q["cities"].values()))["name"] for k, q in config.SETS.items()} | {"nl": "Dutch cities (4)"}
    t = pd.read_csv(config.DATA / "out/two_new_cities_timing.csv").query("outcome == @FLOORS").set_index("city")[[v, f"{v}: low", f"{v}: high"]].dropna().sort_values(v)
    others = pd.read_csv(config.DATA / "out/two_new_cities_reading.csv").query("outcome == @FLOORS and version == @v and cities == 'the two new cities'").others.iloc[0]
    blue, orange, grey, ink, soft, low, high = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666", -38, 125
    colour = dict.fromkeys(ADDED, blue) | dict.fromkeys(["ruh", "dac"], orange)
    fig, ax = plt.subplots(figsize=(8, 10.9), dpi=200)
    for y, (c, (mid, a, z)) in enumerate(t.iterrows()):
        k = colour.get(c, grey)
        ax.plot([max(a, low), min(z, high)], [y, y], color=k, lw=2.2, solid_capstyle="round", alpha=1 if c in colour else .75)
        for beyond, at, sign in ((a < low, low, "<"), (z > high, high, ">")):
            if beyond:
                ax.plot(at, y, marker=sign, color=k, ms=7, clip_on=False)
        ax.plot(mid, y, "o", color=k, ms=10, mec="white", mew=1.6, zorder=4)
        ax.text(high + 6, y, f"{mid:+.0f}%".replace("-", "−"), va="center", color=ink, fontweight="semibold" if c in colour else "normal")
    ax.axvline(0, color="#c9c9c9", lw=1.2, zorder=1)
    ax.axvline(others, color=soft, lw=1.3, ls=(0, (4, 3)), zorder=1)
    ax.text(others + 2, len(t) - .35, f"average of the other {len(t) - len(NEW)}: {others:+.0f}%", color=soft, va="center", fontsize=12)
    ax.set(xlim=(low - 7, high), ylim=(-.8, len(t) + .1), axisbelow=True)
    ax.set_xticks([-25, 0, 25, 50, 75, 100], ["−25%", "0", "+25%", "+50%", "+75%", "+100%"])
    ax.set_yticks(range(len(t)), [name[c] for c in t.index], va="center")
    ax.tick_params(length=0, colors=soft)
    for label, c in zip(ax.get_yticklabels(), t.index):
        label.set(color=ink, fontweight="semibold" if c in colour else "normal")
    ax.grid(axis="x", color="#ededed")
    ax.spines[:].set_visible(False)
    fig.text(.03, .975, "Extra floors near a metro station, city by city", fontsize=19, fontweight="bold", color=ink, va="top")
    fig.text(.03, .943, "Average floors with a metro station at 400 m that reaches 40 others, against none.\nOther drivers held constant. Lines: 95% ranges; an arrow means the range goes on.", fontsize=12.2, color=soft, va="top", linespacing=1.4)
    key = {"Metro newer than most buildings: new in this test": blue, "Metro newer than most buildings: seen before": orange, "Other cities": grey}
    fig.legend(handles=[Line2D([], [], color=k, marker="o", ms=9, lw=2.2, mec="white", label=text) for text, k in key.items()], loc="upper left", bbox_to_anchor=(.03, .888), frameon=False, fontsize=12.2, labelcolor=ink, borderaxespad=0, borderpad=0)
    fig.subplots_adjust(left=.215, right=.88, top=.8, bottom=.045)
    path = PIPELINE.parent / "docs/images/metro_floors_by_city.png"
    fig.savefig(path)
    Image.open(path).convert("RGB").quantize(64).save(path, optimize=True)


if __name__ == "__main__":
    part, *rest = sys.argv[1:]
    {"get": lambda: get(rest[0], rest[1:] or STEPS), "rehearse": rehearse, "scores": scores, "timing": timing, "later": later, "picture": picture}[part]()
