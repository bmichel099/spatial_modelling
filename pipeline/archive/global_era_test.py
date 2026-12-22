"""Can a worldwide building-age layer (GHSL GHS-AGE R2025A, 100 m) replace Dutch construction years?

GHS-AGE class = period in which 50% of the cell's 2020 built surface was first reached: 1 = before 1975,
2..9 = five-year bands 1975–2010, 10 = 2010–2020. Converted to a mid-year (pre-1975 set to 1960) and averaged per
hexagon, plus the share of built sub-pixels dated before 1975. Compared with 3D BAG construction year in the
regularised model (seen-city and unseen-city tests, district FSI R²).
"""
import sys, numpy as np, pandas as pd, h3, rasterio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rasterio.windows import from_bounds
import geopandas as gpd
from pyproj import Transformer
from config import OUT, GHSL, PROXY_HOSTPORT
AGE = f"{GHSL}/ghs-age/r2025a/54009/100m/1975052020/GHS_AGE_1975052020_GLOBE_R2025A_54009_100_V1_0.tif"
src_code = open(Path(__file__).resolve().parents[1] / "s10_compare.py").read().split("rows = []")[0]
exec(src_code)                                            # d, V2, KW, fit, score, r2 from s10_compare.py
sa = gpd.read_file(OUT / "study_areas.gpkg", layer="network_buffer").to_crs("ESRI:54009"); bx = sa.total_bounds
with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
    with rasterio.open("/vsicurl/" + AGE) as src:
        w = from_bounds(*bx, src.transform).round_offsets().round_lengths(); a = src.read(1, window=w); tr = src.window_transform(w)
MID = {1: 1960, **{k: 1975 + 5 * (k - 2) + 2.5 for k in range(2, 10)}, 10: 2015}
to_ll = Transformer.from_crs("ESRI:54009", "EPSG:4326", always_xy=True)
rr, cc = np.nonzero(a > 0); parts = []
for i in range(3):
    for j in range(3):
        xs, ys = rasterio.transform.xy(tr, rr, cc, offset="ul")
        lon, lat = to_ll.transform(np.asarray(xs) + (j + .5) * tr.a / 3, np.asarray(ys) + (i + .5) * tr.e / 3)
        parts.append(pd.DataFrame({"h3": [h3.latlng_to_cell(y, x, 10) for x, y in zip(lon, lat)], "cls": a[rr, cc]}))
p = pd.concat(parts); p["mid"] = p.cls.map(MID); p["pre75"] = (p.cls == 1).astype(float)
age = p.groupby("h3").agg(era_ghsl=("mid", "mean"), pre1975_share=("pre75", "mean"))
d = d.merge(age, left_on="h3", right_index=True, how="left")
print("built hexagons with a GHS-AGE value:", round(d.era_ghsl.notna().mean(), 3), "| share of built hexagons mostly pre-1975 (GHSL):",
      round((d.pre1975_share > .5).mean(), 2), "| share with 3D BAG median year < 1975:", round((d.era < 1975).mean(), 2))
print("correlation of GHS-AGE era with 3D BAG year:", round(d[["era_ghsl", "era"]].corr().iloc[0, 1], 2),
      "| for areas built after 1975 only:", round(d[d.era >= 1975][["era_ghsl", "era"]].corr().iloc[0, 1], 2))
rng = np.random.default_rng(0)
fold = d.block.map({b: i % 5 for i, b in enumerate(rng.permutation(d.block.unique()))}).to_numpy()
for name, F in (("v2 (no era)", V2), ("v2 + 3D BAG era (Dutch data)", V2 + ["era"]), ("v2 + GHS-AGE era (worldwide)", V2 + ["era_ghsl", "pre1975_share"])):
    p_ = np.zeros(len(d))
    for k in range(5):
        trm = fold != k; m = fit(d.loc[trm, F], d.y[trm], False); p_[~trm] = m.predict(d.loc[~trm, F])
    sm = np.mean(np.exp(d.y - p_))
    seen = np.mean([score(d[(d.city == c).to_numpy()], p_[(d.city == c).to_numpy()], sm)["district_R2"] for c in sorted(d.city.unique())])
    un = []
    for c in sorted(d.city.unique()):
        tr_, te = d[d.city != c], d[d.city == c]; m = fit(tr_[F], tr_.y, False)
        un.append(score(te, m.predict(te[F]), np.mean(np.exp(tr_.y - m.predict(tr_[F]))))["district_R2"])
    print(f"{name:32s} district R2: seen city {seen:.2f} | unseen city {np.mean(un):.2f}")
