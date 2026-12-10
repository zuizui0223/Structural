#!/usr/bin/env python3
"""Independent new seven-tribe extension + separate exact range-frequency-conditioned null."""
import argparse, collections, itertools, json, math, pathlib, re, tempfile, urllib.request, urllib.parse
from statistics import mean
import global_host_portfolio as original

RECORD="7925274"
FILENAME="Complete dataset former Cryphalini.xlsx"
NEW="former Cryphalini 7 tribes"
TRIBES={"coriacephilini","corthylini","cryphalini","ernoporini","trypophloeini","xyloctonini","xyloterini"}

def get_manifest():
    url=f"https://zenodo.org/api/records/{RECORD}"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-academic-source-audit/1.0","Accept":"application/json"}),timeout=90) as r:
        m=json.load(r)
    doi=str(m.get("doi") or m.get("metadata",{}).get("doi",""))
    if str(m.get("id"))!=RECORD or doi.lower()!=f"10.5281/zenodo.{RECORD}":
        raise ValueError("publisher record/version identity changed")
    title=str(m.get("metadata",{}).get("title",""))
    keys=[f.get("key","") for f in m.get("files",[])]
    if not ("cryphalini" in title.lower() and "host" in title.lower()):raise ValueError("publisher title mismatch: "+title)
    files=[f for f in m.get("files",[]) if re.search(r"cryphalini",f.get("key",""),re.I) and f.get("key","").lower().endswith(".xlsx")]
    if len(files)!=1: raise ValueError("unique Cryphalini XLSX not present: "+str(keys))
    f=files[0]; check=f.get("checksum","")
    if not re.fullmatch("md5:[0-9a-f]{32}",check):raise ValueError("publisher checksum missing")
    if f["key"]!=FILENAME or check[4:]!="f408498f5c4d68f794c3b59456b07624" or int(f["size"])!=381341:raise ValueError("newly authenticated exact source version drift")
    return {"record":RECORD,"doi":doi,"file":f["key"],"published_title":title,"all_file_keys":keys,"md5":check[4:],"bytes":int(f["size"])}

def tribes_and_keys(path, expected=None):
    import openpyxl
    w=openpyxl.load_workbook(path,read_only=True,data_only=True)
    rows=w["Dataset"].values
    header=[original.norm(v).lower() for v in next(rows)]
    if "tribe" not in header:
        if expected=={"xyleborini"}:w.close();return {"xyleborini"},{}
        raise ValueError("original tribe field missing")
    ti,si=header.index("tribe"),header.index("species")
    per=collections.defaultdict(set); missing=0
    for row in rows:
        sp=original.norm(row[si]);t=original.norm(row[ti]).lower()
        if sp:
            if not t:missing+=1
            per[sp].add(t)
    w.close()
    if missing or any(len(v)!=1 for v in per.values()):raise ValueError("ambiguous original tribe keys")
    observed=set().union(*per.values())
    if expected is not None and observed!=expected:raise ValueError("published tribe mismatch: "+str(sorted(observed)))
    return observed,per

def binomial_key(x):
    # This is only a conservative prefix overlap diagnostic, NOT accepted-name resolution.
    m=re.match(r"^([A-Z][A-Za-z-]+) ([a-z][a-z-]+)(?:\s|$)",original.norm(x))
    if not m or m[2] in {"sp","spp","cf","aff","indet","unknown"}:return None
    return (m[1]+" "+m[2]).casefold()

def overlap_audit(old_raw,new_raw):
    old_bin={binomial_key(x) for raw in old_raw.values() for x in raw}
    old_bin.discard(None)
    new_by=collections.defaultdict(set)
    for x in new_raw:new_by[binomial_key(x)].add(x)
    old_union=set().union(*old_raw.values())
    literal=set(new_raw)&old_union
    shared_bin={x for x in new_raw if binomial_key(x) in old_bin}
    unparsed={x for x in new_raw if binomial_key(x) is None}
    ambiguous={x for k,keys in new_by.items() if k is not None and len(keys)>1 for x in keys}
    excluded=literal|shared_bin|unparsed|ambiguous
    return excluded,{"new_source_keys_before":len(new_raw),"exact_literal_overlap_by_prior_panel":{k:len(v&new_raw) for k,v in old_raw.items()},
        "literal_overlap_union":len(literal),"shared_binomial_prefix_keys":len(shared_bin),
        "new_unparseable_prefix_keys":len(unparsed),"new_ambiguous_within_binomial_keys":len(ambiguous),
        "old_unparseable_prefix_by_panel":{k:sum(binomial_key(x) is None for x in v) for k,v in old_raw.items()},
        "total_new_excluded_union":len(excluded),"new_source_keys_retained":len(new_raw-excluded)}
