#!/usr/bin/env python3
"""One new global resource-portfolio lane. No historical beetle responses."""
import argparse, collections, hashlib, itertools, json, math, pathlib, re, tempfile, urllib.request
from statistics import mean

HOSTS = [
 ("Xyleborini", "7326500", "Complete_dataset_Xyleborini.xlsx","8a6246d7971bfc75eecd3ce6439c2324"),
 ("16 tribes", "13253330","Complete_dataset_sixteen_Tribes_1.1.xlsx","9447f64470b6c808106ddfcad0fe68df"),
 ("5 tribes","15100558","Complete_dataset_conifers_Tribes.xlsx","c150c6a6c813e845877eff719f1fcfc3"),
]
WCVP_COMMIT="c0c0be70f7b27afcf59a253d0a374e102bee293d"
WCVP = {
 "wcvp_names.rda": (50703420,"f86957610091162870dfce97b5686d06e0f9b488"),
 "wcvp_distributions.rda": (8592108,"6c5fcbdf42590e87e10db204e548712fdbc04769")
}
def expected_genera(global_genus, h):
    n=len(global_genus)
    if not 1<=h<=n: raise ValueError("h outside repertoire")
    den=math.comb(n,h)
    return sum(1-(math.comb(n-k,h)/den if n-k>=h else 0) for k in collections.Counter(global_genus).values())
def portfolio(links, native_areas, genus):
    """links: known matched tree species per beetle. Geography is plant checklist only."""
    result=[]
    for beetle, hosts in links.items():
        hosts=sorted(set(hosts))
        n=len(hosts); ng=len({genus[p] for p in hosts})
        if n<3 or ng<2: continue
        areas=collections.defaultdict(set)
        for p in hosts:
            for a in native_areas[p]: areas[a].add(p)
        cells=[]
        g=[genus[p] for p in hosts]
        for a, hset in areas.items():
            h=len(hset)
            if not 2<=h<n: continue # exclude mechanical equality at h=1 or h=n
            observed=len({genus[p] for p in hset})
            expectation=expected_genera(g,h)
            cells.append((observed-expectation,observed,h,expectation))
        if len(cells)<3: continue
        result.append({"beetle":beetle,"global_host_species":n,"global_host_genera":ng,
                       "eligible_areas":len(cells),"delta":mean(x[0] for x in cells),
                       "local_one_genus_fraction":mean(x[1]==1 for x in cells),
                       "local_genus_count":mean(x[1] for x in cells)})
    return result
def summarize(r):
    if not r: return {"n_species":0}
    return {"n_species":len(r),"eligible_species_area_cells_DEPENDENT":sum(x["eligible_areas"] for x in r),
      "species_equal_delta_observed_minus_expected_genera":mean(x["delta"] for x in r),
      "species_negative":sum(x["delta"]< -1e-10 for x in r),
      "species_positive":sum(x["delta"]> 1e-10 for x in r),
      "species_tied":sum(abs(x["delta"])<=1e-10 for x in r),
      "species_equal_one_genus_fraction":mean(x["local_one_genus_fraction"] for x in r),
      "species_equal_mean_local_genera":mean(x["local_genus_count"] for x in r)}
def selftest():
    g=["A","A","B","B"]
    explicit=mean(len(set(v)) for v in itertools.combinations(g,2))
    assert abs(expected_genera(g,2)-explicit)<1e-12
    assert abs(explicit-5/3)<1e-12
    assert expected_genera(g,4)==2
    links={"b":list("abcd")}
    genus=dict(zip("abcd",g))
    cl={"a":{"x","y"},"b":{"x","y"},"c":{"z"},"d":{"z"}}
    mixed={"a":{"x","y"},"c":{"x","y"},"b":{"z"},"d":{"z"}}
    a=portfolio(links,cl,genus)[0]; b=portfolio(links,mixed,genus)[0]
    assert abs(a["delta"]+2/3)<1e-12 and abs(b["delta"]-1/3)<1e-12
    assert host_name("Banksia","Banksia grandis Willd.")=="Banksia grandis"
    assert host_name("Syzygium","Syzygium aromaticum (L.) Merr. & L.M.Perry")=="Syzygium aromaticum"
    assert host_name("Pinus","Pinus sylvestris subsp. sylvestris")==None
    assert host_name("Pinus","Pinus sp.")==None
    assert host_name("Abies","Pinus sylvestris L.")==None
    print(json.dumps({"synthetic_checks":"PASS","exact_expected_genera_4_hosts_2_selected":explicit,
     "clustered_delta":a["delta"],"mixed_delta":b["delta"]}))
