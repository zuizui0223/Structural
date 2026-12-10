#!/usr/bin/env python3
"""Cross-release census provenance; source QA only."""
import collections as co,hashlib,io,json,pathlib,sys,zipfile
import numpy as np
import pandas as pd
from regional_resource_buffering_heldsite import URL,MD5,MAX,SHA,pinned,restricted_load,normalize_layout
from regional_resource_rounding_earlier_source import fetch,sha,norm,idx,OLD_URL,OLD_MD5
OLD_SHA="1621f563c4e691f0f1ac18646a5f6816e9bbdf76c981d5ae851277dea848250e"
YEARS=list(range(2015,2021))
def read_old(z,name):
    b=z.read("Data and Code/Data/"+name)
    df=pd.read_csv(io.BytesIO(b),header=[0,1],index_col=0)
    if not df.index.is_unique or not df.columns.is_unique or set(df.columns.names)!={"Site_ID","Year"}:
        raise ValueError("old matrix schema "+repr(list(df.columns.names)))
    if any(not isinstance(s,str) or not s.strip() for s in df.index):raise ValueError("old species key")
    vals=df.to_numpy(dtype=float)
    if not np.isfinite(vals).all() or (vals<0).any():raise ValueError("old matrix values")
    frame={}
    for col in df.columns:
        k=col[df.columns.names.index("Site_ID")],int(col[df.columns.names.index("Year")])
        if k in frame:raise ValueError("duplicate old site-year")
        frame[k]=dict(zip(df.index,df[col].to_numpy(dtype=float)))
    sites=sorted({s for s,y in frame})
    if len(sites)!=12 or set(frame)!={(s,y) for s in sites for y in YEARS}:raise ValueError("old site-year frame")
    q={"shape":list(df.shape),"sha256":sha(b),"column_levels":list(df.columns.names),"sites":len(sites),"years":YEARS,
       "noninteger_cells":int(np.sum(abs(vals-np.rint(vals))>1e-10)),"positive_cells":int(np.sum(vals>0)),"zero_cells":int(np.sum(vals==0))}
    return frame,q
def compare(old,new):
    lk1,lk2=idx(old),idx(new);keys=set(old)&set(new);common=sorted(set(lk1)&set(lk2))
    a=[];b=[]
    for k in sorted(keys):
        for x in common:a.append(old[k][lk1[x]]);b.append(new[k][lk2[x]])
    a,b=np.array(a),np.array(b)
    return {"common_site_years":len(keys),"common_species":len(common),
      "old_only_labels":len(set(lk1)-set(lk2)),"later_only_labels":len(set(lk2)-set(lk1)),
      "common_cells":len(a),"exact_matches":int(np.sum(np.isclose(a,b,rtol=1e-7,atol=1e-8))),
      "rounded_old_matches":int(np.sum(np.rint(a)==b)),"old_positive_later_zero":int(np.sum((a>0)&(b==0))),
      "old_zero_later_positive":int(np.sum((a==0)&(b>0))),
      "max_abs_rounding_difference":float(np.max(abs(np.rint(a)-b)))}
def reference(old,ref,sp,val):
    lookup=idx(old);a=[];b=[];missing=0
    for s,y,t,v in ref[["Site_ID","Year",sp,val]].itertuples(index=False,name=None):
        y=int(y)
        if y not in YEARS:continue
        if (s,y) not in old or norm(t) not in lookup:missing+=1;continue
        a.append(old[s,y][lookup[norm(t)]]);b.append(float(v))
    a,b=np.array(a),np.array(b)
    return {"matched":len(a),"missing":missing,"exact_matches":int(np.sum(np.isclose(a,b,rtol=1e-7,atol=1e-8))),
        "max_abs_difference":float(np.max(abs(a-b))),"both_zero":int(np.sum((a==0)&(b==0))),
        "old_zero_reference_positive":int(np.sum((a==0)&(b>0))),"old_positive_reference_zero":int(np.sum((a>0)&(b==0)))}
def links(old,df,sp):
    lk=idx(old);out=co.Counter()
    for s,y,p in df[["Site_ID","Year",sp]].itertuples(index=False,name=None):
        y=int(y)
        if y not in YEARS:continue
        out["rows"]+=1
        if (s,y) not in old or norm(p) not in lk:out["missing"]+=1
        elif old[s,y][lk[norm(p)]]>0:out["positive"]+=1
        else:out["measured_zero"]+=1
    return dict(out)
def main():
    r={"analysis":"earlier overlapping six-year census crosswalk","model_fits":0,"prior_strict_stop_preserved":True}
    try:
        b=fetch(OLD_URL,2_000_000);raw=fetch(URL,MAX)
        if len(b)!=243879 or sha(b)!=OLD_SHA or hashlib.md5(b).hexdigest()!=OLD_MD5 or len(raw)!=9398956 or sha(raw)!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("archive identity")
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            P,pq=read_old(z,"Flower_abundances.csv");A,aq=read_old(z,"Pollinator_abundances.csv")
            readme=z.read("Data and Code/Data/Data_Readme.txt").decode("utf-8",errors="replace")
            r["earlier_matrices"]={"plant":pq,"visitor":aq}
            r["author_effort_definition_lines"]=[x.strip() for x in readme.splitlines() if "effort" in x.lower()]
            r["earlier_link_headers"]={n:z.read("Data and Code/Data/"+n).splitlines()[0].decode("utf-8-sig") for n in ("Interactions.csv","InteractionsW_new.csv")}
            r["earlier_link_member_sha"]={n:sha(z.read("Data and Code/Data/"+n)) for n in r["earlier_link_headers"]}
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            _,pn=normalize_layout(restricted_load(pinned(z,"P_Abn.pickle")))
            _,an=normalize_layout(restricted_load(pinned(z,"A_Abn.pickle")))
            vp=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno_P.csv")));va=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno.csv")))
            I=pd.read_csv(io.BytesIO(pinned(z,"Ilist_byyear.csv")))
        r["cross_release"]={"plant":compare(P,pn),"visitor":compare(A,an)}
        r["permanent_reference"]={"plant":reference(P,vp,"Plant_gen_sp","AbundanceP"),"visitor":reference(A,va,"Pol_gen_sp","Abundance")}
        r["later_link_rows_2015_20"]={"plant":links(P,I,"Plant_gen_sp"),"visitor":links(A,I,"Pollinator_gen_sp")}
        r["status"]="CROSS_RELEASE_SOURCE_QA_COMPLETE"
    except Exception as e:r.update(status="SOURCE_DIAGNOSTIC_STOP",reason=type(e).__name__+": "+str(e)[:500])
    pathlib.Path("regional_resource_sixyear_crosswalk_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":
    if "--test" in sys.argv:
        q=compare({("S",2015):{"a":.1,"b":1.5}}, {("S",2015):{"A":0,"B":2}})
        assert q["rounded_old_matches"]==2 and q["old_positive_later_zero"]==1
        print("PASS cross-release rounded matching and positive-zero distinction")
    else:main()
