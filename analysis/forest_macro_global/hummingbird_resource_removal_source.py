#!/usr/bin/env python3
"""Public publisher source admission; no scored biological outcomes."""
import csv,hashlib,io,json,pathlib,re,urllib.request,urllib.parse
from floral_removal_source_intake import fetch
DOI="10.5061/dryad.jwstqjqbh"
PUBLIC="https://datadryad.org/downloads/file_stream/"
TARGETS={"README.md":"2277275","Camera_visitation_rates_marked_birds.csv":"2277261"}
def summary(b,n):
    r={"name":n,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"md5":hashlib.md5(b).hexdigest()}
    if n.endswith(".csv"):
        s=b.decode("utf-8-sig")
        h=next(csv.reader(io.StringIO(s)))
        if len(h)>60:raise ValueError("unexpected wide header")
        if not any(re.search(r"bird|band|site|visit|species|replic",x,re.I) for x in h):raise ValueError("unexpected public file content")
        r["header"]=h
    elif n=="README.md":
        t=b.decode("utf-8-sig")
        if len(t)>45000 or t.lstrip().startswith("<"):raise ValueError("unexpected README")
        # Public documentation, not data rows. Keep relevant portions, not an entire large source.
        l=t.splitlines()
        hits=set()
        for i,x in enumerate(l):
            if re.search(r"marked.bird|camera.visitation|telemetry|percentage.calories|capture.rates|recapture.rates|replicate|video.hours|bird.id|band.number|treatment|control|individual",x,re.I):
                hits.update(range(max(0,i-1),min(len(l),i+3)))
        r["method_lines"]=[(i+1,l[i][:350]) for i in sorted(hits)[:110]]
    return r
def getjson(u):return json.loads(fetch(u,3_000_000))
def safe(u):
    a=urllib.parse.urlparse(u)
    if a.scheme!="https" or a.hostname!="datadryad.org":raise ValueError("nonpublisher metadata endpoint")
    return u
def main():
    r={"analysis":"Leimberger marked-individual source-only admission","model_fits":0,"doi":DOI,"files":{}}
    try:
        u="https://datadryad.org/api/v2/datasets/"+urllib.parse.quote("doi:"+DOI,safe="")
        a=getjson(u)
        r["dataset_metadata"]={"title":a.get("title"),"identifier":a.get("identifier"),"versionNumber":a.get("versionNumber"),"links":a.get("_links",{})}
        link=a.get("_links",{}).get("stash:version",{}).get("href")
        if not link:
            vv=a.get("_links",{}).get("stash:versions",{}).get("href")
            if vv:
                z=getjson(safe(urllib.parse.urljoin(u,vv)));vs=z.get("_embedded",{}).get("stash:versions",[])
                r["versions"]=[{"versionNumber":v.get("versionNumber"),"id":v.get("id"),"links":v.get("_links",{})} for v in vs[:10]]
                if len(vs)==1:link=vs[0].get("_links",{}).get("self",{}).get("href")
        if link:
            v=getjson(safe(urllib.parse.urljoin(u,link)))
            fu=v.get("_links",{}).get("stash:files",{}).get("href")
            if fu:
                f=getjson(safe(urllib.parse.urljoin(u,fu)))
                r["published_files"]=[{k:x.get(k) for k in ("path","size","digest","digestType","_links")} for x in f.get("_embedded",{}).get("stash:files",[])]
    except Exception as e:r["metadata_stop"]=type(e).__name__+": "+str(e)[:250]
    for n,i in TARGETS.items():
        try:r["files"][n]={"status":"PUBLIC_FILE_READ",**summary(fetch(PUBLIC+i,500000),n)}
        except Exception as e:r["files"][n]={"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:250]}
    try:
        z=getjson("https://zenodo.org/api/records/7935035")
        r["code_record"]={"title":z.get("metadata",{}).get("title"),"doi":z.get("doi"),"files":[{"key":x.get("key"),"size":x.get("size"),"checksum":x.get("checksum"),"links":x.get("links")} for x in z.get("files",[])]}
    except Exception as e:r["code_record_stop"]=type(e).__name__+": "+str(e)[:250]
    pathlib.Path("hummingbird_resource_removal_source_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
