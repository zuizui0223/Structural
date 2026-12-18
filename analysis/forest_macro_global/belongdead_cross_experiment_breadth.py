#!/usr/bin/env python3
"""Separate fixed retrospective host-breadth endpoint; no old scores called."""
import collections as co
import csv, hashlib, io, itertools, json, math, pathlib, random, re, sys
from statistics import mean
from belongdead_31123_original_source_plot_tree_grain import get_original

SHA="73f759e8ce8b2e302dbbc5bddc947252caeb5b0b1fb15aa0280e732f7a31617e"
YEARS=tuple(str(y) for y in range(2010,2016))
ALL_YEARS=set(str(y) for y in range(2010,2018))
FIELDS=["Exploratory","PlotID","TreeID","TreeSpecies","Traptype","CollectionYear","SpeciesID","NumberAdults","Saproxylic"]

def breadth(c):
    n=sum(c)
    return None if n<2 else 2-sum(x*(x-1) for x in c)/(n*(n-1))

def partition(d0,d1,H):
    a={s:v for s,c in d0.items() if (v:=breadth(c)) is not None}
    b={s:v for s,c in d1.items() if (v:=breadth(c)) is not None}
    common=set(a)&set(b)
    if not common:return None
    A,L=mean(a.values()),mean(b.values())
    CA,CL=mean(a[s] for s in common),mean(b[s] for s in common)
    z={s:breadth([x+y for x,y in zip(d0.get(s,[0]*H),d1.get(s,[0]*H))]) for s in set(a)|set(b)}
    T0=mean(z[s] for s in b)-mean(z[s] for s in a)
    W=CL-CA
    T=L-CL+CA-A
    assert abs(L-A-W-T)<1e-12
    return dict(early_breadth=A,late_breadth=L,shared_early=CA,shared_late=CL,
                delta=L-A,within_shared=W,early_specific=CA-A,late_specific=L-CL,
                turnover=T,record_exchangeable_expected_within=0.,
                record_exchangeable_expected_turnover=T0,observed_minus_expected_turnover=T-T0,
                observed_minus_expected_delta=L-A-T0,
                early_eligible=len(a),late_eligible=len(b),shared=len(common),
                shared_increase=sum(b[s]>a[s]+1e-12 for s in common),
                shared_decrease=sum(b[s]<a[s]-1e-12 for s in common))

def source(raw):
    if len(raw)!=8103493 or hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("source digest/length mismatch")
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    if len(rd.fieldnames)!=17 or not set(FIELDS)<=set(rd.fieldnames):
        raise ValueError("source header mismatch")
    hosts=co.defaultdict(set); flags=co.defaultdict(set); counts=co.Counter()
    logs=co.defaultdict(lambda:co.defaultdict(set)); n=0
    for r in rd:
        n+=1
        if None in r or any(r[k] is None for k in FIELDS):raise ValueError("bad row")
        reg,p,l,h,m,y,s,c,f=[r[k].strip() for k in FIELDS]
        v=float(c)
        if not all([reg,p,l,h,s]) or s.casefold() in {"na","nan","null","unknown"} or m!="TEK" or y not in ALL_YEARS or f not in {"yes","no"} or not math.isfinite(v) or not v.is_integer() or v<=0:
            raise ValueError("source scope mismatch")
        k=(reg,p,l);hosts[k].add(h);flags[s].add(f);counts[f]+=int(v)
        if f=="yes" and y in YEARS:logs[(reg,p,l,h)][y].add(s)
    if n!=59850 or len(hosts)!=379 or len({k[:2] for k in hosts})!=30 or len({k[0] for k in hosts})!=3 or any(len(v)!=1 for v in hosts.values()) or counts!={"yes":87517,"no":46903} or any(len(v)!=1 for v in flags.values()) or sum(v=={"yes"} for v in flags.values())!=498 or sum(v=={"no"} for v in flags.values())!=834:
        raise ValueError("original scope mismatch")
    allh=sorted(set().union(*hosts.values()))
    if len(allh)!=13:raise ValueError("original host roster mismatch")
    fixed={k:v for k,v in logs.items() if set(v)==set(YEARS)}
    return fixed,sorted({k[0] for k in hosts}),allh,{"rows":n,"physical_logs":len(hosts),"complete_six_year_positive_logs":len(fixed),"source_hosts":allh,"affirmative_adults":counts["yes"]}

def choices(groups,m):
    total=math.prod(math.comb(len(g),m) for g in groups)
    n=min(128,total);rng=random.Random(20261210)
    if total<=128:
        return list(itertools.product(*(itertools.combinations(range(len(g)),m) for g in groups)))
    out=set()
    while len(out)<n:out.add(tuple(tuple(sorted(rng.sample(range(len(g)),m))) for g in groups))
    return sorted(out)

def stats(out):
    return {k:dict(mean=mean(v[k] for v in out),min=min(v[k] for v in out),max=max(v[k] for v in out),
                   positive=sum(v[k]>1e-12 for v in out),negative=sum(v[k]<-1e-12 for v in out)) for k in out[0]}

