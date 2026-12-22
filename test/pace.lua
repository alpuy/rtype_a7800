-- frame by frame, F0-F1: when the step, the picture and the NMI start and end (in thousandths of a video frame) and what is shown
local m=manager.machine; local s=m.devices[":maincpu"].spaces["program"]; local sym=dofile(os.getenv('SYMS')); local n=0
local a,b=tonumber(os.getenv('F0')),tonumber(os.getenv('F1')); local o={}; T={}
local t0=0
local function now() return math.floor((m.time:as_double()-t0)*59.92*1000) end
local function tap(k,x,t) T[#T+1]=s:install_read_tap(x,x,k..t,function() if n>=a and n<=b then o[#o+1]=t..now() end end) end
tap('t',sym.tick,'S'); tap('d',sym.draw,'D'); tap('n',sym.nmi,'N'); tap('i',sym.irq,'n')
T[#T+1]=s:install_write_tap(sym.ready,sym.ready,'r',function(_,v) if n>=a and n<=b then o[#o+1]=(v==1 and 'R' or 'F')..now() end end)
T[#T+1]=s:install_write_tap(sym.shown,sym.shown,'h',function(_,v) if n>=a and n<=b then o[#o+1]='flip'..v end end)
PACE=emu.add_machine_frame_notifier(function() if s:read_u8(0x1ff0)==0xa5 then return end n=n+1
 if n>a and n<=b+1 then print('P',n,table.concat(o,' ')) end o={}; t0=m.time:as_double() end)
dofile(os.getenv('PLAYLUA'))
