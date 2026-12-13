#!/usr/bin/env python3
"""EPHI plant and independent bird morphology provenance, no interaction rows."""
import csv,hashlib,io,json,pathlib,re,urllib.request,zipfile
import openpyxl
from ephi_source_schema import fetch,FILES
FILES["Plant_traits.txt"]=("cbe4016f10d24e3b8ca816f6c94b92a2",3_000_000)
AV="https://figshare.com/ndownloader/files/34480865?private_link=b990722d72a26b5bfead"
def get(url,maxlen):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-trait-source/1.0"}),timeout=75) as f:b=f.read(maxlen+1)
    if len(b)>maxlen:raise ValueError("size cap")
    return b
def identity(b):return {"bytes":len(b),"md5":hashlib.md5(b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def metadata_rows(s):
    return [[str(v)[:350] if v is not None else None for v in row] for row in s.iter_rows(min_row=1,max_row=min(s.max_row or 1,250),max_col=min(s.max_column or 1,30),values_only=True) if any(v is not None for v in row)]
def inspect_av(b):
    r={**identity(b),"members":[]}
    candidates=[]
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if "[Content_Types].xml" in z.namelist() and "xl/workbook.xml" in z.namelist():candidates=[("direct.xlsx",b)]
        else:
            for m in z.infolist():
                p=pathlib.PurePosixPath(m.filename)
                if p.is_absolute() or ".." in p.parts:raise ValueError("unsafe path")
                r["members"].append({"name":m.filename,"size":m.file_size})
                if p.suffix.lower()==".xlsx" and m.file_size<=45_000_000 and re.search(r"dataset.?1|avonet",p.name,re.I):candidates.append((m.filename,z.read(m)))
    for name,raw in candidates:
        w=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        if "AVONET1_BirdLife" not in w.sheetnames:continue
        s=w["AVONET1_BirdLife"];h=list(next(s.iter_rows(min_row=1,max_row=1,values_only=True)))
        r.update(workbook=name,workbook_sha256=identity(raw)["sha256"],sheet_names=w.sheetnames,header=h,shape=[s.max_row,s.max_column],metadata=metadata_rows(w["Metadata"]) if "Metadata" in w.sheetnames else [])
        break
    r["status"]="BIRDLIFE_SCHEMA_COMPLETE" if "header" in r else "NO_BIRDLIFE_SHEET"
    return r
def main():
    r={"analysis":"trait provenance source only","interaction_rows_decoded":0}
    try:
        b=fetch("Plant_traits.txt");h=next(csv.reader(io.StringIO(b.decode("utf-8-sig"))))
        r["plant"]={**identity(b),"header":h,"status":"VERIFIED"}
    except Exception as e:r["plant"]={"status":"STOP","reason":type(e).__name__+": "+str(e)[:250]}
    try:
        b=get("https://api.figshare.com/v2/articles/16586228",2_000_000);a=json.loads(b)
        r["avonet_public_metadata"]={"title":a.get("title"),"doi":a.get("doi"),"files":[{k:f.get(k) for k in ("id","name","size","computed_md5","supplied_md5")} for f in a.get("files",[])]}
    except Exception as e:r["avonet_metadata_stop"]=type(e).__name__+": "+str(e)[:250]
    try:r["avonet"]=inspect_av(get(AV,70_000_000))
    except Exception as e:r["avonet"]={"status":"STOP","reason":type(e).__name__+": "+str(e)[:250]}
    if r["avonet"]["status"]!="BIRDLIFE_SCHEMA_COMPLETE":
        try:
            a=get("https://zenodo.org/records/14230580/files/Metadata.xlsx?download=1",100000);b=get("https://zenodo.org/records/14230580/files/Processing%20data%20script.R?download=1",100000)
            if identity(a)["md5"]!="4249553e9720ea72816d4df04560d67d" or identity(b)["md5"]!="864753902d1c171ac66d7b2d14b8e0e5":raise ValueError("fallback identity")
            w=openpyxl.load_workbook(io.BytesIO(a),read_only=True,data_only=True)
            lines=b.decode("utf-8-sig",errors="replace").splitlines()
            r["companion"]={"status":"METADATA_COMPLETE","metadata_identity":identity(a),"code_identity":identity(b),"metadata":[{"name":s.title,"rows":metadata_rows(s)} for s in w.worksheets],"trait_merge_lines":[[i+1,l[:400]] for i,l in enumerate(lines) if re.search(r"bill|beak|trait|hummingbird|bird_species|birdsp|morpho",l,re.I)][:70]}
        except Exception as e:r["companion"]={"status":"STOP","reason":type(e).__name__+": "+str(e)[:250]}
    r["status"]="SOURCE_QA_COMPLETE"
    pathlib.Path("ephi_trait_source_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,default=str))
    print("FINAL "+json.dumps(r,sort_keys=True,default=str),flush=True)
if __name__=="__main__":main()
