#!/usr/bin/env python3
"""Exact recorded-activity accounting on a verified, common observation surface.

This module is deliberately independent of any empirical source I/O. An absent
marked count is zero *recorded* sightings only on verified surveyed cells.
The complete original sources and author metadata are required before use.
"""
import json, math
from collections import defaultdict
from statistics import mean
from fractions import Fraction as F

PHASES=("pre","post")
def rational(x):
    if isinstance(x,F):return x
    if isinstance(x,bool):raise ValueError("boolean count/effort")
    if not math.isfinite(float(x)):raise ValueError("nonfinite")
    return F(str(x))
def count(x):
    n=rational(x)
    if n<0 or n.denominator!=1:raise ValueError("nonnegative integral sightings required")
    return n
def decompose(hours,all_counts,marked_counts,focal="HETO"):
    """hours[(phase,plant)], all_counts same keys, marked[(phase,plant,bird)].
    Inputs must have author-verified source coverage, fixed replicate and taxon
    scope; missing marked rows are allowed only under verified complete positive
    record semantics. No missing effort or all-bird count is accepted for an
    admitted cell.
    """
    if set(hours)!=set(all_counts):raise ValueError("all-count/effort key mismatch")
    if any(t not in PHASES for t,p in hours):raise ValueError("invalid phase")
    for k,v in hours.items():
        if rational(v)<0:raise ValueError("negative effort")
        if rational(v)==0 and count(all_counts[k])>0:raise ValueError("positive count at zero effort")
        count(all_counts[k])
    plants=sorted({p for t,p in hours if (PHASES[0],p) in hours and (PHASES[1],p) in hours and all(rational(hours[t,p])>0 for t in PHASES)})
    if focal not in plants or len(plants)<2:raise ValueError("common focal and alternative effort required")
    common=set(plants)
    w=F(1,len(plants))
    for (t,p,i),v in marked_counts.items():
        if t not in PHASES or (t,p) not in hours or not i:raise ValueError("invalid marked cell")
        if rational(hours[t,p])==0 and count(v)>0:raise ValueError("marked count at zero effort")
        count(v)
    all_r=defaultdict(F)
    bird_r=defaultdict(F)
    unresolved=defaultdict(F)
    for t in PHASES:
        for p in plants:
            total=count(all_counts[t,p]); marked=F(0)
            cat="focal" if p==focal else "alternative"
            factor=w/rational(hours[t,p])
            all_r[t,cat]+=factor*total
            for (tt,pp,i),v in marked_counts.items():
                if (tt,pp)!=(t,p):continue
                n=count(v);marked+=n;bird_r[t,i,cat]+=factor*n
            if marked>total:raise ValueError("marked sightings exceed all sightings")
            unresolved[t,cat]+=factor*(total-marked)
    ids={i for (t,p,i),v in marked_counts.items() if p in common and count(v)>0}
    roster={t:{i for i in ids if bird_r[t,i,"focal"]+bird_r[t,i,"alternative"]>0} for t in PHASES}
    shared=roster["pre"]&roster["post"];enter=roster["post"]-roster["pre"];leave=roster["pre"]-roster["post"]
    out={}
    for cat in ("focal","alternative"):
        alloc=activity=F(0)
        for i in shared:
            a=bird_r["pre",i,cat];b=bird_r["post",i,cat]
            R0=sum(bird_r["pre",i,c] for c in ("focal","alternative"))
            R1=sum(bird_r["post",i,c] for c in ("focal","alternative"))
            p0=a/R0;p1=b/R1
            alloc+=(R0+R1)/2*(p1-p0)
            activity+=(p0+p1)/2*(R1-R0)
            assert (R0+R1)/2*(p1-p0)+(p0+p1)/2*(R1-R0)==b-a
        plus=sum((bird_r["post",i,cat] for i in enter),F(0))
        minus=-sum((bird_r["pre",i,cat] for i in leave),F(0))
        residual=unresolved["post",cat]-unresolved["pre",cat]
        delta=all_r["post",cat]-all_r["pre",cat]
        assert delta==alloc+activity+plus+minus+residual
        out[cat]={"pre":all_r["pre",cat],"post":all_r["post",cat],"delta":delta,
                  "common_relative_allocation":alloc,"common_total_activity":activity,
                  "post_only_recorded":plus,"pre_only_recorded":minus,
                  "unresolved_change":residual,"unresolved_pre":unresolved["pre",cat],
                  "unresolved_post":unresolved["post",cat]}
    assert out["focal"]["common_relative_allocation"]+out["alternative"]["common_relative_allocation"]==0
    return {"common_plants":len(plants),"pre_marked":len(roster["pre"]),"post_marked":len(roster["post"]),
            "both_marked":len(shared),"pre_only_marked":len(leave),"post_only_marked":len(enter),"resources":out}