def expectation_by_frequency(hosts,hset,native_areas,genus):
    # Whole observed plant ranges permute only among hosts with exactly equal
    # number of occupied botanical areas. Both binary margins fixed, as is the
    # multiset of actual geographic range shapes within each frequency class.
    blocks=collections.defaultdict(list)
    for p in hosts:blocks[len(native_areas[p])].append(p)
    return from_blocks(blocks,hset,genus)

def from_blocks(blocks,hset,genus):
    allg={genus[p] for plants in blocks.values() for p in plants}
    absent={g:1.0 for g in allg}
    for plants in blocks.values():
        h=sum(p in hset for p in plants);n=len(plants)
        if h==0:continue
        c=collections.Counter(genus[p] for p in plants)
        den=math.comb(n,h)
        for g,k in c.items():absent[g]*=math.comb(n-k,h)/den if n-k>=h else 0.0
    return sum(1-v for v in absent.values()),any(1e-12<v<1-1e-12 for v in absent.values())

def range_score(links,native_areas,genus):
    out=[]
    for beetle,hosts in links.items():
        hosts=sorted(set(hosts));n=len(hosts)
        if n<3 or len({genus[p] for p in hosts})<2:continue
        areas=collections.defaultdict(set);blocks=collections.defaultdict(list)
        for p in hosts:
            blocks[len(native_areas[p])].append(p)
            for a in native_areas[p]:areas[a].add(p)
        cells=[]
        for a,hset in areas.items():
            h=len(hset)
            if not 2<=h<n:continue
            expect,frac=from_blocks(blocks,hset,genus)
            observed=len({genus[p] for p in hset})
            cells.append((observed-expect,observed,expect,frac))
        if len(cells)<3:continue
        out.append({"beetle":beetle,"eligible_areas":len(cells),"delta":mean(c[0] for c in cells),
                    "local_one_genus_fraction":mean(c[1]==1 for c in cells),
                    "local_genus_count":mean(c[1] for c in cells),
                    "expected_local_genera":mean(c[2] for c in cells),
                    "fractional_genus_presence_areas":sum(c[3] for c in cells),
                    "mixed_genus_equal_frequency_class":any(len({genus[p] for p in z})>1 for z in blocks.values())})
    return out

def summary(rows):
    r=original.summarize(rows)
    if not rows:return r
    r.update({"species_equal_expected_local_genera":mean(x["expected_local_genera"] for x in rows),
        "species_with_mixed_genus_equal_frequency_class":sum(x["mixed_genus_equal_frequency_class"] for x in rows),
        "species_with_any_fractional_genus_presence_probability":sum(x["fractional_genus_presence_areas"]>0 for x in rows),
        "cells_with_any_fractional_genus_presence_probability":sum(x["fractional_genus_presence_areas"] for x in rows)})
    return r

