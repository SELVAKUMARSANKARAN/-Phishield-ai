"""Reproduce demo metrics, not a production PHI validation benchmark."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from phishield.engine import scan
from phishield.synthetic import generate
from phishield.ml import people

CASES=[
 ('In a call, patient Elena Rivera discussed coverage.','Elena Rivera'),
 ('Spoke with Priya Sharma regarding the plan.','Priya Sharma'),
 ('Member Lucas Bennett reported a billing concern.','Lucas Bennett'),
 ('Care coordinator contacted Noor Ali by telephone.','Noor Ali'),
 ('Reviewed documentation for Amara Okafor.','Amara Okafor'),
 ('The beneficiary Ethan Moore needs assistance.','Ethan Moore'),
 ('No contact could be made with Sofia Chen.','Sofia Chen'),
 ('The patient is Mateo Garcia.','Mateo Garcia'),
 ('Kiran Desai submitted a claim.','Kiran Desai'),
 ('Patient reports fatigue and headache.',None),
 ('Authorization is pending with the care team.',None),
 ('Reviewed medical documentation for asthma.',None),
 ('Member hana kim reported a concern.','hana kim'),
 ('The caller was A.J. Ross.','A.J. Ross'),
]

def evaluate():
    tp=fp=fn=0; cases=[]
    for text,name in CASES:
        expected={name} if name else set(); actual={text[a:b] for a,b,c in people(text)}
        tp+=len(expected&actual);fp+=len(actual-expected);fn+=len(expected-actual)
        cases.append({'synthetic_note':text,'expected':sorted(expected),'predicted':sorted(actual),'exact_match':expected==actual})
    precision=tp/(tp+fp) if tp+fp else 0;recall=tp/(tp+fn) if tp+fn else 0
    return {'warning':'Small developer-curated fictional stress check. Some contexts informed development; not an independent benchmark or estimate of production performance.','name_detection':{'notes':len(CASES),'positive_names':tp+fn,'tp_exact_spans':tp,'fp_exact_spans':fp,'fn_exact_spans':fn,'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0,'cases':cases},'synthetic_batch':scan(generate(1000),'redact')['summary']}
if __name__=='__main__':
    print(json.dumps(evaluate(),indent=2))
