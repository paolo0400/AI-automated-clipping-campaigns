---
name: post-tiktok
description: Upload and post (or schedule) finished campaign clips to the user's TikTok trading or gaming account through Claude in Chrome, with the caption and real @mentions from the clip's .txt. Use when the user asks to post or schedule clips, or for the morning scheduling run.
---

# Post clips to TikTok

## Accounts: only these two, ever

`TRADING_ACCOUNT` and `GAMING_ACCOUNT` in `~/.clip-campaigns.env`. Each is signed in to a
different Chrome (TikTok allows one account per browser): `TRADING_BROWSER` / `GAMING_BROWSER`
say which computer (`mac` or `pc`). Never post to, open, or change any other account, and never
change profile names, bios or pictures.

Load the Chrome tools in one call (`list_connected_browsers`, `select_browser`, `tabs_context_mcp`,
`tabs_create_mcp`, `navigate`, `computer`, `find`, `read_page`, `javascript_tool`, `file_upload`),
then `list_connected_browsers` and `select_browser` the right one (the PC shows as Windows).

## Before every post: confirm the account

Open `https://www.tiktok.com/tiktokstudio/upload`, open the avatar menu and read the profile link
(`a[href*="/@"]`). If it isn't the account this clip belongs to, stop.

## Post

1. **File**: find the hidden `input[type=file]` and `file_upload` the .mp4. The limit is 10 MB; if a
   clip is bigger, make a copy that fits:
   `ffmpeg -i in.mp4 -c:v libx264 -b:v <kbps>k -maxrate <kbps>k -bufsize <2x>k -c:a aac -b:a 128k out.mp4`
   (kbps = 76000 / clip seconds - 128, which lands near 9.5 MB). On the PC's Chrome the file must be on the PC: copy it to
   `WORKER_DESKTOP` first.
2. **Caption**: click the Description box, select all (cmd+a on Mac, ctrl+a on PC), Delete, then
   type line 2 of the clip's .txt. For each @mention: type it, wait for the suggestion list, click
   the right account (verified badge / follower count), then keep typing. Escape closes lists.
   After typing, read the box back: every required @tag and hashtag must be there.
3. **Settings**: Who can see = Everyone. When to post = Now, or Schedule with a time.
4. Click **Post** (or **Schedule**). New posts sit in "Content under review" (Only me) for a few
   minutes, sometimes longer, before going public.

## Scheduling a day

- About 3 posts per account per day, spaced 3-5 hours apart (e.g. 09:00, 13:00, 18:00 local).
  New accounts: don't burst-post.
- Mix campaigns; never post the same clip twice; check `campaigns.md` (skip closed campaigns,
  skip clips already in the posted log).
- Record each scheduled post (clip, account, time, campaign) in the posted table in
  `campaigns.md`, so the submit runs know what to expect.

## After posting

The post must be submitted to its campaign within 30 minutes of going live: use the
`submit-clips` skill.
