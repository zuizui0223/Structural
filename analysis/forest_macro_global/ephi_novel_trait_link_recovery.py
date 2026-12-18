#!/usr/bin/env python3
"""Frozen EPHI novel-link held-out prediction, followed by equal-budget flow comparison."""
import collections as co,csv,hashlib,io,json,math,pathlib,random,re,statistics as st,sys,warnings,zipfile
import numpy as np
import openpyxl
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_auc_score,average_precision_score,log_loss
from ephi_historical_flow import BASE,FILES,fetch,flow,UNIT,label,category,date,number,key,campaign,table as source_table
from ephi_trait_source import AV,get
SEED=20261213
INTERACTION_TEXT=None
PFILE="Plant_traits.txt"
PSHA="f7a1740a8f2da09b5fc9ac8ae08fa80f19f08709c5d11fd497325a5a362258f7"
ASHA="cd83411f4ee2298473ce8cd5e2fe9a5c27a70e3913a95dd48e7380ed8c247814"
WSHA="75075715750790e099e329e655bae8b45e428e3d1bb94388b6bfdbe4e3f7ad66"
CAMSHA="dc26e1640f9ff62ad2359c73f1ce3cf01fff9a4cc6500d734cf414b15b5699b1"
ISHA="ae80779a9cf1965f3700187d73f75c46e1c30795afee47fcd07fcd880ba28b79"
FILES[PFILE]=("cbe4016f10d24e3b8ca816f6c94b92a2",3_000_000)
def sha(b):return hashlib.sha256(b).hexdigest()
def table(name,required,r):
    global INTERACTION_TEXT
    if name!="Interactions_data_all.txt":
        t=source_table(name,required,r)
        if name=="Cameras_data_all.txt" and r["sources"][name]["sha256"]!=CAMSHA:raise ValueError("camera SHA")
        return t
    raw=fetch(name)
    if sha(raw)!=ISHA:raise ValueError("interaction SHA")
    r["sources"][name]={"sha256":ISHA,"bytes":len(raw),"md5":FILES[name][0]}
    INTERACTION_TEXT=raw.decode("utf-8-sig")
    t=csv.DictReader(io.StringIO(INTERACTION_TEXT))
    if not required<=set(t.fieldnames):raise ValueError("interaction schema")
    return t
def exposure(dep):
    good=set();eff=co.defaultdict(co.Counter)
    for (_,_,w),ds in dep.items():
        for d in ds:
            k,p,a,b,h=d
            if any(o!=d and not(o[3]<a or o[2]>b) for o in ds):continue
            good.add((k,w,p,a,b,h));eff[k][p]+=h
    return good,eff
def country(c):return re.sub(r"[\s_-]+"," ",(c or "").casefold()).strip()
def positive(x):
    v=number(x)
    return v if v is not None and v>0 else None
def binomial(p):
    return bool(re.fullmatch(r"[A-Z][a-z]+ [a-z][a-z-]+",p)) and p.split()[1] not in {"sp","cf","aff","spp"}
