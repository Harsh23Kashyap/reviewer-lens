"""Acquire a numerical projection and frozen reviewer folds without scoring outcomes."""
import csv
import hashlib
import json
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).parent
UPSTREAM=ROOT/'sources/upstream'
MODELS=('spector2_max','specter_mfr','tpms','acl')


def prepare():
    rows=list(csv.DictReader((UPSTREAM/'data/evaluations.csv').open(),delimiter='\t'))
    rows.sort(key=lambda row:hashlib.sha256(('reviewer-mixture-v1:'+row['ParticipantID']).encode()).hexdigest())
    assert len(rows)==58
    reviewers=[]
    source_files=['README.md','LICENSE','LICENSE-DATA.md','data/evaluations.csv',
        'scripts/scoring.py','scripts/helpers.py','scripts/prepare_dataset.py',
        'evaluation_script.py','notebooks/Experiments.ipynb']
    predictions={}
    for name in MODELS:
        for rep in range(1,11):
            filename=f'predictions/{name}_d_20_{rep}_ta.json'
            source_files.append(filename)
            predictions[name,rep]=json.loads((UPSTREAM/filename).read_text(),parse_float=str)
    for index,row in enumerate(rows):
        papers=[]
        for i in range(1,11):
            pid=row[f'Paper{i}']
            if not pid:continue
            units=Fraction(row[f'Expertise{i}'])*4
            assert units.denominator==1 and 4<=units<=20
            papers.append({'source_paper_id':pid,'expertise_quarters':int(units)})
        assert len({p['source_paper_id'] for p in papers})==len(papers)
        profiles=[]
        for rep in range(1,11):
            scores={name:[str(predictions[name,rep][row['ParticipantID']][p['source_paper_id']]) for p in papers] for name in MODELS}
            for vector in scores.values():
                for score in vector:Fraction(score)
            profiles.append({'replicate':rep,'scores':scores})
        reviewers.append({'reviewer':f'R{index+1:02d}','source_participant_id':row['ParticipantID'],
            'fold':index%5,'papers':papers,'profiles':profiles})
    assert sum(len(r['papers']) for r in reviewers)==477
    payload={'models':MODELS,'reviewers':reviewers,'scope':'Released annotations and numerical predictions only; no paper text or new neural inference.'}
    (ROOT/'inputs').mkdir(exist_ok=True)
    (ROOT/'inputs/reviewer-scores.json').write_text(json.dumps(payload,indent=2)+'\n')
    manifest={'source_pin':'00296730e3ebe058c7b4cc567cd52208ca80735c',
        'source_url':'https://github.com/niharshah/goldstandard-reviewer-paper-match',
        'paper_url':'https://arxiv.org/abs/2303.16750v2',
        'paper_sha256':hashlib.sha256((ROOT/'sources/paper.pdf').read_bytes()).hexdigest(),
        'source_files':{p:hashlib.sha256((UPSTREAM/p).read_bytes()).hexdigest() for p in source_files},
        'projection_sha256':hashlib.sha256((ROOT/'inputs/reviewer-scores.json').read_bytes()).hexdigest(),
        'scoring_started':False}
    (ROOT/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared58 reviewers,477 annotations,10 profile versions,4 model score families; no losses evaluated')


if __name__=='__main__':prepare()
