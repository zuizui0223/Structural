#!/usr/bin/env python3
"""Fixed individual-level reward budget under realized schedules; no trial reconstruction."""
import collections as co,hashlib,io,json,math,pathlib,statistics as st,sys
import openpyxl
from floral_removal_source_intake import fetch
URL="https://api.figshare.com/v2/file/download/7831780"
SHA="bc48fa5bc630b4ca4b928da68ff34f1d6e9235911b078a8d59208a7e12e9a714"
MD5="9f0fe0825dfbf9a0477b6d159371b8c2"
HEADER=["Subject","q","E","Bee Tag","Colony","P(Best)","P(Best) Final 40","sugar 1-40","sugar 41-80","P(Sugar) 1-40","P(sugar) 41-80","Sampling Period","P(sample) block 2","P(sample) block 1"]
QS=(.6,.73,.86,.99);ES=(.28,1.,2.)
SCALES=(1.,.01,.06,6.,.00006,.006)
ATOL=1e-7;PTOL=1e-8
def finite(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x):raise ValueError("nonfinite/non-numeric source cell")
    return float(x)
def prob(x):
    x=finite(x)
    if not 0<=x<=1:raise ValueError("invalid probability")
    return x
def optional(x):
    if x is None or (isinstance(x,str) and x.strip().lower() in {"na","nan","n/a",""}):return None
    return prob(x)
def labels(q,e):
    q=finite(q);e=finite(e)
    qq=next((x for x in QS if abs(q-x)<1e-8),None)
    ee=.28 if abs(e-.28)<1e-8 or abs(e-10/35)<1e-8 else next((x for x in (1.,2.) if abs(e-x)<1e-8),None)
    if qq is None or ee is None:raise ValueError("unexpected factor representation")
    return qq,ee
def read(r):
    b=fetch(URL,100000)
    if len(b)!=23449 or hashlib.md5(b).hexdigest()!=MD5 or hashlib.sha256(b).hexdigest()!=SHA:raise ValueError("original file identity")
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    rows=list(w["Sheet1"].iter_rows(values_only=True))
    if list(rows[0])!=HEADER:raise ValueError("original header")
    seen=set();out=[]
    for row in rows[1:]:
        if not any(x is not None for x in row):continue
        ident,q,e,tag,col,p0,p1,s0,s1,f0,f1,sp,ps1,ps0=row
        if ident is None or ident in seen or col is None or tag is None:raise ValueError("subject identity")
        seen.add(ident)
        q,e=labels(q,e)
        x={"q":q,"e":e,"colony":str(col),"high":{.28:50,1.:25,2.:20}[e],"sugars":[finite(s0),finite(s1)],"fractions":[prob(f0),prob(f1)],"final_best":prob(p1),"sampling":[optional(ps0),optional(ps1)]}
        if min(x["sugars"])<=0 or min(x["fractions"])<=0:raise ValueError("nonpositive reward")
        out.append(x)
    cells=co.Counter((x["q"],x["e"]) for x in out)
    r["source_profile"]={"subjects":len(out),"colonies":len({x["colony"] for x in out}),"cells":{f"{q:.2f}/{e:.2f}":n for (q,e),n in sorted(cells.items())},"sampling_missing":[sum(x["sampling"][i] is None for x in out) for i in (0,1)]}
    if len(out)!=96 or r["source_profile"]["colonies"]!=9 or set(cells)!={(q,e) for q in QS for e in ES} or any(n!=8 for n in cells.values()):raise ValueError("frozen cohort mismatch")
    return out
def feasible(sugar,ratio,h,u,acc=None):
    A=sugar/u
    if abs(A-round(A))>ATOL:return []
    A=round(A)
    out=[]
    for K in range(41):
        O=600+(h-15)*K
        if abs(A/O-ratio)>PTOL or A>O:continue
        D=O-A
        for x in range(K+1):
            left=D-(h-15)*x
            if left<0 or left%10:continue
            y=left//10
            if y>40-K:continue
            if acc is not None and abs(1-(x+y)/40-acc)>PTOL:continue
            out.append((K,A,O,x,y))
    return out
def budget(cases,h):
    if not cases or len({z[:3] for z in cases})!=1:raise ValueError("not uniquely identified reward budget")
    K,A,O=cases[0][:3];S=600;V=h*K+5*(40-K);B=max(S,V);X=S if h<=25 else V
    assert O>=B and O-A>=0 and O-B==(A-B)+(O-A)
    return {"high_trials":K,"actual":A,"oracle":O,"steady":S,"variable":V,"best_fixed":B,"exante_fixed":X,
        "gain_fixed":A-B,"gain_exante":A-X,"opportunity":O-B,"deficit":O-A,
        "gain_fixed_norm":(A-B)/O,"gain_exante_norm":(A-X)/O,"opportunity_norm":(O-B)/O,"deficit_norm":(O-A)/O,"oracle_fraction":A/O,
        "beats_fixed":int(A>B),"ties_fixed":int(A==B),"below_fixed":int(A<B),"beats_exante":int(A>X),"ties_exante":int(A==X),"below_exante":int(A<X),
        "opportunity_positive":int(O>B),"high_miss_lo":min(z[3] for z in cases),"high_miss_hi":max(z[3] for z in cases),
        "low_choice_lo":min(z[4] for z in cases),"low_choice_hi":max(z[4] for z in cases),"error_partition_identified":int(len(cases)==1),
        "missed_high_reward_lo":(h-15)*min(z[3] for z in cases)/O,"missed_high_reward_hi":(h-15)*max(z[3] for z in cases)/O}
