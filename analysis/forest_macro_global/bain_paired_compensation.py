#!/usr/bin/env python3
"""Fixed paired compensation and visitor-accounting contrast in Bain 2022."""
import collections as co,csv,itertools,io,json,math,pathlib,re,sys
from statistics import mean
from bain_source_exact_schema import FILES,load
H="helianthella_quinquenervis"
P="potentilla_pulcherrima"
E="erigeron_speciosus"
def label(s):return re.sub(r"[\s_-]+","_",s.strip().casefold())
def arm(s):
    z=label(s)
    if z in {"control","c","hq_control","helianthella_control","with_hq","hq_present","present","unmanipulated","control_plot"}:return "C"
    if z in {"removal","r","treatment","flower_removal","hq_removal","helianthella_removal","no_hq","without_hq","hq_removed","removed","removal_plot","experimental"}:return "T"
    raise ValueError("unknown explicit treatment label "+repr(s))
def week(s):
    m=re.fullmatch(r"(?:week\s+)?([123])",s.strip().casefold())
    if not m:raise ValueError("unknown week label "+repr(s))
    return int(m.group(1))
def integer(s):
    x=float(s)
    if not math.isfinite(x) or x<0 or x!=int(x):raise ValueError("invalid integer count")
    return int(x)
def intake(vtext,ftext,r):
    v=list(csv.DictReader(io.StringIO(vtext)));f=list(csv.DictReader(io.StringIO(ftext)))
    req={"num","date","week","start_time","R1_pairs","R1_plots","treatment","plant","pollinator","num_total_visits"}
    if not v or not req<=set(v[0]):raise ValueError("visit schema")
    if len({x["num"] for x in v})!=len(v):raise ValueError("nonunique row id")
    r["literal_treatment_labels"]=sorted({x["treatment"] for x in v})
    plot={};pairs=co.defaultdict(dict);records=co.defaultdict(co.Counter);ses=co.defaultdict(set);total=co.Counter();taxa=set();labels=co.defaultdict(set)
    for x in v:
        pair=int(x["R1_pairs"]);p=int(x["R1_plots"]);w=week(x["week"]);a=arm(x["treatment"])
        if w not in {1,2,3} or pair not in range(1,11) or p not in range(1,21):raise ValueError("site/week key")
        if p in plot and plot[p]!=(pair,a):raise ValueError("plot mapping collision")
        plot[p]=(pair,a)
        if a in pairs[pair] and pairs[pair][a]!=p:raise ValueError("pair mapping collision")
        pairs[pair][a]=p
        if not x["date"].strip() or not x["start_time"].strip():raise ValueError("missing session key")
        ses[p,w].add((x["date"],x["start_time"]))
        n=integer(x["num_total_visits"])
        if n==0:continue
        if not x["plant"].strip() or not x["pollinator"].strip() or x["plant"].strip().casefold() in {"na","nan","none"} or x["pollinator"].strip().casefold() in {"na","nan","none"}:raise ValueError("positive row unknown label")
        plant=label(x["plant"]);visitor=x["pollinator"].strip()
        labels[plant].add(x["plant"].strip())
        records[pair,w,a][plant,visitor]+=n;total[a,plant]+=n;taxa.add(visitor)
    r["source_checks"]={"visit_rows":len(v),"pairs":len(pairs),"plots":len(plot),"visitor_labels":len(taxa),"sessions_distribution":dict(co.Counter(len(ses[p,w]) for p in plot for w in (1,2,3))),"arm_totals":{a:sum(n for (b,_),n in total.items() if b==a) for a in ("C","T")}}
    if len(plot)!=20 or len(pairs)!=10 or any(set(x)!={"C","T"} for x in pairs.values()):raise ValueError("pair support")
    if max(map(len,ses.values()))>6:raise ValueError("more recorded session keys than author protocol")
    if any(len(q)>1 for q in labels.values()):raise ValueError("plant key normalization collision")
    if r["source_checks"]["arm_totals"]!={"C":5479,"T":4010} or len(taxa)!=60:raise ValueError("published margins differ")
    for a,z,n in [("C",H,2122),("T",H,0),("C",P,1530),("T",P,1824),("C",E,1452),("T",E,1703)]:
        if total[a,z]!=n:raise ValueError("published plant count mismatch "+a+" "+z)
    r["source_checks"]["all_360_sessions_represented"]=all(len(ses[p,w])==6 for p in plot for w in (1,2,3))
    if not f or not {"R1_pairs","R1_plots","week","treatment","plant","num_flowers"}<=set(f[0]):raise ValueError("flower census schema")
    fs=co.defaultdict(list)
    for x in f:
        pair,p,w,a=int(x["R1_pairs"]),int(x["R1_plots"]),week(x["week"]),arm(x["treatment"])
        if p not in plot or plot[p]!=(pair,a) or w not in {1,2,3}:raise ValueError("census plot identity")
        z=label(x["plant"]);n=integer(x["num_flowers"]);fs[pair,w,a,z].append(n)
    cv=co.Counter();vv=co.Counter()
    for (pair,w,a),d in records.items():
        for z in {k[0] for k in d if k[0]!=H}:
            key=(pair,w,a,z);v=fs.get(key)
            state="positive_census" if v and max(v)>0 else ("census_zero" if v else "not_listed")
            cv[state]+=1;vv[state]+=sum(n for (p,_),n in d.items() if p==z)
    r["flower_census_coverage"]={"rows":len(f),"distinct_keys":len(fs),"multiple_census_rows":sum(len(v)>1 for v in fs.values()),"remaining_plant_plot_week_keys":dict(cv),"visits_on_keys":dict(vv),"rule":"at least one positive recorded census value; no imputation"}
    return records
