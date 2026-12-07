---
name: style-evolution
description: Run the clip style experiment - give each new clip a variation of the best-performing style, pull TikTok stats for posted clips, score them and move the best style toward what works. Use when the user asks to track clips, see which styles perform, or before rendering a new batch.
---

# Style evolution

Every clip is rendered with style "genes" (caption size/colour/words per line/case, hook
size/box/duration, zoom, pause cutting). New clips are the best style so far with 2 genes changed.
Data: `<CLIPS_DIR>/_experiments/experiments.csv` and `best_style.json`.

    S=$(dirname "$(find ~/.claude/plugins ~/Desktop -path '*clip*campaigns*/scripts/evolve.py' 2>/dev/null | head -1)")

| Command | When |
|---|---|
| `python3 $S/evolve.py next 6` | before writing picks: one style per clip |
| `python3 $S/evolve.py log batch.rows.json` | after `mkposts.py` writes a batch |
| `python3 $S/evolve.py track` | every 2-3 days: pulls views/likes/comments/shares for both accounts, matches posts to clips by caption, scores them, prints averages per gene value, saves the new best style |
| `python3 $S/evolve.py report` | the same report without fetching |

Score = log10(views + 1) + 20 x engagement rate (+ full-watch % / 25 when known). A gene value
needs 2+ clips before it can win. Retention numbers are only in TikTok Studio (Analytics per
post): if the user types `avg_watch_s` and `full_watch_pct` into the CSV, the score uses them.

When reporting, keep it short: the top 3 clips, which gene values lead, and the new best style.
Don't read too much into fewer than ~10 tracked clips per account.
