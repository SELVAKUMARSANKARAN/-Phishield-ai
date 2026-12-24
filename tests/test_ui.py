import unittest
from streamlit.testing.v1 import AppTest

class InterfaceTests(unittest.TestCase):
    def test_default_dashboard(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run()
        self.assertFalse(app.exception);self.assertEqual(app.metric[0].value,'100');self.assertEqual(len(app.tabs),5)
    def test_redaction_and_scenario(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run()
        app.sidebar.selectbox[0].set_value('Claims');app.sidebar.select_slider[0].set_value(10)
        app.sidebar.radio[1].set_value('Redaction');app.sidebar.button[0].click().run()
        self.assertFalse(app.exception);self.assertEqual(app.metric[0].value,'10');self.assertEqual(app.session_state['report']['protected'][0]['member_name'],'[PERSON]')
    def test_paste_confirmation_and_ai(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run()
        app.sidebar.radio[0].set_value('Paste sample text').run();self.assertTrue(app.sidebar.button[0].disabled)
        app.sidebar.checkbox[0].check().run();app.sidebar.button[0].click().run()
        self.assertFalse(app.exception);self.assertEqual(app.metric[0].value,'1');self.assertNotIn('Elena Rivera',str(app.session_state['report']['protected']))
    def test_clear(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run();app.sidebar.button[1].click().run()
        self.assertFalse(app.exception);self.assertEqual(len(app.metric),0)
    def test_upload_csv_and_redact(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run()
        app.sidebar.radio[0].set_value('Upload CSV / JSON').run()
        app.sidebar.file_uploader[0].set_value(('sample.csv',b'member_name,member_id\nElena Rivera,MEM123456\n','text/csv'))
        app.sidebar.checkbox[0].check();app.sidebar.radio[1].set_value('Redaction').run()
        app.sidebar.button[0].click().run()
        self.assertFalse(app.exception);self.assertEqual(app.metric[0].value,'1');self.assertEqual(app.session_state['report']['protected'][0]['member_name'],'[PERSON]')
    def test_upload_json_and_pseudonyms(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run()
        app.sidebar.radio[0].set_value('Upload CSV / JSON').run()
        app.sidebar.file_uploader[0].set_value(('sample.json',b'[{"member_id":"MEM123456"},{"member_id":"MEM123456"}]','application/json'))
        app.sidebar.checkbox[0].check();app.sidebar.radio[1].set_value('Keyed pseudonymization').run()
        app.sidebar.button[0].click().run()
        self.assertFalse(app.exception);self.assertEqual(app.metric[0].value,'2');r=app.session_state['report']['protected'];self.assertEqual(r[0],r[1]);self.assertNotEqual(r[0]['member_id'],'MEM123456')
    def test_upload_invalid_json(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run()
        app.sidebar.radio[0].set_value('Upload CSV / JSON').run()
        app.sidebar.file_uploader[0].set_value(('sample.json',b'{"member":{"id":1}}','application/json'))
        app.sidebar.checkbox[0].check().run();app.sidebar.button[0].click().run()
        self.assertFalse(app.exception);self.assertTrue(any('Nested data' in e.value for e in app.error))
    def test_original_synthetic_comparison(self):
        app=AppTest.from_file('../app.py',default_timeout=30).run();app.checkbox[0].check().run()
        self.assertFalse(app.exception);self.assertTrue(any(x.label=='Record' for x in app.number_input))
