#!/usr/bin/env python3
"""Official 2022 US-RIIS checklist source and eligible same-species support only."""
import collections,csv,hashlib,io,json,pathlib,re,urllib.request,urllib.parse,zipfile,xml.etree.ElementTree as ET,sys,tempfile
import global_host_portfolio as original
from beetle_taxonomy_regional_overlap import taxonomy,bn
from beetle_distribution_source_admission import ZEN,download
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit

SOURCES={"HI":("https://ipt.gbif.us/archive.do?r=hiriis&v=1.2",5628),"L48":("https://ipt.gbif.us/archive.do?r=l48riis&v=1.6",8527)}
NS={"d":"http://rs.tdwg.org/dwc/text/"}
def local(term):return term.rsplit("/",1)[-1].rsplit("#",1)[-1]
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural academic source admission/1.0"}),timeout=45) as r:
        b=r.read(15_000_001)
    if len(b)>15_000_000:raise ValueError("source archive exceeds bounded size")
    return b
def tables(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        root=ET.fromstring(z.read("meta.xml"))
        out={};audit={}
        for elem in root:
            kind=local(elem.attrib["rowType"]);loc=elem.find("d:files/d:location",NS).text
            if kind in out:raise ValueError("duplicated row type")
            if int(z.getinfo(loc).file_size)>50_000_000:raise ValueError("oversize member")
            sep=elem.attrib.get("fieldsTerminatedBy","\t").replace("\\t","\t")
            quote=elem.attrib.get("fieldsEnclosedBy",'"')
            if len(sep)!=1:raise ValueError("invalid delimiter")
            fields={local(x.attrib["term"]):int(x.attrib["index"]) for x in elem.findall("d:field",NS) if "index" in x.attrib}
            idtag=elem.find("d:id",NS)
            if idtag is None:idtag=elem.find("d:coreid",NS)
            if idtag is None:raise ValueError("missing core ID route")
            fields["__id"]=int(idtag.attrib["index"])
            if len(fields)<2:raise ValueError("empty schema")
            reader=csv.reader(io.StringIO(z.read(loc).decode(elem.attrib.get("encoding","UTF-8").replace("UTF-8","utf-8-sig"))),delimiter=sep,quotechar=quote if len(quote)==1 else None)
            for _ in range(int(elem.attrib.get("ignoreHeaderLines","0"))):next(reader)
            rows=[]
            for row in reader:
                if not row:continue
                if len(row)<=max(fields.values()):raise ValueError("source row width mismatch")
                rows.append({k:row[i] for k,i in fields.items()})
            out[kind]=rows;audit[kind]={"rows":len(rows),"fields":sorted(fields)}
        return out,audit
def eligible(t,mapping,n):
    core=t["Taxon"]
    if len(core)!=n or len({r["__id"] for r in core})!=n:raise ValueError("published taxon denominator mismatch")
    required={"scientificName","taxonRank","order"}
    if not required<=set(core[0]):raise ValueError("core routing fields unavailable")
    ext=t.get("Distribution",[])
    if not ext:raise ValueError("distribution extension unavailable")
    # The author's checklist definition supports established aliens. Verify the explicit
    # fields in distribution, not an inferred absent record or artificial taxonomic status.
    groups=collections.defaultdict(list)
    for r in ext:groups[r["__id"]].append(r)
    result=set();status=collections.Counter();reason=collections.Counter();candidate=0
    for r in core:
        if r["order"].casefold()!="coleoptera" or r["taxonRank"].casefold()!="species":continue
        candidate+=1
        k=bn(r["scientificName"])
        if k not in mapping:reason["unmatched_accepted_id"]+=1;continue
        ds=groups[r["__id"]]
        if len(ds)!=1:reason["missing_or_ambiguous_distribution"]+=1;continue
        d=ds[0]
        state=tuple(d.get(x,"").strip().casefold() for x in ["establishmentMeans","degreeOfEstablishment","occurrenceStatus"])
        status["|".join(state)]+=1
        if state[0]!="introduced" or state[1] not in {"established","invasive","widespread invasive"} or state[2]!="present":
            reason["explicit_status_gate"]+=1;continue
        result.add(mapping[k])
    return result,{"coleoptera_species_rows":candidate,"admitted_accepted_ids":len(result),"status_vocab":dict(status),"excluded_reason":dict(reason)}
def main():
    r={"status":"SOURCE_INTAKE","raw_rows_exported":False,"prior_scores_recomputed":False,"host_opportunity_effects_scored":0,"sources":{}}
    sets={}
    try:
        _,z,f,md5=next(x for x in ZEN if x[0]=="2026 taxonomy")
        m,qa=taxonomy(download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5))
        r["taxonomy"]=qa
        for name,(url,n) in SOURCES.items():
            b=get(url);t,a=tables(b)
            r["sources"][name]={"url":url,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b),"schema":a}
            sets[name],qa=eligible(t,m,n);r["sources"][name]["accepted_beetle_support"]=qa
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);old={};by=collections.defaultdict(list)
            for label,z,f,md5 in original.HOSTS+[(NEW,RECORD,FILENAME,"f408498f5c4d68f794c3b59456b07624")]:
                fp=p/f;original.download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",fp,md5=md5)
                links,keys,_=original.read_links(fp,label)
                if label==NEW:
                    ex,q=overlap_audit(old,keys);assert q["total_new_excluded_union"]==10
                    links={k:v for k,v in links.items() if k not in ex}
                else:old[label]=keys
                for k,h in links.items():
                    if bn(k) in m:by[m[bn(k)]].append(set(h))
            host={s for s,v in by.items() if len(v)==1};assert len(host)==2709
        r["host_bearing_ids"]=len(host)
        r["same_species_support"]={"accepted_ids_in_both":len(sets["HI"]&sets["L48"]),"host_bearing_in_both":len(sets["HI"]&sets["L48"]&host),
            "host_bearing_HI":len(sets["HI"]&host),"host_bearing_L48":len(sets["L48"]&host)}
        r["status"]="REGIONAL_HOST_ID_SUPPORT_COMPLETE_NO_SCORE"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:800]
    pathlib.Path("usriis_island_source_receipt.json").write_text(json.dumps(r,indent=2))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
