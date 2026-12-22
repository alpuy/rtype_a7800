-- env: SCRIPT="frame:keys,..." SNAPS="f1,f2" 
local m=manager.machine
local scr=m.screens[":screen"]
local sc={} ; for f,k in (os.getenv("SCRIPT") or ""):gmatch("(%d+):([%a%-]+)") do sc[tonumber(f)]=k end
local sn={} ; for f in (os.getenv("SNAPS") or ""):gmatch("%d+") do sn[tonumber(f)]=true end
local dump=tonumber(os.getenv("DUMP") or "0"); local out=os.getenv("OUT") or "out"
local fields={}
for tag,port in pairs(m.ioport.ports) do for name,f in pairs(port.fields) do fields[name]=f; if os.getenv("LIST") then print(tag,name) end end end
local map={U="P1 Up",D="P1 Down",L="P1 Left",R="P1 Right",F="P1 Button 1",G="P1 Button 2",S="Select",P="Pause"}
local n=0; local idx=0
local cpu=m.devices[":maincpu"]; local sp=cpu.spaces["program"]
emu.register_frame_done(function()
  n=n+1
  if sc[n] then for k,v in pairs(map) do if fields[v] then fields[v]:set_value(sc[n]:find(k) and 1 or 0) end end end
  if sn[n] then idx=idx+1; scr:snapshot(string.format("%s_%03d.png",out,idx)) end
  if n==dump then local f=io.open(out..".ram","wb"); local t={}; for a=0,0xffff do t[#t+1]=string.char(sp:read_u8(a)) end; f:write(table.concat(t)); f:close(); print("PC",string.format("%04x S %02x",cpu.state["PC"].value,cpu.state["SP"].value)) end
end)