def test():
    h={(t,p):10 for t in PHASES for p in ("HETO","P")}
    a={("pre","HETO"):10,("pre","P"):4,("post","HETO"):2,("post","P"):12}
    # Same total rate; single bird reallocates vs fully replaced observed roster.
    m1={(t,p,"bird_A"):v for (t,p),v in a.items()}
    m2={(t,p,"bird_A" if t=="pre" else "bird_B"):v for (t,p),v in a.items()}
    u=decompose(h,a,m1);v=decompose(h,a,m2)
    assert u["resources"]["alternative"]["delta"]==v["resources"]["alternative"]["delta"]==F(2,5)
    assert u["resources"]["alternative"]["common_relative_allocation"]==F(2,5)
    assert v["resources"]["alternative"]["common_relative_allocation"]==0
    assert v["resources"]["alternative"]["post_only_recorded"]+v["resources"]["alternative"]["pre_only_recorded"]==F(2,5)
    # Same aggregate again but no resolvable marked identity.
    z=decompose(h,a,{})
    assert z["resources"]["alternative"]["unresolved_change"]==F(2,5)
    # Exposure difference: same rate with doubled hours and visits.
    h2=dict(h);h2["post","P"]=20
    a2=dict(a);a2["post","P"]=8;a2["post","HETO"]=10
    z2=decompose(h2,a2,{(t,p,"A"):n for (t,p),n in a2.items()})
    assert z2["resources"]["alternative"]["delta"]==0
    # Different allocation and activity both nonzero; exact midpoint equality.
    a3=dict(a);a3["post","P"]=18
    z3=decompose(h,a3,{(t,p,"A"):n for (t,p),n in a3.items()})
    assert z3["resources"]["alternative"]["common_relative_allocation"]>0
    assert z3["resources"]["alternative"]["common_total_activity"]>0
    # Non-overlapping plant opportunity excluded, not imputed.
    hh=dict(h);aa=dict(a);hh["pre","Q"]=8;aa["pre","Q"]=6
    assert decompose(hh,aa,m1)["common_plants"]==2
    # Refuse excess counts, unverified survey cells, missing focal support, and invalid counts.
    bad=[
        (h,a,{("pre","P","X"):5}),
        (h,a,{("post","Q","X"):1}),
        ({k:x for k,x in h.items() if k!=("post","HETO")},{k:x for k,x in a.items() if k!=("post","HETO")},{}),
        (h,{**a,("pre","P"):1.5},{})
    ]
    for args in bad:
        try:decompose(*args)
        except ValueError:pass
        else:raise AssertionError("invalid input admitted")
    r={"status":"SYNTHETIC_TESTS_PASS","empirical_rows":0,"model_fits":0,"checks":10,
       "identical_aggregate_delta_alternative":float(u["resources"]["alternative"]["delta"]),
       "within_mark_allocation_case":float(u["resources"]["alternative"]["common_relative_allocation"]),
       "roster_case_allocation":float(v["resources"]["alternative"]["common_relative_allocation"]),
       "roster_case_turnover":float(v["resources"]["alternative"]["post_only_recorded"]+v["resources"]["alternative"]["pre_only_recorded"]),
       "unresolved_case":float(z["resources"]["alternative"]["unresolved_change"])}
    print("FINAL "+json.dumps(r,sort_keys=True))
if __name__=="__main__":test()
