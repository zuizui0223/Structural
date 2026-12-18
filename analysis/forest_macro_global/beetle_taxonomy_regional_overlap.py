#!/usr/bin/env python3
"""Current taxonomic accepted-ID bridge and positive-record regional checklist overlap.
No plant geography or host-availability effect; historical scores not rerun."""
import csv,io,collections,json,pathlib,re,tempfile,urllib.parse
import openpyxl
import global_host_portfolio as original
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit
from beetle_distribution_source_admission import ZEN,download,hashinfo,norm

def bn(s,g=""):
    s=norm(s);g=norm(g)
    if re.fullmatch(r"[a-z][a-z-]+",s) and re.fullmatch(r"[A-Z][A-Za-z-]+",g):
        s=g+" "+s
    m=re.match(r"^([A-Z][A-Za-z-]+) ([a-z][a-z-]+)(?:\s|$)",s)
    if not m or (g and g!=m[1]) or m[2] in {"sp","spp","cf","aff","indet","unknown"}:return None
    return (m[1]+" "+m[2]).casefold()

def taxonomy(b):
    rr=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig")),delimiter="\t"))
    status=collections.Counter(norm(r["taxonomicStatus"]).lower() for r in rr)
    ids=collections.defaultdict(list)
    for r in rr:ids[norm(r["taxonID"])].append(r)
    valid={"accepted","valid"}
    # Require explicit author status and stable unique species-level ID.
    accepted={}
    for k,rs in ids.items():
        if not k or len(rs)!=1:continue
        r=rs[0]
        if norm(r["taxonomicStatus"]).lower() not in valid:continue
        if norm(r["infraspecificEpithet"]):continue
        key=bn(norm(r["Genus"])+" "+norm(r["specificEpithet"]))
        if key:accepted[k]=key
    if not 6000<=len(accepted)<=6516:raise ValueError("explicit accepted species taxonomy status/ID gate failed: "+str({"statuses":dict(status),"accepted_species_without_infra":len(accepted)}))
    routing=collections.defaultdict(set)
    unsafe=set();n_syn=0
    for r in rr:
        if norm(r["infraspecificEpithet"]):continue
        key=bn(norm(r["Genus"])+" "+norm(r["specificEpithet"]))
        if not key:continue
        own=norm(r["taxonID"]);dest=norm(r["acceptedNameUsageID"])
        if own in accepted:routing[key].add(own)
        elif norm(r["taxonomicStatus"]).lower()=="synonym" and dest in accepted:
            routing[key].add(dest);n_syn+=1
        else:unsafe.add(key)
    # Any competing unresolved same-prefix record makes exact matching unsafe.
    mapping={k:next(iter(v)) for k,v in routing.items() if len(v)==1 and k not in unsafe}
    return mapping,{"taxonomic_status_rows":dict(status),"accepted_species_unique_ids_no_infraspecific":len(accepted),
        "synonym_rows_with_explicit_accepted_id":n_syn,"ambiguous_or_unsafe_prefixes":sum(len(v)!=1 or k in unsafe for k,v in routing.items()),
        "uniquely_routable_binomial_prefixes":len(mapping)}

def regional(b,region,mapping):
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    sheet="List1" if region=="Europe" else "Host genera"
    status="Nativeness in "+region
    rows=w[sheet].values;hdr=[norm(x) for x in next(rows)]
    keys=["Subfamily","Genus","Species","Feeding guild",status]
    if not set(keys)<=set(hdr):raise ValueError("regional schema drift")
    ix={k:hdr.index(k) for k in keys}
    states=collections.defaultdict(set);guilds=collections.defaultdict(set);counts=collections.Counter();raw=set()
    for row in rows:
        r={k:norm(row[i]) for k,i in ix.items()}
        if r["Subfamily"]!="Scolytinae":continue
        counts["scolytinae_rows"]+=1
        k=bn(r["Species"],r["Genus"])
        if not k:counts["unparsed_rows"]+=1;continue
        raw.add(k)
        if k not in mapping:counts["unmatched_rows"]+=1;continue
        t=mapping[k];states[t].add(r[status].lower());guilds[t].add(r["Feeding guild"].lower())
    w.close()
    ok={t:(next(iter(v)),next(iter(guilds[t]))) for t,v in states.items()
        if len(v)==1 and v<={"native","non native"} and len(guilds[t])==1 and next(iter(guilds[t])) in {"ambrosia beetle","bark beetle","twig beetle","other"}}
    return ok,{"counts":dict(counts),"source_binomial_prefixes":len(raw),"accepted_ids_matched":len(states),
       "accepted_ids_with_consistent_status_and_guild":len(ok),
       "status_by_guild":dict(collections.Counter("|".join(v) for v in ok.values()))}

