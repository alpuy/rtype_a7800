-- every picture F0-F1, when it ends: ground position shown, the characters of the parallax and the line where the NMI finished
-- with them (-1 = no change)
local m=manager.machine; local s=m.devices[":maincpu"].spaces["program"]; local sym=dofile(os.getenv('SYMS')); local n=0
local a,b=tonumber(os.getenv('F0')),tonumber(os.getenv('F1')); local L={}; local line=-1; local last=0
for w in os.getenv('CELLS'):gmatch('%x+') do L[#L+1]=tonumber(w,16) end
local r=function(x) return s:read_u8(x) end
local t0=0
local function vpos() return math.floor((m.time:as_double()-t0)*59.92*263) end    -- lines since MAME ends the frame
for _,x in ipairs({L[#L],L[4]}) do local t=s:install_write_tap(x,x,'c'..x,function() line=vpos() end); _G['T'..x]=t end
PAR=emu.add_machine_frame_notifier(function() t0=m.time:as_double(); if r(0x1ff0)~=0xa5 then n=n+1 end end)
NMI=s:install_read_tap(sym.nmi,sym.nmi,'n',function()
 if n>=a and n<=b and n~=last and r(sym.nmiA)==1 then last=n; local o={} for i,x in ipairs(L) do o[i]=string.format('%02x',r(x)) end
  print('PAR',n,r(sym.steps),r(sym.bpos+r(sym.shown)),line,table.concat(o)); line=-1 end end)
dofile(os.getenv('PLAYLUA'))
