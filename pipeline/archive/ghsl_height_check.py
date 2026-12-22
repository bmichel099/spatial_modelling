"""GHSL building heights (100 m average) against known floor counts or measured heights, per building, for cities without
Google heights. Run: python3 diagnostics/ghsl_height_check.py (about a minute)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
from config import DATA, SAT_SETS, PROXY_HOSTPORT, GHSL_H_2018
for s in ("sel","rom","prg","sgp"):
    crs=SAT_SETS[s]["crs"]; bg=gpd.read_parquet(DATA/f"raw_{s}/overture_buildings.parquet"); bg=bg[(bg.num_floors>0)|(bg.height>0)]; c=bg.geometry.centroid
    mx,my=Transformer.from_crs(crs,"ESRI:54009",always_xy=True).transform(c.x.values,c.y.values)
    with rasterio.Env(GDAL_HTTP_PROXY=PROXY_HOSTPORT,CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/"+GHSL_H_2018) as src:
            w=from_bounds(mx.min()-200,my.min()-200,mx.max()+200,my.max()+200,src.transform).round_offsets().round_lengths(); a=src.read(1,window=w).astype(float); tr=src.window_transform(w)
    r,q=rasterio.transform.rowcol(tr,mx,my); g=np.maximum(1,a[np.clip(r,0,a.shape[0]-1),np.clip(q,0,a.shape[1]-1)]/3)
    st=np.where(bg.num_floors>0,bg.num_floors,bg.height/3).astype(float); st=np.maximum(st,1); A=bg.area.to_numpy()
    d=pd.DataFrame({"st":st,"g":g}); t=d.groupby(pd.cut(d.st,[0,2,4,8,15,100])).agg(n=("g","size"),known=("st","mean"),ghsl=("g","mean")).round(1)
    print(s,"known",len(d),"corr logs",round(np.corrcoef(np.log(st),np.log(g))[0,1],2),"GFA ratio",round((g*A).sum()/(st*A).sum(),2)); print(t.T.to_string())
