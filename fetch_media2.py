#!/usr/bin/env python
"""Clip harvester v2: find the moment of the move first, download it second.

v1 took a fixed percentage of the video and often landed after the animation. v2 analyses the whole
video at low resolution, finds the motion bursts (a moveset showcase repeats the same attack, so the
bursts are periodic), and cuts 0.6 s BEFORE the strongest early burst.

Also confirms the burst is not a cutscene/menu: the burst must be preceded by a quiet stretch.

Run:  python fetch_media2.py [slug ...]
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "media")
TMP = os.path.join(os.environ.get("TEMP", "."), "erclip2")

YDL = r"D:/Caches/Temp/mvprint/Scripts/yt-dlp.exe"
FF = r"D:/Caches/Temp/mvprint/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe"

QUERY = {
    "weapon": "{n} Elden Ring weapon showcase", "ash": "{n} Elden Ring ash of war showcase",
    "sorcery": "{n} Elden Ring sorcery showcase", "staff": "{n} Elden Ring weapon showcase",
    "talisman": "{n} Elden Ring talisman", "flask": "Elden Ring flask of wondrous physick showcase",
    "tear": "{n} Elden Ring", "armor": "{n} Elden Ring armor showcase",
}


def slug(n):
    s = n.lower().replace("é", "e").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def candidates(query, limit=6):
    r = run([YDL, "--no-warnings", "--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(title)s",
             f"ytsearch{limit}:{query}"])
    out = []
    for line in r.stdout.splitlines():
        p = line.split("\t")
        if len(p) >= 3:
            try:
                out.append((p[0], float(p[1]), p[2]))
            except ValueError:
                pass
    return out


def motion_profile(vid, start, dur):
    """Frame-difference signal over the analysed span, 5 samples per second."""
    os.makedirs(TMP, exist_ok=True)
    raw = os.path.join(TMP, "an.mp4")
    for f in (raw,):
        if os.path.exists(f):
            os.remove(f)
    r = run([YDL, "--no-warnings", "--ffmpeg-location", FF, "-f", "bv*[height<=240][ext=mp4]/b[height<=240]",
             "--download-sections", f"*{start}-{start+dur}", "-o", raw,
             f"https://www.youtube.com/watch?v={vid}"])
    if not os.path.exists(raw):
        return None
    r = run([FF, "-v", "error", "-i", raw, "-vf", "fps=5,scale=64:36,format=gray", "-f", "rawvideo", "-"])
    data = r.stdout.encode("utf-8", "surrogateescape") if isinstance(r.stdout, str) else r.stdout
    # subprocess text mode mangles binary: re-run in bytes
    r = subprocess.run([FF, "-v", "error", "-i", raw, "-vf", "fps=5,scale=64:36,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    data = r.stdout
    n = len(data) // (64 * 36)
    prev = None
    prof = []
    for i in range(n):
        fr = data[i * 2304:(i + 1) * 2304]
        if prev is not None:
            d = sum(abs(a - b) for a, b in zip(fr[::4], prev[::4])) / 576
            prof.append(d)
        else:
            prof.append(0.0)
        prev = fr
    os.remove(raw)
    return prof  # 5 samples per second


def find_moment(prof, fps=5):
    """First strong burst that follows at least 0.8 s of quiet."""
    if not prof:
        return None
    calm = sorted(prof)[len(prof) // 2]
    thr = max(calm * 2.2, 6.0)
    i = 0
    while i < len(prof):
        if prof[i] > thr:
            quiet = prof[max(0, i - fps):i]
            if not quiet or max(quiet) < thr * 0.7:
                return i / fps
        i += 1
    # fallback: the single strongest sample of the first two minutes
    window = prof[:min(len(prof), 120 * fps)]
    if not window:
        return None
    return window.index(max(window)) / fps


def fetch(item):
    name = item["name"]
    sl = slug(name)
    if os.path.exists(os.path.join(MEDIA, sl + ".webm")):
        return f"skip  {sl}", False

    q = QUERY.get(item.get("sec", "weapon"), "{n} Elden Ring").format(n=name)
    key = name.lower().replace("’", "'")

    def score(c):
        t = c[2].lower()
        s = 0
        if key in t:
            s += 4
        if "showcase" in t or "moveset" in t:
            s += 4
        if "gameplay" in t or "all " in t:
            s += 1
        for bad in ("how to get", "location", "no hit", " vs ", "pvp", "guide", "boss"):
            if bad in t:
                s -= 5
        if 60 <= c[1] <= 360:
            s += 2
        return s

    cands = [c for c in candidates(q) if 45 <= c[1] <= 900]
    cands.sort(key=lambda c: (-score(c), c[1]))
    if not cands:
        return f"none  {sl} (no usable video)", True
    vid, dur, title = cands[0]

    span_start = int(dur * 0.08)
    span = int(dur * 0.84)
    prof = motion_profile(vid, span_start, span)
    if prof is None:
        return f"fail  {sl} (analysis download)", True
    off = find_moment(prof)
    if off is None:
        return f"fail  {sl} (no burst found)", True
    start = max(0, span_start + off - 0.6)

    raw = os.path.join(TMP, "clip.mp4")
    if os.path.exists(raw):
        os.remove(raw)
    run([YDL, "--no-warnings", "--ffmpeg-location", FF, "-f", "bv*[height<=720][ext=mp4]/b[height<=720]",
         "--download-sections", f"*{start:.1f}-{start+5.0:.1f}", "-o", raw,
         f"https://www.youtube.com/watch?v={vid}"])
    if not os.path.exists(raw):
        return f"fail  {sl} (clip download)", True
    os.makedirs(MEDIA, exist_ok=True)
    r = run([FF, "-y", "-v", "error", "-i", raw, "-vf", "scale=640:-2:flags=lanczos,fps=24",
             "-an", "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "36", "-row-mt", "1",
             os.path.join(MEDIA, sl + ".webm")])
    run([FF, "-y", "-v", "error", "-ss", "3", "-i", os.path.join(MEDIA, sl + ".webm"),
         "-frames:v", "1", "-q:v", "4", os.path.join(MEDIA, sl + ".jpg")])
    os.remove(raw)
    return f"ok    {sl}  <- {title[:55]} ({int(dur)}s, burst at {start:.1f})", True


def main():
    items = json.load(open(os.path.join(HERE, "er_items.json"), encoding="utf-8"))
    K2S = {"Оружие": "weapon", "Пепел войны": "ash", "Колдунство": "sorcery", "Посох": "staff",
           "Талисман": "talisman", "Предмет": "flask", "Слеза": "tear", "Броня": "armor"}
    for it in items:
        it["sec"] = K2S.get(it["kind"], "armor")
    only = set(sys.argv[1:])
    for it in items:
        if only and slug(it["name"]) not in only:
            continue
        line, do_print = fetch(it)
        print(line, flush=True)


if __name__ == "__main__":
    main()
