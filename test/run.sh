#!/bin/bash
# run.sh rom.a78 seconds prefix ; env: SCRIPT="frame:keys,..." SNAPS="f1,f2" DUMP=frame ; output in $OUTDIR (default /tmp/rt78)
# keys: U D L R F(button) S(select) -(none)
H="$(cd "$(dirname "$0")" && pwd)"; ROM="$(realpath "$1")"; O="${OUTDIR:-/tmp/rt78}"; mkdir -p "$O/roms/a7800"; cd "$O"
python3 "$H/mkbios.py" roms/a7800/7800.u7
OUT=$3 PATH=$PATH:/usr/games mame a7800 -rompath roms -cart "$ROM" -video none -sound none -nothrottle -seconds_to_run $2 \
  -autoboot_script "$H/${LUA:-snap.lua}" -autoboot_delay 0 -snapshot_directory "$O" $MAMEOPT -skip_gameinfo -nvram_directory nv -cfg_directory cfg 2>&1 | grep -v 'NEEDS REDUMP\|WRONG\|EXPECTED\|FOUND'
