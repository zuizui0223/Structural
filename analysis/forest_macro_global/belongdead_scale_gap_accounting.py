#!/usr/bin/env python3
"""Exact, source-reconstructed accounting of a fixed consumed scale contrast."""
import collections as co
import itertools,json,math,pathlib,sys
from statistics import mean
from belongdead_cross_experiment_breadth import source,choices,stats,get_original
from belongdead_bufi_breadth_sensitivity import HOSTS,ROSTER,EXPECTED
ROOT=pathlib.Path(__file__).resolve().parent
ANCHOR=ROOT/"results/belongdead_bufi_breadth_receipt_20261210.json"
ZERO=(0,0)
EPS=1e-12

def D(c):
    n=sum(c)
    if n<2:raise ValueError("undefined two-record breadth")
    return 2*c[0]*c[1]/(n*(n-1))

def close(a,b):
    if abs(a-b)>EPS:raise ArithmeticError(f"identity failed: {a} != {b}")

def pairs(cs,M):
    """All ordered pairs of distinct records; no double count or imputation."""
    n=sum(map(sum,cs));den=n*(n-1)
    L=mean(D(cs[i]) for i in M)
    p=D(tuple(map(sum,zip(*cs))))
    terms=[0.,0.,0.];mass=[0.,0.,0.];different=[0.,0.,0.]
    for i,c in enumerate(cs):
        nr=sum(c)
        if nr>=2:
            j=0 if i in M else 1
            w=nr*(nr-1)/den
            mass[j]+=w;different[j]+=w*D(c)
    for i,j in itertools.combinations(range(len(cs)),2):
        a,b=cs[i],cs[j]
        mass[2]+=2*sum(a)*sum(b)/den
        different[2]+=2*(a[0]*b[1]+a[1]*b[0])/den
    for k in range(3):terms[k]=different[k]-mass[k]*L
    close(sum(mass),1.);close(sum(different),p);close(sum(terms),p-L)
    return dict(p=p,L=L,terms=terms,mass=mass,different=different)

def cross_change(a,b):
    w0,w1=a["mass"][2],b["mass"][2]
    if w0>0 and w1>0:
        g0=a["different"][2]/w0-a["L"]
        g1=b["different"][2]/w1-b["L"]
        z=(0.5*(w0+w1)*(g1-g0),0.5*(g0+g1)*(w1-w0),0.)
    else:z=(0.,0.,b["terms"][2]-a["terms"][2])
    close(sum(z),b["terms"][2]-a["terms"][2])
    return z

def accounting(per,regions):
    """per[r][t][s] is exact two-host positive-record count vector."""
    nreg=len(regions)
    keys=set().union(*(set(v) for r in regions for v in per[r]))
    def local(s,t):return [per[r][t].get(s,ZERO) for r in regions]
    C=[];M={};wp={};wr=[[] for _ in regions]
    for s in sorted(keys):
        a,b=local(s,0),local(s,1)
        if min(sum(map(sum,a)),sum(map(sum,b)))<2:continue
        C.append(s)
        wp[s]=D(tuple(map(sum,zip(*b))))-D(tuple(map(sum,zip(*a))))
        M[s]=[i for i in range(nreg) if min(sum(a[i]),sum(b[i]))>=2]
        for i in M[s]:wr[i].append(D(b[i])-D(a[i]))
    S=[s for s in C if M[s]]
    if not S or not all(wr):raise ValueError("fixed draw lacks local common roster")
    P=mean(wp.values());R=mean(mean(v) for v in wr);WS=mean(wp[s] for s in S)
    LL=[];delta_terms=[];delta_cross=[];phases=[[],[]]
    for s in S:
        a,b=(pairs(local(s,t),M[s]) for t in (0,1))
        close(b["p"]-a["p"],wp[s])
        LL.append(b["L"]-a["L"])
        delta_terms.append([v-u for u,v in zip(a["terms"],b["terms"])])
        delta_cross.append(cross_change(a,b))
        phases[0].append(a);phases[1].append(b)
    WL=mean(LL);u,v,x=map(mean,zip(*delta_terms));c_rate,c_mass,c_entry=map(mean,zip(*delta_cross))
    roster=P-WS;weights=WL-R
    close(WS-WL,u+v+x);close(x,c_rate+c_mass+c_entry)
    close(P-R,roster+weights+u+v+x)
    z=dict(pooled=P,regional_equal=R,pooled_locally_supported=WS,local_species_equal=WL,
           pooled_minus_regional=P-R,pooled_only_eligibility=roster,local_species_vs_region_weights=weights,
           within_matched_region_pair=u,within_other_region_pair=v,between_region_pair=x,
           cross_contrast_change=c_rate,cross_pair_mass_change=c_mass,cross_support_entry_exit=c_entry,
           shared_pooled=len(C),shared_locally_supported=len(S),shared_pooled_only=len(C)-len(S),
           shared_pooled_only_fraction=(len(C)-len(S))/len(C),
           shared_local_incidence=sum(map(len,wr)),
           identity_residual=abs(P-R-(roster+weights+u+v+x)))
    for r,values in zip(regions,wr):
        z["regional_"+r]=mean(values);z["shared_"+r]=len(values)
    for t,ps in enumerate(phases):
        for k,lab in enumerate(("within_matched","within_other","between")):
            z[f"phase{t}_{lab}_mass"]=mean(q["mass"][k] for q in ps)
            z[f"phase{t}_{lab}_different_joint"]=mean(q["different"][k] for q in ps)
            poss=[q for q in ps if q["mass"][k]>0]
            z[f"phase{t}_{lab}_support_fraction"]=len(poss)/len(ps)
            # Conditional on positive pair support. No missing treated as zero.
            z[f"phase{t}_{lab}_different_conditional"]=mean(q["different"][k]/q["mass"][k] for q in poss) if poss else None
        z[f"phase{t}_local_reference"]=mean(q["L"] for q in ps)
    return z

