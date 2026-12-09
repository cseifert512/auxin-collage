#!/usr/bin/env bash
# Run Blender jobs one at a time, each only when the heavy lock is free and at least MIN_GB of memory is free.
#   bash collage/cine/run_chunks.sh film 1 580 40 [samples] [res]     the-build in chunks of 40 frames
#   bash collage/cine/run_chunks.sh once <script.py> -- <args...>      one Blender run, gated the same way
# Each Blender run takes the lock itself (scene.py's take_lock) and releases it when it ends, so other sessions get
# turns between chunks. Stops if drive C: falls under 3 GB free.
set -u
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
TOP=/c/dev/BOWER/Auxin-collage
MIN_GB=${MIN_GB:-2}  # 2 GB for the salt flat; use MIN_GB=3 for the garden
LOG=$TOP/collage/out/cine/chunks.log

free_gb() { powershell -NoProfile -Command "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,2)" | tr -d '\r'; }
disk_gb() { df -BG /c | awk 'NR==2{gsub("G","",$4); print $4}'; }

gate() {
  # wait for the lock, take it, and only then look at memory; short of memory: give it back, wait a minute, try again
  local waited=0
  while :; do
    if [ -f "$TOP/.heavy.lock" ]; then
      if [ $((waited % 120)) -eq 0 ]; then echo "$(date +%T) waiting (lock: $(cat "$TOP/.heavy.lock"))" | tee -a "$LOG"; fi
      sleep 5; waited=$((waited + 5)); continue
    fi
    if ( set -o noclobber; echo "cine (run_chunks $$)" > "$TOP/.heavy.lock" ) 2>/dev/null; then
      local f; f=$(free_gb)
      if awk "BEGIN{exit !($f < $MIN_GB)}"; then
        echo "$(date +%T) holding the lock but only $f GB free (want $MIN_GB): giving it back for a minute" | tee -a "$LOG"
        release; sleep 60; waited=$((waited + 60)); continue
      fi
      echo "$(date +%T) lock taken, $f GB free" | tee -a "$LOG"
      break
    fi
    sleep 3
  done
  if [ "$(disk_gb)" -lt 3 ]; then echo "$(date +%T) STOP: drive C under 3 GB free" | tee -a "$LOG"; release; exit 2; fi
  export CINE_LOCK_HELD=1
}

release() {
  if [ -f "$TOP/.heavy.lock" ] && grep -q "run_chunks $$" "$TOP/.heavy.lock"; then rm -f "$TOP/.heavy.lock"; fi
}
trap release EXIT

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
    release
    sleep 35  # lock manners: let another session take the lock before the next chunk
  done
  echo "$(date +%T) FILM CHUNKS DONE" | tee -a "$LOG"
elif [ "$1" = "node" ]; then
  shift
  gate
  (cd "$TOP" && node "$@") 2>&1 | tail -30 | tee -a "$LOG"
  release
  sleep 35
elif [ "$1" = "once" ]; then
  shift; script=$1; shift
  gate
  "$BL" --background --factory-startup --python "$TOP/$script" "$@" lock_wait=86400 2>&1 | grep -E --line-buffered "CINE|Traceback|Error:" | tee -a "$LOG"
  release
  sleep 35
fi
