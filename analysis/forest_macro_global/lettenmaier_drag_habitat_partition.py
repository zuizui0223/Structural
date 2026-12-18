#!/usr/bin/env python3
"""Post-outcome explanatory accounting: Drag habitat x Lettenmaier breadth terms.
Every unclassified taxon retained. No names, raw counts or plot IDs exported.
"""
import collections,csv,hashlib,io,json,math,pathlib,re,sys
from statistics import mean
import numpy as np
from lettenmaier_positive_host_breadth_partition import M,get_source,original_log_metadata,HEADER,AGES,DRAW,SEED,nvalue,breadth,partition
from lettenmaier_coded_scope_host_breadth import HOST,PUBLISHED
GROUPS=("bark","fungi","mould","wood","unmatched")
P=pathlib.Path(__file__).with_name("drag_2022_habitat_hash_projection.tsv")
SHA="f8f28add65a37ee3f54f270844018f0969b0fb1954b6590aa9add0519eb63d3a"
def canonical(s):
    s=" ".join(s.strip().replace("_"," ").split())
    return s.casefold() if re.fullmatch(r"[A-Z][A-Za-z-]+ [a-z][a-z-]+",s) else None
def key(s):
    c=canonical(s)
    return hashlib.sha256(c.encode()).hexdigest()[:16] if c else None
def reference():
    b=P.read_bytes();assert hashlib.sha256(b).hexdigest()==SHA
    r={}
    for line in b.decode().splitlines():
        h,ss=line.split("\t")
        for k in ss.split():
            assert k not in r and re.fullmatch(r"[0-9a-f]{16}",k)
            r[k]=h
    assert collections.Counter(r.values())=={"bark":80,"fungi":52,"mould":35,"wood":66}
    return r
def load(raw,report):
    report["metadata"]=original_log_metadata(raw)
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")),delimiter=";")
    assert rd.fieldnames==HEADER
    states=collections.defaultdict(set); rows=[];adult=collections.Counter()
    for q in rd:
        assert None not in q and all(q[k] is not None for k in HEADER)
        s=q["spec"].strip();f=q["sap"].strip();h=HOST[q["tree"].strip()];n=nvalue(q["n"])
        assert n>0 and s and f in {"0","1"}
        states[s].add(f);adult[f]+=n
        if f=="1":rows.append((q["plot"].strip(),q["log"].strip(),int(q["year"]),h,s,n))
    assert adult=={"0":3988,"1":35059} and all(len(v)==1 for v in states.values())
    assert collections.Counter(next(iter(v)) for v in states.values())=={"0":263,"1":297}
    for h,(n,s) in PUBLISHED.items():
        rr=[q for q in rows if q[3]==h]
        assert (sum(q[5] for q in rr),len({q[4] for q in rr}))==(n,s)
    ref=reference();taxa=sorted({r[4] for r in rows})
    groups={};ks=collections.defaultdict(list)
    for s in taxa:
        k=key(s)
        if k:ks[k].append(s)
    # Exclude ambiguity from classification, not response.
    for s in taxa:
        k=key(s);groups[s]=ref.get(k,"unmatched") if k and len(ks[k])==1 else "unmatched"
    report["all_scope_labels_by_habitat"]=dict(collections.Counter(groups.values()))
    report["ambiguous_hash_groups_in_source"]=sum(len(v)>1 for v in ks.values())
    report["unparseable_source_labels"]=sum(key(s) is None for s in taxa)
    report["all_scope_adults_by_habitat"]=dict(collections.Counter({g:sum(r[5] for r in rows if groups[r[4]]==g) for g in GROUPS}))
    logs=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for p,l,y,h,s,n in rows:
        age=y-2012-(h=="spruce")
        if age in AGES:logs[(p,l,h)][age][s]+=n
    fixed={k:v for k,v in logs.items() if set(v)==set(AGES)}
    by=collections.defaultdict(list)
    for k in sorted(fixed):by[k[2]].append(k)
    assert {h:len(v) for h,v in by.items()}=={"beech":18,"fir":19,"spruce":9}
    assert sum(sum(c.values()) for d in fixed.values() for c in d.values())==28673
    return fixed,by,groups
def per_draw(a,b,g):
    sh=set(a)&set(b);eo=set(a)-set(b);lo=set(b)-set(a)
    orig=partition(a,b)
    assert orig is not None
    ca=mean(a[s] for s in sorted(sh));cb=mean(b[s] for s in sorted(sh))
    out={}
    for h in GROUPS:
        c=sorted(s for s in sh if g[s]==h);e=sorted(s for s in eo if g[s]==h);l=sorted(s for s in lo if g[s]==h)
        w=sum(b[s]-a[s] for s in c)/len(sh)
        ep=sum(ca-a[s] for s in e)/len(a)
        lp=sum(b[s]-cb for s in l)/len(b)
        out[h]={"shared_n":len(c),"early_only_n":len(e),"late_only_n":len(l),
          "early_n":len(c)+len(e),"late_n":len(c)+len(l),
          "early_only_fraction_of_early":len(e)/(len(c)+len(e)) if c or e else None,
          "late_only_fraction_of_late":len(l)/(len(c)+len(l)) if c or l else None,
          "within_shared_mean_change":mean(b[s]-a[s] for s in c) if c else None,
          "within_shared_contribution":w,"early_specific_contribution":ep,"late_specific_contribution":lp,
          "composition_contribution":ep+lp,"total_contribution":w+ep+lp}
    for x,y in [("within_shared_contribution","within_shared"),("early_specific_contribution","early_specific_term"),("late_specific_contribution","late_specific_term"),("total_contribution","delta")]:
        assert abs(sum(v[x] for v in out.values())-orig[y])<1e-12
    return out,orig
