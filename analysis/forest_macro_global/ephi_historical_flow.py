#!/usr/bin/env python3
"""Historical-link maximum-flow budgets on held-out EPHI flower censuses."""
import collections as co,csv,datetime as dt,hashlib,io,json,math,pathlib,random,statistics as st,sys
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow
from ephi_source_schema import fetch,FILES
BASE=pathlib.Path(__file__).resolve().parent
FILES["Cameras_data_all.txt"]=("4d3feb34abbce72847c08c8d88e2ccd9",5_000_000)
SEED=20261213;UNIT=1000;DRAWS=39;FACTORS=(.5,1.,2.)
NA={"","na","nan","null","n/a"}
def label(v):
    s=str(v or "").strip()
    return None if s.casefold() in NA else s
def category(v):return (label(v) or "").casefold()
def date(v):
    try:return dt.date.fromisoformat((label(v) or "")[:10])
    except ValueError:return None
def number(v):
    try:
        x=float(v)
        return x if math.isfinite(x) and x>=0 else None
    except (TypeError,ValueError):return None
def key(row):return (label(row.get("country")),label(row.get("site")))
def campaign(row):return (*key(row),label(row.get("campaignID")))
def table(name,required,r):
    raw=fetch(name);sha=hashlib.sha256(raw).hexdigest()
    if name!="Cameras_data_all.txt":
        prior=json.loads((BASE/"results/ephi_source_schema_verified_log_receipt_20261213.json").read_text())
        if sha!=prior["files"][name]["sha256"]:raise ValueError("source digest changed")
    r["sources"][name]={"sha256":sha,"md5":FILES[name][0],"bytes":len(raw)}
    try:s=raw.decode("utf-8-sig")
    except UnicodeDecodeError:raise ValueError("non-UTF8 source; no guessed encoding")
    t=csv.DictReader(io.StringIO(s))
    if not required<=set(t.fieldnames or []):raise ValueError("required fields missing "+name)
    return t
