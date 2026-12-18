#!/usr/bin/env python3
"""Figshare published ZIP and OSF child component inventory; no biological scores."""
import csv,hashlib,io,json,pathlib,re,urllib.request,zipfile
from floral_removal_source_intake import fetch,metadata
def main():
    r={"analysis":"published archive and OSF component source-only admission","model_fits":0}
    try:
        # Figshare's documented public file download endpoint for the registered file ID.
        u="https://api.figshare.com/v2/file/download/21113856"
        b=fetch(u,100000)
        if len(b)!=33899 or hashlib.md5(b).hexdigest()!="6b4af000e871119ac84382ce8a1ade63":raise ValueError("publisher size/MD5 mismatch")
        q={"status":"PUBLISHER_ARCHIVE_VERIFIED","url":u,"bytes":len(b),"md5":hashlib.md5(b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest(),"members":[]}
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for f in z.infolist():
                p=pathlib.PurePosixPath(f.filename)
                if p.is_absolute() or ".." in p.parts:raise ValueError("unsafe archive path")
                if f.is_dir():continue
                m={"name":f.filename,"bytes":f.file_size,"crc32":f.CRC}
                if f.file_size<=2_000_000:
                    d=z.read(f);m["sha256"]=hashlib.sha256(d).hexdigest()
                    ext=p.suffix.lower()
                    if ext in {".csv",".txt",".tsv",".tab"} and "readme" not in p.name.lower():
                        line=d.splitlines()[0].decode("utf-8-sig",errors="replace")
                        h=max((next(csv.reader([line],delimiter=x)) for x in [",",";","\t"]),key=len)
                        m["header_fields"]=len(h);m["header"]=h if len(h)<=25 else ["wide header withheld"]
                    if "readme" in p.name.lower() or ext in {".r",".rmd",".md"}:
                        t=d.decode("utf-8-sig",errors="replace")
                        m["method_lines"]=[(i+1,x[:250]) for i,x in enumerate(t.splitlines()) if re.search("site|stage|control|treatment|removal|effort|abundance|read.csv|read.table",x,re.I)][:30]
                q["members"].append(m)
        r["Biella"]=q
    except Exception as e:r["Biella"]={"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:300]}
    try:
        root="https://api.osf.io/v2/nodes/ehu73/"
        x=metadata(root+"children/");p=metadata(root+"files/")
        q={"status":"COMPONENT_METADATA_COMPLETE","children":[{"id":z.get("id"),"title":z.get("attributes",{}).get("title"),"public":z.get("attributes",{}).get("public")} for z in x.get("data",[])],"storage_providers":[{"id":z.get("id"),"name":z.get("attributes",{}).get("name")} for z in p.get("data",[])],"child_files":[]}
        for n in q["children"][:12]:
            if n["public"] is not True:continue
            y=metadata("https://api.osf.io/v2/nodes/"+n["id"]+"/files/osfstorage/")
            for z in y.get("data",[]):
                a=z.get("attributes",{});q["child_files"].append({"node":n["id"],"name":a.get("name"),"kind":a.get("kind"),"size":a.get("size"),"download":z.get("links",{}).get("download"),"hashes":a.get("extra",{}).get("hashes")})
        r["Bain"]=q
    except Exception as e:r["Bain"]={"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:300]}
    pathlib.Path("floral_removal_archive_schema_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
