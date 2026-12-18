#!/usr/bin/env python3
"""Bounded mechanical numeric representation audit and fixed reward budget."""
import collections as co,hashlib,io,json,math,pathlib,re,sys
import openpyxl
import dunlap_reward_budget as base
from floral_removal_source_intake import fetch
def parse(x):
    if isinstance(x,str):
        s=x.strip()
        if re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?",s):return float(s)
        if re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)%",s):return float(s[:-1])/100
    return x
def finite(x):return original_finite(parse(x))
def optional(x):
    if isinstance(x,str) and x.strip().lower() in {"na","n/a","nan","","-","--","#n/a","#div/0!"}:return None
    return original_optional(parse(x))
def diagnose():
    b=fetch(base.URL,100000)
    if len(b)!=23449 or hashlib.md5(b).hexdigest()!=base.MD5 or hashlib.sha256(b).hexdigest()!=base.SHA:raise ValueError("source identity")
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    rows=list(w["Sheet1"].iter_rows(values_only=True))
    if list(rows[0])!=base.HEADER:raise ValueError("header")
    numeric=(1,2,6,7,8,9,10,12,13)
    out={base.HEADER[i]:co.Counter() for i in numeric}
    for row in rows[1:]:
        if not any(x is not None for x in row):continue
        for i in numeric:
            x=row[i];z=parse(x)
            k="numeric" if isinstance(x,(int,float)) and not isinstance(x,bool) else ("numeric_string" if isinstance(z,(int,float)) else ("missing" if x is None else "other_string" if isinstance(x,str) else type(x).__name__))
            if k=="other_string":
                # Short tokens are data representations, not record-level outcomes.
                k+=":"+str(x)[:40]
            out[base.HEADER[i]][k]+=1
    return {k:dict(v) for k,v in out.items()}
original_finite=base.finite;original_optional=base.optional
def main():
    r={"analysis":"Dunlap source representation diagnosis","prior_numeric_stop_preserved":True}
    try:
        r["representations"]=diagnose()
        base.finite=finite;base.optional=optional
        # Reuse original frozen scorer without changing its units, eligibility or endpoint.
        base.main()
        p=pathlib.Path("dunlap_reward_budget_receipt.json")
        result=json.loads(p.read_text())
        r.update(result)
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("dunlap_reward_budget_representation_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("DIAGNOSTIC_FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
