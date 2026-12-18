#!/usr/bin/env python3
"""Spatial aggregation of temporal changes in observed positive resource records."""
import collections as co
import datetime as dt
import hashlib,io,itertools,json,math,pathlib,random,sys,urllib.request
from statistics import mean
import numpy as np
import pandas as pd

URL="https://zenodo.org/records/4744654/files/OIK-07303_database.csv?download=1"
SHA="9a9d865501d80312b0d856cc023956020fb99f744dba2b6c3192aa1540e20a3f"
MD5="7a70c3e2356611b0871c163a2f9aed4a"
SIZE=18989528
DRAWS=24
NULLS=39
EPS=1e-12

def seed(key):
    return int.from_bytes(hashlib.sha256(repr(key).encode()).digest()[:8],"big")

def source():
    req=urllib.request.Request(URL,headers={"User-Agent":"Structural-research-positive-resource-records/1.0"})
    with urllib.request.urlopen(req,timeout=90) as h:
        raw=h.read(SIZE+1)
    if len(raw)!=SIZE or hashlib.sha256(raw).hexdigest()!=SHA or hashlib.md5(raw).hexdigest()!=MD5:
        raise ValueError("original source digest/length mismatch")
    try:
        raw.decode("utf-8");codec="utf-8"
    except UnicodeDecodeError:codec="latin-1"
    df=pd.read_csv(io.BytesIO(raw),encoding=codec)
    needed=["study","sSite","higher","lower","freq","cdate","sgrain"]
    if not set(needed)<=set(df):raise ValueError("original source schema changed")
    f=pd.to_numeric(df.freq,errors="coerce");d=pd.to_datetime(df.cdate,errors="coerce")
    if len(df)!=150914 or df.study.nunique()!=30 or f.sum()!=245969 or (f<0).any() or (f.dropna()%1!=0).any():
        raise ValueError("original source grain changed")
    valid=df[["study","sSite","higher","lower"]].notna().all(axis=1)&d.notna()&f.notna()&(f>0)&(f%1==0)&df.sgrain.eq("day")
    w=df.loc[valid,["study","sSite","higher","lower"]].copy()
    w["day"]=d[valid].dt.date
    if len(w)!=114965 or w.study.nunique()!=23 or f[valid].sum()!=186950:
        raise ValueError("fixed daily universe changed")
    unique=w.drop_duplicates()
    by=co.defaultdict(lambda:co.defaultdict(lambda:co.defaultdict(lambda:co.defaultdict(set))))
    for st,site,v,p,day in unique.itertuples(index=False,name=None):
        by[str(st)][day.year][str(site)][day].add((str(v),str(p)))
    qa=dict(raw_rows=len(df),source_labels=df.study.nunique(),day_rows=len(w),day_study_labels=w.study.nunique(),
            positive_day_incidence_records=len(unique),recorded_daily_visits=int(f[valid].sum()),source_text_encoding=codec,
            compiled_site_keys=sum(len({s for y in yy.values() for s in y}) for yy in by.values()))
    return by,sorted(map(str,df.study.unique())),qa

def month_groups(days):
    out=co.defaultdict(list)
    for d in sorted(days):out[d.month].append(d)
    return out