def test():
    original.selftest()
    excluded,qa=overlap_audit({"old":{"Alpha beta A.","Gamma delta (X)" }},{"Alpha beta B.","Gamma delta (X)","Epsilon zeta A.","Epsilon zeta B.","unknown","Theta iota A."})
    assert excluded=={"Alpha beta B.","Gamma delta (X)","Epsilon zeta A.","Epsilon zeta B.","unknown"} and qa["new_source_keys_retained"]==1
    hosts=list("abcdef")
    areas={"a":{"x","y"},"b":{"x","z"},"c":{"y","z"},"d":{"x"},"e":{"y"},"f":{"z"}}
    genus=dict(zip(hosts,["A","A","B","A","C","C"]))
    for area in "xyz":
        hs={p for p in hosts if area in areas[p]}
        e,_=expectation_by_frequency(hosts,hs,areas,genus)
        values=[]
        for a in itertools.permutations(hosts[:3]):
            for b in itertools.permutations(hosts[3:]):
                pmap=dict(zip(hosts,a+b))
                selected=[p for p in hosts if area in areas[pmap[p]]]
                assert len(selected)==len(hs)
                assert all(len(areas[p])==len(areas[pmap[p]]) for p in hosts)
                values.append(len({genus[p] for p in selected}))
        assert abs(e-mean(values))<1e-12
    g={"a":"A","b":"A","c":"B"}
    ar={"a":{"x","y","z"},"b":{"x","y"},"c":{"x"}}
    e,_=expectation_by_frequency(list(g),{"a","b"},ar,g)
    assert e==1 # all different frequencies -> frozen
    print(json.dumps({"range_frequency_exact_enumeration_tests":"PASS","permutations_per_area":36,"frozen_singletons":"PASS"}))

