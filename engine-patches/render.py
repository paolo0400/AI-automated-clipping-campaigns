"""Cut a clip to 9:16: dead air removed, crop following the speaker, word captions, title card."""
import shutil
import subprocess
import urllib.request
from pathlib import Path

import numpy as np

ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,7,3,2,60,60,560,1
Style: Title,{font},60,&H00FFFFFF,&H00FFFFFF,&H00000000,&HC0000000,1,0,0,0,100,100,0,0,3,14,0,8,90,90,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
HIGHLIGHT = "{\\c&H00E5FF&\\fscx112\\fscy112}"
TITLE_SECS = 3
GAP = 0.7   # silences longer than this are cut out
PAD = 0.2   # kept either side of speech so words aren't clipped
OPEN = 3.5  # no pause is cut inside a clip's first seconds...
OPEN_GAP = 1.2  # ...unless it is longer than this (zoom punch-ins hide the cut)
ZOOM = 1.12      # punch-in level; alternates with 1.0 at each beat (0 or 1 turns zooms off)
CUT_GAP = 1.0    # jump cuts closer together than this share one zoom level
BEAT_GAP = 3.0   # punch-ins at new phrases come at most this often
FIRST_BEAT = 2.0 # no phrase punch-in before this, so the hook frame stays steady
END_PAD = 0.6   # tail kept after the clip's last word: Whisper's word ends run early, so
                # stopping on them clipped the final syllable ("videos cut off at the end")
END_GAP = 0.08  # ...but the tail stops this far before the next word, so no new word starts
FADE = 0.3      # audio fade-out over the last moment, so a clip never ends on a hard cut
MAX_STATIC = 3.0  # research (2026-11-22): a fresh frame every ~2-3 s; no stretch longer than this
                  # goes without a zoom flip (style gene "max_static")
NUM_COLOR = "66FF00"  # callout colour for numbers / money in captions (ASS BGR: green)
YUNET = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"


def default_encoder() -> str:
    """NVENC when an NVIDIA GPU is present, otherwise the software encoder every ffmpeg build has."""
    return "h264_nvenc" if shutil.which("nvidia-smi") else "libx264"


def tail_end(words: list[dict], e: float) -> float:
    """Where a clip really ends: END_PAD after its last word, cut short before the next word."""
    nxt = min((w["s"] for w in words if w["s"] >= e - 1e-6), default=None)
    end = e + END_PAD
    if nxt is not None:
        end = min(end, max(nxt - END_GAP, e + 0.12))
    return end


def keep(words: list[dict], s: float, e: float) -> tuple[list[tuple[float, float]], list[dict], float]:
    """The stretches of [s, e] that contain speech, as clip-relative (start, end) pairs,
    with the words re-timed to the shortened clip and its new duration."""
    runs = []
    for w in (w for w in words if w["e"] > s and w["s"] < e):
        if runs and w["s"] - runs[-1][-1]["e"] <= GAP:
            runs[-1].append(w)
        else:
            runs.append([w])
    if not runs:
        return [(0.0, e - s)], [], e - s
    # Keep short pauses in the opening seconds instead of cutting them: a jump cut
    # 1-3s into a clip looks like the video stuttering before the viewer is hooked.
    while len(runs) > 1 and runs[0][-1]["e"] - max(runs[0][0]["s"], s) < OPEN \
            and runs[1][0]["s"] - runs[0][-1]["e"] <= OPEN_GAP:
        runs[0] += runs.pop(1)
    segs, timed, t, end = [], [], 0.0, s
    for run in runs:
        # the last stretch runs to e (the clip's tail), not just PAD past its last word
        a, b = max(run[0]["s"] - PAD, end), (e if run is runs[-1] else min(run[-1]["e"] + PAD, e))
        timed += [{"s": w["s"] - a + t, "e": w["e"] - a + t, "w": w["w"]} for w in run]
        segs.append((a - s, b - s))
        t, end = t + b - a, b
    return segs, timed, t


