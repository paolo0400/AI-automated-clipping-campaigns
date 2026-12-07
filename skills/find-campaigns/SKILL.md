---
name: find-campaigns
description: Find, vet and join paid clipping campaigns on Content Rewards (Whop) that fit a general trading/finance page or a general gaming page, and record their requirements. Use when the user asks for new campaigns, wants to check which campaigns are still open, or a campaign's rules change.
---

# Find and join campaigns

Content Rewards (contentrewards.com) is signed in to the Claude app's **built-in browser**
(the browser pane). Use that browser for everything here. Never type passwords: if it's signed
out, ask the user to sign in in the pane.

## 1. Search

Open `https://www.contentrewards.com/c/discover` and look through **Clipping** campaigns for the
user's two niches (trading/finance/prop firms; GTA/gaming/streamers). For each one, open the
campaign page and read: pay (per 1K views or pool), budget left, platforms, the rules text, and
any linked rules doc or brief (`get_page_text` is cheaper than screenshots).

## 2. Vet: the one-page rule

The user runs exactly **one trading account and one gaming account**, and every campaign must
work on them. **Skip** any campaign that needs:
- a dedicated or new account, or a username / display name / profile picture change,
- the campaign's link in the bio,
- anything else that would make the page "belong" to one brand.

Also skip campaigns whose rules are unclear about this; mention them to the user instead.
Previously skipped for this reason: PB Blake, Leveraged, Alpha Futures, TDCTRADES.

Prefer: per-1K pay on TikTok, budget left, footage that's easy to get (public YouTube/Twitch
VODs, or a Drive folder the brand provides), requirements a caption or overlay can meet.

## 3. Join

Joining is an account action: tell the user which campaigns you picked and why, and join after
they agree (one yes can cover a listed batch). Click **Join** on the campaign page.

## 4. Record the must-haves

Add a row to `<CLIPS_DIR>/campaigns.md` (template: `templates/campaigns.example.md` in this
plugin): account, name, link, pay, every must-have (required @tags, hashtags, words in the
caption/overlay, disclosure like #ad or "Sponsored", layout rules, logo, who must be the main
focus, how long posts must stay up, audience rules), and status.

Watch for:
- **@tags**: when posting, the tag must be picked from TikTok's suggestion list so it becomes a
  real mention (e.g. @S9trades: pick the verified account).
- **Footage restrictions**: "only our footage" means only the brand's files, nothing else.
- **Logos**: download the brand's logo into the campaign's work folder on the worker.
- **30-minute rule**: every campaign so far requires submitting within 30 minutes of posting.

## 5. Keep it current

When a campaign page shows **"Submissions closed"**, set its status to closed, and don't post the
remaining clips for it (they can't earn from that campaign any more). Tell the user which clips
that strands.
