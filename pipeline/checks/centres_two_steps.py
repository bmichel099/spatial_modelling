"""Would a two-step model predict GFA better: first how likely a centre is, then the density of centres and of other places?

Prediction = chance x density if a centre + (1 - chance) x density if not. "Declared" = the plan states that the site will be
a centre, so the chance is 0 or 1. Empty ~70 ha sites, average over cities. Run (after centres.py): python3 checks/centres_two_steps.py
"""
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import centres
import model_v20 as m
import tree_model as tm

b, FOLD = m.b, m.area_folds()
sites = pd.read_parquet(m.OUT / "centres.parquet").set_index("r8")
is_centre, chance = b.r8.map(sites.centre).to_numpy(bool), b.r8.map(sites.chance).to_numpy()


def trees(names, rows, target, rounds):
    limits = [int(k in ("amen", "dif_amen")) for k in names]
    return lgb.LGBMRegressor(**{**tm.TREES, "n_estimators": rounds}, n_jobs=4, monotone_constraints=limits).fit(tm.inputs(rows, 0, names), target[rows])


def predict(names, how):
    out = np.zeros(len(b))
    for k in range(m.FOLDS):
        test, train = FOLD == k, FOLD != k
        if how == "one step":
            out[test] = sum(tm.predict(tm.fit(train, names, jobs=4), test, 8))
            continue
        slope, _ = tm.fit(train, names, jobs=4)
        rest = m.y - slope * b.ctx0
        rest = pd.Series(rest - m.city_mean(rest, train), index=b.index)
        level = []
        for group, rounds in ((is_centre, 250), (~is_centre, 400)):
            rows = train & group
            t = trees(names, rows, rest, rounds)
            fitted, weight = t.predict(tm.inputs(rows, 0, names)), m.area[rows]
            smear = (np.exp(rest[rows]) * weight).sum() / (np.exp(fitted) * weight).sum()       # mean, not median, density
            level.append(np.exp(t.predict(tm.inputs(test, 8, names))) * smear)
        p = chance[test] if how == "two steps" else is_centre[test].astype(float)
        out[test] = slope * b.ctx8.to_numpy()[test] + np.log(p * level[0] + (1 - p) * level[1])
    return out


result = {}
for tag, names in (("without amenities", centres.INPUTS), ("with amenities", tm.INPUTS)):
    for how in ("one step", "two steps", "declared"):
        p = predict(names, how)
        a, s = m.accuracy(p, "70 ha"), m.sites(p, "70 ha")
        c = s.site.map(sites.centre).to_numpy(bool)
        r = {"typical_error": a["mean"]["median_error"], "r2": a["mean"]["r2"], "centres_predicted_over_observed": float(s.pred[c].sum() / s.obs[c].sum()),
             "centres_typical_error": float((s.pred / s.obs - 1).abs()[c].groupby(s.city[c]).median().mean())}
        result[f"{how}, {tag}"] = r
        print(f"{how + ', ' + tag:32s}", {k: round(v, 3) for k, v in r.items()}, flush=True)
(m.OUT / "centres_two_steps.json").write_text(json.dumps(result, indent=1))