def ass_time(t: float) -> str:
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def chunks(words: list[dict], size: int = 3) -> list[list[dict]]:
    """Caption groups of up to three words, broken at pauses and punctuation."""
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= size or w["s"] - cur[-1]["e"] > 0.4 or cur[-1]["w"][-1] in ".!?,"):
            out.append(cur)
            cur = []
        cur.append(w)
    return out + [cur] if cur else out


SWEARS = {"fuck", "fucking", "fucked", "motherfucker", "shit", "bitch", "bitches", "nigga", "niggas", "pussy", "dick", "cunt", "ass"}


def mask(word: str) -> str:
    """Star out the vowels of strong swears in burned-in captions (audio is untouched):
    platforms limit reach on on-screen profanity."""
    core = word.strip(".,!?'\"-").lower()
    if core in SWEARS:
        return "".join("*" if ch.lower() in "aeiou" else ch for ch in word)
    return word


def ass(words: list[dict], dur: float, title: str, font: str, st: dict | None = None) -> str:
    """Subtitle file for a clip of `dur` seconds; `words` are timed from the clip's start.
    `st` holds the style genes (caption size/colour/position/grouping, hook look/timing)."""
    st = st or {}
    cap_size, cap_y, group = st.get("cap_size", 86), st.get("cap_y", 560), st.get("cap_group", 3)
    color = st.get("cap_color", "00E5FF")          # highlight colour, ASS BGR hex
    hook_size, hook_y, hook_secs = st.get("hook_size", 60), st.get("hook_y", 250), st.get("hook_secs", TITLE_SECS)
    box = 3 if st.get("hook_box", True) else 1
    upper = st.get("cap_case", "upper") == "upper"
    head = ASS_HEAD.format(font=font)
    head = head.replace("Style: Cap,%s,86," % font, "Style: Cap,%s,%d," % (font, cap_size))
    head = head.replace(",1,7,3,2,60,60,560,1", ",1,7,3,2,60,60,%d,1" % cap_y)
    head = head.replace("Style: Title,%s,60," % font, "Style: Title,%s,%d," % (font, hook_size))
    head = head.replace(",3,14,0,8,90,90,250,1", ",%d,%d,0,8,90,90,%d,1" % (box, 14 if box == 3 else 6, hook_y))
    hl = "{\\c&H%s&\\fscx112\\fscy112}" % color
    callout = st.get("num_callout", True)
    num_hl = "{\\c&H%s&\\fscx125\\fscy125}" % NUM_COLOR
    num_on = "{\\c&H%s&}" % NUM_COLOR
    is_num = lambda s: callout and any(ch.isdigit() for ch in s) or (callout and "$" in s)
    ev = []
    if title:
        ev.append(f"Dialogue: 1,{ass_time(0)},{ass_time(hook_secs)},Title,,0,0,0,,{title}")
    groups = chunks(words, group)
    for g, grp in enumerate(groups):
        hold_t = min(groups[g + 1][0]["s"] if g + 1 < len(groups) else dur, grp[-1]["e"] + 0.5)
        for k, w in enumerate(grp):
            t1 = min(grp[k + 1]["s"] if k + 1 < len(grp) else hold_t, dur)
            fmt = (lambda s: mask(s).upper()) if upper else mask
            if not st.get("censor", True):
                fmt = (lambda s: s.upper()) if upper else (lambda s: s)
            line = " ".join((num_hl if is_num(x["w"]) else hl) + fmt(x["w"]) + "{\\r}" if x is w
                            else (num_on + fmt(x["w"]) + "{\\r}" if is_num(x["w"]) else fmt(x["w"]))
                            for x in grp)
            ev.append(f"Dialogue: 0,{ass_time(w['s'])},{ass_time(t1)},Cap,,0,0,0,,{line}")
    return head + "\n".join(ev) + "\n"


