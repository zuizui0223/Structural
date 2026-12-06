#!/usr/bin/env python3
"""Descriptive two-positive-bait host breadth by author feeding guild.
Native-range columns only; no reuse of transplant outcomes as target.
"""
import argparse, collections, hashlib, io, itertools, json, math, re, zipfile
from pathlib import Path
from statistics import mean
import openpyxl

ARCHIVE='9ef231698bc176ed467dbddea8c60c1a7717b506e22977ac7457763b971c59e4'
XLSX='4af1bd0b5c6d43af6287c8246483a02d6d525678c021f46865f335265e5c463f'
A='ambrosia beetle'; B='bark beetle'
ELEVATIONS=(200,700,1200,1700)

def load(path):
    b=Path(path).read_bytes(); assert hashlib.sha256(b).hexdigest()==ARCHIVE
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        b=z.read('Bark_and_Ambrosia_Beetle_Data.xlsx')
    assert hashlib.sha256(b).hexdigest()==XLSX
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
    assert len(w.sheetnames)==1
    rows=list(w.active.values);w.close()
    assert len(rows)==87 and len(rows[0])==33 and rows[0][:2]==('Beetle Species','Feeding Guild')
    meta=[]
    for j,label in enumerate(rows[0][2:]):
        m=re.fullmatch(r'F\. ([a-z]+) \[(\d+)m-(\d+)(_T)?\]',label);assert m
        meta.append((m[1],int(m[2]),int(m[3]),bool(m[4])))
    assert len(set(meta))==31 and sum(m[3] for m in meta)==6
    # Only read biological counts for natural-range samples.
    idx=[i for i,m in enumerate(meta) if not m[3]]
    data=[]
    assert len({r[0] for r in rows[1:]})==86
    assert collections.Counter(r[1] for r in rows[1:])=={A:57,B:29}
    for row in rows[1:]:
        counts=[row[i+2] for i in idx]
        assert all(isinstance(n,int) and n>=0 for n in counts)
        data.append((row[1],counts))
    return [meta[i] for i in idx],data

def distinct_prob(ns):
    n=sum(ns)
    assert n>=2
    return 1-sum(x*(x-1) for x in ns)/(n*(n-1))

def score(meta,data,ele,selected):
    hosts=sorted({meta[i][0] for i in selected})
    assert len(hosts)>=2 and len(selected)==2*len(hosts)
    assert all(sum(meta[i][0]==h for i in selected)==2 for h in hosts)
    # Species-level conditional probability that two distinct positive
    # bait records belong to different host species, exactly rarefied to 2.
    # Uniform no-preference opportunity benchmark for two of 2H baits.
    null=(2*len(hosts)-2)/(2*len(hosts)-1)
    vals={A:[],B:[]}; detected=collections.Counter(); singleton=collections.Counter()
    for g,counts in data:
        ns=[sum(counts[i]>0 for i in selected if meta[i][0]==h) for h in hosts]
        n=sum(ns)
        if n:detected[g]+=1
        if n==1:singleton[g]+=1
        if n>=2:vals[g].append((n,distinct_prob(ns)))
    ans={'hosts':len(hosts),'baits':len(selected),'both_guilds_eligible':bool(vals[A] and vals[B]),'uniform_pair_benchmark':null,
         'groups':{g:{'detected':detected[g],'one_positive_bait':singleton[g],'eligible':len(v),'mean_cross_host_pair_probability':mean(x[1] for x in v) if v else None} for g,v in vals.items()}}
    if not ans['both_guilds_eligible']:return ans
    ans['difference_ambrosia_minus_bark']=mean(x[1] for x in vals[A])-mean(x[1] for x in vals[B])
    strata=[]
    for n in sorted({x[0] for x in vals[A]}&{x[0] for x in vals[B]}):
        a=[v for nn,v in vals[A] if nn==n];b=[v for nn,v in vals[B] if nn==n]
        strata.append({'positive_baits':n,'ambrosia_n':len(a),'bark_n':len(b),'matched_weight':min(len(a),len(b)),'ambrosia_mean':mean(a),'bark_mean':mean(b),'difference':mean(a)-mean(b)})
    total=sum(s['matched_weight'] for s in strata)
    ans['prevalence_matched']={'strata':strata,'matched_weight_total':total,'ambrosia_mean':sum(s['ambrosia_mean']*s['matched_weight'] for s in strata)/total if total else None,'bark_mean':sum(s['bark_mean']*s['matched_weight'] for s in strata)/total if total else None,'difference':sum(s['difference']*s['matched_weight'] for s in strata)/total if total else None}
    return ans

