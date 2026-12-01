#!/usr/bin/env python3
"""Public Scoly-HUB geography export + dated regional checklists and taxonomy source admission.
Only aggregate metadata/field value vocabularies. No beetle-host geography effects."""
import collections,csv,hashlib,io,json,pathlib,tempfile,urllib.parse,urllib.request,zipfile,re
from html.parser import HTMLParser
import openpyxl
BASE="https://www.scolytinaehostsdatabase.eu/site/it/home/"
HELP="https://www.scolytinaehostsdatabase.eu/site/it/how-to-consult/"
ZEN=[
 ("Europe","10927845","beetles of Europe.xlsx","d2c85d38cb989a99247a5901939b5fc2"),
 ("North America","10927845","beetles of North America.xlsx","bca42fadb04aed4f566e444d0e04bda8"),
 ("2026 taxonomy","19089642","oo_1545224.tsv","a6034b270c0c0a328d8586d13e5df7bd")
]
def norm(x):return " ".join(str(x or "").split())
def download(url,md5=None,limit=20_000_000):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Structural academic source admission/1.0"}),timeout=60) as r:
        if r.status!=200:raise ValueError("non-200 response")
        data=r.read(limit+1)
        if len(data)>limit:raise ValueError("file too large for bounded source gate")
    if md5 and hashlib.md5(data).hexdigest()!=md5:raise ValueError("publisher MD5 mismatch")
    return data
def hashinfo(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def workbook(b):
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    out=[]
    for s in w:
        rows=s.values
        head=[norm(x) for x in next(rows)]
        # inspect only declared routing fields, not host association values
        keys={i:x for i,x in enumerate(head) if x.lower() in {"subfamily","nativeness","feeding guild","feeding_guild","native status","origin","tribe","feedingguild","feeding habit"}}
        ct={x:collections.Counter() for x in keys.values()}; n=0
        for row in rows:
            if not any(v is not None for v in row):continue
            n+=1
            for i,x in keys.items():ct[x][norm(row[i])]+=1
        out.append({"sheet":s.title,"header":head,"nonempty_data_rows":n,"routing_vocab":{x:dict(v) for x,v in ct.items()}})
    w.close();return out
def table(b):
    t=b.decode("utf-8-sig")
    # exported data format may be semicolon separated
    dialect=csv.Sniffer().sniff(t[:8192],delimiters="\t,;")
    rr=csv.reader(io.StringIO(t),dialect)
    header=next(rr);n=0; width=collections.Counter()
    for r in rr:
        if any(r):n+=1;width[len(r)]+=1
    return {"header":header,"delimiter":dialect.delimiter,"data_rows":n,"row_width_counts":dict(width)}
def public_portal():
    out={"url":BASE,"help":HELP,"status":"SOURCE_PORTAL_NOT_OPENED"}
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,channel="chrome")
            ctx=browser.new_context(accept_downloads=True)
            page=ctx.new_page()
            res=page.goto(BASE,wait_until="domcontentloaded",timeout=45000)
            out["http"]=res.status if res else None
            if not res or res.status!=200:
                out["status"]="SOURCE_PORTAL_HTTP_STOP";return out
            page.wait_for_timeout(2000)
            body=page.locator("body").inner_text()
            out["reported_update_20260930"]="30/09/2026" in body
            if "Export" not in body or "Filters" not in body:
                out["status"]="SOURCE_PORTAL_UI_SCHEMA_STOP";return out
            # Use the explicitly documented public Export control, no private endpoint.
            selects=page.locator("select").evaluate_all("""els=>els.map((e,i)=>({i,id:e.id,name:e.name,options:[...e.options].slice(0,12).map(o=>({text:o.text.trim(),value:o.value})) ,total:e.options.length}))""")
            out["public_selects"]=[{**x,"options":x["options"] if x["total"]<=12 else []} for x in selects]
            candidates=[]
            for x in selects:
                labels={o["text"].strip().lower():o["value"] for o in x["options"]}
                if {"general","hosts","geo"}<=set(labels):candidates.append((x["i"],labels["geo"]))
            if not candidates:
                # Labels may be numbered ("1. General", etc.).
                for x in selects:
                    labels={re.sub(r"^\d+\.\s*","",o["text"].strip().lower()):o["value"] for o in x["options"]}
                    if {"general","hosts","geo"}<=set(labels):candidates.append((x["i"],labels["geo"]))
            # The view and export selects may both have 3 matching options; require
            # exact context from associated public DOM (export ID/name or preceding heading).
            c2=[(i,v) for i,v in candidates if "export" in (selects[i]["id"]+" "+selects[i]["name"]).lower()]
            out["export_geo_candidates"]=[i for i,v in candidates]
            if len(c2)!=1:
                out["status"]="SOURCE_PORTAL_EXPORT_CONTROL_HOLD";return out
            i,value=c2[0]
            sel=page.locator("select").nth(i)
            if not sel.is_visible():
                out["status"]="SOURCE_PORTAL_CUSTOM_WIDGET_HOLD";return out
            sel.select_option(value=value)
            # only a visible explicit Export control, not arbitrary links.
            buttons=page.get_by_role("button",name="Export",exact=True)
            if buttons.count()!=1:
                out["status"]="SOURCE_PORTAL_EXPORT_BUTTON_HOLD";return out
            with page.expect_download(timeout=90000) as dl:
                buttons.click()
            d=dl.value
            b=pathlib.Path(d.path()).read_bytes()
            if len(b)>30_000_000:raise ValueError("public export exceeds bounded file limit")
            out["download_filename"]=d.suggested_filename;out["download"]=hashinfo(b)
            out["schema"]=table(b)
            out["status"]="PUBLIC_GEO_EXPORT_SOURCE_SCHEMA_READ"
            browser.close()
    except Exception as e:
        out["status"]="SOURCE_PORTAL_ACCESS_OR_SCHEMA_STOP";out["reason"]=type(e).__name__+": "+str(e)[:600]
    return out
def main():
    report={"schema":"structural.beetle_distribution_source_gate.v1","raw_rows_exported":False,"host_portfolio_effects_scored":0,"sources":{}}
    for label,r,f,md5 in ZEN:
        try:
            b=download(f"https://zenodo.org/records/{r}/files/{urllib.parse.quote(f)}?download=1",md5)
            report["sources"][label]={**hashinfo(b),"publisher_md5":md5,"status":"SOURCE_SCHEMA_READ","schema":table(b) if label=="2026 taxonomy" else workbook(b)}
        except Exception as e:report["sources"][label]={"status":"SOURCE_ACCESS_OR_SCHEMA_STOP","reason":type(e).__name__+": "+str(e)[:600]}
    report["portal"]=public_portal()
    pathlib.Path("distribution_source_receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":main()
