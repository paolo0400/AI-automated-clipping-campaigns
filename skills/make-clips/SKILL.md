---
name: make-clips
description: Make campaign-ready vertical TikTok clips on the Windows GPU worker with the patched clipper engine, then write a posting .txt for each clip (caption with every required tag first) and log its style genes. Use when the user wants new clips for a campaign, a batch for the week, or a re-render of a clip with a problem.
---

# Make campaign clips

Needs: the `clipper` plugin (github.com/gouthamk16/clipper) for the `clipper:find` skill, the
Windows worker set up with the patched engine (see the `worker-setup` skill), and
`~/.clip-campaigns.env` filled in. Find this plugin's scripts with:

    S=$(dirname "$(find ~/.claude/plugins ~/Desktop -path '*clip*campaigns*/scripts/evolve.py' 2>/dev/null | head -1)")
    source ~/.clip-campaigns.env

Read `<CLIPS_DIR>/campaigns.md` first: the clips must meet the campaign's must-haves.

## 1. Footage

- Campaigns that supply footage (Tradever, SourJacks): only use their files. Drive folders:
  download on the worker with `curl.exe -sS -L -o name.mp4 "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t"`.
- Streamer campaigns: the streamer's own VODs/YouTube uploads from the campaign's reference
  links, or `clipper:find` for this month's fastest-growing streams. Keep the streamer as the main
  focus. Prefer moments with their facecam visible.

## 2. Prepare (on the worker)

    sh $S/worker.sh run kai_prep "uv run clipper prepare <url|file|list.txt> -o $WORKER_CAMPAIGNS/<campaign>"
    sh $S/worker.sh log kai_prep

This downloads, transcribes (Whisper large-v3 on the GPU) and writes, per video,
`<campaign>/<video>/transcript.txt` with numbered sentences and hotspots marked `(replayed)`,
`(comments)`, `(loud)`. A list.txt holds one URL or file per line. A video with no speech can make
prepare fail: prepare videos one at a time if a list fails.

## 3. Pick moments (cheaply)

Don't read whole transcripts. Copy transcript.txt to the Mac and read windows around hotspots:

    sh $S/r.sh transcript.txt 40 60 120 135

A good pick: a hook in the first 1-2 seconds (a number, a bold claim, a reaction), one idea, a
payoff or punchline at the end, 15-35 s (gameplay can be shorter). Skip slurs and sexual
content, never show the streamer negatively, and keep the brand's message accurate.

Score each pick with the rubric (1-5 each): `hook`, `emotion`, `payoff`, `ending`, plus
`first_value_s` (seconds until the viewer gets something). Keep totals of 11+.

## 4. Style genes

Get one style per clip from the experiment (it varies 2 genes from the best style so far):

    python3 $S/evolve.py next 6

Then add any layout keys the footage needs. All `style` keys the engine reads:

| Key | Values | What it does |
|---|---|---|
| cap_size, cap_color, cap_group, cap_case | 72-100; ASS BGR hex (00E5FF yellow, 66FF00 green, 3C3CFF red, FFFFFF white); words per line 1-3; upper/title | captions |
| cap_y, hook_y | px from bottom / top | caption and hook position |
| hook_size, hook_box, hook_secs | 56-76; true/false; 2.5-5 | the on-screen hook card |
| zoom, gap, max_static | 1.06-1.18; 0.4-1.0 s; 2-4 s | punch-in level, pauses longer than gap are cut, longest stretch without a zoom flip |
| num_callout | true/false | numbers and $ amounts in captions pop in green |
| censor | true/false | strong swears masked in captions (default on) |
| layout | auto, split, blur | split = facecam on top, gameplay below |
| cam_rect, game_rect | [x, y, w, h] in source px | where the facecam is; which part of the game to show below |
| cam_h, cam_zoom | px, zoom | facecam panel height and auto-crop zoom |
| filler, filler_y, filler_start | path, 0-1, s | a second video under the facecam (e.g. satisfying gameplay) |
| logo, logo_w, logo_y | path on the worker, px, px | small brand logo top-right (Tradever requires it) |

For a split layout, grab a frame on the worker and measure the facecam box before rendering.

## 5. Write picks.json

Each pick: `name`, `start`/`end` (sentence numbers from transcript.txt), optional
`start_s`/`end_s` (exact seconds, override the sentences), `hook`, `title`, `description`,
`hashtags`, `hook_type`, `first_frame`, `rubric`, `style`. Example: `templates/picks.example.json`.
Put it at `<campaign>/<video>/picks.json`, or anywhere and pass `--picks`.

## 6. Render

    sh $S/worker.sh run kai_render "uv run clipper render <same source> -o $WORKER_CAMPAIGNS/<campaign> [--picks <file>] [--keep-pauses] --max-mb 9.5"

`--keep-pauses` for gameplay (silences are the action). `--max-mb 9.5` keeps each clip under the
10 MB browser upload limit. Output: `<campaign>/<video>/clips/01.mp4 ...` at 1080x1920, 30 fps.

## 7. Check, then copy to the Mac

    sh $S/worker.sh pull $WORKER_CAMPAIGNS/<campaign>/<video>/clips "/tmp/check"

For each clip: `ffprobe` shows 30 fps and audio + video the same length;
`ffmpeg -v error -i clip.mp4 -f null -` prints nothing; size under 10 MB; look at 2-3 frames
(first second, middle, last second): face in frame, captions readable, no frozen frames.

Rename by campaign (`kai_07.mp4`, `s9_10.mp4`) into `<CLIPS_DIR>/GTA/<Campaign>/` or
`<CLIPS_DIR>/Trading/<Campaign>/`.

## 8. Posting files + experiment log

Write a batch file (see `templates/batch.example.json`) with the campaign's required items, then:

    python3 $S/mkposts.py batch.json
    python3 $S/evolve.py log batch.rows.json

Each clip gets a `.txt` whose line 2 is the whole caption (title, description, required @tags
and hashtags). Tell the user how many clips are ready, for which campaigns, and anything to check
by eye (for example "make sure it's Dylan on camera").
