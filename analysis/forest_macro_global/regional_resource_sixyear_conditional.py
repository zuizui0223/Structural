#!/usr/bin/env python3
"""Frozen earlier-release conditional resource-loss contrast. No source code execution."""
import collections as co,datetime as dt,hashlib,io,json,math,pathlib,re,sys,zipfile
from statistics import mean
import numpy as np
import pandas as pd
from regional_resource_sixyear_crosswalk import read_old,OLD_SHA,YEARS
from regional_resource_rounding_earlier_source import fetch,sha,norm,OLD_URL,OLD_MD5
from regional_resource_buffering_heldsite import FEATURES, EFFORT,fit_score,extend,stats_support

DIGEST={
"Flower_abundances.csv":"6e653a67dc765622c26facbe33ab6053d557e363e643d8f42584203987dfc022",
"Pollinator_abundances.csv":"613d05a5d74d3e8be49e497cb3fd19cb26b67927ff2373c12def2e6203ea5173",
"Interactions.csv":"6ac526aaa25208dc49bdf5a209b4675ba8d4e4b28c8fca5f3b1d97d10b440327"}
NAMES=FEATURES+["donor_census_coverage"]
def unique_norm(labels):
    out={}
    for lab in labels:
        if not isinstance(lab,str) or not lab.strip():raise ValueError("invalid literal label")
        k=norm(lab)
        if not k or (k in out and out[k]!=lab):raise ValueError("within-source mechanical normalization collision")
        out[k]=lab
    return out
def normalized_frame(f):
    roster=set().union(*(set(v) for v in f.values()))
    unique_norm(roster)
    unique_norm({s for s,y in f})
    return {(norm(s),y):{norm(k):v for k,v in a.items()} for (s,y),a in f.items()}
def source_semantics(z,r):
    doc=z.read("Data and Code/Data/Data_Readme.txt").decode("utf-8",errors="replace")
    # Record relevant author documentation verbatim in source receipt, never execute code.
    lines=doc.splitlines()
    block="\n".join(lines)
    r["author_data_readme"]=block[:6000]
    snippets=[]
    for f in z.namelist():
        if not f.startswith("Data and Code/Code/") or not f.endswith(".py"):continue
        raw=z.read(f).decode("utf-8",errors="replace").splitlines()
        if not any("Interactions.csv" in t for t in raw):continue
        for i,t in enumerate(raw):
            if re.search(r'''(?:\[\s*["']0["']\s*\]|(?:column|date|year).{0,35}["']0["'])''',t,re.I):
                snippets.append({"file":pathlib.PurePosixPath(f).name,"line":i+1,"text":t.strip()[:300]})
    r["author_zero_column_code_evidence"]=snippets[:30]
    # Author README documents final column/year or date, or original annual network
    # processing explicitly compares column "0" to year/date.
    date_doc=bool(re.search(r'''(?:\b0\b|(?:last|fourth|4th)\s+column)[^\n]{0,170}(?:year|date)|(?:year|date)[^\n]{0,100}(?:column\s+["']?0\b|last\s+column|fourth\s+column)''',block,re.I))
    date_code=any(re.search(r"year|date|datetime|str\(y\)",x["text"],re.I) for x in snippets)
    observed=bool(re.search(r"interact",block,re.I) and re.search(r"observ|record|sampling|field",block,re.I))
    r["documented_date_semantics"]=date_doc or date_code
    r["documented_observation_context"]=observed
    if not (date_doc or date_code) or not observed:raise ValueError("author documentation does not establish observed annual links and column-0 date/year")
def parse_year(x):
    if re.fullmatch(r"20(?:15|16|17|18|19|20)",x):return int(x)
    # ISO date/time or explicitly delimited day/month/year, with year unambiguous.
    m=re.fullmatch(r"(20(?:15|16|17|18|19|20))[-/](\d{1,2})[-/](\d{1,2})(?:[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?",x)
    if m:
        y,mo,d=map(int,m.groups());dt.date(y,mo,d);return y
    m=re.fullmatch(r"(\d{1,2})[-/](\d{1,2})[-/](20(?:15|16|17|18|19|20))",x)
    if m:
        a,b,y=map(int,m.groups())
        for mo,d in [(a,b),(b,a)]:
            try:dt.date(y,mo,d);return y
            except ValueError:pass
    raise ValueError("unsupported fourth-column date/year format")
