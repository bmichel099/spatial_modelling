"""Shared model table at H3 resolution 9 (~9 ha): observed density and worldwide drivers for every city set.

Used by s17_split_model.py (current model, v0.9), s11_v06.py (v0.8, kept for comparison) and the diagnostics.
- c: every res-9 cell; b: built cells only (coverage > 5%, < 50% large water or park, >= 3 res-10 children)
- WORLD: driver columns, LABEL: their names, KW: LightGBM settings
"""
import os, json, numpy as np, pandas as pd, lightgbm as lgb, h3, shap
from config import OUT

WORLD = ["log_cma_car", "log_fma_car", "t_centre_car", "d_centre_km", "d_rail_m", "d_metro_m", "d_tram_m", "stops_800",
         "nach_4800", "integ_800", "node_density_800", "d_water_km", "d_park_km", "d_motorway_km",
         "main_road_800", "d_main_road_m"]   # v0.8: main roads (s15_main_roads.py)
LABEL = {"log_cma_car": "jobs reachable by car", "log_fma_car": "residents reachable by car", "t_centre_car": "car time to centre",
         "d_centre_km": "distance to centre", "d_rail_m": "distance to train station", "d_metro_m": "distance to metro",
         "d_tram_m": "distance to tram stop", "stops_800": "stops within 800 m", "nach_4800": "city-scale street choice",
         "integ_800": "local street integration", "node_density_800": "junction density", "d_water_km": "distance to water",
         "d_park_km": "distance to park", "d_motorway_km": "distance to motorway",
         "main_road_800": "main roads within 800 m", "d_main_road_m": "distance to main road"}
KW = dict(learning_rate=0.03, n_estimators=400, num_leaves=15, min_child_samples=50, subsample=0.7, subsample_freq=1,
          colsample_bytree=0.6, reg_lambda=5.0, verbose=-1, n_jobs=int(os.environ.get("N_JOBS", 4)))

from config import DATA
# ground truth kinds: official (3D BAG + BAG), satellite (Google Open Buildings), footprint (Overture footprints with
# OpenStreetMap floors/heights, else GHSL heights). Satellite and footprint cities are treated the same way.
SETS = {"nl": (DATA / "out", "official"), "kl": (DATA / "out_kl", "satellite"),
        "dxb": (DATA / "out_dxb", "satellite"), "ruh": (DATA / "out_ruh", "satellite"),
        "ldn": (DATA / "out_ldn", "satellite"),   # London, Sydney, Tokyo, New York, Prague: footprint truth (Overture + OSM heights)
        "syd": (DATA / "out_syd", "satellite"), "tyo": (DATA / "out_tyo", "satellite"),
        "nyc": (DATA / "out_nyc", "satellite"), "prg": (DATA / "out_prg", "satellite"),
        "mnl": (DATA / "out_mnl", "satellite"), "rom": (DATA / "out_rom", "satellite"),   # v1.0
        "sel": (DATA / "out_sel", "satellite"), "sgp": (DATA / "out_sgp", "satellite")}
SETS = {k: v for k, v in SETS.items() if k not in os.environ.get("SKIP_SETS", "").split(",")}   # for trial runs
USE_COLS = ["gfa_known", "gfa_res", "gfa_office", "gfa_industrial", "gfa_hotel", "gfa_other"]
def res9(out, truth_kind):
    t = pd.read_parquet(out / "model_table.parquet")
    truth = pd.read_parquet(out / "hex_truth.parquet")
    for k in USE_COLS: truth[k] = truth[k] if k in truth else 0.0
    n = pd.read_parquet(out / "network_hex.parquet")
    n["stops_800"] = sum(n.get(f"cc_{m}_800_nw", 0) for m in ("rail", "metro", "tram", "bus"))
    t = t.merge(pd.read_parquet(out / "main_roads_hex.parquet"), on="h3", how="left")
    t = t.merge(truth[["h3", "foot"] + USE_COLS], on="h3", how="left").merge(n[["h3", "stops_800"]], on="h3", how="left")
    t["r9"] = [h3.cell_to_parent(c, 9) for c in t.h3]
    t["hw"] = t.height.fillna(0) * t.foot
    t["wa"] = t.water_share * t.cell_area_m2; t["pa"] = t.parks_share * t.cell_area_m2
    t["ghsl_gfa"] = t.ghsl_fsi.fillna(0) * t.cell_area_m2
    t["x9"] = t.x * t.cell_area_m2; t["y9"] = t.y * t.cell_area_m2
    sums = ["gfa", "foot", "cell_area_m2", "hw", "wa", "pa", "ghsl_gfa", "x9", "y9"] + USE_COLS
    c = t.groupby("r9").agg(city=("city", lambda s: s.mode()[0]), n=("h3", "size"), **{k: (k, "sum") for k in sums},
                            **{f: (f, "mean") for f in WORLD}).reset_index()
    c["truth"] = truth_kind
    return c
