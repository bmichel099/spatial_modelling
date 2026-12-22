"""Did building density grow faster around new rail stations in Kuala Lumpur? (check of the model's lever sizes)

New stations: MRT Kajang line (Dec 2016 / Jul 2017) and the LRT Kelana Jaya and Ampang extensions (Oct 2015 - Jun 2016).
Outcome: GFA per hectare in June 2016 and June 2023 per H3 res-9 hexagon (Google Open Buildings 2.5D Temporal, kl_temporal.py).
Treated: hexagons within 800 m of a new station and more than 1.5 km from an older one. Comparison: hexagons more than
2 km from every station, new, old or planned, matched on 2016 density (6 classes) and distance to the centre (5 classes).
Checks: older stations; Putrajaya line stations (opened Jun 2022 / Mar 2023: almost no time to respond); LRT3 stations not yet open in 2023.
95% ranges: bootstrap over 2 km blocks. Output: data/out/kl_before_after.json"""
import sys, re, json, numpy as np, pandas as pd, geopandas as gpd, h3
from pathlib import Path
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA
O = DATA / "out_kl"; t = pd.read_parquet(O / "hex_truth.parquet")[["h3", "x", "y", "cell_area_m2", "gfa", "water_share", "parks_share"]].rename(columns={"gfa": "g23"})
for y in (2016, 2019): t = t.merge(pd.read_parquet(O / f"temporal_{y}.parquet")[["h3", "gfa"]].rename(columns={"gfa": f"g{y-2000}"}), on="h3")
t["r9"] = [h3.cell_to_parent(c, 9) for c in t.h3]; A = t.cell_area_m2
t["wa"], t["pa"] = t.water_share * A, t.parks_share * A
c = t.groupby("r9").agg(x=("x", "mean"), y=("y", "mean"), a=("cell_area_m2", "sum"), g16=("g16", "sum"), g19=("g19", "sum"), g23=("g23", "sum"), wa=("wa", "sum"), pa=("pa", "sum"), n=("h3", "size")).reset_index()
c = c[(c.n >= 5) & (c.wa / c.a < .3) & (c.pa / c.a < .3)].copy()
st = gpd.read_parquet(DATA / "raw_kl" / "overture_transit.parquet"); st = st[st["mode"].isin(["metro", "rail"])]
LRT3 = {"Kayu Ara", "BU11", "BU 11 (Bandar Utama 11)", "Damansara Idaman", "Kerjaya", "Glenmarie 2", "Stadium Shah Alam", "Seksyen 7 Shah Alam", "UiTM Shah Alam", "Pasar Klang", "Jalan Meru", "Bandar Baru Klang", "Klang Jaya", "Seri Andalas", "Bandar Bukit Tinggi", "Johan Setia"}
def kind(n):
    n = n if isinstance(n, str) else ""
    if n in LRT3: return "not open by 2023"
    m = re.match(r"(KG|KJ|SP|PY)(\d+)", n)
    if m:
        l, k = m.group(1), int(m.group(2))
        if l == "KG": return "new 2015-17"
        if l == "KJ": return "new 2015-17" if k >= 25 else "older"
        if l == "SP": return "new 2015-17" if k >= 19 else "older"
        if l == "PY": return "opened 2022-23"
    if re.match(r"(AG|MR|KA|KB|KC|KD)\d+", n): return "older"
    return None
