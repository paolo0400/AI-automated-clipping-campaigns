# Clip Campaigns: AI-automated TikTok clipping for paid campaigns

A Claude Code plugin that runs paid clipping campaigns on
[Content Rewards](https://contentrewards.com) end to end. Claude finds campaigns that fit your
pages and makes vertical clips on a Windows GPU worker. Each clip gets a ready-to-paste caption
with every required tag. Claude then posts the clips to your trading and gaming TikTok accounts
and submits each post within the campaign's 30-minute window. A style experiment learns which
caption and edit style gets the most views.

```
campaign ──► footage ──► prepare (download + Whisper, on the PC GPU) ──► pick moments + style genes
   │                                                                          │
   └─ must-haves ──► posting .txt ◄── check (30 fps, sync, <10 MB) ◄── render (patched clipper)
                         │
                         ▼
          TikTok (Claude in Chrome) ──► Content Rewards submit (<30 min) ──► stats ──► better style
```

## What's inside

| | |
|---|---|
| `skills/` | Seven skills Claude follows: `find-campaigns`, `make-clips`, `post-tiktok`, `submit-clips`, `style-evolution`, `autopilot`, `worker-setup` |
| `engine-patches/` | Patched files for the [clipper](https://github.com/gouthamk16/clipper) engine: no freezes or audio dropouts, a steady start, 30 fps, punch-in zooms, facecam-over-gameplay layout, style genes, number callouts, swear masking, logo overlay, reliable downloads |
| `scripts/` | `worker.sh` (detached jobs on the PC), `watch_tiktok.sh` (new-post watcher), `mkposts.py` (posting files), `evolve.py` (style experiment), `r.sh` (read transcript windows), `apply_patches.sh` |
| `templates/` | `campaigns.example.md` (campaigns and their must-haves), `picks.example.json`, `batch.example.json` |
| `docs/lessons.md` | Every problem we hit and how it was fixed |
| `CLAUDE.md` | The rules Claude follows |

## Two computers

- **An always-on Mac** (a Mac mini works well) is the brain. It runs the Claude app, Chrome
  signed in to the **trading** TikTok account, and Content Rewards in Claude's built-in browser.
- **A Windows PC with an NVIDIA GPU** is the worker. It downloads, transcribes and renders over
  SSH, and its Chrome is signed in to the **gaming** account (TikTok allows one account per browser).

## Setup

### On the Mac
1. Install the Claude desktop app and Chrome with the **Claude in Chrome** extension. Sign in to
   TikTok (trading account) in that Chrome, and to contentrewards.com in the Claude app's browser pane.
2. Keep it awake: System Settings > Energy > "Prevent automatic sleeping when the display is off".
3. `brew install ffmpeg yt-dlp`
4. Install the plugins in Claude Code:
   ```
   /plugin marketplace add gouthamk16/clipper
   /plugin install clipper@clipper
   /plugin marketplace add paolo0400/AI-automated-clipping-campaigns
   /plugin install clip-campaigns@clip-campaigns
   ```
5. Copy `config.env.example` to `~/.clip-campaigns.env` and fill in your two account names, the
   PC's address and folders, and where clips should go.
6. Copy `templates/campaigns.example.md` to `<CLIPS_DIR>/campaigns.md` and edit it to your campaigns.

### On the Windows PC
Ask Claude: *"Set up my Windows worker"* (the `worker-setup` skill). You'll install OpenSSH,
ffmpeg, uv and clipper, turn off sleep, add the Mac's SSH key, and Claude installs the engine
patches. Sign in to TikTok (gaming account) in the PC's Chrome with Claude in Chrome.

## Using it

Talk to Claude on the Mac:

- *"Find new GTA and trading campaigns"*
- *"Make 6 clips for the Lacy campaign"*
- *"Schedule today's posts"*
- *"Submit the post that just went up"*
- *"Track the clips"* (style experiment report)
- *"Set up the daily automation"* (scheduled tasks: morning scheduling, submit runs after each
  post, new clips every 3 days, weekly campaign check)

## Rules it follows

Only your two accounts, only campaigns that work on a general page (no dedicated accounts,
profile changes or bio links), every required tag in every caption, submission within 30 minutes,
no slurs or sexual content, and it never types passwords or changes system settings. See `CLAUDE.md`.

## Credits and license

Engine patches modify [clipper](https://github.com/gouthamk16/clipper) by gouthamk16 (MIT,
`engine-patches/LICENSE-clipper`). Everything else: MIT, see `LICENSE`.

Follow each platform's terms and each campaign's rules. Only clip footage a campaign allows.
