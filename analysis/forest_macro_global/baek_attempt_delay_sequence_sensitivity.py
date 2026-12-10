#!/usr/bin/env python3
"""Exact Baek attempt sequence and conditional order decomposition."""
import collections as co,io,json,math,pathlib,statistics as st
from fractions import Fraction as F
import openpyxl
from baek_individual_switching_schema import get,URL,SHA,CODE,CSHA
MAP={"BR->BL,DR":("rob","darkblue","BR","BL","DR","DL"),
"BL->BR,YL":("legitimate","yellow","BL","BR","YL","YR"),
"BR->BL,YR":("rob","yellow","BR","BL","YR","YL"),
"BL->BR,DL":("legitimate","darkblue","BL","BR","DL","DR")}
CATS=("same_all","same_flower","same_tactic","different_all")
CODES=("BL","BR","YL","YR","DL","DR")
def integer(v):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 or v!=int(v):raise ValueError("invalid cached total")
    return int(v)
def load(r):
    w=openpyxl.load_workbook(io.BytesIO(get(URL,SHA,39237)),read_only=True,data_only=True)
    h=list(next(w["Testing"].iter_rows(min_row=1,max_row=1,max_col=147,values_only=True)))
    if h[:17]!=["Date","Time","Colony","Bee","Observer","Flowers","Location","Tot_BL","Tot_BR","Tot_YL","Tot_YR","Tot_DL","Tot_DR","Tot_Attempts","Tot_Visits","Notes","Visits ->"] or h[17:]!=list(range(1,131)):raise ValueError("exact author header")
    # Key sheet is a codebook. Only non-empty short text cells, not trial rows.
    key=[]
    for row in w["Key"].iter_rows(values_only=True):
        if any(x is not None for x in row):
            key.append([str(x)[:250] for x in row if x is not None])
    r["key_sheet"]=key[:35]
    bees=[];seen=set();unknown=co.Counter();bad=[];visit_relation=co.Counter();totals=co.Counter();trimmed=0;length_bad=0;visit_bad=0
    for row in w["Testing"].iter_rows(min_row=2,max_col=147,values_only=True):
        if row[3] is None:
            if any(v is not None for v in row[16:]):raise ValueError("attempt row without bee identity")
            continue
        bee=str(row[3]);col=str(row[2])
        if bee in seen:raise ValueError("duplicate bee row")
        seen.add(bee)
        if row[2] is None or row[5] not in MAP:raise ValueError("unknown colony/treatment")
        trained,color,*codes=MAP[row[5]]
        lookup=dict(zip(codes,CATS));tokens=[];cells=0
        for cell in row[16:]:
            if cell is None:continue
            if not isinstance(cell,str):raise ValueError("unexpected nonstring choice")
            cells+=1
            for raw_token in cell.split(", "):
                token=raw_token.strip()
                trimmed+=int(token!=raw_token)
                if token not in lookup:unknown[token]+=1
                tokens.append(token)
        if not tokens:raise ValueError("empty sequence")
        actual=co.Counter(tokens)
        declared={}
        try:
            declared={z:integer(row[7+i]) if row[7+i] is not None else 0 for i,z in enumerate(CODES)}
            ta=integer(row[13]);tv=integer(row[14])
        except ValueError as e:raise ValueError("cached author totals missing or invalid")
        ok=all(actual[z]==declared[z] for z in CODES)
        length_bad+=int(len(tokens)!=ta);visit_bad+=int(cells!=tv)
        if not ok:bad.append({"declared_attempts":ta,"observed_attempts":len(tokens),"code_mismatches":sum(actual[z]!=declared[z] for z in CODES),"signed_differences":{z:actual[z]-declared[z] for z in CODES if actual[z]!=declared[z]}})
        reward=sum(actual[z] for z in codes[1:3])
        visit_relation["equals_nonempty_cells"]+=int(tv==cells)
        visit_relation["equals_nominal_reward_attempts"]+=int(tv==reward)
        visit_relation["equals_attempts"]+=int(tv==len(tokens))
        totals.update({"attempts":len(tokens),"nominal_reward":reward,"visit_cells":cells,"declared_visits":tv})
        bees.append({"colony":col,"trained":trained,"color":color,"tokens":tokens,"lookup":lookup,"cached_category_match":ok})
    r["source_profile"]={"bees":len(bees),"colonies":len({b["colony"] for b in bees}),"treatments":dict(co.Counter(b["trained"]+"/"+b["color"] for b in bees)),"trimmed_tokens":trimmed,"attempt_count_mismatch_bees":length_bad,"visit_count_mismatch_bees":visit_bad,"code_total_mismatch_bees":len(bad),"mismatch_detail":bad[:10],"unknown_token_counts":dict(unknown),"visit_count_relation":dict(visit_relation),"totals":dict(totals)}
    if len(bees)!=68 or len({b["colony"] for b in bees})!=5 or len(r["source_profile"]["treatments"])!=4 or unknown or length_bad or visit_bad:raise ValueError("frozen sequence/visit-count source gate failed")
    # Author's event transform uses attempts and category totals, not physical visits.
    return [dict(colony=b["colony"],trained=b["trained"],color=b["color"],cached_category_match=b["cached_category_match"],seq=[b["lookup"][z] for z in b["tokens"]]) for b in bees]
