#!/usr/bin/env python3
"""Public OSF author archive inventory, no response row scoring."""
import csv, hashlib, io, json, pathlib, re, urllib.parse
from floral_removal_source_intake import fetch, metadata
ROOT="https://api.osf.io/v2/nodes/p3zca/"
def safe(u):
    p=urllib.parse.urlparse(u)
    if p.scheme!="https" or p.hostname!="api.osf.io":raise ValueError("non-OSF metadata endpoint")
    return u
def main():
    r={"analysis":"Baek individual switching source-only admission","model_fits":0,"response_rows_decoded":0}
    try:
        root=metadata(ROOT)["data"]
        if root["attributes"].get("public") is not True:raise ValueError("not public")
        r["title"]=root["attributes"].get("title")
        nodes=[root];children=metadata(ROOT+"children/").get("data",[])
        nodes.extend(x for x in children if x["attributes"].get("public") is True)
        r["nodes"]=[{"id":x["id"],"title":x["attributes"].get("title")} for x in nodes]
        if len(nodes)>12:raise ValueError("node cap")
        pending=["https://api.osf.io/v2/nodes/"+x["id"]+"/files/osfstorage/" for x in nodes]
        seen=set();files=[]
        while pending:
            u=safe(pending.pop(0))
            if u in seen:continue
            if len(seen)>=30:raise ValueError("listing cap")
            seen.add(u);j=metadata(u)
            for x in j.get("data",[]):
                a=x["attributes"]
                if a.get("kind")=="folder":
                    v=x.get("relationships",{}).get("files",{}).get("links",{}).get("related",{})
                    v=v.get("href") if isinstance(v,dict) else v
                    if v:pending.append(v)
                elif a.get("kind")=="file":
                    files.append({"name":a.get("name"),"path":a.get("materialized_path"),"size":a.get("size"),"hashes":a.get("extra",{}).get("hashes",{}),"url":x.get("links",{}).get("download"),"id":x.get("id")})
            if j.get("links",{}).get("next"):pending.append(j["links"]["next"])
        r["files"]=files;r["audits"]=[]
        candidates=[f for f in files if f.get("url") and f.get("size") and f["size"]<=3_000_000 and pathlib.PurePosixPath(f["name"]).suffix.lower() in {".csv",".tsv",".txt",".r",".rmd",".md",".xlsx"}]
        if len(candidates)>20:raise ValueError("candidate cap")
        for f in candidates:
            q={"name":f["name"],"url":f["url"]}
            try:
                b=fetch(f["url"],3_000_000)
                h=hashlib.sha256(b).hexdigest();m=hashlib.md5(b).hexdigest()
                if len(b)!=f["size"] or (f["hashes"].get("sha256") and h!=f["hashes"]["sha256"]) or (f["hashes"].get("md5") and m!=f["hashes"]["md5"]):raise ValueError("source identity")
                q.update(status="VERIFIED",bytes=len(b),sha256=h,md5=m)
                e=pathlib.PurePosixPath(f["name"]).suffix.lower()
                if e in {".csv",".tsv"}:
                    t=b.splitlines()[0].decode("utf-8-sig")
                    q["header"]=next(csv.reader([t],delimiter="\t" if e==".tsv" else ","))
                elif e in {".r",".rmd",".md",".txt"}:
                    t=b.decode("utf-8-sig",errors="replace")
                    # Code and README only. No arbitrary txt data values.
                    if e in {".r",".rmd",".md"} or re.search("readme|metadata",f["name"],re.I):
                        q["method_lines"]=[(i+1,l[:300]) for i,l in enumerate(t.splitlines()) if re.search(r"read[._]?csv|read_excel|attempt|reward|trial|bee|colony|tactic|switch|success|train|test|color|colour|censor",l,re.I)][:100]
                elif e==".xlsx":q["schema"]="workbook requires separate header inspection"
            except Exception as e:q.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
            r["audits"].append(q)
        r["status"]="SOURCE_INVENTORY_COMPLETE"
    except Exception as e:r.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("baek_individual_switching_source_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
