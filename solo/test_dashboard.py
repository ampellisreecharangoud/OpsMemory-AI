from io import BytesIO
import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from dashboard import Handler, Store, ADDRESS, ORIGIN
from app import FIRST, SECOND, FIX, CAUSE

class BrowserTest(unittest.TestCase):
    def test_dashboard(self):
        with tempfile.TemporaryDirectory() as folder:
            server=SimpleNamespace(store=Store('',Path(folder)))
            def request(path='/', data=None, origin=ORIGIN):
                body=json.dumps(data).encode() if data else b''
                method='POST' if body else 'GET'
                headers=f'{method} {path} HTTP/1.0\r\nHost: {ADDRESS}\r\nOrigin: {origin}\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n'
                out=BytesIO()
                sock=SimpleNamespace(makefile=lambda *a: BytesIO(headers.encode()+body),sendall=out.write)
                Handler(sock,('127.0.0.1',8888),server)
                h,b=out.getvalue().split(b'\r\n\r\n',1)
                return int(h.split()[1]),json.loads(b) if data else b
            self.assertIn(b'ops-live',request()[1])
            self.assertEqual(request('/analyse',{'incident':FIRST},'https://example.org')[0],403)
            code,record=request('/api/analyse',{'incident':FIRST})
            self.assertEqual(code,200)
            fields=dict(ticket=record['id'],cause=CAUSE,fix=FIX,outcome='resolved')
            self.assertEqual(request('/api/outcome',fields)[0],400)
            fields['confirm']=True
            self.assertEqual(request('/api/outcome',fields)[0],200)
            self.assertEqual(request('/api/outcome',fields)[0],400)
            server.store=Store('',Path(folder))
            self.assertIn(CAUSE,request('/analyse',{'incident':SECOND})[1]['records'][-1]['evidence'][0])

class EvidenceTest(unittest.TestCase):
    def test_multiple_facts_one_previous_ticket(self):
        import app
        from unittest.mock import patch
        facts = [{'text':'Synthetic INC-041F32 under load'}, {'text':'INC-041F32 resolved'}]
        with patch('app.cloud',side_effect=[{'results':facts},{'text':'Check the pool.'}]) as api:
            result=app.analyse('test','New timeout',[])
            self.assertEqual(result['advice'].count('INC-041F32'),1)
            self.assertIn('cause unverified',result['advice'])
            self.assertIn('NEW synthetic incident',api.call_args.args[2]['query'])