def traits(r):
    raw=fetch(PFILE)
    if sha(raw)!=PSHA:raise ValueError("plant trait SHA")
    t=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not {"country","site","plant_species","indiv_ID","tube_length"}<=set(t.fieldnames):raise ValueError("plant trait fields")
    groups=co.defaultdict(list);qa=co.Counter()
    for i,x in enumerate(t):
        qa["plant_rows"]+=1
        c,s,p=country(label(x["country"])),label(x["site"]),label(x["plant_species"]);v=positive(x["tube_length"])
        if not c or not p or v is None:qa["plant_missing_key_or_length"]+=1;continue
        ident=label(x["indiv_ID"])
        if not ident:ident=("row",i);qa["plant_missing_individual"]+=1
        groups[c,s,p,ident].append(10*v);qa["plant_positive_rows"]+=1
    loc=co.defaultdict(list);regional=co.defaultdict(list)
    for (c,s,p,i),vs in groups.items():
        z=st.median(vs)
        if s:loc[c,s,p].append(z)
        if binomial(p):regional[c,p].append(z)
    loc={k:st.median(v) for k,v in loc.items()};regional={k:st.median(v) for k,v in regional.items()}
    b=get(AV,70_000_000)
    if len(b)!=44694613 or sha(b)!=ASHA:raise ValueError("AVONET pinned archive SHA")
    with zipfile.ZipFile(io.BytesIO(b)) as z:wraw=z.read("ELEData/TraitData/AVONET1_Birdlife.xlsx")
    if sha(wraw)!=WSHA:raise ValueError("AVONET pinned workbook SHA")
    w=openpyxl.load_workbook(io.BytesIO(wraw),read_only=True,data_only=True)
    it=w["AVONET1_BirdLife"].iter_rows(values_only=True)
    h=list(next(it));idx={k:h.index(k) for k in ("Species1","Family1","Beak.Length_Culmen","Inference")}
    birds={};seen=set()
    for row in it:
        if category(row[idx["Family1"]])!="trochilidae":continue
        qa["bird_trochilidae_rows"]+=1
        s=label(row[idx["Species1"]]);v=positive(row[idx["Beak.Length_Culmen"]])
        if not s:continue
        if s in seen:raise ValueError("duplicate BirdLife species")
        seen.add(s)
        if v is None or category(row[idx["Inference"]])!="no":qa["bird_missing_or_inferred"]+=1;continue
        birds[s]=v
    r["trait_qa"]={**qa,"plant_individual_units":len(groups),"local_plant_traits":len(loc),"country_binomial_traits":len(regional),"bird_measured_traits":len(birds),"plant_sha256":PSHA,"bird_archive_sha256":ASHA,"bird_workbook_sha256":WSHA}
    return loc,regional,birds

def read_frames(r):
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
    edges=co.defaultdict(set); positive=co.defaultdict(set); clean_positive=co.defaultdict(set)
    good,effort=exposure(dep)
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
        edges[k[:2]].add((v,p));positive[k].add((v,p))
        if (k,w,p,candidates[0][2],candidates[0][3],candidates[0][4]) in good:clean_positive[k].add((v,p))
    r["source_qa"]=dict(qa);r["camera_status_counts"]=dict(status);r["campaign_exclusions"]=dict(fail);r["chronology_site_exclusions"]=dict(site_exclude)
    r["campaign_counts"]={"forest_with_campaign":len({k[:2] for k in census}),"census_campaigns":len(census),"admitted_campaigns":sum(map(len,admitted.values())),"sites_with_admitted_campaigns":len(admitted),"sites_split":len(split),"training_campaigns":sum(len(tr) for tr,te in split.values()),"evaluation_campaigns":sum(len(te) for tr,te in split.values())}
    return census,split,edges,positive,clean_positive,dep,good,effort


def history(k,hs,census,positive):
    pp={p for t in hs for p,v in census[t]["counts"].items() if v>0}
    e=set().union(*(positive[t] for t in hs));e={(b,p) for b,p in e if p in pp}
    bs=sorted({b for b,p in e});ps=sorted({p for b,p in e})
    if len(bs)<3 or len(ps)<4 or len(e)<8:return None
    B=st.mean(sum(census[t]["counts"].get(p,0) for p in ps) for t in hs)
    if B<=0:return None
    return (e,bs,ps,B)
def frame(k,hs,ts,census,positive,eff,trait):
    hist=history(k,hs,census,positive)
    if hist is None:return None
    e,bs,ps,B=hist
    loc,regional,bill=trait;c=country(k[0]);s=k[1]
    pl={p:loc.get((c,s,p),regional.get((c,p))) for p in ps}
    dB=co.Counter(b for b,p in e);dP=co.Counter(p for b,p in e)
    fB=co.Counter(b for t in hs for b in {b for b,p in positive[t]})
    fP=co.Counter(p for t in hs for p in eff[t] if eff[t][p]>0)
    out=[];qa=co.Counter()
    for t in ts:
        for p in ps:
            flowers=census[t]["counts"].get(p,0);hours=eff[t][p]
            if flowers<=0 or hours<=0:continue
            for b in bs:
                if (b,p) in e:continue
                qa["all_candidate_rows"]+=1
                if b not in bill or pl[p] is None:
                    qa["missing_trait_rows"]+=1;continue
                if (c,s,p) in loc:qa["local_plant_trait_rows"]+=1
                else:qa["country_plant_trait_rows"]+=1
                x=[math.log1p(100*flowers/B),math.log1p(hours),math.log1p(dB[b]),math.log1p(dP[p]),fB[b]/len(hs),fP[p]/len(hs),math.log(bill[b]),math.log(pl[p]),abs(math.log(bill[b]/pl[p]))]
                out.append((t,(b,p),x))
    return {"history":hist,"rows":out,"qa":dict(qa),"bird_trait_matches":sum(b in bill for b in bs),"plant_trait_matches":sum(pl[p] is not None for p in ps)}