def load(z,r):
    for n,d in DIGEST.items():
        if sha(z.read("Data and Code/Data/"+n))!=d:raise ValueError("member identity "+n)
    P,pq=read_old(z,"Flower_abundances.csv");A,aq=read_old(z,"Pollinator_abundances.csv")
    P,A=normalized_frame(P),normalized_frame(A)
    if set(P)!=set(A):raise ValueError("census site-year mismatch")
    r["source_census"]={"plant":pq,"visitor":aq}
    source_semantics(z,r)
    df=pd.read_csv(io.BytesIO(z.read("Data and Code/Data/Interactions.csv")),dtype=str,keep_default_na=False)
    cols=["Site_ID","Pollinator_gen_sp","Plant_gen_sp","0"]
    if list(df.columns)!=cols:raise ValueError("interaction header")
    for c in cols[:3]:unique_norm(set(df[c]))
    I=co.defaultdict(lambda:co.defaultdict(set))
    counts=co.Counter()
    for s,v,p,d in df.itertuples(index=False,name=None):
        y=parse_year(d.strip());k=(norm(s),y);v=norm(v);p=norm(p)
        if k not in P:raise ValueError("interaction outside verified census site-year frame")
        I[k][v].add(p)
        counts[y]+=1
    if set(I)!=set(P):raise ValueError("incomplete observed network coverage")
    q=co.Counter()
    for k,vs in I.items():
        for v,ps in vs.items():
            for p in ps:
                q["annual_links"]+=1
                q["plant_positive" if p in P[k] and P[k][p]>0 else ("plant_census_zero" if p in P[k] else "plant_unmatched")]+=1
                q["visitor_positive" if v in A[k] and A[k][v]>0 else ("visitor_census_zero" if v in A[k] else "visitor_unmatched")]+=1
    r["source_links"]={"raw_rows":len(df),"site_years":len(I),"year_row_counts":dict(counts),**q}
    return sorted({s for s,y in P}),P,A,I
def row(s,t,v,L,P,A,I,allowed):
    pt,pn=P[s,t],P[s,t+1]
    if v not in A[s,t]:return None,"visitor_not_census_recognized"
    av=A[s,t][v]
    if av<=0:return None,"visitor_census_zero"
    if not L or any(p not in pt for p in L):return None,"baseline_partner_unmatched"
    if any(pt[p]<=0 for p in L):return None,"baseline_partner_census_zero"
    ds=[I[d,t][v] for d in allowed if d!=s and v in I[d,t]]
    if not ds:return None,"no_training_donor"
    D=set().union(*ds);Dm=D&set(pt);alt=Dm-L
    if not Dm:return None,"no_census_recognized_donor_plant"
    B=sum(pt[p] for p in L);F=sum(pn[p] for p in L);T0=sum(pt.values());T1=sum(pn.values())
    if min(B,T0,T1)<=0:return None,"zero_total_flowers"
    x=max(0.,1-F/B);g=max(0.,math.log((1+F)/(1+B)));a=sum(pn[p] for p in alt)/T1
    if not 0<=x<=1 or not 0<=a<=1+1e-12:raise ArithmeticError("resource fraction")
    raw=[av,len(L),len(D),len(ds),len(D-L),B,T0,T1,sum(z>0 for z in pt.values()),sum(z>0 for z in pn.values())]
    return [math.log1p(z) for z in raw]+[g,x,a,t-2015,EFFORT[t+1],len(Dm)/len(D)],None
def rows(target,allowed,P,A,I):
    X=[];y=[];ss=[];skips=co.Counter()
    for s in target:
        for t in YEARS[:-1]:
            for v,L in sorted(I[s,t].items()):
                x,why=row(s,t,v,L,P,A,I,allowed)
                if x is None:skips[why]+=1;continue
                X.append(x);y.append(int(v in I[s,t+1]));ss.append(s)
    return np.array(X,dtype=float).reshape((-1,len(NAMES))),np.array(y,dtype=int),np.array(ss),dict(skips)
