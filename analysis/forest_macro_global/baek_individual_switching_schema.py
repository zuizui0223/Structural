#!/usr/bin/env python3
"""Exact workbook headers and author event transformation; no outcomes."""
import hashlib,io,json,pathlib
import openpyxl
from floral_removal_source_intake import fetch
URL="https://osf.io/download/5t6b7/"
SHA="4941f9950dcffe01c3dfac3eaf5db489a5a3560356cf1840291ddcd0657b82ca"
CODE="https://osf.io/download/bnw4f/"
CSHA="6a52128ae6e15c43c57b23ce65916d1b445861031031f3d8669d1cc9ae020184"
def get(u,s,n):
    b=fetch(u,n)
    if len(b)!=n or hashlib.sha256(b).hexdigest()!=s:raise ValueError("exact source identity")
    return b
def main():
    r={"analysis":"Baek exact source event schema","model_fits":0,"response_rows_decoded":0}
    try:
        w=openpyxl.load_workbook(io.BytesIO(get(URL,SHA,39237)),read_only=True,data_only=True)
        r["sheets"]=[{"name":s.title,"dimensions":[s.max_row,s.max_column],"header":list(next(s.iter_rows(min_row=1,max_row=1,values_only=True)))} for s in w.worksheets if s.title=="Testing"]
        r["sheet_names"]=w.sheetnames
        r["author_transform_lines"]=list(enumerate(get(CODE,CSHA,26876).decode("utf-8-sig").splitlines()[69:221],70))
        r["status"]="EXACT_SCHEMA_COMPLETE"
    except Exception as e:r.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("baek_individual_switching_schema_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,default=str))
    print("FINAL "+json.dumps(r,sort_keys=True,default=str),flush=True)
if __name__=="__main__":main()
