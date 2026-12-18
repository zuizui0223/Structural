#!/usr/bin/env python3
"""Post-outcome separate endpoint: cross-region transport of habitat-specific host sorting.
No previous canopy score or temporal breadth partition recomputed.
"""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
SHA='d8925c3865e7a96d5213f84223b185e6ab3d69f47e14689470b845c6698d7914'
HABS=['bark','wood','fungi','mould']
ENV=['Prop_conifers','Can_density','Veg_density','Elevation','Ter_roughness','Ver_structure','DW_amount','DW_richness','DW_structure']
LAMBDA=.01

def load(path):
    b=Path(path).read_bytes();assert hashlib.sha256(b).hexdigest()==SHA
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        t=z.read('Data_traits.csv'); s=z.read('Data_sites.csv')
        readme={k:hashlib.sha256(z.read(k)).hexdigest() for k in ['README_traits.txt','README_sites.txt']}
    tr=pd.read_csv(io.BytesIO(t));sites=pd.read_csv(io.BytesIO(s));
    assert len(tr)==233 and tr.Species.is_unique and len(sites)==384 and sites[['Region','Plot']].duplicated().sum()==0
    assert set(sites.columns[13:])==set(tr.Species) and set(tr.Host)=={'conifer','broadl','both'} and set(tr.Habitat)==set(HABS)
    assert sites[ENV].notna().all().all() and np.isfinite(sites[ENV].to_numpy()).all()
    mat=sites[tr.Species].to_numpy();assert np.isin(mat,[0,1]).all() and mat.sum()==6792
    rows=[];support={};
    for h in HABS:
        g=tr[tr.Habitat==h]; c=sites[g.loc[g.Host=='conifer','Species']].sum(axis=1);b=sites[g.loc[g.Host=='broadl','Species']].sum(axis=1)
        assert len(g)>0 and (c+b).sum()>0
        support[h]={'species_conifer':int((g.Host=='conifer').sum()),'species_broadl':int((g.Host=='broadl').sum()),'species_both_excluded':int((g.Host=='both').sum()),'positive_plot_habitat_cells':int(((c+b)>0).sum()),'detected_conifer_records':int(c.sum()),'detected_broadl_records':int(b.sum())}
        for i in range(len(sites)):
            if c.iloc[i]+b.iloc[i]==0:continue
            rows.append(dict(region=str(sites.Region.iloc[i]),plot=str(sites.Plot.iloc[i]),habitat=h,y=float(c.iloc[i]/(c.iloc[i]+b.iloc[i])),**{x:float(sites[x].iloc[i]) for x in ENV}))
    d=pd.DataFrame(rows)
    # equal region, plot within region, nonempty habitat within plot
    return d,{'archive_sha256':SHA,'trait_sha256':hashlib.sha256(t).hexdigest(),'sites_sha256':hashlib.sha256(s).hexdigest(),'readme_sha256':readme,'n_plots':len(sites),'n_species':len(tr),'n_presence':int(mat.sum()),'region_plot_counts':{str(k):int(v) for k,v in sites.groupby('Region').size().items()},'support':support,'conifer_fraction_range':[float(sites.Prop_conifers.min()),float(sites.Prop_conifers.max())],'eligible_plots':int(d[['region','plot']].drop_duplicates().shape[0]),'eligible_cells':len(d)}

def weights(d):
    n=d.groupby(['region','plot']).habitat.transform('size').to_numpy(float)
    p=d[['region','plot']].drop_duplicates().groupby('region').size()
    w=1/n/d.region.map(p).to_numpy(float);return w/w.sum()

def design(train,test,extra):
    # same fitted scaling for all habitat groups; no held-region statistics
    w=weights(train);x=train[ENV].to_numpy();z=test[ENV].to_numpy();mu=np.average(x,axis=0,weights=w);sd=np.sqrt(np.average((x-mu)**2,axis=0,weights=w));assert (sd>1e-10).all()
    def f(d,a):
        a=(a-mu)/sd
        h=np.column_stack([(d.habitat==k).to_numpy(float) for k in HABS[1:]])
        return np.column_stack([np.ones(len(d)),h,a]+([h*a[:,[0]]] if extra else []))
    return f(train,x),f(test,z),w,sd