def contexts(by,labels):
    out=[];flow=[]
    for st in labels:
        years=by.get(st,{})
        if not years:
            flow.append(dict(source=st,axis="both",status="NO_DAILY_SOURCE"));continue
        ay=[(y,y+1) for y in sorted(years) if y+1 in years]
        if not ay:flow.append(dict(source=st,axis="annual",status="NO_ADJACENT_YEARS"))
        for y0,y1 in ay:
            a,b=years[y0],years[y1];spec={}
            for site in sorted(set(a)&set(b)):
                ma,mb=month_groups(a[site]),month_groups(b[site])
                ss=[(k,ma[k],mb[k],min(len(ma[k]),len(mb[k]))) for k in sorted(set(ma)&set(mb))]
                if sum(x[3] for x in ss)>=4:spec[site]=ss
            q=dict(source=st,axis="annual",years=[y0,y1],sites=len(spec),
                   matched_positive_days_per_phase=sum(sum(x[3] for x in ss) for ss in spec.values()))
            if len(spec)>=3:out.append((q,spec,a,b))
            else:flow.append(dict(q,status="STOP_MATCHED_SITE_DAY_SUPPORT"))
        for y in sorted(years):
            a=years[y];days=[d for ss in a.values() for d in ss]
            mid=min(days)+(max(days)-min(days))//2
            spec={}
            for site in sorted(a):
                early=sorted(d for d in a[site] if d<=mid)
                late=sorted(d for d in a[site] if d>mid)
                m=min(len(early),len(late))
                if m>=4:spec[site]=[(0,early,late,m)]
            q=dict(source=st,axis="seasonal",years=[y],sites=len(spec),
                   matched_positive_days_per_phase=sum(sum(x[3] for x in ss) for ss in spec.values()))
            if len(spec)>=3:out.append((q,spec,a,a))
            else:flow.append(dict(q,status="STOP_MATCHED_SITE_DAY_SUPPORT"))
    return out,flow

def date_records(spec,a,b,key,draw):
    rng=random.Random(seed((key,draw,"day_subset")))
    # records[visitor][site][month_or_0][phase] -> plant counts
    records=co.defaultdict(lambda:co.defaultdict(lambda:co.defaultdict(lambda:[co.Counter(),co.Counter()])))
    for site,ss in spec.items():
        for block,early,late,m in ss:
            for t,(dd,source_days) in enumerate(((early,a),(late,b))):
                selected=sorted(rng.sample(dd,m))
                for day in selected:
                    for v,p in sorted(source_days[site][day]):
                        records[v][site][block][t][p]+=1
    return records

def D(x):
    n=x.sum(axis=-1)
    if np.any(n<2):raise ValueError("undefined record breadth")
    return 1-(x*(x-1)).sum(axis=-1)/(n*(n-1))

def paired_stats(L,P):
    L=np.asarray(L);P=np.asarray(P)
    A=np.mean(np.abs(L)-np.abs(P),axis=0)
    direction=np.mean(np.abs(L)-np.where(np.abs(L)>EPS,np.sign(L),0)*P,axis=0)
    nonzero=(np.abs(L)>EPS)&(np.abs(P)>EPS)
    rev=nonzero&(L*P<0)
    den=nonzero.sum(axis=0);num=rev.sum(axis=0)
    frac=np.divide(num,den,out=np.full(np.shape(den),np.nan,dtype=float),where=den>0)
    return A,direction,frac,den

def sum_counts(blocks):
    return [sum((v[t] for v in blocks.values()),co.Counter()) for t in (0,1)]

def split(pool,n,rng):
    if n==0:return np.zeros((NULLS,len(pool)),dtype=np.int64)
    if n==pool.sum():return np.tile(pool,(NULLS,1))
    return rng.multivariate_hypergeometric(pool,n,size=NULLS)

