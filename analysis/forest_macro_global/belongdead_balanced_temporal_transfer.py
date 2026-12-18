#!/usr/bin/env python3
"""Post-outcome balanced physical-log and reference-cell temporal diagnostic."""
import collections,csv,hashlib,io,json,pathlib,sys
import numpy as np
from statistics import mean
from belongdead_observed_composition_transfer import get_original,parse,distributions,subsamples,score_arm,smooth,aggregate
YEARS=tuple(str(x) for x in range(2010,2018))

def balanced(raw,report):
    parse(raw,report)  # identity QA only, not original predictive scores
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    logs=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    flags=collections.defaultdict(set);counts=collections.Counter()
    for r in rd:
        reg,p,t,h,method,y,s,flag=[r[k].strip() for k in ["Exploratory","PlotID","TreeID","TreeSpecies","Traptype","CollectionYear","SpeciesID","Saproxylic"]]
        n=int(float(r["NumberAdults"]))
        if flag not in {"yes","no"} or method!="TEK" or y not in YEARS or n<=0 or not s:raise ValueError("scope receipt drift")
        flags[s].add(flag);counts[flag]+=n
        if flag=="yes":logs[(reg,p,t,h,method)][y][s]+=n
    assert counts=={"yes":87517,"no":46903} and all(len(v)==1 for v in flags.values()) and sum(v=={"yes"} for v in flags.values())==498
    fixed={k:v for k,v in logs.items() if set(v)==set(YEARS)}
    cells=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for (r,p,t,h,m),ys in fixed.items():
        for y,c in ys.items():cells[(r,m,p,h)][y].update(c)
    assert all(set(v)==set(YEARS) for v in cells.values())
    report["balanced_support"]={"positive_saproxylic_physical_logs_any_year":len(logs),"positive_saproxylic_physical_logs_all_eight_years":len(fixed),
        "complete_plot_host_cells":len(cells),"physical_plots":len({(r,p) for r,m,p,h in cells}),"regions":len({r for r,m,p,h in cells}),
        "recorded_adults_all_eight_year_logs":sum(sum(c.values()) for v in fixed.values() for c in v.values()),
        "complete_logs_by_region":dict(collections.Counter(k[0] for k in fixed))}
    return cells

def slope(v):
    t=np.arange(len(YEARS),dtype=float);t-=t.mean()
    return float(t@np.array(v)/(t@t))

