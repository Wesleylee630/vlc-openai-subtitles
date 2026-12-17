from ctypes import *
from pathlib import Path
import os,time,sys
r='/Applications/VLC.app/Contents/MacOS'
os.environ['VLC_PLUGIN_PATH']=r+'/plugins'
lib=CDLL(r+'/lib/libvlc.dylib')
P=c_void_p;S=c_char_p;I=c_int
def fn(name,o,*types):
 f=getattr(lib,'libvlc_'+name);f.restype=o;f.argtypes=types;return f
class Track(Structure): pass
Track._fields_=[('number',I),('name',S),('nxt',POINTER(Track))]
args=[b'--intf=dummy',b'--no-audio',b'--vout=dummy',b'--no-video-title-show',b'--ignore-config',b'--no-media-library',b'--no-plugins-cache',b'--quiet']
i=fn('new',P,I,POINTER(S))(len(args),(S*len(args))(*args));assert i
m=fn('media_new_path',P,P,S)(i,bytes(Path(sys.argv[1]).resolve()));assert m
p=fn('media_player_new_from_media',P,P)(m);assert p
assert fn('media_player_play',I,P)(p)==0
state=fn('media_player_get_state',I,P)
count=fn('video_get_spu_count',I,P)
for _ in range(50):
 time.sleep(.1)
 if state(p)==3 and count(p)>0:break
time.sleep(.7)
cur=fn('video_get_spu',I,P)(p)
print('tracks',count(p),'selected',cur)
ptr=fn('video_get_spu_description',POINTER(Track),P)(p)
while ptr:
 t=ptr.contents; print(t.number,t.name.decode());ptr=t.nxt
fn('media_player_stop',None,P)(p);fn('media_player_release',None,P)(p);fn('release',None,P)(i)