def target_labels(dep,good,outer_campaigns):
    if INTERACTION_TEXT is None:raise ValueError("no pinned source text")
    labels=co.defaultdict(set);qa=co.Counter()
    for x in csv.DictReader(io.StringIO(INTERACTION_TEXT)):
        a=date(x["date"]);w=label(x["waypoint"])
        if a is None or not w:continue
        ds=[d for d in dep.get((*key(x),w),()) if d[2]<=a<=d[3]]
        if len(ds)!=1:continue
        k,p,lo,hi,h=ds[0]
        if k not in outer_campaigns:continue
        if (k,w,p,lo,hi,h) not in good:qa["excluded_overlap_pictures"]+=1;continue
        if category(x["interaction"])!="yes" or category(x["nectar_robbing"])!="no" or category(x["bird_family"])!="trochilidae":continue
        v=label(x["bird_species"])
        if not v:continue
        qa["heldout_legitimate_pictures"]+=1
        labels[k].add((v,p))
    qa["heldout_unique_campaign_pairs"]=sum(map(len,labels.values()))
    return labels,dict(qa)
def fitting(inner,outer):
    predictions={};qa={};widths=(6,8,9)
    for k,z in sorted(outer.items()):
        if not z["rows"]:qa[k]="no_complete_outer_candidates";continue
        xs=[];ys=[];weights=[]
        for j,rows in sorted(inner.items()):
            if j==k or not rows:continue
            xs.extend(x for x,y in rows);ys.extend(y for x,y in rows);weights.extend([1/len(rows)]*len(rows))
        if len(set(ys))!=2:qa[k]="training_one_class";continue
        X=np.array(xs);y=np.array(ys);W=np.array(weights);W*=len(W)/W.sum()
        Xt=np.array([row[2] for row in z["rows"]])
        pr=[]
        for m in widths:
            sc=StandardScaler().fit(X[:,:m],sample_weight=W)
            with warnings.catch_warnings():
                warnings.simplefilter("error",ConvergenceWarning)
                model=LogisticRegression(C=1.,solver="lbfgs",max_iter=1000).fit(sc.transform(X[:,:m]),y,sample_weight=W)
            pr.append(model.predict_proba(sc.transform(Xt[:,:m]))[:,1])
        predictions[k]=np.column_stack(pr)
        qa[k]={"train_rows":len(y),"train_positive":int(y.sum()),"train_sites":sum(j!=k and bool(v) for j,v in inner.items())}
    return predictions,qa
def augmentation(k,z,pred,census,te):
    e,bs,ps,B=z["history"];n,m=len(bs),len(ps);den=n*UNIT
    bidx={b:i for i,b in enumerate(bs)};pidx={p:i for i,p in enumerate(ps)}
    def idx(pairs):return tuple(sorted((bidx[b],pidx[p]) for b,p in pairs))
    graph=idx(e);scores=co.defaultdict(list)
    for row,v in zip(z["rows"],pred):scores[row[1]].append(v)
    pool=sorted(scores);K=min(math.ceil(.25*len(e)),len(pool))
    if not K:raise ValueError("no addition candidates after prediction")
    avg={p:np.mean(scores[p],axis=0) for p in pool}
    selected={str(j):set(sorted(pool,key=lambda p:(-avg[p][j],p))[:K]) for j in range(3)}
    seed=SEED+int.from_bytes(hashlib.sha256(("\x1f".join(k)+"\x1ftrait").encode()).digest()[:8],"big")
    rng=random.Random(seed);rand=[set(rng.sample(pool,K)) for _ in range(39)]
    gs={j:idx(e|v) for j,v in selected.items()};rs=[idx(e|v) for v in rand]
    gaps=[];gain=co.defaultdict(list)
    for t in te:
        cap=[int(round(den*census[t]["counts"].get(p,0.)/B)) for p in ps]
        F=flow(graph,n,m,cap);Q=min(den,sum(cap));gaps.append((Q-F)/den)
        for j,G in gs.items():
            x=flow(G,n,m,cap);assert F<=x<=Q;gain[j].append((x-F)/den)
        x=[flow(G,n,m,cap) for G in rs]
        assert all(F<=v<=Q for v in x)
        gain["random"].append(st.mean((v-F)/den for v in x))
    return {"candidates":len(pool),"K":K,"historic_gap":st.mean(gaps),"gain":{j:st.mean(v) for j,v in gain.items()}},selected
