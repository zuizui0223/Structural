#!/usr/bin/env python3
"""Pinned 2019 plant-count compensation; separate from failed 2020 crosswalk."""
import collections as co,csv,hashlib,io,json,math,pathlib,re,unicodedata,zipfile
from floral_removal_source_intake import fetch
from biella_sequential_compensation import ORDER
URL="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6517441/supplementaryFiles"
FILE="41598_2019_43553_MOESM3_ESM.csv"
SHA="44699eda843f20539a88757abc7c3f1228c82f1d05a71d0c4a82962ef2400a79"
FIELDS=["site","removal_event","transect_id","plant_id","flowers_counts","pollinator_abundances"]
def norm(x):return re.sub(r"[\s_-]+"," ",unicodedata.normalize("NFC",x).strip().casefold())
def site(x):
    s=re.sub(r"[\s_-]+","",x.strip().casefold())
    m=re.fullmatch(r"(?:site)?([123])",s)
    if m:return "site",int(m.group(1))
    m=re.fullmatch(r"(?:controlsite|sitecontrol|control)([123])",s)
    if m:return "control",int(m.group(1))
    # A named shared control without an explicit treatment-site correspondence
    # is retained in QA, not silently assigned to all three schedules.
    if s in {"control","controlsite","sitecontrol"}:return "shared_control",0
    raise ValueError("unrecognized site label "+repr(x))
def phase(x):
    s=re.sub(r"[\s_.-]+","",x.strip().casefold())
    if s in {"before","preremoval","0","0spremoved","0sppremoved","0sp","0spp","before0"}:return 0
    m=re.fullmatch(r"(?:rem)?([1234])(?:sp|spp|species)?(?:removed|removal)?",s)
    if m:return int(m.group(1))
    m=re.fullmatch(r"(?:after|removal|stage)([1234])",s)
    if m:return int(m.group(1))
    raise ValueError("unrecognized removal event "+repr(x))
def ncount(x):
    n=float(x)
    if not math.isfinite(n) or n<0 or n!=int(n):raise ValueError("invalid visit count")
    return int(n)
def read(raw,r):
    t=raw.decode("utf-8-sig")
    rd=csv.DictReader(io.StringIO(t))
    if rd.fieldnames!=FIELDS:raise ValueError("schema mismatch")
    rows=list(rd)
    r["literal_site_labels"]=sorted({x["site"] for x in rows})
    r["literal_phase_labels"]=sorted({x["removal_event"] for x in rows})
    m=co.defaultdict(co.Counter);qa=co.defaultdict(co.Counter);tr=co.defaultdict(set);labels=co.defaultdict(set);keymap=co.defaultdict(set)
    for x in rows:
        a,s=site(x["site"]);k=phase(x["removal_event"]);key=(a,s,k);keymap[key].add((x["site"],x["removal_event"]))
        p=norm(x["plant_id"]);n=ncount(x["pollinator_abundances"])
        if not p or p in {"na","nan","none"} or not x["transect_id"].strip():raise ValueError("missing plant/transect")
        labels[p].add(x["plant_id"].strip())
        m[key][p]+=n
        qa[key]["rows"]+=1;qa[key]["positive_visit_rows"]+=int(n>0);tr[key].add(x["transect_id"])
        fc=x["flowers_counts"].strip()
        if fc and fc.casefold() not in {"na","nan"}:
            f=float(fc)
            if not math.isfinite(f) or f<0:raise ValueError("invalid recorded flower count")
            qa[key]["positive_visit_nonpositive_flower_rows"]+=int(n>0 and f<=0)
        else:qa[key]["flower_count_missing_rows"]+=1
    if any(len(x)>1 for x in labels.values()):raise ValueError("plant label collision")
    if any(len(x)>1 for x in keymap.values()):raise ValueError("site-stage label collision")
    r["source_profile"]=[{"arm":a,"site":s,"stage":k,"total":sum(m[a,s,k].values()),"transect_labels":len(tr[a,s,k]),**qa[a,s,k]} for a,s,k in sorted(m)]
    if not all(("site",s,k) in m and sum(m["site",s,k].values())>0 for s in (1,2,3) for k in range(5)):raise ValueError("missing treatment stage")
    return m
