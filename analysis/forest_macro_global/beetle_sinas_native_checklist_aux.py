#!/usr/bin/env python3
"""Separate source-semantic auxiliary: recorded native range vs established alien range. Original strict score remains frozen."""
import collections,csv,hashlib,io,json,pathlib,shutil,tempfile,urllib.parse,urllib.request,zipfile,re,sys
from statistics import mean
import global_host_portfolio as original
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit
from beetle_taxonomy_regional_overlap import taxonomy,bn
from beetle_distribution_source_admission import ZEN,download
from beetle_regional_introduced_host_opportunity import opportunity,summary
SINAS="21933976"
FILES={"SInAS_3.2.csv":"dcbf54c9e23def1694ab0d1fd70784e0","SInAS_Locations_v3.2.zip":"3b439db890b934f5cab3cf119a82e4e9"}
TDWG="52da7828aba9d461dd133c27b3bd7a4407161f54"
GEO_SHA="91104e5159e31f88154833a51d3b0d1c9271083f"
LIMIT=.95
def fetch_big(name,p):
    # Retry only the exact already-published URL, once, for a temporary server error.
    # Fail closed on invalid checksums, schema errors, authorization, or other status.
    import time, urllib.error
    url=f"https://zenodo.org/records/{SINAS}/files/{urllib.parse.quote(name)}?download=1"
    for attempt in (1,2):
        h=hashlib.md5();s=hashlib.sha256();n=0
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-academic-source-audit/1.0"}),timeout=120) as r,p.open("wb") as f:
                while True:
                    b=r.read(1024*1024)
                    if not b:break
                    n+=len(b)
                    if n>400_000_000:raise ValueError("publisher file exceeds limit")
                    h.update(b);s.update(b);f.write(b)
            if h.hexdigest()!=FILES[name]:raise ValueError("publisher MD5 mismatch "+name)
            return {"bytes":n,"sha256":s.hexdigest(),"attempt":attempt}
        except urllib.error.HTTPError as e:
            if p.exists():p.unlink()
            if attempt==2 or e.code not in {502,503,504}:raise
            print("Transient public source HTTP",e.code,"retry once:",name,flush=True)
            time.sleep(5)
    raise RuntimeError("bounded download exhausted")
