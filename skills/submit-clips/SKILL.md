---
name: submit-clips
description: Watch the two TikTok accounts for new posts and submit each one to its Content Rewards campaign within 30 minutes of going live. Use after posting, for scheduled submit runs, or when the user asks to submit a TikTok link.
---

# Submit posts to Content Rewards

Every campaign so far requires submitting within **30 minutes** of the post going live.

## Find new posts

    S=$(dirname "$(find ~/.claude/plugins ~/Desktop -path '*clip*campaigns*/scripts/evolve.py' 2>/dev/null | head -1)")
    source ~/.clip-campaigns.env
    zsh $S/watch_tiktok.sh        # run in the background; it exits when a new post appears

Output: `account|video_id|unix_time|caption`. The post URL is
`https://www.tiktok.com/@<account>/video/<video_id>`. Check the time: if it's already past 30
minutes, still try (the check sometimes counts from when the post went public).

When restarting the watcher, it treats whatever is up as already seen, so after a gap list the
latest posts once by hand:

    $YTDLP --flat-playlist --playlist-end 8 --print "%(id)s %(timestamp)s %(title).60s" https://www.tiktok.com/@<account>

## Match the post to its campaign

Find the clip whose .txt caption matches (`grep -rl "<first words>" "$CLIPS_DIR"`), and read the
full posted caption (`$YTDLP --skip-download --print "%(description)s" <url>`): every required
@tag / hashtag / word must be in it before submitting. If one is missing, tell the user (they can
edit the caption in TikTok) and don't submit yet.

## Submit (built-in browser, where Content Rewards is signed in)

1. Open the campaign page from `campaigns.md`.
2. If it says **Submissions closed**: don't submit; mark the campaign closed in `campaigns.md` and
   tell the user.
3. Click the orange **Submit clip** button on the page (not the hidden one in the header).
4. Click the **Paste a link** field (`find` "Paste a link"), type the post URL, wait ~5 s.
5. Three checks must turn green: posted from a linked account, not already submitted, posted
   within 30 minutes.
   - "This clip is already submitted to this campaign": it's done (another run or the user did
     it). Close with Escape.
   - Not from a linked account: the account isn't linked in Content Rewards; tell the user.
6. Tick "I've read the requirements...", click **Submit clip**, and confirm the
   **Clip submitted** screen. If the form instead flips to "already submitted" after you clicked,
   check the Submissions page: the newest card should be this post.
7. Click **Done**, add the post to the posted table in `campaigns.md`, restart the watcher if this
   computer is the one watching.

Never submit one post to two campaigns.