def download(url,path,md5=None,git_sha=None,size=None):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-academic-source-audit/1.0"}),timeout=120) as r:
        data=r.read()
    if size is not None and len(data)!=size: raise ValueError("source size mismatch")
    if md5 is not None and hashlib.md5(data).hexdigest()!=md5: raise ValueError("source MD5 mismatch")
    if git_sha is not None and hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()!=git_sha: raise ValueError("source git blob mismatch")
    path.write_bytes(data)
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def norm(s):return " ".join(str(s or "").strip().split())
def host_name(genus,species):
    # Source diagnostic confirmed separate bare genus and authored binomial.
    # Keep only explicit binomial and optional botanical authority. Do not
    # elevate infraspecific, unspecified, alternative or hybrid labels.
    g=norm(genus); s=norm(species)
    if not re.fullmatch(r"[A-Z][a-zA-Z-]+",g):return None
    if re.fullmatch(r"[a-z][a-z-]+",s):s=g+" "+s
    m=re.fullmatch(r"([A-Z][a-zA-Z-]+) ([a-z][a-z-]+)(?: (.+))?",s)
    if not m or m[1]!=g or m[2] in {"sp","spp","indet","unknown","cf","aff"}:return None
    tail=m[3] or ""
    if tail:
        if not re.match(r"(?:[A-Z]|\([A-Z])",tail):return None
        if re.search(r"\b(?:var|subsp|ssp|forma|cf|aff|sensu|auct|non|nom|cultivar)\b",tail,re.I):return None
        if not re.fullmatch(r"[\w .()&'’\-]+",tail,re.UNICODE):return None
    return m[1]+" "+m[2]
def read_links(path,source):
    import openpyxl
    w=openpyxl.load_workbook(path,read_only=True,data_only=True)
    # The descriptor names the Dataset worksheet; require exact semantic header.
    sheet=[s for s in w.sheetnames if s.strip().lower()=="dataset"]
    if len(sheet)!=1: raise ValueError("source Dataset sheet missing/ambiguous: "+str(w.sheetnames))
    rows=w[sheet[0]].values
    hdr=[norm(x).lower() for x in next(rows)]
    hdr=["host genus" if x=="hostgenus" else x for x in hdr]
    required=["species","host genus","host species","reference"]
    if any(hdr.count(k)!=1 for k in required):raise ValueError("author host columns unresolved: "+str(hdr))
    ix={k:hdr.index(k) for k in required}
    links=collections.defaultdict(set); raw_names=set(); counts=collections.Counter()
    for row in rows:
        vals={k:norm(row[i]) if i<len(row) else "" for k,i in ix.items()}
        sp=vals["species"]
        if not sp:continue
        # Retain literal published beetle key; no inferred accepted names.
        raw_names.add(sp); counts["beetle_named_rows"]+=1
        if not vals["reference"]:counts["missing_reference"]+=1;continue
        g0,s0=vals["host genus"],vals["host species"]
        h=host_name(g0,s0)
        if not h:counts["nonexact_species_host"]+=1;continue
        counts["exact_species_host_rows"]+=1;links[sp].add(h)
    w.close()
    return links,raw_names,{"source":source,"sheets":w.sheetnames,"header":hdr,
      "source_beetle_name_keys":len(raw_names),"beetle_keys_with_exact_host":len(links),"row_counts":dict(counts)}
