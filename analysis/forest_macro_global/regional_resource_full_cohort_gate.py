#!/usr/bin/env python3
"""Static archive metadata and pickle opcode inspection; never deserialize."""
import collections,hashlib,io,json,pathlib,pickletools,re,sys,urllib.request,zipfile
from regional_resource_annual_schema_gate import URL,MD5,MAX,SHA
def sha(b):return hashlib.sha256(b).hexdigest()
def inspect_pickle(b):
    count=collections.Counter();globals_=[];hints=[];recent=[];protocol=None
    for op,arg,pos in pickletools.genops(b):
        count[op.name]+=1
        if op.name=="PROTO":protocol=arg
        if op.name=="GLOBAL":globals_.append(arg)
        if op.name in {"SHORT_BINUNICODE","BINUNICODE","UNICODE","BINUNICODE8"}:
            # Track only possible code namespaces or class names, not arbitrary values.
            if isinstance(arg,str) and len(arg)<=120 and re.fullmatch(r"(?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*",arg):
                recent.append(arg)
            else:recent.append(None)
            recent=recent[-2:]
        if op.name=="STACK_GLOBAL":
            if len(recent)==2 and recent[0] and recent[1] and recent[0].split(".")[0] in {"pandas","numpy","builtins","collections","copyreg","datetime"}:
                hints.append(recent[0]+"."+recent[1])
    return dict(sha256=sha(b),bytes=len(b),protocol=protocol,opcodes=dict(count),explicit_globals=sorted(set(globals_)),stack_global_hints=sorted(set(hints)),stack_global_count=count["STACK_GLOBAL"],no_deserialization=True)
def audit(z):
    p={x:inspect_pickle(z.read("Sup_CODE/Data/"+x)) for x in ["P_Abn.pickle","A_Abn.pickle"]}
    readme=z.read("Sup_CODE/Readme").decode("utf-8",errors="replace")
    text={}
    for n in ["Table_S2.py","Fig_R5A.py","Functions.py"]:
        b=z.read("Sup_CODE/Code/"+n);s=b.decode("utf-8",errors="replace");ls=s.splitlines()
        if n!="Functions.py":select=ls[:130]
        else:
            select=ls[:110]
        text[n]={"sha256":sha(b),"source_excerpt":select}
    return dict(pickle_static=p,readme_data_section=readme.split("Code")[0][:3500],author_code=text)
def tests():
    # Literal opcode sample for int 5; no loading, no arbitrary calls.
    q=inspect_pickle(b"\x80\x04K\x05.")
    assert q["protocol"]==4 and q["opcodes"]["BININT1"]==1
    print("PASS static opcode inventory only")
def main():
    tests()
    if "--test" in sys.argv:return
    r=dict(status="SOURCE_INTAKE",pickle_deserializations=0,semantic_data_rows_decoded=0,model_fits=0)
    try:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={"User-Agent":"Structural-resource-cohort-gate/1.0"}),timeout=90) as h:raw=h.read(MAX+1)
        if len(raw)!=9398956 or sha(raw)!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("source identity")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:r.update(audit(z))
        r.update(status="STATIC_COHORT_PROVENANCE_AUDITED",archive_sha256=SHA)
    except Exception as e:r.update(status="SOURCE_OR_SCHEMA_STOP",reason=type(e).__name__+": "+str(e)[:500])
    pathlib.Path("regional_resource_full_cohort_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True))
    print("FINAL "+json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
