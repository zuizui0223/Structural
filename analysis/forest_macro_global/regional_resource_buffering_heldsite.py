#!/usr/bin/env python3
"""One fixed observed-re-detection contrast; no unrestricted pickle or source code execution."""
import collections as co
import csv,hashlib,importlib,io,json,math,pathlib,pickle,pickletools,sys,urllib.request,zipfile
from statistics import mean
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from regional_resource_annual_schema_gate import URL,MD5,MAX,SHA

YEARS=list(range(2015,2023));EFFORT=dict(zip(YEARS,[7,9,7,9,8,10,12,9]))
DIGEST={
"Ilist_byyear.csv":"6b7485e6fc380bfb6b2579e681c95971b08d58dc5b2403b9c5d698832db23542",
"P_Abn.pickle":"f7827c6b1d647b6e550291c8b9d240aeb0cb362ca2ba615d09ddf04d81e1ed62",
"A_Abn.pickle":"a3c4f77fc10059e8a5d7bf57331bf5ca37897133d9bda2f1265c65df1f98716d",
"Abn_Pheno_P.csv":"7cfdc26b7af07c10509aa9fd323ca2c3b5048139a295e4ae1cc0f17449f544ca",
"Abn_Pheno.csv":"5c283dce4e624fb330a133ffb955c73c0b7113e5bfff811b7ffa33a988c8cd50"}
ALLOWED={
("pandas.core.frame","DataFrame"),("pandas.core.internals.managers","BlockManager"),
("pandas._libs.internals","_unpickle_block"),("numpy.core.multiarray","_reconstruct"),
("numpy","ndarray"),("numpy","dtype"),("builtins","slice"),
("pandas.core.indexes.base","_new_Index"),("pandas.core.indexes.base","Index"),
("pandas.core.indexes.multi","MultiIndex"),("pandas.core.indexes.numeric","Int64Index")}
OPS=set("APPENDS BINBYTES BINGET BININT BININT1 BININT2 BUILD EMPTY_DICT EMPTY_LIST EMPTY_TUPLE FRAME MARK MEMOIZE NEWFALSE NEWOBJ NEWTRUE NONE PROTO REDUCE SETITEM SETITEMS SHORT_BINBYTES SHORT_BINUNICODE STACK_GLOBAL STOP TUPLE TUPLE1 TUPLE2 TUPLE3".split())
FEATURES=["visitor_initial","local_degree","donor_degree","donor_sites","alternative_count","local_partner_flower_initial","total_flower_initial","total_flower_next","plant_richness_initial","plant_richness_next","gain","loss","alternative_fraction","year_index","next_effort"]

class Restricted(pickle.Unpickler):
    def find_class(self,module,name):
        if (module,name) not in ALLOWED:raise pickle.UnpicklingError("source reconstruction global disallowed: "+module+"."+name)
        return getattr(importlib.import_module(module),name)
    def persistent_load(self,pid):raise pickle.UnpicklingError("persistent IDs forbidden")

def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(z,name):
    b=z.read("Sup_CODE/Data/"+name)
    if sha(b)!=DIGEST[name]:raise ValueError("member digest mismatch: "+name)
    return b
def restricted_load(b):
    ops=co.Counter(op.name for op,_,_ in pickletools.genops(b))
    if set(ops)-OPS or ops["PROTO"]!=1 or ops["STACK_GLOBAL"]!=11:raise ValueError("static pickle shape mismatch")
    obj=Restricted(io.BytesIO(b)).load()
    if type(obj) is not pd.DataFrame:raise ValueError("source not exact DataFrame")
    return obj
def normalize_layout(df):
    if isinstance(df.index,pd.MultiIndex) or not df.index.is_unique or not df.columns.is_unique:
        raise ValueError("source matrix index not unique single species index")
    if not isinstance(df.columns,pd.MultiIndex) or df.columns.nlevels!=2 or set(df.columns.names)!={"Site_ID","Year"}:
        raise ValueError("unexpected matrix column levels: "+repr(list(df.columns.names)))
    if any(not isinstance(x,str) or not x.strip() for x in df.index):raise ValueError("invalid literal species identifier")
    sites=sorted(set(df.columns.get_level_values("Site_ID")))
    years=sorted(set(map(int,df.columns.get_level_values("Year"))))
    if len(sites)!=12 or years!=YEARS or len(df.columns)!=96:raise ValueError("incomplete author site-year frame")
    frame={}
    for col in df.columns:
        key=(col[df.columns.names.index("Site_ID")],int(col[df.columns.names.index("Year")]))
        values=df[col].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values<0).any():raise ValueError("missing or invalid abundance")
        frame[key]=dict(zip(df.index,values.tolist()))
    if set(frame)!={(s,y) for s in sites for y in YEARS}:raise ValueError("site-year coverage")
    return sites,frame

