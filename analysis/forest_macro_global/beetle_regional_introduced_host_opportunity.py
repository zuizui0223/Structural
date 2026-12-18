#!/usr/bin/env python3
"""Paired observed beetle ranges x fixed documented host repertoire. No old scores."""
import collections,json,pathlib,tempfile,urllib.parse,sys
from statistics import mean
import global_host_portfolio as original
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit
from beetle_taxonomy_regional_overlap import taxonomy,regional,bn
from beetle_distribution_source_admission import ZEN,download
REGIONS={"Europe":set(range(10,15)),"North America":set(range(70,79))}
def opportunity(h,n,i):
    n=h&n;i=(h&i)-n;t=n|i
    return dict(N=len(h),native=len(n)/len(h),added=len(i)/len(h),total=len(t)/len(h),only_added=bool(i) and not n,no_known=not t,any_added=bool(i))
def summary(rows):
    if not rows:return {"n":0}
    return {"n":len(rows),**{k:mean(x[k] for x in rows) for k in ["N","native","added","total"]},
            **{k:sum(x[k] for x in rows) for k in ["only_added","no_known","any_added"]}}
def paired(rows):
    if not rows:return {"n":0}
    a=[x[0] for x in rows];b=[x[1] for x in rows];d=[y["added"]-x["added"] for x,y in rows]
    return {"n":len(rows),"native_range":summary(a),"introduced_range":summary(b),"delta_added":mean(d),
            "positive":sum(x>1e-12 for x in d),"negative":sum(x< -1e-12 for x in d),"tied":sum(abs(x)<=1e-12 for x in d),
            "delta_total":mean(y["total"]-x["total"] for x,y in rows)}
def test():
    a=opportunity(set("abcd"),set("ab"),set("bc"))
    assert a["added"]==.25 and a["total"]==.75
    assert opportunity(set("ab"),set(),set("a"))["only_added"]
    assert opportunity(set("a"),set(),set())["no_known"]
    assert not opportunity(set("a"),set("a"),set("a"))["only_added"]
    assert 79 not in REGIONS["North America"]
    print("PASS: native priority, denominator, zero known overlap, Mexico excluded")