def metrics(rows,pred,labels,selected,flow_result):
    y=np.array([p in labels[t] for t,p,x in rows],dtype=int)
    out={"rows":len(y),"positives":int(y.sum()),"prevalence":float(y.mean()),"has_both":len(set(y))==2}
    for j in range(3):
        d={"logloss":float(log_loss(y,pred[:,j],labels=[0,1]))}
        if out["has_both"]:
            d.update(AUC=float(roc_auc_score(y,pred[:,j])),AP=float(average_precision_score(y,pred[:,j])))
        out[str(j)]=d
    out["gain_1_2"]=out["1"]["logloss"]-out["2"]["logloss"]
    out["gain_0_2"]=out["0"]["logloss"]-out["2"]["logloss"]
    positives={p for (t,p,x),v in zip(rows,y) if v}
    out["novel_pairs_recorded"]=len(positives)
    for j,S in selected.items():
        out[j]["added_pairs_recorded"]=len(S&positives)
        out[j]["added_precision"]=len(S&positives)/len(S)
        out[j]["added_recall"]=len(S&positives)/len(positives) if positives else None
    return out
def avg(x):return st.mean(x) if x else None
def summary(rows):
    r={"sites":len(rows),"countries":len({x["country"] for x in rows}),"rows":sum(x["metrics"]["rows"] for x in rows),"positives":sum(x["metrics"]["positives"] for x in rows),"auc_sites":sum(x["metrics"]["has_both"] for x in rows),"historic_gap":avg([x["flow"]["historic_gap"] for x in rows])}
    for j in ("0","1","2"):
        r[j]={v:avg([x["metrics"][j][v] for x in rows if x["metrics"][j].get(v) is not None]) for v in ("logloss","AUC","AP","added_precision","added_recall")}
    for j in ("gain_1_2","gain_0_2"):
        r[j]=avg([x["metrics"][j] for x in rows]);r[j+"_positive_sites"]=sum(x["metrics"][j]>0 for x in rows)
    r["flow_gain"]={j:avg([x["flow"]["gain"][j] for x in rows]) for j in ("0","1","2","random")}
    if r["historic_gap"]>0:r["flow_recovery_ratio_of_means"]={j:v/r["historic_gap"] for j,v in r["flow_gain"].items()}
    r["flow_M2_minus_baseline"]=r["flow_gain"]["2"]-r["flow_gain"]["0"]
    r["flow_M2_minus_M1"]=r["flow_gain"]["2"]-r["flow_gain"]["1"]
    r["flow_M2_minus_random"]=r["flow_gain"]["2"]-r["flow_gain"]["random"]
    return r
def tests():
    from ephi_historical_flow import tests as t
    t()
    a=("A","site","c");d1=(a,"p",date("2020-01-01"),date("2020-01-03"),2.)
    d2=(a,"p",date("2020-01-03"),date("2020-01-04"),3.)
    assert not exposure({("A","site","x"):{d1,d2}})[0]
    assert exposure({("A","site","x"):{d1}})[1][a]["p"]==2.
    assert binomial("A b") is False and binomial("Heliconia tortuosa") and not binomial("Heliconia sp")
    print("PASS source opportunity and exact historic-flow checks",flush=True)
