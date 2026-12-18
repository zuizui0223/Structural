#!/usr/bin/env python3
"""Separate external positive-host-link coverage audit of Weiss et al. 2024."""
import collections,hashlib,json,pathlib,re,sys,tempfile,urllib.parse
from statistics import mean
import openpyxl
import global_host_portfolio as orig
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit
from beetle_taxonomy_regional_overlap import taxonomy,bn
from beetle_distribution_source_admission import ZEN,download
HOSTS=["Ficus "+x for x in ["hispidoides","morobensis","nodosa","pungens","umbrae"]]
NATIVE_N=[4,6,6,6,3]
TRANS_N=[2,2,0,0,2]
PLATY={"Crossotarsus","Diapus","Dinoplatypus","Platypus","Treptoplatypus"}
SHA="beb78a836274c59ab8cdda0cde5e7186d8c6215b2eeabb3078a4135c9e54ca09"
PATH=pathlib.Path(__file__).with_name("weiss_2024_named_ficus_positive_bait_projection.tsv")
CATS=["exact_binomial","other_ficus_binomial","ficus_genus_record_only","no_recorded_ficus"]
def read_projection():
    b=PATH.read_bytes()
    if hashlib.sha256(b).hexdigest()!=SHA:raise ValueError("named-link projection digest mismatch")
    result={}
    for l in b.decode().splitlines():
        name,g,x=l.split("\t")
        if name in result or not re.fullmatch(r"[A-Z][A-Za-z-]+ [a-z][a-z-]+",name) or g not in {"A","B"} or not re.fullmatch(r"[0-9]{10}",x):raise ValueError("invalid projected row")
        v=[(int(x[i]),int(x[i+1])) for i in range(0,10,2)]
        if any(n>NATIVE_N[j] or t>TRANS_N[j] for j,(n,t) in enumerate(v)):raise ValueError("bait count exceeds sampling frame")
        result[name]=(g,dict(zip(HOSTS,v)))
    assert len(result)==49 and sum(n+t>0 for _,h in result.values() for n,t in h.values())==160
    return result
def genus_annotation(path):
    # Same source sheet/row routing as frozen exact-binomial DB, separate
    # reference-backed genus annotation. Not an inferred species-level link.
    w=openpyxl.load_workbook(path,read_only=True,data_only=True)
    sh=[s for s in w.sheetnames if s.strip().lower()=="dataset"];assert len(sh)==1
    rows=w[sh[0]].values
    hdr=[orig.norm(v).lower() for v in next(rows)]
    hdr=["host genus" if v=="hostgenus" else v for v in hdr]
    req=["species","host genus","reference"]
    assert all(hdr.count(k)==1 for k in req)
    ix={k:hdr.index(k) for k in req}
    result=set()
    for r in rows:
        x={k:orig.norm(r[i]) if i<len(r) else "" for k,i in ix.items()}
        if x["species"] and x["reference"] and x["host genus"]=="Ficus":result.add(x["species"])
    w.close();return result
def category(host,known,ficus_annotation):
    if host in known:return CATS[0]
    if any(h.startswith("Ficus ") for h in known):return CATS[1]
    if ficus_annotation:return CATS[2]
    return CATS[3]
def summarize(rows):
    out={"positive_links":len(rows),"beetle_species":len({r["id"] for r in rows}),
         "by_category":{c:sum(r["category"]==c for r in rows) for c in CATS}}
    if rows:
        sp=collections.defaultdict(list)
        for r in rows:sp[r["id"]].append(r)
        out["species_equal_exact_fraction"]=mean(mean(r["category"]==CATS[0] for r in q) for q in sp.values())
        out["species_equal_ficus_supported_fraction"]=mean(mean(r["category"]!=CATS[3] for r in q) for q in sp.values())
        out["species_with_any_missing_exact_link"]=sum(any(r["category"]!=CATS[0] for r in q) for q in sp.values())
        out["species_with_no_ficus_annotation"]=sum(all(r["category"]==CATS[3] for r in q) for q in sp.values())
    return out
def test():
    read_projection()
    assert category("Ficus nodosa",{"Ficus nodosa"},True)==CATS[0]
    assert category("Ficus nodosa",{"Ficus pungens"},False)==CATS[1]
    assert category("Ficus nodosa",{"A a"},True)==CATS[2]
    assert category("Ficus nodosa",{"A a"},False)==CATS[3]
    r=[{"id":"1","category":CATS[0]},{"id":"1","category":CATS[1]},{"id":"2","category":CATS[3]}]
    q=summarize(r);assert q["positive_links"]==3 and q["species_equal_exact_fraction"]==.25 and q["species_with_any_missing_exact_link"]==2
    print("PASS exact local projection, scope categories, species-equal weighting")
