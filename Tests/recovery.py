"""Fault injection. No API, payment, key access, media file or GPU needed."""
import io, json, runpy, sys
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch
engine=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'Install/Studio5/engine.py'
m=runpy.run_path(str(engine))
g=m['translate'].__globals__
calls=[]; commits=[]
def malformed(data):
    item=json.loads(data['messages'][1]['content'])['lines']
    calls.append(list(item))
    text='{"s00":"甲","s01":"乙","s01":"重复","s03":" "}' if len(calls)==1 else '{"s03":"丁","s02":"丙","s01":"乙"}'
    return {'choices':[{'message':{'content':text}}]}
assert m['translate'](['A','B','C','D'],'',send=malformed,commit=lambda found,attempt:commits.append(found))==list('甲乙丙丁')
assert calls==[['s00','s01','s02','s03'],['s01','s02','s03']] and commits[0]=={0:'甲'}
print('Duplicate IDs, blanks and omissions retry only unresolved lines')
for issue in (TimeoutError(), HTTPError('mock',401,'denied',{},io.BytesIO(b'')), HTTPError('mock',429,'quota',{},io.BytesIO(b'{"error":{"code":"insufficient_quota"}}')),HTTPError('mock',503,'busy',{'Retry-After':'45'},io.BytesIO(b''))):
    calls.clear()
    def send(data):
        calls.append(1)
        raise issue
    try:m['translate'](['test'],'',send=send)
    except (TimeoutError,HTTPError) as got:assert got is issue
    else:raise AssertionError('unexpected success')
    assert len(calls)==1
print('No automatic POST repeat on uncertain timeout, denied key, insufficient quota or long Retry-After')
reader=m['Reader'](Path('dummy'),('','audio',0,'ja','auto'))
class GPU:
    def __init__(self,*args):self.closed=False
    def run(self,*args):raise RuntimeError('test')
    def close(self):self.closed=True
fake=GPU();seen=[];reader.report=seen.append
with patch.dict(g,device_count=lambda:1,SpeechChild=lambda *_:fake):
    reader.decode=lambda start,end:[[start,end,'test']]
    assert reader(0,6)==[[0,6,'test']] and reader.device=='fallback' and fake.closed
print('Simulated GPU failure closed the worker and reached the CPU decoder')