def hold(picks: list[tuple[float, float]], jump: float) -> list[tuple[float, float]]:
    """Keep the crop still on one face; cut to another only once it has led for three samples."""
    steps, away = [(0.0, [picks[0][1]])], []
    for t, x in picks[1:]:
        if abs(x - np.median(steps[-1][1])) <= jump:
            steps[-1][1].append(x)
            away = []
        else:
            away.append((t, x))
            if len(away) == 6 and away[0][0] >= 3.0:
                steps.append((away[0][0], [a[1] for a in away]))
                away = []
    return [(t, float(np.median(xs))) for t, xs in steps]


def speaker_x(src: str, s: float, e: float) -> list[tuple[float, float]] | None:
    """Where to centre the crop over the clip, as (time, x) steps that follow whoever is
    talking. None when faces are missing or small (gameplay, wide shots)."""
    import cv2

    model = Path.home() / ".cache" / "clipper" / "yunet.onnx"
    if not model.exists():
        model.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(YUNET, model)
    cap = cv2.VideoCapture(src)
    cap.set(cv2.CAP_PROP_POS_MSEC, s * 1000)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    scale, step = 640 / width, max(round(fps / 4), 1)
    det, prev, picks, samples = None, None, [], 0
    for n in range(int((e - s) * fps)):
        ok, frame = cap.read()
        if not ok:
            break
        if n % step:
            continue
        samples += 1
        small = cv2.resize(frame, (640, int(frame.shape[0] * scale)))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        det = det or cv2.FaceDetectorYN.create(str(model), "", gray.shape[::-1], 0.7)
        faces = det.detect(small)[1]
        best = None
        for f in faces if faces is not None else []:
            x, y, w, h = f[:4]
            mx, my = (f[10] + f[12]) / 2, (f[11] + f[13]) / 2
            box = np.s_[max(int(my - h / 6), 0):int(my + h / 6), max(int(mx - w / 4), 0):int(mx + w / 4)]
            # A talking mouth changes between samples; a listener's mostly doesn't.
            moved = cv2.absdiff(gray[box], prev[box]).mean() if prev is not None and gray[box].size else 0
            if best is None or moved > best[0]:
                best = (moved, (x + w / 2) / scale, w / scale)
        prev = gray
        if best:
            picks.append((n / fps, best[1], best[2]))
    if len(picks) < samples / 2 or np.median([p[2] for p in picks]) < 0.06 * width:
        return None
    return hold([(t, x) for t, x, _ in picks], 0.1 * width)


def cam_box(src: str, s: float, e: float) -> tuple[float, float, float, float] | None:
    """Median (x, y, w, h) of the largest face over the clip, in source pixels, for a small
    streamer facecam over gameplay. None when no face shows up in most samples."""
    import cv2

    model = Path.home() / ".cache" / "clipper" / "yunet.onnx"
    if not model.exists():
        model.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(YUNET, model)
    cap = cv2.VideoCapture(src)
    width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    scale, boxes, n, det = 960 / width, [], 16, None
    for k in range(n):
        cap.set(cv2.CAP_PROP_POS_MSEC, (s + (e - s) * (k + 0.5) / n) * 1000)
        ok, frame = cap.read()
        if not ok:
            continue
        small = cv2.resize(frame, (960, int(frame.shape[0] * scale)))
        det = det or cv2.FaceDetectorYN.create(str(model), "", (small.shape[1], small.shape[0]), 0.6)
        faces = det.detect(small)[1]
        if faces is not None and len(faces):
            f = max(faces, key=lambda f: f[2] * f[3])
            boxes.append([v / scale for v in f[:4]])
    if len(boxes) < n * 0.4:
        return None
    return tuple(float(v) for v in np.median(np.array(boxes), axis=0))


