"""The benchmark on the page of a masterplan: how finished projects stand to the buildings in the 900 m around them. Rule and test were written first: docs/masterplan_tool.md,
section 12. It is a record of what was built. No equation takes part, and the expected floors of the page do not use it.

The projects, their rings and their floors come from project_results.csv (project_model.py).

Output: ../project_benchmark.csv, read by masterplan.py
  group                 ring 1 to 3 (1 near the centre) and all: the 101 projects drawn without looking at height; known: the 34 that were listed because people know them;
                        and every city: its own drawn projects, for the test only
  low, middle, high     floors / floors around: one in ten below, the average on the log scale, one in ten above
  below, inside, above  the test: where the projects of the group lie if the low and the high figure of their ring come from the other city groups (known: from the other known ones)
  one range             projects inside with one range for all rings instead

Run from pipeline/:  python3 checks/project_benchmark.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from planned_projects import SET_OF

OUT = HERE.parent / "project_benchmark.csv"
three = lambda v: (v.quantile(.1), np.exp(np.log(v).mean()), v.quantile(.9))


def place(d, one_range=False, group="set"):
    """-1, 0 or 1 for every project: below, between or above the low and the high figure of the projects in the other cities, of its own ring or of all rings."""
    def of(r):
        low, _, high = three(d.ratio[(d[group] != r[group]) & (one_range | (d.ring == r.ring))])
        return int(r.ratio > high) - int(r.ratio < low)
    return d.apply(of, axis=1)


if __name__ == "__main__":
    d = pd.read_csv(HERE / "project_results.csv")
    d = d.assign(set=d.city.map(SET_OF), ratio=d.observed / d.around)
    drawn, known = (d[d.list == k].reset_index(drop=True) for k in ("drawn", "known"))
    drawn, known = drawn.assign(at=place(drawn), one=place(drawn, True)), known.assign(at=place(known, True))
    counted = lambda name, q: {"group": name, "projects": len(q), "cities": q.city.nunique(), "below": (q["at"] == -1).sum(), "inside": (q["at"] == 0).sum(), "above": (q["at"] == 1).sum()}
    record = lambda name, q: counted(name, q) | dict(zip(("low", "middle", "high"), three(q.ratio))) | ({"one range": (q.one == 0).sum()} if "one" in q else {})
    t = pd.DataFrame([record(f"ring {r}", drawn[drawn.ring == r]) for r in (1, 2, 3)] + [record("all", drawn), record("known", known)] + [counted(k, q) for k, q in drawn.groupby("city")])
    t = t[["group", "projects", "cities", "low", "middle", "high", "below", "inside", "above", "one range"]].astype({"one range": "Int64"})
    t.round(5).to_csv(OUT, index=False)
    print(t.round(3).to_string(index=False, na_rep=""))
    others = drawn.apply(lambda r: ((drawn.set != r.set) & (drawn.ring == r.ring)).sum(), axis=1)
    alike = (.8 * (others - 1) / (others + 1)).groupby(drawn.ring).sum()                              # what figures from so few projects hold on average if all cities are alike (order statistics)
    print(f"if all cities were alike, so few projects would hold {alike.sum():.1f} of {len(drawn)}, by ring {', '.join(f'{v:.1f}' for v in alike)}")
    print("with each of the four Dutch cities on its own:", (place(drawn, group="city") == 0).sum(), "inside by ring,", (place(drawn, True, "city") == 0).sum(), "with one range")
    low, _, high = three(drawn.ratio)
    print(f"of the known projects, {known.ratio.between(low, high).sum()} of {len(known)} lie inside the range of all drawn ones, {(known.ratio > high).sum()} above")
    towers = drawn.city.isin(["seoul", "istanbul"])
    print("Seoul and Istanbul:", counted("", drawn[towers]), "| others:", counted("", drawn[~towers]))
    print(drawn[drawn["at"] != 0].sort_values("ratio")[["city", "ring", "in English", "observed", "around", "ratio", "at"]].round(2).to_string(index=False))
