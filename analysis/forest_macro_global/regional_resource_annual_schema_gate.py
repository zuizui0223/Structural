#!/usr/bin/env python3
"""Exact annual input schema and author method metadata, without outcome rows."""
import hashlib,io,json,pathlib,re,sys,urllib.request,zipfile,csv
from regional_resource_buffer_source_gate import URL,MD5,MAX
SHA="42a0c2dc732e91506f7d23c28ab70dfea67d48c99b610a9b1f0bb7e2ab7623f2"
TABLES=["Ilist_byyear.csv","Abn_Pheno_P.csv","Abn_Pheno.csv","Overlap_matrices.csv"]
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(z):
    tables={}
    for name in TABLES:
        b=z.read("Sup_CODE/Data/"+name);h=b.splitlines()[0].decode("utf-8-sig")
        fields=next(csv.reader([h]))
        if len(fields)>12:raise ValueError("unexpected matrix header")
        tables[name]={"bytes":len(b),"sha256":sha(b),"fields":fields}
    readme=z.read("Sup_CODE/Readme").decode("utf-8",errors="replace")
    # Public documentation only. No execution; restrict excerpt to data and effort sentences.
    terms=re.compile(r"ilist|abn.pheno|p.abn|a.abn|flower|abundan|sampling|effort|transect|round|phenolog",re.I)
    notes=[x.strip()[:500] for x in readme.splitlines() if terms.search(x)][:30]
    refs={}
    for p in z.namelist():
        if not p.startswith("Sup_CODE/Code/") or not p.endswith(".py"):continue
        b=z.read(p);s=b.decode("utf-8",errors="replace")
        lines=s.splitlines();hits=[]
        pat=re.compile(r"Ilist_byyear\.csv|Abn_Pheno_P\.csv|Abn_Pheno\.csv|P_Abn\.pickle|A_Abn\.pickle|flower abundance|sampling effort|sampling rounds|number of rounds|sampling duration|plant_abund",re.I)
        for i,x in enumerate(lines):
            if pat.search(x):
                # Explicit source code lines, not data. Include nearby import/schema operations.
                hits.append({"line":i+1,"context":[y[:300] for y in lines[max(0,i-1):i+3]]})
        if hits:refs[p]={"sha256":sha(b),"relevant_code":hits[:8]}
    return {"tables":tables,"readme_sha256":sha(readme.encode()),"readme_relevant_lines":notes,"author_code_evidence":refs}
def tests():
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for n in TABLES:z.writestr("Sup_CODE/Data/"+n,"Site_ID,Year,Abundance\ns,2000,secret-value\n")
        z.writestr("Sup_CODE/Readme","Data: Abn_Pheno_P.csv contains plant abundance.")
        z.writestr("Sup_CODE/Code/t.py",'df=pd.read_csv("Abn_Pheno_P.csv")')
    with zipfile.ZipFile(b) as z:q=audit(z)
    assert all(x["fields"]==["Site_ID","Year","Abundance"] for x in q["tables"].values())
    assert "secret-value" not in json.dumps(q) and len(q["author_code_evidence"])==1
    print("PASS named input headers and source-method text only")
def main():
    tests()
    if "--test" in sys.argv:return
    r=dict(status="SCHEMA_INTAKE",original_data_rows_decoded=0,model_fits=0,ecological_effects=0)
    try:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={"User-Agent":"Structural-resource-schema-gate/1.0"}),timeout=90) as h:raw=h.read(MAX+1)
        if len(raw)!=9398956 or sha(raw)!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("source identity")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:r.update(audit(z))
        r.update(status="NAMED_INPUT_SCHEMA_AUDITED",archive_sha256=SHA)
    except Exception as e:r.update(status="SOURCE_OR_SCHEMA_STOP",reason=type(e).__name__+": "+str(e)[:500])
    pathlib.Path("regional_resource_annual_schema_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
