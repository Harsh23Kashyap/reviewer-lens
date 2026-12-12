"""Independent Fraction-based reconstruction. Does not import study.py."""
import argparse
import hashlib
import itertools
import json
import math
import random
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).parent


def exact_rank(values):
    ordered=sorted((Fraction(value),i) for i,value in enumerate(values))
    result=[None]*len(values)
    for _,group in itertools.groupby(enumerate(ordered),key=lambda item:item[1][0]):
        members=list(group);rank=members[0][0]+members[-1][0]
        for _,(_,position) in members:result[position]=rank
    return result


def pair_error(truth,prediction):
    if truth==0:return 0
    direction=Fraction(prediction,truth)
    multiplier=2 if direction<0 else 1 if direction==0 else 0
    return abs(truth)*multiplier


def check(release=False):
    frozen=json.loads((ROOT/'freeze.json').read_text())
    for name,digest in frozen['files'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    if not release:
        manifest=json.loads((ROOT/'SOURCE_MANIFEST.json').read_text())
        for name,digest in manifest['source_files'].items():
            assert hashlib.sha256((ROOT/'sources/upstream'/name).read_bytes()).hexdigest()==digest
    inputs=json.loads((ROOT/'inputs/reviewer-scores.json').read_text())
    raw=json.loads((ROOT/'results/raw-outcomes.json').read_text())
    summary=json.loads((ROOT/'results/summary.json').read_text())
    assert raw['state']==summary['state']=='complete'
    reviewers=inputs['reviewers'];models=inputs['models'];n=len(reviewers)
    assert n==58 and len(raw['cases'])==580
    assert [r['source_participant_id'] for r in reviewers]==sorted((r['source_participant_id'] for r in reviewers),key=lambda x:hashlib.sha256(('reviewer-mixture-v1:'+x).encode()).hexdigest())
    grids=[]
    for choice in itertools.combinations_with_replacement(range(4),4):
        grids.append(tuple(choice.count(i) for i in range(4)))
    preference=lambda w:(sum(value>0 for value in w),tuple(-value for value in w))
    grids.sort(key=preference)
    assert [list(w) for w in grids]==raw['grid'] and len(grids)==35
    grid_costs=[[0]*n for _ in grids];denominators=[0]*n
    totals={name:[0]*n for name in raw['reviewer_loss_units']}
    queues={name:[0]*n for name in raw['reviewer_oracle_queue_loss_units']}
    seen=set();pair_checks=0
    resolution={name:{kind:{'correct':0,'total':0,'ties':0} for kind in ['easy','hard']} for name in totals}
    source_units=defaultdict(lambda:[0,0])
    for case in raw['cases']:
        ri=case['reviewer_position'];reviewer=reviewers[ri];rep=case['replicate']
        assert (ri,rep) not in seen;seen.add((ri,rep))
        assert case['reviewer']==reviewer['reviewer'] and case['fold']==reviewer['fold']==ri%5
        profile=reviewer['profiles'][rep-1];assert profile['replicate']==rep
        ranks={m:exact_rank(profile['scores'][m]) for m in models}
        assert ranks==case['model_rank2']
        expected_pairs=list(itertools.combinations(range(len(reviewer['papers'])),2))
        assert len(case['pairs'])==len(expected_pairs)
        fit=raw['fits'][ri%5]
        for pair,(i,j) in zip(case['pairs'],expected_pairs):
            assert (pair['i'],pair['j'])==(i,j)
            truth=reviewer['papers'][i]['expertise_quarters']-reviewer['papers'][j]['expertise_quarters']
            assert truth==pair['truth_difference_quarters']
            delta=[ranks[m][i]-ranks[m][j] for m in models]
            assert delta==pair['model_rank_differences']
            margin=lambda w:sum(d*w for d,w in zip(delta,w))
            margins={'mixture':margin(fit['mixture_weights']),
                'selected_single':margin(fit['selected_single_weights']),
                'equal':margin((1,1,1,1)),**dict(zip(models,delta))}
            assert margins==pair['margins']
            costs={name:pair_error(truth,v) for name,v in margins.items()}
            assert costs==pair['cost_units']
            signs=set(1 if d>0 else -1 if d<0 else 0 for d in delta)
            assert max(signs)-min(signs)==pair['sign_disagreement']
            token='|'.join([reviewer['source_participant_id'],str(rep)]+sorted([reviewer['papers'][i]['source_paper_id'],reviewer['papers'][j]['source_paper_id']]))
            assert hashlib.sha256(token.encode()).hexdigest()==pair['tie_hash']
            denominators[ri]+=2*abs(truth)
            for gi,w in enumerate(grids):grid_costs[gi][ri]+=pair_error(truth,margin(w))
            e1=reviewer['papers'][i]['expertise_quarters'];e2=reviewer['papers'][j]['expertise_quarters']
            for name,value in margins.items():
                totals[name][ri]+=costs[name]
                kind='easy' if max(e1,e2)>=16 and min(e1,e2)<=8 else 'hard' if min(e1,e2)>=16 and e1!=e2 else None
                if kind:
                    resolution[name][kind]['total']+=1
                    resolution[name][kind]['correct']+=int(truth*value>0)
                    resolution[name][kind]['ties']+=int(value==0)
                if name in models:
                    source_units[name,rep][0]+=costs[name];source_units[name,rep][1]+=2*abs(truth)
            pair_checks+=1
        pairs=case['pairs']
        for policy in ['disagreement','single_margin','hash']:
            if policy=='hash':key=lambda p:(p['tie_hash'],)
            elif policy=='single_margin':key=lambda p:(abs(p['margins']['selected_single']),p['tie_hash'])
            else:key=lambda p:(-p['sign_disagreement'],abs(p['margins']['mixture']),p['tie_hash'])
            ordered=sorted(enumerate(pairs),key=lambda item:key(item[1]))
            for budget in [10,20,40]:
                count=(len(pairs)*budget+99)//100
                selected=[i for i,_ in ordered[:count]]
                record=case['review_queues'][policy][str(budget)]
                assert selected==record['selected_pair_indices']
                remaining=sum(pair['cost_units']['mixture'] for _,pair in ordered[count:])
                assert remaining==record['remaining_mixture_loss_units']
                queues[f'{policy}_{budget}'][ri]+=remaining
    assert totals==raw['reviewer_loss_units'] and denominators==raw['reviewer_denominator_units']
    assert queues==raw['reviewer_oracle_queue_loss_units'] and resolution==summary['resolution']
    for fold,fit in enumerate(raw['fits']):
        heldout=[i for i in range(n) if i%5==fold];train=[i for i in range(n) if i%5!=fold]
        assert fit['heldout_positions']==heldout and fit['training_positions']==train
        losses=[sum(vector[i] for i in train) for vector in grid_costs]
        assert losses==fit['all_training_loss_units']
        minimum=min(zip(losses,grids),key=lambda item:(item[0],preference(item[1])))[1]
        single=min((item for item in zip(losses,grids) if sum(v>0 for v in item[1])==1),key=lambda item:(item[0],preference(item[1])))[1]
        assert list(minimum)==fit['mixture_weights'] and list(single)==fit['selected_single_weights']
    for record in raw['source_checks']:
        units=source_units[record['model'],record['replicate']]
        assert units==record['exact_units'] and abs(record['original_loss']-units[0]/units[1])<1e-12
    indices=json.loads((ROOT/'results/bootstrap-indices.json').read_text())
    rng=random.Random(20261212)
    assert indices==[[rng.randrange(n) for _ in range(n)] for _ in range(10000)]
    def validate_contrast(a,b,record):
        assert abs(float(Fraction(sum(a)-sum(b),sum(denominators)))-record['estimate'])<1e-12
        estimates=sorted(Fraction(sum(a[i]-b[i] for i in draw),sum(denominators[i] for i in draw)) for draw in indices)
        for probability,actual in zip([Fraction(1,40),Fraction(39,40)],record['conditional_reviewer_bootstrap95']):
            position=(len(estimates)-1)*probability;low=position.numerator//position.denominator;high=math.ceil(position)
            expected=estimates[low]+(estimates[high]-estimates[low])*(position-low)
            assert abs(float(expected)-actual)<1e-12
    validate_contrast(totals['mixture'],totals['selected_single'],summary['primary_mixture_minus_training_selected_single'])
    validate_contrast(totals['mixture'],totals['spector2_max'],summary['mixture_minus_fixed_specter2max'])
    validate_contrast(queues['disagreement_20'],queues['single_margin_20'],summary['secondary_disagreement_minus_single_margin_at20'])
    for name,vector in totals.items():assert abs(sum(vector)/sum(denominators)-summary['losses'][name])<1e-12
    for name,vector in queues.items():assert abs(sum(vector)/sum(denominators)-summary['oracle_queue_remaining_losses'][name])<1e-12
    assert summary['reviewer_loss_improved']==sum(a<b for a,b in zip(totals['mixture'],totals['selected_single']))
    assert summary['reviewer_loss_worse']==sum(a>b for a,b in zip(totals['mixture'],totals['selected_single']))
    assert summary['reviewer_loss_tied']==sum(a==b for a,b in zip(totals['mixture'],totals['selected_single']))
    report={'pass':True,'case_checks':len(seen),'exact_pair_checks':pair_checks,'independent_training_grid_checks':175,
        'bootstrap_contrasts_recomputed':3,'source_hashes_checked':not release,
        'scope':'Independent Fraction ranks/costs/grid fits/queues/conditional bootstrap from released numerical inputs. No new neural inference, human feedback or global assignment proof.'}
    target=ROOT/'results'/('release-independent-check.json' if release else 'independent-check.json')
    target.write_text(json.dumps(report,indent=2)+'\n');print(report)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--release',action='store_true');args=parser.parse_args();check(args.release)
