"""Offices cluster where buildings are tall. Does closeness to a centre found by its offices then look more important than it is? Made-up heights
in the real cities. The design and the limits were written first: docs/published_centres.md, section 4b.

Every round draws hidden causes like the errors of the fitted model, and adds the effects of the other six drivers, which stay where they are.
That is the height before the centre plays a role. The centres then stand
  today    where they really are: hidden causes fall independently of them
  one      one per city, in its tallest area of 70 ha. This decides
  several  as many as the city has: the tallest area, then the tallest at least 2 km from those already placed, and so on
and closeness gets a true effect of zero or of +10% (20 instead of 30 minutes). The equation of ../model_height.py is fitted as if nothing were
known, on all places and without those within 2 km of a centre.

Run from pipeline/:  python3 checks/centre_simulation.py areas                         where the centres go in 300 rounds (two minutes)
                     CITYSET=rom python3 checks/centre_simulation.py minutes           minutes by car to all of them, on the real roads; every city set
                     python3 checks/centre_simulation.py rounds <first> <rounds>       about a second a round: run several at the same time  
                     python3 checks/centre_simulation.py table                         -> data/out/centre_simulation.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from config import CITIES, DATA, OUT

AREAS, ROUNDS, TRUE = DATA / "out/centre_simulation_areas.parquet", 300, [0, 10]


def minutes():
    """For one city set. The model is not loaded here, because it takes all cities together."""
    from main_centres import car_minutes
    q = pd.read_parquet(AREAS).query("city in @CITIES").drop_duplicates("hexagon").set_index("hexagon")
    t = car_minutes(q[["lon", "lat"]])
    assert np.isfinite(t.to_numpy()).all()
    t.astype("float32").to_parquet(OUT / "centre_simulation_minutes.parquet")


if sys.argv[1:] == ["minutes"]:
    minutes()
    sys.exit()

from scipy.stats import t as student

import height_simulation as hs
from base import FOLDERS, b, city
from model_height import FLOORS, NAMES, Y, design, fit, sets, spread, sums
from published_centres import NEAR_KM, Areas, far_from, in_use, only

n, part, STEP, BETA = hs.n, hs.part, hs.STEP, hs.BETA
SET_NO = pd.Index(NAMES).get_indexer(sets)
PLACED = ["today", "one", "several"]


def setup():
    X = design()
    beta = fit(*sums(X, Y))[0][:, 0]
    tau = spread(FLOORS)[0]["sd between cities"].to_numpy() / np.abs(STEP)
    return X, hs.Hidden(Y[:, 0] - X @ beta), np.r_[np.zeros(n), beta[n:]], tau


def draw(r, X, hidden, context, tau):
    """Heights before the centre plays a role, and how far the effect of closeness in every city set lies from its average."""
    rng = np.random.default_rng([3, r])
    e, own = hidden.draw(rng), tau * rng.standard_normal((len(NAMES), n))
    before = e + X @ context
    for g, i in enumerate(part):
        before[i] += X[i][:, 1:n] @ (BETA + own[g])[1:]
    return before, own[:, 0]


def tallest(before, a, many):
    h, x, y, out = a.average(before), a.table.x.to_numpy(), a.table.y.to_numpy(), []
    for k, i in a.at.items():
        free = i
        for order in range(many[k]):
            j = free[h[free].argmax()]
            out.append((k, order, j))
            free = free[np.hypot(x[free] - x[j], y[free] - y[j]) >= NEAR_KM * 1000]
    return pd.DataFrame(out, columns=["city", "order", "area"])


def areas():
    model, a, many = setup(), Areas(), in_use().groupby("lies_in").size()
    q = pd.concat([tallest(draw(r, *model)[0], a, many).assign(round=r) for r in range(ROUNDS)], ignore_index=True)
    t = a.table.iloc[q.area].reset_index(drop=True)
    q.assign(hexagon=t.area, lon=t.lon, lat=t.lat).to_parquet(AREAS)
    u = q.assign(hexagon=t.area).groupby("city").hexagon.nunique()
    print("centres", len(q), "| different areas", int(u.sum()), u.to_dict())


def rounds(first, count):
    model, a, real = setup(), Areas(), in_use()
    X, many = model[0], real.groupby("lies_in").size()
    listed, by_car = pd.read_parquet(AREAS), {}
    for name in NAMES:
        t = pd.read_parquet(FOLDERS[name] / "centre_simulation_minutes.parquet")
        for k in np.unique(city[sets == name]):
            i = np.flatnonzero(city == k)
            by_car[k] = i, t.reindex(b.r9.to_numpy()[i])
    out = []
    for r in range(first, first + count):
        before, own = draw(r, *model)
        q = tallest(before, a, many)
        assert (a.table.area.to_numpy()[q.area] == listed[listed["round"] == r].hexagon.to_numpy()).all()
        spots = a.table.iloc[q.area].assign(order=q.order.to_numpy())
        for placed in PLACED:
            Z, c = X.copy(), real.assign(at=[a.of(s, s.lies_in) for s in real.itertuples()])
            if placed != "today":
                c = spots if placed == "several" else spots[spots.order == 0]
                x = np.empty(len(b))
                for k, (i, t) in by_car.items():
                    x[i] = np.log(t[c.area[c.city == k].tolist()].to_numpy().min(axis=1))
                assert np.isfinite(x).all()
                Z[:, 0], c = hs.centred(x)[:, 0], c.assign(at=c.index)
            y = np.column_stack([before + Z[:, 0] * (np.log1p(e / 100) / STEP[0] + own[SET_NO]) for e in TRUE])
            y = hs.centred(y)
            for places, (A, B) in {"all": (Z, y), "without the middle": only(far_from(c), Z, y)}.items():
                xx, xy = sums(A, B)
                for j, e in enumerate(TRUE):
                    w, se, _ = fit(xx, xy[:, :, j])
                    out.append({"round": r, "placed": placed, "true": e, "places": places, "w": w[0], "se": se[0], "station": w[1], "rank": a.rank(y[:, j])[c["at"].to_numpy()].mean()})
    pd.DataFrame(out).to_parquet(OUT / f"centre_simulation_{first}.parquet")
    print(first, count, "done", flush=True)


def table():
    t = pd.concat([pd.read_parquet(f) for f in sorted(OUT.glob("centre_simulation_[0-9]*.parquet"))]).drop_duplicates(["round", "placed", "true", "places"])
    beta, reach = np.log1p(t.true / 100) / STEP[0], student.ppf(.975, len(NAMES) - 1) * t.se
    t = t.assign(effect=100 * np.expm1(t.w * STEP[0]), station=100 * np.expm1(t.station * STEP[1]), hit=(t.w - beta).abs() <= reach, zero=t.w.abs() > reach)
    g = t.groupby(["placed", "true", "places"])
    s = g.agg(rounds=("round", "size"), average=("effect", "mean"), low=("effect", lambda v: v.quantile(.05)), high=("effect", lambda v: v.quantile(.95)), contains=("hit", lambda v: 100 * v.mean()), clear=("zero", lambda v: 100 * v.mean()), station=("station", "mean"), rank=("rank", "mean")).reset_index()
    s["error"], s["error of the average"] = s.average - s.true, (g.effect.std() / np.sqrt(g.size())).to_numpy()
    s = s.assign(placed=pd.Categorical(s.placed, PLACED)).sort_values(["places", "placed", "true"])
    print(s.round(2).to_string(index=False))
    s.to_csv(OUT / "centre_simulation.csv", index=False)
    d = s[(s.placed == "one") & (s.places == "all")].set_index("true").error
    print(f"\none centre in the tallest area: average error {d[0]:+.1f} points with a true effect of zero (limit 2), {d[10]:+.1f} with +10% (limit 2.5) -> "
          + ("a DESCRIPTION, not an effect" if d[0] > 2 or d[10] > 2.5 else "within the limits"))


if __name__ == "__main__":
    {"areas": areas, "table": table}[sys.argv[1]]() if len(sys.argv) == 2 else rounds(int(sys.argv[2]), int(sys.argv[3]))
