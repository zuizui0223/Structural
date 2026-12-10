#!/usr/bin/env python3
"""Separate descriptive analysis by literal author sap code, not a recoding."""
import collections,csv,io,json,pathlib,sys
from lettenmaier_positive_host_breadth_partition import (
    M,get_source,original_log_metadata,HEADER,AGES,nvalue,run_partition,test as old_test
)
# Article names three hosts and their different start years. The source
# labels are abbreviations. Audit article host-specific count concordance.
HOST={"Bee":"beech","Fir":"fir","Spr":"spruce"}
PUBLISHED={"beech":(8282,219),"fir":(11506,198),"spruce":(15271,155)}

def prepare(rows):
    logs=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for p,l,y,h,s,n,flag in rows:
        age=y-2012-(h=="spruce")
        if age in AGES:logs[(p,l,h)][age][s]+=n
    fixed={k:v for k,v in logs.items() if set(v)==set(AGES)}
    by=collections.defaultdict(list)
    for k in sorted(fixed):by[k[2]].append(k)
    sup={"positive_log_keys":len(logs),"complete_log_keys":len(fixed),
        "complete_logs_by_host":{k:len(v) for k,v in sorted(by.items())},
        "complete_plot_labels":len({p for p,l,h in fixed}),
        "retained_adults":sum(sum(c.values()) for d in fixed.values() for c in d.values())}
    if set(by)!=set(HOST.values()) or min(map(len,by.values()))<4:
        return {"status":"LIMITED_COMPLETE_POSITIVE_HOST_SUPPORT","support":sup}
    return {"status":"DESCRIPTIVE_CODED_SCOPE_COMPLETE","support":sup,
            "breadth_partition":run_partition(fixed,by)}

def main():
    r={"status":"SOURCE_INTAKE","analysis_type":"literal_author_code_scope_sensitivity",
       "sap_code_semantics_inferred":False,"strict_previous_scope_stop_preserved":True,
       "wide_matrix_opened":False,"old_scores_recomputed":False,"raw_rows_exported":False}
    try:
        raw=get_source(*M["raw"])
        r["source_grain"]=original_log_metadata(raw)
        rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),delimiter=";")
        assert rd.fieldnames==HEADER
        rows=[];states=collections.defaultdict(set);counts=collections.Counter()
        for q in rd:
            assert None not in q and all(q[k] is not None for k in HEADER)
            s=q["spec"].strip();flag=q["sap"].strip();h=HOST[q["tree"].strip()]
            n=nvalue(q["n"]);assert n>0 and flag in {"0","1"} and s
            rows.append((q["plot"].strip(),q["log"].strip(),int(q["year"]),h,s,n,flag))
            counts[flag]+=n;states[s].add(flag)
        assert len(rows)==7738 and counts=={"0":3988,"1":35059}
        assert all(len(v)==1 for v in states.values())
        assert collections.Counter(next(iter(v)) for v in states.values())=={"0":263,"1":297}
        concordance={}
        for h,(n,s) in PUBLISHED.items():
            rr=[q for q in rows if q[3]==h and q[6]=="1"]
            concordance[h]={"code_1_adults":sum(q[5] for q in rr),"code_1_taxa":len({q[4] for q in rr}),
                            "published_adults":n,"published_taxa":s}
        r["code_1_host_count_concordance"]=concordance
        r["all_published_host_counts_match"]=all(q["code_1_adults"]==q["published_adults"] and q["code_1_taxa"]==q["published_taxa"] for q in concordance.values())
        # No inference of the meaning of the numeric code. Analyze all
        # three fixed scope labels regardless of their effect directions.
        r["scopes"]={label:prepare([q for q in rows if label=="all" or q[6]==label]) for label in ["all","0","1"]}
        r["status"]="CODED_SCOPE_DIAGNOSTIC_COMPLETE"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:600]
    pathlib.Path("lettenmaier_coded_scope_host_breadth_receipt.json").write_text(json.dumps(r,indent=2))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:old_test()
    else:main()
