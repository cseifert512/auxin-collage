#!/bin/sh
# Uploads everything in final-outputs/ like upload.sh, but one film at a time, for a slow connection
# (GitHub gives up on a push that takes too long, so one big push of many films fails where small ones pass).
# Order: small files first (README, posters, credits, removals), then the single passes smallest first,
# then the -x3 copies smallest first. Stops at the first film that will not go after four tries;
# run it again to carry on from there.
# Use: sh final-outputs/upload-slow.sh
G=/c/dev/BOWER/.auxin-collage-outputs.git; W=/c/dev/BOWER/Auxin-collage
cd "$W" || exit 1
g() { git --git-dir=$G --work-tree=$W "$@"; }

push() {
  for try in 1 2 3 4; do
    g push -q origin main 2>/dev/null && return 0
    echo "  push failed (try $try), waiting"; sleep 15
  done
  return 1
}

# anything committed earlier but never pushed goes first
if [ -n "$(g log origin/main..main --oneline)" ]; then
  echo "pushing what was already committed"; push || { echo "STOPPED: earlier commits will not go"; exit 1; }
fi

# 1. everything that is not a film
g add -A -- final-outputs
g reset -q -- 'final-outputs/*.mp4' 2>/dev/null
g ls-files --deleted -- final-outputs | while read -r f; do g rm -q --cached -- "$f"; done
if ! g diff --cached --quiet; then
  g commit -q -m "Reels: notes, posters, credits" && push || { echo "STOPPED at the small files"; exit 1; }
  echo "small files up"
fi

# 2. films, single passes first, then -x3, each smallest first
list() { g ls-files --others --modified --exclude-standard -- 'final-outputs/*.mp4' | sort -u; }
for kind in single x3; do
  list | while read -r f; do
    case "$f" in *-x3.mp4) k=x3;; *) k=single;; esac
    [ "$k" = "$kind" ] && echo "$(wc -c < "$f") $f"
  done | sort -n | while read -r size f; do
    g add -- "$f" && g commit -q -m "Reel: $(basename "$f")" || continue
    if push; then echo "up: $f ($((size/1000000)) MB)"; else echo "STOPPED at $f"; exit 1; fi
  done || exit 1
done
g status -sb | head -1
