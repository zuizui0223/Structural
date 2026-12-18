#!/usr/bin/env python3
"""Frozen rounded-census conditional contrast; never substitutes earlier-release values."""
import collections as co,hashlib,io,json,math,pathlib,sys,zipfile
from statistics import mean
import numpy as np
import pandas as pd
from regional_resource_buffering_heldsite import URL,MD5,MAX,SHA,pinned,restricted_load,normalize_layout,YEARS,fit_score,extend,stats_support
from regional_resource_rounding_earlier_source import fetch,sha,norm,compare
from regional_resource_sixyear_conditional import NAMES,unique_norm,normalized_frame,row as point_row

SCENARIOS={"point":0.,"uniform_minus":-.49,"uniform_plus":.49}
def load(z,r):
    sites,P=normalize_layout(restricted_load(pinned(z,"P_Abn.pickle")))
    asites,A=normalize_layout(restricted_load(pinned(z,"A_Abn.pickle")))
    if sites!=asites:raise ValueError("site mismatch")
    vp=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno_P.csv")))
    va=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno.csv")))
    r["rounding"]={"plant":compare(P,vp,"Plant_gen_sp","AbundanceP"),"visitor":compare(A,va,"Pol_gen_sp","Abundance")}
    for k,n in [("plant",605),("visitor",1058)]:
        q=r["rounding"][k]
        if q["rows"]!=n or q["nearest_even_matches"]!=n or q["matrix_noninteger_cells"]!=0:raise ValueError("rounding source gate")
    P,A=normalized_frame(P),normalized_frame(A)
    df=pd.read_csv(io.BytesIO(pinned(z,"Ilist_byyear.csv")))
    cols=["Site_ID","Year","Pollinator_gen_sp","Plant_gen_sp"]
    if not set(cols)<=set(df) or df[cols].isna().any().any() or df[cols].duplicated().any() or len(df)!=3285:raise ValueError("annual source link schema/count")
    for c in cols[::2]+["Plant_gen_sp"]:unique_norm(set(df[c]))
    I=co.defaultdict(lambda:co.defaultdict(set));q=co.Counter()
    for s,y,v,p in df[cols].itertuples(index=False,name=None):
        if int(y)!=y:raise ValueError("noninteger source year")
        k=(norm(s),int(y));v,p=norm(v),norm(p)
        if k not in P or k not in A:raise ValueError("unverified site-year link")
        if p in I[k][v]:raise ValueError("normalized duplicate link")
        I[k][v].add(p)
        q["plant_positive" if p in P[k] and P[k][p]>0 else ("plant_reported_zero" if p in P[k] else "plant_unmatched")]+=1
        q["visitor_positive" if v in A[k] and A[k][v]>0 else ("visitor_reported_zero" if v in A[k] else "visitor_unmatched")]+=1
    if set(I)!=set(P) or set(P)!=set(A):raise ValueError("site-year coverage")
    r["source_links"]={"annual_links":len(df),"site_years":len(I),**q}
    return sorted({s for s,y in P}),P,A,I
def row(s,t,v,L,P,A,I,allowed,delta):
    f,why=point_row(s,t,v,L,P,A,I,allowed)
    if f is None or delta==0:return f,why
    pt={p:max(0.,z+delta) for p,z in P[s,t].items()}
    pn={p:max(0.,z+delta) for p,z in P[s,t+1].items()}
    D=set().union(*(I[d,t][v] for d in allowed if d!=s and v in I[d,t]))
    alt=(D&set(pt))-L
    B=sum(pt[p] for p in L);F=sum(pn[p] for p in L);T0=sum(pt.values());T1=sum(pn.values())
    if min(B,T0,T1)<=0:raise ValueError("perturbation violated positive denominator")
    f[5:8]=[math.log1p(B),math.log1p(T0),math.log1p(T1)]
    f[10:13]=[max(0.,math.log((1+F)/(1+B))),max(0.,1-F/B),sum(pn[p] for p in alt)/T1]
    return f,None
def rows(target,allowed,P,A,I,delta):
    X=[];y=[];ss=[];sk=co.Counter()
    for s in target:
        for t in YEARS[:-1]:
            for v,L in sorted(I[s,t].items()):
                f,why=row(s,t,v,L,P,A,I,allowed,delta)
                if f is None:sk[why]+=1;continue
                X.append(f);y.append(int(v in I[s,t+1]));ss.append(s)
    return np.array(X,dtype=float).reshape((-1,len(NAMES))),np.array(y,dtype=int),np.array(ss),dict(sk)