def split_vf(cut: str, box, w: int, h: int, top_h: int, cam_zoom: float,
             game: list | None = None, filler: str | None = None) -> str:
    """Facecam on top (top_h px tall), gameplay below, stacked to 1080x1920.
    `game` [x, y, w, h] picks the part of the source shown below (default: the centre);
    `filler` is a ready filter chain for a second video shown below instead (e.g. Subway Surfers)."""
    ev = lambda v: int(v) // 2 * 2
    if box[0] == "rect":
        bx, by, bw, bh = box[1:]
        rh = min(bh, bw * top_h / 1080)
        rw = rh * 1080 / top_h
        rx, ry = bx + (bw - rw) / 2, by + (bh - rh) / 2
    else:
        fx, fy, fw, fh = box
        rw = min(fw * cam_zoom, w)
        rh = min(rw * top_h / 1080, h)
        rw = rh * 1080 / top_h
        cx, cy = fx + fw / 2, fy + fh * 0.4
        rx, ry = min(max(cx - rw / 2, 0), w - rw), min(max(cy - rh / 2, 0), h - rh)
    bot = 1920 - top_h
    top = f"crop={ev(rw)}:{ev(rh)}:{ev(rx)}:{ev(ry)},scale=1080:{top_h}"
    if filler:
        return f"{cut},{top}[c1];{filler}[g1];[c1][g1]vstack"
    a = 1080 / bot
    if game:
        # grow the chosen area to the bottom panel's shape around its centre, then keep it in frame
        gx, gy, gw0, gh0 = game
        gw, gh = (gw0, gw0 / a) if gw0 / gh0 > a else (gh0 * a, gh0)
        if gw > w: gw, gh = w, w / a
        if gh > h: gw, gh = h * a, h
        x0 = min(max(gx + gw0 / 2 - gw / 2, 0), w - gw)
        y0 = min(max(gy + gh0 / 2 - gh / 2, 0), h - gh)
    else:
        gh = h
        gw = gh * a
        if gw > w:
            gw, gh = w, w / a
        x0, y0 = (w - gw) / 2, (h - gh) / 2
    return (f"{cut},split[ca][gm];[ca]{top}[c1];"
            f"[gm]crop={ev(gw)}:{ev(gh)}:{ev(x0)}:{ev(y0)},scale=1080:{bot}[g1];[c1][g1]vstack")


def beats(segs: list[tuple[float, float]], timed: list[dict], dur: float) -> list[float]:
    """Output times where the zoom level flips: every jump cut, so the cut reads as an
    edit instead of a skip, plus new phrases in long uncut stretches to keep it moving."""
    cuts, t = [], 0.0
    for a, b in segs:
        if t > 0:
            cuts.append(t)
        t += b - a
    pts = []
    for c in cuts:
        if 0.5 <= c <= dur - 0.5 and (not pts or c - pts[-1] >= CUT_GAP):
            pts.append(c)
    phrases = [timed[i]["s"] - 0.05 for i in range(1, len(timed))
               if timed[i]["s"] - timed[i - 1]["e"] >= 0.25]
    for q in phrases:
        if FIRST_BEAT <= q <= dur - 1.5 and all(abs(q - x) >= BEAT_GAP for x in pts):
            pts.append(q)
    return fill(sorted(pts), [w["s"] - 0.05 for w in timed], dur)


def fill(pts: list[float], starts: list[float], dur: float) -> list[float]:
    """No stretch longer than MAX_STATIC without a visual change: split long gaps at a word
    start near the middle (so the flip lands on speech), else at the middle itself."""
    out = list(pts)
    lo = FIRST_BEAT
    while True:
        edges = [0.0, *sorted(out), dur]
        gaps = [(b - a, a, b) for a, b in zip(edges, edges[1:]) if b - a > MAX_STATIC]
        gaps = [g for g in gaps if max(g[1], lo) + 1.0 < min(g[2], dur - 1.0)]
        if not gaps:
            return sorted(out)
        _, a, b = max(gaps)
        a = max(a, lo)
        mid = (a + min(b, dur - 1.0)) / 2
        near = [t for t in starts if a + 1.0 <= t <= min(b, dur - 1.0) - 1.0]
        out.append(min(near, key=lambda t: abs(t - mid)) if near else mid)


