---
name: worker-setup
description: Set up or repair the Windows GPU worker that downloads, transcribes and renders clips - SSH key access from the Mac, the clipper engine with this plugin's patches, and detached jobs - and fix common connection problems. Use when connecting a new Mac or PC, when SSH to the worker fails, or after reinstalling the clipper engine.
---

# Windows worker setup

## On the PC (the user runs these; they need admin PowerShell)

1. OpenSSH server: Settings > System > Optional features > add "OpenSSH Server", then
   `Start-Service sshd; Set-Service sshd -StartupType Automatic`.
2. Never sleep: `powercfg /change standby-timeout-ac 0` (the screen may still turn off).
3. NVIDIA driver, `winget install Gyan.FFmpeg astral-sh.uv Git.Git`, then
   `git clone https://github.com/gouthamk16/clipper C:\Users\<you>\clipper` and
   `cd C:\Users\<you>\clipper; uv run clipper doctor`.

## SSH key from the Mac

On the Mac: `ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519` (if there's no key), then show the
user the public key line (`cat ~/.ssh/id_ed25519.pub`). For an **admin** Windows account the key
must go in `C:\ProgramData\ssh\administrators_authorized_keys` (not the user's .ssh folder).
Give the user these lines for admin PowerShell, one per block:

    Add-Content -Path C:\ProgramData\ssh\administrators_authorized_keys -Value '<the public key line>'
    icacls C:\ProgramData\ssh\administrators_authorized_keys /inheritance:r /grant "Administrators:F" /grant "SYSTEM:F"

Test: `ssh -o BatchMode=yes <user>@<pc-ip> "echo ok"`. Then fill in `~/.clip-campaigns.env`.

## Install the engine patches

    S=$(dirname "$(find ~/.claude/plugins ~/Desktop -path '*clip*campaigns*/scripts/evolve.py' 2>/dev/null | head -1)")
    zsh $S/apply_patches.sh

They replace `render.py`, `handoff.py`, `ingest.py` in the clipper checkout (built on clipper
0.1.0; originals are saved in `clipper/_orig`). What they fix and add: see `docs/lessons.md`.
If clipper is updated upstream, re-check that the patched files still match its other modules
before applying them.

## Running jobs

Always run long work detached with a log (`sh $S/worker.sh run NAME "cmd" ...`), never in a
plain SSH session: the connection can drop and kill the job. If `wmic` is missing on a newer
Windows, start the .bat with
`powershell -NoProfile -Command "Start-Process cmd -ArgumentList '/c <bat>' -WindowStyle Hidden"`.

## Common problems

| Symptom | Fix |
|---|---|
| "No route to host" / "host unreachable" from a Mac | macOS Local Network privacy: System Settings > Privacy & Security > Local Network > allow the Claude app (and Terminal) |
| Connection timed out | the Mac isn't on the home network, or the PC is asleep/off |
| Asks for a password | wrong user name (use the Windows account name), or the key went in the wrong file for an admin account |
| A pasted command fails with "no files or directories specified" / "must specify one of -c -r -t -u -x" | the chat or notes app turned `-` into a long dash; have Claude run the command instead of pasting it |
| Paths break inside SSH commands | use forward slashes (`C:/Users/...`); backslashes get eaten by the shell |
| Windows Desktop "missing" files | the Desktop is often `C:\Users\<you>\OneDrive\Desktop` |
| A YouTube download stalls at 0 bytes | already fixed in the patched `ingest.py` (prefers non-HLS formats, retries) |
