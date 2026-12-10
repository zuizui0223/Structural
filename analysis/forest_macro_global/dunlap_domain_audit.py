#!/usr/bin/env python3
"""Source QA only; preserve stopped empirical scorer."""
import collections as co,hashlib,io,json,math,pathlib
import openpyxl
from floral_removal_source_intake import fetch
from dunlap_reward_budget import URL,SHA,MD5,HEADER
from dunlap_reward_budget_representation import parse
def main():
    r={"analysis":"Dunlap numeric domain audit only","model_fits":0,"ecological_effects_scored":0,"prior_stops_preserved":True}
    try:
        b=fetch(URL,100000)
        if len(b)!=23449 or hashlib.sha256(b).hexdigest()!=SHA or hashlib.md5(b).hexdigest()!=MD5:raise ValueError("source identity")
        w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        rows=list(w["Sheet1"].iter_rows(values_only=True))
        if list(rows[0])!=HEADER:raise ValueError("header identity")
        rows=[x for x in rows[1:] if any(v is not None for v in x)]
        r["subjects"]=len(rows);r["colonies"]=len(set(str(x[4]) for x in rows));r["conditions"]={f"{a}/{b}":n for (a,b),n in sorted(co.Counter((str(x[1]),str(x[2])) for x in rows).items())}
        out={}
        for i in (5,6,7,8,9,10,11,12,13):
            vals=[parse(x[i]) for x in rows]
            nums=[x for x in vals if isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)]
            q={"finite":len(nums),"min":min(nums) if nums else None,"max":max(nums) if nums else None,"missing_or_nonnumeric":len(vals)-len(nums)}
            if i in (5,6,9,10,12,13):
                q.update(below_zero=sum(x<0 for x in nums),above_one=sum(x>1 for x in nums),out_of_range_by_condition={f"{a}/{b}":n for (a,b),n in sorted(co.Counter((str(row[1]),str(row[2])) for row,v in zip(rows,vals) if isinstance(v,(int,float)) and not 0<=v<=1).items())})
            if i in (5,6):
                q["on_40_trial_lattice"]=sum(abs(x*40-round(x*40))<=1e-7 for x in nums)
                q["on_80_trial_lattice"]=sum(abs(x*80-round(x*80))<=1e-7 for x in nums)
            out[HEADER[i]]=q
        r["column_domains"]=out;r["status"]="SOURCE_QA_COMPLETE"
    except Exception as e:r.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("dunlap_domain_audit_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False))
if __name__=="__main__":main()