def budget(a,b,removed,k=1.):
    L=k*sum(a.get(p,0) for p in removed)
    if any(b.get(p,0)>0 for p in removed):raise ValueError("removed plant still positively recorded")
    gain=loss=0.;groups=co.defaultdict(co.Counter)
    for p in set(a)|set(b):
        if p in removed:continue
        x=k*a.get(p,0);y=b.get(p,0);d=y-x
        lab="both_positive" if x>0 and y>0 else ("pre_only_positive" if x>0 else "post_only_positive" if y>0 else "both_zero")
        g=groups[lab];g["gain"]+=max(d,0);g["loss"]+=max(-d,0);g["net"]+=d
        gain+=max(d,0);loss+=max(-d,0)
    G=gain-loss
    A=k*sum(a.values());B=sum(b.values())
    assert abs(B-A-(G-L))<1e-7
    return {"L":L,"G":G,"net":G-L,"compensation":G/L if L>0 else None,"gross_remaining_gain":gain,"gross_remaining_loss":loss,"pre_total":A,"post_total":B,"groups":{k:dict(v) for k,v in groups.items()}}
def merge(rows):
    q={k:sum(x[k] for x in rows) for k in ("L","G","net","gross_remaining_gain","gross_remaining_loss","pre_total","post_total")}
    q["compensation"]=q["G"]/q["L"] if q["L"] else None
    g=co.defaultdict(co.Counter)
    for x in rows:
        for k,v in x["groups"].items():g[k].update(v)
    q["groups"]={k:dict(v) for k,v in g.items()}
    return q
def evaluate(m,r):
    gate=[]
    for s,order in ORDER.items():
        for t,(p,n) in enumerate(order,1):
            a,b=m["site",s,t-1],m["site",s,t];removed={norm(q) for q,_ in order[:t]}
            v=a.get(norm(p),0);post=sum(b.get(q,0) for q in removed)
            old=sum(a.get(q,0) for q in removed-{norm(p)})
            gate.append(dict(site=s,stage=t,published=n,source=v,post_removed=post,pre_previous_removed=old,pass_gate=v==n and post==0 and old==0))
    r["removal_gate"]=gate
    if not all(x["pass_gate"] for x in gate):r["status"]="STOP_PUBLISHED_REMOVAL_MARGIN";return
    control=all(("control",s,t) in m and sum(m["control",s,t].values())>0 for s in (1,2,3) for t in range(5))
    r["explicit_matched_control_schedule"]=control
    out={}
    for mode in (["raw","control_indexed"] if control else ["raw"]):
        step=[];cumulative=[]
        for s,order in ORDER.items():
            for t,(p,n) in enumerate(order,1):
                k=sum(m["control",s,t].values())/sum(m["control",s,t-1].values()) if mode=="control_indexed" else 1.
                k0=sum(m["control",s,t].values())/sum(m["control",s,0].values()) if mode=="control_indexed" else 1.
                step.append(dict(site=s,stage=t,**budget(m["site",s,t-1],m["site",s,t],{norm(p)},k)))
                cumulative.append(dict(site=s,stage=t,**budget(m["site",s,0],m["site",s,t],{norm(x) for x,_ in order[:t]},k0)))
        out[mode]={"steps":step,"all_steps":merge(step),"by_stage":{str(t):merge([x for x in step if x["stage"]==t]) for t in range(1,5)},"by_site":{str(s):merge([x for x in step if x["site"]==s]) for s in (1,2,3)},"cumulative_by_stage":{str(t):merge([x for x in cumulative if x["stage"]==t]) for t in range(1,5)}}
    r["accounting"]=out;r["status"]="ACCOUNTING_COMPLETE"
def main():
    assert phase("Rem_1sp")==1 and phase("Rem_4sp")==4
    z=budget({"a":10,"b":4,"c":2},{"b":8,"d":1},{"a"});assert z["L"]==10 and z["G"]==3 and z["net"]==-7
    r={"analysis":"2019 original plant-level removal compensation","strict_2020_stop_preserved":True,"model_fits":0}
    try:
        raw=fetch(URL,12_000_000)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            b=z.read(FILE)
        if len(b)!=102192 or hashlib.sha256(b).hexdigest()!=SHA:raise ValueError("member source identity")
        m=read(b,r);evaluate(m,r)
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("biella_2019_plant_compensation_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
