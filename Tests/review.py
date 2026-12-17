import os,sys,json,runpy,threading,tempfile,time
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
base=Path(__file__).resolve().parent
m=runpy.run_path(str(base.parent/'Install/Studio5/engine.py'));g=m['process'].__globals__
def noop(*a):pass
def cue(i,a,b,text):return f"{i}\n{m['stamp'](int(a*1000))} --> {m['stamp'](int(b*1000))}\n{text}\n\n"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);g['ROOT']=root/'app'
    db=m['ledger'].Ledger(g['ROOT'])
    def source(name,text):
        global src,path,ch
        src=root/(name+'.mkv');src.touch()
        path=src.with_suffix('.ja.srt');path.write_text(text)
        ch=('ja','srt',path,'ja','auto')
    def run(mode,pos,duration,transport,**kw):
        global job
        job=Path(tempfile.mkdtemp(dir=tmp));(job/'position').write_text(str(int(pos*1000)))
        with patch.dict(g,request_batch=transport):
            m['process'](src,job,'dummy',mode,True,noop,noop,ch,duration,**kw)
        return Path((job/'srt').read_text()).read_text()
    calls=[]
    def answer(data,k):
        lines=json.loads(data['messages'][1]['content'])['lines'];calls.extend(lines.values())
        return {'choices':[{'message':{'content':json.dumps({a:'译'+b for a,b in reversed(list(lines.items()))})}}],'usage':{'prompt_tokens':100,'completion_tokens':40,'prompt_tokens_details':{'cached_tokens':10}}}
    source('overlap',cue(1,1,5,'A')+cue(2,1,3,'B')+cue(3,4,5,'C'))
    text=run('full',0,6,answer)
    assert '译A' in text and '译B' in text and '译C' in text and '00:00:04,000 --> 00:00:05,000' in text
    assert '译' in m['render']([[1,20,'A',None],[1,20,'A','译']],True)[0]
    print('Overlap and null OK')
    for anchor in (6,7,11):
        source('offset'+str(anchor),''.join(cue(i,t,t+1,'line'+str(t)) for i,t in enumerate(range(1,136,3))))
        calls=[];run('test',anchor,136,answer);preview=set(calls)
        calls=[];run('full',0,136,answer)
        assert len(preview)==40 and len(calls)==5 and not preview.intersection(calls),(len(calls),preview)
        print('start',anchor,'reuse',len(preview),'duplicates',len(preview.intersection(calls)))
    source('timeout',''.join(cue(i,i*.2,i*.2+.17,'row'+str(i)) for i in range(26)))
    calls=[]
    def fail(data,key):
        if len(calls):raise TimeoutError()
        return answer(data,key)
    try:run('full',0,6,fail)
    except TimeoutError:pass
    else:raise AssertionError()
    assert len(calls)==24;calls=[];run('full',0,6,answer);assert len(calls)==2
    print('Checkpoint after 24, retry only 2 OK')
    source('seek',cue(0,0,2,'old')+cue(1,180,183,'new')+cue(2,188,193,'latest'))
    arrived=threading.Event();calls=[]
    def delayed(data,key):
        if 'old' in json.loads(data['messages'][1]['content'])['lines'].values() and not arrived.is_set():
            m['write'](job/'position','180000')
            assert arrived.wait(3)
            time.sleep(.16);raise TimeoutError()
        arrived.set();return answer(data,key)
    got=run('full',0,194,delayed)
    assert '译new' in got and '译old' in got
    print('Old timeout isolated after seek OK')
    source('terms',''.join(cue(i,i,i+0.8,'L'+str(i)) for i in range(16)))
    ch=ch+('John = 约翰',)
    key=db.film(src);payloads=[]
    def glossary(data,key):
        payloads.append(json.loads(data['messages'][1]['content']))
        return answer(data,key)
    run('full',0,16,glossary,usage=lambda u,s:db.record(key,m['MODEL'],u,s))
    assert all(x['glossary']==ch[-1] for x in payloads) and len(payloads[1]['previous_for_context_only'])==6
    r=db.stats()[0];assert r['input']==200 and r['output']==80 and r['cached']==20 and r['usd']==.000202,r
    print('Glossary, context and costs',r)
    resp=[]
    def transient(data,key):
        if not resp:
            resp.append(True);raise HTTPError('mock',503,'busy',{},None)
        return answer(data,key)
    assert m['translate'](['ok'],'unused',send=lambda d:transient(d,'key'))==['译ok']
    print('Transient auto recovery OK')
