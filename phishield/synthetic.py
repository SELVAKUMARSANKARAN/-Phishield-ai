from __future__ import annotations
import random
from datetime import date, timedelta

SCENARIOS = {
    'Enrollment': ('FACETS (illustrative)', 'Eligibility / member services'),
    'Claims': ('FACETS (illustrative)', 'Claims analytics / finance'),
    'Provider Management': ('FACETS (illustrative)', 'Provider directory'),
    'Utilization Management': ('UM platform (illustrative)', 'Care management'),
    'Pharmacy': ('PBM (illustrative)', 'Payer claims / analytics'),
    'Clinical Operations': ('EHR (illustrative)', 'Clinical review'),
    'Customer Service': ('CRM (illustrative)', 'Member services'),
    'Revenue Cycle Management': ('RCM (illustrative)', 'Billing / collections'),
}
FIRST = ('Avery','Morgan','Riley','Jordan','Taylor','Casey','Jamie','Cameron','Finley','Devon','Rowan','Quinn','Sage','Reese','Blair','Parker')
LAST = ('Example','Sample','Demo','Testwood','Fiction','Mockwell','Placeholder','Testbrook','Illustration','Sandbox')
CLINICAL = ('Type 2 diabetes','Asthma','Hypertension','Migraine','Follow-up visit','Routine checkup')
NOTE_TEMPLATES = (
    'Patient {name} reports fatigue. Contact {email} for follow-up.',
    'Member {name} requested an update for claim {claim}. Phone {phone}.',
    'Spoke with {name} about authorization {auth}. Return call at {phone}.',
    'Clinical review for {name}: {diagnosis}. Record {mrn}.',
    'Reviewed documentation for {name}. Eligibility was verified.',
    'Care coordinator contacted {name}. Appointment scheduled for {date}.',
)

def generate(n=1000, seed=2026, scenario='All scenarios'):
    if not 1 <= n <= 1000 or scenario not in ('All scenarios', *SCENARIOS):
        raise ValueError('Select 1–1000 records and a known scenario.')
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        module = list(SCENARIOS)[i % len(SCENARIOS)] if scenario == 'All scenarios' else scenario
        first, last = rng.choice(FIRST), rng.choice(LAST)
        name = f'{first} {last}'
        key = i + 1
        dob = date(1950, 1, 1) + timedelta(days=rng.randrange(22000))
        svc = date(2026, 1, 1) + timedelta(days=rng.randrange(330))
        member = f'MEM{key:07d}'
        email = f'{first.lower()}.{last.lower()}.{key}@example.com'
        phone = f'202-555-01{i%100:02d}'
        claim, auth, mrn = f'CLM{key:08d}', f'AUT{key:08d}', f'MRN{key:08d}'
        dx = rng.choice(CLINICAL)
        src, dest = SCENARIOS[module]
        row = dict(business_module=module, source_system=src, consuming_system=dest,
                   member_name=name, member_id=member, date_of_birth=dob.isoformat(),
                   ssn=f'000-{i%100:02d}-{key:04d}', phone=phone, email=email,
                   address=f'{key} Imaginary Way, Sample City, ZZ 00000',
                   claim_id=claim, authorization_id=auth, medical_record_number=mrn,
                   service_date=svc.isoformat(), diagnosis=dx, claim_amount=f'{rng.uniform(25, 5000):.2f}',
                   claim_status=rng.choice(('Paid','Pended','Denied')), provider_npi=f'000{key:07d}',
                   provider_name='Example Clinic', clinical_note=NOTE_TEMPLATES[i%len(NOTE_TEMPLATES)].format(name=name,email=email,claim=claim,phone=phone,auth=auth,mrn=mrn,diagnosis=dx,date=svc.isoformat()))
        rows.append(row)
    return rows
