"""Do rail stations make buildings taller, or were stations put where buildings stood already? The timing test of the height model.

The metros of Riyadh (December 2024) and Dhaka (December 2022) opened after the buildings around them. Whatever goes with a station there
shows where stations are put, not what they do. If it is as much as elsewhere, the effect elsewhere is probably placement too.
How every result is read was written down in docs/height_timing.md before this script was run.

power     how often would the test give each answer, if we knew the truth? Uses only effects of single cities that are already published
placement are stations placed alike in all cities? The land built over in 1975 and 2000 where a station stands today. Uses no height, no density
after     the effect of a station in Riyadh and Dhaka against the other 19 city sets, every city shown
earlier   does the effect remain when the land built over in 1975 and in 2000 is held constant?
open      the effect on land that was still open in 1975, against land that was built over by then
verdict   the reading of section 4 of docs/height_timing.md, from the results of "after" and "earlier"
extra     looked at after the result, so it decides nothing: does one city decide the answer, what does the comparison give on land that was still
          open in 1975, and how many cities with a new metro would the test need?

Same parts as order_of_events.py, with the equation of height_final.py: the final list of drivers, each in place, in the surroundings and in
the wider area. Measured on average floors, on coverage of usable land and on floor area. Every city counts once in an average of cities.
Ranges leave out one city at a time (CV3, t with G - 1), P-values are those of the restricted wild cluster bootstrap by city. Inside one city, or
in Riyadh and Dhaka together, ranges leave out one ~36 km2 area at a time instead: they then say how well the pattern of that place is measured,
not how far it holds in other cities.

Run from pipeline/:  python3 checks/height_timing.py power placement | after earlier open verdict   -> data/out/height_timing_<part>.csv     (about 2 minutes in all)
"""
import itertools
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import nct
from scipy.stats import t as student

from height_final import CHECK, COVER, FINAL, FLOORS, LOCAL, NAMES, OUT, RATIO, TOTAL, b, city, hm, sets
import model as m
from base import FOLDERS, around

NEW = ["ruh", "dac"]                                                                                  # metro opened after the buildings
LATER = ["bkk", "kl", "sgp", "mnl", "cai", "dxb", "ist"]                                              # first metro 1984-2009; all others: older, or no metro
OLDER = [k for k in NAMES if k not in NEW + LATER]
REST = [k for k in NAMES if k not in NEW]
recorded = pd.Series(hm.hd.share).groupby(lambda k: hm.hd.SET_OF[k]).mean()
FEW = [k for k in REST if recorded[k] < .2]                                                           # as few recorded floors as in Riyadh and Dhaka
OUTCOMES, RAIL, STEP = [FLOORS, COVER, TOTAL], "rail station", m.CHANGE["rail station"][1]            # a station at 400 m that reaches 40 others, none before
PAST = {"nothing else": [], "+ land of 1975": ["built over in 1975"], "+ land of 1975 and 2000": ["built over in 1975", "built over in 2000"]}
VERSIONS = {"main": (FINAL, RAIL), "access to jobs instead of minutes": (CHECK, RAIL),
            "metro and train stations apart": ([FINAL[0], "metro station", "train station", *LOCAL[1:]], "metro station"),
            "land built over earlier held constant": (FINAL + PAST["+ land of 1975 and 2000"], RAIL)}


def rail_by_type():
    """The rail driver, once for metro and once for train stations. A station is a metro station if the map has a metro stop within 250 m of it."""
    out = pd.DataFrame(0., b.index, ["metro station", "train station"])
    for k, folder in FOLDERS.items():
        st = pd.read_parquet(folder / "stations_network.parquet")
        st, stop = st[st.open], gpd.read_parquet(folder.with_name(folder.name.replace("out", "raw")) / "overture_transit.parquet")
        stop = stop[stop["mode"] == "metro"].geometry
        metro = cKDTree(np.c_[stop.x, stop.y]).query(st[["x", "y"]])[0] <= 250 if len(stop) else np.zeros(len(st), bool)
        i = np.flatnonzero(sets == k)
        for name, s in {"metro station": st[metro], "train station": st[~metro]}.items():
            if len(s):
                d, j = cKDTree(s[["x", "y"]]).query(b.loc[i, ["x", "y"]], k=np.arange(1, min(8, len(s)) + 1))
                out.loc[i, name] = (m.near(m.WALK * d) * np.log1p(s.reach.to_numpy()[j])).max(axis=1)
    return out


