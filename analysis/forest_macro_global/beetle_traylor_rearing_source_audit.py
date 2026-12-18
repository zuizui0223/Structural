#!/usr/bin/env python3
"""Author archive admission for a separate multi-host mainland rearing audit."""
import collections,csv,hashlib,io,json,pathlib,re,urllib.request,urllib.parse,zipfile,sys
RECORD="19206037"
CONCEPT="19206036"
EXPECTED={"READ ME.txt":(1752,"md5:c12653c9488fd7b9254ec4a086ce218b"),"ambrosia per deadwood object data.csv":(40282,"md5:586df99f7faded8796d26d4143058883"),"ambrosia beetle competition script.R":(20797,"md5:05dccb112e503f6436e9fd4641079c8b")}
API="https://zenodo.org/api/records/"+RECORD
def get(url,limit):
    p=urllib.parse.urlparse(url)
    if p.scheme!="https" or p.hostname!="zenodo.org":raise ValueError("unexpected publisher route")
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural research source audit/1.0"}),timeout=45) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError("source size limit exceeded")
    return b
def tabular(b,sep):
    rd=csv.reader(io.StringIO(b.decode("utf-8-sig")),delimiter=sep)
    hdr=next(rd)
    widths=collections.Counter(len(x) for x in rd if any(x))
    return {"header":hdr,"rows":sum(widths.values()),"widths":dict(widths)}
def inspect(name,b):
    ext=pathlib.PurePosixPath(name).suffix.lower()
    q={"name":name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
    if ext in {".csv",".tsv"}:
        q["schema"]=tabular(b,"," if ext==".csv" else "\t")
    elif ext==".xlsx":
        import openpyxl
        w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        q["sheets"]=[{"sheet":x.title,"rows":x.max_row,"columns":x.max_column,"first_header":[str(z) if z is not None else "" for z in next(x.values,[])]} for x in w];w.close()
    elif ext in {".r",".rmd",".qmd"}:
        # Retain only code describing file input, names and transformations; no biological row values.
        lines=b.decode("utf-8-sig",errors="replace").splitlines()
        q["routing_lines"]=[x[:350] for x in lines if re.search(r"read[._](csv|table|delim|excel)|readRDS|load\(|colnames\(|names\(|rename\(|pivot_longer|pivot_wider|select\(",x,re.I)][:70]
    elif re.search(r"read\s*me",name,re.I) and ext in {".md",".txt",""}:
        q["author_metadata"]=b.decode("utf-8-sig",errors="replace")[:7000]
    return q
def test():
    assert tabular(b"tree,beetle,count\nA,B,1\nC,D,0\n",",")=={"header":["tree","beetle","count"],"rows":2,"widths":{3:2}}
    assert tabular(b"tree\tcount\nA\t2\n","\t")["rows"]==1
    print("PASS table header and physical row schema")
def main():
    r={"status":"SOURCE_INTAKE","prior_scores_recomputed":False,"host_effects_scored":0,"raw_biological_rows_exported":False,"files":[]}
    try:
        x=json.loads(get(API,3_000_000));m=x["metadata"]
        # Diagnose publisher identity before enforcing the unchanged gate.
        r["returned_identity"]={"id":x.get("id"),"conceptrecid":x.get("conceptrecid"),"doi":m.get("doi"),"conceptdoi":x.get("conceptdoi"),"title":m.get("title"),"creators":m.get("creators"),"related_identifiers":m.get("related_identifiers"),"version":m.get("version")}
        r["returned_file_manifest"]=[{k:f.get(k) for k in ["key","size","checksum"]} for f in x.get("files",[])]
        if str(x["id"])!=RECORD or str(x.get("conceptrecid"))!=CONCEPT or m.get("doi")!="10.5281/zenodo."+RECORD or x.get("conceptdoi")!="10.5281/zenodo."+CONCEPT or m["title"]!="Data from: Native and non-native ambrosia beetles compete for deadwood resources":raise ValueError("record/version identity mismatch")
        if [c["name"] for c in m["creators"]]!=["Traylor, Clayton","Ulyshen, Michael","Horn, Scott","Coyle, David"]:raise ValueError("author identity mismatch")
        if {f["key"]:(int(f["size"]),f["checksum"]) for f in x["files"]}!=EXPECTED:raise ValueError("pinned file manifest drift")
        if "traylor" not in str(m.get("creators",[])).casefold():raise ValueError("creator mismatch")
        r["publisher"]={k:m.get(k) for k in ["title","doi","publication_date","version","license"]}
        r["publisher"]["id"]=x["id"]
        for f in x["files"]:
            name=f["key"];size=int(f["size"]);check=f["checksum"]
            q={"name":name,"size":size,"publisher_checksum":check};r["files"].append(q)
            if size>30_000_000:q["status"]="OVER_LIMIT";continue
            ext=pathlib.PurePosixPath(name).suffix.lower()
            if ext not in {".zip",".csv",".tsv",".xlsx",".r",".rmd",".qmd",".txt",".md",".rds",".rdata"}:q["status"]="MANIFEST_ONLY";continue
            url=f["links"].get("content") or f["links"].get("self")
            b=get(url,30_000_000)
            alg,digest=check.split(":",1)
            if alg not in {"md5","sha256"} or len(b)!=size or hashlib.new(alg,b).hexdigest()!=digest:raise ValueError("publisher checksum/size mismatch "+name)
            q.update(status="VERIFIED_BYTES",sha256=hashlib.sha256(b).hexdigest())
            if ext==".zip":
                with zipfile.ZipFile(io.BytesIO(b)) as z:
                    q["archive_members"]=[]
                    if len(z.infolist())>150:raise ValueError("archive member count limit")
                    for v in z.infolist():
                        if v.is_dir():continue
                        ext2=pathlib.PurePosixPath(v.filename).suffix.lower()
                        if v.file_size>20_000_000:raise ValueError("archive member limit")
                        q["archive_members"].append(inspect(v.filename,z.read(v)) if ext2 in {".csv",".tsv",".xlsx",".r",".rmd",".qmd",".txt",".md"} else {"name":v.filename,"bytes":v.file_size})
            else:q["inspection"]=inspect(name,b)
        r["status"]="PUBLISHER_FILE_SCHEMA_VERIFIED_NO_SCORE"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:600]
    pathlib.Path("traylor_rearing_source_receipt.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print(json.dumps(r,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
