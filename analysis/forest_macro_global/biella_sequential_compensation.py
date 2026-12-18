#!/usr/bin/env python3
"""Frozen original-matrix Biella visitation-mass accounting."""
import collections as co,csv,hashlib,io,json,math,pathlib,re,zipfile
from floral_removal_source_intake import fetch
URL="https://api.figshare.com/v2/file/download/21113856"
SHA="44211ebb8b381159acff2ce806468aba6262d88544d5fc9664af3bdd8748410f"
MD5="6b4af000e871119ac84382ce8a1ade63"
ORDER={1:[("Anthriscus sylvestris",256),("Rubus caesius",315),("Knautia arvensis",83),("Galium mollugo",39)],2:[("Veronica teucrium",103),("Agrimonia eupatoria",96),("Centaurea scabiosa",96),("Securigera varia",26)],3:[("Aegopodium podagraria",141),("Veronica teucrium",26),("Knautia arvensis",45),("Origanum vulgare",55)]}
BASE=pathlib.Path(__file__).resolve().parent
def norm(s):return re.sub(r"[\s_-]+"," ",s.strip().casefold())
def sha(b):return hashlib.sha256(b).hexdigest()
def load_matrix(b):
    text=b.decode("utf-8-sig")
    rows=list(csv.reader(io.StringIO(text)))
    if len(rows)<2 or len(rows[0])<2:raise ValueError("empty matrix")
    h=rows[0][1:]
    if len(set(h))!=len(h) or any(not x.strip() for x in h):raise ValueError("visitor columns")
    out={};plants=set();norms=set()
    for row in rows[1:]:
        if len(row)!=len(h)+1:raise ValueError("ragged row")
        p=row[0]
        if not p.strip() or p in plants or norm(p) in norms:raise ValueError("plant label collision")
        plants.add(p);norms.add(norm(p))
        for v,raw in zip(h,row[1:]):
            a=float(raw)
            if not math.isfinite(a) or a<0 or a!=int(a):raise ValueError("noninteger or invalid count")
            if a:out[(norm(p),v)]=int(a)
    return out,{"plant_rows":len(plants),"visitor_columns":len(h),"positive_links":len(out),"total":sum(out.values())}
