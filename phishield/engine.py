from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib, hmac, secrets, re
from .io import validate
from .ml import people

@dataclass(frozen=True)
class Entity:
    start:int; end:int; kind:str; method:str; score:float|None=None

ALIASES={
 'PERSON':('member_name','patient_name','subscriber_name','beneficiary_name','person_name','full_name','name','first_name','last_name'),
 'MEMBER_ID':('member_id','subscriber_id','beneficiary_id','health_plan_id','insurance_id','policy_id','patient_id','enrollee_id'),
 'DATE':('dob','date_of_birth','birth_date','service_date','admission_date','discharge_date','date_of_service','appointment_date'),
 'SSN':('ssn','social_security_number'), 'PHONE':('phone','phone_number','mobile','fax','contact_number'),
 'EMAIL':('email','email_address','contact_email'), 'ADDRESS':('address','street_address','home_address','mailing_address','zip_code','postal_code','city'),
 'CLAIM_ID':('claim_id','claim_number'), 'AUTH_ID':('authorization_id','auth_id','authorization_number'),
 'MRN':('medical_record_number','mrn','medical_record_id'), 'ACCOUNT':('account_number','billing_account','bank_account','credit_card','financial_account'),
 'CLINICAL':('diagnosis','diagnosis_code','icd10','icd_10','condition','medication','prescription','medical_history','procedure','procedure_code','cpt','treatment'),
 'FINANCIAL':('claim_amount','allowed_amount','paid_amount','balance','billing_amount','payment_amount','charge_amount'),
 'IP_ADDRESS':('ip_address','ip'), 'DEVICE_ID':('device_id','serial_number','vehicle_id','license_plate'),
}
FIELD_LOOKUP={a:k for k,aliases in ALIASES.items() for a in aliases}
CONTEXT_FIELDS={'business_module','source_system','consuming_system','provider_npi','npi','provider_name','provider_id','claim_status','status','line_of_business','lob','product','plan_type'}
NOTE_FIELDS={'clinical_note','clinical_notes','note','notes','description','conversation','free_text','text','narrative','comments'}
PATTERNS=[
 ('EMAIL',r'(?<![\w.+-])[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}(?![\w])'),
 ('SSN',r'(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)'),
 ('PHONE',r'(?<!\d)(?:\+1[ .\-]?)?(?:\(\d{3}\)|\d{3})[ .\-]?\d{3}[ .\-]?\d{4}(?!\d)'),
 ('DATE',r'(?<!\d)(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})(?!\d)'),
 ('DATE',r'\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b'),
 ('MEMBER_ID',r'\b(?:MEM|MBR|SUB|PAT)[- ]?\d{5,14}\b'),
 ('CLAIM_ID',r'\bCLM[- ]?\d{5,14}\b'), ('AUTH_ID',r'\b(?:AUT|AUTH)[- ]?\d{5,14}\b'),
 ('MRN',r'\bMRN[- ]?\d{4,14}\b'),
 ('ACCOUNT',r'\b(?:ACCT|ACC)[- ]?\d{5,14}\b'),
 ('IP_ADDRESS',r'\b(?:\d{1,3}\.){3}\d{1,3}\b'),
 ('ADDRESS',r'\b\d{1,6}\s+(?:[A-Za-z0-9]+\s+){1,5}(?:Street|St|Road|Rd|Avenue|Ave|Way|Lane|Ln|Drive|Dr|Boulevard|Blvd)\b(?:,\s*[A-Za-z ]+){0,2}(?:\s+\d{5}(?:-\d{4})?)?'),
 ('CLINICAL',r'\b(?:Type\s+[12]\s+diabetes|asthma|hypertension|migraine|chronic kidney disease|fatigue|headache)\b'),
]
REGEX=[(k,re.compile(p,re.I)) for k,p in PATTERNS]

def normalized(field):return re.sub(r'[^a-z0-9]+','_',re.sub(r'([a-z0-9])([A-Z])',r'\1_\2',field).lower()).strip('_')

def category(kind):
    return 'Clinical / sensitive' if kind=='CLINICAL' else 'Financial / sensitive' if kind=='FINANCIAL' else 'Identifier / potential PHI or PII'