def main(out, source_only=False):
    import pandas as pd, pyreadr
    report={"status":"SOURCE_INTAKE","source_manifest":{},"host_source_audits":[],
      "raw_source_exported":False,"historical_responses_reopened":False,
      "insect_occurrences_used":False,"forest_plot_effect_tested":False}
    try:
      with tempfile.TemporaryDirectory() as td:
        d=pathlib.Path(td); sources={}; seen=set()
        for label,zid,filename,md5 in HOSTS:
            p=d/filename
            url=f"https://zenodo.org/records/{zid}/files/{filename}?download=1"
            report["source_manifest"][label]=download(url,p,md5=md5)
            links,raw,audit=read_links(p,label);report["host_source_audits"].append(audit)
            if seen&raw: raise ValueError("literal beetle key overlap between published tribe panels")
            seen|=raw;sources[label]=links
        if not any(sources.values()):
            report["status"]="SOURCE_HOST_NAME_FORMAT_DIAGNOSTIC_ONLY"
            pathlib.Path(out).write_text(json.dumps(report,indent=2)); print(json.dumps(report,sort_keys=True)); return
        for filename,(size,sha) in WCVP.items():
            p=d/filename
            url=f"https://raw.githubusercontent.com/matildabrown/rWCVPdata/{WCVP_COMMIT}/data/{filename}"
            report["source_manifest"][filename]=download(url,p,git_sha=sha,size=size)
        n=pyreadr.read_r(str(d/"wcvp_names.rda"))["wcvp_names"]
        dd=pyreadr.read_r(str(d/"wcvp_distributions.rda"))["wcvp_distributions"]
        reqn=["plant_name_id","taxon_name","taxon_rank","taxon_status","genus","lifeform_description"]
        reqd=["plant_name_id","area_code_l3","introduced","extinct","location_doubtful"]
        if not set(reqn)<=set(n.columns) or not set(reqd)<=set(dd.columns):raise ValueError("WCVP source schema drift")
        report["wcvp_schema"]={"names_rows":len(n),"distributions_rows":len(dd),"rank_values":sorted(n.taxon_rank.dropna().astype(str).unique().tolist()),"status_values":sorted(n.taxon_status.dropna().astype(str).unique().tolist())}
        wanted=set().union(*(set().union(*v.values()) for v in sources.values()))
        n=n.loc[n.taxon_name.isin(wanted)&n.taxon_rank.astype(str).str.lower().eq("species")&n.taxon_status.astype(str).str.lower().eq("accepted"),reqn].copy()
        # Exclude ambiguous exact names, retain explicit tree lifeform only.
        ambiguous=set(n.loc[n.taxon_name.duplicated(False),"taxon_name"])
        n=n.loc[~n.taxon_name.isin(ambiguous)]
        report["unique_exact_accepted_host_names"]=len(n)
        report["unique_literal_host_names"]=len(wanted)
        n=n.loc[n.lifeform_description.fillna("").astype(str).str.contains(r"\btree\b",case=False,regex=True)].copy()
        if n.plant_name_id.duplicated().any():raise ValueError("duplicate accepted ID")
        report["exact_tree_host_names"]=len(n)
        # Author codes explicitly 0=native, extant and not doubtful.
        dd=dd.loc[dd.plant_name_id.isin(n.plant_name_id),reqd].copy()
        for field in ["introduced","extinct","location_doubtful"]:
            vals=pd.to_numeric(dd[field],errors="coerce")
            if vals.isna().any() or not set(vals.unique())<={0,1}:raise ValueError("WCVP unknown status codes "+field)
            dd=dd.loc[vals.eq(0)].copy()
        dd=dd.dropna(subset=["area_code_l3"])
        dd=dd.loc[dd.area_code_l3.astype(str).str.fullmatch(r"[A-Z0-9]{3}")]
        m=dd.merge(n,on="plant_name_id",validate="many_to_one")
        native_areas=m.groupby("taxon_name")["area_code_l3"].agg(set).to_dict()
        genus=n.set_index("taxon_name").genus.to_dict()
        report["mapped_tree_host_names_with_native_area"]=len(native_areas)
        report["native_botanical_areas"]=int(m.area_code_l3.nunique())
        report["native_tree_host_area_links"]=int(m[["taxon_name","area_code_l3"]].drop_duplicates().shape[0])
        # No comparison of unmatched links to inferred absence.
        report["matched_source_support"]={}
        eligible={}
        for label,links in sources.items():
            exact={s:set(h) for s,h in links.items()}
            mapped={s:h.intersection(native_areas) for s,h in exact.items()}
            # Fix >=80% exact-species host matching, not 80% of actual biological diet.
            ok={s:h for s,h in mapped.items() if len(h)>=3 and len(h)/len(exact[s])>=.8}
            eligible[label]=ok
            report["matched_source_support"][label]={"exact_host_beetle_keys":len(exact),
             "mapped_links":sum(map(len,mapped.values())),"exact_links":sum(map(len,exact.values())),
             "species_ge80percent_match_and_ge3_hosts":len(ok)}
        report["status"]="SOURCE_ADMISSION_COMPLETE_NO_SCORE" if source_only else "DESCRIPTIVE_PORTFOLIO_SCORE_COMPLETE"
        if not source_only:
            res={label:portfolio(h,native_areas,genus) for label,h in eligible.items()}
            report["panels"]={k:summarize(r) for k,r in res.items()}
            report["combined_descriptive"]=summarize([x for r in res.values() for x in r])
            if report["combined_descriptive"]["n_species"]<30:
                report["status"]="INSUFFICIENT_PORTFOLIO_SUPPORT_DESCRIPTIVE_ONLY"
    except Exception as e:
      report["status"]="SOURCE_OR_SCHEMA_STOP";report["reason"]=type(e).__name__+": "+str(e)[:500]
    pathlib.Path(out).write_text(json.dumps(report,indent=2))
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--source-only",action="store_true");p.add_argument("--out",default="receipt.json");a=p.parse_args()
    if a.test:selftest()
    else:main(a.out,a.source_only)
