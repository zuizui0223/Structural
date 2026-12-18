#!/usr/bin/env python3
"""Read exact published Bain data metadata and headers, not observation rows."""
import hashlib,json,pathlib,urllib.request
FILES=[
("hq.visitation.data.final.csv","nqku6",232729,"58f7ffd1db935371e2d5ed2898efd664040b803ab0ec53168a0b225bcb84cd0b"),
("hq.flower.data.final.csv","gp532",19616,"9b17bb5b2515e0f4cc15e364ad462240d0cd19a7f45fa2570864c03e4715f014"),
("Helianthella_MS_visitation_metadata.txt","fve9q",2246,"cea879a2abb083328289ef6d469800dab4ae19ba3ef58d452e2673f144a46ab6"),
("Helianthella_MS_flower_metadata.txt","4gszx",2008,"1034d9d740e7e3d67127e0393201df43d6972ec1957d768141b7fd50380feaec"),
("Helianthella_MS_Visitation_Analyses_Final.Rmd","es987",16521,"9d9a942999c3c25435d1f35b92bb23606b7ecfec826a5d919046702cefe9fb33")]
def load(f):
    n,i,s,h=f
    with urllib.request.urlopen(urllib.request.Request("https://osf.io/download/"+i+"/",headers={"User-Agent":"Structural-source-audit/1.0"}),timeout=35) as x:b=x.read(s+1)
    if len(b)!=s or hashlib.sha256(b).hexdigest()!=h:raise ValueError("publisher identity mismatch "+n)
    return b.decode("utf-8-sig")
def main():
    r={"analysis":"exact source schema only","files":[],"model_fits":0}
    for f in FILES:
        try:
            t=load(f);q={"name":f[0],"id":f[1],"sha256":f[3],"bytes":f[2],"status":"VERIFIED"}
            if f[0].endswith(".csv"):q["header"]=t.splitlines()[0]
            elif f[0].endswith(".txt"):q["metadata"]=t
            else:
                lines=t.splitlines()
                q["code_method_lines"]=[(i+1,l[:250]) for i,l in enumerate(lines) if any(s in l.lower() for s in ["read.csv","read_csv","group_by","summaris","helianthella","pair","filter(","visitation","sum(","treatment","week","effort"])][:75]
            r["files"].append(q)
        except Exception as e:r["files"].append({"name":f[0],"status":"SOURCE_STOP","reason":type(e).__name__+": "+str(e)[:250]})
    pathlib.Path("bain_source_exact_schema_receipt.json").write_text(json.dumps(r,indent=2))
    print("FINAL "+json.dumps(r),flush=True)
if __name__=="__main__":main()