def summary(x,y,skips):
    return {**stats_support(x,y,skips),"mean_donor_census_coverage":float(x[:,-1].mean()) if len(x) else None}
def evaluate(sites,P,A,I,r):
    folds=[];ready=[]
    for i,h in enumerate(sites):
        tr=[s for s in sites if s!=h]
        x,y,ss,sk=rows(tr,tr,P,A,I);xt,yt,_,skt=rows([h],tr,P,A,I)
        q={"fold":i+1,"train":summary(x,y,sk),"test":summary(xt,yt,skt)}
        q["eligible"]=len(yt)>=20 and min(int(yt.sum()),len(yt)-int(yt.sum()))>=5 and len(set(y))==2 and len(x)>0 and float(np.std(extend(x)[:,-1]))>1e-12
        folds.append(q)
        if q["eligible"]:ready.append((q,x,y,ss,xt,yt))
    r["fold_support"]=folds
    r["eligible_folds"]=len(ready)
    if len(ready)!=12:r["status"]="STOP_HELD_SITE_SUPPORT";return
    for q,x,y,ss,xt,yt in ready:
        b,c,k=fit_score(x,y,ss,xt,yt)
        q.update(baseline_logloss=b,extended_logloss=c,gain=b-c,interaction_coefficient=k)
    b=mean(q["baseline_logloss"] for q in folds);c=mean(q["extended_logloss"] for q in folds)
    g=sum(q["gain"]>0 for q in folds);k=sum(q["interaction_coefficient"]>0 for q in folds)
    r.update(status="DESCRIPTIVE_SUPPORT" if b>c and g>=9 and k>=9 else "NOT_SUPPORTED",
        model_fits=24,mean_baseline_logloss=b,mean_extended_logloss=c,mean_gain=b-c,relative_reduction=(b-c)/b,
        positive_gain_sites=g,positive_interaction_folds=k,held_sites=12,total_test_rows=sum(q["test"]["rows"] for q in folds),
        aggregate_test_positive=sum(q["test"]["positive"] for q in folds))
def tests():
    assert parse_year("2015")==2015 and parse_year("2020-02-29")==2020
    try:parse_year("0")
    except ValueError:pass
    else:raise AssertionError("bad date passed")
    s=["a","b","c"];P={};A={};I={}
    for h in s:
        for t in YEARS:
            P[h,t]={"p":4. if t==2015 else 2.,"q":2.,"r":3.}
            A[h,t]={"v":3.};I[h,t]={"v":{"p"} if h=="a" else {"q","unknown"} if h=="b" else {"r"}}
    f,_=row("a",2015,"v",{"p"},P,A,I,["b"])
    assert abs(f[11]-.5)<1e-12 and abs(f[12]-2/7)<1e-12 and abs(f[-1]-.5)<1e-12
    assert f==row("a",2015,"v",{"p"},P,A,I,["a","b"])[0]
    I["a",2016]={"v":{"r"}};assert f==row("a",2015,"v",{"p"},P,A,I,["b"])[0]
    assert row("a",2015,"v",{"p","unknown"},P,A,I,["b"])[0] is None
    assert row("a",2015,"v",{"p"},P,A,I,["a"])[0] is None
    print("PASS conditional baseline measurement, unknown-donor coverage, no held-site donor, follow-up link invariance and date parsing")
def main():
    tests()
    if "--test" in sys.argv:return
    r={"analysis":"earlier-release conditional measured resource buffering","fresh_confirmation":False,"prior_strict_stop_preserved":True,"model_fits":0,"feature_names":NAMES,"endpoint":"local annual link redetection"}
    try:
        b=fetch(OLD_URL,2_000_000)
        if len(b)!=243879 or sha(b)!=OLD_SHA or hashlib.md5(b).hexdigest()!=OLD_MD5:raise ValueError("source archive identity")
        with zipfile.ZipFile(io.BytesIO(b)) as z:s,P,A,I=load(z,r)
        evaluate(s,P,A,I,r)
    except Exception as e:r.update(status="SOURCE_OR_MODEL_STOP",reason=type(e).__name__+": "+str(e)[:500])
    pathlib.Path("regional_resource_sixyear_conditional_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
