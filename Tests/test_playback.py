"""Headless replay with synthetic video and embedded English text. No API or user media."""
from pathlib import Path
import runpy, tempfile, sys, subprocess, os, shutil
from unittest.mock import patch
from fractions import Fraction
import av, numpy as np
base=Path(__file__).resolve().parent
app=base/'../Install/Studio5/engine.py' if len(sys.argv)==1 else Path(sys.argv[1])
m=runpy.run_path(str(app))
def make_clip(src):
    with av.open(str(src),'w') as f:
        video=f.add_stream('ffv1',rate=2)
        video.cctx.width=480;video.cctx.height=270;video.cctx.pix_fmt='yuv420p'
        audio=f.add_stream('pcm_s16le',rate=16000);audio.cctx.layout='stereo'
        sub=f.add_mux_stream('subrip');sub.metadata['language']='eng';sub.time_base=Fraction(1,1000)
        for i in range(18):
            if i%6==0:
                pkt=av.Packet(b'Local test');pkt.stream=sub;pkt.time_base=Fraction(1,1000)
                pkt.pts=pkt.dts=i*1000;pkt.duration=3500;f.mux(pkt)
            for j in range(2):
                fr=av.VideoFrame.from_ndarray(np.full((270,480,3),[19,38,46],np.uint8),format='rgb24')
                fr.pts=i*2+j
                for pkt in video.encode(fr):f.mux(pkt)
            af=av.AudioFrame.from_ndarray(np.zeros((1,32000),dtype=np.int16),format='s16',layout='stereo')
            af.pts=i*16000;af.sample_rate=16000
            for pkt in audio.encode(af):f.mux(pkt)
        for pkt in video.encode(None):f.mux(pkt)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);src=p/'Example 日本語.2026.mkv';make_clip(src)
    d,choices=m['sources'](src)
    (p/'position').write_text('7000')
    def playback():
        output=subprocess.check_output([sys.executable,'-IB',str(base/'probe_vlc.py'),str(src)],text=True,env={**os.environ,'DYLD_LIBRARY_PATH':'/Applications/VLC.app/Contents/MacOS/lib'})
        print(output,flush=True)
        return output
    assert 'tracks 2 selected -1' in playback()
    with patch.dict(m['process'].__globals__,ROOT=p/'cache-dir',translate=lambda lines,*a,**k:['本地字幕验证']*len(lines)):
        m['process'](src,p,None,'full',True,lambda _:None,lambda:None,choices[0],d)
    out=src.with_suffix('.srt')
    assert out.read_text().count('本地字幕验证')==3
    shutil.rmtree(p/'cache-dir')
    for _ in range(2):
        assert 'tracks 3 selected 3' in playback()
    print('Two replays with VLC defaults, no plugin, cache, or API')
