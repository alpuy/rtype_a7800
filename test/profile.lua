-- samples PC, bank and stack while play.lua runs: P0-P1 = frames; output $OUTDIR/prof.txt
local m=manager.machine; local cpu=m.devices[":maincpu"]; local s=cpu.spaces["program"]
local a,b=tonumber(os.getenv('P0')),tonumber(os.getenv('P1')); local n=0
emu.register_frame_done(function() n=n+1 end)
local h={}
local co=coroutine.create(function()
  while true do emu.wait(0.0000937)
    if n>=a and n<b then
      local sp=cpu.state["SP"].value&255; local k=string.format('%04x %d',cpu.state["PC"].value,s:read_u8(0x1c00)&3)
      -- callers: return addresses found on the stack
      for i=1,12,1 do if sp+i+1<256 then k=k..string.format(' %02x',s:read_u8(0x100+sp+i)) end end
      h[#h+1]=k end
    if n==b then local f=io.open((os.getenv('OUTDIR') or '/tmp/rt78')..'/prof.txt','w'); f:write(table.concat(h,'\n')); f:close(); n=n+1 end
  end end)
coroutine.resume(co)
dofile(os.getenv('PLAYLUA'))
