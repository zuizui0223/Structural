#!/usr/bin/env python3
"""Separate exploratory native tree genus representation diagnostic; no causal claim."""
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
def flora(n,i):
    # Native priority: tree documented native in any part of a proxy domain
    # is not introduced-only even if introduced in another part.
    a=set(n)|set(i); x=set(i)-set(n)
    if not a:raise ValueError("empty tree flora")
    T=collections.Counter(p.split(" ")[0] for p in a)
    I=collections.Counter(p.split(" ")[0] for p in x)
    return a,x,T,I,len(x)/len(a)

def genus(p): return p.split(" ")[0]

TERMS=["native_host","added_no_native_tree_genus","added_native_genus_no_known_native_host","added_genus_with_known_native_host"]
EXTRA=["added_share","background_added_no_native_tree_genus","novel_genus_excess_over_flora"]
def partition(h,F):
    a,x,_,_,_=F
    native=a-x
    native_g={genus(p) for p in native}
    available=set(h)&a
    if not available:return None
    native_h=available&native
    introduced_h=available&x
    native_h_g={genus(p) for p in native_h}
    counts=[len(native_h),0,0,0]
    for p in introduced_h:
        g=genus(p)
        if g not in native_g:counts[1]+=1
        elif g not in native_h_g:counts[2]+=1
        else:counts[3]+=1
    H=len(available)
    assert sum(counts)==H and sum(counts[1:])==len(introduced_h)
    ans=dict(zip(TERMS,[v/H for v in counts]))
    ans["added_share"]=len(introduced_h)/H
    ans["background_added_no_native_tree_genus"]=sum(genus(p) not in native_g for p in x)/len(a)
    ans["novel_genus_excess_over_flora"]=ans[TERMS[1]]-ans["background_added_no_native_tree_genus"]
    ans["available_hosts"]=H
    ans["global_known_hosts"]=len(h)
    ans["novel_genus_global_fraction"]=counts[1]/len(h)
    ans["novel_genus_share_among_added"]=counts[1]/len(introduced_h) if introduced_h else None
    assert abs(sum(ans[k] for k in TERMS)-1)<1e-12
    return ans

def compare(cells,islands,continents):
    keys=TERMS+EXTRA+["novel_genus_global_fraction"]
    sides=[[],[]];ds=[];used=[set(),set()];has=[0,0];aux=[[],[]]
    for sp,rr in cells.items():
        a=[(k,v) for k,v in rr.items() if k in islands and v is not None]
        b=[(k,v) for k,v in rr.items() if k in continents and v is not None]
        if not a or not b:continue
        for j,rows in enumerate([a,b]):
            used[j].update(k for k,v in rows)
            has[j]+=any(v[TERMS[1]]>0 for _,v in rows)
        a,b=[{k:mean(v[k] for _,v in rows) for k in keys} for rows in [a,b]]
        sides[0].append(a);sides[1].append(b)
        ds.append({k:a[k]-b[k] for k in keys})
    out={"paired_species":len(ds),"island_regions_used":sorted(used[0]),"continent_regions_used":sorted(used[1]),
        "species_with_any_region_novel_genus_host":{"island":has[0],"continent":has[1]}}
    if not ds:return out
    for j,label in enumerate(["island","continent"]):out[label]={k:mean(v[k] for v in sides[j]) for k in keys}
    out["delta"]={k:mean(v[k] for v in ds) for k in keys}
    out["signs"]={k:{"positive":sum(d[k]>1e-12 for d in ds),"negative":sum(d[k]<-1e-12 for d in ds),"tied":sum(abs(d[k])<=1e-12 for d in ds)} for k in [TERMS[1],"novel_genus_excess_over_flora"]}
    assert abs(sum(out["delta"][k] for k in TERMS))<1e-12
    return out
