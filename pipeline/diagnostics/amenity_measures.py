"""Which measure of amenity density helps, and is it only circular? (tests behind v0.9)

Model structures: "direct" = v0.8 (surroundings as one driver); "split" = baseline from the surroundings, then a model of the uplift.
Amenity measures: own hexagon; ~70 ha around it; first ring only (own hexagon left out); 0.6-1.4 km away; by group; whole site.
Scores: R2 at 9 ha; for empty 70 ha sites R2, typical error, R2 of the uplift over the surroundings, and predicted / observed GFA for
sites at least twice as dense as their surroundings. Folds: ~36 km2 areas (H3 res 6).
Run: python3 diagnostics/amenity_measures.py   (2-3 minutes, 4 cores)"""
import sys, json, numpy as np, pandas as pd, lightgbm as lgb, h3, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from features_r9 import *; from features_r9 import _ly
from config import OUT
am = pd.concat([pd.read_parquet(o / "amenities_r9.parquet") for o, k in SETS.values()]).drop_duplicates("r9").set_index("r9")
G=[k for k in am.columns]
CTX="ctx_logfsi"; SITE=[f for f in WORLD if f!=CTX]
cnt={k:am[k].to_dict() for k in G}
area=dict(zip(c.r9,c.cell_area_m2))
for k in G: b["n_"+k]=b.r9.map(cnt[k]).fillna(0)
ha=b.cell_area_m2/1e4
def ring_sum(x,ks,k="all"):
    d=cnt[k]; return sum(d.get(y,0) for q in ks for y in h3.grid_ring(x,q))
fullha=np.array([h3.cell_area(x,"m^2")/1e4 for x in b.r9])
r1=np.array([ring_sum(x,[1]) for x in b.r9]); b["am_own"]=b.n_all/fullha; b["am_r1"]=r1/(6*fullha); b["am_d1"]=(b.n_all+r1)/(7*fullha)
b["am_out"]=np.array([ring_sum(x,[2,3,4]) for x in b.r9])/(54*fullha)
sh1=np.array([ring_sum(x,[0,1],"shops")+ring_sum(x,[0,1],"food") for x in b.r9])
b["am_div"]=(b[["n_shops","n_food","n_services","n_health","n_education","n_leisure","n_hotels"]]>0).sum(axis=1)
b["r8"]=[h3.cell_to_parent(x,8) for x in b.r9]; b["r7"]=[h3.cell_to_parent(x,7) for x in b.r9]; b["r6"]=[h3.cell_to_parent(x,6) for x in b.r9]
cm=b.groupby("city").y_.transform("mean"); b[CTX]=b[CTX].fillna(cm)
pos={x:i for i,x in enumerate(b.r9)}
AMF=["am_own","am_d1","am_r1"]
A=b[SITE+AMF].to_numpy(float)
def nbmean(lists):
    return np.array([np.nanmean(A[l],axis=0) if len(l) else np.full(A.shape[1],np.nan) for l in lists])
l9=[[pos[y] for q in (2,3,4) for y in h3.grid_ring(x,q) if y in pos] for x in b.r9]
N9=nbmean(l9)
for j,f in enumerate(SITE+AMF): b["nb_"+f]=N9[:,j]
for col,s in (("r8","8"),("r7","7")):
    ctx={}; nb={}; amo={}
    for site,g in b.groupby(col).r9:
        own=set(h3.cell_to_children(site,9)); near=set()
        for x in g: near.update(h3.grid_disk(x,4))
        o=near-own; l=[pos[y] for y in o if y in pos]
        ctx[site]=b.y_.values[l].mean() if l else np.nan; nb[site]=np.nanmean(A[l],axis=0) if l else np.full(A.shape[1],np.nan)
        amo[site]=(sum(cnt["all"].get(y,0) for y in own)/(len(own)*h3.cell_area(site,"m^2")/1e4/len(own)))
    b["ctx"+s]=b[col].map(ctx).fillna(cm); M=np.array([nb[x] for x in b[col]])
    for j,f in enumerate(SITE+AMF): b[f"nb{s}_"+f]=M[:,j]
    b["am_site"+s]=b[col].map(amo)
KW=dict(learning_rate=0.03,n_estimators=400,num_leaves=15,min_child_samples=50,subsample=0.7,subsample_freq=1,colsample_bytree=0.6,reg_lambda=5.0,verbose=-1,n_jobs=1)
def r2(y,q): return float(1-np.sum((y-q)**2)/np.sum((y-np.mean(y))**2))
rng=np.random.default_rng(0); f6=b.r6.map({k:i%5 for i,k in enumerate(rng.permutation(b.r6.unique()))}).to_numpy(); fc=b.city.astype("category").cat.codes.to_numpy()
cm=lambda v: v.groupby(b.city).transform("mean")
for f in ("am_own","am_d1","am_r1","am_out"):
    m=b.groupby("city").am_own.transform("mean"); b["l"+f]=np.log(b[f]/m+.05)
b["nb_lam_d1"]=np.log(b.nb_am_own/b.groupby("city").am_own.transform("mean")+.05); b["nb8_lam_d1"]=np.log(b.nb8_am_own/b.groupby("city").am_own.transform("mean")+.05)
m=b.groupby("city").am_own.transform("mean"); b["lam_site8"]=np.log(b.am_site8/m+.05)
for g in ["shops","food","services","health","education","leisure","hotels"]:
    b["g_"+g]=np.log(b["n_"+g]/b.groupby("city")["n_"+g].transform("mean").clip(lower=.01)+.1)
