"""How much does a pure monocentric density gradient explain, city by city?

Same satellite data everywhere (GHSL 2020 built volume, 2018 net building height), same unit (H3 res-8 districts,
≈0.7 km², with >= 5% built surface), same core-urban-area rule (GHSL urban centre containing the CBD point).
Model (Clark 1951 negative exponential): ln(density) = a - b * distance_to_CBD. Reported: R² for
  gross FSI (built volume / 3 m / district area) and building height, with the stated CBD and with the single
  best-fitting centre (grid search over the 20% densest districts – an in-sample upper bound for any one centre).
For the Dutch cities the same is done with official 3D BAG FSI (built hexagons summed to districts).
Output: data/out/monocentric_test.csv
"""
import sys, numpy as np, pandas as pd, h3, rasterio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rasterio.windows import from_bounds
from scipy import ndimage
from pyproj import Transformer
from config import OUT, GHSL_SMOD_2020, GHSL_V_2020, GHSL_H_2018, GHSL, PROXY, PROXY_HOSTPORT
GHSL_S_2020 = f"{GHSL}/ghs-built-s/r2023a/54009/100m/2020/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0.tif"

CBD = {  # stated CBD / main centre (lon, lat)
    "Amsterdam": (4.8913, 52.3731), "Rotterdam": (4.4792, 51.9225), "Den Haag": (4.3133, 52.0799),
    "Utrecht": (5.1214, 52.0907), "Kuala Lumpur": (101.7117, 3.1579),   # KLCC
    "Dubai": (55.2826, 25.2125),                                          # DIFC / Sheikh Zayed Road
    "Riyadh": (46.6745, 24.7114),                                         # Olaya / King Fahd Road
}
to_moll = Transformer.from_crs("EPSG:4326", "ESRI:54009", always_xy=True)
to_ll = Transformer.from_crs("ESRI:54009", "EPSG:4326", always_xy=True)
ENV = dict(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR")

def window(url, x0, y0, x1, y1):
    with rasterio.Env(**ENV), rasterio.open("/vsicurl/" + url) as src:
        w = from_bounds(x0, y0, x1, y1, src.transform).round_offsets().round_lengths()
        a = src.read(1, window=w).astype(float); tr = src.window_transform(w); nod = src.nodata
    if nod is not None: a[a == nod] = np.nan
    return a, tr

def r2(y, p): return 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2)
def grad_r2(dist, y):
    b = np.polyfit(dist, y, 1); return r2(y, np.polyval(b, dist)), -b[0]

rows = []
for city, (lon, lat) in CBD.items():
    mx, my = to_moll.transform(lon, lat); R = 40_000
    smod, trs = window(GHSL_SMOD_2020, mx - R, my - R, mx + R, my + R)
    lab, _ = ndimage.label(smod == 30, structure=np.ones((3, 3)))
    c, r = ~trs * (mx, my); uc = lab == lab[int(r), int(c)]
    vol, tr = window(GHSL_V_2020, mx - R, my - R, mx + R, my + R)
    hgt, _ = window(GHSL_H_2018, mx - R, my - R, mx + R, my + R)
    bs, _ = window(GHSL_S_2020, mx - R, my - R, mx + R, my + R)
    rr, cc = np.indices(vol.shape)
    xs, ys = rasterio.transform.xy(tr, rr.ravel(), cc.ravel())
    # keep 100 m pixels inside the 1 km urban-centre mask
    ur, uc_ = np.floor(~trs * (np.asarray(xs), np.asarray(ys))).astype(int)[::-1]
    inside = uc[ur.clip(0, uc.shape[0] - 1), uc_.clip(0, uc.shape[1] - 1)]
    lo, la = to_ll.transform(np.asarray(xs)[inside], np.asarray(ys)[inside])
    df = pd.DataFrame({"r8": [h3.latlng_to_cell(b, a, 8) for a, b in zip(lo, la)], "vol": np.nan_to_num(vol.ravel()[inside]),
                       "bs": np.nan_to_num(bs.ravel()[inside]), "h": hgt.ravel()[inside]})
    df["hv"] = df.h * df.bs
    g = df.groupby("r8").agg(vol=("vol", "sum"), bs=("bs", "sum"), hv=("hv", "sum"), n=("vol", "size"))
    g = g[(g.n >= 50) & (g.bs / (g.n * 1e4) >= 0.05)]
    g["fsi"] = g.vol / 3.0 / (g.n * 1e4); g["height"] = g.hv / g.bs
    ll = np.array([h3.cell_to_latlng(i) for i in g.index])
    gx, gy = to_moll.transform(ll[:, 1], ll[:, 0])
    dist = np.hypot(gx - mx, gy - my) / 1000
    yf, yh = np.log(g.fsi.to_numpy()), np.log(g.height.clip(lower=1).to_numpy())
    r_f, b_f = grad_r2(dist, yf); r_h, _ = grad_r2(dist, yh)
    cand = np.argsort(-yf)[: max(5, len(yf) // 5)]
    best = max(grad_r2(np.hypot(gx - gx[k], gy - gy[k]) / 1000, yf)[0] for k in cand)
    rows.append({"city": city, "source": "GHSL (satellite)", "districts": len(g), "urban_centre_km2": round(uc.sum(), 0),
                 "R2_FSI_stated_CBD": r_f, "R2_FSI_best_single_centre": best, "R2_height_stated_CBD": r_h,
                 "gradient_per_km": b_f, "median_FSI": g.fsi.median(), "p90_FSI": g.fsi.quantile(.9), "median_height": g.height.median()})
    print(city, "done", flush=True)

# official Dutch data for comparison
t = pd.read_parquet(OUT / "model_table.parquet"); t = t[t.built]
t["r8"] = [h3.cell_to_parent(c, 8) for c in t.h3]
name = {"amsterdam": "Amsterdam", "rotterdam": "Rotterdam", "den_haag": "Den Haag", "utrecht": "Utrecht"}
for c, tc in t.groupby("city"):
    a = tc.groupby("r8").agg(gfa=("gfa", "sum"), area=("cell_area_m2", "sum"), d=("d_centre_km", "mean"), n=("h3", "size"),
                             hw=("height", lambda s: np.nanmean(s)))
    a = a[a.n >= 4]
    y = np.log(a.gfa / a.area).to_numpy(); r_f, b_f = grad_r2(a.d.to_numpy(), y)
    rows.append({"city": name[c], "source": "3D BAG (official)", "districts": len(a), "R2_FSI_stated_CBD": r_f,
                 "R2_height_stated_CBD": grad_r2(a.d.to_numpy(), np.log(a.hw.clip(lower=1)).to_numpy())[0],
                 "gradient_per_km": b_f, "median_FSI": np.median(a.gfa / a.area)})
out = pd.DataFrame(rows); out.to_csv(OUT / "monocentric_test.csv", index=False)
pd.set_option("display.width", 220)
print(out.round(2).to_string(index=False))