def test():
    assert len(read_projection())==422
    F=flora({"A a","B b","D a"},{"A a","A c","B c","C a","E a"})
    h={"A a","A c","B c","C a","Z a"}
    v=partition(h,F)
    assert [v[k] for k in TERMS]==[.25]*4
    assert v["novel_genus_global_fraction"]==.2
    assert v["novel_genus_share_among_added"]==1/3
    assert partition({"Z a"},F) is None
    assert partition({"A a"},F)["novel_genus_share_among_added"] is None
    q=compare({"x":{"Hawaii":v,"North America":v},"y":{"Hawaii":None,"Europe":v}},ISLAND,CONT)
    assert q["paired_species"]==1 and max(map(abs,q["delta"].values()))<1e-12
    print("PASS four mutually exclusive host-supply classes, native priority, positive-host pairing, structural zeros")
def main():
    import pandas as pd,pyreadr
    report={"status":"SOURCE_INTAKE","analysis_type":"post_outcome_host_genus_supply_partition","original_island_result_readjudicated":False,"raw_rows_exported":False}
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
            n=n.loc[n.taxon_name.astype(str).str.fullmatch(r"[A-Z][A-Za-z-]+ [a-z][a-z-]+")&n.taxon_rank.astype(str).str.lower().eq("species")&n.taxon_status.astype(str).str.lower().eq("accepted"),["plant_name_id","taxon_name","lifeform_description"]].copy()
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
            plants={};used={};support={}
            # Restrict full regional flora to the same accepted, native-somewhere
            # exact binomial tree universe used for the host repertoire.
            m=m.loc[m.taxon_name.isin(native_global)]
            for k in sorted(ISLAND|CONT):
                sub=m.loc[m.area_code_l3.isin(L3[k])] if k in L3 else m.loc[m.l2.isin(L2[k])]
                if k=="North America":sub=sub.loc[~sub.area_code_l3.isin({"GNL","SPM"})]
                used[k]=set(sub.area_code_l3)
                F=flora(set(sub.loc[sub.introduced.eq(0),"taxon_name"]),set(sub.loc[sub.introduced.eq(1),"taxon_name"]))
                plants[k]=F
                support[k]={"available_tree_species":len(F[0]),"introduced_only_tree_species":len(F[1]),"introduced_share":F[-1],"genera":len(F[2])}
            assert sum(map(len,used.values()))==len(set().union(*used.values()))
            eligible={s:uniq[s]&native_global for s in ids if uniq[s]&native_global and len(uniq[s]&native_global)/len(uniq[s])>=.8}
            assert len(ids)==108 and len(eligible)==83 and len(native_global&wanted)==1624
            report["plant_support"]={"full_tree_universe":len(native_global),"matched_host_names":len(native_global&wanted),
                "eligible_ids":len(eligible),"region_flora":support,"domain_codes":{k:sorted(v) for k,v in used.items()}}
            cells={s:{k:partition(h,plants[k]) for k in sorted(regs[s]&(ISLAND|CONT))} for s,h in sorted(eligible.items())}
            report["all_species_region_records"]=sum(map(len,cells.values()))
            report["zero_known_host_records"]=sum(v is None for rr in cells.values() for v in rr.values())
            assert report["all_species_region_records"]==142 and report["zero_known_host_records"]==8
            report["regional_diagnostic"]={}
            for k in sorted(ISLAND|CONT):
                vs=[rr[k] for rr in cells.values() if k in rr and rr[k] is not None]
                if not vs:continue
                report["regional_diagnostic"][k]={"positive_host_records":len(vs),"any_novel_genus_host_records":sum(v[TERMS[1]]>0 for v in vs),
                    **{t:mean(v[t] for v in vs) for t in TERMS+EXTRA}}
            main=compare(cells,ISLAND,CONT)
            assert main["paired_species"]==23 and abs(main["delta"]["added_share"]-.3035934005015773)<1e-12
            report["paired_supply_partition"]=main
            report["leave_one_region_out"]={k:compare(cells,ISLAND-{k},CONT-{k}) for k in sorted(ISLAND|CONT)}
            report["status"]="DESCRIPTIVE_HOST_GENUS_SUPPLY_COMPLETE"
    except Exception as e:report["status"]="SOURCE_OR_SCHEMA_STOP";report["reason"]=type(e).__name__+": "+str(e)[:800]
    pathlib.Path("liebhold_host_genus_supply_receipt.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
