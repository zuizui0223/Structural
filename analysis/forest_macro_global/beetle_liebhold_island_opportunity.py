#!/usr/bin/env python3
"""Established alien bark beetle regional overlap, island vs continental proxies."""
import collections,hashlib,json,pathlib,re,sys,tempfile,urllib.parse
from statistics import mean
import global_host_portfolio as orig
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit
from beetle_taxonomy_regional_overlap import taxonomy,bn
from beetle_distribution_source_admission import ZEN,download
from beetle_regional_introduced_host_opportunity import opportunity
DIR=pathlib.Path(__file__).resolve().parent
REGIONS=["Australia","Europe","Galapagos","Hawaii","Japan","Korea","New Zealand","North America","Ogasawara","Okinawa"]
ISLAND={"Galapagos","Hawaii","New Zealand","Ogasawara","Okinawa"}
CONT={"Australia","Europe","North America"}
# Explicit coarse botanical domains, not exact administrative polygons.
L3={"Galapagos":{"GAL"},"Hawaii":{"HAW"},"Ogasawara":{"OGA"},"Okinawa":{"NNS"},
    "Australia":{"NSW","NTA","QLD","SOA","TAS","VIC","WAU"}}
L2={"Europe":set(range(10,15)),"North America":set(range(70,79)),"New Zealand":{51}}
EXPECTED=dict(zip(REGIONS,[86,79,20,94,30,13,56,228,9,21]))
def read_projection():
    b=(DIR/"liebhold_2021_curculionidae_region_projection.txt").read_bytes()
    if hashlib.sha256(b).hexdigest()!="c41cbd229cf63b810b5bf74d52f9de883054976f7353d93a80d6536c37e5306a":raise ValueError("projection digest mismatch")
    names={}
    for line in b.decode().splitlines():
        g,fields=line.split(" ")
        for pair in fields.split(","):
            epithet,codes=pair.split("=");name=g+" "+epithet
            if name in names or not re.fullmatch(r"[A-Z][A-Za-z-]+ [a-z][a-z-]+",name) or not re.fullmatch(r"[0-9]+",codes) or len(set(codes))!=len(codes):raise ValueError("projection invalid")
            names[name]={REGIONS[int(c)] for c in codes}
    assert len(names)==422 and sum(map(len,names.values()))==636
    assert dict(collections.Counter(x for v in names.values() for x in v))==EXPECTED
    return names
def describe(cells,islands,continents):
    pairs=[]
    for s,rr in cells.items():
        a=[x for k,x in rr.items() if k in islands];b=[x for k,x in rr.items() if k in continents]
        if not a or not b:continue
        def av(seq):
            v={k:mean(x[k] for x in seq) for k in ["added","native","total","only_added","no_known"]}
            z=[x["added"]/x["total"] for x in seq if x["total"]>0]
            v["introduced_share_available"]=mean(z) if z else None
            return v
        pairs.append((s,av(a),av(b),set(rr)&islands,set(rr)&continents))
    result={"paired_species":len(pairs),"island_regions_used":sorted(set().union(*(x[3] for x in pairs))) if pairs else [],
            "continent_regions_used":sorted(set().union(*(x[4] for x in pairs))) if pairs else []}
    if not pairs:return result
    for label,i in [("island",1),("continent",2)]:
        result[label]={k:mean(x[i][k] for x in pairs) for k in ["native","added","total","only_added","no_known"]}
        result[label]["species_with_any_only_added_domain"]=sum(x[i]["only_added"]>0 for x in pairs)
    ds=[x[1]["added"]-x[2]["added"] for x in pairs]
    result.update(delta_added=mean(ds),positive=sum(d>1e-12 for d in ds),negative=sum(d< -1e-12 for d in ds),tied=sum(abs(d)<=1e-12 for d in ds))
    q=[x for x in pairs if x[1]["introduced_share_available"] is not None and x[2]["introduced_share_available"] is not None]
    result["conditional_share_available"]={"paired_species":len(q)}
    if q:
        di=[x[1]["introduced_share_available"]-x[2]["introduced_share_available"] for x in q]
        result["conditional_share_available"].update(island=mean(x[1]["introduced_share_available"] for x in q),continent=mean(x[2]["introduced_share_available"] for x in q),delta=mean(di),positive=sum(v>1e-12 for v in di),negative=sum(v< -1e-12 for v in di),tied=sum(abs(v)<=1e-12 for v in di))
    return result
def test():
    assert len(read_projection())==422
    h=set("abcd");cells={"a":{"Hawaii":opportunity(h,{"a"},{"b","c"}),"North America":opportunity(h,{"a","b","c"},{"d"})},"b":{"Hawaii":opportunity(h,set(),set()),"North America":opportunity(h,{"a"},{"d"})}}
    q=describe(cells,ISLAND,CONT)
    assert q["paired_species"]==2 and q["conditional_share_available"]["paired_species"]==1
    assert abs(q["conditional_share_available"]["delta"]-(2/3-1/4))<1e-12
    print("PASS projection digest/region counts, paired denominator and zero-overlap exclusion")