def read(r):
    r["sources"]={};qa=co.Counter();status=co.Counter()
    forest=set();seen_sites={}
    for x in table("Site_metadata_all.txt",{"country","site","habitat"},r):
        k=key(x)
        if not all(k):qa["site_metadata_missing_key"]+=1;continue
        h=category(x["habitat"])
        if k in seen_sites and seen_sites[k]!=h:raise ValueError("conflicting site habitat")
        seen_sites[k]=h
        if h=="forest":forest.add(k)
    r["metadata_site_counts"]={"all":len(seen_sites),"forest":len(forest),"habitat_counts":dict(co.Counter(seen_sites.values()))}
    census=co.defaultdict(lambda:{"rows":0,"known":0,"dates":set(),"counts":co.Counter()})
    for x in table("Transect_data_all.txt",{"country","site","campaignID","date","plant_species","flowerAbundance"},r):
        qa["census_rows"]+=1;k=campaign(x)
        if k[:2] not in forest:qa["census_nonforest_or_unknown_site"]+=1;continue
        if not k[2]:qa["census_missing_campaign"]+=1;continue
        z=census[k];z["rows"]+=1;z["dates"].add(date(x["date"]))
        p=label(x["plant_species"]);v=number(x["flowerAbundance"])
        if p is None or v is None:qa["census_unknown_count_or_label"]+=1;continue
        z["known"]+=1;z["counts"][p]+=v
    dep=co.defaultdict(set);by_campaign=co.defaultdict(set)
    for x in table("Cameras_data_all.txt",{"country","site","campaignID","waypoint","plant_species","start_date","end_date","duration_sampling_hours","camera_problem"},r):
        qa["camera_rows"]+=1;k=campaign(x)
        if k[:2] not in forest:qa["camera_nonforest_or_unknown_site"]+=1;continue
        status[category(x["camera_problem"]) or "(missing)"]+=1
        if category(x["camera_problem"])!="no":qa["camera_problem_or_unknown"]+=1;continue
        p,w=label(x["plant_species"]),label(x["waypoint"]);a,b=date(x["start_date"]),date(x["end_date"]);h=number(x["duration_sampling_hours"])
        if not all(k) or not p or not w or a is None or b is None or a>b or h is None or h<=0:
            qa["camera_invalid_key_date_effort"]+=1;continue
        d=(k,p,a,b,h)
        dep[(*k[:2],w)].add(d);by_campaign[k].add((w,p,a,b,h));qa["camera_qualifying_rows"]+=1
    admitted=co.defaultdict(list);fail=co.Counter()
    for k,z in census.items():
        if None in z["dates"] or len(z["dates"])!=1:fail["multiple_or_invalid_census_date"]+=1;continue
        if z["known"]/z["rows"]<.95 or sum(z["counts"].values())<=0:fail["low_count_coverage_or_zero_total"]+=1;continue
        if not by_campaign.get(k):fail["no_qualifying_camera"]+=1;continue
        admitted[k[:2]].append((next(iter(z["dates"])),k))
    split={};site_exclude=co.Counter()
    for k,c in admitted.items():
        c.sort()
        if len(c)<8:site_exclude["less_than_8_admitted_campaigns"]+=1;continue
        if len(set(d for d,k0 in c))!=len(c):site_exclude["duplicate_census_dates"]+=1;continue
        tr=[x[1] for x in c[:len(c)//2]];te=[x[1] for x in c[len(c)//2:]]
        latest=max(v[3] for q in tr for v in by_campaign[q])
        first=min(min(census[q]["dates"]) for q in te)
        first_camera=min(v[2] for q in te for v in by_campaign[q])
        if latest>=min(first,first_camera):site_exclude["chronology_overlap"]+=1;continue
        split[k]=(tr,te)
    training=set(q for tr,te in split.values() for q in tr)
    edges=co.defaultdict(set)
    for x in table("Interactions_data_all.txt",{"country","site","waypoint","date","bird_species","bird_family","interaction","nectar_robbing"},r):
        qa["interaction_picture_rows"]+=1
        if key(x) not in split:continue
        a=date(x["date"]);w=label(x["waypoint"])
        if a is None or not w:qa["picture_invalid_date_id"]+=1;continue
        candidates=[d for d in dep.get((*key(x),w),()) if d[2]<=a<=d[3]]
        if len(candidates)!=1:
            qa["picture_unmatched_or_ambiguous_camera"]+=1;continue
        k,p,_,_,_=candidates[0]
        if k not in training:qa["picture_not_training_campaign"]+=1;continue
        # Later bird identity, behavior and interactions never used.
        qa["training_picture_unique_camera"]+=1
        if category(x["interaction"])!="yes" or category(x["nectar_robbing"])!="no" or category(x["bird_family"])!="trochilidae":continue
        v=label(x["bird_species"])
        if not v:qa["training_picture_unknown_bird"]+=1;continue
        qa["training_legitimate_hummingbird_pictures"]+=1
        edges[k[:2]].add((v,p))
    r["source_qa"]=dict(qa);r["camera_status_counts"]=dict(status);r["campaign_exclusions"]=dict(fail);r["chronology_site_exclusions"]=dict(site_exclude)
    r["campaign_counts"]={"forest_with_campaign":len({k[:2] for k in census}),"census_campaigns":len(census),"admitted_campaigns":sum(map(len,admitted.values())),"sites_with_admitted_campaigns":len(admitted),"sites_split":len(split),"training_campaigns":sum(len(tr) for tr,te in split.values()),"evaluation_campaigns":sum(len(te) for tr,te in split.values())}
    return census,split,edges
def flow(edges,n,m,capacities,witness=False):
    # Capacities are integer milli-demand units; graph edges have strict INF.
    a=n+m;z=a+1;inf=n*UNIT+1
    p=np.minimum(np.asarray(capacities,dtype=np.int64),n*UNIT)
    row=[a]*n+[i for i,j in edges]+list(range(n,n+m))
    col=list(range(n))+[n+j for i,j in edges]+[z]*m
    val=[UNIT]*n+[inf]*len(edges)+p.tolist()
    mat=csr_matrix((np.asarray(val,dtype=np.int64),(row,col)),shape=(z+1,z+1))
    f=maximum_flow(mat,a,z)
    value=int(f.flow_value);Q=min(n*UNIT,sum(int(x) for x in capacities))
    assert 0<=value<=Q
    if not witness:return value
    res=(mat-f.flow).tocsr();seen={a};stack=[a]
    while stack:
        i=stack.pop()
        for k in range(res.indptr[i],res.indptr[i+1]):
            j=int(res.indices[k])
            if res.data[k]>0 and j not in seen:seen.add(j);stack.append(j)
    S={i for i in seen if i<n};Nset={j for i,j in edges if i in S}
    deficit=len(S)*UNIT-sum(int(p[j]) for j in Nset)
    assert z not in seen and n*UNIT-value==deficit
    return value,len(S),len(Nset),deficit
def degrees(e,n,m):
    return (tuple(np.bincount([i for i,j in e],minlength=n)),tuple(np.bincount([j for i,j in e],minlength=m)))
def references(e,n,m,rng,draws=DRAWS):
    e=tuple(sorted(e));deg=degrees(e,n,m);out=[];accept=[]
    for _ in range(draws):
        a=list(e);s=set(a);accepted=0
        for t in range(30*len(a)):
            x,y=rng.sample(range(len(a)),2);i,j=a[x];k,l=a[y]
            if i==k or j==l or (i,l) in s or (k,j) in s:continue
            s.remove(a[x]);s.remove(a[y]);a[x]=(i,l);a[y]=(k,j);s.add(a[x]);s.add(a[y]);accepted+=1
        b=tuple(sorted(s));assert len(b)==len(e) and degrees(b,n,m)==deg
        out.append(b);accept.append(accepted)
    return out,accept
def site_analysis(k,tr,te,census,raw_edges):
    positive={p for t in tr for p,v in census[t]["counts"].items() if v>0}
    e={(v,p) for v,p in raw_edges if p in positive}
    birds=sorted({v for v,p in e});plants=sorted({p for v,p in e});n,m=len(birds),len(plants)
    if n<3 or m<4 or len(e)<8:return None,"insufficient_training_graph"
    B=st.mean(sum(census[t]["counts"].get(p,0.) for p in plants) for t in tr)
    if B<=0:return None,"zero_training_roster_supply"
    bidx={v:i for i,v in enumerate(birds)};pidx={v:i for i,v in enumerate(plants)}
    graph=tuple(sorted((bidx[v],pidx[p]) for v,p in e));den=n*UNIT
    seed=SEED+int.from_bytes(hashlib.sha256(("\x1f".join(k)).encode()).digest()[:8],"big")
    null,accept=references(graph,n,m,random.Random(seed))
    rec={"country":k[0],"training_campaigns":len(tr),"evaluation_campaigns":len(te),"birds":n,"plants":m,"edges":len(e),"raw_training_edges":len(raw_edges),
        "retained_edge_fraction":len(e)/len(raw_edges),"evaluation_flower_roster_fraction":sum(sum(census[t]["counts"].get(p,0.) for p in plants) for t in te)/sum(sum(census[t]["counts"].values()) for t in te),
        "unique_reference_graphs":len(set(null)),"unchanged_reference_draws":sum(g==graph for g in null),"mean_accepted_swaps":st.mean(accept),"factors":{}}
    for factor in FACTORS:
        rows=[]
        for t in te:
            capacities=[int(round(factor*den*census[t]["counts"].get(p,0.)/B)) for p in plants]
            Q=min(den,sum(capacities));F,s,ns,deficit=flow(graph,n,m,capacities,True)
            # Same exact demand and supply vector for every comparator.
            FN=[flow(g,n,m,capacities) for g in null]
            gn=[(Q-v)/den for v in FN]
            rows.append({"supply_to_demand":sum(capacities)/den,"coverage":F/den,"global_shortage":(den-Q)/den,"historical_gap":(Q-F)/den,
                "null_gap":st.mean(gn),"gap_minus_null":(Q-F)/den-st.mean(gn),"witness_consumer_fraction":s/n,"witness_plant_fraction":ns/m,
                "complete_access_supply_unavailable_fraction":(Q-F)/Q if Q else None,"nonzero_complete_supply":int(Q>0)})
            assert abs((1-F/den)-((den-Q)/den+(Q-F)/den))<1e-12
        rec["factors"][str(factor)]={v:st.mean(x[v] for x in rows if x[v] is not None) if any(x[v] is not None for x in rows) else None for v in rows[0]}
        rec["factors"][str(factor)]["access_gap_positive_campaigns"]=sum(x["historical_gap"]>0 for x in rows)
        rec["factors"][str(factor)]["campaigns_historical_gap_above_null"]=sum(x["gap_minus_null"]>1e-12 for x in rows)
    return rec,None
def aggregate(rows):
    out={}
    for factor in FACTORS:
        f=str(factor);names=rows[0]["factors"][f].keys()
        values={k:st.mean(z["factors"][f][k] for z in rows if z["factors"][f][k] is not None) if any(z["factors"][f][k] is not None for z in rows) else None for k in names}
        signs=co.Counter("higher" if x["factors"][f]["gap_minus_null"]>1e-12 else "lower" if x["factors"][f]["gap_minus_null"]< -1e-12 else "equal" for x in rows)
        out[f]={"site_equal":values,"site_signs":dict(signs)}
    return out
def tests():
    e=((0,0),(0,1),(1,0),(1,1))
    assert flow(e,2,2,[300,100],True)[0]==400
    assert flow(e,2,2,[1000,1000],True)[0]==2000
    assert flow(e,2,2,[0,0],True)[0]==0
    d=((0,0),(1,1))
    assert flow(d,2,2,[2000,0],True)==(1000,1,1,1000)
    g=[(i,j) for i in range(4) for j in (i,(i+1)%4)]
    ref,a=references(g,4,4,random.Random(1),4)
    assert all(degrees(x,4,4)==degrees(g,4,4) for x in ref)
    print("PASS exact capacity and min-cut identities, degree preservation",flush=True)
def main():
    tests()
    if "--test" in sys.argv:return
    r={"analysis":"EPHI historical legitimate link potential allocation on later flower censuses","model_fits":0,"evaluation_bird_outcomes_used":False,"reference_draws":DRAWS}
    try:
        census,split,edges=read(r);out=[];exc=co.Counter()
        for i,k in enumerate(sorted(split),1):
            tr,te=split[k];rec,why=site_analysis(k,tr,te,census,edges[k])
            if rec is None:exc[why]+=1;continue
            rec["site_index"]=i;out.append(rec)
        r["graph_exclusions"]=dict(exc);r["sites"]=out;r["admitted_sites"]=len(out);r["admitted_countries"]=len({x["country"] for x in out})
        if out:
            r["site_summary"]=aggregate(out);r["country_summary"]={c:aggregate([x for x in out if x["country"]==c]) for c in sorted({x["country"] for x in out})}
            r["country_equal_gap_minus_null"]={str(f):st.mean(z[str(f)]["site_equal"]["gap_minus_null"] for z in r["country_summary"].values()) for f in FACTORS}
            r["status"]="DESCRIPTIVE_STRUCTURAL_COMPLETE" if len(out)>=10 and r["admitted_countries"]>=2 else "LIMITED_SCOPE_DESCRIPTIVE_COMPLETE"
        else:r["status"]="STOP_TRAINING_SUPPORT"
    except Exception as e:r.update(status="SOURCE_OR_ACCOUNTING_STOP",reason=type(e).__name__+": "+str(e)[:350])
    pathlib.Path("ephi_historical_flow_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,sort_keys=True,separators=(",",":"),allow_nan=False),flush=True)
if __name__=="__main__":main()
