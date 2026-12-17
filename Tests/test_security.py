"""Synthetic inputs only. No requests, account keys or external dependencies."""
from concurrent.futures import ThreadPoolExecutor
import json, os, runpy, tempfile, unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request

base=Path(__file__).resolve().parents[1]
m=runpy.run_path(str(base/'Install/Studio5/engine.py'))
ledger=m['ledger']
scan=runpy.run_path(str(base/'scan.py'))['inspect_blob']

class Safety(unittest.TestCase):
    def setUp(self):
        scratch=tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root=Path(scratch.name)
        self.db=ledger.Ledger(self.root)
        self.src=self.root/'Private_Test_Name.mkv'
        self.src.touch()
        self.film=self.db.film(self.src)
    def budget(self,cents=25):
        return ledger.Budget(self.db,self.film,m['MODEL'],cents,lambda:None)
    def test_budget(self):
        with self.assertRaises(ledger.LimitReached):
            m['translate'](['text'],'',send=lambda _:self.fail('unexpected call'),usage=self.budget(0))
        for bad in (True,-1,100.0,10000000):
            with self.assertRaises(ledger.LimitReached):self.db.reserve(self.film,bad,1)
    def test_concurrent_persistent(self):
        def submit(_):
            try:return self.db.reserve(self.film,25,1_500_000)
            except ledger.LimitReached:return None
        with ThreadPoolExecutor(4) as ex:results=list(ex.map(submit,range(4)))
        self.assertEqual(sum(bool(x) for x in results),1)
        second=ledger.Ledger(self.root)
        with self.assertRaises(ledger.LimitReached):second.reserve(self.film,25,1_000_001)
        self.assertEqual(second.stats()[0]['reserved'],.15)
    def test_response(self):
        def reply(data):
            self.assertFalse(data['store'])
            self.assertEqual(data['max_completion_tokens'],2048)
            self.assertGreater(self.db.stats()[0]['reserved'],0)
            return {'choices':[{'message':{'content':json.dumps({'s00':'OK'})}}],
                    'usage':{'prompt_tokens':100,'completion_tokens':40,'prompt_tokens_details':{'cached_tokens':10}}}
        self.assertEqual(m['translate'](['hello'],'',send=reply,usage=self.budget()),['OK'])
        item=self.db.stats()[0]
        self.assertEqual(item['reserved'],0)
        self.assertEqual(item['usd'],.000101)
    def test_timeout(self):
        def timeout(_):raise TimeoutError()
        with self.assertRaises(TimeoutError):
            m['translate'](['hello'],'',send=timeout,usage=self.budget())
        self.assertGreater(ledger.Ledger(self.root).stats()[0]['reserved'],0)
    def test_rate(self):
        for i in range(60):self.db.reserve(self.film,25,1)
        with self.assertRaises(ledger.LimitReached):self.db.reserve('another',25,1)
    def test_limits(self):
        for lines in (['x']*25,['x'*50000]):
            with self.assertRaises(ledger.LimitReached):
                m['translate'](lines,'',send=lambda _:self.fail('unexpected call'),usage=self.budget())
        with self.assertRaises(ValueError):m['safe_key']('abc\r\ndef')
        with self.assertRaises(HTTPError):
            m['NoRedirect']().redirect_request(Request('https://example.invalid'),None,307,'',{},'https://else.invalid')
    def test_privacy(self):
        self.assertNotIn(self.src.name.encode(),self.db.file.read_bytes())
        self.assertEqual(self.db.file.stat().st_mode&0o777,0o600)
        self.assertEqual(self.db.dir.stat().st_mode&0o777,0o700)
        target=self.root/'cell.json'
        m['write'](target,'[]')
        self.assertEqual(target.stat().st_mode&0o777,0o600)
        link=self.root/'alias'
        link.symlink_to(self.db.dir)
        with self.assertRaises(OSError):ledger.private_dir(link)
        guard=self.root/'hardlink'
        os.link(target,guard)
        with self.assertRaises(OSError):ledger.private_file(guard)
        self.assertEqual(target.read_text(),'[]')
    def test_secret_scan(self):
        for raw in (b'sk-'+b'A'*32,b'Bearer '+b'Z'*20,b'test'+b'@' + b'example.invalid',b'\0'):
            with self.assertRaises(ValueError):scan('check.py',raw)
        with self.assertRaises(ValueError):scan('test.sqlite',b'')
        scan('main.py',b'print(1)')

if __name__=='__main__':unittest.main()
