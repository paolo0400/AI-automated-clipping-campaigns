"""Reads ~/.clip-campaigns.env (or $CLIP_CAMPAIGNS_CONFIG). Works on the Mac's stock Python 3.9."""
from __future__ import annotations
import os
import re
from pathlib import Path

PATH = Path(os.environ.get("CLIP_CAMPAIGNS_CONFIG", Path.home() / ".clip-campaigns.env"))


def load() -> dict:
    cfg = {}
    if PATH.exists():
        for line in PATH.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Z_]+)\s*=\s*(.*)", line)
            if not m:
                continue
            val = m.group(2)
            if val[:1] in "\"'":
                val = val[1:val.index(val[0], 1)] if val.count(val[0]) > 1 else val[1:]
            else:
                val = val.split("#", 1)[0].strip()
            cfg[m.group(1)] = os.path.expandvars(os.path.expanduser(val))
    for k in list(cfg):
        cfg[k] = os.environ.get(k, cfg[k])
    cfg.setdefault("YTDLP", "yt-dlp")
    cfg.setdefault("CLIPS_DIR", str(Path.home() / "Desktop" / "Campaign Clips"))
    return cfg


def accounts(cfg: dict) -> list[str]:
    return [a for a in (cfg.get("TRADING_ACCOUNT"), cfg.get("GAMING_ACCOUNT")) if a and not a.startswith("your_")]


if __name__ == "__main__":
    c = load()
    print(f"config: {PATH} ({'found' if PATH.exists() else 'MISSING: copy config.env.example there'})")
    for k, v in c.items():
        print(f"  {k} = {v}")