land = pd.concat([pd.read_parquet(f / "causes_r9.parquet", columns=["r9", "built_1975", "built_2000"]) for f in FOLDERS.values()]).drop_duplicates("r9").set_index("r9").reindex(b.r9)
V = hm.hd.own.join(rail_by_type()).assign(**{f"built over in {k}": land[f"built_{k}"].to_numpy() for k in (1975, 2000)})      # share of the ground covered by buildings
NEARBY = [k for k in V if k not in (FINAL[0], CHECK[0], "jobs within 15 min")]                        # drivers that differ between neighbours
T = V.assign(**{f"{k}, around": around(V[k]) for k in NEARBY}, **{f"{k}, wider area": V[k].groupby([city, b.r6]).transform("mean") for k in NEARBY},
             **{k: np.log(b[RATIO[k][0]] / b[RATIO[k][1]]) for k in OUTCOMES})


# ---------------------------------------------------------------- estimation

columns = lambda drivers: [*drivers, *(f"{k}{a}" for k in drivers if k in NEARBY for a in (", around", ", wider area"))]


class Sample:
    """Sums per ~36 km2 area of some hexagons (model.Sums), so that leaving out a city or an area takes no time."""

    def __init__(self, rows=slice(None), outcomes=OUTCOMES):
        self.sums, self.outcomes = m.Sums(T, rows), outcomes
        self.set, self.area = np.array([hm.hd.SET_OF[k] for k in self.sums.city]), np.arange(len(self.sums.n))

    def station(self, use, drivers, key):
        """Effect of a station on every outcome, in logs, from the areas marked in "use"; city averages removed."""
        g = self.sums.within(use.astype(float))
        names = [k for k in columns(drivers) if g.loc[k, k] > 1e-6]                                            # a city without trams has no tram effect
        if key not in names:
            return np.full(len(self.outcomes), np.nan)
        return np.linalg.lstsq(g.loc[names, names].to_numpy(), g.loc[names, self.outcomes].to_numpy(), rcond=None)[0][names.index(key)] * STEP

    def effect(self, where, drivers, key=RAIL, by_city=True):
        """Effect with its standard error, leaving out one city (or one area) at a time. where: city sets."""
        use = np.isin(self.set, where)
        full = self.station(use, drivers, key)
        unit = self.set if by_city else self.area
        left = np.array([self.station(use & (unit != u), drivers, key) for u in np.unique(unit[use])])
        left = left[~np.isnan(left).any(axis=1)]                                                      # leaving out the only area with a station leaves nothing to measure
        G = len(left)
        return pd.DataFrame({"effect": full, "se": np.sqrt((G - 1) / G * ((left - full) ** 2).sum(0)) if G > 1 else np.nan, "G": G}, self.outcomes)

    def gap(self, other, where, drivers, key=RAIL):
        """Effect in this sample minus the effect in the other one, leaving out the same city from both."""
        use = lambda s: np.isin(s.set, where)
        full = self.station(use(self), drivers, key) - other.station(use(other), drivers, key)
        left = np.array([self.station(use(self) & (self.set != u), drivers, key) - other.station(use(other) & (other.set != u), drivers, key) for u in where])
        return pd.DataFrame({"effect": full, "se": np.sqrt((len(where) - 1) / len(where) * ((left - full) ** 2).sum(0)), "G": len(where)}, OUTCOMES)


def p_values(where, drivers):
    """P of "a station has no effect", by outcome: restricted wild cluster bootstrap by city, as in height_drivers.py."""
    names, rows = columns(drivers), np.isin(sets, where)
    X, y = hm.within(T[names]), hm.within(T[OUTCOMES])
    return np.array([hm.fit(X, y[:, i], rows)["p"][names.index(RAIL)] for i in range(len(OUTCOMES))])


