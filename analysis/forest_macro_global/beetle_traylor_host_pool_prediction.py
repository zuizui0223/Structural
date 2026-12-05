#!/usr/bin/env python3
"""Held-tree prediction of realized exotic emergence composition using recorded host links."""
import collections,csv,hashlib,io,json,math,pathlib,tempfile,urllib.parse,sys
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
import global_host_portfolio as orig
from global_host_range_frequency_overlap_excluded import NEW,RECORD,FILENAME,overlap_audit
from beetle_taxonomy_regional_overlap import taxonomy,regional,bn
from beetle_distribution_source_admission import ZEN,download
from beetle_traylor_rearing_source_audit import get,API,EXPECTED
SOURCE="ambrosia per deadwood object data.csv"
SHA="fffd8951665033fa1a4930bd33650e29e5a12d709f687700f9cbcd67bcdda6a4"
EXPECTED_STUDIES={144:(76,11043,623),48:(15,60,255),64:(9,495,263),100:(41,165,2110)}
RIDGE=.05
def int_count(x):
    v=float(x)
    if not math.isfinite(v) or v<0 or v!=int(v):raise ValueError("invalid individual count")
    return int(v)
def load_rows(report):
    x=json.loads(get(API,3000000))
    assert str(x["id"])=="19206037" and str(x["conceptrecid"])=="19206036"
    f=[f for f in x["files"] if f["key"]==SOURCE]
    assert len(f)==1 and (int(f[0]["size"]),f[0]["checksum"])==EXPECTED[SOURCE]
    b=get(f[0]["links"].get("content") or f[0]["links"]["self"],100000)
    assert len(b)==40282 and hashlib.sha256(b).hexdigest()==SHA
    rr=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
    assert len(rr)==356 and all(None not in r for r in rr)
    rows=[]
    for r in rr:
        n=int_count(r["abd.native.amb"]);a=int_count(r["abd.exotic.amb"]);t=int_count(r["tot.amb"])
        assert t==a+n and int_count(r["native.pres"])==int(n>0) and int_count(r["exotic.pres"])==int(a>0)
        v=float(r["volume_m3"]);m=float(r["time_months"])
        if not (math.isfinite(v) and v>0 and math.isfinite(m) and m>0):raise ValueError("invalid effort covariate")
        h=orig.host_name(r["genus"],r["species"])
        rows.append({"study":r["study"].strip(),"raw_species":r["species"],"tree":h,"genus":r["genus"],"origin":r["origin"].strip().casefold(),"type":r["type"].strip().casefold(),"volume":v,"months":m,"n":n,"a":a,"total":t})
    groups=collections.defaultdict(list)
    for r in rows:groups[r["study"]].append(r)
    assert len(groups)==4 and set(map(len,groups.values()))==set(EXPECTED_STUDIES)
    report["source_studies"]={}
    for k,g in groups.items():
        val=(sum(r["total"]>0 for r in g),sum(r["n"] for r in g),sum(r["a"] for r in g))
        assert val==EXPECTED_STUDIES[len(g)]
        report["source_studies"][k]={"rows":len(g),"occupied":val[0],"native_count":val[1],"exotic_count":val[2],"tree_labels":len({r["raw_species"] for r in g})}
    report["source_vocabulary"]={"origin":sorted({r["origin"] for r in rows}),"type":sorted({r["type"] for r in rows}),"unparsed_tree_labels":sorted({r["raw_species"] for r in rows if r["tree"] is None})}
    if not {r["origin"] for r in rows}<={"native","exotic","non-native","nonnative"}:raise ValueError("origin vocabulary unrecognized")
    if not {r["type"] for r in rows}<={"hardwood","conifer","pine","broadleaf"}:raise ValueError("wood type vocabulary unrecognized")
    return rows,next(k for k,g in groups.items() if len(g)==100)

