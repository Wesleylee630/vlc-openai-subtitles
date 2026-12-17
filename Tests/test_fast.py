"""Offline end-to-end tests for the original cache, speech windows and concurrent scheduler."""
from pathlib import Path
import collections, json, os, runpy, sys, tempfile, threading, time, wave
from unittest.mock import patch
from concurrent.futures import CancelledError
import numpy as np
base=Path(__file__).resolve().parents[1]
engine=base/'Install/Studio5/engine.py' if len(sys.argv)<2 else Path(sys.argv[1])
m=runpy.run_path(str(engine))
g=m['process'].__globals__
def noop(*args):pass
def fail(*args,**kw):raise AssertionError('Unexpected speech, credential or API access')

with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    g['ROOT']=p/'app'
    g['request_batch']=fail
    def run(ch,mode='fast',duration=5400,position=0,key='dummy',check=noop,**kw):
        global job
        job=Path(tempfile.mkdtemp(dir=p));(job/'position').write_text(str(position*1000))
        m['process'](src,job,key,mode,True,noop,check,ch,duration,**kw)
        return Path((job/'srt').read_text())
    src=p/'example.mkv';src.touch()
    srt=src.with_suffix('.ja.srt')
    srt.write_text(''.join(f"{i+1}\n{m['stamp'](i*4500+1000)} --> {m['stamp'](i*4500+3000)}\nテストの文章です。{i+1}\n\n" for i in range(1200)))
    ch=('ja','srt',srt,'ja','auto','')
    guard=threading.Lock()
    calls=[]
    in_flight=0
    peak=0
    def responder(data,key):
        global in_flight,peak
        payload=json.loads(data['messages'][1]['content'])
        lines=payload['lines']
        with guard:
            calls.append(list(lines.values()))
            ident=len(calls)
            in_flight+=1
            peak=max(peak,in_flight)
        time.sleep(.025 if ident%3 else .02)
        with guard:in_flight-=1
        return {'choices':[{'message':{'content':json.dumps({k:'译'+v for k,v in reversed(list(lines.items()))})}}],
                'usage':{'prompt_tokens':32,'completion_tokens':10}}
    with patch.dict(g,request_batch=responder):
        start=time.monotonic()
        result=run(ch)
        elapsed=time.monotonic()-start
    rows=m['Reader'](src,ch)(0,5400)
    expected=m['render']([[a,b,v,'译'+v] for a,b,v in rows],True)[0]
    assert result.read_text()==expected and src.with_suffix('.zh.srt').exists()
    assert len(calls)==51 and peak==3 and len(calls[0])<=4,(len(calls),peak)
    assert collections.Counter(x for block in calls for x in block)==collections.Counter(r[2] for r in rows)
    print('1200 rows, 51 calls, peak concurrency 3, ordered SRT, 20 to 25ms simulated responses, elapsed',round(elapsed,3),flush=True)
    with patch.dict(g,Reader=fail):
        assert run(ch,key=fail)==result
        assert run(ch,'source',key=fail)==srt
    assert not m['marked_sidecar'](srt)
    print('Complete cache replay preserved existing source and used no API')
    src=p/'speech.mkv';src.touch()
    ch=('audio','audio',0,'ja','auto','')
    reads=[]
    class Speech:
        def __init__(self,*a):self.lang='ja'
        def __call__(self,a,b):
            reads.append((a,b))
            return [(i*1000,i*1000+800,'line'+str(i)) for i in range(a,b,3)]
        def close(self):pass
    with patch.dict(g,Reader=Speech):
        original=run(ch,'source',duration=155,key=fail)
    assert original.name=='speech.ja.srt' and original.read_text().count('line')==52
    assert [b-a for a,b in reads]==[30]*5+[5]
    with patch.dict(g,Reader=fail,request_batch=responder):
        out=run(ch,duration=155)
        assert out.name=='speech.srt' and out.read_text().count('译line')==52
        calls.clear()
        run(ch[:5]+('name = preferred',),duration=155)
        assert sum(map(len,calls))==52
        with patch.dict(g,MODEL='sample-model'):
            assert run(ch,'source',duration=155,key=fail)==original
    print('30 second extraction, three variants, reuse across glossary and model OK')
    src=p/'interrupt.mkv';src.touch()
    calls.clear()
    def timeout(data,key):
        if len(calls)>0:raise TimeoutError()
        return responder(data,key)
    with patch.dict(g,Reader=Speech,request_batch=timeout):
        try:run(ch,duration=120,parallel=1)
        except TimeoutError:pass
        else:raise AssertionError()
    assert not src.with_suffix('.srt').exists()
    with patch.dict(g,Reader=Speech,request_batch=responder):
        resumed=run(ch,duration=120,parallel=2)
    assert len(set(v for item in calls for v in item))==sum(map(len,calls))==40
    assert resumed.read_text().count('译line')==40
    print('Timeout recovery did not repeat confirmed lines')
    src=p/'seek.mkv';src.touch()
    calls.clear()
    def seek(data,key):
        if not calls:m['write'](job/'position','300000')
        return responder(data,key)
    with patch.dict(g,Reader=Speech,request_batch=seek):
        out=run(ch,duration=480)
    assert any('line300' in b for b in calls[:5]),calls[:5]
    assert out.read_text().count('译line')==160 and sum(map(len,calls))==160
    print('Seek priority, no duplicate lines, wrap and fill OK')
    src=p/'partial.mkv';src.touch()
    with patch.dict(g,Reader=Speech,translate=lambda lines,*a,**k:[None]*len(lines)):
        output=run(ch,duration=48)
    assert output.name=='preview.srt' and not src.with_suffix('.srt').exists()
    with patch.dict(g,Reader=Speech):
        try:run(ch,'source',duration=48,check=lambda:(_ for _ in ()).throw(CancelledError()))
        except CancelledError:pass
        else:raise AssertionError()
    print('Partial results and cancellation do not publish an incomplete translation')
    wav=p/'noise.wav'
    noise=np.random.default_rng(0).integers(-1000,1000,16000*70,dtype=np.int16)
    with wave.open(str(wav),'wb') as f:
        f.setnchannels(1);f.setframerate(16000);f.setsampwidth(2);f.writeframes(noise.tobytes())
    opened=[]
    def counted(path):
        opened.append(1)
        return m['media'](path)
    with patch.dict(g,media=counted):
        stream=m['AudioWindows'](wav,0)
        try:
            for a,b in ((0,6.6),(5.4,36.6),(35.4,66.6),(65.4,70)):
                data=stream.read(a,b)
                assert np.allclose(data,noise[round(a*16000):round(b*16000)]/32768.0)
            assert len(opened)==1
            assert np.allclose(stream.read(0,1),noise[:16000]/32768.0)
            assert len(opened)==2
        finally:stream.close()
    print('Sample-exact audio with overlap, one open for four windows, reopen after seek')

    src=p/'early.mkv';src.touch()
    class SlowNext(Speech):
        def __call__(self,a,b):
            if a==6:
                deadline=time.monotonic()+3
                while time.monotonic()<deadline:
                    if (job/'cues').is_file() and '译line0' in (job/'cues').read_text():break
                    time.sleep(.02)
                else:raise AssertionError('First translated cue blocked behind next ASR window')
            return super().__call__(a,b)
    with patch.dict(g,Reader=SlowNext,request_batch=responder):
        run(ch,duration=48)
    print('First translated cue visible while next ASR window is still running')
