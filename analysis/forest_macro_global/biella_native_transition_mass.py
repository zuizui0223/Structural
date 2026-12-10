#!/usr/bin/env python3
"""Exact descriptive gain/loss budgets in the native 2020 matrices, no target plant gate."""
import collections as co,json,pathlib
from biella_sequential_compensation import load
def budget(a,b):
    pa={p for p,v in a};pb={p for p,v in b};va={v for p,v in a};vb={v for p,v in b}
    g=co.Counter();l=co.Counter();n=co.Counter()
    for key in set(a)|set(b):
        x=a.get(key,0);y=b.get(key,0);p,v=key
        same=p in pa&pb and v in va&vb
        if x and y:k="retained"
        elif y:k="new_both_endpoints" if same else "new_endpoint_turnover"
        else:k="lost_both_endpoints" if same else "lost_endpoint_turnover"
        g[k]+=max(y-x,0);l[k]+=max(x-y,0);n[k]+=1
    G=sum(g.values());L=sum(l.values());A=sum(a.values());B=sum(b.values())
    assert G-L==B-A
    return dict(pre=A,post=B,gain=G,loss=L,net=B-A,gain_loss_ratio=G/L if L else None,
        proportional_change=(B-A)/A if A else None,by_type={k:{"gain":g[k],"loss":l[k],"links":n[k]} for k in sorted(n)})
def combine(rows):
    out={k:sum(x[k] for x in rows) for k in ("pre","post","gain","loss","net")}
    out["gain_loss_ratio"]=out["gain"]/out["loss"] if out["loss"] else None
    out["proportional_change"]=out["net"]/out["pre"] if out["pre"] else None
    t=co.defaultdict(co.Counter)
    for x in rows:
        for k,v in x["by_type"].items():t[k].update(v)
    out["by_type"]={k:dict(v) for k,v in sorted(t.items())}
    assert out["gain"]-out["loss"]==out["net"]
    return out
def evaluate(nets,digests):
    out=[];cumulative=[];seen={}
    def digest(arm,s,k):
        ph="before" if k==0 else f"{k}spremoved"
        return digests[f"data_publish/{arm}{s}_{ph}.csv"]
    for s in (1,2,3):
        for t in range(1,5):
            a=budget(nets["site",s,t-1],nets["site",s,t])
            b=budget(nets["controlsite",s,t-1],nets["controlsite",s,t])
            key=(digest("controlsite",s,t-1),digest("controlsite",s,t))
            if key not in seen:seen[key]=b
            else:assert seen[key]==b
            out.append(dict(site=s,stage=t,treatment=a,control=b,
                 difference_in_proportional_change=a["proportional_change"]-b["proportional_change"]))
        a=budget(nets["site",s,0],nets["site",s,4]);b=budget(nets["controlsite",s,0],nets["controlsite",s,4])
        cumulative.append(dict(site=s,treatment=a,control=b,difference_in_proportional_change=a["proportional_change"]-b["proportional_change"]))
    return {"steps":out,"unique_control_transitions":len(seen),"control_transition_budgets":list(seen.values()),
        "treatment_all_steps":combine([x["treatment"] for x in out]),"unique_control_all_steps":combine(list(seen.values())),
        "by_stage":{str(t):combine([x["treatment"] for x in out if x["stage"]==t]) for t in range(1,5)},
        "by_site":{str(s):combine([x["treatment"] for x in out if x["site"]==s]) for s in (1,2,3)},
        "first_to_final":cumulative,"first_to_final_treatment":combine([x["treatment"] for x in cumulative])}
def tests():
    a={("p","v"):5,("q","w"):4,("p","w"):2};b={("p","v"):3,("q","w"):6,("q","v"):7,("r","z"):1}
    q=budget(a,b);assert q["gain"]==10 and q["loss"]==4 and q["net"]==6
    assert q["by_type"]["new_both_endpoints"]["gain"]==7 and q["by_type"]["new_endpoint_turnover"]["gain"]==1
    assert q["by_type"]["lost_both_endpoints"]["loss"]==2
    print("PASS exact signed mass and retained/new/lost allocation",flush=True)
def main():
    tests();r={"analysis":"native 2020 matrix recorded interaction gain and loss accounting","strict_removed_resource_stop_preserved":True,"model_fits":0}
    try:
        nets,qa,digests=load();r.update(evaluate(nets,digests));r["status"]="DESCRIPTIVE_ACCOUNTING_COMPLETE"
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("biella_native_transition_mass_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
