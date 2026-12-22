-- logs what the player sends to the POKEY (one line per 1/50 s) and the lines the NMI takes; the rest is play.lua
local m=manager.machine; local s=m.devices[":maincpu"].spaces["program"]
local r={0,0,0,0,0,0,0,0}
LOGP=io.open((os.getenv('OUTDIR') or '/tmp/rt78')..'/pokey.log','w')
local function f(o,d)
  if o==0x458 then LOGP:write('tune\n') return end
  r[o-0x44f]=d
  if o==0x457 then LOGP:write(string.format('%d %02x%02x%02x%02x%02x%02x%02x%02x %d\n',m.screens[":screen"]:frame_number(),r[1],r[2],r[3],r[4],r[5],r[6],r[7],r[8],math.floor(263-m.screens[":screen"]:time_until_pos(0,0)*15720))) LOGP:flush() end
end
KEEPP=s:install_write_tap(0x450,0x458,'pokey',function(o,d,mask) local ok,e=pcall(f,o,d); if not ok then print('TAP',e) end end)
dofile((os.getenv('PLAYLUA')))