def main():
    tests()
    if "--test" in sys.argv:return
    r={"analysis":"EPHI chronological novel-link detection and hypothetical capacity recovery","prior_endpoint_preserved":True,"target_outcomes_opened_after_prediction":False}
    try:
        trait=traits(r);print("TRAITS "+json.dumps(r["trait_qa"],sort_keys=True),flush=True)
        census,split,edges,pos,clean,dep,good,eff=read_frames(r)
        old=json.loads((BASE/"results/ephi_historical_flow_verified_log_receipt_20261213.json").read_text())
        if len(split)!=29 or sum(len(a) for a,b in split.values())!=339 or sum(len(b) for a,b in split.values())!=357 or r["source_qa"]["training_legitimate_hummingbird_pictures"]!=26898:raise ValueError("original chronology or training positive count changed")
        inner={};outer={};profiles=[];old_by_index={v["site_index"]:v for v in old["sites"]}
        for i,(k,(tr,te)) in enumerate(sorted(split.items()),1):
            a=frame(k,tr,te,census,pos,eff,trait)
            if a is None:raise ValueError("original outer graph no longer admitted")
            e,bs,ps,B=a["history"];o=old_by_index[i]
            if (len(e),len(bs),len(ps))!=(o["edges"],o["birds"],o["plants"]):raise ValueError("outer historic roster size mismatch")
            outer[k]=a
            cut=len(tr)//2;z=frame(k,tr[:cut],tr[cut:],census,pos,eff,trait)
            inner[k]=[] if z is None else [(x,int(p in clean[t])) for t,p,x in z["rows"]]
            profiles.append({"site_index":i,"country":k[0],"birds":len(bs),"plants":len(ps),"edges":len(e),"bird_trait_matches":a["bird_trait_matches"],"plant_trait_matches":a["plant_trait_matches"],"outer":a["qa"],"outer_complete":len(a["rows"]),"inner_rows":len(inner[k]),"inner_positive":sum(y for x,y in inner[k]),"inner_graph_admitted":z is not None})
        if sum(len(a["history"][0]) for a in outer.values())!=1123:raise ValueError("historical edge total")
        r["profiles"]=profiles
        print("FRAME "+json.dumps({"sites":len(profiles),"inner_rows":sum(v["inner_rows"] for v in profiles),"outer_rows":sum(v["outer_complete"] for v in profiles)},sort_keys=True),flush=True)
        pred,qa=fitting(inner,outer)
        # Predict and score flow before opening any target bird labels.
        prepared={};sig=hashlib.sha256();siteidx={k:i for i,k in enumerate(sorted(split),1)}
        r["folds"]=[]
        for k,z in sorted(outer.items()):
            q={"site_index":siteidx[k],"country":k[0],"support":qa.get(k)}
            if k in pred:
                f,S=augmentation(k,z,pred[k],census,split[k][1])
                old_gap=old_by_index[siteidx[k]]["factors"]["1.0"]["historical_gap"]
                if abs(f["historic_gap"]-old_gap)>1e-12:raise ValueError("historical baseline mismatch")
                for row,v in zip(z["rows"],pred[k]):sig.update(repr((row[0],row[1],v.tolist())).encode())
                for j,a in sorted(S.items()):sig.update(repr((j,sorted(a))).encode())
                prepared[k]=(f,S)
            r["folds"].append(q)
        r["pre_outcome_prediction_sha256"]=sig.hexdigest()
        r["model_fits"]=len(pred)*3
        print("PRE_OUTCOME "+json.dumps({"models":r["model_fits"],"prediction_sha256":r["pre_outcome_prediction_sha256"],"scored_sites":len(prepared)},sort_keys=True),flush=True)
        if not prepared:
            r["status"]="STOP_PREDICTION_SUPPORT"
        else:
            labels,lqa=target_labels(dep,good,{t for a,b in split.values() for t in b});r["target_outcomes_opened_after_prediction"]=True;r["target_qa"]=lqa
            result=[]
            for k,(f,S) in sorted(prepared.items()):
                result.append({"site_index":siteidx[k],"country":k[0],"flow":f,"metrics":metrics(outer[k]["rows"],pred[k],labels,S,f)})
            r["sites"]=result;r["summary"]=summary(result)
            r["by_country"]={c:summary([x for x in result if x["country"]==c]) for c in sorted({x["country"] for x in result})}
            r["country_equal"]={k:st.mean(z[k] for z in r["by_country"].values()) for k in ("gain_1_2","gain_0_2","flow_M2_minus_baseline","flow_M2_minus_M1","flow_M2_minus_random")}
            s=r["summary"]
            r["status"]="DESCRIPTIVE_SUPPORT" if s["sites"]>=10 and s["countries"]>=2 and s["gain_1_2"]>0 and s["gain_1_2_positive_sites"]>=math.ceil(2*s["sites"]/3) and s["gain_0_2"]>0 else "NOT_SUPPORTED"
    except Exception as e:r.update(status="SOURCE_OR_MODEL_STOP",reason=type(e).__name__+": "+str(e)[:400])
    pathlib.Path("ephi_novel_trait_link_recovery_receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False))
    print("FINAL "+json.dumps(r,separators=(",",":"),sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
