#!/bin/sh
# Uploads everything in final-outputs/ to github.com/cseifert512/auxin-collage.
# final-outputs has its own small git history, kept beside the folder, apart from the Auxin branch this folder sits in.
# Use: sh final-outputs/upload.sh "what changed"
G=/c/dev/BOWER/.auxin-collage-outputs.git; W=/c/dev/BOWER/Auxin-collage
cd "$W" || exit 1
git --git-dir=$G --work-tree=$W add final-outputs || exit 1
git --git-dir=$G --work-tree=$W commit -q -m "${1:-Reels: update}" || exit 1
git --git-dir=$G --work-tree=$W push -q origin main && git --git-dir=$G --work-tree=$W log --oneline -1
