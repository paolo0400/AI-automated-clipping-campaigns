---
name: autopilot
description: Set up and run the daily clipping routine on the always-on Mac with Claude's scheduled tasks - schedule the day's posts in the morning, submit each post within 30 minutes, and make new clips every few days - while keeping Claude usage low. Use when the user asks to automate the campaigns or to change the routine.
---

# Daily autopilot

The always-on Mac (Mac mini) is the brain: Claude app, the trading account's Chrome, the
watcher and the Content Rewards submissions. The Windows PC renders and holds the gaming
account's Chrome. Both must never sleep (the user sets that; don't change system settings).

## The routine (scheduled tasks in the Claude app)

Create them with the scheduled-tasks tools. Each run is a **fresh, short session**, so each
prompt must say exactly what to do and point to this plugin's skills.

1. **Morning, 08:00 - schedule the day.** "Use clip-campaigns:post-tiktok. From
   `<CLIPS_DIR>`, pick up to 3 unposted clips per account (skip closed campaigns in campaigns.md and
   clips in its posted table), schedule them in TikTok Studio at 09:00, 13:00 and 18:00, and record
   them in campaigns.md."
2. **Submit runs, 09:10, 13:10, 18:10 (and 21:10 if the user posts at night).**
   "Use clip-campaigns:submit-clips. List the latest posts on both accounts with yt-dlp; submit any
   post from the last 30 minutes that isn't in campaigns.md's posted table."
   Run them 10 minutes after each scheduled time: scheduled posts go live on time, and this leaves
   20 minutes of the window. Prefer these fixed runs over a watcher running all day: a watcher
   wakes Claude for every post, and a long session costs far more than a short new one.
3. **Every 3 days, 11:00 - new clips + tracking.** "Use clip-campaigns:style-evolution (track),
   then clip-campaigns:make-clips: make about 6 clips per account for the open campaigns with the
   fewest unposted clips left."
4. **Weekly - campaigns.** "Use clip-campaigns:find-campaigns: check each campaign in
   campaigns.md for 'Submissions closed' or rule changes; list (don't join) new campaigns that fit."

## Keeping usage low

- Short scheduled sessions, not one long session. Hand state over in files (`campaigns.md`, the
  .txt files, `experiments.csv`), never in conversation memory.
- Read pages as text (`get_page_text`, `find`) and screenshot only to check a dialog.
- Read transcripts in small windows (`r.sh`), never whole.
- Let the worker do heavy work in detached jobs (`worker.sh run`), check the log once at the end.
- Don't re-verify what a check already proved (e.g. Content Rewards' three green checks).

## Only one machine watches

If another computer (an old laptop) also watches or submits, turn it off there: double runs
waste usage. Content Rewards refuses a second submission of the same post, so nothing breaks,
but each wasted run still costs a session.