def stats(seq):
    n=len(seq);a=co.Counter(seq);r=a["same_flower"]+a["same_tactic"]
    v={"n":n,"r":r,"same_all":a["same_all"],"different_all":a["different_all"],"reward_fraction":r/n,"same_all_fraction":a["same_all"]/n}
    if r:
        j=next(i for i,z in enumerate(seq) if z in CATS[1:3])
        pre=co.Counter(seq[:j]);s=pre["same_all"];d=pre["different_all"]
        es=F(a["same_all"],r+1);ed=F(a["different_all"],r+1)
        assert j==s+d
        assert F(j)-es-ed==(F(s)-es)+(F(d)-ed)
        v.update(first_reward_rank=j+1,failed_before=j,pre_same_all=s,pre_different_all=d,
          expected_failures=float(es+ed),expected_same_all=float(es),expected_different_all=float(ed),
          excess_failures=float(F(j)-es-ed),excess_same_all=float(F(s)-es),excess_different_all=float(F(d)-ed),
          first_reward_route=seq[j],both_reward_routes=int(a["same_flower"]>0 and a["same_tactic"]>0),
          eventual_same_tactic_share=a["same_tactic"]/r)
    else:v.update(first_reward_rank=None)
    if n>=10:
        f=co.Counter(seq[:10]);v.update(first10_reward=(f["same_flower"]+f["same_tactic"])/10,first10_same_all=f["same_all"]/10,
         first10_reward_minus_full=(f["same_flower"]+f["same_tactic"])/10-r/n,first10_same_all_minus_full=f["same_all"]/10-a["same_all"]/n)
    if n>=20:
        l=co.Counter(seq[-10:]);v.update(last10_reward=(l["same_flower"]+l["same_tactic"])/10,
            last10_minus_first10_reward=(l["same_flower"]+l["same_tactic"])/10-v["first10_reward"],last10_same_all=l["same_all"]/10)
    return v
def summarize(rows):
    out={"bees":len(rows),"reward_observed":sum(z["r"]>0 for z in rows),"no_reward_observed":sum(z["r"]==0 for z in rows)}
    for k in ("n","r","reward_fraction","same_all_fraction","first_reward_rank","failed_before","pre_same_all","pre_different_all","expected_failures","expected_same_all","expected_different_all","excess_failures","excess_same_all","excess_different_all","both_reward_routes","eventual_same_tactic_share","first10_reward","first10_same_all","first10_reward_minus_full","first10_same_all_minus_full","last10_reward","last10_minus_first10_reward","last10_same_all"):
        v=[z[k] for z in rows if k in z and z[k] is not None]
        if v:out[k]={"n":len(v),"mean":st.mean(v),"median":st.median(v),"min":min(v),"max":max(v)}
    c=[z for z in rows if z["r"]]
    if c:
        out["delay_mass"]={k:sum(z[k] for z in c) for k in ("failed_before","pre_same_all","pre_different_all","expected_failures","expected_same_all","expected_different_all","excess_failures","excess_same_all","excess_different_all")}
        out["first_reward_route"]=dict(co.Counter(z["first_reward_route"] for z in c))
        out["individual_excess_positive"]=sum(z["excess_failures"]>1e-12 for z in c)
        out["individual_excess_negative"]=sum(z["excess_failures"]<-1e-12 for z in c)
    out["completion_bounds"]={}
    for k in (1,3,5,10):
        yes=sum(z["r"]>0 and z["first_reward_rank"]<=k for z in rows)
        ind=sum(z["r"]==0 and z["n"]<k for z in rows)
        out["completion_bounds"][str(k)]={"observed_by_k":yes,"indeterminate":ind,"lower":yes/len(rows),"upper":(yes+ind)/len(rows)}
    return out
def tests():
    import itertools
    # Enumerate distinct multiset orders; theoretical waiting identity by type.
    a=["same_all","same_all","different_all","same_flower","same_tactic"]
    v=[stats(x) for x in set(itertools.permutations(a))]
    for k in ("excess_failures","excess_same_all","excess_different_all"):assert abs(st.mean(z[k] for z in v))<1e-12
    assert stats(["same_all","same_all"])["first_reward_rank"] is None
    assert stats(["same_all","same_tactic"])["failed_before"]==1
    print("PASS exact permutation expectation by category, censoring, and attempt parsing definitions",flush=True)
def main():
    tests();r={"analysis":"Baek sequence-defined attempt delay; cached category sensitivity","prior_strict_stop_preserved":True,"model_fits":0,"fresh_confirmation":False}
    try:
        rows=load(r);v=[{**x,**stats(x["seq"])} for x in rows]
        r["all"]=summarize(v)
        r["colonies"]=[{"colony_index":i+1,**summarize([z for z in v if z["colony"]==c])} for i,c in enumerate(sorted({x["colony"] for x in v}))]
        r["treatments"]={a+"/"+b:summarize([z for z in v if z["trained"]==a and z["color"]==b]) for a in ("rob","legitimate") for b in ("darkblue","yellow")}
        r["equal_colony_means"]={k:st.mean([c[k]["mean"] for c in r["colonies"] if k in c]) for k in ("excess_failures","excess_same_all","excess_different_all","failed_before","first10_reward_minus_full","last10_minus_first10_reward") if any(k in c for c in r["colonies"])}
        r["cached_category_matched_sensitivity"]=summarize([z for z in v if z["cached_category_match"]])
        r["matched_colonies"]=[{"colony_index":i+1,**summarize([z for z in v if z["colony"]==col and z["cached_category_match"]])} for i,col in enumerate(sorted({x["colony"] for x in v})) if any(z["colony"]==col and z["cached_category_match"] for z in v)]
        r["status"]="DESCRIPTIVE_ACCOUNTING_COMPLETE"
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("baek_attempt_delay_sequence_sensitivity_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
