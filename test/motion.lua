-- what the engine has drawn in each finished picture: position of the ground and of the sprites (X as the game has it),
-- and whether each one is taken as fixed to the ground. M0-M1 = frames. Read it with test/motion.py
local s=manager.machine.devices[":maincpu"].spaces["program"]; local n=0
local sym=dofile(os.getenv('SYMS')); local a,b=tonumber(os.getenv('M0')),tonumber(os.getenv('M1'))
local f=io.open((os.getenv('OUTDIR') or '/tmp/rt78')..'/motion.txt','w')
local PX,PC,PF=sym.V+0xa8,sym.V+0xb8,sym.V+0xc9
local r=function(x) return s:read_u8(x) end
MOT=emu.add_machine_frame_notifier(function()
  if r(0x1ff0)==0xa5 then return end
  n=n+1; if n==b+1 then f:close() end
end)
TAP=s:install_write_tap(sym.ready,sym.ready,'ready',function(_,v)       -- 1 is written when a picture is complete
  if v~=1 or n<a or n>b then return end
  local o={n,r(PF)}
  for i=0,14 do if r(sym.g044c+i)~=0 then
    o[#o+1]=string.format('%d:%d,%d,%d',i,r(PX+i),r(0xa0+i),r(PC+i)>=4 and 1 or 0) end end
  f:write(table.concat(o,' ')..'\n')
end)
dofile(os.getenv('PLAYLUA'))
