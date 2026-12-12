import hashlib
import importlib.util
import itertools
import json
import math
import random
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).parent
MODELS=('spector2_max','specter_mfr','tpms','acl')


def tie_key(weights):
    return (sum(x!=0 for x in weights),tuple(-x for x in weights))


GRID=sorted((w for w in itertools.product(range(5),repeat=4) if sum(w)==4),key=tie_key)


def ranks(values):
    values=[Fraction(v) for v in values]
    return [2*sum(v<x for v in values)+sum(v==x for v in values)-1 for x in values]


def cost(truth, prediction):
    return abs(truth)*(2 if truth*prediction<0 else 1 if prediction==0 else 0)


def weighted_margin(differences,weights):
    return sum(a*b for a,b in zip(differences,weights))


def percentile(values,p):
    values=sorted(values);x=(len(values)-1)*p;i=math.floor(x);j=math.ceil(x)
    return values[i]+(values[j]-values[i])*(x-i)


def verify_freeze():
    freeze=json.loads((ROOT/'freeze.json').read_text())
    for name,expected in freeze['files'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
    source=json.loads((ROOT/'SOURCE_MANIFEST.json').read_text())
    for name,expected in source['source_files'].items():
        assert hashlib.sha256((ROOT/'sources/upstream'/name).read_bytes()).hexdigest()==expected,name


def fixtures():
    truth=[4,8,16]
    loss=lambda p:sum(cost(truth[i]-truth[j],p[i]-p[j]) for i,j in itertools.combinations(range(3),2))
    assert loss([0,1,2])==0 and loss([2,1,0])==48 and loss([0,0,0])==24
    assert cost(0,100)==0 and ranks(['1','1','3'])==[1,1,4]
    assert len(GRID)==35 and GRID[0]==(4,0,0,0)


def run():
    verify_freeze();fixtures()
    assert not (ROOT/'results/raw-outcomes.json').exists(), 'Preserve the first run; no overwrite'
    source=json.loads((ROOT/'inputs/reviewer-scores.json').read_text())
    reviewers=source['reviewers'];assert len(reviewers)==58
    loss_grid=[[0]*58 for _ in GRID]
    denominators=[0]*58
    cases=[]
    for ri,reviewer in enumerate(reviewers):
        assert reviewer['fold']==ri%5
        for profile in reviewer['profiles']:
            ranked={model:ranks(profile['scores'][model]) for model in MODELS}
            pairs=[]
            for i,j in itertools.combinations(range(len(reviewer['papers'])),2):
                truth=reviewer['papers'][i]['expertise_quarters']-reviewer['papers'][j]['expertise_quarters']
                differences=[ranked[m][i]-ranked[m][j] for m in MODELS]
                token='|'.join([reviewer['source_participant_id'],str(profile['replicate'])]+sorted([reviewer['papers'][i]['source_paper_id'],reviewer['papers'][j]['source_paper_id']]))
                pairs.append({'i':i,'j':j,'truth_difference_quarters':truth,'model_rank_differences':differences,
                    'tie_hash':hashlib.sha256(token.encode()).hexdigest()})
                denominators[ri]+=2*abs(truth)
                for gi,weights in enumerate(GRID):loss_grid[gi][ri]+=cost(truth,weighted_margin(differences,weights))
            cases.append({'reviewer':reviewer['reviewer'],'reviewer_position':ri,'replicate':profile['replicate'],
                'fold':reviewer['fold'],'model_rank2':ranked,'pairs':pairs})
    endpoints=[i for i,w in enumerate(GRID) if sum(x!=0 for x in w)==1]
    fits=[]
    for fold in range(5):
        training=[i for i,r in enumerate(reviewers) if r['fold']!=fold]
        test=[i for i,r in enumerate(reviewers) if r['fold']==fold]
        losses=[sum(values[i] for i in training) for values in loss_grid]
        selected=min(range(35),key=lambda i:(losses[i],tie_key(GRID[i])))
        single=min(endpoints,key=lambda i:(losses[i],tie_key(GRID[i])))
        fits.append({'fold':fold,'training_positions':training,'heldout_positions':test,
            'all_training_loss_units':losses,'mixture_weights':GRID[selected],
            'selected_single_weights':GRID[single]})
    totals={name:[0]*58 for name in ['mixture','selected_single','equal']+list(MODELS)}
    queue_totals={f'{policy}_{budget}':[0]*58 for policy in ['disagreement','single_margin','hash'] for budget in [10,20,40]}
    resolution={name:{kind:{'correct':0,'total':0,'ties':0} for kind in ['easy','hard']} for name in totals}
    for case in cases:
        ri=case['reviewer_position'];reviewer=reviewers[ri];fit=fits[case['fold']]
        for pair in case['pairs']:
            ds=pair['model_rank_differences'];truth=pair['truth_difference_quarters']
            margins={'mixture':weighted_margin(ds,fit['mixture_weights']),
                'selected_single':weighted_margin(ds,fit['selected_single_weights']),
                'equal':sum(ds),**dict(zip(MODELS,ds))}
            pair['margins']=margins;pair['cost_units']={name:cost(truth,value) for name,value in margins.items()}
            signs=[(v>0)-(v<0) for v in ds];pair['sign_disagreement']=max(signs)-min(signs)
            e1=reviewer['papers'][pair['i']]['expertise_quarters'];e2=reviewer['papers'][pair['j']]['expertise_quarters']
            kind='easy' if max(e1,e2)>=16 and min(e1,e2)<=8 else 'hard' if min(e1,e2)>=16 and e1!=e2 else None
            for name,value in margins.items():
                totals[name][ri]+=pair['cost_units'][name]
                if kind:
                    resolution[name][kind]['total']+=1
                    resolution[name][kind]['correct']+=int(truth*value>0)
                    resolution[name][kind]['ties']+=int(value==0)
        pairs=case['pairs']
        queues={
            'disagreement':sorted(range(len(pairs)),key=lambda i:(-pairs[i]['sign_disagreement'],abs(pairs[i]['margins']['mixture']),pairs[i]['tie_hash'])),
            'single_margin':sorted(range(len(pairs)),key=lambda i:(abs(pairs[i]['margins']['selected_single']),pairs[i]['tie_hash'])),
            'hash':sorted(range(len(pairs)),key=lambda i:pairs[i]['tie_hash'])}
        case['review_queues']={}
        for policy,order in queues.items():
            case['review_queues'][policy]={}
            for budget in [10,20,40]:
                chosen=order[:math.ceil(len(pairs)*budget/100)]
                chosen_set=set(chosen)
                # Every queue repairs the same mixture's pair decisions; ordering alone differs.
                remaining=sum(p['cost_units']['mixture'] for i,p in enumerate(pairs) if i not in chosen_set)
                case['review_queues'][policy][str(budget)]={'selected_pair_indices':chosen,'remaining_mixture_loss_units':remaining}
                queue_totals[f'{policy}_{budget}'][ri]+=remaining
    # Unchanged original source, k=None, on each fixed-model/profile version.
    spec=importlib.util.spec_from_file_location('original_scoring',ROOT/'sources/upstream/scripts/scoring.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    refs={r['source_participant_id']:{p['source_paper_id']:p['expertise_quarters']/4 for p in r['papers']} for r in reviewers}
    papers={p for values in refs.values() for p in values}
    source_checks=[]
    for model in MODELS:
        for rep in range(1,11):
            predictions=json.loads((ROOT/f'sources/upstream/predictions/{model}_d_20_{rep}_ta.json').read_text())
            actual=float(module.compute_kendall_tau(predictions,refs,papers,list(refs),k=None))
            selected=[c for c in cases if c['replicate']==rep]
            num=sum(p['cost_units'][model] for c in selected for p in c['pairs'])
            den=sum(2*abs(p['truth_difference_quarters']) for c in selected for p in c['pairs'])
            assert abs(actual-num/den)<1e-12
            source_checks.append({'model':model,'replicate':rep,'original_loss':actual,'exact_units':[num,den]})
    randomizer=random.Random(20261212)
    bootstrap_indices=[[randomizer.randrange(58) for _ in range(58)] for _ in range(10000)]
    def contrast(a,b):
        estimate=(sum(a)-sum(b))/sum(denominators)
        values=[(sum(a[i] for i in indices)-sum(b[i] for i in indices))/sum(denominators[i] for i in indices) for indices in bootstrap_indices]
        return {'estimate':estimate,'conditional_reviewer_bootstrap95':[percentile(values,.025),percentile(values,.975)]}
    summary={'state':'complete','reviewers':58,'annotations':477,'profile_cases':len(cases),
        'pairs_including_expertise_ties':sum(len(c['pairs']) for c in cases),
        'losses':{name:sum(values)/sum(denominators) for name,values in totals.items()},
        'primary_mixture_minus_training_selected_single':contrast(totals['mixture'],totals['selected_single']),
        'mixture_minus_fixed_specter2max':contrast(totals['mixture'],totals['spector2_max']),
        'reviewer_loss_improved':sum(a<b for a,b in zip(totals['mixture'],totals['selected_single'])),
        'reviewer_loss_worse':sum(a>b for a,b in zip(totals['mixture'],totals['selected_single'])),
        'reviewer_loss_tied':sum(a==b for a,b in zip(totals['mixture'],totals['selected_single'])),
        'oracle_queue_remaining_losses':{name:sum(values)/sum(denominators) for name,values in queue_totals.items()},
        'secondary_disagreement_minus_single_margin_at20':contrast(queue_totals['disagreement_20'],queue_totals['single_margin_20']),
        'resolution':resolution,'source_metric_comparisons':len(source_checks),
        'scope':'Released numerical scores, not new model inference. Cross-fitted rank aggregation on sparse self-reported expertise. Oracle queue correction is a ceiling, not actual human work or globally repaired ranking.'}
    out=ROOT/'results';out.mkdir(exist_ok=True)
    (out/'raw-outcomes.json').write_text(json.dumps({'state':'complete','grid':GRID,'fits':fits,'cases':cases,
        'reviewer_loss_units':totals,'reviewer_denominator_units':denominators,
        'reviewer_oracle_queue_loss_units':queue_totals,'source_checks':source_checks},indent=2)+'\n')
    (out/'bootstrap-indices.json').write_text(json.dumps(bootstrap_indices,separators=(',',':'))+'\n')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('Complete:580 profile cases,5 reviewer-heldout fits. Outcomes saved; independent checks required.')


if __name__=='__main__':run()
