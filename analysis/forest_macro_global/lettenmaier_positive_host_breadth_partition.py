#!/usr/bin/env python3
"""Independent experiment, standalone positive-record host breadth.
No wide-matrix join, no age/calendar causal separation.
"""
import collections,csv,io,json,math,pathlib,re,sys
from statistics import mean
import numpy as np
from lettenmaier_12year_source_log_method_gate import M,get_source,original_log_metadata
from lettenmaier_12year_author_code_source_identity import CODE_FILES,get_code
HEADER=["id","block","plot","log","year","month","tree","canopy","edv_code","spec","familia","n","sap","N","E"]
# The only explicit source admission for the biological score is:
# exactly the paper's 297 species and 35059 individuals using either
# the complete named positive table, or a single explicitly labeled
# saproxylic class if the table includes non-saproxylic records.
# The latter must be unambiguous literal words, not numeric values
# interpreted by count matching. No count-matching search for subsets.
YES={"yes","true","ja","saproxylic"}
NO={"no","false","nein","non-saproxylic","non saproxylic","nonsaproxylic"}
TREE={"beech":"beech","fagus":"beech","fagus sylvatica":"beech","buche":"beech",
      "fir":"fir","abies":"fir","abies alba":"fir","tanne":"fir",
      "spruce":"spruce","picea":"spruce","picea abies":"spruce","fichte":"spruce"}
AGES=tuple(range(1,7))
DRAW=128
SEED=20261206

def nvalue(s):
    v=float(s)
    if not math.isfinite(v) or v<0 or not v.is_integer():raise ValueError("noninteger adult count")
    return int(v)
def classify(s):
    s=s.strip().casefold()
    if s in YES:return True
    if s in NO:return False
    return None

def intake(raw,r):
    r["source_grain"]=original_log_metadata(raw)
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),delimiter=";")
    if rd.fieldnames!=HEADER:raise ValueError("source header changed")
    rows=[];vocab=collections.Counter();scopes=collections.defaultdict(set);tree_vocab=collections.Counter()
    for q in rd:
        if None in q or any(q[k] is None for k in HEADER):raise ValueError("source row width")
        n=nvalue(q["n"]);s=q["spec"].strip()
        if n>0 and (not s or s.casefold() in {"na","nan","none","unknown","null"}):raise ValueError("positive unidentified species label")
        if not n:continue
        flag=q["sap"].strip();vocab[flag]+=n;scopes[flag].add(s)
        tree=q["tree"].strip();tree_vocab[tree]+=1
        rows.append((q["plot"].strip(),q["log"].strip(),int(q["year"]),tree,s,n,flag))
    r["scope_audit"]={"positive_rows":len(rows),"total_count":sum(x[5] for x in rows),"literal_taxa":len({x[4] for x in rows}),
        "flag_values":{k:{"adult_count":n,"taxon_labels":len(scopes[k]),"explicit":classify(k)} for k,n in sorted(vocab.items())},
        "tree_label_row_counts":dict(tree_vocab)}
    # Counts and the published species total must agree without selecting
    # an arbitrary subset. If a literal explicit saproxylic flag is
    # available, use it only; otherwise accept complete positive scope
    # only if both totals agree exactly with the original article.
    if vocab and all(classify(k) is not None for k in vocab) and any(classify(k) for k in vocab):
        states=collections.defaultdict(set)
        for _,_,_,_,s,_,flag in rows:states[s].add(classify(flag))
        if any(len(v)>1 for v in states.values()):raise ValueError("conflicting author saproxylic labels")
        rows=[x for x in rows if classify(x[6])]
        r["scope_rule"]="literal_explicit_saproxylic_flag"
    else:
        r["scope_rule"]="entire_positive_named_source_only"
    q={"adults":sum(x[5] for x in rows),"taxa":len({x[4] for x in rows})}
    r["selected_scope"]=q
    if q!={"adults":35059,"taxa":297}:
        r["status"]="SOURCE_SCOPE_TOTAL_MISMATCH_NO_EFFECT";return None
    logs=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for p,l,y,tree,s,n,flag in rows:
        host=TREE.get(tree.casefold())
        if host is None:raise ValueError("unverified source host vocabulary: "+str(tree_vocab))
        # Paper states age1 in 2013 for fir/beech, age0 for spruce.
        age=y-2012-(host=="spruce")
        if age in AGES:logs[(p,l,host)][age][s]+=n
    fixed={k:v for k,v in logs.items() if set(v)==set(AGES)}
    by=collections.defaultdict(list)
    for k in sorted(fixed):by[k[2]].append(k)
    r["support"]={"positive_log_keys_age_1_to_6":len(logs),"positive_complete_log_keys":len(fixed),
        "complete_logs_by_host":{k:len(v) for k,v in sorted(by.items())},
        "complete_plot_labels":len({p for p,l,h in fixed}),
        "retained_adults":sum(sum(c.values()) for d in fixed.values() for c in d.values()),
        "age_classes":[[1,2,3],[4,5,6]],"calendar_year_alias_remains":True}
    if set(by)!={"beech","fir","spruce"} or min(map(len,by.values()))<4:
        r["status"]="LIMITED_COMPLETE_POSITIVE_HOST_SUPPORT";return None
    return fixed,by

