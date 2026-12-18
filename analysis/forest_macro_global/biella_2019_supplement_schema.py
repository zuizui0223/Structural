#!/usr/bin/env python3
"""Official 2019 paper supplements metadata/header admission."""
import csv,hashlib,io,json,pathlib,re,urllib.request,zipfile,xml.etree.ElementTree as ET
from floral_removal_source_intake import fetch
ROOT="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6517441/"
def main():
    r={"analysis":"Biella 2019 original paper supplements source admission","model_fits":0}
    try:
        x=fetch(ROOT+"fullTextXML",3_000_000)
        doc=ET.fromstring(x);items=[]
        for e in doc.iter():
            if e.tag.rsplit("}",1)[-1] not in {"supplementary-material","media"}:continue
            a={k.rsplit("}",1)[-1]:v for k,v in e.attrib.items()}
            items.append({"tag":e.tag.rsplit("}",1)[-1],"attributes":a,"description":" ".join(" ".join(e.itertext()).split())[:600]})
        r["xml"]={"status":"VERIFIED_XML","sha256":hashlib.sha256(x).hexdigest(),"supplements":items}
    except Exception as e:r["xml"]={"status":"STOP","reason":type(e).__name__+": "+str(e)[:300]}
    try:
        raw=fetch(ROOT+"supplementaryFiles",12_000_000)
        q={"status":"ARCHIVE_VERIFIED","bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"members":[]}
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            seen=set()
            for f in z.infolist():
                p=pathlib.PurePosixPath(f.filename)
                if p.is_absolute() or ".." in p.parts or f.filename in seen:raise ValueError("unsafe archive")
                seen.add(f.filename)
                if f.is_dir():continue
                m={"name":f.filename,"size":f.file_size}
                if p.suffix.lower() in {".csv",".tsv",".txt"} and f.file_size<4_000_000:
                    b=z.read(f);m["sha256"]=hashlib.sha256(b).hexdigest()
                    line=b.splitlines()[0].decode("utf-8-sig",errors="replace")
                    h=max((next(csv.reader([line],delimiter=d)) for d in [",",";","\t"]),key=len)
                    m["header_field_count"]=len(h);m["header"]=h if len(h)<40 else ["wide header withheld"]
                q["members"].append(m)
        r["supplements"]=q
    except Exception as e:r["supplements"]={"status":"STOP","reason":type(e).__name__+": "+str(e)[:300]}
    pathlib.Path("biella_2019_supplement_schema_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":main()
