import os,sys,tempfile,runpy,time,wave,threading,ctypes as C
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import CancelledError
base=Path(__file__).resolve().parent
fixture=runpy.run_path(str(base/'fixture.py'))['fixture']
m=runpy.run_path(str(base/'../Install/Studio5/engine.py'))
g=m['process'].__globals__
def mock(lines,key,context=None,**kwargs):
    assert key=='dummy'
    return ['测试字幕。']*len(lines)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp); g['ROOT']=p
    src=p/'测试 sample.mkv';fixture(src)
    limit,choices=m['sources'](src)
    assert limit==16 and choices[0][1]=='text'
    assert len(m['audio'](src,1,3,0))==32000
    print('5.1 decoding and MKV inspection OK')
    def pos(n):m['write'](p/'position',str(n*1000))
    pos(0)
    def run(mode,source=choices[0],duration=16,check=lambda:None):
        m['process'](src,p,'dummy',mode,True,lambda s:None,check,source,duration)
    with patch.dict(g,translate=mock):
        run('test')
        out=Path((p/'srt').read_text()).read_text()
        assert out.count('测试字幕。')==3 and '00:00:07,000 --> 00:00:08,700' in out
    with patch.dict(g,translate=lambda *a,**kw:1/0):
        run('full');run('local')
    print('Subtitle timings, cache-only replay, offline preview OK')
    side=src.with_suffix('.en.srt'); side.write_text('1\n00:00:01,200 --> 00:00:05,400\n<i>Hello</i>\n')
    opt=m['sources'](src)[1][0]
    assert opt[1]=='srt' and m['Reader'](src,opt)(0,6)==[(1200,5400,'Hello')]
    sources=[];sent=[];event=threading.Event()
    class FakeReader:
        def __init__(self,*a): pass
        def __call__(self,a,b):
            sources.append((a,b))
            if a>=6: event.set()
            return [(i*1000,i*1000+1600,str(i)) for i in range(a,b,6)]
    def fake(lines,key,context=None,**kwargs):
        sent.append(lines)
        if len(sent)==1:
            assert event.wait(2)
            pos(300);time.sleep(.22)
        return mock(lines,key)
    deadline=time.time()+4
    def check():
        if time.time()>deadline: raise AssertionError('timeout')
        if (p/'rev').exists() and (p/'cues').read_text().find('414000\t')!=-1: raise CancelledError()
    with patch.dict(g,translate=fake,Reader=FakeReader):
        try: run('roll',choices[1],900,check)
        except CancelledError: pass
        assert sent[0]==['0'] and sent[1]==['300'] and max(int(x) for lines in sent for x in lines)<420, sent
    print('Pipelining, seek priority, cancellation and 120s ceiling OK')