def main(out,source_only=False):
    import pandas as pd, pyreadr
    report={"status":"SOURCE_INTAKE","analysis_type":"new_overlap_excluded_taxonomic_extension_and_separate_range_null","strict_all_four_disjoint_original_status":"TERMINAL_LITERAL_OVERLAP_STOP","source_manifest":{},"host_source_audits":[],"prior_uniform_score_recomputed":False,
            "raw_source_exported":False,"observed_beetle_distributions_used":False}
    try:
        with tempfile.TemporaryDirectory() as td:
            d=pathlib.Path(td)
            manifest=get_manifest();report["seven_tribe_publisher_manifest"]=manifest
            inputs=original.HOSTS+[(NEW,RECORD,manifest["file"],manifest["md5"])]
            sources={};seen=set();prior_tribes=set();old_raw={}
            for label,zid,filename,md5 in inputs:
                p=d/filename
                report["source_manifest"][label]=original.download(f"https://zenodo.org/records/{zid}/files/{urllib.parse.quote(filename)}?download=1",p,md5=md5,size=manifest["bytes"] if label==NEW else None)
                links,raw,audit=original.read_links(p,label)
                tribes,per=tribes_and_keys(p,TRIBES if label==NEW else {"xyleborini"} if label=="Xyleborini" else None)
                audit["source_tribe_names"]=sorted(tribes)
                if prior_tribes&tribes:raise ValueError("source tribe overlap across panels")
                if label==NEW:
                    excluded,qa=overlap_audit(old_raw,raw)
                    report["new_panel_overlap_diagnostic"]=qa
                    links={k:v for k,v in links.items() if k not in excluded}
                    audit["exact_host_beetle_keys_after_overlap_exclusion"]=len(links)
                else:
                    if seen&raw:raise ValueError("historic literal source panel overlap")
                    old_raw[label]=raw
                    seen|=raw
                prior_tribes|=tribes;sources[label]=links
                report["host_source_audits"].append(audit)
            if len(prior_tribes)!=29:raise ValueError("unexpected number of source tribes")
            for filename,(size,sha) in original.WCVP.items():
                report["source_manifest"][filename]=original.download(f"https://raw.githubusercontent.com/matildabrown/rWCVPdata/{original.WCVP_COMMIT}/data/{filename}",d/filename,git_sha=sha,size=size)
            n=pyreadr.read_r(str(d/"wcvp_names.rda"))["wcvp_names"]
            dd=pyreadr.read_r(str(d/"wcvp_distributions.rda"))["wcvp_distributions"]
            reqn=["plant_name_id","taxon_name","taxon_rank","taxon_status","genus","lifeform_description"]
            reqd=["plant_name_id","area_code_l3","introduced","extinct","location_doubtful"]
            if not set(reqn)<=set(n.columns) or not set(reqd)<=set(dd.columns):raise ValueError("WCVP source schema drift")
            wanted=set().union(*(set().union(*v.values()) for v in sources.values()))
            n=n.loc[n.taxon_name.isin(wanted)&n.taxon_rank.astype(str).str.lower().eq("species")&n.taxon_status.astype(str).str.lower().eq("accepted"),reqn].copy()
            n=n.loc[~n.taxon_name.isin(set(n.loc[n.taxon_name.duplicated(False),"taxon_name"]))]
            report["unique_literal_host_names"]=len(wanted);report["unique_exact_accepted_host_names"]=len(n)
            n=n.loc[n.lifeform_description.fillna("").astype(str).str.contains(r"\btree\b",case=False,regex=True)].copy()
            if n.plant_name_id.duplicated().any():raise ValueError("duplicate accepted ID")
            dd=dd.loc[dd.plant_name_id.isin(n.plant_name_id),reqd].copy()
            for field in ["introduced","extinct","location_doubtful"]:
                vals=pd.to_numeric(dd[field],errors="coerce")
                if vals.isna().any() or not set(vals.unique())<={0,1}:raise ValueError("WCVP unknown status codes "+field)
                dd=dd.loc[vals.eq(0)].copy()
            dd=dd.dropna(subset=["area_code_l3"])
            dd=dd.loc[dd.area_code_l3.astype(str).str.fullmatch(r"[A-Z0-9]{3}")]
            m=dd.merge(n,on="plant_name_id",validate="many_to_one")
            native=m.groupby("taxon_name")["area_code_l3"].agg(set).to_dict()
            genus=n.set_index("taxon_name").genus.to_dict()
            if any(not isinstance(genus[p],str) or not genus[p] for p in native):raise ValueError("missing plant genus")
            report["mapped_native_tree_hosts"]=len(native)
            report["native_botanical_areas"]=int(m.area_code_l3.nunique())
            report["tree_area_links"]=int(m[["taxon_name","area_code_l3"]].drop_duplicates().shape[0])
            eligible={};report["matched_source_support"]={}
            for label,links in sources.items():
                mapped={s:set(h).intersection(native) for s,h in links.items()}
                ok={s:h for s,h in mapped.items() if len(h)>=3 and len(h)/len(links[s])>=.8}
                eligible[label]=ok
                report["matched_source_support"][label]={"literal_beetle_keys_with_exact_hosts":len(links),"exact_links":sum(map(len,links.values())),
                    "mapped_links":sum(map(len,mapped.values())),"candidate_keys":len(ok)}
            # Verify historic source admission without recomputing their consumed uniform score.
            if [len(eligible[k]) for k,*_ in original.HOSTS]!=[210,224,234]:raise ValueError("historic source support drift")
            oldhosts=set().union(*(set().union(*sources[k].values()) for k,*_ in original.HOSTS))
            if len(oldhosts.intersection(native))!=2492:raise ValueError("historic mapped tree support drift")
            report["status"]="SOURCE_ADMISSION_COMPLETE_NO_SCORE"
            if not source_only:
                # Only the previously unopened seven-tribe panel receives the old uniform score.
                new_uniform=original.portfolio(eligible[NEW],native,genus)
                range_rows={k:range_score(h,native,genus) for k,h in eligible.items()}
                if [len(range_rows[k]) for k,*_ in original.HOSTS]!=[184,171,155]:raise ValueError("historic eligible cohort drift in separate new null")
                if {x["beetle"] for x in new_uniform}!={x["beetle"] for x in range_rows[NEW]}:raise ValueError("new null eligibility mismatch")
                report["new_seven_tribe_uniform_null"]=original.summarize(new_uniform)
                report["range_frequency_conditioned_null_panels"]={k:summary(r) for k,r in range_rows.items()}
                report["range_frequency_conditioned_null_combined"]=summary([x for r in range_rows.values() for x in r])
                report["status"]="DESCRIPTIVE_OVERLAP_EXCLUDED_EXTENSION_AND_SEPARATE_RANGE_NULL_COMPLETE"
    except Exception as e:
        report["status"]="SOURCE_OR_SCHEMA_STOP";report["reason"]=type(e).__name__+": "+str(e)[:500]
    pathlib.Path(out).write_text(json.dumps(report,indent=2))
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--source-only",action="store_true");p.add_argument("--out",default="receipt.json");a=p.parse_args()
    if a.test:test()
    else:main(a.out,a.source_only)
