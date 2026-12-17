"""Offline export tests only. Uses throwaway directories, no key or network."""
import os,sys,json,runpy,tempfile
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import CancelledError
root=Path(__file__).resolve().parent
path=Path(sys.argv[1]) if len(sys.argv)>1 else root/'../Install/Studio5/engine.py'
m=runpy.run_path(str(path))
fixture=runpy.run_path(str(root/'fixture.py'))['fixture']
def forbid(*args,**kwargs):
    raise AssertionError("Unexpected recognition or network")
def noop(*args): pass
def fake(lines,key,**kw): return ['你好，世界。' for line in lines]
def stop(): raise CancelledError()
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp);lib=base/'media';lib.mkdir()
    g=m['process'].__globals__
    g['ROOT']=base/'app'
    g['request_batch']=forbid
    g['translate']=fake
    def setup(name):
        global src,limit,choices,selected,target
        src=lib/(name+'.mkv'); fixture(src)
        limit,choices=m['sources'](src);selected=choices[0];target=src.with_suffix('.srt')
    def generate(mode,dual=True,check=noop):
        job=Path(tempfile.mkdtemp(dir=tmp)); (job/'position').write_text('7000')
        m['process'](src,job,'dummy',mode,dual,noop,check,selected,limit)
        return job
    def result(job):return Path((job/'srt').read_text())
    setup("日本語.1 John's Test")
    generate('test');generate('local')
    assert not target.exists()
    try:generate('full',check=stop)
    except CancelledError: pass
    else:raise AssertionError('cancellation ignored')
    assert not target.exists()
    job=generate('full')
    assert result(job)==target and target.is_file()
    data=target.read_text()
    assert data.count('你好，世界。')==3 and data.count('Hello world.')==3
    assert data.startswith('1\n00:00:01,000 --> 00:00:02,700\n')
    assert all(o[1]!='srt' for o in m['sources'](src)[1])
    with patch.dict(g,Reader=forbid,translate=forbid):
        original=target.stat().st_mtime_ns
        assert result(generate('full'))==target and target.stat().st_mtime_ns==original
        alt=result(generate('full',False))
        assert alt==src.with_suffix('.zh.srt') and 'Hello world.' not in alt.read_text()
        assert target.read_text()==data
        target.unlink()
        assert result(generate('roll'))==target and target.read_text()==data
    print('Full timeline, cancellation, preview isolation, dual and single-language, offline replay OK')
    setup('Old')
    # Synthesize three legacy v4 cells without including any real cache or legacy executable.
    import hashlib
    st=src.stat()
    legacy=((str(src),st.st_size,st.st_mtime_ns),'text',selected[2],'gpt-4.1-mini','v4','original')
    folder=base/'app'/'cache'/hashlib.sha256(repr(legacy).encode()).hexdigest()[:24]
    folder.mkdir(parents=True)
    for start in (0,6,12):
        row=[start*1000+1000,start*1000+2700,'Hello world.','你好，世界。']
        (folder/f'{start}.json').write_text(json.dumps([row]))
    assert not target.exists()
    candidates=m['export_choices'](src,choices,limit)
    assert len(candidates)==1
    with patch.dict(g,Reader=forbid,translate=forbid):
        assert result(generate('full'))==target
        assert target.read_text()==data
    folder=base/'app'/'cache'/m['fingerprint'](src,selected)
    for invalid in ['Bad data','[[6001,7100,"test",null]]','[[1,1100,"bad timing","bad"]]']:
        (folder/'6.json').write_text(invalid)
        assert m['complete_rows'](src,selected,limit,noop) is None
    (folder/'6.json').unlink()
    assert m['complete_rows'](src,selected,limit,noop) is None
    print('Legacy cache conversion, invalid, missing and untranslated segments OK')
    setup('Different')
    target.write_text('User edited')
    original=base/'protect';original.write_text('keep')
    src.with_suffix('.zh.srt').symlink_to(original)
    output=result(generate('full'))
    assert target.read_text()=='User edited' and original.read_text()=='keep'
    assert output.name=='Different.OpenAI.zh.srt'
    assert result(generate('full'))==output
    print('Name collision, duplicate prevention and symlink protection OK')
    setup('ReadOnly')
    create=g['create_only']
    def readonly(dest,data):
        if dest.parent==lib: raise PermissionError()
        return create(dest,data)
    with patch.dict(g,create_only=readonly):
        out=result(generate('full'))
        assert out.parent==base/'app'/'Saved Subtitles' and out.read_text()==data and not target.exists()
    print('Read-only folder fallback OK')
    setup('Partial')
    with patch.dict(g,translate=lambda lines,*a,**kw:[None]*len(lines)):
        j=generate('full')
        assert (j/'incomplete').exists() and not target.exists()
    generate('full');assert target.exists()
    setup('Rolling')
    j=base/'rolling';j.mkdir();(j/'position').write_text('0')
    m['process'](src,j,'dummy','roll',False,noop,noop,selected,limit)
    assert result(j)==target and target.read_text().count('你好，世界。')==3
    print('Partial fallback deferred, retry completion, complete rolling export OK')
    setup('Resume')
    cache=base/'app'/'cache'/m['fingerprint'](src,selected)
    cache.mkdir(parents=True)
    (cache/'0.json').write_text(json.dumps([[1000,2700,'Hello world.','你好，世界。']]))
    j=generate('roll')
    assert result(j)==target and target.read_text().count('你好，世界。')==3
    print('Rolling session with prior cached head OK')