def percent(t):
    """Effect in % with its 95% range."""
    reach = student.ppf(.975, np.maximum(t.G - 1, 1)) * t.se
    return pd.DataFrame({"effect %": 100 * np.expm1(t.effect), "low": 100 * np.expm1(t.effect - reach), "high": 100 * np.expm1(t.effect + reach), "G": t.G})


def show(t):
    return ["-" if pd.isna(e) else f"{e:+.1f}" if pd.isna(l) else f"{e:+.1f} ({l:+.1f} to {h:+.1f})" for e, l, h in zip(t["effect %"], t.low, t.high)]


# ---------------------------------------------------------------- the reading (docs/height_timing.md, section 4)

def pairs(own, se=None):
    """How many pairs of cities have an effect as low as Riyadh and Dhaka have? With "se", the gap to all other cities is divided by its error."""
    own, n = own.dropna(), len(NEW)
    i, v, k = np.array(list(itertools.combinations(range(len(own)), n))), own.to_numpy(), len(own) - n
    low = v[i].sum(1) / n - (v.sum() - v[i].sum(1)) / k
    if se is not None:
        q = se[own.index].to_numpy() ** 2
        low /= np.sqrt(q[i].sum(1) / n ** 2 + (q.sum() - q[i].sum(1)) / k ** 2)
    two = np.isin(own.index.to_numpy()[i], NEW).all(axis=1)
    return int((low <= low[two] + 1e-12).sum()), len(low)


def gap(own):
    """The two cities against the others in %, with its 95% range: one effect per city and t with K - 2 (the two steps of Donald and Lang 2007).
    It does not decide anything; it shows what the test leaves open."""
    new, rest = own[NEW], own.drop(NEW).dropna()
    n, k, d = len(new), len(rest), own[NEW].mean() - own.drop(NEW).mean()
    reach = student.ppf(.975, n + k - 2) * np.sqrt((n * new.var(ddof=0) + k * rest.var(ddof=0)) / (n + k - 2) * (1 / n + 1 / k))
    return 100 * np.expm1(d), 100 * np.expm1(d - reach), 100 * np.expm1(d + reach)


def reading(outcome, own, se=None):
    """as large: at least three quarters of the average elsewhere. clearly smaller: fewer than 5% of all pairs of cities are as low, and, where the
    outcome depends on estimated floors, at most three quarters of the average of the cities with as few recorded floors. Otherwise: not clear."""
    new, rest, few = own[NEW].mean(), own.drop(NEW).mean(), own[FEW].mean()
    low, of = pairs(own, se)
    if new >= .75 * rest:
        verdict = "as large"
    else:
        verdict = "clearly smaller" if low / of < .05 and (outcome == COVER or new <= .75 * few) else "not clear"
    return {"outcome": outcome, "Riyadh and Dhaka %": 100 * np.expm1(new), "other cities %": 100 * np.expm1(rest), "few recorded floors %": 100 * np.expm1(few),
            **dict(zip(["gap %", "gap low", "gap high"], gap(own))), "pairs as low": low, "of": of, "reading": verdict}


def power(draws=20000):
    """Every city draws its effect around the average seen in task 1, with the spread seen there. In the two cities, the average is all of it, half
    of it or nothing. How often does the rule above then give each answer? One version alone; the same answer in all versions is rarer."""
    seen = pd.read_csv(OUT / "height_drivers_cities.csv", index_col=0).loc[RAIL].pivot(index="without", columns="outcome", values="own")
    seen = np.log1p(seen / 100).rename(columns={"coverage": COVER})
    seen[TOTAL] = seen[FLOORS] + seen[COVER]
    names, rng, out = NEW + REST, np.random.default_rng(0), []
    every, few = np.array(list(itertools.combinations(range(len(names)), 2))), [names.index(k) for k in FEW]
    for o in OUTCOMES:
        mean, spread = seen.loc[REST, o].mean(), seen.loc[REST, o].std()
        for truth, part in {"as much as elsewhere": 1, "half as much": .5, "nothing": 0}.items():
            own = rng.normal(mean, spread, (draws, len(names)))
            own[:, :2] -= (1 - part) * mean
            pair = own[:, every].sum(2)
            low = (pair / 2 - (own.sum(1, keepdims=True) - pair) / len(REST))
            low = (low <= low[:, [0]] + 1e-12).mean(1)                                                # the first pair is Riyadh and Dhaka
            new = own[:, :2].mean(1)
            large = new >= .75 * own[:, 2:].mean(1)
            smaller = ~large & (low < .05) & ((o == COVER) | (new <= .75 * own[:, few].mean(1)))
            out.append({"outcome": o, "elsewhere %": 100 * np.expm1(mean), "spread": spread, "in Riyadh and Dhaka really": truth, "as large": 100 * large.mean(), "clearly smaller": 100 * smaller.mean(), "not clear": 100 * (~large & ~smaller).mean()})
    out = pd.DataFrame(out)
    print("HOW OFTEN THE TEST WOULD GIVE EACH ANSWER, in %\n" + out.round(2).to_string(index=False))
    out.to_csv(OUT / "height_timing_power.csv", index=False)


