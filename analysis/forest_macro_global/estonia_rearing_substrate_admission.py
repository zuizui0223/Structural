#!/usr/bin/env python3
"""Examine author-defined rearing substrate and method fields; no scores."""
import collections,io,json,pathlib,re
import openpyxl
from boreal_temporal_independent_source_design import est_file
from northern_repeat_stand_emend_admission import token,valid

def main():
    r={"status":"SOURCE_INTAKE","new_effects_scored":0,"raw_rows_exported":False}
    try:
        # Exact publisher route and previously verified byte size/MD5.
        # Prior source receipt stopped on read timeout before any schema.
        # One separate bounded attempt, no alternative endpoint or version.
        import urllib.request,urllib.parse,hashlib
        u="https://zenodo.org/records/20348149/files/2_details_v2.xlsx?download=1"
        req=urllib.request.Request(u,headers={"User-Agent":"Structural-forest-source-design-only/1.0"})
        with urllib.request.urlopen(req,timeout=120) as z:
            if z.status!=200 or urllib.parse.urlsplit(z.url).hostname!="zenodo.org":raise ValueError("source redirect or HTTP drift")
            b=z.read(10499509)
        if len(b)!=10499508 or hashlib.md5(b).hexdigest()!="9cfa2bca05fc2ad9df482466f1b67ed2":raise ValueError("source identity drift")
        r["source_sha256"]=hashlib.sha256(b).hexdigest()
        w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=False,keep_links=False)
        it=w["2.4_beetle_detailed"].values;h=[token(x) for x in next(it)]
        r["header"]=h
        assert len(h)==len(set(h)) and "method_type" in h and "stand_ID" in h
        r["metadata"]=[[token(v)[:400] for v in row if valid(v)] for row in w["2.0_metadata_detailed"].values if any(valid(v) for v in row)]
        counts=collections.defaultdict(collections.Counter);method=collections.Counter();stands=collections.defaultdict(set)
        for row in it:
            q=dict(zip(h,row));m=token(q["method_type"])
            if not valid(m):continue
            method[m]+=1;stands[m].add(token(q["stand_ID"]))
            for k,v in q.items():
                if valid(v):counts[m][k]+=1
        w.close()
        r["method_record_counts"]=dict(method)
        r["stands_per_method"]={k:len(v) for k,v in stands.items()}
        r["nonblank_field_counts_by_method"]={k:dict(v) for k,v in counts.items()}
        assert method=={"trap":11530,"log":1259}
        r["status"]="REARING_SUBSTRATE_SCHEMA_RECEIPT"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:500]
    pathlib.Path("estonia_rearing_substrate_receipt.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print(json.dumps(r,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":main()
