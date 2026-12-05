#!/usr/bin/env python3
"""Publisher manifest and schema gate only, no island-host effect."""
import collections, hashlib, io, json, pathlib, urllib.parse, urllib.request, urllib.error, re, sys
DOI="10.5061/dryad.tx95x69z1"
NAME="Liebhold_etal_InvasionDisharmoney_2021_Diversity_Distributions.xlsx"
BASE="https://datadryad.org"
API=BASE+"/api/v2/datasets/"+urllib.parse.quote("doi:"+DOI,safe="")
def norm(x):return " ".join(str(x if x is not None else "").split())
def public_url(href):
    u=urllib.parse.urljoin(BASE,href)
    p=urllib.parse.urlparse(u)
    if p.scheme!="https" or p.netloc!="datadryad.org" or not p.path.startswith("/api/v2/"):
        raise ValueError("unrecognized publisher API href")
    return u
def get(url,limit=5_000_000):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural academic source audit/1.0","Accept":"application/json, application/octet-stream"}),timeout=45) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError("bounded source size exceeded")
    return b
def jget(url):return json.loads(get(url))
def route(ds):
    if str(ds.get("identifier","")).lower().removeprefix("doi:")!=DOI:raise ValueError("DOI drift")
    href=ds.get("_links",{}).get("stash:version",{}).get("href")
    if not href:raise ValueError("missing author current version link")
    return public_url(href)
def file_route(m):
    files=m.get("_embedded",{}).get("stash:files",[])
    cand=[x for x in files if x.get("path")==NAME]
    if len(cand)!=1:raise ValueError("published filename not unique: "+str([x.get("path") for x in files]))
    f=cand[0];dt=str(f.get("digestType","")).upper().replace("-","");dg=str(f.get("digest","")).lower()
    if dt not in {"SHA256","MD5"} or not re.fullmatch(r"[0-9a-f]{64}" if dt=="SHA256" else r"[0-9a-f]{32}",dg):raise ValueError("no supported publisher digest")
    size=int(f.get("size",0))
    if not 50000<=size<=200000:raise ValueError("unexpected original workbook size")
    href=f.get("_links",{}).get("stash:download",{}).get("href")
    if not href:raise ValueError("no public publisher download link")
    return {"path":NAME,"size":size,"digest_type":dt,"digest":dg,"download":public_url(href)}
def workbook(b):
    import openpyxl
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    sheets=[]
    for sh in w:
        # Schema only: no biological data values beyond the author header.
        rows=sh.values;heads=[]
        for _ in range(4):
            v=next(rows,None)
            if v is None:break
            # README is author metadata, not the species list. Read its text.
            if re.search(r"read\s*me",sh.title,re.I):
                heads.append([norm(c)[:300] for c in v if c is not None])
            else:
                heads.append([norm(c) for c in v]);break
        sheets.append({"sheet":sh.title,"worksheet_max_row":sh.max_row,"worksheet_max_col":sh.max_column,"metadata_or_first_header":heads})
    w.close()
    return sheets
def test():
    assert route({"identifier":"doi:"+DOI,"_links":{"stash:version":{"href":"/api/v2/versions/123"}}})==BASE+"/api/v2/versions/123"
    try:public_url("https://other.example/api/v2/files/1/download")
    except ValueError:pass
    else:raise AssertionError("wrong host accepted")
    mock={"_embedded":{"stash:files":[{"path":NAME,"size":113000,"digestType":"SHA-256","digest":"a"*64,"_links":{"stash:download":{"href":"/api/v2/files/1/download"}}}]}}
    assert file_route(mock)["size"]==113000
    print("PASS DOI/version/file integrity routing")
def main():
    report={"status":"SOURCE_INTAKE","doi":DOI,"raw_biological_rows_exported":False,"island_host_effects_scored":0,"prior_scores_recomputed":False}
    try:
        ds=jget(API);ver=route(ds)
        report["publisher_dataset"]={"title":ds.get("title"),"identifier":ds.get("identifier"),"version_href":ver,"license":ds.get("license")}
        v=jget(ver);report["publisher_version"]={k:v.get(k) for k in ["versionNumber","publicationDate","versionStatus"]}
        href=v.get("_links",{}).get("stash:files",{}).get("href")
        if not href:raise ValueError("missing publisher files link")
        f=file_route(jget(public_url(href)));report["publisher_file"]=f
        b=get(f["download"])
        if len(b)!=f["size"] or hashlib.new(f["digest_type"].lower(),b).hexdigest()!=f["digest"]:raise ValueError("publisher byte/digest mismatch")
        report["workbook_sha256"]=hashlib.sha256(b).hexdigest()
        report["workbook_schema"]=workbook(b)
        report["status"]="PUBLISHER_WORKBOOK_SCHEMA_VERIFIED_NO_SCORE"
    except Exception as e:report["status"]="SOURCE_OR_SCHEMA_STOP";report["reason"]=type(e).__name__+": "+str(e)[:700]
    pathlib.Path("liebhold_island_source_receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print(json.dumps(report,sort_keys=True,ensure_ascii=False))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
