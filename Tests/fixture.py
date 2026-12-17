from pathlib import Path
import av, numpy as np, fractions
def fixture(out):
 with av.open(str(out),'w') as f:
  a=f.add_stream('pcm_s16le',rate=16000);a.cctx.layout='5.1'
  st=f.add_mux_stream('subrip');st.metadata['language']='eng'
  st.time_base=fractions.Fraction(1,1000)
  for i in range(16):
   if i in [1,7,13]:
    p=av.Packet(b'Hello world.');p.stream=st;p.time_base=fractions.Fraction(1,1000);p.pts=p.dts=i*1000;p.duration=1700;f.mux(p)
   fr=av.AudioFrame.from_ndarray(np.zeros((1,96000),dtype=np.int16),format='s16',layout='5.1')
   fr.pts=i*16000;fr.sample_rate=16000
   for pkt in a.encode(fr):f.mux(pkt)
  for pkt in a.encode(None):f.mux(pkt)
if __name__=='__main__':
 fixture(Path('ref/silent.mkv'))
