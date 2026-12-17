"""Run the pre-load protocol on a known public speech sample on this Mac."""
import runpy,os,time,sys
from pathlib import Path
source=Path(os.environ['D'])/'Studio6/engine.py'
m=runpy.run_path(str(source))
sample=m['TURBO']/'jp-test.wav'
assert m['turbo_ready']()
r=m['Reader'](sample,('','audio',0,'ja'))
device='mps' if m['device_count']() else 'cpu'
started=time.monotonic()
worker=m['SpeechChild'](r,device)
try:
    preload=worker.run()
    assert preload['device']==device and not preload['rows']
    print(device,'load',round(time.monotonic()-started,2),flush=True)
    for idx in range(2):
        start=time.monotonic()
        result=worker.run(0,6,r)
        assert result['device']==device and '検索' in ''.join(row[2] for row in result['rows'])
        print('Reusable process',idx+1,round(time.monotonic()-start,2),flush=True)
finally:worker.close()