def combine(records,pair,weeks,a):
    c=co.Counter()
    for w in weeks:c.update(records[pair,w,a])
    return c
def contrast(C,T):
    c=co.Counter();t=co.Counter();focal=co.Counter();tc=co.Counter()
    for (p,s),n in C.items():
        tc[s]+=n
        if p==H:focal[s]+=n
        else:c[s]+=n
    for (p,s),n in T.items():
        if p==H and n:raise ValueError("removed resource visited")
        t[s]+=n
    out={"L":sum(focal.values()),"G":sum(t.values())-sum(c.values()),"control_remaining":sum(c.values()),"treatment_remaining":sum(t.values()),"groups":{},"common_status":{}}
    for s in sorted(set(tc)|set(t)):
        g="control_focal_user" if focal[s]>0 else ("other_control_visitor" if tc[s]>0 else "treatment_only")
        cs="both_arms" if tc[s]>0 and t[s]>0 else ("control_only" if tc[s]>0 else "treatment_only")
        d=t[s]-c[s]
        for pool,key in [(out["groups"],g),(out["common_status"],cs)]:
            z=pool.setdefault(key,{"control_remaining":0,"treatment_remaining":0,"L":0,"G":0,"positive_gain":0,"negative_gain":0,"visitor_pair_labels":0})
            z["control_remaining"]+=c[s];z["treatment_remaining"]+=t[s];z["L"]+=focal[s];z["G"]+=d;z["positive_gain"]+=max(d,0);z["negative_gain"]+=min(d,0);z["visitor_pair_labels"]+=1
    out["net"]=out["G"]-out["L"]
    out["compensation"]=out["G"]/out["L"] if out["L"] else None
    for name in ["groups","common_status"]:
        assert sum(q["G"] for q in out[name].values())==out["G"]
        assert sum(q["L"] for q in out[name].values())==out["L"]
    return out
def merge_rows(rows):
    z={k:sum(x[k] for x in rows) for k in ["L","G","control_remaining","treatment_remaining","net"]}
    z["compensation"]=z["G"]/z["L"] if z["L"] else None
    for name in ["groups","common_status"]:
        q=co.defaultdict(co.Counter)
        for x in rows:
            for k,v in x[name].items():q[k].update(v)
        z[name]={k:dict(v) for k,v in sorted(q.items())}
        for v in z[name].values():v["net"]=v["G"]-v["L"]
    return z
def exact_flip(xs):
    obs=sum(xs);vals=[sum(s*x for s,x in zip(signs,xs)) for signs in itertools.product([-1,1],repeat=len(xs))]
    return {"observed_sum":obs,"two_sided_reference":sum(abs(v)>=abs(obs) for v in vals)/len(vals),"positive_one_sided_reference":sum(v>=obs for v in vals)/len(vals),"assignments":len(vals)}
def evaluate(records):
    rows=[]
    for pair in range(1,11):
        q=contrast(combine(records,pair,[1,2,3],"C"),combine(records,pair,[1,2,3],"T"))
        rows.append({"pair":pair,**q})
    w={str(k):merge_rows([contrast(combine(records,p,[k],"C"),combine(records,p,[k],"T")) for p in range(1,11)]) for k in (1,2,3)}
    z=merge_rows(rows)
    loo=[merge_rows([x for x in rows if x["pair"]!=p])["compensation"] for p in range(1,11)]
    return {"aggregate":z,"pairs":rows,"weeks":w,"positive_G_pairs":sum(x["G"]>0 for x in rows),"negative_total_pairs":sum(x["net"]<0 for x in rows),"leave_one_pair_out_compensation_range":[min(loo),max(loo)],"sharp_null_references":{"remaining_visits":exact_flip([x["G"] for x in rows]),"total_visits":exact_flip([x["net"] for x in rows])}}
def tests():
    assert week('week 1')==1 and week('3')==3
    q=contrast(co.Counter({(H,"a"):10,("p","a"):3,("p","b"):2}),co.Counter({("p","a"):6,("p","c"):2}))
    assert q["L"]==10 and q["G"]==3 and q["net"]==-7
    assert q["groups"]["control_focal_user"]["G"]==3 and q["groups"]["other_control_visitor"]["G"]==-2 and q["groups"]["treatment_only"]["G"]==2
    assert exact_flip([1,1])["two_sided_reference"]==.5
    print("PASS exact allocation and paired sign flip")
def main():
    tests()
    r={"analysis":"Bain paired-plot compensation accounting","prior_published_margins_inspected":True,"model_fits":0}
    try:
        v=load(FILES[0]);f=load(FILES[1]);d=intake(v,f,r);r.update(evaluate(d));r["status"]="ACCOUNTING_COMPLETE"
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("bain_paired_compensation_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