def summarize(rows):
    if not rows:return {}
    k=[x for x in rows[0] if x not in {"q","e","colony","sampling"}]
    q={"n":len(rows),"mean":{x:st.mean(z[x] for z in rows) for x in k},"counts":{x:sum(z[x] for z in rows) for x in ("beats_fixed","ties_fixed","below_fixed","beats_exante","ties_exante","below_exante","opportunity_positive","error_partition_identified")}}
    p=sum(z["opportunity_norm"] for z in rows)
    q["fraction_normalized_opportunity_captured"]=sum(z["gain_fixed_norm"] for z in rows)/p if p>0 else None
    s=[z["sampling"] for z in rows if z["sampling"] is not None];q["sampling_mean"]=st.mean(s) if s else None;q["sampling_n"]=len(s)
    return q
def group(rows,key,levels):
    return {str(k):summarize([x for x in rows if key(x)==k]) for k in levels}
def correlation(rows):
    cells=co.defaultdict(list)
    for r in rows:
        if r["sampling"] is not None:cells[r["q"],r["e"]].append(r)
    xx=[];yy=[]
    for g in cells.values():
        if len(g)<2:continue
        a=st.mean(z["sampling"] for z in g);b=st.mean(z["gain_fixed_norm"] for z in g)
        xx.extend(z["sampling"]-a for z in g);yy.extend(z["gain_fixed_norm"]-b for z in g)
    return {"n":len(xx),"r":st.correlation(xx,yy) if len(xx)>2 and max(xx)>min(xx) and max(yy)>min(yy) else None}
def main():
    r={"analysis":"Dunlap fixed realized-schedule reward budget","model_fits":0,"trial_sequences_reconstructed":False,"source":"verified author summarized data"}
    try:
        # Synthetic exact accounting and equal-cost nonidentifiability.
        x=feasible(650,650/700,25,1.,.875);assert x and all(z[0]==10 for z in x) and len(x)>1
        assert budget(x,25)["deficit"]==50 and budget(x,25)["opportunity"]==100
        z=feasible(900,900/1300,50,1.,None);assert z and all(v[0]==20 for v in z)
        rows=read(r);gates=[];admitted=[]
        for u in SCALES:
            n=[0,0];unique=[0,0];case_sets=[]
            for x in rows:
                pair=[feasible(x["sugars"][i],x["fractions"][i],x["high"],u,x["final_best"] if i==1 else None) for i in (0,1)]
                for i,v in enumerate(pair):
                    n[i]+=bool(v)
                    unique[i]+=bool(v) and len({z[:3] for z in v})==1
                case_sets.append(pair)
            gates.append({"scale":u,"feasible_blocks":n,"unique_reward_budget_blocks":unique})
            if unique==[96,96]:admitted.append((u,case_sets))
        r["unit_gates"]=gates
        if len(admitted)!=1:raise ValueError("unique global scale / exact individual reward reconciliation not established")
        u,cs=admitted[0];r["reward_scale"]=u
        by=[[],[]]
        for x,pair in zip(rows,cs):
            for i in (0,1):
                by[i].append({"q":x["q"],"e":x["e"],"colony":x["colony"],"sampling":x["sampling"][i],**budget(pair[i],x["high"])})
        for i,rr in enumerate(by):
            r["first40" if i==0 else "final40"]={"all":summarize(rr),"by_q":group(rr,lambda x:x["q"],QS),"by_e":group(rr,lambda x:x["e"],ES),"cells":{f"{q:.2f}/{e:.2f}":summarize([x for x in rr if (x["q"],x["e"])==(q,e)]) for q in QS for e in ES},"colony_equal":{k:st.mean(st.mean(x[k] for x in rr if x["colony"]==c) for c in sorted({x["colony"] for x in rr})) for k in ("gain_fixed_norm","gain_exante_norm","opportunity_norm","deficit_norm")},"sampling_gain_within_cell":correlation(rr)}
        r["paired_change"]={k:st.mean(b[k]-a[k] for a,b in zip(*by)) for k in ("gain_fixed_norm","gain_exante_norm","opportunity_norm","deficit_norm","oracle_fraction")}
        r["status"]="DESCRIPTIVE_REWARD_ACCOUNTING_COMPLETE"
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("dunlap_reward_budget_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
