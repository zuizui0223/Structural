#!/usr/bin/env python3
"""One fixed reward-only algebraic calibration after original source STOP."""
import collections as co,hashlib,io,json,math,pathlib,statistics as st
import openpyxl
import dunlap_reward_budget as b
from dunlap_reward_budget_representation import parse
from floral_removal_source_intake import fetch
def read():
    raw=fetch(b.URL,100000)
    if len(raw)!=23449 or hashlib.sha256(raw).hexdigest()!=b.SHA or hashlib.md5(raw).hexdigest()!=b.MD5:raise ValueError("source identity")
    w=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    rows=list(w["Sheet1"].iter_rows(values_only=True))
    if list(rows[0])!=b.HEADER:raise ValueError("source header")
    out=[];ids=set()
    for row in rows[1:]:
        if not any(v is not None for v in row):continue
        ident,q,e,tag,col,whole,final,s0,s1,p0,p1,*unused=row
        if ident is None or ident in ids or col is None:raise ValueError("identity")
        ids.add(ident);q,e=b.labels(parse(q),parse(e))
        whole=b.prob(whole);final=b.prob(final)
        if abs(whole*80-round(whole*80))>1e-7 or abs(final*40-round(final*40))>1e-7:raise ValueError("accuracy lattice")
        early=(round(whole*80)-round(final*40))/40
        if not 0<=early<=1:raise ValueError("incompatible block tracking")
        s=[b.finite(s0),b.finite(s1)];p=[b.prob(p0),b.prob(p1)]
        if min(s)<=0 or min(p)<=0:raise ValueError("nonpositive reward")
        out.append(dict(q=q,e=e,colony=str(col),high={.28:50,1.:25,2.:20}[e],sugars=s,fractions=p,accuracy=[early,final]))
    cells=co.Counter((x["q"],x["e"]) for x in out)
    if len(out)!=96 or len(cells)!=12 or any(n!=8 for n in cells.values()) or len({x["colony"] for x in out})!=7:raise ValueError("fixed observed cohort")
    return out
def full(a,z,h):
    K=a["high_trials"]+z["high_trials"];A=a["actual"]+z["actual"];O=1200+(h-15)*K
    S=1200;V=h*K+5*(80-K);F=max(S,V);X=S if h<=25 else V
    assert O==a["oracle"]+z["oracle"] and O-F==A-F+O-A
    return dict(high_trials=K,actual=A,oracle=O,steady=S,variable=V,best_fixed=F,exante_fixed=X,gain_fixed=A-F,gain_exante=A-X,opportunity=O-F,deficit=O-A,
                gain_fixed_norm=(A-F)/O,gain_exante_norm=(A-X)/O,opportunity_norm=(O-F)/O,deficit_norm=(O-A)/O,oracle_fraction=A/O,
                beats_fixed=int(A>F),ties_fixed=int(A==F),below_fixed=int(A<F),beats_exante=int(A>X),ties_exante=int(A==X),below_exante=int(A<X),opportunity_positive=int(O>F))
def summary(rows):
    keys=("high_trials","gain_fixed_norm","gain_exante_norm","opportunity_norm","deficit_norm","oracle_fraction")
    counts=("beats_fixed","ties_fixed","below_fixed","beats_exante","ties_exante","below_exante","opportunity_positive")
    r=dict(n=len(rows),mean={k:st.mean(x[k] for x in rows) for k in keys},counts={k:sum(x[k] for x in rows) for k in counts})
    s=sum(x["opportunity_norm"] for x in rows);r["captured_opportunity_ratio"]=sum(x["gain_fixed_norm"] for x in rows)/s if s>0 else None
    if "error_partition_identified" in rows[0]:
        r["error_partition_identified"]=sum(x["error_partition_identified"] for x in rows)
        r["missed_high_loss_mean_bounds"]=[st.mean(x[k] for x in rows) for k in ("missed_high_reward_lo","missed_high_reward_hi")]
        r["missed_high_count_mean_bounds"]=[st.mean(x[k] for x in rows) for k in ("high_miss_lo","high_miss_hi")]
        r["low_choice_count_mean_bounds"]=[st.mean(x[k] for x in rows) for k in ("low_choice_lo","low_choice_hi")]
    return r
def groups(rows):
    return dict(all=summary(rows),by_q={str(q):summary([x for x in rows if x["q"]==q]) for q in b.QS},by_e={str(e):summary([x for x in rows if x["e"]==e]) for e in b.ES},cells={f"{q:.2f}/{e:.2f}":summary([x for x in rows if x["q"]==q and x["e"]==e]) for q in b.QS for e in b.ES})
def main():
    r={"analysis":"scale-agnostic reward-only sensitivity","prior_stops_preserved":True,"sampling_omitted":True,"colony_analysis_omitted":True,"model_fits":0,"trial_sequences_reconstructed":False}
    try:
        rows=read();r["subjects"]=len(rows);r["observed_colony_labels"]=7
        a=rows[0];den=a["sugars"][0]/a["fractions"][0]
        candidates=[den/(600+(a["high"]-15)*k) for k in range(41)]
        gate=[];passed=[]
        for i,u in enumerate(candidates):
            sets=[[b.feasible(x["sugars"][t],x["fractions"][t],x["high"],u,x["accuracy"][t]) for t in (0,1)] for x in rows]
            counts=[sum(bool(z[t]) for z in sets) for t in (0,1)]
            unique=[sum(bool(z[t]) and len({v[:3] for v in z[t]})==1 for z in sets) for t in (0,1)]
            gate.append(dict(anchor_k=i,scale=u,feasible=counts,unique=unique))
            if unique==[96,96]:passed.append((u,sets))
        r["calibration_candidates"]=gate
        if len(passed)!=1:raise ValueError("common exact calibration not uniquely identified for all 192 blocks")
        u,sets=passed[0];r["numerical_scale"]=u
        out=[[],[],[]]
        for x,pair in zip(rows,sets):
            a,z=[b.budget(t,x["high"]) for t in pair]
            labels={k:x[k] for k in ("q","e")}
            for j,v in enumerate((a,z,full(a,z,x["high"]))):out[j].append({**labels,**v})
        r.update(first40=groups(out[0]),final40=groups(out[1]),full80=groups(out[2]),paired_change={k:st.mean(z[k]-a[k] for a,z in zip(*out[:2])) for k in ("gain_fixed_norm","gain_exante_norm","opportunity_norm","deficit_norm","oracle_fraction")},status="DESCRIPTIVE_REWARD_ONLY_COMPLETE")
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("dunlap_scale_agnostic_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
