"""Published business centres instead of the present, mostly historic ones: what changes in the height model? The rule and the reading of every
result were written first: docs/published_centres.md.

compare  the effects of all seven drivers on the three outcomes, with the present and with the published centres
change   how far the minutes of a place change, by city
middle   the fit without the places within 2 km of any main centre in use
predict  how well both predict places in cities the equation has not seen. Reported, decides nothing
any      every published centre in the study area counts, whichever city it was published for. Beside the main figure, decides nothing
areas    how tall the areas of the main centres are among the areas of their city

Run from pipeline/ (after main_centres.py for every city):  python3 checks/published_centres.py <part>      (each under a minute)
Output: data/out/published_centres_<part>.csv. The made-up data are in centre_simulation.py
"""
import sys
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from pyproj import Transformer

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import model_height as mh
from base import OUT, SET_OF, SITES, b, city, over_cities, r2
from config import SETS
from main_centres import LIST
from model_height import DRIVERS, FLOORS, NAMES, OUTCOMES, OWN, PRESENT, RECORDED, Y, design, effects, judge, places, sets, site_range, spread, sums, unseen
from s10_floor_model import NAMES as LABEL

MINUTES, NEAR_KM, FEWEST = DRIVERS[0], 2, SITES["70 ha"][2]
EIGHT = np.isin(city, RECORDED)
text = lambda e, l, h: f"{e:+.1f} ({l:+.1f} to {h:+.1f})"


# ---------------------------------------------------------------- shared with centre_simulation.py

def local(key, lon, lat):
    """Longitude and latitude in the local metres of a city set."""
    return np.c_[Transformer.from_crs("EPSG:4326", SETS[key]["crs"], always_xy=True).transform(np.atleast_1d(lon), np.atleast_1d(lat))]


def in_use():
    """The main centres in use, with their city set, position in local metres and the 70 ha area they stand in."""
    c = pd.read_csv(LIST).query("used").reset_index(drop=True)
    c["set"] = c.lies_in.map(SET_OF)
    xy = np.vstack([local(key, r.lon, r.lat) for key, r in zip(c.lies_in.map({k: key for key, s in SETS.items() for k in s["cities"]}), c.itertuples())])
    return c.assign(x=xy[:, 0], y=xy[:, 1], area=[h3.latlng_to_cell(a, o, 8) for a, o in zip(c.lat, c.lon)])


def far_from(centres):
    """Which places lie more than 2 km from every centre? centres: the columns set, x and y, in local metres."""
    keep = np.ones(len(b), bool)
    for k, c in centres.groupby("set"):
        i = np.flatnonzero(sets == k)
        d = np.hypot(b.x.to_numpy()[i, None] - c.x.to_numpy(), b.y.to_numpy()[i, None] - c.y.to_numpy())
        keep[i] = d.min(axis=1) > NEAR_KM * 1000
    return keep


def only(keep, *tables):
    """The places kept, minus the new average of their city; the others become zero, so that they add nothing to the sums."""
    code = pd.factorize(city)[0]
    n = np.maximum(1, np.bincount(code, keep))                                                       # a city without any place kept adds nothing
    out = []
    for v in tables:
        v = v.reshape(len(v), -1) * keep[:, None]
        out.append((v - (np.stack([np.bincount(code, c) for c in v.T], 1) / n[:, None])[code]) * keep[:, None])
    return out


class Areas:
    """The areas of 70 ha of every city (at least five built hexagons), and how tall they are."""

    def __init__(self):
        self.code = pd.factorize(b.r8 + city)[0]
        t = pd.DataFrame({"area": b.r8, "city": city, "set": sets, "code": self.code}).groupby("code").agg(area=("area", "first"), city=("city", "first"), set=("set", "first"), n=("area", "size"))
        self.table = t.assign(ok=t.n >= FEWEST)
        lat, lon = np.array([h3.cell_to_latlng(c) for c in t.area]).T
        xy = np.empty((len(t), 2))
        key_of = {k: key for key, s in SETS.items() for k in s["cities"]}
        for k, i in self.table.groupby("city").groups.items():
            xy[i] = local(key_of[k], lon[i], lat[i])
        self.table = self.table.assign(lon=lon, lat=lat, x=xy[:, 0], y=xy[:, 1])
        self.at = {k: np.flatnonzero((self.table.city == k) & self.table.ok) for k in np.unique(city)}

    def average(self, height):
        return np.bincount(self.code, height) / self.table.n.to_numpy()

    def rank(self, height):
        """0 for the lowest area of the city, 100 for the tallest."""
        h, out = self.average(height), np.full(len(self.table), np.nan)
        for i in self.at.values():
            out[i] = 100 * h[i].argsort().argsort() / (len(i) - 1)
        return out

    def of(self, c, k):
        """The area of city k in which a centre stands (or the nearest one with enough buildings)."""
        i = self.at[k]
        return i[np.hypot(self.table.x.to_numpy()[i] - c.x, self.table.y.to_numpy()[i] - c.y).argmin()]


