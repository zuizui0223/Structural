#!/usr/bin/env python3
"""External positive host-association audit against fixed documented host lists."""
import collections,csv,hashlib,io,json,pathlib,re,tempfile,urllib.parse,sys
import global_host_portfolio as orig
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit
from beetle_taxonomy_regional_overlap import taxonomy,bn
from beetle_distribution_source_admission import ZEN,download
from beetle_liebhold_island_opportunity import read_projection
from beetle_ohia_emergence_source_audit import item,fetch

FILES={
 "design":("67d3177cd34e1acf3979ceed","ROD tree description.csv",27,"c743a7dc579eb7304804f739b378075bd50d1aa7a6a7690cf158b74beeaecf78"),
 "gallery":("67d3137dd34e1acf3979cebc","ROD beetles in boring dust traps.csv",183,"dd60fb1dfac424c1408e4e9f8edd5f1f40bc840dd486d3bdde667f6327746ae1"),
 "kauai":("655808bdd34ee4b6e05c642f","Kauai_Reared_Beetles.csv",25,"eafe2298c308a302de8f6b20b2fe3c909edd30591ba54c5f3663fd8001122069"),
 "tarping":("673b93f4d34e689449dca891","HVNP_RearedBeetles.csv",510,"0e5404652300ca369be1c560852eb1a90dbf4b3e2396fef0c56d53d1401a6e7b")}
KAUAI={"X.perforans":"Xyleborus perforans","X.ferrugineus":"Xyleborus ferrugineus","Xi.saxesenii":"Xyleborinus saxesenii","Xa.crassiusculus":"Xylosandrus crassiusculus","X.affinis":"Xyleborus affinis","C.externedentatus":"Crossotarsus externedentatus"}
GALLERY={"Xyleborus ferrugineus","Xyleborinus saxesenii","Xyleborus simillimus"}
OHIA="Metrosideros polymorpha"
def rows(label):
    k,name,n,sha=FILES[label]
    fs=[x for x in item(k).get("files",[]) if x.get("name")==name]
    if len(fs)!=1:raise ValueError("source manifest file changed "+label)
    b=fetch(fs[0].get("downloadUri") or fs[0].get("url"))
    if hashlib.sha256(b).hexdigest()!=sha:raise ValueError("source digest changed "+label)
    rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig")));rr=list(rd)
    if len(rr)!=n or any(None in r for r in rr):raise ValueError("source row grain drift "+label)
    return rr
def count(s):
    x=str(s).strip()
    if x in {"","NA","n/a","NaN"}:return None
    if not re.fullmatch(r"[0-9]+(?:\.0+)?",x):raise ValueError("noninteger count field")
    return int(float(x))
def aggregate_wide(rr,cols,unit):
    out={}
    for col,name in cols.items():
        vals=[(unit(r),count(r[col])) for r in rr]
        out[name]={"positive_records":sum(v is not None and v>0 for _,v in vals),"count_total_recorded":sum(v for _,v in vals if v is not None),
            "positive_units":len({k for k,v in vals if v is not None and v>0}),"missing_count_records":sum(v is None for _,v in vals)}
    return out
def host_category(h):
    if h is None:return "no_noncolliding_binomial_host_repertoire"
    if OHIA in h:return "exact_ohia_species"
    if any(x.startswith("Metrosideros ") for x in h):return "congeneric_only"
    return "neither_exact_species_nor_congeneric_binomial"
def test():
    assert host_category({OHIA})=="exact_ohia_species"
    assert host_category({"Metrosideros excelsa"})=="congeneric_only"
    assert host_category({"Pinus sylvestris"})=="neither_exact_species_nor_congeneric_binomial"
    assert host_category(None)=="no_noncolliding_binomial_host_repertoire"
    assert count("NA") is None and count("0")==0 and count("1.0")==1
    q=aggregate_wide([{"b":"1","x":"2"},{"b":"1","x":"1"},{"b":"2","x":"NA"}],{"x":"A a"},lambda r:r["b"])["A a"]
    assert q=={"positive_records":2,"count_total_recorded":3,"positive_units":1,"missing_count_records":1}
    print("PASS count/unknown, distinct unit, host category rules")