def load():
    b=fetch(URL,100000)
    if len(b)!=33899 or sha(b)!=SHA or hashlib.md5(b).hexdigest()!=MD5:raise ValueError("archive identity")
    receipt=json.loads((BASE/"results/floral_removal_archive_schema_verified_log_receipt_20261211.json").read_text())
    digests={m["name"]:m["sha256"] for m in receipt["Biella"]["members"]}
    nets={};qa={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names={x.filename for x in z.infolist() if not x.is_dir()}
        if names!=set(digests) or len(names)!=30:raise ValueError("archive member set")
        for s in (1,2,3):
            for k in range(5):
                phase="before" if k==0 else f"{k}spremoved"
                for arm in ("site","controlsite"):
                    name=f"data_publish/{arm}{s}_{phase}.csv";raw=z.read(name)
                    if sha(raw)!=digests[name]:raise ValueError("member identity")
                    net,q=load_matrix(raw)
                    if q["total"]<=0:raise ValueError("empty recorded network")
                    nets[arm,s,k]=net;qa[arm,s,k]=q
    return nets,qa,digests
def account(a,b,removed,k=1.):
    pre=co.Counter();post=co.Counter();lost=co.Counter();pre_all=co.Counter()
    for (p,v),n in a.items():
        pre_all[v]+=n
        if p in removed:lost[v]+=n*k
        else:pre[v]+=n*k
    for (p,v),n in b.items():
        if p in removed:raise ValueError("removed plant has post-removal positive visits")
        post[v]+=n
    groups={}
    def group(v):return "prior_removed_resource_user" if lost[v]>0 else ("other_pre_recorded" if pre_all[v]>0 else "post_only")
    for v in sorted(set(pre_all)|set(post)):
        g=groups.setdefault(group(v),co.Counter())
        d=post[v]-pre[v]
        g.update({"L":lost[v],"G":d,"pre_remaining":pre[v],"post_remaining":post[v],"positive_net_gain":max(d,0),"negative_net_gain":min(d,0),"taxon_units":1,"redetected":int(post[v]>0)})
    for p,v in set(a)|set(b):
        if p in removed:continue
        x=a.get((p,v),0)*k;y=b.get((p,v),0);d=y-x
        g=groups.setdefault(group(v),co.Counter())
        key="retained_link_change" if x>0 and y>0 else ("lost_old_link_change" if x>0 else "new_recorded_link_gain")
        g[key]+=d
    L=sum(lost.values());G=sum(post.values())-sum(pre.values());delta=G-L
    assert abs(sum(g["G"] for g in groups.values())-G)<1e-8
    assert abs(sum(g["L"] for g in groups.values())-L)<1e-8
    for g in groups.values():
        assert abs(g["G"]-sum(g[x] for x in ("retained_link_change","lost_old_link_change","new_recorded_link_gain")))<1e-8
        g["net"]=g["G"]-g["L"]
    return {"L":L,"G":G,"net":delta,"compensation":G/L if L else None,"pre_total":sum(a.values())*k,"post_total":sum(b.values()),"groups":{g:dict(v) for g,v in groups.items()}}
def merge(rows):
    r={k:sum(x[k] for x in rows) for k in ("L","G","net","pre_total","post_total")}
    r["compensation"]=r["G"]/r["L"] if r["L"] else None
    gs=co.defaultdict(co.Counter)
    for x in rows:
        for g,v in x["groups"].items():gs[g].update(v)
    r["groups"]={g:dict(v) for g,v in sorted(gs.items())}
    return r
def run(nets,qa,r):
    gate=[];sums={}
    for s,order in ORDER.items():
        sums[s]={}
        for t,(p,expected) in enumerate(order,1):
            a=nets["site",s,t-1];b=nets["site",s,t];n=norm(p)
            prev=sum(v for (q,_),v in a.items() if q==n)
            cumulative={norm(q) for q,_ in order[:t]}
            after=sum(v for (q,_),v in b.items() if q in cumulative)
            before_old=sum(v for (q,_),v in a.items() if q in cumulative-{n})
            gate.append({"site":s,"step":t,"removed":p,"published":expected,"matrix_pre":prev,"post_cumulative_removed":after,"pre_previously_removed":before_old,"pass":prev==expected and after==0 and before_old==0})
    r["removal_gate"]=gate
    r["network_summary"]=[{"arm":arm,"site":s,"phase":t,**v} for (arm,s,t),v in sorted(qa.items())]
    if not all(q["pass"] for q in gate):
        r["status"]="STOP_PUBLISHED_REMOVAL_MARGIN";return
    out={}
    for mode in ("raw","control_indexed"):
        steps=[];cumulative=[]
        for s,order in ORDER.items():
            for t,(p,_) in enumerate(order,1):
                a,b=nets["site",s,t-1],nets["site",s,t]
                c0,c1=qa["controlsite",s,t-1]["total"],qa["controlsite",s,t]["total"]
                k=c1/c0 if mode=="control_indexed" else 1.
                z=account(a,b,{norm(p)},k);z.update(site=s,step=t,control_pre=c0,control_post=c1,pre_scale=k)
                steps.append(z)
                cbase=qa["controlsite",s,0]["total"]
                k0=c1/cbase if mode=="control_indexed" else 1.
                z=account(nets["site",s,0],b,{norm(q) for q,_ in order[:t]},k0)
                z.update(site=s,step=t,pre_scale=k0)
                cumulative.append(z)
        out[mode]={"steps":steps,"by_stage":{str(t):merge([x for x in steps if x["step"]==t]) for t in range(1,5)},"by_site":{str(s):merge([x for x in steps if x["site"]==s]) for s in (1,2,3)},"all_steps":merge(steps),"cumulative":cumulative,"cumulative_by_stage":{str(t):merge([x for x in cumulative if x["step"]==t]) for t in range(1,5)}}
    r["accounting"]=out;r["status"]="ACCOUNTING_COMPLETE"
def tests():
    q=account({("x","a"):5,("p","a"):2,("p","b"):3},{("p","a"):4,("q","a"):1,("q","c"):2},{"x"})
    assert q["L"]==5 and q["G"]==2 and q["net"]==-3
    assert q["groups"]["prior_removed_resource_user"]["G"]==3
    assert q["groups"]["prior_removed_resource_user"]["retained_link_change"]==2
    assert q["groups"]["prior_removed_resource_user"]["new_recorded_link_gain"]==1
    assert q["groups"]["other_pre_recorded"]["lost_old_link_change"]==-3
    print("PASS exact count mass, visitor groups, old/new link identities",flush=True)
def main():
    tests();r={"analysis":"Biella sequential removal recorded visitation mass","published_removal_counts_seen":True,"independent_sites":3,"shared_control_site":1,"model_fits":0}
    try:
        nets,qa,digests=load()
        r["distinct_control_hashes"]=len({v for k,v in digests.items() if "/controlsite" in k})
        if r["distinct_control_hashes"]!=7:raise ValueError("shared control identity mismatch")
        run(nets,qa,r)
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:300])
    pathlib.Path("biella_sequential_compensation_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