def evaluate(sites,P,A,I,r):
    allsc={};ready={}
    for scenario,delta in SCENARIOS.items():
        folds=[];fit=[]
        for i,h in enumerate(sites):
            tr=[s for s in sites if s!=h]
            x,y,ss,sk=rows(tr,tr,P,A,I,delta);xt,yt,_,skt=rows([h],tr,P,A,I,delta)
            q={"fold":i+1,"train":stats_support(x,y,sk),"test":stats_support(xt,yt,skt)}
            q["eligible"]=len(yt)>=20 and min(int(yt.sum()),len(yt)-int(yt.sum()))>=5 and len(set(y))==2 and len(x)>0 and float(np.std(extend(x)[:,-1]))>1e-12
            folds.append(q)
            if q["eligible"]:fit.append((q,x,y,ss,xt,yt))
        allsc[scenario]={"folds":folds,"eligible_folds":len(fit)};ready[scenario]=fit
    r["scenarios"]=allsc
    for i in range(12):
        base=allsc["point"]["folds"][i]
        for sc in ["uniform_minus","uniform_plus"]:
            for side in ["train","test"]:
                for key in ["rows","positive","negative","excluded"]:
                    if allsc[sc]["folds"][i][side][key]!=base[side][key]:raise ValueError("scenario eligibility changed")
    if any(len(v)!=12 for v in ready.values()):r["status"]="STOP_HELD_SITE_SUPPORT";return
    for sc,fit in ready.items():
        for q,x,y,ss,xt,yt in fit:
            b,c,k=fit_score(x,y,ss,xt,yt)
            q.update(baseline_logloss=b,extended_logloss=c,gain=b-c,interaction_coefficient=k)
            r["model_fits"]+=2
        z=allsc[sc];f=z["folds"]
        b=mean(q["baseline_logloss"] for q in f);c=mean(q["extended_logloss"] for q in f)
        g=sum(q["gain"]>0 for q in f);k=sum(q["interaction_coefficient"]>0 for q in f)
        z.update(support=b>c and g>=9 and k>=9,mean_baseline_logloss=b,mean_extended_logloss=c,mean_gain=b-c,
            positive_gain_sites=g,positive_interaction_folds=k,total_test_rows=sum(q["test"]["rows"] for q in f))
    r["status"]="DESCRIPTIVE_SUPPORT_ALL_SCENARIOS" if all(q["support"] for q in allsc.values()) else ("POINT_SUPPORT_NOT_ROBUST" if allsc["point"]["support"] else "NOT_SUPPORTED")
def tests():
    P={("a",2015):{"p":4.,"q":2.,"r":0.},("a",2016):{"p":2.,"q":2.,"r":0.}}
    A={("a",2015):{"v":3.}}
    I={("b",2015):{"v":{"q","unknown"}}}
    f,_=row("a",2015,"v",{"p"},P,A,I,["b"],0.)
    assert abs(f[11]-.5)<1e-12 and abs(f[12]-.5)<1e-12
    for d in [-.49,.49]:
        x,_=row("a",2015,"v",{"p"},P,A,I,["b"],d)
        assert x[8:10]==f[8:10] and x[-1]==f[-1] and abs(x[11]-(1-(2+d)/(4+d)))<1e-12
    print("PASS fixed eligibility, unknown donor exclusion and coherent rounding perturbations")
def main():
    tests()
    if "--test" in sys.argv:return
    r={"analysis":"eight-year rounded-census conditional resource buffering","fresh_confirmation":False,"prior_strict_stops_preserved":True,"model_fits":0,"feature_names":NAMES,"endpoint":"recorded annual link redetection"}
    try:
        raw=fetch(URL,MAX)
        if len(raw)!=9398956 or sha(raw)!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("source archive identity")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:s,P,A,I=load(z,r)
        evaluate(s,P,A,I,r)
    except Exception as e:r.update(status="SOURCE_OR_MODEL_STOP",reason=type(e).__name__+": "+str(e)[:500])
    pathlib.Path("regional_resource_eightyear_rounded_conditional_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