def main():
    import pandas as pd,pyreadr
    report={"status":"SOURCE_INTAKE","analysis_type":"native_ohia_positive_host_association_audit","original_island_scores_recomputed":False,"raw_rows_exported":False}
    try:
        design=rows("design");gallery=rows("gallery");kauai=rows("kauai");tarping=rows("tarping")
        des={(r["Site"],r["Tree number"]):r["Treatment type"] for r in design}
        if len(des)!=27 or collections.Counter((r["Site"],r["Treatment type"]) for r in design)!=collections.Counter({(s,t):n for s in ["KMR","OLA","WAI"] for t,n in [("inoculated",6),("control",3)]}):raise ValueError("tree assignment identity gate")
        ku=lambda r:(r["Site"],r["Bolt.Name"],r["Start_Date"],r["End_Date"])
        if len({ku(r) for r in kauai})!=25:raise ValueError("duplicate Kauai source sample key")
        ka=aggregate_wide(kauai,KAUAI,ku)
        if any(r["Beetle species"] not in GALLERY for r in gallery):raise ValueError("unresolved gallery taxon")
        if any((r["Site"],r["Tree number"]) not in des for r in gallery):raise ValueError("unmatched gallery tree")
        gl={}
        for n in sorted(GALLERY):
            v=[(r,count(r["Number of beetles"])) for r in gallery if r["Beetle species"]==n]
            gl[n]={"positive_records":sum(x is not None and x>0 for r,x in v),"count_total_recorded":sum(x for r,x in v if x is not None),
                "positive_tree_keys":len({(r["Site"],r["Tree number"]) for r,x in v if x is not None and x>0}),
                "positive_gallery_trap_keys":len({(r["Site"],r["Tree number"],r["BDT number"]) for r,x in v if x is not None and x>0}),
                "missing_count_records":sum(x is None for r,x in v),
                "positive_treatment_values":sorted({des[r["Site"],r["Tree number"]] for r,x in v if x is not None and x>0})}
        ta=aggregate_wide(tarping,{"Xyleborus.simillimus":"Xyleborus simillimus"},lambda r:(r["SampleID"],r["TimePeriod"],r["Treatment"],r["DateBoltRmvd"]))
        report["source_qa"]={"design_trees":len(des),"kauai_records":len(kauai),"kauai_source_sample_keys":len({ku(r) for r in kauai}),"kauai_site_count":len({r["Site"] for r in kauai}),
            "gallery_records":len(gallery),"gallery_tree_keys":len({(r["Site"],r["Tree number"]) for r in gallery}),
            "tarping_records":len(tarping),"tarping_sample_period_keys":len({(r["SampleID"],r["TimePeriod"],r["Treatment"],r["DateBoltRmvd"]) for r in tarping})}
        report["positive_host_evidence"]={"kauai_direct_rearing":ka,"hawaii_gallery_emergence":gl,"hawaii_tarping_endemic_rearing":ta}
        observed={n for d in [ka,gl,ta] for n,v in d.items() if v["positive_records"]>0}
        # Primary denominator is Scolytinae observed in Kauai rearing; Crossotarsus
        # belongs to Platypodinae and is outside the four-host-workbook scope.
        _,z,f,md5=next(x for x in ZEN if x[0]=="2026 taxonomy")
        mapping,qa=taxonomy(download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5));report["taxonomy"]=qa
        alien_hawaii={mapping[bn(n)] for n,regs in read_projection().items() if "Hawaii" in regs and bn(n) in mapping}
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);old={};by=collections.defaultdict(list)
            for label,z,f,md5 in orig.HOSTS+[(NEW,RECORD,FILENAME,"f408498f5c4d68f794c3b59456b07624")]:
                fp=p/f;orig.download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",fp,md5=md5)
                links,keys,_=orig.read_links(fp,label)
                if label==NEW:
                    ex,a=overlap_audit(old,keys);assert a["total_new_excluded_union"]==10
                    links={k:v for k,v in links.items() if k not in ex}
                else:old[label]=keys
                for name,h in links.items():
                    if bn(name) in mapping:by[mapping[bn(name)]].append(set(h))
            uniq={s:v[0] for s,v in by.items() if len(v)==1};assert len(uniq)==2709
            wanted={OHIA}
            for n in observed:
                k=mapping.get(bn(n))
                if k in uniq:wanted.update(uniq[k])
            for f,(size,sha) in orig.WCVP.items():
                orig.download(f"https://raw.githubusercontent.com/matildabrown/rWCVPdata/{orig.WCVP_COMMIT}/data/{f}",p/f,git_sha=sha,size=size)
            n=pyreadr.read_r(str(p/"wcvp_names.rda"))["wcvp_names"]
            d=pyreadr.read_r(str(p/"wcvp_distributions.rda"))["wcvp_distributions"]
            n=n.loc[n.taxon_name.isin(wanted)&n.taxon_rank.astype(str).str.lower().eq("species")&n.taxon_status.astype(str).str.lower().eq("accepted")].copy()
            n=n.loc[~n.taxon_name.isin(set(n.loc[n.taxon_name.duplicated(False),"taxon_name"]))]
            n=n.loc[n.lifeform_description.fillna("").astype(str).str.contains(r"\btree\b",case=False,regex=True)]
            assert not n.plant_name_id.duplicated().any()
            d=d.loc[d.plant_name_id.isin(n.plant_name_id),["plant_name_id","area_code_l3","introduced","extinct","location_doubtful"]].copy()
            for k in ["introduced","extinct","location_doubtful"]:
                v=pd.to_numeric(d[k],errors="coerce");assert v.notna().all() and set(v.unique())<={0,1};d[k]=v
            d=d.loc[d.extinct.eq(0)&d.location_doubtful.eq(0)&d.area_code_l3.astype(str).str.fullmatch(r"[A-Z0-9]{3}")]
            m=d.merge(n[["plant_name_id","taxon_name"]],on="plant_name_id",validate="many_to_one")
            global_native=set(m.loc[m.introduced.eq(0),"taxon_name"])
            sub=m.loc[m.area_code_l3.eq("HAW")];native=set(sub.loc[sub.introduced.eq(0),"taxon_name"]);added=set(sub.loc[sub.introduced.eq(1),"taxon_name"])-native
            if OHIA not in native:raise ValueError("native ohia WCVP exact host status mismatch")
            out={}
            for name in sorted(observed):
                k=mapping.get(bn(name));h=uniq.get(k)
                scope="excluded_Platypodinae" if name=="Crossotarsus externedentatus" else "Scolytinae"
                status="Hawaii_endemic_author_metadata" if name=="Xyleborus simillimus" else "established_alien_Hawaii_2021_checklist" if k in alien_hawaii else "origin_unverified_in_frozen_checklist"
                q={"scope":scope,"origin_evidence":status,"accepted_id_resolved":k is not None,
                   "recorded_host_category":host_category(h),"in_kauai_direct_positive":ka.get(name,{}).get("positive_records",0)>0,
                   "in_hawaii_gallery_positive":gl.get(name,{}).get("positive_records",0)>0,"in_tarping_direct_positive":ta.get(name,{}).get("positive_records",0)>0}
                if h is not None:
                    hh=h&global_native
                    q.update(recorded_exact_binomial_hosts=len(h),mapped_tree_hosts=len(hh),host_coverage=len(hh)/len(h),eligible_ge80=bool(hh) and len(hh)/len(h)>=.8,
                             exact_ohia_in_mapped_repertoire=OHIA in hh,known_native_HAW_hosts=len(hh&native),known_added_only_HAW_hosts=len(hh&added))
                out[name]=q
            primary={n:q for n,q in out.items() if q["scope"]=="Scolytinae" and q["in_kauai_direct_positive"]}
            eligible={n:q for n,q in primary.items() if q.get("eligible_ge80")}
            report["species_host_coverage"]=out
            report["primary_kauai_direct_rearing"]={"positive_scolytinae_species":len(primary),"accepted_id_resolved":sum(q["accepted_id_resolved"] for q in primary.values()),"host_repertoire_eligible":len(eligible),
               "host_category_all_positive_species":dict(collections.Counter(q["recorded_host_category"] for q in primary.values())),
               "eligible_exact_ohia_missing":sum(not q["exact_ohia_in_mapped_repertoire"] for q in eligible.values()),
               "eligible_zero_known_native_HAW_hosts":sum(q["known_native_HAW_hosts"]==0 for q in eligible.values()),
               "eligible_established_aliens_by_checklist":sum(q["origin_evidence"]=="established_alien_Hawaii_2021_checklist" for q in eligible.values())}
            report["status"]="DIRECT_HOST_COVERAGE_DESCRIPTIVE_COMPLETE"
    except Exception as e:report["status"]="SOURCE_OR_SCHEMA_STOP";report["reason"]=type(e).__name__+": "+str(e)[:700]
    pathlib.Path("ohia_realized_host_check_receipt.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
