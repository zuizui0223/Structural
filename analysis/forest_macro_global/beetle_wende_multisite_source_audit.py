#!/usr/bin/env python3
"""Official source admission, no species response analysis."""
import collections,hashlib,io,json,pathlib,urllib.request,urllib.parse,sys
DOI="10.5061/dryad.4p169"
BASE="https://datadryad.org"
API=BASE+"/api/v2/datasets/"+urllib.parse.quote("doi:"+DOI,safe="")
FILE="Data_SaproxlyicBeetles.xlsx"
def url(x):
    s=urllib.parse.urljoin(BASE,x)
    p=urllib.parse.urlparse(s)
    if p.scheme!="https" or p.netloc!="datadryad.org" or not p.path.startswith("/api/v2/"):raise ValueError("unexpected publisher route")
    return s
def get(u,limit):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Structural academic source audit/1.0"}),timeout=40) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError("source limit exceeded")
    return b
def jget(u):return json.loads(get(u,3_000_000))
def link(d,key):return url(d["_links"][key]["href"])
def schema(b):
    import openpyxl
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    out=[]
    for sh in w:
        vals=iter(sh.values);first=next(vals,())
        out.append({"sheet":sh.title,"rows":sh.max_row,"columns":sh.max_column,"first_header":[str(v) if v is not None else "" for v in first]})
    w.close();return out
def main():
    r={"status":"SOURCE_INTAKE","prior_scores_recomputed":False,"biological_effects_scored":0,"raw_rows_exported":False}
    try:
        d=jget(API)
        r["dataset"]={"identifier":d.get("identifier"),"title":d.get("title"),"license":d.get("license"),"version":link(d,"stash:version")}
        assert str(d["identifier"]).lower().removeprefix("doi:")==DOI and "trait matching" in d["title"].lower() and "deadwood" in d["title"].lower()
        v=jget(r["dataset"]["version"]);r["version"]={k:v.get(k) for k in ["versionNumber","publicationDate","versionStatus"]}
        f=jget(link(v,"stash:files"))["_embedded"]["stash:files"]
        r["files"]=[{k:x.get(k) for k in ["path","size","digest","digestType"]} for x in f]
        m=[x for x in f if x["path"]==FILE];assert len(m)==1
        m=m[0];alg=m["digestType"].lower().replace("-","");assert alg in {"md5","sha256"}
        r["target"]={"path":FILE,"size":int(m["size"]),"digest_type":alg,"digest":m["digest"],"download_url":link(m,"stash:download")}
        b=get(r["target"]["download_url"],5_000_000)
        assert len(b)==int(m["size"]) and hashlib.new(alg,b).hexdigest()==m["digest"].lower()
        r["workbook_sha256"]=hashlib.sha256(b).hexdigest()
        r["schema"]=schema(b)
        r["status"]="WORKBOOK_SCHEMA_VERIFIED_NO_SCORE"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:700]
    pathlib.Path("wende_multisite_source_receipt.json").write_text(json.dumps(r,indent=2))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
