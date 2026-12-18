#!/usr/bin/env python3
"""Post-outcome sensitivity: enumerate equal-size native reference subsets."""
import argparse,itertools,json
from pathlib import Path
import numpy as np
from weiss_transplant_prediction import load,posterior,scores,rank_auc

def run(path):
    names,guilds,meta,counts=load(path)
    Y=(counts>0).astype(int)
    native=np.array([not x[3] for x in meta]); pool=Y[:,native].any(axis=1); X=Y[pool]
    result=[]
    for h,e in [('hispidoides',200),('morobensis',200),('umbrae',1200)]:
        a=[i for i,x in enumerate(meta) if x[0]==h and not x[3]]
        b=[i for i,x in enumerate(meta) if x[1]==e and not x[3]]
        t=[i for i,x in enumerate(meta) if x[0]==h and x[1]==e and x[3]]
        assert not (set(a)&set(b)) and not (set(a+b)&set(t)) and len(t)==2
        m=min(len(a),len(b));y=X[:,t]
        def all_scores(idx):
            ss=[]
            for v in itertools.combinations(idx,m):
                p=posterior(X[:,v]);ss.append(dict(scores(y,p),auc=rank_auc(y,p)))
            return ss
        aa,bb=all_scores(a),all_scores(b)
        am={k:float(np.mean([x[k] for x in aa])) for k in ['log_loss','brier','auc']};bm={k:float(np.mean([x[k] for x in bb])) for k in am}
        diffs=np.array([x['log_loss']-z['log_loss'] for x in aa for z in bb])
        result.append({'host':h,'elevation_m':e,'matched_reference_columns':m,'host_subsets':len(aa),'recipient_subsets':len(bb),'same_host_mean':am,'recipient_mean':bm,'host_minus_recipient_log_loss':am['log_loss']-bm['log_loss'],'all_subset_pair_difference_min':float(diffs.min()),'all_subset_pair_difference_max':float(diffs.max()),'recipient_wins':int((diffs>1e-12).sum()),'same_host_wins':int((diffs< -1e-12).sum()),'ties':int((abs(diffs)<=1e-12).sum())})
    a=float(np.mean([g['same_host_mean']['log_loss'] for g in result]));b=float(np.mean([g['recipient_mean']['log_loss'] for g in result]))
    return {'status':'DESCRIPTIVE_EQUAL_EFFORT_SENSITIVITY_COMPLETE','scope':'same 81 reference taxa and 6 heldout columns, exhaustive reference subsets at min host/recipient column count per group; same smoothing, no optimization','groups':result,'equal_group_host_logloss':a,'equal_group_recipient_logloss':b,'relative_recipient_reduction':(a-b)/a}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('--output',required=True);a=p.parse_args();r=run(a.archive);Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
