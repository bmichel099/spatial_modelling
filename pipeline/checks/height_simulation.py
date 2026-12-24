"""Would the equation of the height model find the true effects, if we knew them? Made-up heights in the real cities.

The design and how the result is read were written first: docs/height_model.md, section 4. Hexagons, streets, water, parks, slopes and trams
are the real ones. Heights are made up: known effects that differ between cities, plus hidden causes that have the size of the errors of the
fitted model in every city and the same pattern in space. Then the equation of ../model_height.py is fitted, as if nothing were known.

today     stations stay where they are
anywhere  every station moves to a built place drawn at random in its city
tall      half of the stations move to the tallest tenth of areas (70 ha) as they were before any station; the other half go anywhere
table     all rounds together

Run from pipeline/:  python3 checks/height_simulation.py <placement> <first round> <rounds>; then table
    300 rounds with moved stations take about four minutes: split them, e.g. "tall 0 75", "tall 75 75", ... at the same time
Output: data/out/height_simulation_<placement>_<first>.parquet, height_simulation.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import nnls
from scipy.signal import fftconvolve
from scipy.spatial import cKDTree
from scipy.stats import t as student

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import base
import model_height as mh
from base import FOLDERS, OUT, b, city, near
from model import WALK
from model_height import CHANGE, DRIVERS, NAMES, Y, design, fit, sets, spread, sums

TRUE = {"minutes to main centre": 10, "rail station": 20, "tram stop": 20, "street junctions": 8, "water": -8, "park": 0, "slope": -9}      # effect in %
STEP = np.array([CHANGE[k][1] for k in DRIVERS])
BETA = np.log1p(np.array([TRUE[k] for k in DRIVERS]) / 100) / STEP
WIDTH, GRID = [.35, 1., 3., 8.], .25                                                                  # km: the widths of the hidden causes, and the grid they are drawn on
RAIL, n = DRIVERS.index("rail station"), len(DRIVERS)
part = [np.flatnonzero(sets == k) for k in NAMES]
xy_km = b[["x", "y"]].to_numpy() / 1000
code = pd.factorize(city)[0]
size = np.bincount(code)


def centred(v):
    """Minus the average of the city."""
    v = v.reshape(len(v), -1)
    return v - (np.stack([np.bincount(code, c) for c in v.T], 1) / size[:, None])[code]


def around_matrix():
    matrix, which = base.SETS_OF_NEIGHBOURS[0]
    return sparse.csr_matrix(matrix)[which], np.diff(matrix.indptr)[which] > 0


AROUND, SOME = around_matrix()
wide = pd.factorize(pd.MultiIndex.from_arrays([city, b.r6]))[0]
wide_n = np.bincount(wide)


def rail_columns(own):
    """The rail driver in place, in the surroundings and in the wider area, as in model_height.design."""
    mean = (np.bincount(code, own) / size)[code]
    return centred(np.column_stack([own, np.where(SOME, AROUND @ own, mean), (np.bincount(wide, own) / wide_n)[wide]]))


# ---------------------------------------------------------------- hidden causes like the real errors

def correlogram(e, rng, per_city=2500):
    """Correlation of the errors of two places, by the distance between them; every city counts the same."""
    edges, out = np.array([.2, .5, .8, 1.2, 1.8, 2.5, 3.5, 5, 7, 10, 15]), []
    for i in part:
        j = rng.choice(i, min(per_city, len(i)), replace=False)
        z = e[j] / e[i].std()
        pairs = cKDTree(xy_km[j]).query_pairs(edges[-1], output_type="ndarray")
        d = np.linalg.norm(xy_km[j][pairs[:, 0]] - xy_km[j][pairs[:, 1]], axis=1)
        k = np.digitize(d, edges) - 1
        ok = k >= 0
        out.append(np.bincount(k[ok], (z[pairs[ok, 0]] * z[pairs[ok, 1]]), len(edges) - 1) / np.maximum(np.bincount(k[ok], minlength=len(edges) - 1), 1))
    return np.sqrt(edges[1:] * edges[:-1]), np.mean(out, axis=0)


class Hidden:
    """Random surfaces: noise for every place, plus smooth surfaces of several widths, with the shares that fit the real errors best."""

    def __init__(self, e):
        self.sd = np.array([e[i].std() for i in part])
        self.kernel = []
        for w in WIDTH:
            r = np.arange(-int(np.ceil(3 * w / GRID)), int(np.ceil(3 * w / GRID)) + 1) * GRID
            k = np.exp(-(r[:, None] ** 2 + r ** 2) / (2 * w ** 2))
            self.kernel.append(k / np.sqrt((k ** 2).sum()))
        self.at = []
        for i in part:
            p = ((xy_km[i] - xy_km[i].min(0)) / GRID).round().astype(int)
            self.at.append((p, p.max(0) + 1))
        self.d, self.real = correlogram(e, np.random.default_rng(0))
        # the surfaces lose the average of their city, so their correlation is measured on drawn surfaces, not taken from a formula
        rng = np.random.default_rng(1)
        shapes = [np.mean([correlogram(self.surface(rng, m), rng, 1500)[1] for _ in range(3)], axis=0) for m in range(len(WIDTH))]
        a = nnls(np.column_stack(shapes), self.real)[0]
        self.share = np.r_[max(0, 1 - a.sum()), a] / max(1, a.sum())

    def surface(self, rng, m):
        """One smooth surface of width m, with variance one in every city."""
        out = np.empty(len(b))
        for i, (p, shape) in zip(part, self.at):
            pad = len(self.kernel[m]) // 2
            f = fftconvolve(rng.standard_normal(shape + 2 * pad), self.kernel[m], "valid")
            v = f[p[:, 0], p[:, 1]]
            out[i] = (v - v.mean()) / v.std()
        return out

    def draw(self, rng):
        e = np.sqrt(self.share[0]) * rng.standard_normal(len(b)) + sum(np.sqrt(s) * self.surface(rng, m) for m, s in enumerate(self.share[1:]) if s > 0)
        e = centred(e)[:, 0]
        for i, sd in zip(part, self.sd):
            e[i] *= sd / e[i].std()
        return e


# ---------------------------------------------------------------- one round

def stations():
    """Open stations of every city: position, and log(1 + stations it reaches), the two things the rail driver uses."""
    out = []
    for k in NAMES:
        s = pd.read_parquet(FOLDERS[k] / "stations_network.parquet").query("open")
        out.append((s[["x", "y"]].to_numpy(), np.log1p(s.reach.to_numpy())))
    return out


def rail(places):
    out = np.zeros(len(b))
    for i, (p, reach) in zip(part, places):
        d, j = cKDTree(p).query(b.loc[i, ["x", "y"]].to_numpy(), k=min(8, len(p)))
        out[i] = (near(WALK * d) * reach[j]).max(axis=1)
    return out


AREA = pd.factorize(pd.MultiIndex.from_arrays([city, b.r8]))[0]


def tallest(height, i):
    """The hexagons of a city (rows i) that lie in the tallest tenth of its areas of 70 ha."""
    h = (np.bincount(AREA, height) / np.bincount(AREA))[AREA]
    return i[h[i] >= np.quantile(h[i], .9)]


def in_tallest(places, height):
    """Part of the stations of a city that stand in the tallest tenth of areas, in %, average of the cities."""
    out = []
    for i, (p, _) in zip(part, places):
        d, j = cKDTree(b.loc[i, ["x", "y"]].to_numpy()).query(p)
        out.append(100 * np.isin(i[j[d < 500]], tallest(height, i)).mean())                           # stations next to a built place only
    return np.mean(out)


def rounds(placement, first, count):
    X = design(own=mh.PRESENT)                                                                        # made in task 5, with the present centres
    columns = [*DRIVERS, *(f"{k}, surroundings" for k in mh.NEARBY), *(f"{k}, wider area" for k in mh.NEARBY)]
    j3 = [RAIL, columns.index("rail station, surroundings"), columns.index("rail station, wider area")]
    beta = fit(*sums(X, Y))[0][:, 0]
    hidden = Hidden(Y[:, 0] - X @ beta)
    tau = spread(mh.FLOORS, own=mh.PRESENT)[0]["sd between cities"].to_numpy() / np.abs(STEP)
    context = np.r_[np.zeros(n), beta[n:]]                                                            # the part of the surroundings and the wider area, as fitted
    today = stations()
    assert np.abs(rail_columns(rail(today)) - X[:, j3]).max() < 1e-9                                  # the driver is rebuilt exactly
    xx0, out, share = sums(X, Y)[0], [], []
    for r in range(first, first + count):
        rng = np.random.default_rng([{"today": 0, "anywhere": 1, "tall": 2}[placement], r])
        e, own = hidden.draw(rng), BETA + tau * rng.standard_normal((len(NAMES), n))
        Z = X
        if placement != "today":
            before = e + np.concatenate([X[i][:, :n] @ np.where(np.arange(n) == RAIL, 0, own[g]) for g, i in enumerate(part)])[np.argsort(np.concatenate(part))]
            moved = []
            for i, (p, reach) in zip(part, today):
                k = rng.choice(i, len(p), replace=len(p) > len(i))
                if placement == "tall":
                    top, half = tallest(before, i), len(p) // 2
                    k[:half] = rng.choice(top, half, replace=half > len(top))
                moved.append((b.loc[k, ["x", "y"]].to_numpy(), rng.permutation(reach)))
            Z = X.copy()
            Z[:, j3] = rail_columns(rail(moved))
        y = e + Z @ context
        for g, i in enumerate(part):
            y[i] += Z[i][:, :n] @ own[g]
        share.append(in_tallest(today if placement == "today" else moved, y))
        xx, xy = (xx0 if Z is X else sums(Z, Y)[0]), np.stack([Z[i].T @ y[i] for i in part])
        w, se, _ = fit(xx, xy)
        out.append(pd.DataFrame({"round": r, "driver": DRIVERS, "equation": "the model", "w": w[:n], "se": se[:n]}))
        for name, use in {"without surroundings and wider area": list(range(n)), "without the wider area": list(range(n + len(mh.NEARBY)))}.items():
            w, se, _ = fit(xx[:, use][:, :, use], xy[:, use])
            out.append(pd.DataFrame({"round": r, "driver": ["rail station"], "equation": name, "w": [w[RAIL]], "se": [se[RAIL]]}))
    t = pd.concat(out).assign(placement=placement)
    t.to_parquet(OUT / f"height_simulation_{placement}_{first}.parquet")
    print(f"{placement}: stations in the tallest tenth of areas {np.mean(share):.0f}% (in our cities {in_tallest(today, Y[:, 0]):.0f}%)")
    if first == 0:
        made = np.mean([correlogram(hidden.draw(np.random.default_rng(100 + i)), np.random.default_rng(i))[1] for i in range(3)], axis=0)
        print("correlation of the errors by distance\n" + pd.DataFrame({"km": hidden.d, "real": hidden.real, "made up": made}).round(2).T.to_string())
        print("share of the hidden causes: noise and widths", dict(zip(["place", *WIDTH], hidden.share.round(2))), "| spread of the true effects between cities, in logs", dict(zip(DRIVERS, (tau * np.abs(STEP)).round(3))))
    print(placement, first, count, "done", flush=True)


def table():
    t = pd.concat([pd.read_parquet(f) for f in sorted(OUT.glob("height_simulation_*_*.parquet"))]).drop_duplicates(["placement", "round", "driver", "equation"])
    step, true = t.driver.map(dict(zip(DRIVERS, STEP))), t.driver.map(dict(zip(DRIVERS, BETA)))
    reach = student.ppf(.975, len(NAMES) - 1) * t.se
    t = t.assign(true=t.driver.map(TRUE), effect=100 * np.expm1(t.w * step), hit=(t.w - true).abs() <= reach, zero=t.w.abs() > reach, width=200 * reach * step.abs())
    g = t.groupby(["placement", "equation", "driver"], sort=False)
    r = g.agg(rounds=("round", "size"), true=("true", "first"), average=("effect", "mean"), middle_low=("effect", lambda v: v.quantile(.05)), middle_high=("effect", lambda v: v.quantile(.95)), contains=("hit", lambda v: 100 * v.mean()), finds=("zero", lambda v: 100 * v.mean()))
    r["average error"] = r.average - r.true
    r["error of the average"] = g.effect.std() / np.sqrt(r["rounds"])
    r["well measured"] = (r["average error"].abs() <= np.where(r.true == 0, 2, r.true.abs() / 4)) & (r.contains >= 90)
    print(r.round(1).to_string())
    r.to_csv(OUT / "height_simulation.csv")


if __name__ == "__main__":
    table() if sys.argv[1] == "table" else rounds(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
