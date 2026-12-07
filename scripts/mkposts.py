"""Write the posting .txt next to each rendered clip, plus the rows to log in the style experiment.

usage: python3 mkposts.py batch.json      (example: templates/batch.example.json)

batch.json = {folder, account, campaign, header, emoji, caption_tail,
              required: [...], after: [...],
              clips: [{file, pick, source_title, source_url}]}

Line 2 of every .txt is the complete caption (required @tags and hashtags included), so it can
be copied in one go. Then: `python3 evolve.py log batch.rows.json`.
"""
import json
import subprocess
import sys
from pathlib import Path

b = json.load(open(sys.argv[1]))
out = Path(b["folder"]).expanduser()
rows = []
for c in b["clips"]:
    p = c["pick"]
    f = out / c["file"]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                               capture_output=True, text=True).stdout)
    caption = f"{p['title']} {b.get('emoji', '')} {p['description']} {b.get('caption_tail', '')} " + " ".join(p["hashtags"])
    caption = " ".join(caption.split())
    txt = ["COPY THIS CAPTION (everything on the next line, tags included):", caption, "",
           "=" * 60,
           f"{b['header']} - {c['file']} ({dur:.0f}s)", "", f"POST FROM: @{b['account']} (TikTok)", "",
           "ON-SCREEN HOOK (already burned into the video)", p["hook"], "",
           "REQUIRED IN THIS POST"] + [f"- {r}" for r in b["required"]] + \
          ["", "AFTER POSTING"] + [f"- {a}" for a in b["after"]] + \
          ["", "SOURCE", c.get("source_title", ""), c.get("source_url", ""), "",
           f"STYLE TEST (genes for the experiment tracker): {json.dumps(p.get('style', {}))}"]
    f.with_suffix(".txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
    rows.append({"clip": c["file"], "account": b["account"], "campaign": b["campaign"], "caption_key": p["title"],
                 "hook_type": p.get("hook_type", ""), "length_s": round(dur, 1), "genes": p.get("style", {})})
log = Path(sys.argv[1]).with_suffix(".rows.json")
log.write_text(json.dumps(rows))
print((out / b["clips"][0]["file"]).with_suffix(".txt").read_text())
print("ROWS:", log)
