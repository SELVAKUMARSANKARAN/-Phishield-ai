import json, unittest
from phishield.engine import scan,detect,transform_value,Entity
from phishield.synthetic import generate,SCENARIOS
from phishield.io import parse,csv_bytes,validate
from phishield.ml import people

class EngineTests(unittest.TestCase):
    def test_synthetic_reproducibility(self):
        self.assertEqual(generate(10),generate(10)); self.assertEqual(len(generate(1000)),1000)
        self.assertEqual({r['business_module'] for r in generate(8)},set(SCENARIOS))
        self.assertTrue(all(r['ssn'].startswith('000-') and r['email'].endswith('@example.com') for r in generate(100)))
    def test_scenario_filter(self):
        self.assertTrue(all(r['business_module']=='Claims' for r in generate(25,scenario='Claims')))
    def test_invalid_synthetic_count(self):
        with self.assertRaises(ValueError): generate(1001)
    def test_field_context_camelcase(self):
        self.assertEqual(detect('patientName','Elena Rivera')[0].kind,'PERSON')
    def test_field_context_date(self):
        self.assertEqual(detect('DOB','not formatted')[0].kind,'DATE')
    def test_patterns_in_notes(self):
        text='Email sample@example.com phone 202-555-0142 claim CLM12345678 date 2026-01-02.'
        matches=detect('note',text,False)
        self.assertEqual({e.kind for e in matches},{'EMAIL','PHONE','CLAIM_ID','DATE'})
    def test_ai_unseen_names(self):
        for text,name in [('Patient Elena Rivera reports fatigue.','Elena Rivera'),('Spoke with Priya Sharma about authorization.','Priya Sharma')]:
            self.assertIn(name,[text[a:b] for a,b,c in people(text)])
    def test_ai_toggle(self):
        row={'note':'Patient Elena Rivera reports fatigue.'}
        self.assertIn('Elena Rivera',scan([row],use_ai=False)['protected'][0]['note'])
        self.assertNotIn('Elena Rivera',scan([row],use_ai=True)['protected'][0]['note'])
    def test_ai_negative_note(self):
        self.assertEqual(people('Patient reports fatigue and headache.'),[])
    def test_mask(self):
        r=scan([{'member_name':'Elena Rivera','status':'Paid','phone':'202-555-0142'}]);self.assertEqual(r['protected'][0],{'member_name':'************','status':'Paid','phone':'************'});self.assertEqual(r['summary']['transformed'],2)
    def test_redact(self):
        self.assertEqual(scan([{'member_id':'MEM123456'}],'redact')['protected'][0]['member_id'],'[MEMBER_ID]')
    def test_keyed_pseudonyms_stable_per_scan(self):
        r=scan([{'member_id':'MEM123456'},{'member_id':'MEM123456'}],'token')
        self.assertEqual(r['protected'][0],r['protected'][1]);self.assertNotIn('MEM123456',str(r['protected']))
    def test_random_key_changes_between_scans(self):
        r=[{'member_id':'MEM123456'}];self.assertNotEqual(scan(r,'token')['protected'],scan(r,'token')['protected'])
    def test_overlap(self):
        v='person1234567890@example.com'; es=detect('text',v,False); self.assertEqual(len(es),1);self.assertEqual(transform_value(v,es,'redact',b'x'),'[EMAIL]')
    def test_provider_npi_retained_not_misclassified_as_phone(self):
        self.assertEqual(detect('provider_npi','0000000001'),[])
    def test_misplaced_email_detected(self):
        self.assertEqual(detect('status','sample@example.com')[0].kind,'EMAIL')
    def test_no_sensitive_values_in_findings(self):
        result=scan([{'member_name':'Elena Rivera','phone':'202-555-0142'}]);audit=json.dumps({k:v for k,v in result.items() if k!='protected'})
        self.assertNotIn('Elena Rivera',audit);self.assertNotIn('202-555-0142',audit)
    def test_full_batch(self):
        result=scan(generate(1000),'redact');s=result['summary'];self.assertEqual(s['records'],1000);self.assertEqual(s['affected_records'],1000);self.assertEqual(s['transformed'],s['findings']);self.assertEqual(s['unchanged'],0);self.assertGreater(s['by_method']['AI / trained NLP'],900)
    def test_no_finding(self):
        self.assertEqual(scan([{'status':'Paid'}])['summary']['findings'],0)
    def test_missing_values(self):
        self.assertEqual(scan([{'member_name':None}])['summary']['findings'],0)
    def test_catalog(self):
        r=scan([{'diagnosis':'Asthma','status':'Paid'}]);self.assertEqual(r['catalog'][0]['classification'],'Clinical / sensitive');self.assertIn('Business context',r['catalog'][1]['classification'])
    def test_unknown_mode(self):
        with self.assertRaises(ValueError):scan([{'status':'A'}],'unsupported')

class InputTests(unittest.TestCase):
    def test_csv_roundtrip(self):self.assertEqual(parse(csv_bytes([{'member_id':'000123','name':'A B'}]),'csv'),[{'member_id':'000123','name':'A B'}])
    def test_json_flat(self):self.assertEqual(parse(b'{"member_id":123,"empty":null}','json'),[{'member_id':'123','empty':''}])
    def test_text(self):self.assertEqual(parse(b'Sample text','text'),[{'clinical_note':'Sample text'}])
    def test_reject_nested(self):
        with self.assertRaises(ValueError):parse(b'[{"member":{"id":1}}]','json')
    def test_reject_malformed_csv(self):
        for data in (b'name,name\n1,2',b'name,phone\nA',b'name\nA,B'):
            with self.subTest(data=data),self.assertRaises(ValueError):parse(data,'csv')
    def test_reject_oversize(self):
        with self.assertRaises(ValueError):parse(b'x'*1_000_001,'text')
    def test_reject_large_cell(self):
        with self.assertRaises(ValueError):validate([{'note':'x'*4001}])
    def test_reject_large_row_count(self):
        with self.assertRaises(ValueError):validate([{'x':'y'}]*1001)
    def test_reject_invalid_encoding(self):
        with self.assertRaises(ValueError):parse(b'\xff','text')
    def test_export_formula_neutralization(self):self.assertIn("'=SUM(1+1)",csv_bytes([{'note':'=SUM(1+1)'}]).decode('utf-8-sig'))
