#!/bin/bash
# play.sh rom.a78 seconds prefix : plays by itself (see play.lua)
H="$(cd "$(dirname "$0")" && pwd)"; export SYMS="${OUTDIR:-/tmp/rt78}/syms.lua"; mkdir -p "$(dirname "$SYMS")"
python3 - "$H" > "$SYMS" <<'P'
import json,sys,re
sys.path.insert(0,sys.argv[1]+'/../tool')
import gamecode
s=json.load(open(sys.argv[1]+'/../tool/engine.json'))['symbols']
for a in (0x1190,0x58ec,0x338b,0x0236,0x024c,0x200,0x201,0x202,0x281d,0x33,0x3079,0x2819,0x281a,0x2820,0x221,0x5dae):s['g%04x'%a if a!=0x33 else 'g33']=gamecode.amap(a)
s['zx'],s['zy']=gamecode.zp(0x25),gamecode.zp(0x2b)
print('return {'+','.join('%s=%d'%(k,v) for k,v in s.items() if re.match(r'^\w+$',k) and k!='end')+'}')
P
LUA=${LUA:-play.lua} exec "$H/run.sh" "$@"