b["lam_rel"]=b.lam_d1-b.nb_lam_d1; b["lam8_rel"]=b.lam_d1-b.nb8_lam_d1
REL=[]
for f in SITE:
    b["rel_nb_"+f]=b[f]-b["nb_"+f]; b["rel8_nb_"+f]=b[f]-b["nb8_"+f]; REL.append("rel_nb_"+f)
V={ # name: (split?, columns)
 "direct v0.8":(0,SITE+[CTX]), "split":(1,SITE+[CTX]+REL), "split no rel":(1,SITE+[CTX]),
 "split + own":(1,SITE+[CTX]+REL+["lam_own"]), "split + own groups":(1,SITE+[CTX]+REL+["g_"+g for g in ["shops","food","services","health","education","leisure","hotels"]]),
 "split + 70ha":(1,SITE+[CTX]+REL+["lam_d1"]), "split + 70ha + rel":(1,SITE+[CTX]+REL+["lam_d1","lam_rel"]), "split + neighbours only":(1,SITE+[CTX]+REL+["lam_r1"]), "split + outside only":(1,SITE+[CTX]+REL+["lam_out"]),
 "split + own + 70ha":(1,SITE+[CTX]+REL+["lam_own","lam_d1"]), "split + site total":(1,SITE+[CTX]+REL+["lam_site8"]),"direct + 70ha":(0,SITE+[CTX,"lam_d1"]),
}
AM=["lam_d1","lam_rel"]; FULL=SITE+[CTX]+REL+AM
UP=["lam_d1","lam_rel","stops_800","main_road_800","integ_800","node_density_800","nach_4800"]; DN=["d_rail_m","d_metro_m","d_tram_m","d_main_road_m","d_motorway_km"]
MONO={"mono amen":AM,"mono all":UP+DN}
for n_ in MONO: V[n_]=(1,FULL)
V["no transport rel"]=(1,SITE+[CTX]+AM)
V["no amen, no ctx in uplift"]=(1,SITE+REL); V["amen, no ctx in uplift"]=(1,SITE+REL+AM)
def mono(cols):
    m=MONO.get(NAME);
    if not m: return {}
    return {"monotone_constraints":[(1 if c.replace("rel_nb_","") in UP else -1) if c.replace("rel_nb_","") in m else 0 for c in cols]}
def baseline(tr,ctx):  # within-city slope on the surroundings
    d=b.y_[tr]-b.y_[tr].groupby(b.city[tr]).transform("mean"); x=b[CTX][tr]; x=x-x.groupby(b.city[tr]).transform("mean"); be=float((x*d).sum()/(x*x).sum()); return be
def run(cols,split,fold,empty):
    p=np.zeros(len(b))
    for k in np.unique(fold):
        tr=fold!=k; be=baseline(tr,CTX) if split else 0
        y=b.y_-be*b[CTX]; 
        if split: y=y-cm(y)   # city intercept (each city's level comes from its own data)
        mo=lgb.LGBMRegressor(**KW,**mono(cols)).fit(b.loc[tr,cols],y[tr]); X=b.loc[~tr,cols].copy(); c=b.loc[~tr,CTX]
        if empty:
            for q in cols:
                if q.startswith("rel_nb_"): X[q]=b.loc[~tr,"rel8"+q[3:]]
                if q=="lam_rel": X[q]=b.loc[~tr,"lam8_rel"]
            if CTX in cols: X[CTX]=b.loc[~tr,"ctx8"]
            c=b.loc[~tr,"ctx8"]
        p[~tr]=mo.predict(X)+be*c
    return p+cm(b.y_-p).to_numpy()
def met(p):
    out={}
    out["r2_9"]=np.mean([r2(b.y_[i].to_numpy(),p[i.to_numpy()]) for i in (b.city==c for c in b.city.unique())])
    return out
def met8(p):
    sm=np.exp(np.var(b.y_-p)/2); g=b.assign(pg=np.exp(p)*sm*b.cell_area_m2,n_=1).groupby(["city","r8"]).agg(gfa=("gfa","sum"),pg=("pg","sum"),a=("cell_area_m2","sum"),ctx=("ctx8","first"),n=("n_","sum")).reset_index(); g=g[g.n>=5]
    ly,lp=np.log(g.gfa/g.a),np.log(g.pg/g.a); dm=lambda v:v-v.groupby(g.city).transform("mean"); up,uq=dm(ly-g.ctx),dm(lp-g.ctx)
    e=np.abs(g.pg/g.gfa-1); big=(ly-g.ctx)>np.log(2)
    return {"r2_70":np.mean([r2(ly[g.city==c].to_numpy(),lp[g.city==c].to_numpy()) for c in g.city.unique()]),"err70":e.groupby(g.city).median().mean(),"r2_uplift":r2(up,uq),"centres exp/act":float((g.pg/g.gfa)[big].median())}
def one(n):
    global NAME; NAME=n; sp,cols=V[n]; o={**met(run(cols,sp,f6,False)),**met8(run(cols,sp,f6,True))}
    print(f"{n:28s}", {k:round(float(v),3) for k,v in o.items()},flush=True); return n,{k:round(float(v),3) for k,v in o.items()}
if __name__=="__main__":
    import multiprocessing as mp; from concurrent.futures import ProcessPoolExecutor
    keep=["direct v0.8","split","split + own","split + own groups","split + 70ha + rel","split + neighbours only","split + outside only","mono amen"]
    with ProcessPoolExecutor(4,mp_context=mp.get_context("fork")) as ex: out=dict(ex.map(one,keep))
    json.dump(out,open(OUT/"amenity_measures.json","w"),indent=1)
