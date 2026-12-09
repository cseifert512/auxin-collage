#!/usr/bin/env bash
# Run Blender jobs one at a time, each only when the heavy lock is free and at least MIN_GB of memory is free.
#   bash collage/cine/run_chunks.sh film 1 580 40 [samples] [res]     the-build in chunks of 40 frames
#   bash collage/cine/run_chunks.sh once <script.py> -- <args...>      one Blender run, gated the same way
# Each Blender run takes the lock itself (scene.py's take_lock) and releases it when it ends, so other sessions get
# turns between chunks. Stops if drive C: falls under 3 GB free.
set -u
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
TOP=/c/dev/BOWER/Auxin-collage
MIN_GB=${MIN_GB:-3}
LOG=$TOP/collage/out/cine/chunks.log

free_gb() { powershell -NoProfile -Command "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,2)" | tr -d '\r'; }
disk_gb() { df -BG /c | awk 'NR==2{gsub("G","",$4); print $4}'; }

gate() {
  local waited=0
  while :; do
    local f; f=$(free_gb)
    if [ -f "$TOP/.heavy.lock" ]; then reason="lock: $(cat "$TOP/.heavy.lock"), memory $f GB free";
    elif awk "BEGIN{exit !($f < $MIN_GB)}"; then reason="memory: $f GB free";
    else break; fi
    if [ $((waited % 120)) -eq 0 ]; then echo "$(date +%T) waiting ($reason)" | tee -a "$LOG"; fi
    sleep 10; waited=$((waited + 10))
  done
  if [ "$(disk_gb)" -lt 3 ]; then echo "$(date +%T) STOP: drive C under 3 GB free" | tee -a "$LOG"; exit 2; fi
}

if [ "$1" = "film" ]; then
  a=$2; b=$3; n=$4; spp=${5:-16}; res=${6:-720x1280}
  for ((s = a; s <= b; s += n)); do
    e=$((s + n - 1)); [ $e -gt $b ] && e=$b
    missing=0
    for ((f = s; f <= e; f++)); do [ -f "$TOP/collage/out/cine/the-build/frames/f$(printf %04d $f).jpg" ] || missing=1; done
    [ $missing -eq 0 ] && continue
    gate
    echo "$(date +%T) chunk $s-$e" | tee -a "$LOG"
    "$BL" --background --factory-startup --python "$TOP/collage/cine/film.py" -- frames=$s-$e samples=$spp res=$res lock_wait=86400 2>&1 \
      | grep -E --line-buffered "CINE|Traceback|Error:" | tee -a "$LOG"
    sleep 35  # lock manners: let another session take the lock before the next chunk
  done
  echo "$(date +%T) FILM CHUNKS DONE" | tee -a "$LOG"
elif [ "$1" = "node" ]; then
  shift
  gate
  (cd "$TOP" && node "$@") 2>&1 | tail -30 | tee -a "$LOG"
  sleep 35
elif [ "$1" = "once" ]; then
  shift; script=$1; shift
  gate
  "$BL" --background --factory-startup --python "$TOP/$script" "$@" lock_wait=86400 2>&1 | grep -E --line-buffered "CINE|Traceback|Error:" | tee -a "$LOG"
  sleep 35
fi