def analyze(meta,data):
    by={};summary={};keys=['difference_ambrosia_minus_bark','prevalence_matched_difference']
    for e in ELEVATIONS:
        groups=collections.defaultdict(list)
        for i,(h,ee,r,t) in enumerate(meta):
            if ee==e:groups[h].append(i)
        assert len(groups) in {2,4} and min(map(len,groups.values()))>=2
        options=[list(itertools.combinations(groups[h],2)) for h in sorted(groups)]
        runs=[score(meta,data,e,tuple(itertools.chain.from_iterable(sel))) for sel in itertools.product(*options)]
        by[str(e)]=runs
        # All balanced subsets get equal weight; no selection by results.
        def avg(v):return mean(v) if all(x is not None for x in v) else None
        summary[str(e)]={'balanced_subsets':len(runs),'hosts':runs[0]['hosts'],'baits':runs[0]['baits'],'uniform_pair_benchmark':runs[0]['uniform_pair_benchmark'],
            'groups':{g:{k:avg([x['groups'][g][k] for x in runs]) for k in ['detected','one_positive_bait','eligible','mean_cross_host_pair_probability']} for g in [A,B]},
            'difference_ambrosia_minus_bark':avg([x.get('difference_ambrosia_minus_bark') for x in runs]),
            'prevalence_matched_difference':avg([x.get('prevalence_matched',{}).get('difference') for x in runs]),
            'prevalence_matched_weight':avg([x.get('prevalence_matched',{}).get('matched_weight_total') for x in runs]),
            'prevalence_matched_ambrosia_mean':avg([x.get('prevalence_matched',{}).get('ambrosia_mean') for x in runs]),
            'prevalence_matched_bark_mean':avg([x.get('prevalence_matched',{}).get('bark_mean') for x in runs])}
    assert sum(len(v) for v in by.values())==6 # three at 1700, one elsewhere
    out={'by_elevation':summary,'subset_details':by,'guild_source_counts':{A:57,B:29},'native_bait_columns':len(meta),'transplant_response_used':False}
    for k in keys:
        vals=[x[k] for x in summary.values() if x[k] is not None]
        out[k]={'elevation_equal_mean':mean(vals) if vals else None,'eligible_elevations':len(vals),'positive_elevations':sum(v>1e-12 for v in vals),'negative_elevations':sum(v< -1e-12 for v in vals),'adequate_descriptive_support':len(vals)>=3}
    out['strict_support_all_elevations']=all(v['groups'][g]['eligible']>=3 for v in summary.values() for g in [A,B])
    return out

def test():
    assert distinct_prob([2,0])==0 and distinct_prob([1,1])==1
    assert abs(distinct_prob([2,2])-2/3)<1e-12
    meta=[('x',200,1,False),('x',200,2,False),('y',200,1,False),('y',200,2,False)]
    q=score(meta,[(A,[1,0,1,0]),(B,[1,1,0,0])],200,[0,1,2,3]);assert q['difference_ambrosia_minus_bark']==1 and q['prevalence_matched']['difference']==1

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('archive');ap.add_argument('--out',required=True);args=ap.parse_args();test()
    meta,data=load(args.archive)
    result={'analysis_type':'post_outcome_separate_native_range_guild_breadth','status':'DESCRIPTIVE_GUILD_BREADTH_COMPLETE','source_archive_sha256':ARCHIVE,'source_workbook_sha256':XLSX,'old_scores_recomputed':False,'raw_rows_exported':False,**analyze(meta,data)}
    Path(args.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='subset_details'},indent=2,sort_keys=True))