# ---------------------------------------------------------------- the parts

def compare():
    out = []
    for name, own in {"present": PRESENT, "published": OWN}.items():
        for k in OUTCOMES:
            t, others = judge(k, own=own)
            out.append(t.join(spread(k, own=own)[0]).join(others.add_prefix("other: ")).assign(outcome=k, centres=name))
    t = pd.concat(out).rename_axis("driver").reset_index()
    t.to_csv(OUT / "published_centres_compare.csv", index=False)
    t["all cities"], t["eight cities"] = ([text(*r) for r in t[c].to_numpy()] for c in (["effect", "low", "high"], ["eight: effect", "eight: low", "eight: high"]))
    t["new city"], t["agree"] = [f"{l:+.0f} to {h:+.0f}" for l, h in zip(t["new city: low"], t["new city: high"])], t.cities.astype(str) + " of " + t.of.astype(str)
    for k in OUTCOMES:
        q = t[t.outcome == k].pivot(index="driver", columns="centres", values=["all cities", "agree", "eight cities", "new city", "label"]).loc[DRIVERS]
        print(f"\n{k.upper()}\n" + q.to_string())
        why = t[(t.outcome == k) & (t.centres == "published")].set_index("driver")
        print(why[["eight / all", "because", *[c for c in t if c.startswith("other: ")]]].round(2).to_string(), flush=True)
    m = t[t.driver == MINUTES].assign(log=lambda q: np.log1p(q.effect / 100), log8=lambda q: np.log1p(q["eight: effect"] / 100)).pivot(index="outcome", columns="centres", values=["log", "log8"]).loc[list(OUTCOMES)]
    print("\nMINUTES: effect with the published centres, as a part of the one with the present centres (in logs)\n" + pd.DataFrame({"all cities": m["log", "published"] / m["log", "present"], "eight cities": m["log8", "published"] / m["log8", "present"]}).round(2).to_string())


def change():
    c = pd.read_csv(LIST).query("used").groupby("lies_in").size()
    m = mh.minutes.assign(city=city)
    t = pd.DataFrame({"centres": c, "median, present": m.groupby("city").present.median(), "median, nearest": m.groupby("city").nearest.median(), "median, largest": m.groupby("city").largest.median(),
                      "% nearer to another than the largest": 100 * (m.nearest < m.largest - 1e-6).groupby(m.city).mean(), "% that change by more than 5 minutes": 100 * ((m.nearest - m.present).abs() > 5).groupby(m.city).mean(),
                      "correlation of the logs": m.groupby("city").apply(lambda q: np.corrcoef(np.log(q.nearest), np.log(q.present))[0, 1], include_groups=False)})
    t.index = [next(s["cities"][k]["name"] for s in SETS.values() if k in s["cities"]) for k in t.index]
    print(t.sort_values("correlation of the logs").round(2).to_string())
    t.to_csv(OUT / "published_centres_change.csv")


