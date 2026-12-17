"""Exercise the JSON contract without a macOS window, live API or real key."""
from pathlib import Path
import runpy,threading,tempfile,json,queue,time,sys,os
from unittest.mock import patch
base=Path(__file__).resolve().parent
m=runpy.run_path(str(base.parent/'Install/Studio5/engine.py'))
g=m['gui'].__globals__
q=queue.Queue()
class TestUI:
    def __init__(self):
        self.stdin=self;self.stdout=self;self.records=[]
    def poll(self):return None
    def terminate(self):pass
    def __iter__(self):return self
    def __next__(self):
        v=q.get(timeout=10)
        if v is None:raise StopIteration()
        return json.dumps(v)
    def write(self,v):self.records.append(json.loads(v))
    def flush(self):pass
view=TestUI()
def until(k,v=None):
    end=time.monotonic()+6
    while time.monotonic()<end:
        for msg in list(view.records):
            if k in msg and (v is None or v==msg[k]):return msg[k]
        time.sleep(.02)
    raise AssertionError(view.records)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);g['ROOT']=p
    source=p/'test.mkv'
    runpy.run_path(str(base/'fixture.py'))['fixture'](source)
    job=p/'session-123456';job.mkdir();(job/'media').write_text(str(source));(job/'position').write_text('0')
    seen=[]
    def api(data,key):
        seen.append(1)
        assert key=='synthetic'
        lines=json.loads(data['messages'][1]['content'])['lines']
        return {'choices':[{'message':{'content':json.dumps({k:'译文' for k in lines})}}],'usage':{'prompt_tokens':60,'completion_tokens':6}}
    g['request_batch']=api
    with patch.object(g['subprocess'],'Popen',return_value=view):
        thread=threading.Thread(target=m['gui'],args=(job,),daemon=True);thread.start()
        try:
            assert until('choices')
            q.put(dict(action='terms',terms='A = 阿'))
            until('terms','A = 阿')
            q.put(dict(action='run',mode='source',track=0,language=0,dual=True))
            until('finished',True);until('busy',False)
            assert not seen and (job/'load').exists()
            first=Path((job/'srt').read_text())
            assert first.is_file() and 'Hello world.' in first.read_text()
            view.records.clear()
            q.put(dict(action='run',mode='fast',track=0,language=0,parallel=3,extras=True,dual=True,key='synthetic'))
            until('finished',True);until('busy',False)
            assert seen and (job/'load').exists() and source.with_suffix('.srt').exists() and source.with_suffix('.zh.srt').exists()
            assert 'synthetic' not in json.dumps(view.records)
            assert any(r.get('stats') and r['stats'][0]['input'] for r in view.records)
            q.put(dict(action='inspect'));assert until('entries')
            print('View contract, progress, usage, glossary and native load event OK')
        finally:q.put(None);thread.join(4)
