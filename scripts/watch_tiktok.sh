#!/bin/zsh
# Polls both TikTok profiles once a minute and exits (printing the new posts) as soon as a post
# appears that wasn't there before. Run it in the background; when it exits, submit the post.
#   output line: account|video_id|unix_timestamp|caption
# The first poll after starting records what's already there, so posts made while it was off
# are NOT reported: check the profiles once by hand after restarting it.
set -u
CFG="${CLIP_CAMPAIGNS_CONFIG:-$HOME/.clip-campaigns.env}"
[ -f "$CFG" ] && source "$CFG"
Y="${YTDLP:-yt-dlp}"
ACCTS=(${TRADING_ACCOUNT:-} ${GAMING_ACCOUNT:-})
[ ${#ACCTS[@]} -eq 0 ] && { echo "No accounts: fill in $CFG (see config.env.example)"; exit 2; }
SEEN="${CLIPS_DIR:-$HOME/Desktop/Campaign Clips}/_system/tiktok_seen.txt"
mkdir -p "$(dirname "$SEEN")"; touch "$SEEN"
snap(){ for u in $ACCTS; do $Y --no-warnings --flat-playlist --playlist-end 5 --print "$u|%(id)s|%(timestamp)s|%(title)s" "https://www.tiktok.com/@$u" 2>/dev/null; done; }
snap | cut -d'|' -f2 >> "$SEEN"
while true; do
  sleep 60
  new=$(snap | while IFS= read -r l; do id=$(echo "$l" | cut -d'|' -f2); grep -qx "$id" "$SEEN" || echo "$l"; done)
  if [ -n "$new" ]; then echo "NEW POSTS at $(date '+%H:%M:%S'):"; echo "$new"; exit 0; fi
done