def reconstruct(fixed,regions):
    support={(r,h):sorted(k for k in fixed if k[0]==r and k[3]==h) for r in regions for h in HOSTS}
    if {r:{h:len(support[r,h]) for h in HOSTS} for r in regions}!=EXPECTED:raise ValueError("fixed support changed")
    groups=list(support.values());m=min(map(len,groups))
    draws=choices(groups,m)
    if m!=2 or len(draws)!=128:raise ValueError("fixed subset design changed")
    out=[]
    for draw in draws:
        per={r:[co.defaultdict(lambda:[0,0]),co.defaultdict(lambda:[0,0])] for r in regions}
        for (r,h),g,ix in zip(support,groups,draw):
            j=HOSTS.index(h)
            for i in ix:
                for y,ss in fixed[g[i]].items():
                    t=int(int(y)>=2013)
                    for s in ss:per[r][t][s][j]+=1
        out.append(accounting(per,regions))
    return out

def aggregate(out):
    ans={}
    for k in out[0]:
        v=[q[k] for q in out if q[k] is not None]
        ans[k]=dict(mean=mean(v),min=min(v),max=max(v),positive=sum(x>EPS for x in v),
                    negative=sum(x< -EPS for x in v),estimable_draws=len(v)) if v else dict(mean=None,estimable_draws=0)
    return ans

def check_anchor(out,ref,regions):
    s=aggregate(out)
    keys=[("pooled",ref["summary"]["within_shared"]),("shared_pooled",ref["summary"]["shared"])]
    for r in regions:keys.extend([("regional_"+r,ref["regional"][r]["summary"]["within_shared"]),("shared_"+r,ref["regional"][r]["summary"]["shared"])])
    if len(out)!=ref["draws"]:raise ValueError("anchor draw count")
    for key,old in keys:
        for field in ("mean","min","max","positive","negative"):close(s[key][field],old[field])
    return len(keys)*5+1

def tests():
    # Enumerate ordered distinct positive records, preserving region and host.
    cs=[(2,1),(0,2),(1,0)];rec=[(r,h) for r,c in enumerate(cs) for h,n in enumerate(c) for _ in range(n)]
    q=pairs(cs,[0,1]);den=len(rec)*(len(rec)-1)
    for k in range(3):
        pp=[(a,b) for i,a in enumerate(rec) for j,b in enumerate(rec) if i!=j and (2 if a[0]!=b[0] else (0 if a[0] in [0,1] else 1))==k]
        close(q["mass"][k],len(pp)/den);close(q["different"][k],sum(a[1]!=b[1] for a,b in pp)/den)
    # Local increase but pooled decrease in a single unchanged taxon.
    p={"A":[{"s":[10,0]},{"s":[18,2]}],"B":[{"s":[0,10]},{"s":[2,2]}]}
    z=accounting(p,["A","B"]);assert z["regional_A"]>0 and z["regional_B"]>0 and z["pooled"]<0
    close(z["pooled_only_eligibility"],0);close(z["local_species_vs_region_weights"],0)
    # Pooled-only shared taxon: one record per region per phase; no local pair.
    for r in p:p[r][0]["u"]=[1,0];p[r][1]["u"]=[0,1] if r=="A" else [1,0]
    z=accounting(p,["A","B"]);assert z["shared_pooled_only"]==1 and z["shared_locally_supported"]==1
    close(z["identity_residual"],0)
    # Cross-pair support entry from one region to two, same local matched region.
    a=pairs([(2,0),(0,0)],[0]);b=pairs([(2,0),(0,2)],[0])
    c=cross_change(a,b);close(c[0],0);close(c[1],0);assert c[2]>0
    # Stationarity control and region relabel invariance.
    q=accounting({r:[p[r][0],p[r][0]] for r in p},["A","B"])
    for k in ("pooled","regional_equal","pooled_minus_regional","between_region_pair"):close(q[k],0)
    zr=accounting(p,["B","A"])
    for k in ("pooled","regional_equal","pooled_minus_regional","between_region_pair"):close(zr[k],z[k])
    print("PASS exact ordered-pair enumeration, reversal, pooled-only roster, support entry, stationarity, region invariance")

def main():
    tests()
    if "--test" in sys.argv:return
    result={"analysis":"fixed retrospective exact scale accounting","new_hypothesis_test":False,"fresh_confirmation":False,"old_endpoint_readjudicated":False,"raw_rows_exported":False}
    try:
        ref=json.loads(ANCHOR.read_text())["panel"]
        fixed,regions,allh,qa=source(get_original())
        if allh!=ROSTER or sorted(regions)!=sorted(EXPECTED):raise ValueError("source roster changed")
        out=reconstruct(fixed,regions)
        result.update(status="EXACT_ACCOUNTING_COMPLETE",source=qa,draws=len(out),
                      anchor_checks=check_anchor(out,ref,regions),summary=aggregate(out))
    except Exception as e:result.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:400])
    pathlib.Path("belongdead_scale_gap_accounting_receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True))
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