def main():
    out={"status":"SOURCE_INTAKE","analysis_type":"positive_realized_ficus_host_link_coverage","old_scores_recomputed":False,"raw_individual_counts_exported":False}
    try:
        p=read_projection()
        _,z,f,md5=next(x for x in ZEN if x[0]=="2026 taxonomy")
        mapping,qa=taxonomy(download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5));out["taxonomy"]=qa
        groups=collections.defaultdict(list);unmatched=[];outside=[]
        for name,(g,v) in p.items():
            if name.split()[0] in PLATY:outside.append(name);continue
            s=mapping.get(bn(name))
            if s is None:unmatched.append(name);continue
            groups[s].append(name)
        collide={s:ns for s,ns in groups.items() if len(ns)!=1}
        resolved={s:ns[0] for s,ns in groups.items() if len(ns)==1}
        out["observed_scope"]={"named_rows":49,"all_named_positive_links":160,"out_of_scope_platypodinae":outside,"unresolved":unmatched,"accepted_id_collisions":collide,"unique_resolved_ids":len(resolved)}
        with tempfile.TemporaryDirectory() as td:
            d=pathlib.Path(td);old={};by=collections.defaultdict(list)
            for label,z,f,md5 in orig.HOSTS+[(NEW,RECORD,FILENAME,"f408498f5c4d68f794c3b59456b07624")]:
                fp=d/f;orig.download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",fp,md5=md5)
                links,keys,_=orig.read_links(fp,label)
                ann=genus_annotation(fp)
                if label==NEW:
                    ex,q=overlap_audit(old,keys);assert q["total_new_excluded_union"]==10
                    links={k:v for k,v in links.items() if k not in ex}
                else:old[label]=keys
                for k,h in links.items():
                    if bn(k) in mapping:by[mapping[bn(k)]].append((set(h),k in ann))
            uniq={s:v[0] for s,v in by.items() if len(v)==1};assert len(uniq)==2709
        missing=[];result=[];spinfo={}
        for s,name in sorted(resolved.items(),key=lambda x:x[1]):
            g,v=p[name]
            if s not in uniq:missing.append(name);continue
            h,ann=uniq[s];rr=[]
            for host,(n,t) in v.items():
                if n+t==0:continue
                r={"id":s,"name":name,"guild":g,"host":host,"category":category(host,h,ann),
                   "native_positive_baits":n,"transplant_positive_baits":t}
                result.append(r);rr.append(r)
            spinfo[name]={"recorded_binomial_repertoire_size":len(h),"recorded_ficus_binomials":len([x for x in h if x.startswith("Ficus ")]),
                "reference_backed_ficus_genus_annotation":ann,"observed_positive_links":len(rr),
                "by_category":dict(collections.Counter(r["category"] for r in rr))}
        out["unavailable_noncolliding_host_repertoire"]=missing
        out["primary_all_positive_links"]=summarize(result)
        out["repeated_positive_bait_links"]=summarize([r for r in result if r["native_positive_baits"]+r["transplant_positive_baits"]>=2])
        out["by_guild"]={g:summarize([r for r in result if r["guild"]==g]) for g in ["A","B"]}
        out["by_observed_context"]={
          "local_range_only":summarize([r for r in result if r["native_positive_baits"]>0 and r["transplant_positive_baits"]==0]),
          "transplant_only":summarize([r for r in result if r["native_positive_baits"]==0 and r["transplant_positive_baits"]>0]),
          "both":summarize([r for r in result if r["native_positive_baits"]>0 and r["transplant_positive_baits"]>0])}
        out["by_host"]={h:summarize([r for r in result if r["host"]==h]) for h in HOSTS}
        out["species_diagnostic"]=spinfo
        out["status"]="DESCRIPTIVE_REALIZED_HOST_COVERAGE_COMPLETE" if result else "NO_ELIGIBLE_LINKS"
    except Exception as e:out["status"]="SOURCE_OR_SCHEMA_STOP";out["reason"]=type(e).__name__+": "+str(e)[:700]
    pathlib.Path("weiss_realized_host_coverage_receipt.json").write_text(json.dumps(out,indent=2,sort_keys=True))
    print(json.dumps(out,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
