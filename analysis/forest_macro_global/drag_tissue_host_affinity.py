#!/usr/bin/env python3
"""Descriptive cross-species resource associations from Drag's original trait table.
Independent endpoint, NOT a rerun of the canopy/plot response.
Frozen comparison: bark versus fungi+mould; wood separately; no adaptive cutoffs.
"""
import argparse, collections, csv, hashlib, io, json, math, pathlib, statistics, zipfile
SHA='d8925c3865e7a96d5213f84223b185e6ab3d69f47e14689470b845c6698d7914'
HAB={'bark','wood','fungi','mould'}

def summary(rows):
    return {'species':len(rows), 'dual_affinity':sum(r['host']=='both' for r in rows), 'dual_affinity_fraction':statistics.mean(r['host']=='both' for r in rows), 'mean_decay':statistics.mean(r['decay'] for r in rows),'mean_log_length':statistics.mean(r['length'] for r in rows)} if rows else {'species':0}
def compare(rows):
    a=[r for r in rows if r['hab']=='bark']; b=[r for r in rows if r['hab'] in {'fungi','mould'}]
    if not a or not b:return None
    return {'bark':summary(a),'fungi_mould':summary(b),'difference_dual_fungi_mould_minus_bark':statistics.mean(r['host']=='both' for r in b)-statistics.mean(r['host']=='both' for r in a),'difference_decay_fungi_mould_minus_bark':statistics.mean(r['decay'] for r in b)-statistics.mean(r['decay'] for r in a)}
def analysis(rows):
    out={'source_species':len(rows),'by_habitat':{h:summary([r for r in rows if r['hab']==h]) for h in sorted(HAB)},'primary':compare(rows)}
    genera=collections.defaultdict(list)
    for r in rows:genera[r['genus']].append(r)
    # No claims of phylogenetic independence. Literal genus is a crude control.
    matched=[compare(v) for v in genera.values()];matched=[v for v in matched if v is not None]
    out['genus_matched']={'n_genera':len(matched),'n_bark':sum(q['bark']['species'] for q in matched),'n_fungi_mould':sum(q['fungi_mould']['species'] for q in matched)}
    for k in ['difference_dual_fungi_mould_minus_bark','difference_decay_fungi_mould_minus_bark']:
        vals=[q[k] for q in matched];out['genus_matched'][k]={'mean':statistics.mean(vals) if vals else None,'positive':sum(x>1e-12 for x in vals),'negative':sum(x< -1e-12 for x in vals),'tied':sum(abs(x)<=1e-12 for x in vals)}
    # Fixed secondary: equal-weight decay niche and affinity contrasts between
    # broad-leaved/conifer affinity vs both within each habitat. No regression
    # or posthoc subset search; expose all four categories and sample counts.
    out['within_habitat_dual_vs_single']={}
    for h in sorted(HAB):
        v=[r for r in rows if r['hab']==h];d=[r for r in v if r['host']=='both'];s=[r for r in v if r['host']!='both']
        out['within_habitat_dual_vs_single'][h]={'dual':summary(d),'single':summary(s),'decay_difference_dual_minus_single':statistics.mean(r['decay'] for r in d)-statistics.mean(r['decay'] for r in s) if d and s else None}
    return out

def test():
    r=[dict(hab='bark',host='broadl',decay=1,length=1,genus='A'),dict(hab='fungi',host='both',decay=4,length=1,genus='A'),dict(hab='wood',host='both',decay=3,length=1,genus='B')]
    q=analysis(r);assert q['primary']['difference_dual_fungi_mould_minus_bark']==1;assert q['genus_matched']['difference_decay_fungi_mould_minus_bark']['mean']==3

def main():
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('--out',required=True);a=p.parse_args();test()
    b=pathlib.Path(a.archive).read_bytes();assert hashlib.sha256(b).hexdigest()==SHA
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        src=z.read('Data_traits.csv');readme=z.read('README_traits.txt')
    rd=csv.DictReader(io.StringIO(src.decode('utf-8-sig')),delimiter=',')
    required={'Species','Decay_niche','Host','Habitat','Log_body_length'};assert required<=set(rd.fieldnames or [])
    rows=list(rd);assert len(rows)==233 and len({r['Species'] for r in rows})==233
    # Source vocabulary printed as a whole. Exact categories only. Numeric
    # decay values remain the author's continuous preference index.
    vocab={k:dict(collections.Counter(r[k].strip() for r in rows)) for k in ['Host','Habitat']}
    out={'status':'SOURCE_SCOPE_CHECK','archive_sha256':SHA,'trait_sha256':hashlib.sha256(src).hexdigest(),'readme_sha256':hashlib.sha256(readme).hexdigest(),'source_vocabulary':vocab,'plot_response_opened':False,'prior_scores_recomputed':False,'raw_taxa_exported':False}
    if set(vocab['Habitat'])!=HAB or len(vocab['Host'])!=3 or 'both' not in vocab['Host'] or any(not x or x.casefold() in {'na','nan','unknown','null'} for x in vocab['Host']):
        out['status']='SOURCE_VOCABULARY_HOLD'
    else:
        rr=[]
        for r in rows:
            sp=r['Species'].strip();g=sp.split('_')[0];assert g and '_' in sp
            d=float(r['Decay_niche']);l=float(r['Log_body_length']);assert math.isfinite(d) and math.isfinite(l)
            rr.append({'hab':r['Habitat'].strip(),'host':r['Host'].strip(),'decay':d,'length':l,'genus':g})
        out.update(status='DESCRIPTIVE_TRAIT_COMPARISON_COMPLETE',result=analysis(rr))
    pathlib.Path(a.out).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
