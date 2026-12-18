#!/usr/bin/env python3
"""Check independently public author release for exact published data members."""
import collections as co,csv,hashlib,io,json,pathlib,re,zipfile
from floral_removal_source_intake import fetch
URL="https://zenodo.org/api/records/7935036/files/kleimberger/hummingbird-persistence-v1.0.0.zip/content"
MD5="107bfcc06117498aaee93d7c01fab5ba"
BASE=pathlib.Path(__file__).resolve().parent
def main():
    r={"analysis":"public author release identity inventory","model_fits":0}
    try:
        prior=json.loads((BASE/"results/hummingbird_resource_removal_source_verified_log_receipt_20261211.json").read_text())
        expected={x["path"]:x for x in prior["published_files"]}
        raw=fetch(URL,8_100_000)
        if len(raw)!=7968135 or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("Zenodo publisher identity")
        r.update(archive_bytes=len(raw),archive_md5=MD5,archive_sha256=hashlib.sha256(raw).hexdigest())
        out=[];matches=[];docs=[];seen=set()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for m in z.infolist():
                p=pathlib.PurePosixPath(m.filename)
                if p.is_absolute() or ".." in p.parts or m.filename in seen:raise ValueError("unsafe archive")
                seen.add(m.filename)
                if m.is_dir():continue
                item={"path":m.filename,"bytes":m.file_size}
                out.append(item)
                if p.name in expected and m.file_size<2_000_000:
                    b=z.read(m);d=hashlib.sha256(b).hexdigest()
                    q={"path":m.filename,"basename":p.name,"bytes":len(b),"sha256":d,"matches_dryad":d==expected[p.name]["digest"] and len(b)==expected[p.name]["size"]}
                    if q["matches_dryad"] and p.suffix.lower()==".csv":
                        q["header"]=next(csv.reader(io.StringIO(b.decode("utf-8-sig"))))
                    if q["matches_dryad"] and p.name=="README.md":
                        q["readme"]=b.decode("utf-8-sig")[:22000]
                    matches.append(q)
                if m.file_size<100_000 and (p.suffix.lower() in {".r",".rmd",".qmd"} or "readme" in p.name.casefold()):
                    t=z.read(m).decode("utf-8",errors="replace")
                    lines=t.splitlines()
                    hit=[(i+1,x[:250]) for i,x in enumerate(lines) if re.search("marked_birds|telemetry|Camera_visitation_rates|recapture|read.csv|read_csv|readRDS|video.hours|individual.id",x,re.I)]
                    if hit:docs.append({"path":m.filename,"method_lines":hit[:35]})
        r.update(status="AUTHOR_RELEASE_VERIFIED",member_count=len(out),members=out,matching_names=matches,exact_matches=sum(x["matches_dryad"] for x in matches),author_method_lines=docs)
    except Exception as e:r.update(status="SOURCE_STOP",reason=type(e).__name__+": "+str(e)[:400])
    pathlib.Path("hummingbird_author_release_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