def pools():
    raw={k:download(f"https://zenodo.org/records/{z}/files/{urllib.parse.quote(f)}?download=1",md5) for k,z,f,md5 in ZEN if k!="Europe"}
    mapping,qa=taxonomy(raw["2026 taxonomy"])
    reg,rqa=regional(raw["North America"],"North America",mapping)
    assert len(reg)==496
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
        uniq={s:v[0] for s,v in by.items() if len(v)==1};assert len(uniq)==2709
    # Documented binomial links, not geography: experimental wood is known
    # to be offered. No WCVP tree lifeform restriction or geographical zeros.
    counts={};total={}
    for st in ["native","non native"]:
        ids={s for s,v in reg.items() if v==(st,"ambrosia beetle")}
        linked=ids&set(uniq)
        total[st]={"checklist_species":len(ids),"with_noncolliding_binomial_repertoire":len(linked)}
        counts[st]=collections.Counter(h for s in linked for h in uniq[s])
        assert linked
    return counts,{"taxonomy":qa,"regional_checklist":rqa,"roster":total}
def feature_rows(rows,counts):
    out=[]
    for r in rows:
        if r["tree"] is None:continue
        n=counts["native"][r["tree"]];a=counts["non native"][r["tree"]]
        if n+a==0:continue
        q=dict(r,host_native=n,host_alien=a,host_logratio=math.log((a+.5)/(n+.5)))
        out.append(q)
    return out
def fit_predict(train,test,extra,studies):
    def features(r):
        x=[float(r["origin"]!="native"),math.log(r["volume"]),math.log(r["months"]),float(r["type"] in {"conifer","pine"})]
        x+=[float(r["study"]==k) for k in studies[1:]]
        if extra:x.append(r["host_logratio"])
        return x
    X=np.array([features(r) for r in train]);Z=np.array([features(r) for r in test])
    c=collections.Counter(r["tree"] for r in train)
    w=np.array([1/c[r["tree"]] for r in train],float);w/=w.sum()
    mu=np.average(X,axis=0,weights=w);sd=np.sqrt(np.average((X-mu)**2,axis=0,weights=w))
    keep=sd>1e-12
    X=np.column_stack([np.ones(len(X)),(X[:,keep]-mu[keep])/sd[keep]])
    Z=np.column_stack([np.ones(len(Z)),(Z[:,keep]-mu[keep])/sd[keep]])
    y=np.array([r["a"]/r["total"] for r in train])
    def obj(b):
        v=X@b
        return float(np.sum(w*(np.logaddexp(0,v)-y*v))+.5*RIDGE*np.dot(b[1:],b[1:]))
    def grad(b):
        return X.T@(w*(expit(X@b)-y))+RIDGE*np.r_[0,b[1:]]
    result=minimize(obj,np.zeros(X.shape[1]),jac=grad,method="BFGS",options={"gtol":1e-8,"maxiter":500})
    if not np.isfinite(result.fun) or np.linalg.norm(grad(result.x),np.inf)>1e-5:raise ValueError("ridge fit convergence failure")
    return np.clip(expit(Z@result.x),1e-8,1-1e-8)
def evaluate(rows):
    rows=[r for r in rows if r["total"]>0]
    trees=sorted({r["tree"] for r in rows})
    out={"occupied_objects":len(rows),"tree_species":len(trees),"native_origin_trees":len({r["tree"] for r in rows if r["origin"]=="native"}),"alien_origin_trees":len({r["tree"] for r in rows if r["origin"]!="native"})}
    if len(trees)<8 or not any(r["a"]>0 for r in rows) or not any(r["n"]>0 for r in rows):
        out["status"]="INSUFFICIENT_HELD_TREE_SUPPORT";return out
    folds=[]
    for tree in trees:
        test=[r for r in rows if r["tree"]==tree];train=[r for r in rows if r["tree"]!=tree]
        if not any(r["a"]>0 for r in train) or not any(r["n"]>0 for r in train):
            out["status"]="INSUFFICIENT_TRAIN_CLASS_SUPPORT";return out
        studies=sorted({r["study"] for r in train})
        if any(r["study"] not in studies for r in test):out["status"]="UNSUPPORTED_HELD_STUDY_LEVEL";return out
        y=np.array([r["a"]/r["total"] for r in test])
        p=fit_predict(train,test,False,studies);q=fit_predict(train,test,True,studies)
        loss=lambda z:float(np.mean(-y*np.log(z)-(1-y)*np.log1p(-z)))
        folds.append({"tree":tree,"objects":len(test),"baseline":loss(p),"host_pool":loss(q),"delta":loss(p)-loss(q),"mse_baseline":float(np.mean((y-p)**2)),"mse_host_pool":float(np.mean((y-q)**2))})
    e0=float(np.mean([v["baseline"] for v in folds]));e1=float(np.mean([v["host_pool"] for v in folds]))
    out.update(status="DESCRIPTIVE_HELD_TREE_COMPLETE",logloss_baseline=e0,logloss_host_pool=e1,delta=e0-e1,
      relative_reduction=(e0-e1)/e0,positive=sum(v["delta"]>1e-12 for v in folds),negative=sum(v["delta"]< -1e-12 for v in folds),tied=sum(abs(v["delta"])<=1e-12 for v in folds),
      mse_baseline=float(np.mean([v["mse_baseline"] for v in folds])),mse_host_pool=float(np.mean([v["mse_host_pool"] for v in folds])),folds=folds)
    return out
