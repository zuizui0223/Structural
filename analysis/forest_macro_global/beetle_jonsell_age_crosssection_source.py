#!/usr/bin/env python3
"""Source-only intake for independently sampled age classes in Sweden."""
import csv,collections,hashlib,io,json,pathlib,urllib.request,urllib.parse
DOI="10.5061/dryad.m905qftx9"
BASE="https://datadryad.org"
API=BASE+"/api/v2/datasets/"+urllib.parse.quote("doi:"+DOI,safe="")
FILES={"Explanation_to_the_columns.txt","Insects_from_logging_residues.txt"}
def url(h):
    u=urllib.parse.urljoin(BASE,h);p=urllib.parse.urlparse(u)
    if p.scheme!="https" or p.netloc!="datadryad.org" or not p.path.startswith("/api/v2/"):raise ValueError("unrecognized author publisher route")
    return u
def get(u,limit):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Structural academic source audit/1.0"}),timeout=40) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError("bounded source size exceeded")
    return b
def jget(u):return json.loads(get(u,3_000_000))
def link(d,k):return url(d["_links"][k]["href"])
def decode(b):
    for encoding in ("utf-8-sig","cp1252"):
        try:return b.decode(encoding),encoding
        except UnicodeDecodeError:continue
    raise ValueError("unsupported text encoding")
def header(b):
    t,enc=decode(b)
    first=t.splitlines()[0]
    sep=max(("\t",";",","),key=first.count)
    if not first.count(sep):raise ValueError("unresolved table delimiter")
    rd=csv.reader(io.StringIO(t),delimiter=sep)
    h=next(rd);w=collections.Counter(len(x) for x in rd if any(x))
    return {"encoding":enc,"delimiter":repr(sep),"header":h,"rows":sum(w.values()),"widths":dict(w)}
def main():
    out={"status":"SOURCE_INTAKE","doi":DOI,"biological_effects_scored":0,"old_scores_recomputed":False,"raw_biological_rows_exported":False}
    try:
        d=jget(API)
        if d.get("identifier","").lower().removeprefix("doi:")!=DOI or "logging residues" not in d.get("title","").lower() or "jonsell" not in str(d.get("authors",[])).lower():raise ValueError("author DOI identity mismatch")
        vlink=link(d,"stash:version")
        v=jget(vlink)
        out["publisher"]={"title":d["title"],"identifier":d["identifier"],"license":d.get("license"),"version_href":vlink,"versionNumber":v.get("versionNumber"),"publicationDate":v.get("publicationDate")}
        ff=jget(link(v,"stash:files"))["_embedded"]["stash:files"]
        out["files"]=[{k:f.get(k) for k in ["path","size","digest","digestType"]} for f in ff]
        if {f["path"] for f in ff}!=FILES or len(ff)!=2:raise ValueError("unexpected original file manifest")
        out["source_receipts"]={}
        # The codebook is checked first. Stop on genuine access denial.
        for f in sorted(ff,key=lambda f:f["path"]):
            name=f["path"];alg=f["digestType"].lower().replace("-","")
            if alg not in {"sha256","md5"}:raise ValueError("unverified publisher digest type")
            b=get(link(f,"stash:download"),2_000_000)
            if len(b)!=int(f["size"]) or hashlib.new(alg,b).hexdigest()!=f["digest"].lower():raise ValueError("source digest mismatch")
            out["source_receipts"][name]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
            if name.startswith("Explanation_"):out["codebook"]=decode(b)[0]
            else:out["source_schema"]=header(b)
        out["status"]="SOURCE_SCHEMA_VERIFIED_NO_SCORE"
    except Exception as e:
        out["status"]="SOURCE_OR_SCHEMA_STOP";out["reason"]=type(e).__name__+": "+str(e)[:600]
    pathlib.Path("jonsell_age_source_receipt.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print(json.dumps(out,sort_keys=True,ensure_ascii=False))
if __name__=="__main__":main()
