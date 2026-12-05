#!/usr/bin/env python3
"""Conditional recorded assemblage transfer, not a trap-opportunity or colonization test."""
import collections,csv,hashlib,io,itertools,json,math,pathlib,sys
from statistics import mean
import numpy as np
from belongdead_31123_original_source_plot_tree_grain import get_original
SHA="73f759e8ce8b2e302dbbc5bddc947252caeb5b0b1fb15aa0280e732f7a31617e"
DRAW=64
EPS=.05
FIELDS=["Exploratory","PlotID","TreeID","TreeSpecies","CollectionYear","Traptype","SpeciesID","NumberAdults"]

def parse(raw,report):
    if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("frozen original 31123 digest changed")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    report["source_header"]=reader.fieldnames
    if len(reader.fieldnames)!=17 or not set(FIELDS)<=set(reader.fieldnames):raise ValueError("author field schema mismatch")
    host_by_tree=collections.defaultdict(set);all_logs=set();all_plots=set();all_years=set();all_hosts=set()
    cells=collections.defaultdict(collections.Counter); qa=collections.Counter();types=collections.Counter()
    for r in reader:
        qa["rows"]+=1
        if None in r or any(r[k] is None for k in FIELDS):raise ValueError("malformed original row")
        reg,plot,tree,host,year,method,taxon,count=[r[k].strip() for k in FIELDS]
        if any(not s or s.casefold() in {"na","nan","null"} for s in [reg,plot,tree,host,year,method]):raise ValueError("missing source physical key")
        if year not in {str(v) for v in range(2010,2018)}:raise ValueError("unexpected collection year")
        all_logs.add((reg,plot,tree));all_plots.add((reg,plot));all_years.add(year);all_hosts.add(host);host_by_tree[(reg,plot,tree)].add(host)
        types[method]+=1
        if count.casefold() in {"","na","nan","null"}:qa["missing_adult_count"]+=1;continue
        v=float(count)
        if not math.isfinite(v) or v<0 or not v.is_integer():raise ValueError("noninteger or negative author adult count")
        if v==0:qa["explicit_zero_adult_rows"]+=1;continue
        if not taxon or taxon.casefold() in {"na","nan","null","unknown"}:qa["positive_rows_without_taxon"]+=1;continue
        qa["positive_named_rows"]+=1;qa["positive_recorded_adults"]+=int(v)
        # Aggregate only actual recorded positives within same source year and
        # literal sampling method; a nonexistent cell is never created.
        cells[(reg,year,method,plot,host)][taxon]+=int(v)
    assert qa["rows"]==59850 and len(all_logs)==379 and len(all_plots)==30 and len(all_hosts)==13 and len(all_years)==8
    assert all(len(v)==1 for v in host_by_tree.values())
    report["source_qa"]={**dict(qa),"plots":len(all_plots),"physical_logs":len(all_logs),"host_labels":len(all_hosts),"years":len(all_years),
        "literal_method_row_counts":dict(types),"positive_plot_host_year_method_cells":len(cells),"recorded_taxon_labels":len(set().union(*(set(c) for c in cells.values())))}
    return cells

def distributions(counters,roster,abundance):
    ix={v:i for i,v in enumerate(roster)};x=np.zeros((len(counters),len(roster)+1))
    for i,c in enumerate(counters):
        for k,v in c.items():x[i,ix.get(k,len(roster))]+=v if abundance else 1
    if not (x.sum(axis=1)>0).all():raise ValueError("conditional positive cell empty")
    return x/x.sum(axis=1,keepdims=True)

def subsamples(n,m,seed):
    if n<m or m<1:raise ValueError("bad matched reference count")
    k=math.comb(n,m)
    if k<=DRAW:return np.array(list(itertools.combinations(range(n),m)),dtype=int)
    rng=np.random.default_rng(seed);seen=set()
    while len(seen)<DRAW:seen.add(tuple(sorted(rng.choice(n,size=m,replace=False).tolist())))
    return np.array(sorted(seen),dtype=int)

def smooth(x):return (1-EPS)*x+EPS/x.shape[-1]

def score_arm(x,sub,y):
    p=smooth(x[sub].mean(axis=1))
    loss=-np.log(p)@y
    h2=.5*((np.sqrt(p)-np.sqrt(y))**2).sum(axis=1)
    return {"logloss":float(loss.mean()),"hellinger2":float(h2.mean())}

