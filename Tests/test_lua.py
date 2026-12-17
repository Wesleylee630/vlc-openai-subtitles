"""Exercise the shipped entry point in LuaJIT with a fake VLC and an in-memory job."""
import ctypes as C
import os, sys, re
from pathlib import Path

lib=C.CDLL(os.environ.get("LUA51_DYLIB","/Applications/IINA.app/Contents/Frameworks/libluajit-5.1.2.dylib"))
lib.luaL_newstate.restype=C.c_void_p
L=C.c_void_p(lib.luaL_newstate())
lib.luaL_openlibs(L)
lib.lua_tolstring.restype=C.c_char_p
entry=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'Install/OpenAI_Subtitles.lua'
stub=r"""
local root='root/lua/extensions/OpenAISubs'
local session=root..'/session-123456'
local files={[root..'/Studio6/engine.py']='stub',[root..'/venv/complete']='true',
    [session..'/state']='ready',[session..'/rev']='1',
    [session..'/cues']='1000\t2000\tA\tB\n2000\t3000\tC\n60000\t61000\tD'}
local ticks,launches,loads,clears,closed=0,0,0,0,0
local times={1000,2000,3000,60345,60405,60410}
local captions={}
local item={uri=function()return "file:///it's%20a%20clip.mkv" end}
vlc={input={item=function()return item end,add_subtitle=function(path,on)
 assert(path=='local.srt' and on); loads=loads+1 end},
 config={userdatadir=function()return 'root' end},object={input=function()return 1 end},
 strings={make_path=function()return "/it's a clip.mkv" end},
 var={get=function()return times[ticks+1]*1000 end},keep_alive=function()end,
 msg={info=function()end,err=function(e)error(e)end},
 osd={channel_register=function()return 7 end,channel_clear=function(c)assert(c==7);clears=clears+1 end,
 message=function(s,c,where)if where=='bottom' then assert(c==7);table.insert(captions,s) end end},deactivate=function()end}
os.time=function()return 123 end
os.execute=function()error('unexpected command')end
os.rename=function(a,b)files[b]=assert(files[a]);files[a]=nil;return true end
io.open=function(path,mode)
 if not files[path] and mode~='w' then return nil end
 return {read=function()return files[path] end,write=function(self,s)files[path]=s end,close=function()end}
end
io.popen=function(cmd)
 launches=launches+1
 if launches==1 then
  assert(cmd:find('mktemp'));return {read=function()return session end,close=function()end}
 end
 assert(launches==2 and cmd:find('clock.py',1,true) and not cmd:find('clip',1,true))
 return {read=function()
 ticks=ticks+1;assert(ticks<=6)
 if ticks==4 then files[session..'/load']='file1';files[session..'/srt']='local.srt' end
 if ticks==6 then item=nil end
 return '.' end,close=function()closed=closed+1 end}
end
activate()
assert(launches==2 and closed==1 and loads==1)
assert(table.concat(captions,'|')=='A\nB|C|D' and clears>=2)
assert(files[session..'/position']=='60345' and files[session..'/cancel']=='1')
assert(files[session..'/media']=="/it's a clip.mkv")
"""
text=entry.read_text()
runtime=re.search(r'root\.\."/(venv|runtime060-[a-z0-9_-]+)/bin/python3"',text)
assert runtime and '/'+runtime.group(1)+'/complete' in text
stub=stub.replace('/venv/complete','/'+runtime.group(1)+'/complete')
try:
    if lib.luaL_loadstring(L,(text+stub).encode()) or lib.lua_pcall(L,0,0,0):
        raise RuntimeError(lib.lua_tolstring(L,-1,None))
finally:
    lib.lua_close(L)
print('Lua entry, cue boundaries, seek, one SRT load, clock reuse and cancellation OK')