def validation_units(frame,ref,species_col,value_col):
    req={"Site_ID","Year",species_col,value_col}
    if not req<=set(ref):raise ValueError("validation reference fields")
    vals={}
    for s,y,sp,v in ref[["Site_ID","Year",species_col,value_col]].itertuples(index=False,name=None):
        y=int(y);k=(s,y,sp);v=float(v)
        if not math.isfinite(v) or v<0:raise ValueError("invalid validation abundance")
        if k in vals and abs(vals[k]-v)>1e-9:raise ValueError("conflicting validation duplicate")
        vals[k]=v
    pairs=[]
    for (s,y,sp),v in vals.items():
        if (s,y) not in frame or sp not in frame[s,y]:raise ValueError("validation key missing")
        pairs.append((frame[s,y][sp],v,EFFORT[y]))
    if not pairs or not any(v>0 for _,v,_ in pairs):raise ValueError("no positive validation reference")
    raw=np.array([a for a,_,_ in pairs]);expected=np.array([v for _,v,_ in pairs]);eff=np.array([e for _,_,e in pairs])
    direct=bool(np.allclose(raw,expected,rtol=1e-7,atol=1e-8))
    divide=bool(np.allclose(raw/eff,expected,rtol=1e-7,atol=1e-8))
    report={"unique_reference_keys":len(vals),"direct_match":direct,"per_round_match":divide,
            "direct_max_abs_error":float(np.max(np.abs(raw-expected))),"per_round_max_abs_error":float(np.max(np.abs(raw/eff-expected)))}
    if direct==divide:return None,report
    return ("direct" if direct else "divide_by_rounds"),report

def load_inputs(z,r):
    # Validate exact published full matrix semantics before any outcome scoring.
    pdf=restricted_load(pinned(z,"P_Abn.pickle"));adf=restricted_load(pinned(z,"A_Abn.pickle"))
    r["matrix_schema"]={"plant_shape":list(pdf.shape),"visitor_shape":list(adf.shape),
        "plant_column_levels":list(pdf.columns.names),"visitor_column_levels":list(adf.columns.names),
        "plant_index_levels":pdf.index.nlevels,"visitor_index_levels":adf.index.nlevels}
    sites,P=normalize_layout(pdf);asites,A=normalize_layout(adf)
    if asites!=sites:raise ValueError("plant/visitor site mismatch")
    vp=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno_P.csv")));va=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno.csv")))
    pm,pq=validation_units(P,vp,"Plant_gen_sp","AbundanceP");am,aq=validation_units(A,va,"Pol_gen_sp","Abundance")
    r["abundance_units"]={"plant":pq,"visitor":aq,"plant_mode":pm,"visitor_mode":am}
    if pm is None or am is None:raise ValueError("published normalization does not uniquely reconcile")
    for d,m in ((P,pm),(A,am)):
        if m=="divide_by_rounds":
            for (s,y),v in d.items():
                for sp in v:v[sp]/=EFFORT[y]
    df=pd.read_csv(io.BytesIO(pinned(z,"Ilist_byyear.csv")))
    cols=["Site_ID","Year","Pollinator_gen_sp","Plant_gen_sp"]
    if not set(cols)<=set(df) or df[cols].isna().any().any() or df[cols].duplicated().any():raise ValueError("link schema/duplicate")
    if any(not isinstance(x,str) or not x.strip() for k in [cols[0],cols[2],cols[3]] for x in df[k]):raise ValueError("invalid link labels")
    I=co.defaultdict(lambda:co.defaultdict(set))
    for s,y,v,p in df[cols].itertuples(index=False,name=None):
        y=int(y);k=(s,y)
        if k not in P or p not in P[k] or v not in A[k] or P[k][p]<=0 or A[k][v]<=0:
            raise ValueError("link without positive matrix support")
        I[k][v].add(p)
    if set(I)!=set(P):raise ValueError("unverified annual network coverage")
    # Full recorded cohort: nonzero count rows not linked can exist in abundance survey;
    # do not turn them into zero counts. Report concordance without changing endpoint.
    extra=sum(sum(v>0 and sp not in I[k] for sp,v in x.items()) for k,x in A.items())
    r["coverage"]={"sites":len(sites),"site_years":len(I),"link_rows":len(df),
        "literal_visitor_labels":len(set(df.Pollinator_gen_sp)),"literal_plant_labels":len(set(df.Plant_gen_sp)),
        "positive_visitor_site_years_not_link_recorded":extra,
        "plant_positive_site_years":sum(sum(v>0 for v in x.values()) for x in P.values()),
        "visitor_positive_site_years":sum(sum(v>0 for v in x.values()) for x in A.values())}
    return sites,P,A,I