def score(records,sites,key,draw,do_null=True):
    roster=[]
    C=[]
    R={s:[] for s in sites}
    for v,by in sorted(records.items()):
        sums={site:sum_counts(blocks) for site,blocks in by.items()}
        tot=[sum((x[t] for x in sums.values()),co.Counter()) for t in (0,1)]
        if min(map(lambda c:sum(c.values()),tot))<2:continue
        plants=sorted(set(tot[0])|set(tot[1]))
        ix={p:i for i,p in enumerate(plants)}
        def arr(c):
            z=np.zeros(len(plants),dtype=np.int64)
            for p,n in c.items():z[ix[p]]=n
            return z
        A=np.array([arr(c) for c in tot])
        pp=D(A)
        P=float(pp[1]-pp[0]);C.append(P)
        M=sorted(site for site,x in sums.items() if min(sum(c.values()) for c in x)>=2)
        if not M:continue
        LL=[D(np.array([arr(c) for c in sums[site]])) for site in M]
        for site,l in zip(M,LL):R[site].append(float(l[1]-l[0]))
        local=np.mean(LL,axis=0)
        roster.append((v,by,plants,ix,M,local,pp))
    if len(roster)<5 or any(not x for x in R.values()):
        return None,dict(pooled_shared=len(C),locally_supported=len(roster),sites_with_shared=sum(bool(x) for x in R.values()))
    L=[];P=[];earlyL=[];lateL=[];earlyP=[];lateP=[]
    Ln=[];Pn=[]
    for v,by,plants,ix,M,local,pp in roster:
        L.append(float(local[1]-local[0]));P.append(float(pp[1]-pp[0]))
        earlyL.append(float(local[0]));lateL.append(float(local[1]));earlyP.append(float(pp[0]));lateP.append(float(pp[1]))
        if not do_null:continue
        rng=np.random.default_rng(seed((key,draw,v,"conditional_null")))
        p0=np.zeros((NULLS,len(plants)),dtype=np.int64);p1=p0.copy();ll=[]
        for site,blocks in sorted(by.items()):
            s0=np.zeros_like(p0);s1=np.zeros_like(p1)
            for k,(a,b) in sorted(blocks.items()):
                pool=np.zeros(len(plants),dtype=np.int64)
                for p,n in (a+b).items():pool[ix[p]]=n
                aa=split(pool,sum(a.values()),rng);bb=pool[None,:]-aa
                if not (np.all(aa.sum(axis=1)==sum(a.values())) and np.all(bb.sum(axis=1)==sum(b.values()))):
                    raise ArithmeticError("null count mismatch")
                s0+=aa;s1+=bb
            p0+=s0;p1+=s1
            if site in M:ll.append(D(s1)-D(s0))
        if len(ll)!=len(M):raise ArithmeticError("fixed local roster changed")
        Ln.append(np.mean(ll,axis=0));Pn.append(D(p1)-D(p0))
    WL,WS,WR,WP=mean(L),mean(P),mean(mean(x) for x in R.values()),mean(C)
    close=lambda a,b: abs(a-b)<EPS
    if not close(WP-WR,(WP-WS)+(WS-WL)+(WL-WR)):raise ArithmeticError("bridge identity")
    a,d,rev,den=paired_stats(L,P)
    z=dict(attenuation=float(a),directional_loss=float(d),opposite_fraction=float(rev) if np.isfinite(rev) else None,
           opposite_denominator=int(den),local_species_equal=WL,pooled_same_roster=WS,local_site_equal=WR,
           pooled_all_shared=WP,scale_gap=WP-WR,pooled_only=WP-WS,same_roster_pooling=WS-WL,
           species_vs_site_weight=WL-WR,pooled_shared=len(C),locally_supported=len(roster),
           pooled_only_fraction=1-len(roster)/len(C),local_early=mean(earlyL),local_late=mean(lateL),
           pooled_early=mean(earlyP),pooled_late=mean(lateP),
           abs_local=mean(map(abs,L)),abs_pooled=mean(map(abs,P)))
    if do_null:
        na,nd,nr,nrden=paired_stats(Ln,Pn)
        z.update(null_attenuation=float(na.mean()),attenuation_minus_null=float(a-na.mean()),
                 null_directional_loss=float(nd.mean()),directional_loss_minus_null=float(d-nd.mean()),
                 null_opposite_fraction=float(nr[np.isfinite(nr)].mean()) if np.isfinite(nr).any() else None,
                 null_opposite_defined=int(np.isfinite(nr).sum()))
        z["opposite_minus_null"]=z["opposite_fraction"]-z["null_opposite_fraction"] if z["opposite_fraction"] is not None and z["null_opposite_fraction"] is not None else None
    return z,None

def summarize(rows):
    if not rows:return {}
    return {k:mean(v) if (v:=[q[k] for q in rows if q.get(k) is not None]) else None for k in rows[0]}

