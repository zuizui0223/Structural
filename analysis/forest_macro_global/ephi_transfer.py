"""EPHI within-source transfer. See docs/FOREST_EPHI_TRANSFER_PLAN_20261218.md."""
import hashlib
import json
import math
import random
import sys
from statistics import mean
from functools import lru_cache
from unittest.mock import patch
import ephi_novel_trait_link_recovery as a


def frames():
    habitats = {}
    original = a.table

    def include_targets(name, required, report):
        rows = original(name, required, report)
        if name != 'Site_metadata_all.txt':
            return rows
        # Only change admission. Retain real habitat for disjoint model roles.
        data = list(rows)
        for row in data:
            k = a.key(row)
            h = a.category(row['habitat'])
            assert h in ('forest', 'deforested') and habitats.setdefault(k, h) == h
            row['habitat'] = 'forest'
        return data

    report = {}
    with patch.object(a, 'table', include_targets):
        census, split, _, pos, clean, dep, good, eff = a.read_frames(report)
    targets = sorted(k for k,h in habitats.items() if h == 'deforested')
    forest = sorted(set(split) - set(targets))
    assert len(targets) == 7 and len(forest) == 29
    assert sum(len(split[k][0]) for k in forest) == 339
    trait = a.traits(report)
    inner, outer, excluded = {}, {}, {}
    for k in forest:
        tr = split[k][0]
        mid = len(tr)//2
        z = a.frame(k,tr[:mid],tr[mid:],census,pos,eff,trait)
        inner[k] = [] if not z else [(x,int(p in clean[t])) for t,p,x in z['rows']]
    for i,k in enumerate(targets,1):
        if k not in split:
            excluded[i] = 'campaign/chronology'
            continue
        z = a.frame(k,*split[k],census,pos,eff,trait)
        if z and z['rows']:
            outer[k] = z
        else:
            excluded[i] = 'graph' if not z else 'no complete candidates'
    pred, qa = a.fitting(inner,outer)
    assert set(pred)==set(outer)
    print('FRAME',json.dumps(dict(excluded=excluded, training=next(iter(qa.values()),None))),flush=True)
    return targets, census, split, dep, good, outer, pred, excluded


def prepare(i,z,pred,census,te):
    e,bs,ps,B = z['history']
    n,m = len(bs),len(ps)
    den = n*a.UNIT
    graph = {(bs.index(b),ps.index(p)) for b,p in e}
    caps = {t: [round(den*census[t]['counts'].get(p,0)/B) for p in ps] for t in te}

    @lru_cache(None)
    def value(t,added):
        extra = {(bs.index(b),ps.index(p)) for b,p in added}
        return a.flow(sorted(graph | extra),n,m,caps[t])

    base = {t:value(t,frozenset()) for t in te}

    def gain(t,added):
        delta = value(t,frozenset(added))-base[t]
        assert 0 <= delta <= min(den,sum(caps[t]))-base[t]
        return delta/den

    candidates = {t:set() for t in te}
    pool = sorted({p for t,p,x in z['rows']})
    K = min(len(pool),math.ceil(len(e)/4))
    scores = {j:dict.fromkeys(pool,0.) for j in ('P','D','PD')}
    for (t,p,_),v in zip(z['rows'],pred,strict=True):
        assert p not in candidates[t] and p not in e
        candidates[t].add(p)
        d = gain(t,{p})
        scores['P'][p] += float(v[2])
        scores['D'][p] += d
        scores['PD'][p] += float(v[2])*d
    choices = {j:set(sorted(pool,key=lambda p:(-s[p],p))[:K]) for j,s in scores.items()}
    rng = random.Random(20261218+i)
    draws = [set(rng.sample(pool,K)) for _ in range(999)]
    sig = hashlib.sha256(repr((scores,[sorted(s) for s in [*choices.values(),*draws]])).encode()).hexdigest()

    def evaluate(labels):
        detected = {t:candidates[t] & labels.get(t,set()) for t in te}
        def outcome(S):
            return mean(gain(t,S & detected[t]) for t in te)
        actual = {j:outcome(S) for j,S in choices.items()}
        actual['random'] = mean(map(outcome,draws))
        ceiling = outcome(set(pool))
        assert max(actual.values()) <= ceiling+1e-12
        potential = {j:mean(gain(t,S) for t in te) for j,S in choices.items()}
        return dict(index=i,country=te[0][0],campaigns=len(te),pool=len(pool),K=K,
                    rows=len(z['rows']),missing=z['qa'].get('missing_trait_rows',0),
                    hits=sum(map(len,detected.values())),ceiling=ceiling,actual=actual,
                    selected_hits={j:sum(len(S & d) for d in detected.values()) for j,S in choices.items()},
                    potential=potential,overlap_PD_D=len(choices['PD'] & choices['D']))
    return sig,evaluate


def main():
    targets,census,split,dep,good,outer,pred,excluded = frames()
    locked = [prepare(i,outer[k],pred[k],census,split[k][1])
              for i,k in enumerate(targets,1) if k in outer]
    hashes = [s for s,f in locked]
    print('LOCK',json.dumps(hashes),flush=True)
    labels,_ = a.target_labels(dep,good,{t for k in outer for t in split[k][1]})
    sites = [f(labels) for s,f in locked]
    avg = {j:mean(x['actual'][j] for x in sites) for j in ('P','D','PD','random')} if sites else {}
    wins = sum(v['PD']>max(v['P'],v['D']) for v in (x['actual'] for x in sites))
    status = 'INSUFFICIENT' if len(sites)<4 else (
        'DESCRIPTIVE_ADVANTAGE' if wins*3>=2*len(sites) and avg['PD']>max(avg[j] for j in ('P','D','random'))
        else 'NOT_SUPPORTED')
    print('TRANSFER',json.dumps(dict(locks=hashes,sites=sites,excluded=excluded,means=avg,wins=wins,status=status),allow_nan=False))


def test():
    te = [('A','B','1'),('A','B','2')]
    z = dict(history=({('a','x'),('b','y')},['a','b'],['x','y'],2),
             rows=[(te[0],('a','y'),[])],qa={})
    _,f = prepare(1,z,[[0,0,.5]],{t:{'counts':{'y':2}} for t in te},te)
    assert f({})['actual']['PD']==0
    r = f({t:{('a','y')} for t in te})
    assert r['actual']['PD']==r['ceiling']==r['actual']['random']==.25
    assert r['potential']['PD']==.5


if __name__=='__main__':
    test()
    if '--test' not in sys.argv:
        main()