def main():
    import pandas as pd,pyreadr
    r={"status":"SOURCE_INTAKE","old_scores_recomputed":False,"raw_rows_exported":False}
    try:
        raw={k:download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5) for k,z,f,md5 in ZEN}
        mapping,_=taxonomy(raw["2026 taxonomy"]);regs={k:regional(raw[k],k,mapping)[0] for k in REGIONS}
        assert [len(regs[k]) for k in REGIONS]==[220,496]
        discord={s for s in set(regs["Europe"])&set(regs["North America"]) if regs["Europe"][s][0]!=regs["North America"][s][0]}
        assert len(discord)==23
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);old={};sources={}
            for k,z,f,md5 in original.HOSTS+[(NEW,RECORD,FILENAME,"f408498f5c4d68f794c3b59456b07624")]:
                fp=p/f;original.download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",fp,md5=md5)
                links,keys,_=original.read_links(fp,k)
                if k==NEW:
                    ex,a=overlap_audit(old,keys);assert a["total_new_excluded_union"]==10
                    links={s:h for s,h in links.items() if s not in ex}
                else:old[k]=keys
                sources[k]=links
            by=collections.defaultdict(list)
            for links in sources.values():
                for k,h in links.items():
                    if bn(k) in mapping:by[mapping[bn(k)]].append(set(h))
            uniq={s:h[0] for s,h in by.items() if len(h)==1}
            assert len(uniq)==2709 and len(set(uniq)&discord)==22
            ids=set(uniq)&set().union(*(set(x) for x in regs.values()))
            wanted=set().union(*(uniq[s] for s in ids))
            r["source_support"]={"host_bearing_ids":len(uniq),"paired_candidates":len(set(uniq)&discord),"any_confirmed_region":len(ids),"literal_host_names":len(wanted)}
            for f,(size,sha) in original.WCVP.items():
                original.download(f"https://raw.githubusercontent.com/matildabrown/rWCVPdata/{original.WCVP_COMMIT}/data/{f}",p/f,git_sha=sha,size=size)
            n=pyreadr.read_r(str(p/"wcvp_names.rda"))["wcvp_names"]
            d=pyreadr.read_r(str(p/"wcvp_distributions.rda"))["wcvp_distributions"]
            n=n.loc[n.taxon_name.isin(wanted)&n.taxon_rank.astype(str).str.lower().eq("species")&n.taxon_status.astype(str).str.lower().eq("accepted")].copy()
            n=n.loc[~n.taxon_name.isin(set(n.loc[n.taxon_name.duplicated(False),"taxon_name"]))]
            n=n.loc[n.lifeform_description.fillna("").astype(str).str.contains(r"\btree\b",case=False,regex=True)]
            assert not n.plant_name_id.duplicated().any()
            d=d.loc[d.plant_name_id.isin(n.plant_name_id),["plant_name_id","region_code_l2","area_code_l3","introduced","extinct","location_doubtful"]].copy()
            for k in ["introduced","extinct","location_doubtful"]:
                x=pd.to_numeric(d[k],errors="coerce")
                assert x.notna().all() and set(x.unique())<={0,1}
                d[k]=x
            d=d.loc[d.extinct.eq(0)&d.location_doubtful.eq(0)&d.area_code_l3.astype(str).str.fullmatch(r"[A-Z0-9]{3}")].copy()
            d["l2"]=pd.to_numeric(d.region_code_l2,errors="coerce")
            assert d.l2.notna().all() and (d.l2%1==0).all()
            m=d.merge(n[["plant_name_id","taxon_name"]],on="plant_name_id",validate="many_to_one")
            native_global=set(m.loc[m.introduced.eq(0),"taxon_name"])
            plants={}
            for k,a in REGIONS.items():
                sub=m.loc[m.l2.isin(a)]
                plants[k]=(set(sub.loc[sub.introduced.eq(0),"taxon_name"]),set(sub.loc[sub.introduced.eq(1),"taxon_name"]))
            r["plant_support"]={"native_somewhere_tree_names":len(native_global),"region_codes":{k:sorted(v) for k,v in REGIONS.items()},"domain_counts":{k:{"native":len(a&native_global),"introduced_only":len((b-a)&native_global)} for k,(a,b) in plants.items()}}
            eligible={s:uniq[s]&native_global for s in ids if uniq[s]&native_global and len(uniq[s]&native_global)/len(uniq[s])>=.8}
            r["eligibility"]={"all":len(eligible),"paired_coverage_eligible":len(set(eligible)&discord)}
            pairs=[];dirs=collections.defaultdict(list);groups=collections.defaultdict(list);mismatch=0
            for s,h in eligible.items():
                for k,g in regs.items():
                    if s in g:groups[k+"|"+g[s][0]].append(opportunity(h,*plants[k]))
                if s not in discord:continue
                if regs["Europe"][s][1]!=regs["North America"][s][1]:mismatch+=1;continue
                a="Europe" if regs["Europe"][s][0]=="native" else "North America"
                b="North America" if a=="Europe" else "Europe"
                row=(opportunity(h,*plants[a]),opportunity(h,*plants[b]))
                pairs.append(row);dirs[a+" -> "+b].append(row)
            r["eligibility"]["guild_mismatch"]=mismatch
            r["primary_paired"]=paired(pairs)
            r["directions"]={k:paired(v) for k,v in sorted(dirs.items())}
            r["secondary_region_status_descriptive"]={k:summary(v) for k,v in sorted(groups.items())}
            r["status"]="DESCRIPTIVE_REGIONAL_RESOURCE_OPPORTUNITY_COMPLETE" if len(pairs)>=10 else "LIMITED_PAIR_SUPPORT_DESCRIPTIVE_ONLY"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:800]
    pathlib.Path("regional_opportunity_receipt.json").write_text(json.dumps(r,indent=2))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
