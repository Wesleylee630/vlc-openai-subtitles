-- VLC 3 for macOS. All file paths passed to the shell are single-quoted.
function descriptor()
 return {title="OpenAI Subtitles",version="0.5.0",author="VLC OpenAI Subtitles contributors",
 shortdesc="OpenAI Subtitles 0.5",description="Whisper Turbo with local cache and Chinese subtitles",capabilities={}}
end
local job,channel,clock
local function quote(s) return "'"..s:gsub("'","'\\''").."'" end
local function read(p)
 local f=io.open(p,"rb"); if not f then return "" end
 local v=f:read("*a"); f:close(); return v or ""
end
local function put(p,s)
 local f=assert(io.open(p..".tmp","w")); f:write(s); f:close(); assert(os.rename(p..".tmp",p))
end
local function notice(s)
 vlc.msg.info("[OpenAI Subtitles] "..s)
 if vlc.osd then pcall(vlc.osd.message,s,1,"top",4000000) end
end
local function run()
 vlc.msg.info("OpenAI Subtitles 0.5: "..type(vlc.osd).." / "..type(vlc.keep_alive).." / "..type(vlc.strings.make_path))
 local item=vlc.input.item()
 if item and not item:uri():match("^file:///") then notice("Open a local video first"); return end
 local uri=item and item:uri()
 local path=uri and (vlc.strings.make_path(uri) or vlc.strings.decode_uri(uri:sub(8))) or ""
 local root=vlc.config.userdatadir().."/lua/extensions/OpenAISubs"
 local py="/Library/Frameworks/Python.framework/Versions/3.12/bin/python3"
 local ready=io.open(root.."/venv/complete","r")
 if ready then ready:close(); py=root.."/venv/bin/python3" end
 if read(root.."/Studio5/engine.py")=="" then notice("OpenAISubs/Studio5/engine.py missing"); return end
 local handle=assert(io.popen("/usr/bin/mktemp -d "..quote(root.."/session-XXXXXXXX")))
 job=handle:read("*l"); handle:close(); assert(job)

 local function pos() return math.max(0,math.floor((vlc.var.get(vlc.object.input(),"time") or 0)/1000)) end
 put(job.."/position",tostring(uri and pos() or 0))
 put(job.."/media",path)
 local launch=quote(py).." -IB "..quote(root.."/Studio5/clock.py").." "..quote(job).." </dev/null 2>/dev/null"
 if not uri then os.execute(launch.." >/dev/null &"); job=nil; return end
 clock=assert(io.popen(launch,"r"))
 local loaded=""
 local seen,last,previous,heartbeat=0,"","",os.time()
 local written,lastpos
 local cues={}

 while vlc.input.item() and vlc.input.item():uri()==uri and vlc.object.input() do
  if vlc.keep_alive then vlc.keep_alive() end
  local t=pos()
  if not written or math.abs(t-lastpos)>1200 or os.time()-written>=1 then
   put(job.."/position",tostring(t)); written=os.time(); lastpos=t
  end
  local state=read(job.."/state")
  if state~=previous then heartbeat=os.time(); previous=state end
  if os.time()-heartbeat>15 then notice("Helper unavailable. Check OpenAISubs folder and Python 3.12."); break end
  if state:match("^stop") then break end
  local load=read(job.."/load")
  if load~="" and load~=loaded then
   local sub=read(job.."/srt")
   if sub~="" then vlc.input.add_subtitle(sub,true); notice("OpenAI Subtitles: SRT loaded") end
   loaded=load; cues={}; seen=tonumber(read(job.."/rev")) or 0
  end
  local n=tonumber(read(job.."/rev")) or 0
  if n~=seen then
   seen=n; cues={}
   for a,b,v in read(job.."/cues"):gmatch("(%d+)\t(%d+)\t([^\n]+)") do
    table.insert(cues,{tonumber(a),tonumber(b),(v:gsub("\t","\n"))})
   end
  end
  local current=""
  local lo,hi=1,#cues
  while lo<=hi do
   local mid=math.floor((lo+hi)/2)
   local c=cues[mid]
   if t<c[1] then hi=mid-1 elseif t>=c[2] then lo=mid+1 else current=c[3]; break end
  end
  if current~="" and vlc.osd and vlc.osd.channel_register then
   if not channel then channel=vlc.osd.channel_register() end
   vlc.osd.message(current,channel,"bottom",190000)
  elseif last~="" and channel then vlc.osd.channel_clear(channel) end
  last=current
  if not clock:read("*l") then break end
 end
end
function deactivate()
 if job then pcall(put,job.."/cancel","1"); job=nil end
 if clock then pcall(function() clock:close() end); clock=nil end
 if channel then pcall(vlc.osd.channel_clear,channel); channel=nil end
end
function close() vlc.deactivate() end
function activate()
 local ok,err=pcall(run)
 if not ok then vlc.msg.err(tostring(err)); notice("OpenAI Subtitles: see VLC Messages") end
 deactivate(); vlc.deactivate()
end
