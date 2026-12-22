-- title: choice of one or two players with the joystick, and the second port in the turn of the second player.
local m=manager.machine; local sp=m.devices[":maincpu"].spaces["program"]; local sym=dofile(os.getenv('SYMS')); local n=0
local F={}; for _,p in pairs(m.ioport.ports) do for k,f in pairs(p.fields) do F[k]=f end end
local function set(k,v) assert(F[k],k); F[k]:set_value(v and 1 or 0) end
local function st(t) print(string.format('T %d %s: players %d, in the game %d, turn %d, ship x %d, screen %02x',n,t,sp:read_u8(sym.players),sp:read_u8(sym.g2820),sp:read_u8(sym.g2819)+1,sp:read_u8(sym.zx),sp:read_u8(0x1ff0))) end
local snaps={[60]=1,[100]=1,[400]=1}
emu.register_frame_done(function()
  n=n+1
  set('P1 Down',n>=70 and n<80 or n>=110 and n<120 or n>=150 and n<160)
  set('P1 Button 1',n>=200 and n<210)
  if n==65 or n==90 or n==130 or n==170 then st('title') end
  if n==400 then st('first'); sp:write_u8(sym.g2819,1) end      -- as if it was the turn of the second one
  set('P2 Right',n>=410 and n<440)
  if n==409 or n==441 then st('P2 right') end
  if n==445 then sp:write_u8(sym.g2819,0) end
  set('P2 Left',n>=450 and n<480)
  if n==449 or n==481 then st('P2 in turn 1') end
  if snaps[n] then m.screens[':screen']:snapshot(string.format('t_%04d.png',n)) end
end)
