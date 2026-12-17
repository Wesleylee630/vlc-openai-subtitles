"""VLC reads a blocking line at each beat, with one timer for the entire job."""
import sys,os,time,subprocess
from pathlib import Path
job=Path(sys.argv[1])
proc=subprocess.Popen([sys.executable,'-IB',str(Path(__file__).with_name('engine.py')),str(job)],
                       stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    while proc.poll() is None and not (job/'cancel').exists():
        print('.',flush=True)
        time.sleep(.12)
except BrokenPipeError:pass
finally:
    (job/'cancel').touch()
