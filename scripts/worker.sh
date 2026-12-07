#!/bin/zsh
# Run long jobs on the Windows worker without keeping an SSH session open.
#
#   worker.sh run  NAME "uv run clipper prepare <url> -o C:/.../campaigns/x" ["next command" ...]
#   worker.sh log  NAME            # last lines of the job's log (START / STEP <n> <exit> / DONE)
#   worker.sh pull REMOTE_DIR LOCAL_DIR   # copy a folder of finished clips to the Mac
#
# "run" writes NAME.bat locally (so no command is mangled by SSH quoting: paths with spaces,
# <=, ^ and backslashes all survive), copies it to WORKER_CAMPAIGNS, and starts it detached with
# wmic, so it keeps going if the SSH connection or the Mac drops. Every command runs from
# WORKER_CLIPPER. Use forward slashes in Windows paths.
set -eu
CFG="${CLIP_CAMPAIGNS_CONFIG:-$HOME/.clip-campaigns.env}"
source "$CFG"
cmd=$1; shift
case $cmd in
  run)
    name=$1; shift
    bat=$(mktemp -t "$name").bat
    log="$WORKER_CAMPAIGNS/$name.log"
    {
      print -r -- "@echo off"
      print -r -- "cd /d ${WORKER_CLIPPER:gs#/#\\#}"
      print -r -- "echo START %date% %time% > \"$log\""
      i=0
      for c in "$@"; do
        i=$((i+1))
        print -r -- "$c >> \"$log\" 2>&1"
        print -r -- "echo STEP $i %errorlevel% >> \"$log\""
      done
      print -r -- "echo DONE %date% %time% >> \"$log\""
    } | sed 's/$/\r/' > "$bat"
    scp -q "$bat" "$WORKER:$WORKER_CAMPAIGNS/$name.bat"
    ssh "$WORKER" "wmic process call create \"cmd /c ${WORKER_CAMPAIGNS:gs#/#\\#}\\$name.bat\"" | grep -E "ProcessId|ReturnValue" || true
    echo "started $name: log at $log"
    ;;
  log)
    ssh "$WORKER" "powershell -NoProfile -Command \"Get-Content -Tail ${2:-25} '$WORKER_CAMPAIGNS/$1.log'\""
    ;;
  pull)
    # tar over SSH: reliable with Windows OpenSSH, where scp wildcards often fail
    src=$1; parent=${src:h}; leaf=${src:t}
    mkdir -p "$2"
    ssh "$WORKER" "cd /d ${parent:gs#/#\\#} && tar -cf - \"$leaf\"" | tar -xf - -C "$2"
    ls -la "$2/$leaf"
    ;;
  *) echo "usage: worker.sh run|log|pull ..."; exit 2 ;;
esac
