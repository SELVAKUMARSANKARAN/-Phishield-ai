"""Small supervised NLP model trained from explicitly labeled synthetic text.
No external model, LLM, or real patient data. The demo is not a clinical-grade NER.
"""
from functools import lru_cache
import re
import random
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from .synthetic import FIRST, LAST

WORD=re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+|[^\w\s]", re.UNICODE)
PATTERNS=(
 'Patient {name} reports fatigue.', 'Member {name} called about a claim.',
 'Spoke with {name} about authorization.', 'Clinical review for {name}: asthma.',
 'Reviewed documentation for {name}. Eligibility verified.',
 'Care coordinator contacted {name}. Appointment scheduled.',
 'The beneficiary {name} requested assistance.', 'Name: {name}; case reviewed.',
 'Contact {name} for follow-up.', 'Follow-up visit with {name} is pending.',
 '{name} is the patient on this record.', 'Dr. {name} reviewed the file.',
 'The claimant was {name}. Review in progress.', 'Received a call from {name} today.',
 'The insured is {name}; coverage confirmed.', 'The primary subscriber is {name} and coverage is active.',
 '{name} requested an explanation of benefits.', '{name} called for assistance regarding a prior claim.',
 'The clinician spoke to {name} about the appointment.', 'We made contact with {name} during outreach.',
 'The nurse left a message for {name}.', 'The patient identified as {name} was referred.',
 'A note from {name} was received.', 'The record lists {name} as the enrollee.',
 'Patient name is {name}. Symptoms reviewed.', 'Subscriber {name} verified coverage.',
)
NEGATIVE=(
 'Patient reports fatigue and headache.', 'Member called about a claim.',
 'Spoke with customer service about authorization.', 'Clinical review for asthma: no concerns.',
 'Reviewed documentation for eligibility verification.', 'Care coordinator contacted the clinic.',
 'Contact the office for follow-up.', 'Follow-up visit with provider is pending.',
 'Type 2 Diabetes and Chronic Kidney Disease were noted.', 'The claimant was unavailable.',
 'The total charge is 123 dollars.', 'Date of Service: 2026-10-25.',
 'Name: unknown; case reviewed.', 'Subscriber verified coverage.',
 'The insured is currently unavailable.', 'Clinical Review requested additional documentation.',
 'Member Services called for assistance.', 'The nurse left a message for the clinic.',
 'The record lists an active enrollee.', 'The patient is stable and reports no symptoms.',
 'An authorization is pending. Claim Paid.', 'Example Clinic submitted the claim.',
 'Sample City is outside the service region.', 'Patient requested Medical Review.',
)

def _features(tokens,i,words=None):
    w=tokens[i].group(); words=words if words is not None else [m.group() for m in tokens]
    def at(j): return words[j].lower() if 0<=j<len(words) else '<boundary>'
    def cap(j): return 0<=j<len(words) and words[j][:1].isupper()
    return {'word':w.lower(),'shape':'title' if w.istitle() else 'upper' if w.isupper() else 'lower' if w.islower() else 'other',
            'alpha':w.isalpha(), 'prefix2':w[:2].lower(),'suffix2':w[-2:].lower(), 'prev':at(i-1),'prev2':at(i-2),
            'next':at(i+1),'next2':at(i+2),'prev_cap':cap(i-1),'next_cap':cap(i+1),
            'prev_pair':at(i-2)+' '+at(i-1),'next_pair':at(i+1)+' '+at(i+2)}

def _examples():
    rng=random.Random(73); out=[]
    for template in PATTERNS:
        for _ in range(35):
            name=f'{rng.choice(FIRST)} {rng.choice(LAST)}'
            left,right=template.split('{name}')
            out.append((left+name+right,(len(left),len(left)+len(name))))
    for sentence in NEGATIVE:
        for _ in range(25): out.append((sentence,None))
    return out

@lru_cache(maxsize=1)
def model():
    features=[]; labels=[]
    for sentence, span in _examples():
        tokens=list(WORD.finditer(sentence))
        for i, m in enumerate(tokens):
            features.append(_features(tokens,i)); labels.append(int(span is not None and span[0]<=m.start() and m.end()<=span[1]))
    pipeline=make_pipeline(DictVectorizer(),LogisticRegression(max_iter=350,random_state=73,C=2.0))
    pipeline.fit(features,labels)
    return pipeline

def people(text, threshold=.72):
    tokens=list(WORD.finditer(text))
    if not tokens:return []
    words=[m.group() for m in tokens]
    scores=model().predict_proba([_features(tokens,i,words) for i in range(len(tokens))])[:,1]
    spans=[]; current=None
    for m,score in zip(tokens,scores):
        # Limit model to name-like tokens; synthetic-training model, not comprehensive NER.
        if score>=threshold and m.group()[0].isupper() and m.group().isalpha():
            if current and text[current[1]:m.start()].isspace():
                current=(current[0],m.end(),min(current[2],float(score)))
            else:
                if current:spans.append(current)
                current=(m.start(),m.end(),float(score))
        else:
            if current:spans.append(current)
            current=None
    if current:spans.append(current)
    # A partial name detection may leak the surname. Expand a single name-like token
    # to an adjacent title-case word, except common roles/labels; still heuristic.
    excluded={'patient','member','subscriber','beneficiary','contact','claim','clinical','review','care','coordinator','provider','doctor','dr','name','the','medical','record','sample','city','example','clinic','type','date','service','eligibility','follow','appointment','authorization','insurance','plan','paid','pending'}
    result=[]
    for start,end,score in spans:
        if ' ' not in text[start:end]:
            idx=next((i for i,m in enumerate(tokens) if m.start()==start),-1)
            for j in (idx+1,idx-1):
                if not 0<=j<len(tokens):continue
                m=tokens[j];w=m.group()
                gap=text[end:m.start()] if j>idx else text[m.end():start]
                if w.istitle() and w.isalpha() and w.lower() not in excluded and gap.isspace():
                    start=min(start,m.start());end=max(end,m.end());break
        result.append((start,end,score))
    return result
