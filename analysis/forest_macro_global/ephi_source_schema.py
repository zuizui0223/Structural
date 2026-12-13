#!/usr/bin/env python3
"""EPHI source header/metadata audit. No biological data rows read."""
import csv,hashlib,io,json,pathlib,urllib.request
import openpyxl
BASE="https://zenodo.org/records/17092717/files/"
FILES={"Metadata.xlsx":("4d2d67e0d202ab3a7c9993c0aa58fa5c",100000),"Interactions_data_all.txt":("473f20337672103bc430044f9cd3dc77",30_000_000),"Transect_data_all.txt":("7a38e7e7b98fea8d2efddaea0a627b43",15_000_000),"Site_metadata_all.txt":("5446ebcbc0cffb5c7b68e7ef3dc0bab9",100000)}
def fetch(name):
    md5,cap=FILES[name];url=BASE+name+"?download=1"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-EPHI-source/1.0"}),timeout=90) as f:b=f.read(cap+1)
    if len(b)>cap or hashlib.md5(b).hexdigest()!=md5:raise ValueError("publisher identity/size: "+name)
    return b
def header(b):
    raw=b.splitlines()[0]
    try:s=raw.decode("utf-8-sig");enc="utf-8-sig"
    except UnicodeDecodeError:s=raw.decode("latin-1");enc="latin-1"
    d,h=max(((d,next(csv.reader([s],delimiter=d))) for d in ("\t",",",";")),key=lambda q:len(q[1]))
    return {"header":h,"delimiter":d,"header_encoding":enc}
def main():
    r={"analysis":"EPHI v4 source-only intake","response_rows_decoded":0,"model_fits":0,"files":{}}
    for n in FILES:
        try:
            b=fetch(n);q={"status":"VERIFIED","bytes":len(b),"md5":FILES[n][0],"sha256":hashlib.sha256(b).hexdigest()}
            if n.endswith(".xlsx"):
                w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
                q["metadata_sheets"]=[]
                for s in w.worksheets:
                    if s.max_row>500 or s.max_column>40:raise ValueError("metadata sheet unexpected size")
                    rows=[[str(x)[:400] if x is not None else None for x in row] for row in s.iter_rows(values_only=True) if any(x is not None for x in row)]
                    q["metadata_sheets"].append({"sheet":s.title,"rows":rows})
            else:q.update(header(b))
            r["files"][n]=q
        except Exception as e:r["files"][n]={"status":"STOP","reason":type(e).__name__+": "+str(e)[:300]}
    r["status"]="SCHEMA_COMPLETE" if all(x["status"]=="VERIFIED" for x in r["files"].values()) else "SOURCE_STOP"
    pathlib.Path("ephi_source_schema_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