st["kind"] = [kind(n) for n in st.name]; print(st.kind.value_counts(dropna=False).to_dict())
q = np.c_[c.x, c.y]; D = {k: cKDTree(np.c_[g.geometry.x, g.geometry.y]).query(q)[0] for k, g in st[st.kind.notna()].groupby("kind")}
anyd = cKDTree(np.c_[st.geometry.x, st.geometry.y]).query(q)[0]
cx, cy = gpd.GeoSeries(gpd.points_from_xy([101.6936], [3.1478]), crs="EPSG:4326").to_crs("EPSG:32647").iloc[0].coords[0]
c["dc"] = np.hypot(c.x - cx, c.y - cy) / 1000; c["f16"], c["f19"], c["f23"] = c.g16 / c.a * 1e4, c.g19 / c.a * 1e4, c.g23 / c.a * 1e4
c["q1"] = pd.qcut(c.f16.rank(method="first"), 6, labels=False); c["q2"] = pd.qcut(c.dc, 5, labels=False)
c["block"] = (c.x // 2000).astype(int).astype(str) + "_" + (c.y // 2000).astype(int).astype(str)
grp = {"new stations (open 6-7 years)": (D["new 2015-17"] < 800) & (D["older"] > 1500) & (D["opened 2022-23"] > 1500),
       "older stations": (D["older"] < 800) & (D["new 2015-17"] > 1500) & (D["opened 2022-23"] > 1500),
       "stations opened 2022-23": (D["opened 2022-23"] < 800) & (D["older"] > 1500) & (D["new 2015-17"] > 1500),
       "stations not open by 2023": (D["not open by 2023"] < 800) & (D["older"] > 1500) & (D["new 2015-17"] > 1500)}
ctl = anyd > 2000
low = c.f16 < c.f16.median()                                    # little built in 2016: closest to a new neighbourhood
grp["new stations, little built in 2016"] = grp["new stations (open 6-7 years)"] & low; grp["new stations, already built up in 2016"] = grp["new stations (open 6-7 years)"] & ~low
def est(T, C, e="f23"):
    k = ["q1", "q2"]; m = C.groupby(k)[["f16", e]].agg(["mean", "size"]); m.columns = ["c0", "n", "c1", "n1"]
    j = T.merge(m[m.n >= 10][["c0", "c1"]], left_on=k, right_index=True); return j.f16.mean(), (j[e] - j.f16).mean(), (j.c1 - j.c0).mean(), len(j)
def one(kv):
    n_, mask = kv; rng = np.random.default_rng(0)
    T, C = c[mask], c[ctl]; b0, dt, dc_, nn = est(T, C); bs = []
    tb, cb = {k: g for k, g in T.groupby("block")}, {k: g for k, g in C.groupby("block")}; tk, ck = list(tb), list(cb)
    for _ in range(300):
        t_ = pd.concat([tb[k] for k in rng.choice(tk, len(tk))]); c_ = pd.concat([cb[k] for k in rng.choice(ck, len(ck))]); r_ = est(t_, c_); bs.append((r_[1] - r_[2]) / r_[0])
    lo, hi = np.quantile(bs, [.025, .975]); e19 = est(T, C, "f19")
    o = {"hexagons": nn, "gfa_ha_2016": round(b0), "change_2016_23": round(dt), "comparison_change": round(dc_), "extra_growth": round((dt - dc_) / b0, 3), "range95": [round(lo, 3), round(hi, 3)], "extra_growth_to_2019": round((e19[1] - e19[2]) / b0, 3)}
    print(f"{n_:32s} n={nn:4d} 2016 {b0:6.0f} m2/ha | change {dt:+6.0f} vs comparison {dc_:+6.0f} | extra growth {(dt-dc_)/b0:+.1%} [{lo:+.1%}, {hi:+.1%}] | by 2019 {o['extra_growth_to_2019']:+.1%}", flush=True); return n_, o
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: out = dict(ex.map(one, grp.items()))
json.dump(out, open(DATA / "out" / "kl_before_after.json", "w"), indent=1)
print("all hexagons: GFA", c[["g16", "g19", "g23"]].sum().div(1e6).round(1).to_dict(), "| comparison", int(ctl.sum()))

trx = c.iloc[cKDTree(q).query(gpd.GeoSeries(gpd.points_from_xy([101.7190], [3.1424]), crs="EPSG:4326").to_crs("EPSG:32647").iloc[0].coords[0], k=3)[1]]
print("can the data see change? Tun Razak Exchange (built since 2016), GFA per ha 2016/2019/2023:", trx[["f16", "f19", "f23"]].round(0).to_numpy().tolist())
