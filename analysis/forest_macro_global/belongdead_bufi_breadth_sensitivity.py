#!/usr/bin/env python3
"""Separate source-code sensitivity; v1 scientific STOP remains unchanged."""
import hashlib,json,pathlib,re,sys,urllib.request
from belongdead_cross_experiment_breadth import source,panel,tests,get_original

HOSTS=["BU","FI"]
ROSTER=["AH","BI","BU","DG","EI","ES","FI","HB","KB","KI","LA","LI","PA"]
EXPECTED={"AEW":{"BU":8,"FI":8},"HEW":{"BU":12,"FI":11},"SEW":{"BU":4,"FI":2}}

def explicit_mapping(s):
    # Accept only nearby explicit code/name pair in author field description.
    return {code:bool(re.search(r"\b"+code+r"\b\s*[:=\-–(]\s*"+name,s,re.I) or
                      re.search(name+r"\s*[:=\-–(]\s*\b"+code+r"\b",s,re.I))
            for code,name in [("BU","Fagus sylvatica"),("FI","Picea abies")]}

def metadata():
    try:
        req=urllib.request.Request("https://www.bexis.uni-jena.de/api/DataStatistic/31123",headers={"Accept":"application/json","User-Agent":"Structural-31123-host-code-metadata/1.0"})
        with urllib.request.urlopen(req,timeout=15) as f:
            raw=f.read(4000001)
            if f.status!=200 or len(raw)>4000000:raise ValueError("metadata unavailable")
        q=json.loads(raw)
        v=[x for x in q if x.get("VariableName",x.get("variableName"))=="TreeSpecies"]
        if len(v)!=1:raise ValueError("TreeSpecies dictionary not unique")
        d=v[0].get("VariableDescription",v[0].get("variableDescription",""))
        if not isinstance(d,str):raise ValueError("description not string")
        return {"status":"DICTIONARY_FIELD_ONLY","sha256":hashlib.sha256(raw).hexdigest(),"description_sha256":hashlib.sha256(d.encode()).hexdigest(),"description_length":len(d),"explicit_mapping":explicit_mapping(d),"publisher_dictionary_may_be_latest_version":True}
    except Exception as e:
        return {"status":"OPTIONAL_METADATA_UNAVAILABLE","reason":type(e).__name__}

def main():
    tests()
    assert explicit_mapping("BU = Fagus sylvatica; FI: Picea abies")=={"BU":True,"FI":True}
    assert explicit_mapping("tree species")=={"BU":False,"FI":False}
    print("PASS author-code explicit-match checks")
    if "--test" in sys.argv:return
    r={"analysis":"separate BU/FI source-code sensitivity","fresh_confirmation":False,"old_scores_recomputed":False,"v1_strict_stops_preserved":True,"raw_rows_exported":False,"mapping_evidence":"official BE FOX project and Tanunchai Fig5, not guaranteed same 31123 dictionary","metadata":metadata()}
    try:
        fixed,regions,allh,qa=source(get_original())
        if allh!=ROSTER or sorted(regions)!=sorted(EXPECTED):raise ValueError("source roster changed")
        support={reg:{h:sum(k[0]==reg and k[3]==h for k in fixed) for h in HOSTS} for reg in regions}
        if support!=EXPECTED:raise ValueError("fixed v1 common-code support changed")
        r["source"]=qa
        r["panel"]=panel(fixed,regions,HOSTS)
        r["status"]=r["panel"]["status"]
    except Exception as e:r.update(status="SOURCE_OR_SCHEMA_STOP",reason=type(e).__name__+": "+str(e)[:400])
    pathlib.Path("belongdead_bufi_breadth_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