def evaluate(cells,abundance):
    strata=collections.defaultdict(dict)
    for (r,m,p,h),v in cells.items():strata[(r,m)][p,h]=v
    rows=[];support=collections.Counter()
    for (r,m),g in sorted(strata.items()):
        for p,h in sorted(g):
            target=(p,h);keys=sorted(set(g)-{target})
            a=[k for k in keys if k[1]==h and k[0]!=p]
            b=[k for k in keys if k[0]==p and k[1]!=h]
            n=min(len(a),len(b))
            if n<2:support["excluded_complete_targets_lt2_references"]+=1;continue
            assert not (set(a)&set(b)) and target not in keys
            # Entire target plot-host combination excluded in all 8 years.
            # The common reference roster uses the other complete cells over
            # all years; retrospective comparison only, not a time forecast.
            roster=sorted(set().union(*(set(g[k][y]) for k in keys for y in YEARS)))
            ix={k:i for i,k in enumerate(keys)}
            seed=int.from_bytes(hashlib.sha256(repr((r,m,p,h)).encode()).digest()[:8],"big")
            sa=subsamples(len(a),n,seed);sb=subsamples(len(b),n,seed^12345)
            support["complete_eligible_targets"]+=1;support["fixed_reference_cells_per_arm_sum"]+=n
            for y in YEARS:
                x=distributions([g[k][y] for k in keys],roster,abundance)
                yy=distributions([g[target][y]],roster,abundance)[0]
                xa=x[[ix[k] for k in a]];xb=x[[ix[k] for k in b]]
                ha=score_arm(xa,sa,yy);rb=score_arm(xb,sb,yy)
                glob=smooth(x.mean(axis=0));mix=smooth(.5*(xa.mean(axis=0)+xb.mean(axis=0)))
                rows.append({"region":r,"year":y,"plot":p,"method":m,"host":h,
                    "host_logloss":ha["logloss"],"recipient_logloss":rb["logloss"],
                    "global_logloss":float(-np.log(glob)@yy),"combined_logloss":float(-np.log(mix)@yy),
                    "host_h2":ha["hellinger2"],"recipient_h2":rb["hellinger2"],"unseen_target_fraction":float(yy[-1])})
    if not rows:return {"status":"NO_COMPLETE_ELIGIBLE_TARGETS","support":dict(support)}
    assert len(rows)==support["complete_eligible_targets"]*8
    byplot=collections.defaultdict(lambda:collections.defaultdict(list))
    for v in rows:byplot[v["region"],v["plot"]][v["year"]].append(v["host_logloss"]-v["recipient_logloss"])
    assert all(set(v)==set(YEARS) and len(set(map(len,v.values())))==1 for v in byplot.values())
    curves={k:[mean(v[y]) for y in YEARS] for k,v in byplot.items()}
    regs=collections.defaultdict(list)
    for (r,p),v in curves.items():regs[r].append(v)
    reg_curves={r:np.array(v).mean(axis=0).tolist() for r,v in regs.items()}
    curve=np.array(list(reg_curves.values())).mean(axis=0).tolist()
    slopes=[slope(v) for v in curves.values()]
    support_ok=len(regs)==3 and len(curves)>=20 and min(map(len,regs.values()))>=2
    return {"status":"DESCRIPTIVE_BALANCED_TIME_COMPLETE" if support_ok else "LIMITED_COMPLETE_CASE_SUPPORT",
        "support":dict(support),"plots_by_region":{r:len(v) for r,v in regs.items()},
        "annual_region_equal_delta":dict(zip(YEARS,curve)),
        "annual_delta_by_region":{r:dict(zip(YEARS,v)) for r,v in reg_curves.items()},
        "linear_slope_per_calendar_year":slope(curve),
        "slope_by_region":{r:slope(v) for r,v in reg_curves.items()},
        "plot_slopes_positive_negative_tied":[sum(v>1e-12 for v in slopes),sum(v< -1e-12 for v in slopes),sum(abs(v)<=1e-12 for v in slopes)],
        "first_to_last_delta_change":curve[-1]-curve[0],
        "overall_diagnostic":aggregate(rows)}

def test():
    # Host label dominates first year, recipient plot label dominates last.
    c={("R","TEK",p,h):{y:collections.Counter({p:i+1,h:8-i}) for i,y in enumerate(YEARS)}
       for p in ["p1","p2","p3"] for h in ["h1","h2","h3"]}
    a=evaluate(c,True);b=evaluate(c,False)
    assert a["support"]["complete_eligible_targets"]==9 and a["linear_slope_per_calendar_year"]>0
    assert a["annual_region_equal_delta"]["2010"]<0<a["annual_region_equal_delta"]["2017"]
    assert abs(b["linear_slope_per_calendar_year"])<1e-12
    assert a["overall_diagnostic"]["target_cells"]==72
    print("PASS fixed whole target and reference sets; known-truth reversal and no-trend control")

if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:
        r={"status":"SOURCE_INTAKE","analysis_type":"post_outcome_balanced_physical_log_time_diagnostic","original_scores_readjudicated":False,"raw_rows_exported":False}
        try:
            c=balanced(get_original(),r)
            r["adult_weighted"]=evaluate(c,True)
            r["taxon_equal_secondary"]=evaluate(c,False)
            r["status"]=r["adult_weighted"]["status"]
        except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:500]
        pathlib.Path("belongdead_balanced_temporal_receipt.json").write_text(json.dumps(r,indent=2))
        print(json.dumps(r,sort_keys=True))
