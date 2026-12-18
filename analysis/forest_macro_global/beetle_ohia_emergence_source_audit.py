#!/usr/bin/env python3
"""Audit public USGS direct-gallery and rearing tables, no biological effect."""
import csv,collections,hashlib,io,json,pathlib,re,urllib.request,urllib.parse,xml.etree.ElementTree as ET
ITEMS={
 "hawaii_tree_design":("67d3177cd34e1acf3979ceed","ROD tree description"),
 "hawaii_gallery_emergence":("67d3137dd34e1acf3979cebc","ROD beetles from boring dust traps"),
 "kauai_rearing":("655808bdd34ee4b6e05c642f","Reared Ambrosia Beetles"),
 "hawaii_tarping_parent":("673b93f4d34e689449dca891","Effects of Felling and Tarping Trees")}
BASE="https://www.sciencebase.gov/catalog"
def fetch(url,limit=12_000_000):
    if urllib.parse.urlparse(url).scheme!="https":raise ValueError("non-HTTPS official file")
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural-academic-source-audit/1.0","Accept":"*/*"}),timeout=25) as r:
        b=r.read(limit+1)
        if len(b)>limit:raise ValueError("bounded source limit exceeded")
    return b
def item(k):
    x=json.loads(fetch(BASE+"/item/"+k+"?format=json",3_000_000))
    if x.get("id")!=k:raise ValueError("ScienceBase item ID mismatch")
    return x
def norm(x):return " ".join(str(x or "").split())
def audit_csv(b):
    # Only profile width, field names, number of records, no biological values.
    t=b.decode("utf-8-sig")
    rd=csv.reader(io.StringIO(t))
    hdr=next(rd)
    if len(hdr)<2 or len(hdr)!=len(set(hdr)):raise ValueError("invalid comma table header")
    widths=collections.Counter(len(r) for r in rd if any(r))
    return {"header":hdr,"data_rows":sum(widths.values()),"widths":dict(widths)}
def localtag(e):return e.tag.rsplit("}",1)[-1]
def meta(b):
    root=ET.fromstring(b);out=[]
    for el in root.iter():
        if localtag(el)!="attr":continue
        lbl=next((norm(e.text) for e in el if localtag(e)=="attrlabl"),"")
        defs=next((norm(e.text) for e in el if localtag(e)=="attrdef"),"")
        if not lbl:continue
        codes=[]
        for e in el.iter():
            if localtag(e)=="edom":
                key=next((norm(c.text) for c in e if localtag(c)=="edomv"),"")
                definition=next((norm(c.text) for c in e if localtag(c)=="edomvd"),"")
                if key:codes.append([key,definition[:500]])
        out.append({"field":lbl,"definition":defs[:1000],"enumerated_values":codes[:50]})
    return out
def audit_item(k,label,expected):
    q={"id":k,"label":label,"status":"ITEM_INTAKE","files":[]}
    try:
        x=item(k);title=norm(x.get("title"))
        if expected.casefold() not in title.casefold():raise ValueError("source title mismatch: "+title)
        q.update(title=title,parent_id=x.get("parentId"),description=norm(x.get("summary") or x.get("body"))[:1500],child_ids=[],status="ITEM_IDENTITY_VERIFIED")
        fs=x.get("files") or []
        for f in fs:
            name=str(f.get("name") or "");url=f.get("downloadUri") or f.get("url")
            z={"name":name,"declared_bytes":f.get("size"),"official_file_url":url}
            if name.lower().endswith((".csv",".xml")) and url:
                try:
                    # Only URLs provided in the verified official ScienceBase item manifest.
                    b=fetch(url)
                    z.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
                    if f.get("size") is not None and int(f["size"])!=len(b):raise ValueError("published byte count mismatch")
                    if name.lower().endswith(".csv"):z["schema"]=audit_csv(b)
                    else:z["metadata_attributes"]=meta(b)
                    z["status"]="SCHEMA_VERIFIED"
                except Exception as e:z["status"]="FILE_ACCESS_OR_SCHEMA_STOP";z["reason"]=type(e).__name__+": "+str(e)[:400]
            q["files"].append(z)
        q["status"]="SOURCE_SCHEMA_RECEIPT" if any(z.get("schema") for z in q["files"]) else "NO_CSV_SCHEMA"
    except Exception as e:q["status"]="SOURCE_ACCESS_OR_IDENTITY_STOP";q["reason"]=type(e).__name__+": "+str(e)[:400]
    return q
def children(parent,expected):
    # Public ScienceBase documented item search by parent ID; only exact parent
    # relation and source titles used. No unverified guessed download endpoints.
    x=json.loads(fetch(BASE+"/items?"+urllib.parse.urlencode({"parentId":parent,"format":"json","max":100}),4_000_000))
    out=[]
    for v in x.get("items",[]):
        if v.get("parentId")!=parent:continue
        title=norm(v.get("title"))
        if re.search(expected,title,re.I):
            k=v["id"]
            if not re.fullmatch(r"[0-9a-f]{24}",k):continue
            out.append((k,title))
    return out
def main():
    r={"status":"SOURCE_INTAKE","old_island_scores_recomputed":False,"host_effects_scored":0,"original_biological_values_exported":False,"items":{}}
    for label,(k,title) in ITEMS.items():r["items"][label]=audit_item(k,label,title)
    # Parent identity verified by source-linked child; restrict discovery to rearing/felled
    # titles within that parent. Sticky flight captures not evidence of host emergence.
    targets=[]
    parent=r["items"]["hawaii_tree_design"].get("parent_id")
    if parent and parent==r["items"]["hawaii_gallery_emergence"].get("parent_id"):
        targets.append((parent,r"beetles emerging|description of felled|tree condition|presence of beetle galleries","hawaii_2019"))
    if r["items"]["hawaii_tarping_parent"]["status"] not in {"SOURCE_ACCESS_OR_IDENTITY_STOP"}:
        targets.append((ITEMS["hawaii_tarping_parent"][0],r"reared|rearing|emergence","hawaii_2022"))
    r["child_discovery"]=[]
    for parent,pattern,label in targets:
        try:
            cs=children(parent,pattern)
            r["child_discovery"].append({"parent":parent,"matches":cs})
            for k,title in cs[:8]:r["items"][label+"_"+k]=audit_item(k,label,title)
        except Exception as e:r["child_discovery"].append({"parent":parent,"reason":type(e).__name__+": "+str(e)[:300]})
    r["status"]="SOURCE_SCHEMA_ADMISSION_ONLY" if any(x["status"]=="SOURCE_SCHEMA_RECEIPT" for x in r["items"].values()) else "SOURCE_ACCESS_OR_SCHEMA_HOLD"
    pathlib.Path("ohia_emergence_source_receipt.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print(json.dumps(r,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":main()
