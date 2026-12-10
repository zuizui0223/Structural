#!/usr/bin/env python3
"""Separate WCVP synonym sensitivity of consumed Weiss positive-host coverage."""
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
def route_plants(n,wanted):
    # WCVP v16 author data dictionary: accepted_plant_name_id is the
    # accepted taxon ID; accepted IDs self-route. Only species-rank
    # Accepted or Synonym with an explicit unique accepted species target.
    cols=["plant_name_id","accepted_plant_name_id","taxon_name","taxon_rank","taxon_status","genus"]
    if not set(cols)<=set(n.columns):raise ValueError("WCVP name schema drift")
    sub=n.loc[n.taxon_rank.astype(str).str.casefold().eq("species"),cols].fillna("")
    accepted=sub.loc[sub.taxon_status.astype(str).str.casefold().eq("accepted")]
    assert not accepted.plant_name_id.duplicated().any()
    dest={str(r.plant_name_id):(str(r.taxon_name),str(r.genus)) for r in accepted.itertuples(index=False) if str(r.plant_name_id)==str(r.accepted_plant_name_id)}
    selected=sub.loc[sub.taxon_name.isin(wanted)]
    routes={};audit={}
    for name,g in selected.groupby("taxon_name",sort=True):
        ids=set();bad=False
        for r in g.itertuples(index=False):
            st=str(r.taxon_status).casefold()
            k=str(r.accepted_plant_name_id)
            if st not in {"accepted","synonym"} or k not in dest:
                bad=True
            else:ids.add(k)
        if not bad and len(ids)==1:
            k=next(iter(ids));routes[name]=k
            audit[name]={"route":"unique_species","accepted_name":dest[k][0],"accepted_genus":dest[k][1]}
        else:audit[name]={"route":"ambiguous_or_unresolved","source_rows":len(g),"candidate_accepted_count":len(ids)}
    for name in wanted-set(audit):audit[name]={"route":"no_species_rank_name"}
    return routes,dest,audit

def test_routes():
    import pandas as pd
    n=pd.DataFrame([["1","1","Ficus a","Species","Accepted","Ficus"],["2","1","Ficus b","Species","Synonym","Ficus"],
      ["3","3","Ficus c","Species","Accepted","Ficus"],["4","3","Ficus b","Species","Synonym","Ficus"],
      ["5","1","Other d","Species","Synonym","Other"],["6","1","Ficus a var. z","Variety","Synonym","Ficus"]],
      columns=["plant_name_id","accepted_plant_name_id","taxon_name","taxon_rank","taxon_status","genus"])
    r,d,a=route_plants(n,{"Ficus a","Ficus b","Other d","Ficus a var. z","Ficus e"})
    assert r=={"Ficus a":"1","Other d":"1"} and a["Ficus b"]["route"]=="ambiguous_or_unresolved"
    assert a["Ficus a var. z"]["route"]=="no_species_rank_name"
    print("PASS WCVP explicit synonym target, ambiguous name and infraspecific exclusion")

def sensitivity(result,uniq):
    import pyreadr
    wanted=set(HOSTS).union(*(uniq[r["id"]][0] for r in result))
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td)/"wcvp_names.rda";size,sha=orig.WCVP["wcvp_names.rda"]
        receipt=orig.download(f"https://raw.githubusercontent.com/matildabrown/rWCVPdata/{orig.WCVP_COMMIT}/data/wcvp_names.rda",p,git_sha=sha,size=size)
        n=pyreadr.read_r(str(p))["wcvp_names"]
        routes,dest,audit=route_plants(n,wanted)
    out={"name_source":receipt,"offered_host_routes":{h:audit[h] for h in HOSTS},
        "all_unique_literal_reference_and_offered_names":len(wanted),
        "names_unique_species_routed":len(routes),"name_route_vocab":dict(collections.Counter(x["route"] for x in audit.values()))}
    rows=[];unresolved_offered=[];bysp={}
    for r in result:
        s=r["id"];host=r["host"];h,ann=uniq[s]
        if host not in routes:
            unresolved_offered.append(r);continue
        ids={routes[x] for x in h if x in routes};k=routes[host];g=dest[k][1]
        c="accepted_species_match" if k in ids else "accepted_congeneric_species" if any(dest[v][1]==g for v in ids) else "literal_ficus_genus_annotation" if g=="Ficus" and (ann or any(x.startswith("Ficus ") for x in h)) else "no_recovered_genus_support"
        x=dict(r,canonical_category=c,reference_names=len(h),routed_reference_names=sum(v in routes for v in h))
        rows.append(x)
        bysp[r["name"]]={"reference_names":len(h),"unique_species_routed_names":x["routed_reference_names"]}
    def stats(rr):
        return {"links":len(rr),"species":len({x["id"] for x in rr}),
            "categories":dict(collections.Counter(x["canonical_category"] for x in rr)),
            "recovered_exact":sum(x["canonical_category"]=="accepted_species_match" for x in rr),
            "no_recovered_genus":sum(x["canonical_category"]=="no_recovered_genus_support" for x in rr)}
    out["unresolved_offered_links"]=len(unresolved_offered)
    out["canonical_audit"]=stats(rows)
    out["repeated_bait_audit"]=stats([r for r in rows if r["native_positive_baits"]+r["transplant_positive_baits"]>=2])
    out["by_observed_host"]={h:stats([r for r in rows if r["host"]==h]) for h in HOSTS}
    out["reference_coverage_by_beetle"]=bysp
    out["new_exact_matches"]=[{"beetle":r["name"],"offered_host":r["host"],"accepted_host":dest[routes[r["host"]]][0],"reference_aliases":sorted(h for h in uniq[r["id"]][0] if routes.get(h)==routes[r["host"]])} for r in rows if r["canonical_category"]=="accepted_species_match"]
    return out

def main():
    out={"status":"SOURCE_INTAKE","analysis_type":"separate_WCVP_synonym_sensitivity","old_scores_recomputed":False,"raw_individual_counts_exported":False}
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
        assert len(result)==89 and len(spinfo)==25 and dict(collections.Counter(r["category"] for r in result))=={"other_ficus_binomial":40,"ficus_genus_record_only":16,"no_recorded_ficus":33}
        out["synonym_sensitivity"]=sensitivity(result,uniq)
        out["status"]="DESCRIPTIVE_SYNONYM_SENSITIVITY_COMPLETE"
    except Exception as e:out["status"]="SOURCE_OR_SCHEMA_STOP";out["reason"]=type(e).__name__+": "+str(e)[:700]
    pathlib.Path("weiss_plant_synonym_audit_receipt.json").write_text(json.dumps(out,indent=2,sort_keys=True))
    print(json.dumps(out,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test();test_routes()
    else:main()