def frozen_crosswalk(report):
    # Receipt of the already consumed strict run. Contains geography metadata, no raw beetle records.
    digest="d9cf896423e9a03bffaa997676c35b9ed21c177e857b20f7cf2ff93c3c670368"
    data=pathlib.Path("sinas_frozen_crosswalk.zip").read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError("frozen artifact SHA256 mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.namelist()!=["sinas_opportunity_receipt.json"]:raise ValueError("unexpected artifact member")
        r=json.loads(z.read("sinas_opportunity_receipt.json"))
    if r["status"]!="LIMITED_PRIMARY_PAIR_SUPPORT" or r["primary_explicitly_established"]["paired_species"]!=0:raise ValueError("wrong strict receipt")
    assert r["files"]["SInAS_3.2.csv"]["sha256"]=="9061b49bebacf763241cca3be7bacffeb748ad3b43a51da59324981de3d0cdd5"
    assert r["files"]["SInAS_Locations_v3.2.zip"]["sha256"]=="f0b17f77e2929e32157d630cc1fef15d2cf7273ef1df182638672c2a5e1ee6a7"
    assert r["files"]["TDWG_level3"]["sha256"]=="c172bcf6aba20e19477adc60aebf0023068f0175dca8480f0760b090dcf64840"
    match={}
    all_codes=[]
    for x in r["crosswalk"]:
        k=ident(x["location_id"])
        if k in match:raise ValueError("duplicate frozen region")
        codes=tuple(x["codes"])
        if not codes or any(not re.fullmatch(r"[A-Z0-9]{3}",c) for c in codes):raise ValueError("bad frozen codes")
        a=float(x["location_coverage"]);b=float(x["botanical_coverage"])
        if min(a,b)<LIMIT:raise ValueError("frozen geometry gate mismatch")
        match[k]=(x["location"],codes,a,b);all_codes.extend(codes)
    assert len(match)==100 and len(all_codes)==len(set(all_codes))==173
    for k in ["spatial_input_counts","crosswalk_qa","crosswalk","location_layer_metadata","tdwg_columns","location_gpkg_members"]:
        report[k]=r[k]
    report["frozen_crosswalk_receipt"]={"run_id":46789315301,"artifact_id":15561726930,"sha256":digest,"reused_geography_only":True}
    for k in ["SInAS_Locations_v3.2.zip","TDWG_level3"]:report["files"][k]=r["files"][k]
    return match
def norm(x):return " ".join(str(x or "").strip().split())
def ident(x):
    s=norm(x)
    if not re.fullmatch(r"[0-9]+(?:\.0+)?",s):raise ValueError("invalid numeric locationID "+s)
    return str(int(s.split(".")[0]))
def field(cols,target):
    q=[k for k in cols if k.casefold()==target.casefold()]
    if len(q)!=1:raise ValueError("unique field not found: "+target+" columns="+str(list(cols)))
    return q[0]
def geometry_match(loc,wg):
    """Inputs same equal-area CRS, each row unique. No response data."""
    from shapely import union_all
    raw={}; candidates=0
    for i,row in loc.iterrows():
        g=row.geometry
        if g is None or g.is_empty or g.area<=0:continue
        ix=wg.sindex.query(g,predicate="intersects")
        keep=[]
        for j in ix:
            w=wg.iloc[j]
            if w.geometry.area>0 and g.intersection(w.geometry).area/w.geometry.area>=LIMIT:
                keep.append(j)
        if not keep:continue
        u=union_all([wg.iloc[j].geometry for j in keep])
        a=g.intersection(u).area
        if a/g.area>=LIMIT and a/u.area>=LIMIT:
            candidates+=1
            raw[row["id"]]=(row["name"],tuple(sorted(wg.iloc[j]["code"] for j in keep)),float(a/g.area),float(a/u.area))
    counts=collections.Counter(c for _,codes,_,_ in raw.values() for c in codes)
    clean={k:v for k,v in raw.items() if all(counts[c]==1 for c in v[1])}
    return clean,{"spatial_candidates":candidates,"duplicate_area_conflict_locations":len(raw)-len(clean),"qualified_location_count":len(clean),"qualified_botanical_areas":sum(len(v[1]) for v in clean.values())}
def crosswalk(p,report):
    import geopandas as gpd,pyogrio
    from shapely import make_valid
    geo=p/"level3.geojson"
    report["files"]["TDWG_level3"]=original.download(f"https://raw.githubusercontent.com/tdwg/wgsrpd/{TDWG}/geojson/level3.geojson",geo,git_sha=GEO_SHA,size=1846370)
    with zipfile.ZipFile(p/"SInAS_Locations_v3.2.zip") as z:
        members=[x for x in z.infolist() if x.filename.lower().endswith(".gpkg")]
        report["location_gpkg_members"]=[x.filename for x in members]
        exact=[x for x in members if pathlib.PurePosixPath(x.filename).name.lower()=="alllocations.gpkg"]
        selected=exact if len(exact)==1 else members if len(members)==1 else []
        if len(selected)!=1:raise ValueError("author AllLocations geopackage not uniquely identifiable")
        if selected[0].file_size>1_500_000_000:raise ValueError("uncompressed source geometry too large")
        gp=p/"locations.gpkg"
        with z.open(selected[0]) as src,gp.open("wb") as dst:shutil.copyfileobj(src,dst)
    layers=pyogrio.list_layers(gp)
    infos=[]
    for name,typ in layers:
        info=pyogrio.read_info(gp,layer=name)
        infos.append({"layer":name,"geometry_type":typ,"fields":list(info["fields"]),"n_features":info["features"]})
    report["location_layer_metadata"]=infos
    eligible=[x for x in infos if "locationid" in {k.lower() for k in x["fields"]} and "location" in {k.lower() for k in x["fields"]} and "polygon" in str(x["geometry_type"]).lower()]
    if len(eligible)!=1:raise ValueError("unique published locationID/location polygon layer not identified")
    a=gpd.read_file(gp,layer=eligible[0]["layer"])
    i=field(a.columns,"locationID");n=field(a.columns,"location")
    a=a[[i,n,"geometry"]].rename(columns={i:"id",n:"name"})
    a["id"]=a.id.map(ident);a["name"]=a.name.map(norm)
    if (a.groupby("id")["name"].nunique()!=1).any():raise ValueError("location ID naming conflict")
    if a.crs is None:raise ValueError("source CRS undefined")
    b=gpd.read_file(geo)
    report["tdwg_columns"]=list(b.columns)
    j=field(b.columns,"LEVEL3_COD")
    b=b[[j,"geometry"]].rename(columns={j:"code"})
    b["code"]=b.code.astype(str).str.strip()
    if not b.code.str.fullmatch(r"[A-Z0-9]{3}").all():raise ValueError("invalid TDWG code")
    if b.crs is None:raise ValueError("TDWG CRS undefined")
    def prepare(x,key):
        x=x.to_crs(4326)
        bounds=x.geometry.bounds
        x=x.loc[x.geometry.notna() & ~x.geometry.is_empty & (bounds.miny>=-86)&(bounds.maxy<=86)].copy()
        x["geometry"]=x.geometry.map(make_valid)
        x=x.to_crs(6933)
        x=x.loc[x.geometry.is_valid & (x.geometry.area>0)].copy()
        if x[key].duplicated().any():x=x.dissolve(by=key,as_index=False)
        return x.reset_index(drop=True)
    a=prepare(a,"id");b=prepare(b,"code")
    report["spatial_input_counts"]={"sinas_locations":len(a),"tdwg_areas":len(b)}
    match,qa=geometry_match(a,b)
    report["crosswalk_qa"]=qa
    report["crosswalk"]=[{"location_id":k,"location":v[0],"codes":v[1],"location_coverage":v[2],"botanical_coverage":v[3]} for k,v in sorted(match.items())]
    if len(match)<10:raise ValueError("too few spatially aligned locations")
    return match
def classify(r):
    return tuple(norm(r[k]).lower() for k in ("establishmentMeans","occurrenceStatus","degreeOfEstablishment"))
def admitted(states,strict):
    # A discordant origin or explicit absence is never resolved by counting sources.
    if any(x[1]=="absent" for x in states):return None
    orig={x[0] for x in states if x[0] in {"native","introduced"}}
    if len(orig)!=1:return None
    st=next(iter(orig))
    # Native rows are geographic checklist records per authors; blank occurrence is not a detection.
    # No admission of explicit absent or contradictory origin, and no relaxation for alien records.
    if st=="native":
        return "native" if any(x[0]=="native" and x[1] in {"","present"} for x in states) else None
    present=[x for x in states if x[0]==st and x[1]=="present"]
    if not present:return None
    if st=="introduced":
        permitted={"established","reproducing","invasive"}
        # explicitly casual/not established is incompatible with the stricter cohort.
        if strict and not any(x[2] in permitted for x in present):return None
        if not any(x[2] in permitted|{""} for x in present):return None
    return st
def reduce_pairs(states,repertoires,plants,strict):
    group=collections.defaultdict(lambda:collections.defaultdict(list)); locs=collections.defaultdict(set);n=0
    for (s,k),v in states.items():
        origin=admitted(v,strict)
        if not origin or s not in repertoires or k not in plants:continue
        op=opportunity(repertoires[s],*plants[k]);group[s][origin].append(op);locs[origin].add(k);n+=1
    rows=[]; all_native=[];all_intro=[]
    for s,g in group.items():
        if not g["native"] or not g["introduced"]:continue
        aa=g["native"];bb=g["introduced"]
        delta=mean(x["added"] for x in bb)-mean(x["added"] for x in aa)
        rows.append(delta)
        all_native.append({k:mean(x[k] for x in aa) for k in ["native","added","total","only_added","no_known"]})
        all_intro.append({k:mean(x[k] for x in bb) for k in ["native","added","total","only_added","no_known"]})
    # All recorded regional opportunities, regardless of paired eligibility.
    # This diagnostic is not a within-species contrast.
    standalone={}
    for st in ("native","introduced"):
        groups=[g[st] for g in group.values() if g[st]]
        if groups:
            standalone[st]={"species":len(groups),"species_location_pairs":sum(map(len,groups)),
              "species_equal_mean":{k:mean(mean(x[k] for x in aa) for aa in groups) for k in ["native","added","total","only_added","no_known"]},
              "species_with_any_added_only_region":sum(any(x["only_added"] for x in aa) for aa in groups)}
    out={"species_with_any_qualified_location":len(group),"species_location_pairs":n,"regions_by_status":{k:len(v) for k,v in locs.items()},"paired_species":len(rows),"all_positive_range_records_descriptive":standalone}
    if rows:
        out.update({"mean_delta_added":mean(rows),"positive":sum(v>1e-12 for v in rows),"negative":sum(v< -1e-12 for v in rows),"tied":sum(abs(v)<=1e-12 for v in rows),
          "paired_species_equal_native_region":{k:mean(r[k] for r in all_native) for k in all_native[0]},
          "paired_species_equal_introduced_region":{k:mean(r[k] for r in all_intro) for k in all_intro[0]},
          "paired_species_with_any_added_only_introduced_region":sum(x["only_added"]>0 for x in all_intro)})
    return out
def tests():
    import geopandas as gpd
    from shapely.geometry import box
    a=gpd.GeoDataFrame({"id":["1","2"],"name":["one","two"]},geometry=[box(0,0,2,1),box(3,0,4,1)],crs=6933)
    b=gpd.GeoDataFrame({"code":["AAA","BBB","CCC"]},geometry=[box(0,0,1,1),box(1,0,2,1),box(3,0,4,1)],crs=6933)
    m,q=geometry_match(a,b)
    assert m["1"][1]==("AAA","BBB") and m["2"][1]==("CCC",)
    # Shared code ambiguity drops both competing target polygons.
    a=gpd.GeoDataFrame({"id":["1","2"],"name":["one","two"]},geometry=[box(0,0,1,1),box(0,0,1,1)],crs=6933)
    assert not geometry_match(a,b)[0]
    assert admitted({("native","","")},True)=="native"
    assert admitted({("native","absent","")},True) is None
    assert admitted({("native","",""),("introduced","present","established")},True) is None
    assert admitted({("introduced","","established")},True) is None
    assert admitted({("introduced","present","established")},True)=="introduced"
    assert admitted({("introduced","present","")},True) is None
    assert admitted({("introduced","present","")},False)=="introduced"
    assert admitted({("introduced","present","established"),("native","present","")},False) is None
    assert admitted({("introduced","present","established"),("introduced","absent","")},False) is None
    # Author-format transport test; whitespace within a quoted field is data.
    fixture='location "locationID" "taxon" "establishmentMeans" "occurrenceStatus" "degreeOfEstablishment" "datasetName"\n"New Zealand" 3 "Xyleborus affinis" "introduced" "present" "established" "Dataset name with spaces"\n'
    rr=csv.DictReader(io.StringIO(fixture),delimiter=" ",quotechar='"',strict=True)
    row=next(rr)
    assert row["location"]=="New Zealand" and row["taxon"]=="Xyleborus affinis" and row["datasetName"]=="Dataset name with spaces"
    assert admitted({classify(row)},True)=="introduced" and None not in row
    print("PASS spatial many-to-one, shared botanical code exclusion, presence and establishment gates, author write.table transport")
def main():
    import pandas as pd,pyreadr
    report={"status":"SOURCE_INTAKE","files":{},"analysis_type":"native_range_checklist_semantics_auxiliary","strict_original_paired_species_frozen":0,"old_scores_recomputed":False,"raw_biological_rows_exported":False}
    try:
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)
            # Geography is selected without reading beetle statuses or plant values.
            cross=frozen_crosswalk(report)
            report["files"]["SInAS_3.2.csv"]=fetch_big("SInAS_3.2.csv",p/"SInAS_3.2.csv")
            if report["files"]["SInAS_3.2.csv"]["sha256"]!="9061b49bebacf763241cca3be7bacffeb748ad3b43a51da59324981de3d0cdd5":raise ValueError("frozen CSV digest drift")
            _,z,f,md5=next(x for x in ZEN if x[0]=="2026 taxonomy")
            mapping,qa=taxonomy(download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5))
            report["taxonomy_audit"]=qa
            states=collections.defaultdict(set);source_names=collections.defaultdict(set);q=collections.Counter();vocab=collections.Counter()
            with (p/"SInAS_3.2.csv").open(encoding="utf-8-sig",newline="") as file:
                # Authors' MergeDatabases.r writes via write.table(row.names=FALSE),
                # whose default separator is one space and quote character is ".
                # Require the exact column names before interpreting any source rows.
                rd=csv.DictReader(file,delimiter=" ",quotechar='"',strict=True)
                required={"location","locationID","taxon","establishmentMeans","occurrenceStatus","degreeOfEstablishment","datasetName"}
                if not required<=set(rd.fieldnames) or len(set(rd.fieldnames))!=len(rd.fieldnames):
                    raise ValueError("SInAS write.table schema drift "+str(rd.fieldnames))
                report["sinas_fields"]=rd.fieldnames
                report["sinas_transport_format"]="R write.table space separated quoted fields"
                for row in rd:
                    q["all_rows"]+=1
                    if None in row or any(v is None for v in row.values()):
                        raise ValueError("SInAS write.table record width mismatch at row "+str(q["all_rows"]))
                    # SInAS standardized names have no authorities; do not collapse
                    # infraspecific names or arbitrary prefixes in occurrence data.
                    name=norm(row["taxon"])
                    if not re.fullmatch(r"[A-Z][a-zA-Z-]+ [a-z][a-z-]+",name):continue
                    s=mapping.get(bn(name))
                    if not s:continue
                    q["accepted_beetle_rows"]+=1
                    v=classify(row);vocab["|".join(v)]+=1
                    k=ident(row["locationID"])
                    if k not in cross:continue
                    if norm(row["location"])!=cross[k][0]:raise ValueError("SInAS source location ID/name mismatch")
                    q["aligned_beetle_rows"]+=1
                    states[(s,k)].add(v);source_names[(s,k)].add(norm(row["datasetName"]))
            report["sinas_counts"]=dict(q);report["sinas_matched_beetle_status_vocabulary"]=dict(vocab)
            report["native_range_checklist_pairs_with_blank_occurrence"]=sum(any(x[0]=="native" and x[1]=="" for x in v) and admitted(v,True)=="native" for v in states.values())
            assert len(cross)==100 and q["all_rows"]==425601 and q["accepted_beetle_rows"]==928 and q["aligned_beetle_rows"]==507
            report["mapped_positive_source_record_counts"]={str(strict):dict(collections.Counter(admitted(v,strict) or "excluded" for v in states.values())) for strict in [True,False]}
            report["matched_beetle_source_datasets"]=dict(collections.Counter(x for k,v in source_names.items() if admitted(states[k],False) for x in v if x))
            old={};sources={}
            for label,z,f,md5 in original.HOSTS+[(NEW,RECORD,FILENAME,"f408498f5c4d68f794c3b59456b07624")]:
                fp=p/f;original.download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",fp,md5=md5)
                links,keys,_=original.read_links(fp,label)
                if label==NEW:
                    ex,a=overlap_audit(old,keys);assert a["total_new_excluded_union"]==10
                    links={s:h for s,h in links.items() if s not in ex}
                else:old[label]=keys
                sources[label]=links
            by=collections.defaultdict(list)
            for links in sources.values():
                for name,h in links.items():
                    if bn(name) in mapping:by[mapping[bn(name)]].append(set(h))
            uniq={s:h[0] for s,h in by.items() if len(h)==1};assert len(uniq)==2709
            ids=set(uniq)&{s for (s,k),v in states.items() if admitted(v,False)}
            report["host_record_matched_ids"]=len(ids)
            if not ids:raise ValueError("no eligible SInAS host-bearing records")
            wanted=set().union(*(uniq[s] for s in ids))
            for f,(size,sha) in original.WCVP.items():
                report["files"][f]=original.download(f"https://raw.githubusercontent.com/matildabrown/rWCVPdata/{original.WCVP_COMMIT}/data/{f}",p/f,git_sha=sha,size=size)
            n=pyreadr.read_r(str(p/"wcvp_names.rda"))["wcvp_names"]
            d=pyreadr.read_r(str(p/"wcvp_distributions.rda"))["wcvp_distributions"]
            n=n.loc[n.taxon_name.isin(wanted)&n.taxon_rank.astype(str).str.lower().eq("species")&n.taxon_status.astype(str).str.lower().eq("accepted")].copy()
            n=n.loc[~n.taxon_name.isin(set(n.loc[n.taxon_name.duplicated(False),"taxon_name"]))]
            n=n.loc[n.lifeform_description.fillna("").astype(str).str.contains(r"\btree\b",case=False,regex=True)]
            assert not n.plant_name_id.duplicated().any()
            d=d.loc[d.plant_name_id.isin(n.plant_name_id),["plant_name_id","area_code_l3","introduced","extinct","location_doubtful"]].copy()
            for k in ["introduced","extinct","location_doubtful"]:
                x=pd.to_numeric(d[k],errors="coerce");assert x.notna().all() and set(x.unique())<={0,1};d[k]=x
            d=d.loc[d.extinct.eq(0)&d.location_doubtful.eq(0)&d.area_code_l3.astype(str).str.fullmatch(r"[A-Z0-9]{3}")]
            m=d.merge(n[["plant_name_id","taxon_name"]],on="plant_name_id",validate="many_to_one")
            native_global=set(m.loc[m.introduced.eq(0),"taxon_name"])
            repertoires={s:uniq[s]&native_global for s in ids if uniq[s]&native_global and len(uniq[s]&native_global)/len(uniq[s])>=.8}
            plants={}
            for k,v in cross.items():
                sub=m.loc[m.area_code_l3.isin(v[1])]
                plants[k]=(set(sub.loc[sub.introduced.eq(0),"taxon_name"]),set(sub.loc[sub.introduced.eq(1),"taxon_name"]))
            report["mapped_tree_names"]=len(native_global);report["eligible_host_repertoire_ids"]=len(repertoires)
            report["auxiliary_native_checklist_vs_explicitly_established"]=reduce_pairs(states,repertoires,plants,True)
            report["auxiliary_native_checklist_vs_present_including_unknown_establishment"]=reduce_pairs(states,repertoires,plants,False)
            report["status"]="AUXILIARY_DESCRIPTIVE_SCORE_COMPLETE" if report["auxiliary_native_checklist_vs_explicitly_established"]["paired_species"]>=10 else "LIMITED_AUXILIARY_PAIR_SUPPORT"
    except Exception as e:report["status"]="SOURCE_OR_SCHEMA_STOP";report["reason"]=type(e).__name__+": "+str(e)[:700]
    pathlib.Path("sinas_native_checklist_aux_receipt.json").write_text(json.dumps(report,indent=2))
    # Geometry metadata preserved in artifact; concise logs.
    print(json.dumps({k:v for k,v in report.items() if k!="crosswalk"},sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:tests()
    else:main()
