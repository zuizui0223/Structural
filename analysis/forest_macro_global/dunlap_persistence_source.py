#!/usr/bin/env python3
"""Public source-only admission for the persistence experiment."""
import csv,hashlib,io,json,pathlib,urllib.request
import openpyxl
from floral_removal_source_intake import fetch,metadata
def main():
    r={"analysis":"Dunlap original analyzed-data source schema","response_rows_decoded":0,"model_fits":0}
    try:
        a=metadata("https://api.figshare.com/v2/articles/4769539")
        if a.get("is_public") is False:raise ValueError("not public")
        fs=[{"name":f.get("name"),"id":f.get("id"),"size":f.get("size"),"md5":f.get("computed_md5") or f.get("supplied_md5")} for f in a.get("files",[])]
        r["metadata"]={k:a.get(k) for k in ("title","doi","version","description","license")};r["files"]=fs
        r["workbooks"]=[]
        for f in fs:
            if not f["name"].lower().endswith(".xlsx"):continue
            try:
                url="https://api.figshare.com/v2/file/download/"+str(f["id"])
                b=fetch(url,2_000_000)
                if len(b)!=f["size"] or not f["md5"] or hashlib.md5(b).hexdigest()!=f["md5"]:raise ValueError("source identity mismatch")
                w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
                sheets=[]
                for s in w.worksheets:
                    # First row only, never data rows. Dimensions may include formatting.
                    h=list(next(s.iter_rows(min_row=1,max_row=1,max_col=min(s.max_column or 1,150),values_only=True),()))
                    sheets.append({"name":s.title,"max_row":s.max_row,"max_column":s.max_column,"first_row":h,"empty_first_row":not any(x is not None for x in h)})
                r["workbooks"].append({**f,"url":url,"sha256":hashlib.sha256(b).hexdigest(),"sheets":sheets,"status":"VERIFIED"})
            except Exception as e:r["workbooks"].append({**f,"status":"STOP","reason":type(e).__name__+": "+str(e)[:300]})
        r["status"]="SOURCE_SCHEMA_COMPLETE"
    except Exception as e:r.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("dunlap_persistence_source_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,default=str))
    print("FINAL "+json.dumps(r,sort_keys=True,default=str),flush=True)
if __name__=="__main__":main()