def punch(pts: list[float], dur: float, cap: str) -> str:
    """Filter tail that zooms the finished 1080x1920 frame in on alternate beats, then
    burns the captions on top so the text never moves."""
    if ZOOM <= 1 or not pts:
        return f",{cap}"
    edges = [0.0, *pts, dur + 1]
    on = "+".join(f"between(t,{edges[i]:.3f},{edges[i + 1]:.3f})" for i in range(1, len(edges) - 1, 2))
    zw, zh = int(1080 * ZOOM) // 2 * 2, int(1920 * ZOOM) // 2 * 2
    return (f",split[za][zb];[zb]scale={zw}:{zh},crop=1080:1920[zz];"
            f"[za][zz]overlay=0:0:enable='{on}',{cap}")


def measure_loudness(src: str, s: float, e: float, aud: str) -> dict | None:
    """First loudnorm pass over the clip's cut audio. Single-pass loudnorm ramps its gain over
    the first ~3 s (dynamic mode), which made every clip's opening quieter than the rest."""
    import json as _json
    probe = aud.replace("loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", src,
                        "-filter_complex", probe, "-f", "null", "-"], capture_output=True, text=True)
    try:
        blob = r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1]
        m = _json.loads(blob)
        float(m["input_i"])
        return m
    except (ValueError, KeyError):
        return None


def size(src: str) -> tuple[int, int]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", src],
                         capture_output=True, text=True, check=True).stdout
    w, h = out.strip().split(",")[:2]
    return int(w), int(h)