def aggregate(rows):
    # Equal weight for target hosts within a recorded plot/year/method, then
    # methods within plot/year, plots within region/year, and region/year blocks.
    keys=["host_logloss","recipient_logloss","global_logloss","combined_logloss","host_h2","recipient_h2","unseen_target_fraction"]
    def av(q):
        return {k:mean(v[k] for v in q) for k in keys}
    def collapse(q,fields):
        g=collections.defaultdict(list)
        for v in q:g[tuple(v[k] for k in fields)].append(v)
        return [dict(zip(fields,k),**av(v)) for k,v in sorted(g.items())]
    a=collapse(rows,["region","year","plot","method"]);b=collapse(a,["region","year","plot"])
    c=collapse(b,["region","year"]);d=collapse(c,["region"])
    def summary(q):
        z=av(q);z["host_minus_recipient"]=z["host_logloss"]-z["recipient_logloss"]
        z["recipient_minus_global"]=z["recipient_logloss"]-z["global_logloss"]
        return z
    year=collections.defaultdict(list);reg=collections.defaultdict(list)
    for v in c:year[v["year"]].append(v);reg[v["region"]].append(v)
    return {"overall_region_equal":summary(d),"by_region":{k:summary(v) for k,v in sorted(reg.items())},"by_year":{k:summary(v) for k,v in sorted(year.items())},
        "target_cells":len(rows),"plot_years":len(b),"physical_plots":len({(v["region"],v["plot"]) for v in rows}),"region_year_blocks":len(c),
        "positive_plot_years":sum(v["host_logloss"]>v["recipient_logloss"]+1e-12 for v in b),"negative_plot_years":sum(v["host_logloss"]<v["recipient_logloss"]-1e-12 for v in b)}

def evaluate(cells,abundance=False):
    strata=collections.defaultdict(dict)
    for (reg,yr,method,p,h),c in cells.items():strata[(reg,yr,method)][(p,h)]=c
    scored=[];qa=collections.Counter()
    for (reg,yr,method),g in sorted(strata.items()):
        for (p,h),target in sorted(g.items()):
            keys=sorted(k for k in g if k!=(p,h))
            a=[k for k in keys if k[1]==h and k[0]!=p];b=[k for k in keys if k[0]==p and k[1]!=h]
            m=min(len(a),len(b))
            if m<2:qa["excluded_fewer_than_two_positive_reference_cells_per_arm"]+=1;continue
            assert not (set(a)&set(b)) and (p,h) not in a+b
            roster=sorted(set().union(*(set(g[k]) for k in keys)))
            xx=distributions([g[k] for k in keys],roster,abundance);idx={k:i for i,k in enumerate(keys)}
            y=distributions([target],roster,abundance)[0]
            xa=xx[[idx[k] for k in a]];xb=xx[[idx[k] for k in b]]
            seed=int.from_bytes(hashlib.sha256(repr((reg,yr,method,p,h)).encode()).digest()[:8],"big")
            sa=subsamples(len(a),m,seed);sb=subsamples(len(b),m,seed^12345)
            ha=score_arm(xa,sa,y);rb=score_arm(xb,sb,y)
            glob=smooth(xx.mean(axis=0))
            # Fixed equal-weight mixture of the two full reference arms,
            # separate from matched-reference primary contrast.
            mix=smooth(.5*(xa.mean(axis=0)+xb.mean(axis=0)))
            scored.append({"region":reg,"year":yr,"plot":p,"method":method,"host":h,
                "host_logloss":ha["logloss"],"recipient_logloss":rb["logloss"],"global_logloss":float(-np.log(glob)@y),"combined_logloss":float(-np.log(mix)@y),
                "host_h2":ha["hellinger2"],"recipient_h2":rb["hellinger2"],"unseen_target_fraction":float(y[-1])})
            qa["eligible_cells"]+=1;qa["matched_reference_cell_sum"]+=m
    if not scored:return {"status":"NO_ELIGIBLE_CONDITIONAL_CONTEXTS","support":dict(qa)}
    return {"status":"CONDITIONAL_COMPOSITION_DESCRIPTIVE_COMPLETE","support":dict(qa),**aggregate(scored)}

def test():
    c={("R","2010","M",p,h):collections.Counter({p:2,h:1}) for p in ["p1","p2","p3"] for h in ["h1","h2","h3"]}
    q=evaluate(c)
    assert q["target_cells"]==9 and q["physical_plots"]==3
    assert abs(q["overall_region_equal"]["host_minus_recipient"])<1e-12
    q=evaluate(c,True);assert q["overall_region_equal"]["host_minus_recipient"]>0
    c[("R","2010","M","p1","h1")]["onlytarget"]=1
    q=evaluate(c);assert q["overall_region_equal"]["unseen_target_fraction"]>0
    assert len(subsamples(13,6,1))==64 and len(subsamples(3,2,1))==3
    print("PASS balanced reference cells, equal host/recipient known truth, conditional recorded taxa, target-only category")

def main():
    r={"status":"SOURCE_INTAKE","analysis_type":"separate_positive_record_conditional_transfer","old_scores_recomputed":False,"raw_rows_exported":False,"trap_opportunity_absence_claim":False}
    try:
        cells=parse(get_original(),r)
        r["primary_taxon_equal"]=evaluate(cells)
        r["secondary_adult_weighted"]=evaluate(cells,True)
        r["status"]="CONDITIONAL_TRANSFER_COMPLETE" if r["primary_taxon_equal"]["status"]=="CONDITIONAL_COMPOSITION_DESCRIPTIVE_COMPLETE" else "LIMITED_SUPPORT"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:500]
    pathlib.Path("belongdead_conditional_transfer_receipt.json").write_text(json.dumps(r,indent=2))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