def fit(train,test,extra):
    x,z,w,sd=design(train,test,extra);y=train.y.to_numpy()
    pen=np.ones(x.shape[1])*LAMBDA;pen[0]=0
    def loss(b):
        v=x@b;return float(w@(np.logaddexp(0,v)-y*v)+.5*np.dot(pen*b,b))
    def grad(b):return x.T@(w*(expit(x@b)-y))+pen*b
    res=minimize(loss,np.zeros(x.shape[1]),jac=grad,method='BFGS',options={'gtol':1e-9,'maxiter':800})
    assert np.max(np.abs(grad(res.x)))<1e-6 and np.isfinite(res.fun)
    # log odds per training SD; bark as reference, same host sorting slope under E0
    slopes={h:float(res.x[4]+(res.x[13+HABS[1:].index(h)] if extra and h!='bark' else 0.0)) for h in HABS}
    return np.clip(expit(z@res.x),1e-9,1-1e-9),slopes,sd[0]

def score(d,p):
    w=weights(d);y=d.y.to_numpy();return {'logloss':float(w@(-y*np.log(p)-(1-y)*np.log1p(-p))),'mse':float(w@((y-p)**2))}

def evaluate(d):
    folds=[]
    for r in sorted(d.region.unique()):
        tr=d[d.region!=r];te=d[d.region==r]
        assert set(tr.habitat)==set(te.habitat)==set(HABS)
        a,s0,sd=fit(tr,te,False);b,s1,sd1=fit(tr,te,True)
        e0=score(te,a);e1=score(te,b)
        folds.append({'region':r,'plots':len(te['plot'].unique()),'cells':len(te),'baseline':e0,'interaction':e1,'delta_logloss':e0['logloss']-e1['logloss'],'slopes_per_training_conifer_sd':s1,'bark_minus_mould_slope':s1['bark']-s1['mould'],'training_conifer_sd':float(sd),'by_habitat':{h:{'cells':int((te.habitat==h).sum()),'delta_logloss':score(te[te.habitat==h],a[te.habitat==h])['logloss']-score(te[te.habitat==h],b[te.habitat==h])['logloss']} for h in HABS}})
    a=float(np.mean([f['baseline']['logloss'] for f in folds]));b=float(np.mean([f['interaction']['logloss'] for f in folds]));_,full,sd=fit(d,d,True)
    return {'folds':folds,'region_equal_baseline_logloss':a,'region_equal_interaction_logloss':b,'delta':a-b,'relative_reduction':(a-b)/a,'positive_folds':sum(f['delta_logloss']>1e-12 for f in folds),'negative_folds':sum(f['delta_logloss']< -1e-12 for f in folds),'region_equal_baseline_mse':float(np.mean([f['baseline']['mse'] for f in folds])),'region_equal_interaction_mse':float(np.mean([f['interaction']['mse'] for f in folds])),'full_fit_slopes_per_conifer_sd':full,'full_conifer_sd':float(sd),'bark_minus_mould_positive_training_folds':sum(f['bark_minus_mould_slope']>0 for f in folds)}

def test():
    rng=np.random.default_rng(123);rows=[]
    for r in ['1','2','3']:
        for p in range(40):
            e=rng.normal(size=len(ENV))
            for h,k in zip(HABS,[2,1,.5,0]):
                rows.append(dict(region=r,plot=str(p),habitat=h,y=float(expit(k*e[0])),**dict(zip(ENV,e))))
    x=pd.DataFrame(rows);q=evaluate(x);assert q['delta']>0 and q['positive_folds']==3 and q['bark_minus_mould_positive_training_folds']==3
    # heldout outcome cannot affect training predictions
    tr=x[x.region!='1'];te=x[x.region=='1'];p=fit(tr,te,True)[0];v=te.copy();v['y']=1-v.y;assert np.allclose(fit(tr,v,True)[0],p)
    assert np.isclose(weights(x).sum(),1.)

def main():
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('--out',required=True);args=p.parse_args();test();d,source=load(args.archive)
    q={'status':'DESCRIPTIVE_HELD_REGION_SORTING_COMPLETE','source':source,'fixed_penalty':LAMBDA,'result':evaluate(d),'previous_canopy_and_temporal_scores_recomputed':False,'raw_rows_exported':False}
    Path(args.out).write_text(json.dumps(q,indent=2,sort_keys=True)+'\n');print(json.dumps(q,indent=2,sort_keys=True))
if __name__=='__main__':main()
