#!/usr/bin/env python3
"""Frozen rounding diagnosis and earlier source inventory; no ecological scoring."""
import collections as co,csv,hashlib,io,json,pathlib,re,sys,unicodedata,urllib.request,zipfile
import numpy as np
import pandas as pd
from regional_resource_buffering_heldsite import URL,MD5,MAX,SHA,EFFORT,pinned,restricted_load,normalize_layout
OLD_URL="https://zenodo.org/records/10083504/files/Data%20and%20Code.zip?download=1"
OLD_MD5="b8c07b5972270c1eec22cf6b3519c54f"
def fetch(url,maxlen):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-source-reconciliation/1.0"}),timeout=75) as h:
        b=h.read(maxlen+1)
    if len(b)>maxlen:raise ValueError("size cap")
    return b
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return re.sub(r"[\s_]+"," ",unicodedata.normalize("NFC",str(s)).strip()).casefold()
def idx(frame):
    labels=set(next(iter(frame.values())))
    lk=co.defaultdict(list)
    for x in labels:lk[norm(x)].append(x)
    if any(len(v)!=1 for v in lk.values()):raise ValueError("matrix label collision")
    return {k:v[0] for k,v in lk.items()}
def compare(frame,df,sp,val):
    lookup=idx(frame);a=[];b=[]
    for s,y,v,q in df[["Site_ID","Year",sp,val]].itertuples(index=False,name=None):
        y=int(y)
        if (s,y) not in frame or norm(v) not in lookup:raise ValueError("reference coverage")
        a.append(frame[s,y][lookup[norm(v)]]);b.append(float(q))
    x=np.asarray(a);y=np.asarray(b)
    allvalues=np.asarray([v for row in frame.values() for v in row.values()])
    return dict(rows=len(x),full_matrix_cells=len(allvalues),
        matrix_noninteger_cells=int(np.sum(abs(allvalues-np.rint(allvalues))>1e-10)),
        reference_positive=int(np.sum(y>0)),rounded_to_zero=int(np.sum((y>0)&(x==0))),
        within_half=int(np.sum(abs(x-y)<=.5+1e-10)),
        nearest_even_matches=int(np.sum(x==np.rint(y))),
        nearest_half_up_matches=int(np.sum(x==np.floor(y+.5))),
        half_ties=int(np.sum(abs(y-np.floor(y)-.5)<1e-10)),
        max_abs_difference=float(np.max(abs(x-y))),
        difference_sum=float(np.sum(x-y)),
        reference_positive_below_half=int(np.sum((y>0)&(y<.5))))
def linkcheck(P,links,vp):
    lookup=idx(P);reference={(s,int(y),norm(p)):float(q) for s,y,p,q in vp[["Site_ID","Year","Plant_gen_sp","AbundanceP"]].itertuples(index=False,name=None)}
    out=co.Counter()
    for s,y,p in links[["Site_ID","Year","Plant_gen_sp"]].itertuples(index=False,name=None):
        y=int(y);k=norm(p)
        if k not in lookup:out["missing_label"]+=1;continue
        x=P[s,y][lookup[k]]
        if x>0:out["positive_matrix"]+=1;continue
        out["zero_matrix"]+=1
        q=reference.get((s,y,k))
        if q is None:out["zero_no_permanent_reference"]+=1
        elif q>0:out["zero_but_positive_reference"]+=1
        else:out["zero_and_zero_reference"]+=1
    return dict(out)
def old_inventory(raw):
    if hashlib.md5(raw).hexdigest()!=OLD_MD5:raise ValueError("old archive MD5 mismatch")
    out=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        seen=set()
        for x in z.infolist():
            p=pathlib.PurePosixPath(x.filename)
            if p.is_absolute() or ".." in p.parts or x.filename in seen:raise ValueError("unsafe path")
            seen.add(x.filename)
            if x.is_dir():continue
            ext=p.suffix.lower()
            q=dict(path=x.filename,size=x.file_size,extension=ext)
            if x.file_size>4_000_000:out.append(q);continue
            if ext in {".csv",".tsv",".txt",".tab"} and not re.search("readme|license",p.name,re.I):
                with z.open(x) as f:b=f.readline(16385)
                if len(b)<=16384:
                    line=b.decode("utf-8-sig",errors="replace").rstrip("\r\n")
                    cells=max((next(csv.reader([line],delimiter=d)) for d in [",",";","\t"]),key=len)
                    q["header_fields"]=len(cells)
                    q["generic_fields"]=[(j,c) for j,c in enumerate(cells) if re.fullmatch(r"[\w .-]{1,60}",c) and re.search(r"site|plot|year|date|species|plant|pollin|abund|count|round|effort|interact|flower|phenol|genus|sampling|value|^id$",c,re.I) and len(cells)<=15]
                    q["header_sha256"]=sha(b)
            if re.search("readme",p.name,re.I) or ext in {".py",".r",".rmd"}:
                b=z.read(x);ls=b.decode("utf-8",errors="replace").splitlines()
                pat=re.compile(r"read_csv|read.csv|read_pickle|read_excel|abundan|sampling.effort|number.of.rounds|flower|esfuerzo|^Years|^Sites",re.I)
                q["source_code_sha256"]=sha(b)
                q["relevant_method_lines"]=[(i+1,l[:250]) for i,l in enumerate(ls) if pat.search(l)][:20]
            out.append(q)
    return out
def main():
    r={"analysis":"source reconciliation only","model_fits":0,"prior_stop_preserved":True}
    try:
        raw=fetch(URL,MAX)
        if len(raw)!=9398956 or sha(raw)!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("current archive identity")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            _,P=normalize_layout(restricted_load(pinned(z,"P_Abn.pickle")))
            _,A=normalize_layout(restricted_load(pinned(z,"A_Abn.pickle")))
            vp=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno_P.csv")))
            va=pd.read_csv(io.BytesIO(pinned(z,"Abn_Pheno.csv")))
            I=pd.read_csv(io.BytesIO(pinned(z,"Ilist_byyear.csv")))
            r["rounding"]={"plant":compare(P,vp,"Plant_gen_sp","AbundanceP"),"visitor":compare(A,va,"Pol_gen_sp","Abundance")}
            r["link_positive_coverage"]=linkcheck(P,I,vp)
    except Exception as e:r["current_source_stop"]=type(e).__name__+": "+str(e)[:300]
    try:
        b=fetch(OLD_URL,2_000_000)
        r["earlier_release"]={"bytes":len(b),"sha256":sha(b),"md5":hashlib.md5(b).hexdigest(),"members":old_inventory(b)}
    except Exception as e:r["earlier_source_stop"]=type(e).__name__+": "+str(e)[:300]
    r["status"]="SOURCE_DIAGNOSTIC_COMPLETE"
    pathlib.Path("regional_resource_rounding_earlier_source_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True),flush=True)
if __name__=="__main__":
    if "--test" in sys.argv:
        x=compare({("S",2015):{"ab":0.,"cd":2.}},pd.DataFrame({"Site_ID":["S","S"],"Year":[2015,2015],"sp":["AB","CD"],"v":[.3,1.7]}),"sp","v")
        assert x["nearest_even_matches"]==2 and x["rounded_to_zero"]==1 and x["matrix_noninteger_cells"]==0
        print("PASS fixed nearest-integer and positive-loss diagnostic")
    else:main()