def stats(vals):
    z=[v for v in vals if v is not None]
    return {"mean":mean(z) if z else None,"min":min(z) if z else None,"max":max(z) if z else None,"defined_draws":len(z),"positive":sum(v>1e-12 for v in z),"negative":sum(v< -1e-12 for v in z)}
def analyze(fixed,by,g):
    m=min(map(len,by.values()));hosts=sorted(by);rng=np.random.default_rng(SEED);seen=set()
    while len(seen)<min(DRAW,math.prod(math.comb(len(by[h]),m) for h in hosts)):
        seen.add(tuple(tuple(sorted(rng.choice(len(by[h]),m,replace=False).tolist())) for h in hosts))
    draws=[];orig=[];cov=[];record_mix=[]
    for sub in sorted(seen):
        phases=[collections.defaultdict(lambda:[0]*len(hosts)) for _ in range(2)]
        adults=[collections.Counter(),collections.Counter()]
        for j,h in enumerate(hosts):
            for i in sub[j]:
                for age,c in fixed[by[h][i]].items():
                    for s,n in c.items():
                        phases[int(age>=4)][s][j]+=1
                        adults[int(age>=4)][g[s]]+=n
        a,b=[{s:v for s,c in ph.items() if (v:=breadth(c)) is not None} for ph in phases]
        d,q=per_draw(a,b,g);draws.append(d);orig.append(q)
        cov.append({"early":1-d["unmatched"]["early_n"]/len(a),"late":1-d["unmatched"]["late_n"]/len(b),"shared":1-d["unmatched"]["shared_n"]/q["shared_species"]})
        mix={}
        for h in GROUPS:
            x=sum(sum(v) for s,v in phases[0].items() if g[s]==h)
            y=sum(sum(v) for s,v in phases[1].items() if g[s]==h)
            t0=sum(sum(v) for v in phases[0].values());t1=sum(sum(v) for v in phases[1].values())
            mix[h]={"early_positive_record_share":x/t0,"late_positive_record_share":y/t1,"change_positive_record_share":y/t1-x/t0,
                    "early_adult_share":adults[0][h]/sum(adults[0].values()),"late_adult_share":adults[1][h]/sum(adults[1].values()),
                    "change_adult_share":adults[1][h]/sum(adults[1].values())-adults[0][h]/sum(adults[0].values())}
        record_mix.append(mix)
    result={"draws":len(draws),"matched_logs_per_host":m,
      "eligible_trait_coverage":{k:stats([v[k] for v in cov]) for k in cov[0]},
      "prior_aggregate_invariants":{k:mean(v[k] for v in orig) for k in ["delta","within_shared","early_specific_term","late_specific_term","turnover_term"]},
      "by_habitat":{h:{k:stats([v[h][k] for v in draws]) for k in draws[0][h]} for h in GROUPS},
      "record_composition":{h:{k:stats([v[h][k] for v in record_mix]) for k in record_mix[0][h]} for h in GROUPS}}
    assert abs(result["prior_aggregate_invariants"]["delta"]-(-.026778085235973862))<1e-12
    assert abs(result["prior_aggregate_invariants"]["within_shared"]-(-.09450254197531673))<1e-12
    assert abs(result["prior_aggregate_invariants"]["turnover_term"]-.06772445673934285)<1e-12
    return result
def test():
    assert key("Ips_typographus")==key("Ips typographus") and key("Ips sp. 1") is None
    assert len(reference())==233
    a={"a":1.5,"b":1.0};b={"a":1.25,"c":2.0};g={"a":"bark","b":"wood","c":"unmatched"}
    q,orig=per_draw(a,b,g)
    assert abs(q["bark"]["within_shared_contribution"]+.25)<1e-12
    assert abs(sum(x["total_contribution"] for x in q.values())-orig["delta"])<1e-12
    print("PASS normalized label projection, additive habitat partition, unmatched retention")
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:
        r={"status":"SOURCE_INTAKE","analysis_type":"post_outcome_habitat_accounting","scope":"literal sap=1, numerical author totals concordant; code meaning not independently verified","raw_rows_exported":False,"wide_matrix_opened":False,"previous_outcome_readjudicated":False}
        try:
            # One transport-only retry after original 40s read timeout.
            # Same exact published file, byte count, MD5, no alternate endpoint.
            import urllib.request,urllib.parse
            filename,size,digest=M["raw"]
            url=f"https://zenodo.org/records/17337484/files/{filename}?download=1"
            req=urllib.request.Request(url,headers={"User-Agent":"Structural-source-only-log-method-2026/1.0"})
            with urllib.request.urlopen(req,timeout=90) as response:
                if response.status!=200 or urllib.parse.urlsplit(response.url).hostname!="zenodo.org":
                    raise ValueError("publisher response identity changed")
                raw=response.read(size+1)
            if len(raw)!=size or hashlib.md5(raw).hexdigest()!=digest:
                raise ValueError("publisher file identity changed")
            r["original_source_sha256"]=hashlib.sha256(raw).hexdigest()
            f,b,g=load(raw,r)
            r["result"]=analyze(f,b,g)
            r["status"]="DESCRIPTIVE_HABITAT_ACCOUNTING_COMPLETE"
        except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:400]
        pathlib.Path("lettenmaier_drag_habitat_partition_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
        print(json.dumps(r,sort_keys=True))
