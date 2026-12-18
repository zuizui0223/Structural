#!/usr/bin/env python3
"""Frozen descriptive held-transplant prediction. No transplant values in predictors."""
import argparse,collections,hashlib,io,json,re,zipfile
from pathlib import Path
import numpy as np
import openpyxl

EXPECTED_ARCHIVE='9ef231698bc176ed467dbddea8c60c1a7717b506e22977ac7457763b971c59e4'
EXPECTED_XLSX='4af1bd0b5c6d43af6287c8246483a02d6d525678c021f46865f335265e5c463f'
HOSTS=['hispidoides','morobensis','umbrae']
MODELS=['global','same_host','recipient','host_x_recipient']

def posterior(y):
    return (y.sum(axis=1)+.5)/(y.shape[1]+1)

def logit(p): return np.log(p/(1-p))
def expit(x): return 1/(1+np.exp(-x))

def scores(y,p):
    z=np.broadcast_to(p[:,None],y.shape)
    return {'log_loss':float(np.mean(-y*np.log(z)-(1-y)*np.log1p(-z))),
            'brier':float(np.mean((y-z)**2)),
            'expected_positive_per_bait':float(p.sum()),'observed_positive_per_bait':float(y.sum()/y.shape[1])}

def rank_auc(y,p):
    # Tie-aware AUC of species-level detection in each held bait, mean over two baits.
    auc=[]
    for j in range(y.shape[1]):
        a=p[y[:,j]==1];b=p[y[:,j]==0]
        if len(a) and len(b):auc.append(float(np.mean((a[:,None]>b[None,:])+.5*(a[:,None]==b[None,:]))))
    return float(np.mean(auc)) if auc else None

def load(path):
    b=Path(path).read_bytes(); assert hashlib.sha256(b).hexdigest()==EXPECTED_ARCHIVE
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        b=z.read('Bark_and_Ambrosia_Beetle_Data.xlsx')
    assert hashlib.sha256(b).hexdigest()==EXPECTED_XLSX
    w=openpyxl.load_workbook(io.BytesIO(b),data_only=True,read_only=True)
    assert len(w.sheetnames)==1
    rows=list(w.active.values);w.close()
    assert len(rows)==87 and len(rows[0])==33
    assert rows[0][:2]==('Beetle Species','Feeding Guild')
    meta=[]
    for h in rows[0][2:]:
        m=re.fullmatch(r'F\. ([a-z]+) \[(\d+)m-(\d+)(_T)?\]',h);assert m,h
        meta.append((m[1],int(m[2]),int(m[3]),bool(m[4])))
    names=[r[0] for r in rows[1:]];guilds=[r[1] for r in rows[1:]]
    assert len(set(names))==86 and len(set(meta))==31
    assert all(isinstance(x,int) and x>=0 for r in rows[1:] for x in r[2:])
    counts=np.array([r[2:] for r in rows[1:]],dtype=int)
    assert counts.shape==(86,31) and counts.sum()==32845
    return names,guilds,meta,counts

def analyze(names,guilds,meta,counts):
    Y=(counts>0).astype(int)
    native=np.array([not x[3] for x in meta]); assert native.sum()==25
    # Only taxa observed in the reference data are admitted. Novel detections
    # outside the reference pool are reported, not silently counted as negatives.
    pool=Y[:,native].any(axis=1)
    X=Y[pool]; gg=np.array(guilds)[pool]
    p0=posterior(X[:,native]);out=[]
    assert sorted({(h,e) for h,e,_,t in meta if t})==[('hispidoides',200),('morobensis',200),('umbrae',1200)]
    for h,e in [('hispidoides',200),('morobensis',200),('umbrae',1200)]:
        src=np.array([x[0]==h and not x[3] for x in meta]);rec=np.array([x[1]==e and not x[3] for x in meta]);target=np.array([x[0]==h and x[1]==e and x[3] for x in meta])
        assert src.sum()>0 and rec.sum()>0 and target.sum()==2 and not (src&rec).any() and not (native&target).any()
        ph=posterior(X[:,src]);pr=posterior(X[:,rec]);px=expit(logit(ph)+logit(pr)-logit(p0)); y=X[:,target]
        pred=dict(zip(MODELS,[p0,ph,pr,px])); s={k:dict(scores(y,p),auc=rank_auc(y,p)) for k,p in pred.items()}
        sy=X[:,src].any(axis=1);ry=X[:,rec].any(axis=1);ty=y.any(axis=1)
        classes={'both_reference':sy&ry,'source_only':sy&~ry,'recipient_only':~sy&ry,'neither_reference':~sy&~ry}
        comp={k:{'candidate_taxa':int(v.sum()),'observed_target_taxa':int((v&ty).sum()),'fraction_detected_in_target':float((v&ty).sum()/v.sum()) if v.any() else None} for k,v in classes.items()}
        guild={}
        for g in sorted(set(gg)):
            ix=gg==g
            guild[g]={'taxa':int(ix.sum()),'scores':{k:scores(y[ix],p[ix]) for k,p in pred.items()}}
        out.append({'host':h,'elevation_m':e,'source_bait_columns':int(src.sum()),'recipient_bait_columns':int(rec.sum()),'heldout_bait_columns':int(target.sum()),'target_taxa_all':int(Y[:,target].any(axis=1).sum()),'target_taxa_in_reference_pool':int(ty.sum()),'target_taxa_outside_reference_pool':int(Y[~pool][:,target].any(axis=1).sum()),'target_positive_occurrences_all':int(Y[:,target].sum()),'target_positive_occurrences_outside_reference_pool':int(Y[~pool][:,target].sum()),'scores':s,'reference_membership':comp,'guild':guild})
    summary={k:{metric:float(np.mean([g['scores'][k][metric] for g in out])) for metric in ['log_loss','brier','auc']} for k in MODELS}
    return {'status':'DESCRIPTIVE_HELD_TRANSPLANT_COMPLETE','archive_sha256':EXPECTED_ARCHIVE,'workbook_sha256':EXPECTED_XLSX,'primary_estimand':'mean bait-by-reference-taxon binary cross entropy; equal weight for three transplant groups','candidate_taxa_reference_only':int(pool.sum()),'taxa_observed_only_transplant':int((~pool).sum()),'transplant_groups':out,'group_equal_scores':summary,'combined_minus_host_log_loss':summary['host_x_recipient']['log_loss']-summary['same_host']['log_loss'],'combined_minus_recipient_log_loss':summary['host_x_recipient']['log_loss']-summary['recipient']['log_loss'],'old_scores_recomputed':False}

def test():
    assert np.allclose(posterior(np.array([[0,0],[1,1],[0,1]])),[1/6,5/6,.5]);assert np.allclose(expit(logit(np.array([.2,.5,.9]))),[.2,.5,.9]);assert abs(rank_auc(np.array([[1],[0]]),np.array([.5,.5]))-.5)<1e-12
    print('PASS smoothing, odds algebra, tie-aware AUC; reference-only split enforced in analyze')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('--output',required=True);a=p.parse_args();test();r=analyze(*load(a.archive));Path(a.output).write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n');print(json.dumps(r,indent=2,ensure_ascii=False))