def main():
    r={"status":"SOURCE_INTAKE","historical_scores_recomputed":False,"host_availability_effects_scored":0,"raw_rows_exported":False}
    try:
        raw={}
        for label,z,f,md5 in ZEN:raw[label]=download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5)
        mapping,qa=taxonomy(raw["2026 taxonomy"]);r["taxonomy_audit"]=qa
        regional_data={}
        for region in ["Europe","North America"]:
            regional_data[region],audit=regional(raw[region],region,mapping)
            r[region]=audit
        both=set(regional_data["Europe"])&set(regional_data["North America"])
        discord={s for s in both if regional_data["Europe"][s][0]!=regional_data["North America"][s][0]}
        r["regional_accepted_taxon_overlap"]={"both_regions":len(both),"native_in_one_nonnative_in_other":len(discord),
          "guild_consistent_discordant_ids":sum(regional_data["Europe"][s][1]==regional_data["North America"][s][1] for s in discord)}
        # Original documented host-name coverage only, not plant geography or old score.
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);old_raw={};sources={}
            for label,z,f,md5 in original.HOSTS+[(NEW,RECORD,FILENAME,"f408498f5c4d68f794c3b59456b07624")]:
                fp=p/f
                original.download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",fp,md5=md5)
                links,rr,_=original.read_links(fp,label)
                if label==NEW:
                    exc,ov=overlap_audit(old_raw,rr);r["old_overlap_screen_reproduced"]=ov
                    if ov["total_new_excluded_union"]!=10:raise ValueError("previous raw source screen drift")
                    links={k:v for k,v in links.items() if k not in exc}
                else:old_raw[label]=rr
                sources[label]=links
            candidates=collections.defaultdict(list)
            for label,links in sources.items():
                for k,h in links.items():
                    name=bn(k)
                    if name in mapping:candidates[mapping[name]].append((label,k,len(h)))
            uniq={s:rs[0] for s,rs in candidates.items() if len(rs)==1}
            by={}
            for label in sources:
                keys={s for s,rec in uniq.items() if rec[0]==label}
                by[label]={"source_exact_host_name_keys":len(sources[label]),"uniquely_resolved_noncolliding_accepted_ids":len(keys),
                          "with_Europe_confirmed_record":len(keys&set(regional_data["Europe"])),
                          "with_North_America_confirmed_record":len(keys&set(regional_data["North America"])),
                          "native_vs_nonnative_paired_continent_records":len(keys&discord)}
            r["host_name_taxonomy_overlap"]={"accepted_ids_with_any_exact_host_link":len(candidates),"accepted_id_collisions_excluded":sum(len(x)>1 for x in candidates.values()),
             "noncolliding_accepted_ids":len(uniq),"by_source":by,"any_host_link_and_both_status_paired_regions":len(set(uniq)&discord)}
        r["status"]="ACTUAL_TAXONOMY_AND_REGIONAL_PRESENCE_ADMISSION_COMPLETE"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:800]
    pathlib.Path("taxon_region_receipt.json").write_text(json.dumps(r,indent=2))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":
    assert bn("Pinus sylvestris (L.)")=="pinus sylvestris"
    assert bn("sylvestris","Pinus")=="pinus sylvestris"
    assert bn("Pinus sp.") is None
    main()
