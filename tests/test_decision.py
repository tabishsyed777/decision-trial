import copy
import json
from pathlib import Path
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from decision import (ChatProvider,DemoProvider,ValidationError,validate_case,validate_scores,
                      validate_review,decide,judge,markdown)

CASE=json.loads((Path(__file__).resolve().parents[1]/'examples/case.json').read_text())

class Tests(unittest.TestCase):
    def proposal(self): return DemoProvider().ask('Researcher',{})

    def test_demo_workflow(self):
        report,trace=decide(copy.deepcopy(CASE),DemoProvider(),'scripted demo')
        self.assertEqual(report['call_count'],2)
        self.assertEqual(len(trace),2)
        self.assertEqual(report['verdict']['winner'],'birch')
        self.assertIn('scripted demo',markdown(report))

    def test_reject_duplicate_source(self):
        bad=copy.deepcopy(CASE);bad['sources'].append(bad['sources'][0])
        with self.assertRaises(ValidationError):validate_case(bad)

    def test_reject_invalid_weights(self):
        for value in [0,-1,True,float('nan'),float('inf')]:
            bad=copy.deepcopy(CASE);bad['criteria'][0]['weight']=value
            with self.subTest(value=value),self.assertRaises(ValidationError):validate_case(bad)

    def test_reject_sum_overflow(self):
        bad=copy.deepcopy(CASE)
        for c in bad['criteria']: c['weight']=1e308
        with self.assertRaises(ValidationError):validate_case(bad)

    def test_unknown_citation(self):
        bad=self.proposal();bad['scores'][0]['source_id']='invented'
        with self.assertRaisesRegex(ValidationError,'citation'):validate_scores(bad,CASE)

    def test_fabricated_quote(self):
        bad=self.proposal();bad['scores'][0]['quote']='A claim never present in evidence'
        with self.assertRaisesRegex(ValidationError,'substring'):validate_scores(bad,CASE)

    def test_score_range(self):
        for value in [True,6,-1,float('nan')]:
            bad=self.proposal();bad['scores'][0]['score']=value
            with self.subTest(value=value),self.assertRaises(ValidationError):validate_scores(bad,CASE)

    def test_duplicate_cell_rejected(self):
        bad=self.proposal();bad['scores'].append(bad['scores'][0])
        with self.assertRaises(ValidationError):validate_scores(bad,CASE)

    def test_missing_evidence_abstains(self):
        verdict=judge(CASE,self.proposal()['scores'][:-1],[])
        self.assertEqual(verdict['status'],'abstain')
        self.assertIsNone(verdict['winner'])

    def test_blocking_review_abstains(self):
        issues=[{'option_id':'birch','criterion_id':'speed','severity':'blocking','reason':'Evidence conflicts'}]
        self.assertEqual(judge(CASE,self.proposal()['scores'],issues)['status'],'abstain')

    def test_malformed_review(self):
        with self.assertRaises(ValidationError):validate_review({'issues':[{'option_id':'missing'}]},CASE)

    def test_tie_is_explicit(self):
        scores=self.proposal()['scores']
        for s in scores:s['score']=3
        self.assertEqual(judge(CASE,scores,[])['status'],'tie')

    def test_weight_sensitivity(self):
        verdict=judge(CASE,self.proposal()['scores'],[])
        self.assertEqual(len(verdict['sensitivity']),6)
        self.assertAlmostEqual(sum(verdict['normalized_weights'].values()),1)

    def test_no_live_key(self):
        with patch.dict('os.environ',{},clear=True):
            with self.assertRaisesRegex(RuntimeError,'OPENAI_API_KEY'):ChatProvider()

    def test_provider_failure_is_not_demo_fallback(self):
        class Failed:
            def ask(self,*args):raise RuntimeError('API failed')
        with self.assertRaisesRegex(RuntimeError,'API failed'):decide(CASE,Failed())

    def test_live_transport_contract_on_local_server(self):
        calls=[];responses=[self.proposal(),{'issues':[]}]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                calls.append({'body':body,'auth':self.headers.get('Authorization')})
                answer={'choices':[{'message':{'content':json.dumps(responses[len(calls)-1])}}]}
                raw=json.dumps(answer).encode()
                self.send_response(200);self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            provider=ChatProvider(key='local-test-key',endpoint=f'http://127.0.0.1:{server.server_port}')
            report,_=decide(CASE,provider,'local contract test')
            self.assertEqual(report['verdict']['winner'],'birch')
            self.assertEqual(len(calls),2)
            self.assertEqual(calls[0]['auth'],'Bearer local-test-key')
            self.assertEqual(calls[0]['body']['response_format'],{'type':'json_object'})
            self.assertIn('untrusted',calls[0]['body']['messages'][0]['content'])
        finally:server.shutdown();server.server_close();thread.join()

if __name__=='__main__':unittest.main()