def panel(fixed,regions,hosts):
    support={(r,h):sorted(k for k in fixed if k[0]==r and k[3]==h) for r in regions for h in hosts}
    m=min(map(len,support.values()))
    report={"regions":len(regions),"host_labels":hosts,"complete_logs_by_region_host":{r:{h:len(support[r,h]) for h in hosts} for r in regions},"matched_logs_per_region_host":m}
    if m<2:return dict(report,status="STOP_COMPLETE_LOG_SUPPORT")
    groups=list(support.values());H=len(hosts)
    draws=choices(groups,m);out=[];regional={r:[] for r in regions}
    for draw in draws:
        per={r:[co.defaultdict(lambda:[0]*H),co.defaultdict(lambda:[0]*H)] for r in regions}
        pooled=[co.defaultdict(lambda:[0]*H),co.defaultdict(lambda:[0]*H)]
        for (r,h),g,ix in zip(support,groups,draw):
            j=hosts.index(h)
            for i in ix:
                for y,ss in fixed[g[i]].items():
                    t=int(int(y)>=2013)
                    for s in ss:
                        per[r][t][s][j]+=1;pooled[t][s][j]+=1
        q=partition(*pooled,H)
        if q is None:return dict(report,status="STOP_SHARED_ROSTER",planned_draws=len(draws))
        out.append(q)
        for r in regions:
            q=partition(*per[r],H)
            if q is not None:regional[r].append(q)
    return dict(report,status="DESCRIPTIVE_COMPLETE",draws=len(draws),
                matched_total_logs=m*H*len(regions),log_years_per_phase=m*H*len(regions)*3,
                summary=stats(out),regional={r:{"estimable_draws":len(v),"summary":stats(v) if v else None} for r,v in regional.items()})

def common_hosts(allh):
    # Only exact documented genus/binomial, no inferred abbreviations.
    match={k:[] for k in ("fagus","picea")}
    for h in allh:
        x=" ".join(re.findall(r"[a-z]+",h.casefold()))
        if x in {"fagus","fagus sylvatica","fagus sp"}:match["fagus"].append(h)
        if x in {"picea","picea abies","picea sp"}:match["picea"].append(h)
    return sorted(v[0] for v in match.values()) if all(len(v)==1 for v in match.values()) else None

def tests():
    assert breadth([2,0])==1 and breadth([1,1])==2
    # Exhaust every phase allocation of 2 out of 5 fixed host records.
    pool=[0,0,0,1,1]
    vals=[]
    for ii in itertools.combinations(range(5),2):
        a=[sum(pool[i]==h for i in ii) for h in [0,1]]
        b=[pool.count(h)-a[h] for h in [0,1]]
        vals.append((breadth(a),breadth(b)))
    assert abs(mean(v[0] for v in vals)-breadth([3,2]))<1e-12
    assert abs(mean(v[1] for v in vals)-breadth([3,2]))<1e-12
    q=partition({"shared":[1,1],"early":[2,0]},{"shared":[2,0],"late":[1,1]},2)
    assert q["within_shared"]==-1 and q["turnover"]==1 and q["delta"]==0
    assert common_hosts(["Fagus sylvatica","Picea abies","Abies alba"])==["Fagus sylvatica","Picea abies"]
    assert common_hosts(["Fagus","Fagus sylvatica","Picea abies"]) is None
    d={(r,"p",str(i),h):{y:{"s","a"+str(i)} for y in YEARS} for r in "ABC" for h in ["Fagus","Picea"] for i in range(3)}
    q=panel(d,list("ABC"),["Fagus","Picea"]);assert q["draws"]==1 and q["summary"]["delta"]["mean"]==0
    d.pop(("A","p","0","Fagus"));d.pop(("A","p","1","Fagus"))
    assert panel(d,list("ABC"),["Fagus","Picea"])["status"]=="STOP_COMPLETE_LOG_SUPPORT"
    print("PASS 6 checks: exact breadth, exchangeable phase expectation, decomposition, exact host mapping, matched no-change, support gate")

def main():
    tests()
    if "--test" in sys.argv:return
    r={"analysis":"separate retrospective cross-experiment host breadth","old_scores_recomputed":False,"raw_rows_exported":False,"fresh_confirmation":False}
    try:
        fixed,regions,allh,qa=source(get_original())
        r["source"]=qa
        p=common_hosts(allh)
        r["shared_hosts"]=panel(fixed,regions,p) if p else {"status":"STOP_EXACT_COMMON_HOST_MAPPING"}
        r["all_13_context"]=panel(fixed,regions,allh)
        r["status"]="COMPLETED_FIXED_PANELS"
    except Exception as e:r.update(status="SOURCE_OR_SCHEMA_STOP",reason=type(e).__name__+": "+str(e)[:400])
    pathlib.Path("belongdead_cross_experiment_breadth_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
