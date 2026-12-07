# What we learned (and what the engine patches fix)

Built over the first week of running the campaigns (November 2026). The patched files in
`engine-patches/` replace three files of clipper 0.1.0 (github.com/gouthamk16/clipper, MIT).

## Video and audio

| Problem seen in posted clips | Cause | Fix (in `render.py` unless noted) |
|---|---|---|
| Clips froze halfway or the audio dropped out | ffmpeg 8's `aselect` filter mis-handles many segments | audio is cut with `atrim` + `concat`, like the video |
| "Laggy" first 1-3 seconds | several things at once: jump cuts right at the start, loudnorm's dynamic mode ramping the volume up, the face crop jittering, a few sources freezing at the start | no pause is cut in the first 3.5 s unless it's longer than 1.2 s (`OPEN`, `OPEN_GAP`); loudness is measured in a first pass, then a fixed gain + `alimiter` (steady from frame one); the crop only moves to a new face after 6 samples and 3 s (`hold()`); bad sources trimmed |
| Choppy playback on phones | high frame rate sources | output is always 30 fps, keyframe every 2 s (`-r 30 -g 60`) |
| Last word cut off | Whisper's word end times run early | 0.6 s tail after the last word, stopped before the next word starts, 0.3 s audio fade (`END_PAD`, `END_GAP`, `FADE`) |
| Long static stretches | nothing changes on screen for 5+ s | punch-in zooms alternate at jump cuts and new phrases (`ZOOM`, `CUT_GAP`, `BEAT_GAP`, `FIRST_BEAT`), and no stretch longer than `max_static` (3 s) goes without a zoom flip, placed on a word start |
| YouTube download stuck at 0 bytes | the HLS-only 1080p format (f616) stalls | `ingest.py` prefers plain HTTPS formats, 30 s socket timeout, 10 retries |
| `prepare` crashed on a clip with no speech | empty transcript | prepare videos one at a time when a list fails |

## Layout and captions

- **Split layout** for streams: facecam on top, gameplay below. The facecam box is detected
  automatically (`cam_box`) or set by hand (`cam_rect`); `game_rect` picks the part of the game to
  show; `filler` puts a second video under the facecam instead.
- **Style genes** drive the captions and the hook card (size, colour, words per line, case, hook
  size/box/time, zoom, pause cutting), so the style experiment can vary them per clip
  (`handoff.py` passes each pick's `style` and exact `start_s`/`end_s` through).
- **Number callouts**: numbers and $ amounts flash green in captions (trading clips).
- **Swear masking** in captions (the audio is untouched), on by default (`censor`).
- **Logo overlay**: a small brand logo top-right for campaigns that require one (`logo`).

## Posting and submitting

- Put the full caption, with every required @tag and hashtag, on line 2 of the clip's .txt.
  Posts that missed a required tag had to be edited after posting.
- @mentions only count if picked from TikTok's suggestion list.
- TikTok Studio's web upload limit is 10 MB: render with `--max-mb 9.5`.
- One TikTok account per Chrome: the trading account lives in one computer's Chrome and the
  gaming account in the other's.
- Content Rewards checks three things on submit: linked account, not already submitted, posted
  within 30 minutes. "Already submitted" after clicking Submit usually means it went through.
- Campaigns can close without notice ("Submissions closed"): check before posting their clips.

## Running it

- Long jobs on the PC run detached with a log; SSH sessions drop.
- A sleeping laptop finds posts too late; the always-on Mac mini does the watching.
- Scheduled short sessions cost far less than one long session that wakes for every event.