c = pd.concat([res9(o, k) for o, k in SETS.values() if (o / "model_table.parquet").exists() and (o / "network_hex.parquet").exists()], ignore_index=True)
A = c.cell_area_m2
c["fsi"] = c.gfa / A; c["gsi"] = (c.foot / A).clip(upper=1); c["storeys"] = np.where(c.foot > 0, c.gfa / c.foot, np.nan)
c["height"] = np.where(c.foot > 0, c.hw / c.foot, np.nan); c["water"] = c.wa / A; c["parks"] = c.pa / A
c["ghsl_fsi"] = c.ghsl_gfa / A; c["x"] = c.x9 / A; c["y"] = c.y9 / A
c["block"] = c.city + "_" + (c.x // 2000).astype(int).astype(str) + "_" + (c.y // 2000).astype(int).astype(str)
sh = {u: np.where(c.gfa_known > 0, c[f"gfa_{u}"] / c.gfa_known, 0) for u in ("res", "office", "industrial", "other", "hotel")}
c["use"] = np.select([sh["res"] >= .75, sh["office"] >= .75, sh["industrial"] >= .75, (sh["other"] + sh["hotel"]) >= .75],
                     ["residential", "office", "industrial", "other"], "mixed")
c.loc[c.gfa_known <= 0, "use"] = "none"
c.loc[c.truth == "satellite", "use"] = "unknown"
c["built"] = (c.gsi > .05) & (c.water < .5) & (c.parks < .5) & (c.n >= 3)
c["mask"] = np.select([c.water >= .5, c.parks >= .5, c.gsi <= .05], ["water", "park", "little or no building"], "")
# city-scale drivers relative to their own city (v0.6.1): absolute values mostly tell cities/countries apart
# (all Kuala Lumpur sites fell outside the Dutch range); relative values describe position within the city
radius = c.groupby("city").cell_area_m2.sum().pipe(lambda a: np.sqrt(a / np.pi) / 1000)
b = c[c.built].reset_index(drop=True); b["y_"] = np.log(b.fsi)
med = b.groupby("city")[["log_cma_car", "log_fma_car", "t_centre_car"]].transform("median")
b["rel_cma_car"] = b.log_cma_car - med.log_cma_car; b["rel_fma_car"] = b.log_fma_car - med.log_fma_car
b["rel_t_centre_car"] = b.t_centre_car / med.t_centre_car; b["rel_d_centre"] = b.d_centre_km / b.city.map(radius)
# station distances matter at walking / short-ride scale; beyond 5 km = 'no station of this type nearby'. Without the cap,
# a city with no trams (Kuala Lumpur, Utrecht after its light rail is counted as metro) is identified by its tram distance.
for k in ("d_rail_m", "d_metro_m", "d_tram_m"): b[k] = b[k].clip(upper=5000)
# v0.7: neighbourhood context = mean log FSI of built sites 2–4 rings away (≈0.6–1.4 km), the site and its immediate
# neighbours excluded. For a new edge-of-city neighbourhood this is the known density of the existing surroundings.
# It raised R² most of all candidates and made the model transfer between countries (docs/accuracy_review_v1.md).
_ly = dict(zip(b.r9, b.y_))
def _ring_mean(cell):
    v = [_ly[x] for k in (2, 3, 4) for x in h3.grid_ring(cell, k) if x in _ly]
    return float(np.mean(v)) if v else np.nan
b["ctx_logfsi"] = [_ring_mean(x) for x in b.r9]
WORLD = WORLD + ["ctx_logfsi"]
LABEL["ctx_logfsi"] = "density of surrounding area"
WORLD = [f for f in WORLD if f not in ("log_cma_car", "log_fma_car", "t_centre_car", "d_centre_km")] + ["rel_cma_car", "rel_fma_car", "rel_t_centre_car", "rel_d_centre"]
LABEL.update({"rel_cma_car": "jobs reachable by car", "rel_fma_car": "residents reachable by car",
              "rel_t_centre_car": "car time to centre", "rel_d_centre": "distance to centre"})
print("res-9 cells", len(c), "built", len(b), b.groupby("city").size().to_dict(), flush=True)