# ---------------------------------------------------------------- the three parts

def placement():
    s = Sample(outcomes=PAST["+ land of 1975 and 2000"])
    t = pd.concat([s.effect(w, FINAL, by_city=k != "Riyadh and Dhaka").assign(place=k) for k, w in {"all but Riyadh and Dhaka": REST, "older": OLDER, "1984-2009": LATER, "Riyadh and Dhaka": NEW}.items()]
                  + [s.effect([k], FINAL, by_city=False).assign(place=k) for k in NAMES])
    reach = student.ppf(.975, np.maximum(t.G - 1, 1)) * t.se
    t = t.assign(points=100 * t.effect, low=100 * (t.effect - reach), high=100 * (t.effect + reach))
    t["text"] = [f"{e:+.1f} ({l:+.1f} to {h:+.1f})" for e, l, h in zip(t.points, t.low, t.high)]
    print("LAND NEXT TO A STATION OF TODAY: how much more of it was built over than next door, in points\n" + t.rename_axis("land").reset_index().pivot(index="place", columns="land", values="text").loc[t.place.unique()].to_string())
    t[["place", "points", "low", "high"]].to_csv(OUT / "height_timing_placement.csv")


def after():
    s, out, read = Sample(), [], []
    print("few recorded floors:", *FEW)
    for version, (drivers, key) in VERSIONS.items():
        each = pd.concat([s.effect([k], drivers, key, by_city=False).assign(place=k) for k in NAMES])
        groups = pd.concat([s.effect(w, drivers, key, by_city=k != "Riyadh and Dhaka").assign(place=k) for k, w in {"all cities": NAMES, "all but Riyadh and Dhaka": REST, "older": OLDER, "1984-2009": LATER, "Riyadh and Dhaka": NEW}.items()])
        t = pd.concat([groups, each])
        out.append(pd.concat([percent(t), t[["effect", "se", "place"]]], axis=1).assign(version=version))
        print(f"\nSTATION EFFECT, {version}\n" + pd.DataFrame({o: show(percent(t.loc[o])) for o in OUTCOMES}, t.loc[FLOORS].place).to_string(), flush=True)
        if version == "main":
            print("P-values\n" + pd.DataFrame({k: p_values(w, drivers) for k, w in {"all cities": NAMES, "all but Riyadh and Dhaka": REST, "older": OLDER, "1984-2009": LATER}.items()}, OUTCOMES).T.round(4).to_string(), flush=True)
        for o in OUTCOMES:
            own, se = each.loc[o].set_index("place").effect, each.loc[o].set_index("place").se
            read.append({"version": version, **reading(o, own)})
            if version == "main":
                read.append({"version": "every effect divided by its error", **reading(o, own, se)})
    read = pd.DataFrame(read)
    print("\nREADING, part after\n" + read.sort_values("outcome", kind="stable").round(1).to_string(index=False))
    read.to_csv(OUT / "height_timing_reading.csv", index=False)
    pd.concat(out).rename_axis("outcome").to_csv(OUT / "height_timing_after.csv")