def breadth(counts):
    """Expected number of host categories represented by two distinct
    positive log-age records (without replacement), 1--2."""
    total=sum(counts)
    if total<2:return None
    return 2-sum(v*(v-1) for v in counts)/(total*(total-1))

def partition(a,b):
    common=set(a)&set(b);only_a=set(a)-set(b);only_b=set(b)-set(a)
    if not common or not a or not b:return None
    ca=mean(a[k] for k in common);cb=mean(b[k] for k in common)
    A=mean(a.values());B=mean(b.values())
    ta=(sum(a[k]-ca for k in only_a))/len(a)
    tb=(sum(b[k]-cb for k in only_b))/len(b)
    assert abs((B-A)-((cb-ca)+tb-ta))<1e-12
    return {"early_species":len(a),"late_species":len(b),"shared_species":len(common),
        "early_only_species":len(only_a),"late_only_species":len(only_b),
        "early_breadth":A,"late_breadth":B,"delta":B-A,
        "shared_early_breadth":ca,"shared_late_breadth":cb,"within_shared":cb-ca,
        "late_specific_term":tb,"early_specific_term":-ta,"turnover_term":tb-ta,
        "shared_increase":sum(b[k]>a[k]+1e-12 for k in common),
        "shared_decrease":sum(b[k]<a[k]-1e-12 for k in common),
        "shared_tie":sum(abs(b[k]-a[k])<=1e-12 for k in common)}

def run_partition(fixed,by):
    m=min(map(len,by.values()));hosts=sorted(by)
    rng=np.random.default_rng(SEED)
    seen=set()
    ncomb=math.prod(math.comb(len(by[h]),m) for h in hosts)
    draws=min(DRAW,ncomb)
    while len(seen)<draws:
        seen.add(tuple(tuple(sorted(rng.choice(len(by[h]),m,replace=False).tolist())) for h in hosts))
    out=[]
    for sub in sorted(seen):
        # A positive log-age contributes at most one record per taxon,
        # not an individual count. Exactly m complete physical logs per
        # host, same in both ages. Positive samples only.
        phases=[collections.defaultdict(lambda:[0]*len(hosts)) for _ in range(2)]
        for j,h in enumerate(hosts):
            for i in sub[j]:
                for age,c in fixed[by[h][i]].items():
                    for s in c:phases[int(age>=4)][s][j]+=1
        scores=[{s:b for s,c in d.items() if (b:=breadth(c)) is not None} for d in phases]
        q=partition(*scores)
        if q is None:continue
        out.append(q)
    if len(out)!=draws:raise ValueError("insufficient shared taxa in one fixed draw")
    def stat(k):
        v=[x[k] for x in out]
        return {"mean":mean(v),"min":min(v),"max":max(v),"positive":sum(a>1e-12 for a in v),"negative":sum(a< -1e-12 for a in v)}
    return {"draws":draws,"matched_complete_logs_per_host":m,
        "log_age_cells_per_host_per_phase":m*3,
        "summary":{k:stat(k) for k in out[0]}}
def test():
    assert breadth([2,0,0])==1 and breadth([1,1,0])==2
    q=partition({"a":1,"b":1.2},{"a":1.5,"c":1.6})
    assert abs(q["delta"]-(q["within_shared"]+q["turnover_term"]))<1e-12
    assert classify("1") is None
    c={("p",str(i),h):{a:collections.Counter({"x":1, "s"+str(i):1}) for a in AGES}
       for h in ["beech","fir","spruce"] for i in range(4)}
    by={h:sorted(k for k in c if k[2]==h) for h in ["beech","fir","spruce"]}
    assert run_partition(c,by)["summary"]["delta"]["mean"]==0
    print("PASS exact rarefied breadth, turnover identity, fixed-support no-trend control")
def main():
    r={"status":"SOURCE_INTAKE","analysis_type":"standalone_positive_host_breadth_partition","wide_matrix_opened":False,"old_scores_recomputed":False,"raw_rows_exported":False}
    try:
        raw=get_source(*M["raw"])
        q=intake(raw,r)
        if q is not None:
            r["breadth_partition"]=run_partition(*q)
            r["status"]="DESCRIPTIVE_POSITIVE_BREADTH_PARTITION_COMPLETE"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:800]
    pathlib.Path("lettenmaier_positive_host_breadth_receipt.json").write_text(json.dumps(r,indent=2))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
