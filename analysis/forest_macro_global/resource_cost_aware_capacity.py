#!/usr/bin/env python3
"""Frozen finite supply, overlap, and cost-aware resource choice simulation."""
import itertools,json,math,pathlib,sys
from collections import Counter
import numpy as np
from scipy.optimize import linear_sum_assignment
from fractions import Fraction
from numba import njit
N=48;K=4;P=.3;REPS=6;BURN=250;T=1000;D=3;SNAP=4096;SEED=20261213
RHOS=(.25,.6,.9);CAPS=(1,2,4);COSTS=(0.,.25)
SCALE=10_000_000
def graphs():
    i=np.arange(N);mod=(i//4*4)[:,None]+(i[:,None]%4+np.arange(4))%4
    bridge=mod.copy();bridge[:,3]=(bridge[:,3]+4)%N
    return {"modular":mod,"bridged":bridge,"dispersed":(i[:,None]+[0,1,8,19])%N}
def graph_qa(g):
    n,k=g.shape;assert (g[:,0]==np.arange(n)).all()
    assert all(len(set(row))==k for row in g)
    assert (np.bincount(g.ravel(),minlength=n)==k).all()
    sets=[set(row) for row in g];h=Counter(len(a&b) for a,b in itertools.combinations(sets,2))
    remaining=set(range(n));components=[]
    while remaining:
        frontier={remaining.pop()};block=set(frontier);resources=set()
        while frontier:
            resources.update(set().union(*(sets[i] for i in frontier)))
            frontier={i for i in remaining if sets[i]&resources}
            remaining-=frontier;block|=frontier
        components.append(len(block))
    return {"overlap":dict(sorted(h.items())),"component_sizes":sorted(components),"pair_overlap_total":sum(k*v for k,v in h.items())}
def stats(x):
    a=np.asarray(x,dtype=float);return {"mean":float(a.mean()),"se":float(a.std(ddof=1)/np.sqrt(a.size)) if a.size>1 else 0.}
def forecast_values(rho,d):
    r=Fraction(str(rho))**d;p=Fraction(3,10)
    a=[(p+(z-p)*r)*SCALE for z in (0,1)]
    assert all(v.denominator==1 for v in a)
    return np.array([int(v) for v in a],dtype=np.int64)
def make_solver(g,cap):
    n,k=g.shape;ids=np.arange(n)
    slots=np.repeat(ids,k)
    valid=np.repeat(np.eye(n,dtype=bool)[g].any(axis=1),k,axis=1)
    reward_slots=np.tile(np.arange(k)<cap,n)
    return slots,valid,reward_slots
def assign(g,cap,prob,old,cost,solver):
    n,k=g.shape
    if cap==1 and np.array_equal(old,np.arange(n)):
        # Identity uses every resource; minimum switches wins ties.
        return old.copy()
    if cap==k:
        best=g[np.arange(n),np.argmax(prob[g],axis=1)]
        return np.where(prob[best]-prob[old]>cost,best,old)
    slots,valid,active=solver
    sw=(old[:,None]!=slots[None,:])
    value=(prob[slots]*active-cost*sw)*(n+1)-sw
    value=np.where(valid,value,-10**16)
    i,j=linear_sum_assignment(value,maximize=True)
    assert len(i)==n and valid[i,j].all()
    a=slots[j]
    gross=int(np.dot(np.minimum(np.bincount(a,minlength=n),cap),prob))
    objective=gross-int(cost*np.sum(a!=old))
    assert objective>=int(np.dot(np.minimum(np.bincount(old,minlength=n),cap),prob))
    assert int(value[i,j].sum())==objective*(n+1)-int(np.sum(a!=old))
    return a
@njit
def local_step(g,cap,prob,old,cost,order):
    n,k=g.shape;out=old.copy();occ=np.zeros(n,np.int64)
    for i in range(n):occ[out[i]]+=1
    for i in order:
        prev=old[i];occ[prev]-=1
        den=occ[prev]+1
        best=prev
        score=prob[prev]*min(cap,den)*(12//den)
        for j in g[i]:
            den=occ[j]+1
            v=prob[j]*min(cap,den)*(12//den)-(cost*12 if j!=prev else 0)
            if v>score:score=v;best=j
        out[i]=best;occ[best]+=1
    return out
def policy_history(state,orders,g,cap,rho,cost,policy):
    rep,length,n=state.shape;net=np.empty((rep,T));gross=net.copy();switch=net.copy();below=net.copy();unused=net.copy()
    forecast=forecast_values(rho,D);pen=int(round(SCALE*cost))
    solver=make_solver(g,cap);act_opt=(rho**D>cost*(1-rho)+1e-14)
    for b in range(rep):
        old=np.arange(n)
        for t in range(D,length):
            prob=forecast[state[b,t-D].astype(int)]
            if policy=="fixed":a=old
            elif policy=="central":a=assign(g,cap,prob,old,pen,solver)
            elif policy=="local":a=local_step(g,cap,prob,old,pen,orders[b,t])
            elif policy=="unlimited_opt":
                assert cap==K
                a=assign(g,cap,prob,old,0,solver) if act_opt else old
            else:raise ValueError(policy)
            if t>=D+BURN:
                j=t-(D+BURN);occ=np.bincount(a,minlength=n)
                high=state[b,t,a]
                rew=high*np.minimum(1.,cap/occ[a])
                s=a!=old;z=rew-cost*s
                net[b,j]=z.mean();gross[b,j]=rew.mean();switch[b,j]=s.mean()
                below[b,j]=(z<.15).mean();unused[b,j]=min(n,cap*int(state[b,t].sum()))/n-gross[b,j]
                assert unused[b,j]>=-1e-12
                if cap==1:assert gross[b,j]<=state[b,t].mean()+1e-12
            old=a
    return {"net":net.mean(1),"gross":gross.mean(1),"switch":switch.mean(1),"variance":net.var(1),"shortfall":(net<.15).mean(1),"individual_shortfall":below.mean(1),"unused_global_supply":unused.mean(1)}
def snapshot(gs):
    rng=np.random.default_rng(SEED);x=rng.random((SNAP,N))<P
    out={};raw={}
    for cap in CAPS:
        pot=np.minimum(N,cap*x.sum(1))/N
        out[str(cap)]={"global_supply":stats(pot),"graphs":{}}
        for name,g in gs.items():
            solver=make_solver(g,cap);vals=[]
            for s in x:
                if cap==1:v=s.mean()
                elif cap==4:v=s[g].any(1).mean()
                else:
                    a=assign(g,cap,s.astype(np.int64)*SCALE,np.arange(N),0,solver)
                    v=np.dot(np.minimum(np.bincount(a,minlength=N),cap),s)/N
                vals.append(v)
            v=np.array(vals);raw[cap,name]=v
            out[str(cap)]["graphs"][name]={"gross":stats(v),"unused_global_supply":stats(pot-v)}
        out[str(cap)]["paired"]={f"{a}-{b}":stats(raw[cap,a]-raw[cap,b]) for a,b in itertools.combinations(gs,2)}
    return out
def histories(rho,idx):
    rng=np.random.default_rng(SEED+1+idx);length=D+BURN+T
    x=np.empty((REPS,length,N),dtype=bool);x[:,0]=rng.random((REPS,N))<P
    for t in range(1,length):
        x[:,t]=np.where(rng.random((REPS,N))<rho,x[:,t-1],rng.random((REPS,N))<P)
    orders=np.argsort(rng.random((REPS,length,N)),axis=2).astype(np.int64)
    return x,orders
def tests():
    # Exhaustive one-step assignments: exact total expected reward and tie-break.
    g=np.array([[0,1],[1,0],[2,3],[3,2]]);old=np.array([1,1,3,2])
    for cap in (1,2):
        for state in itertools.product((0,1),repeat=4):
            for c in (0,2):
                q=np.array(state,dtype=np.int64)*5+1
                a=assign(g,cap,q,old,c,make_solver(g,cap))
                def v(a):
                    sw=np.sum(a!=old)
                    return (int(np.dot(np.minimum(np.bincount(a,minlength=4),cap),q))-int(c*sw),-int(sw))
                assert v(a)==max(v(np.array(b)) for b in itertools.product(*g))
    gs=graphs()
    for g in gs.values():graph_qa(g)
    for name,g in gs.items():
        q=forecast_values(.6,3)
        s=np.tile(q,24);a=assign(g,4,s,np.arange(N),SCALE//4,make_solver(g,4))
        assert np.array_equal(a,np.arange(N))
        b=local_step(g,4,s,np.arange(N),SCALE//4,np.arange(N))
        assert np.array_equal(a,b)
    assert abs(sum(math.comb(4,h)*P**h*(1-P)**(4-h)*min(4,2*h)/4 for h in range(5))-.5541)<1e-12
    print("PASS exhaustive assignment objective and tie-break, regular graph QA, myopic cost boundary, exact modular capacity",flush=True)
def main():
    tests()
    if "--test" in sys.argv:return
    gs=graphs();r={"analysis":"cost-aware choice and finite resource capacity","synthetic_only":True,"parameters":{"n":N,"k":K,"p":P,"rho":RHOS,"cost":COSTS,"delay":D,"capacity":CAPS,"replicates":REPS,"steps":T,"burn":BURN,"snapshots":SNAP,"seed":SEED},"graph_qa":{name:graph_qa(g) for name,g in gs.items()}}
    r["snapshot"]=snapshot(gs);print("SNAPSHOT "+json.dumps(r["snapshot"],sort_keys=True,separators=(",",":")),flush=True)
    cells=[];paired=[];fixed=[];opt=[];U=1-(1-P)**K
    for idx,rho in enumerate(RHOS):
        x,orders=histories(rho,idx);fa=x[:,D+BURN:].mean(-1)
        fixed.append({"rho":rho,"net":stats(fa.mean(1)),"variance":stats(fa.var(1)),"shortfall":stats((fa<.15).mean(1))})
        for c in COSTS:
            for cap in CAPS:
                z={}
                for name,g in gs.items():
                    for policy in ("central","local"):
                        m=policy_history(x,orders,g,cap,rho,c,policy)
                        m["advantage"]=m["net"]-fa.mean(1)
                        rec=dict(rho=rho,cost=c,capacity=cap,topology=name,policy=policy,summary={k:stats(v) for k,v in m.items()},replicates=[{k:float(v[i]) for k,v in m.items()} for i in range(REPS)])
                        cells.append(rec);z[name,policy]=m
                        print("CELL "+json.dumps(rec,sort_keys=True,separators=(",",":")),flush=True)
                    if cap==4:
                        m=policy_history(x,orders,g,cap,rho,c,"unlimited_opt")
                        expected=P+(U-P)*max(0,rho**D-c*(1-rho))
                        opt.append(dict(rho=rho,cost=c,topology=name,expected=expected,net=stats(m["net"]),variance=stats(m["variance"]),switch=stats(m["switch"])))
                for policy in ("central","local"):
                    for a,b in itertools.combinations(gs,2):
                        paired.append(dict(rho=rho,cost=c,capacity=cap,contrast=f"{a}-{b}",policy=policy,**{k:stats(z[a,policy][k]-z[b,policy][k]) for k in ("net","variance","shortfall","individual_shortfall","unused_global_supply")}))
                for name in gs:
                    paired.append(dict(rho=rho,cost=c,capacity=cap,contrast=name,policy="central-local",**{k:stats(z[name,"central"][k]-z[name,"local"][k]) for k in ("net","variance","shortfall","individual_shortfall","unused_global_supply")}))
    r.update(status="SYNTHETIC_COMPLETE",cells=cells,paired=paired,fixed=fixed,unlimited_opt=opt,cell_count=len(cells),empirical_rows=0,model_fits=0)
    pathlib.Path("resource_cost_aware_capacity_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps({k:v for k,v in r.items() if k!="cells"},sort_keys=True,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
