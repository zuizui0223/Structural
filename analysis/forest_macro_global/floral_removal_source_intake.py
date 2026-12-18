#!/usr/bin/env python3
"""Bounded official metadata/file header admission for flower-removal studies."""
import collections as co,csv,hashlib,io,json,pathlib,re,sys,urllib.request,urllib.parse
MAX=20_000_000
def fetch(url,n=MAX):
    req=urllib.request.Request(url,headers={"User-Agent":"Structural-public-floral-removal-source-audit/1.0","Accept":"application/json, text/plain, */*"})
    with urllib.request.urlopen(req,timeout=35) as f:b=f.read(n+1)
    if len(b)>n:raise ValueError("size cap")
    return b
def metadata(u):return json.loads(fetch(u,3_000_000))
def file_audit(q):
    # Read only a named table's header, no biological rows. Hash verifies identity.
    b=fetch(q["url"]);d=hashlib.md5(b).hexdigest();s=hashlib.sha256(b).hexdigest()
    if q.get("size") is not None and len(b)!=q["size"]:raise ValueError("size mismatch")
    if q.get("md5") and d!=q["md5"]:raise ValueError("published MD5 mismatch")
    if q.get("sha256") and s!=q["sha256"]:raise ValueError("published SHA256 mismatch")
    e=pathlib.PurePosixPath(q["name"]).suffix.lower()
    out={"name":q["name"],"bytes":len(b),"md5":d,"sha256":s,"url":q["url"],"published_hash_checked":bool(q.get("md5") or q.get("sha256"))}
    if e in {".csv",".tsv",".txt",".tab"} and not re.search(r"readme|license",q["name"],re.I):
        h=b.splitlines()[0].decode("utf-8-sig",errors="replace")
        cs=max((next(csv.reader([h],delimiter=d)) for d in [",",";","\t"]),key=len)
        out["header_field_count"]=len(cs);out["header"]=cs[:35] if len(cs)<=35 else ["wide table; header withheld"]
    elif e in {".r",".rmd",".py",".md",".txt"}:
        t=b.decode("utf-8-sig",errors="replace")
        pat=re.compile(r"read.csv|read_csv|read.table|read_excel|read\\.xlsx|readRDS|treatment|observation|effort|helianthella|pair|control|removal",re.I)
        out["method_lines"]=[(i+1,x[:240]) for i,x in enumerate(t.splitlines()) if pat.search(x)][:24]
    return out
def osf():
    root="https://api.osf.io/v2/nodes/ehu73/"
    n=metadata(root)["data"];a=n["attributes"]
    q={"title":a.get("title"),"public":a.get("public"),"date_modified":a.get("date_modified"),"license_id":n.get("relationships",{}).get("license",{}).get("data")}
    if a.get("public") is not True:raise ValueError("OSF not public")
    pending=[(root+"files/osfstorage/",0)];seen=set();files=[]
    while pending:
        u,depth=pending.pop(0)
        if u in seen:continue
        if len(seen)>=24 or depth>4:raise ValueError("OSF traversal cap")
        seen.add(u);x=metadata(u)
        for z in x.get("data",[]):
            b=z["attributes"];kind=b.get("kind")
            if kind=="folder":
                link=z.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                link=link.get("href") if isinstance(link,dict) else link
                if link:pending.append((link,depth+1))
            elif kind=="file":
                h=b.get("extra",{}).get("hashes",{})
                files.append({"name":b.get("name"),"path":b.get("materialized_path"),"id":z.get("id"),"size":b.get("size"),"md5":h.get("md5"),"sha256":h.get("sha256"),"url":z.get("links",{}).get("download")})
        nx=x.get("links",{}).get("next")
        if nx:pending.append((nx,depth))
    q["files"]=files;return q
def figshare():
    x=metadata("https://api.figshare.com/v2/articles/11637762")
    if x.get("is_public") is False:raise ValueError("Figshare not public")
    return {"title":x.get("title"),"doi":x.get("doi"),"version":x.get("version"),"license":x.get("license"),"files":[{"name":f["name"],"id":f["id"],"size":f.get("size"),"md5":f.get("computed_md5") or f.get("supplied_md5"),"url":f.get("downloadUrl")} for f in x.get("files",[])]}
def main():
    r={"analysis":"floral removal source intake; no biological outcomes scored","model_fits":0,"sources":{}}
    for name,fn in [("Bain_OSF",osf),("Biella_Figshare",figshare)]:
        try:
            q=fn();q["status"]="PUBLIC_METADATA_COMPLETE";q["audited_files"]=[]
            candidates=[f for f in q["files"] if f.get("url") and f.get("size") is not None and 0<f["size"]<=MAX and pathlib.PurePosixPath(f["name"]).suffix.lower() in {".csv",".tsv",".txt",".tab",".r",".rmd",".py",".md"}]
            if len(candidates)>24:q["status"]="METADATA_ONLY_TOO_MANY_FILES"
            else:
                for f in candidates:
                    try:q["audited_files"].append(file_audit(f))
                    except Exception as e:q["audited_files"].append({"name":f["name"],"status":"SOURCE_FILE_STOP","reason":type(e).__name__+": "+str(e)[:240]})
            r["sources"][name]=q
        except Exception as e:r["sources"][name]={"status":"SOURCE_METADATA_STOP","reason":type(e).__name__+": "+str(e)[:240]}
    pathlib.Path("floral_removal_source_intake_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
