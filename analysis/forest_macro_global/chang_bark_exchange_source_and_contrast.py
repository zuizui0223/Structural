#!/usr/bin/env python3
"""Reaggregate published Table 2 and inspect exact public archive schema.
No species/replicate-level effect without verified source grain.
"""
import collections,csv,hashlib,io,json,pathlib,re,urllib.parse,urllib.request,sys
from statistics import mean
RECORD="7191119"
FILES={"README.md":(647,"9bf533ca87d677cb6da7b5c4b1bd132a"),
       "species_list_in_decaying_bark.joe.txt":(12270,"691d51af4aa0a0bdf573ebceaa30d684"),
       "species_list_in_decaying_wood.joe.txt":(2740,"d52f0c294adfbfc569fc86289cd1e400")}
# Table 2, paper DOI 10.1111/1365-2745.14019. Wood-bark order.
# Same bark: AA/BA and AB/BB. Same wood: AA/AB and BA/BB.
TABLE=[
 ("ARA-CRY",1.5,[.337,.497],[.639,.778]),
 ("ARA-CRY",13,[.411,.482],[.401,.461]),
 ("PAB-THU",1.5,[.462,.419],[.524,.593]),
 ("PAB-THU",13,[.452,.470],[.450,.438])]
def contrast():
    out=[]
    for pair,t,b,w in TABLE:
        out.append({"pair":pair,"months_after_exchange":t,
                    "same_bark":mean(b),"same_wood":mean(w),
                    "bark_advantage":mean(w)-mean(b)})
    return {"rows":out,
      "pair_equal_advantage_at_1_5_months":mean(r["bark_advantage"] for r in out if r["months_after_exchange"]==1.5),
      "pair_equal_advantage_at_13_months":mean(r["bark_advantage"] for r in out if r["months_after_exchange"]==13),
      "change_by_pair":{p:out[i+1]["bark_advantage"]-out[i]["bark_advantage"] for i,p in [(0,"ARA-CRY"),(2,"PAB-THU")]}}
def fetch(url,cap):
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.hostname!="zenodo.org":raise ValueError("unexpected publisher route")
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-public-source-audit/1.0"}),timeout=90) as f:
        if urllib.parse.urlsplit(f.url).hostname!="zenodo.org" or f.status!=200:raise ValueError("unexpected source redirect")
        b=f.read(cap+1)
    if len(b)>cap:raise ValueError("bounded download exceeded")
    return b
def schema(b):
    for enc in ("utf-8-sig","cp1252"):
        try:t=b.decode(enc);break
        except UnicodeDecodeError:continue
    first=t.splitlines()[0]
    delim=max(("\t",";",","),key=first.count)
    if first.count(delim)==0:
        return {"physical_lines":len(t.splitlines()),"first_line":first[:1000],"delimiter_unresolved":True}
    rd=csv.reader(io.StringIO(t),delimiter=delim)
    h=next(rd);c=collections.Counter(len(x) for x in rd if any(x))
    return {"encoding":enc,"delimiter":repr(delim),"header":h,"rows":sum(c.values()),"widths":dict(c)}
def main():
    r={"status":"SOURCE_INTAKE","new_species_level_effects_scored":0,"original_raw_rows_exported":False,
       "published_table_reaggregation":contrast(),"previous_ecological_scores_recomputed":False}
    try:
        r['attempt_stage']='publisher_metadata'
        rec=json.loads(fetch("https://zenodo.org/api/records/"+RECORD,1000000))
        meta=rec["metadata"]
        if str(rec["id"])!=RECORD or "reciprocal bark exchange" not in meta["title"].lower() or "chang" not in str(meta.get("creators")).lower():
            raise ValueError("publisher identity drift")
        r["publisher"]={"title":meta["title"],"doi":meta.get("doi"),"license":meta.get("license")}
        files={x["key"]:x for x in rec["files"]}
        r["manifest"]=[{k:v.get(k) for k in ["key","size","checksum"]} for v in rec["files"]]
        if set(files)!=set(FILES):raise ValueError("unexpected file list")
        r["verified_files"]={}
        for name,(_,md5) in FILES.items():
            f=files[name];n=int(f["size"])
            if not 0<n<=30000 or f["checksum"]!="md5:"+md5:raise ValueError("pinned checksum or size drift")
            r['attempt_stage']='published_file:'+name
            b=fetch("https://zenodo.org/records/"+RECORD+"/files/"+urllib.parse.quote(name)+"?download=1",30000)
            if len(b)!=n or hashlib.md5(b).hexdigest()!=md5:raise ValueError("publisher file checksum or size mismatch")
            r["verified_files"][name]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
            if name=="README.md":r["readme"]=b.decode("utf-8-sig")
            else:r["verified_files"][name]["schema"]=schema(b)
        r['attempt_stage']='finished'
        r["status"]="ARCHIVE_SCHEMA_VERIFIED_NO_NEW_SPECIES_EFFECT"
    except Exception as e:r["status"]="SOURCE_OR_SCHEMA_STOP";r["reason"]=type(e).__name__+": "+str(e)[:600]
    pathlib.Path("chang_bark_exchange_source_receipt.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print(json.dumps(r,sort_keys=True,ensure_ascii=False))
if __name__=="__main__":
    if "--test" in sys.argv:
        r=contrast();assert abs(r["pair_equal_advantage_at_1_5_months"]-.20475)<1e-12
        assert abs(r["pair_equal_advantage_at_13_months"]+.01625)<1e-12
        print("PASS published contrast arithmetic")
    else:main()