def detect(field,value,use_ai=True):
    if not value.strip():return []
    field=normalized(field)
    if field in FIELD_LOOKUP:
        kind=FIELD_LOOKUP[field]
        return [Entity(0,len(value),kind,'Field context / rule')]
    candidates=[]
    for kind,pattern in REGEX:
        # NPI is a business identifier; a ten-digit NPI is not a telephone number.
        if field in {'provider_npi','npi'} and kind=='PHONE':continue
        candidates.extend(Entity(m.start(),m.end(),kind,'Pattern / rule') for m in pattern.finditer(value))
    if use_ai and len(value)>2 and field not in CONTEXT_FIELDS:
        candidates.extend(Entity(s,e,'PERSON','AI / trained NLP',round(score,3)) for s,e,score in people(value))
    if not candidates:return []
    # Build union of overlapping spans so no covered character is exposed on collisions.
    result=[]
    for ent in sorted(candidates,key=lambda a:(a.start,-a.end)):
        if result and ent.start<result[-1].end:
            prior=result[-1]
            primary=prior if prior.method!='AI / trained NLP' else ent
            result[-1]=Entity(prior.start,max(prior.end,ent.end),primary.kind,primary.method,primary.score)
        else:result.append(ent)
    return result

def transform_value(value,entities,mode,key):
    parts=[];cursor=0
    for e in entities:
        original=value[e.start:e.end]
        if mode=='mask':replacement='*'*len(original)
        elif mode=='redact':replacement=f'[{e.kind}]'
        else:
            digest=hmac.new(key,(e.kind+'\0'+original.casefold().strip()).encode(),hashlib.sha256).hexdigest()[:20]
            replacement=f'{e.kind}_{digest}'
        parts.extend((value[cursor:e.start],replacement));cursor=e.end
    return ''.join(parts)+value[cursor:]

def scan(rows,mode='mask',use_ai=True,key=None):
    if mode not in {'mask','redact','token'}:raise ValueError('Invalid transformation mode.')
    rows=validate(rows); key=key or secrets.token_bytes(32)
    findings=[]; protected=[]; columns=defaultdict(Counter); counts=Counter();methods=Counter(); affected=set(); cells=set(); changed=0; remaining=0
    for index,row in enumerate(rows,1):
        output={}
        for field,value in row.items():
            entities=detect(field,value,use_ai)
            output[field]=transform_value(value,entities,mode,key)
            if entities:
                affected.add(index);cells.add((index,field))
            for e in entities:
                old=value[e.start:e.end]
                # Check span replacement, not a proof of absence of any unrecognized PHI.
                replacement=transform_value(old,[Entity(0,len(old),e.kind,e.method,e.score)],mode,key)
                altered=replacement!=old
                changed+=int(altered);remaining+=int(not altered)
                counts[e.kind]+=1; methods[e.method]+=1;columns[field][e.kind]+=1
                findings.append({'row':index,'field':field,'entity':e.kind,'classification':category(e.kind), 'method':e.method,'model_score':e.score, 'start':e.start,'end':e.end,'action':mode, 'status':'Transformed' if altered else 'Unchanged — review'})
        protected.append(output)
    catalog=[]
    for field in rows[0]:
        key_field=normalized(field)
        configured=FIELD_LOOKUP.get(key_field)
        kinds=columns[field]
        classes=sorted({category(k) for k in kinds}|({category(configured)} if configured else set()))
        if not classes:classes=['Business context (not individually identifying by itself)' if key_field in CONTEXT_FIELDS else 'Not detected — review']
        catalog.append({'data_element':field,'classification':'; '.join(classes),'entities':', '.join(sorted(kinds)) or (configured or '—'),'findings':sum(kinds.values()),'recommended_access':'Restricted / minimum necessary review' if kinds or configured else 'Review in context'})
    return {'protected':protected,'findings':findings,'catalog':catalog,'summary':{'records':len(rows),'fields':len(rows[0]),'findings':len(findings),'affected_records':len(affected),'affected_cells':len(cells),'transformed':changed,'unchanged':remaining,'by_entity':dict(counts),'by_method':dict(methods),'mode':mode,'ai_enabled':use_ai,'timestamp_utc':datetime.now(timezone.utc).isoformat(timespec='seconds')}}
