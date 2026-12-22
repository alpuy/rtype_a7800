-- plays by itself and writes the state of the game. env: FRAMES, SNAPS, LOG=every n frames, POKE="frame:addr=value,..", GOD=1, LEVEL=index, PLAYERS=2
local m=manager.machine
local scr=m.screens[":screen"]
local sp=m.devices[":maincpu"].spaces["program"]
local out=os.getenv("OUT") or "p"
local fields={}
for _,port in pairs(m.ioport.ports) do for name,f in pairs(port.fields) do fields[name]=f end end
local sn={} ; for f in (os.getenv("SNAPS") or ""):gmatch("%d+") do sn[tonumber(f)]=true end
local pk={} ; for f,a,v in (os.getenv("POKE") or ""):gmatch("(%d+):(%x+)=(%x+)") do f=tonumber(f); pk[f]=pk[f] or {}; table.insert(pk[f],{tonumber(a,16),tonumber(v,16)}) end
local every=tonumber(os.getenv("LOG") or "100"); local dump=tonumber(os.getenv("DUMP") or "0")
local sym=dofile(os.getenv("SYMS"))
local dfrom,dto=(os.getenv('DUMPS') or ''):match('(%d+)-(%d+)'); dfrom,dto=tonumber(dfrom),tonumber(dto)
local aimx,aim1,aim2=(os.getenv('AIM') or ''):match('(%d+):(%d+):(%d+)'); aimx,aim1,aim2=tonumber(aimx),tonumber(aim1),tonumber(aim2)
local n,idx=0,0
local r8=function(a) return sp:read_u8(a) end
local seed=tonumber(os.getenv("SEED") or "7")
local function set(k,v) if fields[k] then fields[k]:set_value(v and 1 or 0) end end
local dir=0
local function image(name) local f=io.open(name,"wb"); local t={}; for a=0,0xffff do t[#t+1]=string.char(r8(a)) end; f:write(table.concat(t)); f:close() end
local w=0
emu.register_frame_done(function()
  -- the title: press the button; the pictures are counted from the start of the game
  if (os.getenv("TITLE") or "")=="" and n<2 and r8(0x1ff0)==0xa5 then w=w+1; if os.getenv("PLAYERS")=="2" then sp:write_u8(sym.players,1) end set("P1 Button 1",w%20>9) return end
  if n==0 and w==0 then return end
  n=n+1
  if pk[n] then for _,x in ipairs(pk[n]) do sp:write_u8(x[1],x[2]) end end
  if (os.getenv("GOD") or "")~="" then sp:write_u8(sym.g1190,0); sp:write_u8(sym.g1190+1,0x70) end
  if (os.getenv("STILL") or "")=="" then
    if n%23==0 then seed=(seed*1103515245+12345)%2147483648; dir=math.floor(seed/65536)%9 end
    set("P1 Up",dir==1 or dir==5); set("P1 Down",dir==2 or dir==6); set("P1 Left",dir==3 or dir==7); set("P1 Right",dir==4 or dir==8)
    local c=n%200
    set("P1 Button 1",c<60 and c%6<3 or c>=70 and c<150)
    set("P1 Button 2",n%300<5)
  end
  -- AIM="x:y1:y2": when the map stops, the ship goes up and down there
  if aimx and (sp:read_u8(sym.g024c)~=0 or sp:read_u8(sym.g0221)==0 and sp:read_u8(sym.g0202)>=0x9b) then
    local h=aim2-aim1; local t=math.floor(n/3)%(2*h+2); if t>h then t=2*h+1-t end
    sp:write_u8(sym.zx,aimx); sp:write_u8(sym.zx+1,0); sp:write_u8(sym.zy,aim1+t)
  end
  -- PAUSE="frame,frame": the button of the console
  for f in (os.getenv("PAUSE") or ""):gmatch("%d+") do local k=n-tonumber(f); if k>=0 and k<6 then
    for _,p in pairs(m.ioport.ports) do for nm,fl in pairs(p.fields) do if nm:find("Pause") and not nm:find("P1") then fl:set_value(k<5 and 1 or 0) end end end end end
  if sn[n] then idx=idx+1; scr:snapshot(string.format("%s_%03d.png",out,idx)) end
  if n==dump then image(out..".ram") end
  if dfrom and n>=dfrom and n<=dto then image(out..n..".ram") end
  if n%every==0 then
    if aimx then print("parts",r8(sym.g5dae),r8(sym.g5dae+1),r8(sym.g5dae+2)) end
    print(string.format("f%5d step%6d late%5d lvl%d col%5d lives%d dead%d boss%d hp%d score%d%d%d%d%d%d weap%d/%d spr%d PC %04x S %02x%s",n,r8(sym.steps)+256*r8(sym.steps+1),r8(sym.drops)+256*r8(sym.drops+1),
      r8(sym.g0200),r8(sym.g0201)+256*(r8(sym.g0202)-0x9a),r8(sym.g281d),r8(sym.g0236),r8(sym.g024c),r8(sym.g58ec),r8(sym.g338b),r8(sym.g338b+1),r8(sym.g338b+2),r8(sym.g338b+3),r8(sym.g338b+4),r8(sym.g338b+5),
      r8(sym.g33),r8(sym.WEAPON+2),r8(sym.zcur+9),m.devices[":maincpu"].state["PC"].value,m.devices[":maincpu"].state["SP"].value&255,
      r8(sym.g2820)==0 and "" or string.format(" turn%d lives2 %d score2 %d%d%d%d%d%d done%d%d",r8(sym.g2819)+1,r8(sym.g281d+1),r8(sym.g338b+6),r8(sym.g338b+7),r8(sym.g338b+8),r8(sym.g338b+9),r8(sym.g338b+10),r8(sym.g338b+11),r8(sym.g281a),r8(sym.g281a+1))))
  end
end)