def middle():
    keep, X, out = far_from(in_use()), design(), []
    Z, V = only(keep, X, Y)
    print("places left out:", int((~keep).sum()), "of", len(b), "| by city, %:", (100 * pd.Series(~keep).groupby(city).mean()).round(1).to_dict())
    for where, rows in {"all cities": slice(None), "eight cities": EIGHT}.items():
        for j, k in enumerate(OUTCOMES):
            for name, (A, B) in {"all places": (X, Y), "without the middle": (Z, V)}.items():
                out.append(effects(*sums(A, B[:, j], rows)).assign(outcome=k, where=where, places=name))
    t = pd.concat(out).rename_axis("driver").reset_index()
    t.to_csv(OUT / "published_centres_middle.csv", index=False)
    t["text"], t["log"] = [text(*r) for r in t[["effect", "low", "high"]].to_numpy()], np.log1p(t.effect / 100)
    m = t[t.driver == MINUTES].pivot(index=["where", "outcome"], columns="places", values=["text", "cities", "log", "low"])
    left = (m["log", "without the middle"] / m["log", "all places"]).astype(float)
    print("\nMINUTES\n" + m[["text", "cities"]].assign(left=left.round(2), remains=(left >= .75) & (m["low", "without the middle"].astype(float) > 0)).to_string())
    print("\nTHE OTHER DRIVERS, all cities\n" + t[(t["where"] == "all cities") & (t.driver != MINUTES)].pivot(index=["outcome", "driver"], columns="places", values="text").to_string())


def predict():
    out = []
    for name, own in {"present": PRESENT, "published": OWN}.items():
        X = design(own=own)
        t, o, p, _ = places("70 ha", *unseen(X, *sums(X, Y)))
        by = t.groupby("city").groups
        for k in OUTCOMES:
            low, high = np.exp(site_range(np.log(o[k] / p[k]).to_numpy(), t.set))
            out.append({"outcome": k, "centres": name, "places": len(t), "R2": over_cities({c: r2(np.log(o[k][i]), np.log(p[k][i])) for c, i in by.items()}), "typical error %": 100 * over_cities({c: (p[k][i] / o[k][i] - 1).abs().median() for c, i in by.items()}), "80% range, low": low, "high": high})
    t = pd.DataFrame(out).sort_values(["outcome", "centres"], ascending=[True, False])
    print(t.round(3).to_string(index=False))
    t.to_csv(OUT / "published_centres_predict.csv", index=False)


def every():
    own, out = OWN.assign(**{MINUTES: np.log(mh.minutes["any"])}), []
    for where, rows in {"all cities": slice(None), "eight cities": EIGHT}.items():
        for name, X in {"centres of the city": design(), "every published centre in the study area": design(own=own)}.items():
            for j, k in enumerate(OUTCOMES):
                out.append(effects(*sums(X, Y[:, j], rows)).loc[[MINUTES]].assign(outcome=k, where=where, centres=name))
    t = pd.concat(out)
    t["text"] = [text(*r) for r in t[["effect", "low", "high"]].to_numpy()]
    print(t.pivot(index=["where", "outcome"], columns="centres", values=["text", "cities"]).to_string())
    m = mh.minutes
    for k in ("den_haag", "new_york"):
        i = city == k
        print(f"{k}: median {m.nearest[i].median():.1f} -> {m['any'][i].median():.1f} minutes, {100 * ((m.nearest - m['any'])[i].abs() > 5).mean():.0f}% of places change by more than 5")
    t.to_csv(OUT / "published_centres_any.csv")


def areas():
    a, c = Areas(), in_use()
    c["rank by average floors"] = a.rank(Y[:, list(OUTCOMES).index(FLOORS)])[[a.of(r, r.lies_in) for r in c.itertuples()]]
    c["areas in the city"] = c.lies_in.map({k: len(i) for k, i in a.at.items()})
    print(c.sort_values(["lies_in", "rank"])[["lies_in", "id", "share_of_jobs", "rank by average floors", "areas in the city"]].round(1).to_string(index=False))
    r = c["rank by average floors"]
    print(f"\nall {len(c)}: average rank {r.groupby(c.lies_in).mean().mean():.0f} (every city counting the same), in the tallest tenth {100 * (r >= 90).mean():.0f}%, in the tallest hundredth {100 * (r >= 99).mean():.0f}%; "
          f"the largest of each city: average {r[c['rank'] == 1].mean():.0f}, in the tallest tenth {100 * (r[c['rank'] == 1] >= 90).mean():.0f}%, hundredth {100 * (r[c['rank'] == 1] >= 99).mean():.0f}%")
    c.to_csv(OUT / "published_centres_areas.csv", index=False)


if __name__ == "__main__":
    for part in sys.argv[1:]:
        {"compare": compare, "change": change, "middle": middle, "predict": predict, "any": every, "areas": areas}[part]()
