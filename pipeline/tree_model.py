"""The tree model of v0.9 to v1.5: a baseline from the surroundings times an uplift from gradient-boosted trees (LightGBM).

Not the tool's model any more (model.py is). It is kept for two jobs that need a flexible model:
- a yardstick: how much of what can be predicted from the same variables does the one regression capture? (Fudenberg et al.,
  https://scispace.com/papers/measuring-the-completeness-of-theories-1mdpci6lzv; checks/validation_v20.py trees)
- the first step of the centre premium, where double machine learning asks for flexible predictions (centres.py, checks/ceiling.py)
The earlier checks that led to today's variables (checks/variables.py and others) were run with it and still are.
"""
import lightgbm as lgb

import base as m
from model_table import SITE_DRIVERS, TESTED

b = m.b
DRIVERS = [*SITE_DRIVERS, "amen"]
LABEL = {k: v[0] for k, v in SITE_DRIVERS.items()} | TESTED | {"amen": "amenities per hectare", "ctx": m.SURROUNDINGS}
INPUTS = DRIVERS + ["ctx"] + [f"dif_{k}" for k in DRIVERS]          # own values, density of surroundings, differences
TREES = dict(learning_rate=0.03, n_estimators=400, num_leaves=15, min_child_samples=50, subsample=0.7, subsample_freq=1,
             colsample_bytree=0.6, reg_lambda=5.0, verbose=-1)


def inputs(rows, view=0, names=INPUTS):
    """Model inputs for the given hexagons, with the surroundings taken from the given view."""
    source = [f"ctx{view}" if k == "ctx" else k.replace("dif_", f"dif{view}_") for k in names]
    return b.loc[rows, source].set_axis(names, axis=1)


def fit(train, names=INPUTS, weight=None, jobs=1):
    """Baseline slope (within cities) and the uplift trees, from the training hexagons only. More amenities never lower GFA."""
    x, t = b.ctx0 - m.city_mean(b.ctx0, train), m.y - m.city_mean(m.y, train)
    slope = float((x * t)[train].sum() / (x * x)[train].sum())
    rest = m.y - slope * b.ctx0
    rest = (rest - m.city_mean(rest, train))[train]
    trees = lgb.LGBMRegressor(**TREES, n_jobs=jobs, monotone_constraints=[int(k in ("amen", "dif_amen")) for k in names])
    return slope, trees.fit(inputs(train, 0, names), rest, sample_weight=None if weight is None else weight[train])


def predict(model, rows, view=0):
    """Log density before levelling: baseline and uplift."""
    slope, trees = model
    return slope * b.loc[rows, f"ctx{view}"].to_numpy(), trees.predict(inputs(rows, view, trees.feature_name_))
