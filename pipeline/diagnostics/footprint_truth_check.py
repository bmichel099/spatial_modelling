"""How good is the footprint-based ground truth (used for Dubai and Riyadh)? Compare it with official Dutch data at
H3 res 9 and res 8: rank correlation, log correlation and median ratio, alongside GHSL alone."""
import sys, numpy as np, pandas as pd, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA
o = pd.read_parquet(DATA / "out" / "hex_truth.parquet")[["h3", "city", "gfa", "foot", "cell_area_m2", "water_share", "parks_share", "ghsl_fsi"]]
f = pd.read_parquet(DATA / "out" / "hex_truth_footprint.parquet")[["h3", "gfa", "foot"]].rename(columns={"gfa": "gfa_fp", "foot": "foot_fp"})
t = o.merge(f, on="h3"); t["ghsl_gfa"] = t.ghsl_fsi.fillna(0) * t.cell_area_m2
for res in (9, 8):
    t["p"] = [h3.cell_to_parent(x, res) for x in t.h3]
    g = t.groupby("p")[["gfa", "gfa_fp", "ghsl_gfa", "foot", "foot_fp", "cell_area_m2"]].sum()
    g = g[(g.foot / g.cell_area_m2 > .05) & (g.cell_area_m2 > .5 * h3.average_hexagon_area(res, unit="m^2"))]
    for name, col in (("footprints + OSM/GHSL heights", "gfa_fp"), ("GHSL only", "ghsl_gfa")):
        ok = g[col] > 0
        print(f"res {res} | {name:30s} rank corr {g.gfa[ok].corr(g[col][ok], method='spearman'):.2f} | log corr {np.corrcoef(np.log(g.gfa[ok]), np.log(g[col][ok]))[0,1]:.2f} | median ratio {np.median(g[col][ok] / g.gfa[ok]):.2f}")
    print(f"res {res} | coverage from footprints: rank corr {g.foot.corr(g.foot_fp, method='spearman'):.2f}, median ratio {np.median(g.foot_fp / g.foot):.2f}")
