"""Monocentric fit on ring averages (how classic studies measure it) vs on individual districts (official Dutch data)."""
import sys, numpy as np, pandas as pd, h3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import OUT
t = pd.read_parquet(OUT / "model_table.parquet"); t = t[t.built]
t["r8"] = [h3.cell_to_parent(c, 8) for c in t.h3]
def r2(y, p): return 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2)
for c, tc in t.groupby("city"):
    a = tc.groupby("r8").agg(gfa=("gfa", "sum"), area=("cell_area_m2", "sum"), d=("d_centre_km", "mean"), n=("h3", "size"))
    a = a[a.n >= 4]; y = np.log(a.gfa / a.area)
    b = np.polyfit(a.d, y, 1); rd = r2(y.to_numpy(), np.polyval(b, a.d.to_numpy()))
    tc = tc.assign(ring=np.floor(tc.d_centre_km))
    ring = tc.groupby("ring").agg(gfa=("gfa", "sum"), area=("cell_area_m2", "sum")); ring = ring[ring.area > 1e6]
    yr = np.log(ring.gfa / ring.area); br = np.polyfit(ring.index, yr, 1); rr = r2(yr.to_numpy(), np.polyval(br, ring.index.to_numpy()))
    print(f"{c:10s} R2 on 1 km ring averages = {rr:.2f} ({len(ring)} rings, density falls {100*(1-np.exp(br[0])):.0f}% per km) | R2 on districts = {rd:.2f} ({len(a)} districts)")