def row_features(s,t,v,L,P,A,I,allowed):
    donor=[I[r,t][v] for r in allowed if r!=s and v in I[r,t]]
    if not donor:return None,"no_donor"
    D=set().union(*donor);alt=D-L
    pt,pn=P[s,t],P[s,t+1]
    B=sum(pt.get(p,0.) for p in L);F=sum(pn.get(p,0.) for p in L)
    T0=sum(pt.values());T1=sum(pn.values());av=A[s,t].get(v,0.)
    if min(B,T0,T1,av)<=0:return None,"zero_required_resource_or_count"
    x=max(0.,1-F/B);g=max(0.,math.log((1+F)/(1+B)))
    a=sum(pn.get(p,0.) for p in alt)/T1
    if not 0<=x<=1 or not 0<=a<=1+1e-12:raise ArithmeticError("resource fraction")
    raw=[av,len(L),len(D),len(donor),len(alt),B,T0,T1,sum(q>0 for q in pt.values()),sum(q>0 for q in pn.values())]
    f=[math.log1p(q) for q in raw]+[g,x,a,t-2015,EFFORT[t+1]]
    return f,None

def make_rows(target,allowed,P,A,I):
    X=[];y=[];ss=[];skips=co.Counter()
    for s in target:
        for t in YEARS[:-1]:
            for v,L in sorted(I[s,t].items()):
                f,why=row_features(s,t,v,L,P,A,I,allowed)
                if f is None:skips[why]+=1;continue
                X.append(f);y.append(int(v in I[s,t+1]));ss.append(s)
    return np.array(X,dtype=float).reshape((-1,len(FEATURES))),np.array(y,dtype=int),np.array(ss),dict(skips)

def scale(train,test):
    mu=train.mean(0);sd=train.std(0);sd[sd<1e-12]=1.
    return (train-mu)/sd,(test-mu)/sd
def extend(x):return np.column_stack((x,x[:,FEATURES.index("loss")]*x[:,FEATURES.index("alternative_fraction")]))
def loss(y,p):
    p=np.clip(p,1e-12,1-1e-12);return float(np.mean(-y*np.log(p)-(1-y)*np.log1p(-p)))
def fit_score(xtr,ytr,ss,xte,yte):
    w=np.array([1/np.sum(ss==s) for s in ss]);w/=w.mean()
    scores=[];coefs=[]
    for a,b in [(xtr,xte),(extend(xtr),extend(xte))]:
        a,b=scale(a,b);m=LogisticRegression(C=1.,solver="lbfgs",max_iter=2000,tol=1e-10)
        m.fit(a,ytr,sample_weight=w)
        if m.n_iter_[0]>=2000:raise ValueError("fixed logistic optimizer did not converge")
        scores.append(loss(yte,m.predict_proba(b)[:,1]));coefs.append(float(m.coef_[0,-1]))
    return scores[0],scores[1],coefs[1]

def stats_support(x,y,skips):
    return {"rows":len(y),"positive":int(y.sum()),"negative":int(len(y)-y.sum()),"excluded":skips,
        "loss_nonzero":int(np.sum(x[:,FEATURES.index("loss")]>0)),
        "alternative_nonzero":int(np.sum(x[:,FEATURES.index("alternative_fraction")]>0)),
        "interaction_nonzero":int(np.sum(extend(x)[:,-1]>0)),
        "mean_loss":float(x[:,FEATURES.index("loss")].mean()) if len(x) else None,
        "mean_alternative_fraction":float(x[:,FEATURES.index("alternative_fraction")].mean()) if len(x) else None}

