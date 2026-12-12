import gzip
import hashlib
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).parent


def digest(data):return hashlib.sha256(data).hexdigest()


def project():
    inputs=json.loads((ROOT/'inputs/reviewer-scores.json').read_text())
    raw=json.loads((ROOT/'results/raw-outcomes.json').read_text())
    summary=json.loads((ROOT/'results/summary.json').read_text())
    validation=json.loads((ROOT/'results/independent-check.json').read_text())
    assert validation['pass'] and raw['state']=='complete'
    website=ROOT/'website';(website/'reviewers').mkdir(parents=True,exist_ok=True)
    rows=[]
    for position,reviewer in enumerate(inputs['reviewers']):
        cases=[case for case in raw['cases'] if case['reviewer_position']==position]
        assert len(cases)==10
        payload={'reviewer':reviewer,'cases':cases,
            'case_canonical_sha256':[digest(json.dumps(case,sort_keys=True,separators=(',',':')).encode()) for case in cases]}
        text=json.dumps(payload,separators=(',',':')).encode()
        packed=gzip.compress(text,mtime=0)
        name=f'reviewers/{reviewer["reviewer"]}.json.gz';(website/name).write_bytes(packed)
        den=raw['reviewer_denominator_units'][position]
        rows.append({'id':reviewer['reviewer'],'fold':reviewer['fold'],'papers':len(reviewer['papers']),
            'file':name,'bytes':len(packed),'sha256':digest(packed),'uncompressed_sha256':digest(text),
            'mixture_loss':raw['reviewer_loss_units']['mixture'][position]/den if den else None,
            'single_loss':raw['reviewer_loss_units']['selected_single'][position]/den if den else None})
    index={'summary':summary,'reviewers':rows,'validation':validation,'fits':raw['fits'],
        'freeze_commit':subprocess.check_output(['git','rev-list','--max-parents=0','HEAD'],cwd=ROOT,text=True).strip(),
        'source_manifest':json.loads((ROOT/'SOURCE_MANIFEST.json').read_text()),
        'raw_outcomes_sha256':digest((ROOT/'results/raw-outcomes.json').read_bytes()),
        'source_url':'https://github.com/niharshah/goldstandard-reviewer-paper-match',
        'annotation_license':'CC BY4.0, original authors; numerical projection and aliases added here',
        'manual_qa_gaps':['Spoken screen-reader','Exhaustive contrast','OS reduced-motion','Lighthouse']}
    (website/'index.json').write_text(json.dumps(index,separators=(',',':'))+'\n')
    print('Projected58 source-bound reviewer packets;',sum(r['bytes'] for r in rows),'compressed bytes')


if __name__=='__main__':project()