def render(src: str, clip: dict, words: list[dict], out: Path, reframe: str, font: str, enc: str,
           max_mb: float | None = None, trim: bool = True) -> Path:
    global GAP, ZOOM, MAX_STATIC
    s, e0 = clip["s"], clip["e"]
    e = tail_end(words, e0)
    words = [w for w in words if w["s"] < e0]  # the tail gets no caption for the next sentence
    w, h = size(src)
    st = dict(clip.get("style") or {})
    GAP, ZOOM = st.get("gap", 0.7), max(st.get("zoom", 1.12), 1.06)  # zoom 1.0 meant a static clip
    MAX_STATIC = st.get("max_static", 3.0)
    layout = st.get("layout", "blur" if reframe == "blur" else "auto")
    top_h = st.get("cam_h", 640)
    box = None
    if st.get("cam_rect"):
        # exact webcam area for streams whose cam shows several people (x, y, w, h in source px)
        layout, box = "split", ("rect", *st["cam_rect"])
        st.setdefault("cap_y", 1920 - top_h - 230)
        st.setdefault("hook_y", max(top_h - 130, 60))
    elif layout in ("auto", "split") and w / h > 9 / 16 + 0.01:
        big = speaker_x(src, s, e) if layout == "auto" else None
        if not big:
            box = cam_box(src, s, e)
            if box and (layout == "split" or box[2] < 0.12 * w):
                layout = "split"
                st.setdefault("cap_y", 1920 - top_h - 230)
                st.setdefault("hook_y", max(top_h - 130, 60))
            else:
                layout, box = ("blur" if layout == "split" else "auto"), None
    if trim:
        segs, timed, dur = keep(words, s, e)
    else:  # gameplay: the quiet stretches are the action, so keep the whole span
        segs, dur = [(0.0, e - s)], e - s
        timed = [{"s": w["s"] - s, "e": w["e"] - s, "w": w["w"]} for w in words if w["e"] > s and w["s"] < e]
    sub = out.with_suffix(".ass")
    sub.write_text(ass(timed, dur, clip["title"], font, st), encoding="utf-8")
    spoken = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in segs)
    cut = f"select='{spoken}',setpts=N/FRAME_RATE/TB"
    # ffmpeg runs in the output folder so the subtitle path has no drive colon,
    # which the filter syntax would read as an option separator.
    cap = f"ass={sub.name}"
    logo = st.get("logo")
    if logo:
        # small, unobtrusive brand logo (top-right), drawn after the zoom and under the captions
        cap = f"null[pre];[1:v]scale={st.get('logo_w', 170)}:-1[lg];[pre][lg]overlay=W-w-36:{st.get('logo_y', 40)},{cap}"
    tail = punch(beats(segs, timed, dur), dur, cap)
    fill = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    vertical = w / h <= 9 / 16 + 0.01
    steps = None if vertical or layout in ("blur", "split") else speaker_x(src, s, e)
    filler = st.get("filler")  # second video for the bottom panel, e.g. Subway Surfers gameplay
    fl = None
    if layout == "split" and box and filler:
        fl = (f"[{2 if logo else 1}:v]trim=duration={dur:.3f},setpts=PTS-STARTPTS,"
              f"scale=1080:{1920 - top_h}:force_original_aspect_ratio=increase,"
              f"crop=1080:{1920 - top_h}:(iw-1080)/2:(ih-{1920 - top_h})*{st.get('filler_y', 0.5)},fps=30")
    if layout == "split" and box:
        vf = split_vf(cut, box, w, h, top_h, st.get("cam_zoom", 3.4), st.get("game_rect"), fl) + tail
    elif vertical:
        vf = f"{cut},{fill}{tail}"
    elif steps:
        cw = int(h * 9 / 16) // 2 * 2
        xs = [int(min(max(x - cw / 2, 0), w - cw)) for _, x in steps]
        x = str(xs[-1])
        for (t, _), left in zip(reversed(steps[1:]), reversed(xs[:-1])):
            x = f"if(lt(t,{t:.3f}),{left},{x})"
        # crop before the cut, while t is still the clip's original timeline
        vf = f"crop={cw}:{h}:'{x}':0,{cut},scale=1080:1920{tail}"
    else:
        vf = (f"{cut},split[a][b];[a]{fill},boxblur=25:2,eq=brightness=-0.08[bg];"
              f"[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2{tail}")
    quality = ["-preset", "p5", "-cq", "23"] if enc.endswith("nvenc") else ["-preset", "medium", "-crf", "20"]
    if max_mb:
        # A bitrate ceiling instead of constant quality, so the file fits an upload limit.
        rate = int(max_mb * 8e6 * 0.93 / dur) - 160_000
        quality = ["-preset", "p5" if enc.endswith("nvenc") else "medium",
                   "-b:v", str(rate), "-maxrate", str(rate), "-bufsize", str(2 * rate)]
    if "hevc" in enc or "265" in enc:
        quality += ["-tag:v", "hvc1"]
    # Audio is cut with atrim + concat rather than aselect: aselect ignores its expression
    # in some ffmpeg builds (8.0.x), which left the audio uncut and out of sync with the video.
    n = len(segs)
    parts = "".join(f"[s{i}]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[p{i}];" for i, (a, b) in enumerate(segs))
    aud = (f"[0:a]asplit={n}" + "".join(f"[s{i}]" for i in range(n)) + ";" + parts
           + "".join(f"[p{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,"
           "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]") if n > 1 else \
          (f"[0:a]atrim=start={segs[0][0]:.3f}:end={segs[0][1]:.3f},asetpts=PTS-STARTPTS,"
           "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    graph = f"[0:v]{vf}[vout];{aud}"
    m = measure_loudness(src, s, e, aud)
    if m:
        # One fixed gain to -14 LUFS plus a fast peak limiter. loudnorm's second pass falls back to
        # its ramping "dynamic" mode whenever peaks are hot, so it isn't used for the final audio.
        gain = max(min(-14 - float(m["input_i"]), 20), -20)
        graph = graph.replace("loudnorm=I=-14:TP=-1.5:LRA=11", f"volume={gain:.2f}dB,alimiter=limit=0.84:attack=3:release=40:level=0")
    graph = graph.replace("aresample=48000[aout]",
                          f"aresample=48000,afade=t=out:st={max(dur - FADE, 0):.3f}:d={FADE}[aout]")
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", src, *(["-i", logo] if logo else []),
                        *(["-stream_loop", "-1", "-ss", f"{st.get('filler_start', 20):.2f}", "-an", "-i", filler] if fl else []),
                        "-filter_complex", graph, "-map", "[vout]", "-map", "[aout]",
                        "-c:v", enc, *quality, "-r", "30", "-g", "60", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                        "-movflags", "+faststart", out.name],
                       cwd=out.parent, check=True)
    finally:
        sub.unlink()
    return out