def evaluate(sites,P,A,I,r):
    folds=[];ready=[]
    for i,held in enumerate(sites):
        tr=[s for s in sites if s!=held]
        x,y,ss,skip=make_rows(tr,tr,P,A,I);xt,yt,_,skip2=make_rows([held],tr,P,A,I)
        q={"fold":i+1,"train":stats_support(x,y,skip),"test":stats_support(xt,yt,skip2)}
        ok=len(yt)>=20 and min(int(yt.sum()),len(yt)-int(yt.sum()))>=5 and len(set(y))==2 and len(x)>0 and float(np.std(extend(x)[:,-1]))>1e-12
        q["eligible"]=ok;folds.append(q)
        if ok:ready.append((q,x,y,ss,xt,yt))
    r["fold_support"]=folds
    if len(ready)!=12:r["status"]="STOP_HELD_SITE_SUPPORT";return
    for q,x,y,ss,xt,yt in ready:
        b,c,k=fit_score(x,y,ss,xt,yt);q.update(baseline_logloss=b,extended_logloss=c,gain=b-c,interaction_coefficient=k)
    b=mean(q["baseline_logloss"] for q in folds);c=mean(q["extended_logloss"] for q in folds)
    g=sum(q["gain"]>0 for q in folds);k=sum(q["interaction_coefficient"]>0 for q in folds)
    r.update(status="DESCRIPTIVE_SUPPORT" if b>c and g>=9 and k>=9 else "NOT_SUPPORTED",
       mean_baseline_logloss=b,mean_extended_logloss=c,mean_gain=b-c,relative_reduction=(b-c)/b,
       positive_gain_sites=g,positive_interaction_folds=k,held_sites=12,total_test_rows=sum(q["test"]["rows"] for q in folds),
       aggregate_test_positive=sum(q["test"]["positive"] for q in folds))

def tests():
    sites=["x","y","z"];P={};A={};I={}
    for s in sites:
        for t in YEARS:
            P[s,t]={"p":4. if t==2015 else 2.,"q":2.,"r":3.}
            A[s,t]={"v":3.}
            I[s,t]={"v":{"p"} if s=="x" else {"q"} if s=="y" else {"r"}}
    f,_=row_features("x",2015,"v",{"p"},P,A,I,["y"])
    assert abs(f[FEATURES.index("loss")]-.5)<1e-12 and abs(f[FEATURES.index("alternative_fraction")]-2/7)<1e-12
    f2,_=row_features("x",2015,"v",{"p"},P,A,I,["y","x"]);assert f==f2
    f3,_=row_features("x",2015,"v",{"p"},P,A,I,["x"]);assert f3 is None
    f4,_=row_features("y",2015,"v",{"q"},P,A,I,["y","z"])
    I["x",2015]["v"]={"p","q","r"}
    assert f4==row_features("y",2015,"v",{"q"},P,A,I,["y","z"])[0]
    I["x",2016]["v"]={"r"}
    assert f==row_features("x",2015,"v",{"p"},P,A,I,["y"])[0]
    # Known truth: risk depends on a positive interaction, not additive main effects alone.
    rng=np.random.default_rng(1007);x=rng.normal(size=(18000,len(FEATURES)))
    x[:,FEATURES.index("loss")]=rng.uniform(size=len(x));x[:,FEATURES.index("alternative_fraction")]=rng.uniform(size=len(x))
    l=x[:,FEATURES.index("loss")];a=x[:,FEATURES.index("alternative_fraction")]
    y=(rng.random(len(x))<1/(1+np.exp(-(-2-5*l-5*a+16*l*a)))).astype(int)
    b,c,k=fit_score(x[:12000],y[:12000],np.repeat(np.arange(12),1000),x[12000:],y[12000:])
    assert b>c and k>0
    print("PASS fixed loss/alternative denominator, donor exclusion, held follow-up invariance, positive interaction known truth")

def main():
    tests()
    if "--test" in sys.argv:return
    r={"analysis":"one fixed held-site resource-loss by alternative flower fraction","fresh_confirmation":False,
       "endpoint":"recorded annual link re-detection","source_rows_exported":False,"feature_names":FEATURES}
    try:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={"User-Agent":"Structural-held-site-resource-buffering/1.0"}),timeout=90) as h:raw=h.read(MAX+1)
        if len(raw)!=9398956 or sha(raw)!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("source archive identity")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:sites,P,A,I=load_inputs(z,r)
        evaluate(sites,P,A,I,r)
    except Exception as e:r.update(status="SOURCE_OR_MODEL_STOP",reason=type(e).__name__+": "+str(e)[:500])
    pathlib.Path("regional_resource_buffering_heldsite_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
