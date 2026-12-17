"""Local tests with temporary data. The Trash operation is mocked."""
import os,json,tempfile,runpy,time
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
base=Path(__file__).resolve().parent
m=runpy.run_path(str(base.parent/'Install/Studio5/engine.py'))
g=m['inventory'].__globals__
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp); g['ROOT']=p
    db=g['ledger'].Ledger(p); job=p/'session-abcdef';job.mkdir()
    assert db.setting('days','0')=='0'
    db.save('days',7)
    assert db.setting('days','0')=='7'
    fake=p/'test.mp4';fake.touch(); key=db.film(fake)
    db.save_terms(key,'A = 一');assert db.terms(key)=='A = 一'
    db.record(key,m['MODEL'],None,'unknown')
    assert db.stats()[0]['unknown']==1 and db.stats()[0]['usd']==0
    old=p/'cache'/('a'*24);old.mkdir(parents=True)
    recent=old.with_name('b'*24);recent.mkdir()
    link=old.with_name('c'*24);link.symlink_to(old)
    rows=[old,p/'session-123456',p/'Saved Subtitles',p/'TurboV4']
    before=time.time()-40*86400
    for x in rows:x.mkdir(exist_ok=True);os.utime(x,(before,before))
    seen=[]
    def mock(args,**kw):
        assert args[1]=='--trash'
        seen.append(Path(args[2]));return SimpleNamespace(returncode=0)
    with patch.object(g['subprocess'],'run',mock):
        assert m['retire'](db,job,[],30)==2
        assert set(seen)==set(rows[:2])
        assert m['retire'](db,job,['cache/../TurboV4','cache/'+'c'*24])==0
        with m['exclusive'](recent):
            assert m['retire'](db,job,['cache/'+recent.name])==0
        assert m['retire'](db,job,['cache/'+recent.name])==1
    print('Opt-in retention, manual selection, lock, symlink, user data exclusions OK')
    assert m['fingerprint'](fake,('','audio',0,'ja','auto'))!=m['fingerprint'](fake,('','audio',0,'ja','auto','x=y'))
    print('Glossary persistence, independent variants, unknown API accounting OK')
