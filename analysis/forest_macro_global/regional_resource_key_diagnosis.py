#!/usr/bin/env python3
"""Diagnosis of frozen exact-key STOP; no ecological model or output values."""
import collections as co,hashlib,io,json,pathlib,re,sys,unicodedata,urllib.request,zipfile
import numpy as np
import pandas as pd
from regional_resource_buffering_heldsite import (URL,MAX,SHA,MD5,YEARS,EFFORT,pinned,restricted_load,normalize_layout)
def transforms():
    n=lambda s:unicodedata.normalize("NFC",str(s))
    return {"literal":lambda s:str(s),"NFC":n,"NFC_strip":lambda s:n(s).strip(),
        "NFC_strip_delimiter":lambda s:re.sub(r"[\s_]+"," ",n(s).strip()),
        "NFC_strip_delimiter_casefold":lambda s:re.sub(r"[\s_]+"," ",n(s).strip()).casefold()}
def check(frame,rows,species,value=None):
    sites=set(frame);labels=set(next(iter(frame.values())))
    refs=list(rows[["Site_ID","Year",species]+([value] if value else [])].itertuples(index=False,name=None))
    out={}
    for name,fn in transforms().items():
        lookup=co.defaultdict(list)
        for x in labels:lookup[fn(x)].append(x)
        site_lookup=co.defaultdict(list)
        for s,y in sites:site_lookup[fn(s),y].append(s)
        result=co.Counter();raw=[];ref=[];eff=[]
        for item in refs:
            s,y,sp=item[:3];y=int(y)
            sk=site_lookup[fn(s),y];pk=lookup[fn(sp)]
            if len(sk)!=1:result["missing_or_ambiguous_site_year"]+=1
            if not pk:result["missing_species"]+=1
            elif len(pk)!=1:result["ambiguous_species"]+=1
            if len(sk)==len(pk)==1:
                result["matched"]+=1
                a=frame[sk[0],y][pk[0]]
                if a>0:result["positive_matrix_match"]+=1
                if value:raw.append(a);ref.append(float(item[3]));eff.append(EFFORT[y])
        q=dict(result);q["matrix_species_collisions"]=sum(len(v)>1 for v in lookup.values())
        q["matrix_site_year_collisions"]=sum(len(v)>1 for v in site_lookup.values())
        if value and raw:
            raw,ref,eff=map(np.array,(raw,ref,eff))
            finite=np.isfinite(ref)
            q["matched_finite_reference"]=int(finite.sum())
            if finite.any():
                a,b,e=raw[finite],ref[finite],eff[finite]
                q["direct_match_count"]=int(np.isclose(a,b,rtol=1e-7,atol=1e-8).sum())
                q["per_round_match_count"]=int(np.isclose(a/e,b,rtol=1e-7,atol=1e-8).sum())
                q["direct_max_abs_error"]=float(np.max(np.abs(a-b)))
                q["per_round_max_abs_error"]=float(np.max(np.abs(a/e-b)))
        out[name]=q
    return {"reference_rows":len(refs),"representations":out}
def main():
    result={"status":"SOURCE_KEY_DIAGNOSIS","model_fits":0,"prior_strict_stop_preserved":True}
    try:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={"User-Agent":"Structural-source-key-diagnosis/1.0"}),timeout=90) as h:raw=h.read(MAX+1)
        if len(raw)!=9398956 or hashlib.sha256(raw).hexdigest()!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("archive identity")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            _,P=normalize_layout(restricted_load(pinned(z,"P_Abn.pickle")))
            _,A=normalize_layout(restricted_load(pinned(z,"A_Abn.pickle")))
            vp=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno_P.csv")));va=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno.csv")))
            I=pd.read_csv(io.BytesIO(pinned(z,"Ilist_byyear.csv")))
            result["plant_reference"]=check(P,vp,"Plant_gen_sp","AbundanceP")
            result["visitor_reference"]=check(A,va,"Pol_gen_sp","Abundance")
            result["plant_link_rows"]=check(P,I,"Plant_gen_sp")
            result["visitor_link_rows"]=check(A,I,"Pollinator_gen_sp")
        result["status"]="DIAGNOSIS_COMPLETE"
    except Exception as e:result.update(status="SOURCE_DIAGNOSTIC_STOP",reason=type(e).__name__+": "+str(e)[:500])
    pathlib.Path("regional_resource_key_diagnosis_receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(result,sort_keys=True,allow_nan=False))
if __name__=="__main__":
    if "--test" in sys.argv:
        q=check({("s",2015):{"a_b":7}},pd.DataFrame({"Site_ID":["s"],"Year":[2015],"sp":["a b"],"v":[1]}),"sp","v")
        assert q["representations"]["literal"].get("matched",0)==0
        assert q["representations"]["NFC_strip_delimiter"]["per_round_match_count"]==1
        print("PASS diagnostic representation and unit check")
    else:main()