def test():
    r={"origin":"native","type":"hardwood","study":"s","volume":1,"months":1,"total":2,"n":1,"a":1,"tree":"A a","host_logratio":0}
    rows=[dict(r,tree=f"A {i}",host_logratio=float(i)) for i in range(8)]
    q=evaluate(rows);assert q["status"]=="DESCRIPTIVE_HELD_TREE_COMPLETE" and abs(q["delta"])<1e-12
    # A held tree with a different number of physical objects must have same
    # fold-level weighting, not one row per beetle individual.
    assert q["tree_species"]==8 and q["occupied_objects"]==8
    assert feature_rows([dict(r,tree="A a"),dict(r,tree="B b")],{"native":collections.Counter({"A a":2}),"non native":collections.Counter({"A a":3})})[0]["host_logratio"]==math.log(3.5/2.5)
    print("PASS exact host support, zero-information exclusion, held-tree fractional scoring")
def main():
    r={"status":"SOURCE_INTAKE","analysis_type":"external_response_host_pool_predictive_diagnostic","prior_island_scores_recomputed":False,"raw_rows_exported":False}
    try:
        rows,primary=load_rows(r);counts,qa=pools();r["pool_support"]=qa
        eligible=feature_rows(rows,counts)
        r["coverage"]={"all_objects":len(rows),"eligible_objects":len(eligible),"occupied_all":sum(q["total"]>0 for q in rows),"occupied_eligible":sum(q["total"]>0 for q in eligible),
            "tree_labels":len({q["raw_species"] for q in rows}),"matched_trees":len({q["tree"] for q in eligible}),
            "unknown_or_zero_documented_links":sorted({q["raw_species"] for q in rows if not q["tree"] or counts["native"][q["tree"]]+counts["non native"][q["tree"]]==0})}
        r["tree_pool_summary"]={t:{"native_linked_species":counts["native"][t],"alien_linked_species":counts["non native"][t],"objects":sum(q["tree"]==t for q in eligible),"occupied":sum(q["tree"]==t and q["total"]>0 for q in eligible)} for t in sorted({q["tree"] for q in eligible})}
        p=[q for q in eligible if q["study"]==primary]
        r["primary_2021"]=evaluate(p);r["secondary_all_studies"]=evaluate(eligible)
        r["status"]="PREDICTIVE_DIAGNOSTIC_COMPLETE" if r["primary_2021"]["status"]=="DESCRIPTIVE_HELD_TREE_COMPLETE" else "PRIMARY_SUPPORT_LIMITED"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:800]
    pathlib.Path("traylor_host_pool_prediction_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    # Fold details retained in artifact; concise aggregate log.
    print(json.dumps({k:({j:v for j,v in x.items() if j!="folds"} if k in {"primary_2021","secondary_all_studies"} else x) for k,x in r.items()},sort_keys=True))
if __name__=="__main__":
    if "--test" in sys.argv:test()
    else:main()
