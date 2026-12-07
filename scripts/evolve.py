#!/usr/bin/env python3
"""Style evolution for the campaign clips.

Every clip is rendered with a set of style "genes" (caption look, hook look, zoom, pacing).
New clips are the current best style with a couple of genes changed. After posting, `track`
pulls public TikTok stats for each post, scores every clip, and moves the best style toward
the gene values that did best.

  python3 evolve.py next 6           # print 6 style dicts to render (the variants)
  python3 evolve.py log ROWS.json    # record rendered clips (written by Claude after each batch)
  python3 evolve.py track            # pull TikTok stats, update experiments.csv, print report
  python3 evolve.py report           # report from the stats already saved

TikTok only exposes views/likes/comments/shares publicly. Retention (average watch time,
% watched full video) is in TikTok Studio: type it into the avg_watch_s / full_watch_pct
columns of experiments.csv and the score uses it too.

Data lives in <CLIPS_DIR>/_experiments/ (experiments.csv, best_style.json); accounts and the
yt-dlp path come from ~/.clip-campaigns.env (see config.env.example).
"""
from __future__ import annotations
import csv, json, math, random, subprocess, sys, time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

CFG = config.load()
DATA = Path(CFG["CLIPS_DIR"]) / "_experiments"
CSV = DATA / "experiments.csv"
BEST = DATA / "best_style.json"
YTDLP = CFG["YTDLP"]
ACCOUNTS = config.accounts(CFG)

GENES = {
    "cap_size":  [72, 86, 100],
    "cap_color": ["00E5FF", "66FF00", "3C3CFF", "FFFFFF"],   # yellow, green, red, white (ASS BGR)
    "cap_group": [1, 2, 3],
    "cap_case":  ["upper", "title"],
    "hook_size": [56, 66, 76],
    "hook_box":  [True, False],
    "hook_secs": [2.5, 3.5, 5],
    "zoom":      [1.0, 1.08, 1.12, 1.18],
    "gap":       [0.4, 0.7, 1.0],
}
START = {"cap_size": 86, "cap_color": "00E5FF", "cap_group": 3, "cap_case": "upper", "hook_size": 60,
         "hook_box": True, "hook_secs": 3, "zoom": 1.12, "gap": 0.7}
COLS = ["clip", "account", "campaign", "caption_key", "hook_type", "length_s", "genes", "post_url",
        "views", "likes", "comments", "shares", "eng_rate", "avg_watch_s", "full_watch_pct", "score", "updated"]


def best() -> dict:
    return json.loads(BEST.read_text()) if BEST.exists() else dict(START)


def variants(n: int, mutations: int = 2) -> list[dict]:
    base, out = best(), []
    for _ in range(n):
        g = dict(base)
        for k in random.sample(list(GENES), mutations):
            g[k] = random.choice([v for v in GENES[k] if v != g.get(k)])
        out.append(g)
    return out


def rows() -> list[dict]:
    if not CSV.exists():
        return []
    with CSV.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(rs: list[dict]) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    with CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rs:
            w.writerow({c: r.get(c, "") for c in COLS})


def log(path: str) -> None:
    rs = rows()
    have = {r["clip"] for r in rs}
    for r in json.loads(Path(path).read_text()):
        if r["clip"] not in have:
            r["genes"] = json.dumps(r["genes"], sort_keys=True)
            rs.append(r)
    save(rs)
    print(f"{len(rs)} clips logged")


def fetch(account: str) -> list[dict]:
    out = subprocess.run([YTDLP, "--no-warnings", "--flat-playlist", "--playlist-end", "60", "--dump-json",
                          f"https://www.tiktok.com/@{account}"], capture_output=True, text=True).stdout
    vids = []
    for line in out.splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        vids.append({"url": d.get("webpage_url") or d.get("url"), "text": (d.get("description") or d.get("title") or ""),
                     "views": d.get("view_count") or 0, "likes": d.get("like_count") or 0,
                     "comments": d.get("comment_count") or 0, "shares": d.get("repost_count") or 0})
    return vids


def norm(s: str) -> str:
    return " ".join("".join(ch for ch in s.lower() if ch.isalnum() or ch == " ").split())


def score(r: dict) -> float | None:
    try:
        v = float(r["views"])
    except (TypeError, ValueError):
        return None
    er = float(r.get("eng_rate") or 0)
    s = math.log10(v + 1) + 20 * er
    if r.get("full_watch_pct"):
        s += float(r["full_watch_pct"]) / 25          # 100% watched full = +4
    return round(s, 3)


def track() -> None:
    rs = rows()
    by_acct = defaultdict(list)
    for a in ACCOUNTS:
        by_acct[a] = fetch(a)
        time.sleep(1)
    for r in rs:
        key = norm(r["caption_key"])[:40]
        for v in by_acct.get(r["account"], []):
            if key and key in norm(v["text"]):
                views = v["views"]
                r.update(post_url=v["url"], views=views, likes=v["likes"], comments=v["comments"], shares=v["shares"],
                         eng_rate=round((v["likes"] + v["comments"] + v["shares"]) / views, 4) if views else 0,
                         updated=time.strftime("%Y-%m-%d %H:%M"))
                break
        r["score"] = score(r) if r.get("views") not in ("", None) else ""
    save(rs)
    report(rs)


def report(rs: list[dict] | None = None) -> None:
    rs = rs if rs is not None else rows()
    done = [r for r in rs if r.get("score") not in ("", None)]
    print(f"\n{len(done)} of {len(rs)} clips have stats\n")
    for r in sorted(done, key=lambda r: -float(r["score"]))[:10]:
        print(f"  {float(r['score']):6.2f}  {r['clip']:<22} {int(float(r['views'])):>8} views  ER {float(r['eng_rate'])*100:5.2f}%")
    if len(done) < 4:
        print("\nNot enough posted clips yet to compare styles (need 4+).")
        return
    print("\nAverage score by gene value (n = clips):")
    champion, base = {}, best()
    for k in list(GENES) + ["hook_type"]:
        agg = defaultdict(list)
        for r in done:
            g = json.loads(r["genes"]) if k in GENES else {"hook_type": r.get("hook_type")}
            agg[str(g.get(k))].append(float(r["score"]))
        line = "  ".join(f"{val}={sum(s)/len(s):.2f}(n{len(s)})" for val, s in sorted(agg.items(), key=lambda x: -sum(x[1]) / len(x[1])))
        print(f"  {k:<10} {line}")
        if k in GENES:
            top = max(((v, s) for v, s in agg.items() if len(s) >= 2), key=lambda x: sum(x[1]) / len(x[1]), default=None)
            if top:
                val = top[0]
                champion[k] = json.loads(val.lower()) if val in ("True", "False") else (type(GENES[k][0])(val) if not isinstance(GENES[k][0], str) else val)
    new = {**base, **champion}
    BEST.write_text(json.dumps(new, indent=1))
    print("\nNew best style (next clips are variations of this):")
    print(" ", json.dumps(new))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "next":
        print(json.dumps(variants(int(sys.argv[2]) if len(sys.argv) > 2 else 6), indent=1))
    elif cmd == "log":
        log(sys.argv[2])
    elif cmd == "track":
        track()
    else:
        report()
