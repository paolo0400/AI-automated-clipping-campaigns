#!/bin/zsh
# Copy the patched clipper engine files to the Windows worker (backs up the originals first).
# The patches are full files built on clipper 0.1.0 (github.com/gouthamk16/clipper, MIT).
set -eu
CFG="${CLIP_CAMPAIGNS_CONFIG:-$HOME/.clip-campaigns.env}"
source "$CFG"
HERE="${0:A:h}/../engine-patches"
DEST="$WORKER_CLIPPER/clipper"
ssh "$WORKER" "cmd /c if not exist \"$DEST/_orig\" mkdir \"$DEST/_orig\" & copy /Y \"$DEST\\render.py\" \"$DEST\\_orig\\\" & copy /Y \"$DEST\\handoff.py\" \"$DEST\\_orig\\\" & copy /Y \"$DEST\\ingest.py\" \"$DEST\\_orig\\\"" >/dev/null
scp -q "$HERE/render.py" "$HERE/handoff.py" "$HERE/ingest.py" "$WORKER:$DEST/"
ssh "$WORKER" "cd /d $WORKER_CLIPPER && uv run clipper doctor" | tail -15
echo "Patched engine installed on $WORKER (originals in $DEST/_orig)"