def run_context(q,spec,a,b):
    key=(q["source"],q["axis"],tuple(q["years"]))
    out=[];fails=[]
    for draw in range(DRAWS):
        records=date_records(spec,a,b,key,draw)
        z,fail=score(records,list(spec),key,draw)
        if z is None:fails.append(fail)
        else:out.append(z)
    ans=dict(q,qualified_draws=len(out),failed_draws=len(fails))
    if fails:ans["failed_support_mean"]=summarize(fails)
    if len(out)<18:return dict(ans,status="STOP_SHARED_LABEL_SUPPORT")
    s=summarize(out)
    return dict(ans,status="DESCRIPTIVE_COMPLETE",summary=s,draw_attenuation_positive=sum(z["attenuation"]>EPS for z in out),
                draw_attenuation_minus_null_positive=sum(z["attenuation_minus_null"]>EPS for z in out))

def macro(results,labels):
    out={}
    for axis in ("annual","seasonal"):
        q=[x for x in results if x["axis"]==axis and x["status"]=="DESCRIPTIVE_COMPLETE"]
        ss=[]
        for st in labels:
            g=[x["summary"] for x in q if x["source"]==st]
            if g:ss.append(dict(source=st,contexts=len(g),summary=summarize(g)))
        out[axis]=dict(scored_contexts=len(q),scored_source_labels=len(ss),source_summaries=ss,
                       source_equal=summarize([x["summary"] for x in ss]),
                       source_positive_attenuation=sum(x["summary"]["attenuation"]>EPS for x in ss),
                       source_positive_excess=sum(x["summary"]["attenuation_minus_null"]>EPS for x in ss))
    return out

def tests():
    a=np.array([3,2,1]);rec=[h for h,n in enumerate(a) for _ in range(n)]
    assert abs(D(a)-mean(x!=y for i,x in enumerate(rec) for j,y in enumerate(rec) if i!=j))<EPS
    A,d,r,n=paired_stats([.5,-.2],[.1,.3]);assert abs(A-.15)<EPS and r==.5 and n==2
    A,d,r,n=paired_stats([.1],[.5]);assert A<0
    p=np.array([4,3,2]);rng=np.random.default_rng(12);x=split(p,3,rng)
    assert np.all(x.sum(1)==3) and np.all(x<=p) and np.all(split(p,0,rng)==0)
    by={"v"+str(i):{s:{0:[co.Counter({"a":3,"b":2}),co.Counter({"a":2,"b":3})]} for s in "ABC"} for i in range(5)}
    z,f=score(by,list("ABC"),"test",0)
    assert f is None and z["locally_supported"]==5 and abs(z["attenuation"])<EPS
    assert abs(z["scale_gap"]-z["pooled_only"]-z["same_roster_pooling"]-z["species_vs_site_weight"])<EPS
    bad,f=score(dict(list(by.items())[:4]),list("ABC"),"test",0);assert bad is None
    early=[dt.date(2010,1,d) for d in range(1,7)]
    late=[dt.date(2011,1,d) for d in range(1,5)]
    a={s:{d:{("v","p")} for d in early} for s in "ABC"}
    b={s:{d:{("v","p")} for d in late} for s in "ABC"}
    spec={s:[(1,early,late,4)] for s in "ABC"}
    rr=date_records(spec,a,b,"test",1)
    assert all(sum(rr["v"][s][1][t].values())==4 for s in "ABC" for t in (0,1))
    print("PASS record-pair identity, nontrivial attenuation/amplification and reversal, count-preserving null, fixed roster/bridge, low support stop, balanced date subset")

def main():
    tests()
    if "--test" in sys.argv:return
    result=dict(analysis="independent resource-system retrospective spatial aggregation",fresh_confirmation=False,raw_rows_exported=False)
    try:
        by,labels,qa=source();result["source"]=qa
        ctx,flow=contexts(by,labels)
        for q,spec,a,b in ctx:
            z=run_context(q,spec,a,b);flow.append(z)
            print("CONTEXT "+json.dumps(z,sort_keys=True,allow_nan=False),flush=True)
        result.update(status="DESCRIPTIVE_ANALYSIS_COMPLETE",contexts=flow,macro=macro(flow,labels))
    except Exception as e:result.update(status="SOURCE_OR_ANALYSIS_STOP",reason=type(e).__name__+": "+str(e)[:600])
    pathlib.Path("pollinator_spatial_breadth_receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps({k:v for k,v in result.items() if k!="contexts"},sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