def earlier():
    s, out, remains = Sample(), [], []
    for version in list(VERSIONS)[:2]:
        for step, past in PAST.items():
            drivers = VERSIONS[version][0] + past
            t = pd.concat([s.effect(w, drivers, by_city=k != "Riyadh and Dhaka").assign(place=k) for k, w in {"all cities": NAMES, "older": OLDER, "1984-2009": LATER, "Riyadh and Dhaka": NEW}.items()]
                          + [pd.DataFrame({"effect": s.station(s.set == k, drivers, RAIL), "se": np.nan, "G": 1, "place": k}, OUTCOMES) for k in NAMES])
            out.append(pd.concat([percent(t), t[["effect", "place"]]], axis=1).assign(version=version, step=step))
    out = pd.concat(out).rename_axis("outcome").reset_index()
    for version, o in itertools.product(list(VERSIONS)[:2], OUTCOMES):
        t = out[(out.version == version) & (out.outcome == o)]
        t = t.assign(text=show(t))
        print(f"\n{o.upper()}, {version}, LAND BUILT OVER EARLIER HELD CONSTANT\n" + t.pivot(index="place", columns="step", values="text").loc[t.place.unique(), list(PAST)].to_string(), flush=True)
        a, z = [t[(t.place == "all cities") & (t.step == k)].iloc[0] for k in (list(PAST)[0], list(PAST)[-1])]
        remains.append({"version": version, "outcome": o, "part of the effect left": z.effect / a.effect, "range excludes zero": z.low > 0, "remains": z.effect >= .75 * a.effect and z.low > 0})
    remains = pd.DataFrame(remains)
    print("\nDOES IT REMAIN?\n" + remains.round(2).to_string(index=False))
    print("P-values, all cities, main\n" + pd.DataFrame({k: p_values(NAMES, FINAL + past) for k, past in PAST.items()}, OUTCOMES).round(4).to_string(), flush=True)
    remains.to_csv(OUT / "height_timing_remains.csv", index=False)
    out.to_csv(OUT / "height_timing_earlier.csv", index=False)


def open_land():
    was, out = T["built over in 1975"].to_numpy(), []
    kinds = {"open in 1975": was < .1, "built over in 1975": was > .3}
    s = {k: Sample(i) for k, i in kinds.items()}
    for version in list(VERSIONS)[:2]:
        drivers, t = VERSIONS[version][0], []
        for k, w in {"all cities": NAMES, "older": OLDER, "1984-2009": LATER, "Riyadh and Dhaka": NEW}.items():
            t += [s[kind].effect(w, drivers, by_city=k != "Riyadh and Dhaka").assign(place=k, land=kind) for kind in kinds]
            if k != "Riyadh and Dhaka":
                t.append(s["open in 1975"].gap(s["built over in 1975"], w, drivers).assign(place=k, land="difference"))
        t += [pd.DataFrame({"effect": s[kind].station(s[kind].set == k, drivers, RAIL), "se": np.nan, "G": 1, "place": k, "land": kind}, OUTCOMES) for k in NAMES for kind in kinds]
        t = pd.concat(t)
        out.append(pd.concat([percent(t), t[["effect", "place", "land"]]], axis=1).assign(version=version))
    out = pd.concat(out).rename_axis("outcome").reset_index()
    out["hexagons"] = [int((kinds[k] & np.isin(sets, {"all cities": NAMES, "older": OLDER, "1984-2009": LATER, "Riyadh and Dhaka": NEW}.get(p, [p]))).sum()) if k in kinds else np.nan for k, p in zip(out.land, out.place)]
    for version, o in itertools.product(list(VERSIONS)[:2], OUTCOMES):
        t = out[(out.version == version) & (out.outcome == o)]
        t = t.assign(text=show(t))
        print(f"\n{o.upper()}, {version}, LAND OPEN OR BUILT OVER IN 1975\n" + t.pivot(index="place", columns="land", values="text").loc[t.place.unique(), [*kinds, "difference"]].to_string(), flush=True)
    out.to_csv(OUT / "height_timing_open.csv", index=False)