def main():
    import pandas as pd,pyreadr
    report={"status":"SOURCE_INTAKE","old_scores_recomputed":False,"input":"publisher-authenticated user supplied CC0 workbook; Curculionidae name-region projection only"}
    try:
        names=read_projection()
        _,z,f,md5=next(x for x in ZEN if x[0]=="2026 taxonomy")
        mapping,qa=taxonomy(download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5))
        report["taxonomy"]=qa
        regs=collections.defaultdict(set);raw_by_id=collections.defaultdict(set)
        for name,rr in names.items():
            s=mapping.get(bn(name))
            if s:regs[s]|=rr;raw_by_id[s].add(name)
        report["checklist_support"]={"mapped_accepted_ids":len(regs),"mapped_literal_names":sum(map(len,raw_by_id.values())),"multiple_literal_names_same_id":sum(len(x)>1 for x in raw_by_id.values()),"by_region":dict(collections.Counter(k for rr in regs.values() for k in rr))}
        report["checklist_support"]["both_domain_types"]=sum(bool(rr&ISLAND) and bool(rr&CONT) for rr in regs.values())
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);old={};by=collections.defaultdict(list)
            for label,z,f,md5 in orig.HOSTS+[(NEW,RECORD,FILENAME,"f408498f5c4d68f794c3b59456b07624")]:
                fp=p/f;orig.download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",fp,md5=md5)
                links,keys,_=orig.read_links(fp,label)
                if label==NEW:
                    ex,q=overlap_audit(old,keys);assert q["total_new_excluded_union"]==10
                    links={k:v for k,v in links.items() if k not in ex}
                else:old[label]=keys
                for k,h in links.items():
                    if bn(k) in mapping:by[mapping[bn(k)]].append(set(h))
            uniq={s:h[0] for s,h in by.items() if len(h)==1};assert len(uniq)==2709
            ids={s for s in set(uniq)&set(regs) if regs[s]&(ISLAND|CONT)}
            report["host_name_support"]={"any_domain":len(ids),"both_domain_types":sum(bool(regs[s]&ISLAND) and bool(regs[s]&CONT) for s in ids)}
            if not ids:raise ValueError("no host matched IDs")
            wanted=set().union(*(uniq[s] for s in ids))
            for f,(size,sha) in orig.WCVP.items():
                orig.download(f"https://raw.githubusercontent.com/matildabrown/rWCVPdata/{orig.WCVP_COMMIT}/data/{f}",p/f,git_sha=sha,size=size)
            n=pyreadr.read_r(str(p/"wcvp_names.rda"))["wcvp_names"]
            d=pyreadr.read_r(str(p/"wcvp_distributions.rda"))["wcvp_distributions"]
            n=n.loc[n.taxon_name.isin(wanted)&n.taxon_rank.astype(str).str.lower().eq("species")&n.taxon_status.astype(str).str.lower().eq("accepted")].copy()
            n=n.loc[~n.taxon_name.isin(set(n.loc[n.taxon_name.duplicated(False),"taxon_name"]))]
            n=n.loc[n.lifeform_description.fillna("").astype(str).str.contains(r"\btree\b",case=False,regex=True)]
            assert not n.plant_name_id.duplicated().any()
            d=d.loc[d.plant_name_id.isin(n.plant_name_id),["plant_name_id","region_code_l2","area_code_l3","introduced","extinct","location_doubtful"]].copy()
            for k in ["introduced","extinct","location_doubtful"]:
                x=pd.to_numeric(d[k],errors="coerce");assert x.notna().all() and set(x.unique())<={0,1};d[k]=x
            d=d.loc[d.extinct.eq(0)&d.location_doubtful.eq(0)&d.area_code_l3.astype(str).str.fullmatch(r"[A-Z0-9]{3}")].copy()
            d["l2"]=pd.to_numeric(d.region_code_l2,errors="coerce");assert d.l2.notna().all()
            m=d.merge(n[["plant_name_id","taxon_name"]],on="plant_name_id",validate="many_to_one")
            native_global=set(m.loc[m.introduced.eq(0),"taxon_name"])
            plants={};used={}
            for k in sorted(ISLAND|CONT):
                sub=m.loc[m.area_code_l3.isin(L3[k])] if k in L3 else m.loc[m.l2.isin(L2[k])]
                if k=="North America":sub=sub.loc[~sub.area_code_l3.isin({"GNL","SPM"})]
                used[k]=set(sub.area_code_l3)
                if not used[k]:raise ValueError("zero matched botanical support for "+k)
                plants[k]=(set(sub.loc[sub.introduced.eq(0),"taxon_name"]),set(sub.loc[sub.introduced.eq(1),"taxon_name"]))
            assert sum(map(len,used.values()))==len(set().union(*used.values()))
            eligible={s:uniq[s]&native_global for s in ids if uniq[s]&native_global and len(uniq[s]&native_global)/len(uniq[s])>=.8}
            report["plant_support"]={"mapped_native_somewhere_tree_names":len(native_global),"eligible_ids":len(eligible),"domain_codes_with_host_records":{k:sorted(v) for k,v in used.items()}}
            cells={s:{k:opportunity(h,*plants[k]) for k in sorted(regs[s]&(ISLAND|CONT))} for s,h in sorted(eligible.items())}
            report["region_descriptive"]={k:{"n":len(q),**{j:mean(x[j] for x in q) for j in ["native","added","total","only_added","no_known"]}} for k in sorted(ISLAND|CONT) if (q:=[rr[k] for rr in cells.values() if k in rr])}
            main=describe(cells,ISLAND,CONT)
            report["primary_same_species"]=main
            report["leave_one_region_out"]={k:describe(cells,ISLAND-{k},CONT-{k}) for k in sorted(ISLAND|CONT)}
            report["status"]="DESCRIPTIVE_ISLAND_CONTRAST_COMPLETE" if main["paired_species"]>=10 and len(main["island_regions_used"])>=3 and len(main["continent_regions_used"])>=2 else "LIMITED_PAIR_SUPPORT"
    except Exception as e:report["status"]="SOURCE_OR_SCHEMA_STOP";report["reason"]=type(e).__name__+": "+str(e)[:800]
    pathlib.Path("liebhold_island_opportunity_receipt.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
