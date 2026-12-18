#!/usr/bin/env python3
"""Frozen synthetic tracking/overlap experiment. No empirical source I/O."""
import collections as co,itertools,json,math,pathlib,statistics as st,sys
import numpy as np
N=48;P=.30;K=4;REPS=8;BURN=2000;T=10000;SEED=20261211
RHOS=(0.,.25,.50,.75,.90,.98);DELAYS=(0,1,3,8);COSTS=(0.,.25,.75)
def graphs():
    i=np.arange(N)
    mod=(i//K*K)[:,None]+((i%K)[:,None]+np.arange(K))%K
    disp=(i[:,None]+np.array([0,1,8,19]))%N
    return {"modular":mod,"dispersed":disp}
def u(p,k):return 1-(1-p)**k
def expected(p,k,rho,d,c):
    o=u(p,k)-p
    return dict(oracle=u(p,k),gross=p+rho**d*o,switch=(1-rho)*o,net=p+o*(rho**d-c*(1-rho)),advantage=o*(rho**d-c*(1-rho)))
def overlaps(g):
    n,k=g.shape
    assert all(len(set(x))==k for x in g)
    assert np.array_equal(np.bincount(g.ravel(),minlength=n),np.full(n,k))
    sets=[set(x) for x in g]
    hist=co.Counter(len(a&b) for a,b in itertools.combinations(sets,2))
    assert sum(l*x for l,x in hist.items())==n*k*(k-1)//2
    return dict(sorted(hist.items()))
def oracle_variance(p,g):
    n,k=g.shape;U=u(p,k);h=overlaps(g)
    return (n*U*(1-U)+2*sum(x*((1-p)**(2*k-l)-(1-p)**(2*k)) for l,x in h.items()))/n**2
def moment(x):
    return {"mean":float(np.mean(x)),"se":float(np.std(x,ddof=1)/math.sqrt(len(x))) if len(x)>1 else 0.}
def root(d,c):
    if d==0:return 0. if c<=1 else 1-1/c
    if c==0:return 0.
    a,b=0.,1.
    for _ in range(70):
        m=(a+b)/2
        if m**d-c*(1-m)>0:b=m
        else:a=m
    return (a+b)/2
def state_history(rho,seed):
    rng=np.random.default_rng(seed);size=BURN+max(DELAYS)+T
    state=np.empty((size,REPS,N),dtype=bool)
    state[0]=rng.random((REPS,N))<P
    for t in range(1,size):
        state[t]=np.where(rng.random((REPS,N))<rho,state[t-1],rng.random((REPS,N))<P)
    return state
def decision_history(state,g):
    size,reps,n=state.shape
    choices=np.empty((size,reps,n),dtype=np.uint8)
    switched=np.zeros_like(choices,dtype=bool)
    old=np.broadcast_to(np.arange(n),(reps,n)).copy()
    rep=np.arange(reps)[:,None];consumer=np.arange(n)[None,:]
    for t,X in enumerate(state):
        obs=X[:,g]
        move=(~X[rep,old]) & obs.any(axis=-1)
        first=g[consumer,obs.argmax(axis=-1)]
        new=np.where(move,first,old)
        # At information time this rule achieves oracle, even when all resources low.
        assert np.array_equal(X[rep,new],obs.any(axis=-1))
        choices[t]=new;switched[t]=new!=old
        old=new
    return choices,switched
def simulate():
    gs=graphs();hist={n:overlaps(g) for n,g in gs.items()}
    assert hist["dispersed"].get(2,0)==hist["dispersed"].get(3,0)==hist["dispersed"].get(4,0)==0
    vs={n:oracle_variance(P,g) for n,g in gs.items()}
    cells=[];fixed_rows=[];paired=[]
    start=BURN+max(DELAYS);end=start+T
    for qi,rho in enumerate(RHOS):
        X=state_history(rho,SEED+qi)
        real=X[start:end]
        fixed=real.mean(axis=-1)
        fixed_rows.append({"rho":rho,"mean":moment(fixed.mean(0)),"variance":moment(fixed.var(0)),"shortfall":moment((fixed<.15).mean(0))})
        local={}
        for name,g in gs.items():
            choices,sw=decision_history(X,g)
            for d in DELAYS:
                sl=slice(start-d,end-d)
                gross=np.take_along_axis(real,choices[sl],axis=2).mean(-1)
                switches=sw[sl].mean(-1)
                for c in COSTS:
                    pred=expected(P,K,rho,d,c);net=gross-c*switches
                    metrics={"gross":gross.mean(0),"switch":switches.mean(0),"net":net.mean(0),"variance":net.var(0),"shortfall":(net<.15).mean(0),"advantage":(net-fixed).mean(0)}
                    rec=dict(topology=name,rho=rho,delay=d,cost=c,prediction=pred,
                             summary={k:moment(v) for k,v in metrics.items()},
                             trajectories=[{k:float(v[i]) for k,v in metrics.items()} for i in range(REPS)])
                    cells.append(rec);local[name,d,c]=metrics
                    print("CELL "+json.dumps(rec,separators=(",",":"),sort_keys=True),flush=True)
        for d,c in itertools.product(DELAYS,COSTS):
            a=local["modular",d,c];b=local["dispersed",d,c]
            paired.append(dict(rho=rho,delay=d,cost=c,**{k:moment(a[k]-b[k]) for k in ("net","variance","shortfall","advantage")}))
    oracle=[x for x in cells if x["delay"]==0 and x["cost"]==0.]
    pred_err={k:max(abs(x["summary"][k]["mean"]-x["prediction"][k]) for x in cells) for k in ("gross","switch","net","advantage")}
    pred_max_z={k:max(abs(x["summary"][k]["mean"]-x["prediction"][k])/max(x["summary"][k]["se"],1e-12) for x in cells) for k in ("gross","switch","net","advantage")}
    # Report paired differences at every parameter, not significance tests.
    signs={k:{"positive":sum(x[k]["mean"]>1e-12 for x in paired),"negative":sum(x[k]["mean"]<-1e-12 for x in paired),"zero":sum(abs(x[k]["mean"])<=1e-12 for x in paired)} for k in ("net","variance","shortfall")}
    effects=[expected(P,K,r,d,c)["advantage"] for r,d,c in itertools.product(RHOS,DELAYS,COSTS)]
    result=dict(status="SYNTHETIC_COMPLETE",parameters=dict(n=N,p=P,k=K,reps=REPS,burn=BURN,steps=T,seed=SEED,rhos=RHOS,delays=DELAYS,costs=COSTS),
        overlap_histograms=hist,oracle_variance=vs,oracle_variance_ratio=vs["modular"]/vs["dispersed"],
        fixed_variance=P*(1-P)/N,fixed_rows=fixed_rows,paired_differences=paired,paired_signs=signs,
        analytic_advantage_signs=dict(positive=sum(x>1e-12 for x in effects),negative=sum(x<-1e-12 for x in effects),zero=sum(abs(x)<=1e-12 for x in effects)),
        max_absolute_mean_error=pred_err,max_absolute_mean_error_in_mc_se=pred_max_z,
        max_oracle_variance_error=max(abs(x["summary"]["variance"]["mean"]-vs[x["topology"]]) for x in oracle),
        thresholds=[dict(delay=d,cost=c,rho=root(d,c)) for d in DELAYS for c in COSTS],
        degree_grid=[dict(k=k,rho=r,delay=d,cost=c,**expected(P,k,r,d,c)) for k,r,d,c in itertools.product((1,2,4,8),RHOS,DELAYS,COSTS)],
        cell_count=len(cells),empirical_rows=0,model_fits=0)
    return result,cells
def tests():
    for r,d,c in itertools.product(RHOS,DELAYS,COSTS):
        z=expected(P,1,r,d,c);assert abs(z["advantage"])<1e-12
    assert abs(expected(P,4,0,0,.25)["advantage"]-.75*(u(P,4)-P))<1e-12
    assert abs(expected(P,4,.5,3,.25)["advantage"])<1e-12
    for g in (np.array([[0,1],[1,0],[2,3],[3,2]]),np.array([[0,1],[1,2],[2,3],[3,0]])):
        vals=[];weights=[]
        for s in itertools.product((0,1),repeat=4):
            x=np.array(s,dtype=bool);v=x[g].any(axis=-1).mean()
            vals.append(v);weights.append(P**sum(s)*(1-P)**(4-sum(s)))
        assert abs(sum(w*v for w,v in zip(weights,vals))-u(P,2))<1e-12
        assert abs(sum(w*(v-u(P,2))**2 for w,v in zip(weights,vals))-oracle_variance(P,g))<1e-12
    for n,g in graphs().items():overlaps(g)
    print("PASS exact degree, overlap, enumerated oracle variance, and payoff identities",flush=True)
def main():
    tests()
    if "--test" in sys.argv:return
    r,c=simulate()
    pathlib.Path("resource_tracking_overlap_receipt.json").write_text(json.dumps({**r,"cells":c},indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,separators=(",",":"),sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