def extra():
    """Written after the result was seen. Needs the output of "after"."""
    s, was = Sample(), T["built over in 1975"].to_numpy()
    single = lambda s, drivers=FINAL: pd.DataFrame({k: s.station(s.set == k, drivers, RAIL) for k in NAMES}, OUTCOMES).T
    own, a = single(s), pd.read_csv(OUT / "height_timing_after.csv").set_index(["version", "outcome", "place"])
    print("THE WORD IN EACH VERSION, WITHOUT ONE OF THE OTHER CITIES (only where a word changes)")
    for o in OUTCOMES:
        for k in [None, *REST]:
            words = {}
            for version, name in [(v, v) for v in VERSIONS] + [("main", "every effect divided by its error")]:
                t = a.loc[(version, o)].loc[NAMES]
                r = reading(o, t.effect.where(t.index != k), t.se.where(t.index != k) if name != version else None)
                words[name] = f"{r['reading']} ({r['pairs as low']} of {r['of']})"
            now = [w.split(" (")[0] for w in words.values()]
            if k is None:
                base = now
            if k is None or now != base:
                print(f"{o}, {'all' if k is None else 'without ' + k}: {words}")
    print("\nRANK OF EACH OF THE TWO among the other 19 and itself, lowest = 1\n" + pd.DataFrame({k: {o: int((own[o].drop([j for j in NEW if j != k]) <= own.loc[k, o]).sum()) for o in OUTCOMES} for k in NEW}).to_string())
    where = [k for k in NAMES if k != "nbo"]
    print("\nwithout nbo, part of the effect left with earlier land held constant:", dict(zip(OUTCOMES, (s.station(np.isin(s.set, where), FINAL + PAST["+ land of 1975 and 2000"], RAIL) / s.station(np.isin(s.set, where), FINAL, RAIL)).round(2))))
    for name, where in {"1984-2009": LATER, "1984-2009 without Dubai": [k for k in LATER if k != "dxb"]}.items():
        print(f"\n{name}:", dict(zip(OUTCOMES, show(percent(s.effect(where, FINAL))))))
    out = []
    for land, i in {"open in 1975": was < .1, "built over in 1975": was > .3}.items():
        for version, drivers in {"main": FINAL, "land built over earlier held constant": FINAL + PAST["+ land of 1975 and 2000"]}.items():
            each = single(Sample(i), drivers)
            out += [{"land": land, "version": version, **reading(o, each[o])} for o in OUTCOMES]
    out = pd.DataFrame(out)
    print("\nTHE COMPARISON ON EACH KIND OF LAND\n" + out.round(1).to_string(index=False))
    out.to_csv(OUT / "height_timing_extra.csv", index=False)
    print("\nHOW MANY CITIES WITH A NEW METRO? Chance in % to find a gap (one-sided, 5%) if stations there go with nothing and elsewhere with what is seen above")
    rest = own.loc[REST]
    for o in OUTCOMES:                                                                                # t-test of two groups of cities, spread as among the other 19
        chance = lambda n, k=len(REST): 100 * nct.sf(student.ppf(.95, n + k - 2), n + k - 2, rest[o].mean() / (rest[o].std() * np.sqrt(1 / n + 1 / k)))
        print(f"{o}: " + ", ".join(f"{n} cities {chance(n):.0f}%" for n in (2, 4, 6, 8, 10)))


def verdict():
    """The table of section 4. The same answer is needed in every version; otherwise it is "not clear"."""
    read, remains = pd.read_csv(OUT / "height_timing_reading.csv"), pd.read_csv(OUT / "height_timing_remains.csv")
    for o in OUTCOMES:
        said, stays = read[read.outcome == o].reading.unique(), remains[remains.outcome == o].remains.all()
        word = said[0] if len(said) == 1 else "not clear"
        letter = "a" if word == "as large" else "b" if word == "clearly smaller" and stays else "c"
        print(f"{o}: {word} in Riyadh and Dhaka ({', '.join(said)}); {'remains' if stays else 'does not remain'} with earlier land held constant -> reading ({letter})")


if __name__ == "__main__":
    for part in sys.argv[1:] or ["power", "placement"]:
        {"power": power, "placement": placement, "after": after, "earlier": earlier, "open": open_land, "verdict": verdict, "extra": extra}[part]()
