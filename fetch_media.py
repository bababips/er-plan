#!/usr/bin/env python
"""Fetch short silent clips for each item and turn them into webm loops.

Pipeline: yt-dlp search -> download a 7 s section -> ffmpeg crop/scale -> media/<slug>.webm + .jpg

Uses the venv at D:/Caches/Temp/mvprint (yt-dlp + imageio-ffmpeg).
Run:  D:/Caches/Temp/mvprint/Scripts/python.exe fetch_media.py [slug ...]
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "media")
TMP = os.path.join(os.environ.get("TEMP", "."), "erclip")

YDL = r"D:/Caches/Temp/mvprint/Scripts/yt-dlp.exe"
FF = r"D:/Caches/Temp/mvprint/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe"

QUERY = {
    "weapon": "{n} Elden Ring weapon showcase",
    "ash": "{n} Elden Ring ash of war showcase",
    "sorcery": "{n} Elden Ring spell showcase",
    "staff": "{n} Elden Ring weapon showcase",
    "talisman": "{n} Elden Ring location",
    "flask": "Elden Ring flask of wondrous physick showcase",
    "tear": "{n} Elden Ring",
    "armor": "{n} Elden Ring armor showcase",
}


def slug(name):
    s = name.lower().replace("é", "e").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def candidates(query, limit=5):
    r = run([YDL, "--no-warnings", "--flat-playlist", "--print",
             "%(id)s\t%(duration)s\t%(title)s", f"ytsearch{limit}:{query}"])
    out = []
    for line in r.stdout.splitlines():
        p = line.split("\t")
        if len(p) >= 3 and p[1] not in ("NA", "None"):
            try:
                out.append((p[0], float(p[1]), p[2]))
            except ValueError:
                pass
    return out


def pick(name, cands):
    key = name.lower().replace("’", "'")
    best = None
    for vid, dur, title in cands:
        if dur < 45 or dur > 900:
            continue
        score = 0
        tl = title.lower()
        if key in tl:
            score += 3
        if any(w in tl for w in ("showcase", "moveset", "gameplay")):
            score += 2
        if "no hit" in tl or "guide" in tl:
            score -= 1
        if best is None or score > best[0]:
            best = (score, vid, dur, title)
    return best[1:] if best else None


def fetch(item):
    name, kind = item["name"], item.get("sec", "weapon")
    sl = slug(name)
    dst_webm = os.path.join(MEDIA, sl + ".webm")
    dst_jpg = os.path.join(MEDIA, sl + ".jpg")
    if os.path.exists(dst_webm):
        return f"skip  {sl} (exists)"

    q = QUERY.get(kind, "{n} Elden Ring").format(n=name)
    cands = candidates(q)
    if not cands:
        return f"fail  {sl} (no results)"
    p = pick(name, cands)
    if not p:
        return f"fail  {sl} (no suitable video)"
    vid, dur, title = p
    start = max(8, min(int(dur * 0.35), 90))
    os.makedirs(TMP, exist_ok=True)
    raw = os.path.join(TMP, sl + ".mp4")
    r = run([YDL, "--no-warnings", "--ffmpeg-location", FF,
             "-f", "bv*[height<=720][ext=mp4]/b[height<=720]",
             "--download-sections", f"*{start}-{start+7}",
             "-o", raw, f"https://www.youtube.com/watch?v={vid}"])
    if not os.path.exists(raw):
        return f"fail  {sl} (download: {r.stderr.strip().splitlines()[-1][:80] if r.stderr.strip() else 'unknown'})"

    os.makedirs(MEDIA, exist_ok=True)
    vf = "scale=640:-2:flags=lanczos,fps=24"
    r = run([FF, "-y", "-v", "error", "-ss", "1", "-t", "5", "-i", raw,
             "-vf", vf, "-an", "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "36", "-row-mt", "1", dst_webm])
    run([FF, "-y", "-v", "error", "-ss", "2", "-i", dst_webm, "-frames:v", "1", "-q:v", "4", dst_jpg])
    try:
        os.remove(raw)
    except OSError:
        pass
    if not os.path.exists(dst_webm):
        return f"fail  {sl} (encode)"
    kb = os.path.getsize(dst_webm) // 1024
    return f"ok    {sl}  {kb} KB  <- {title[:60]} ({int(dur)}s, t={start})"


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
        line = fetch(it)
        print(line, flush=True)


if __name__ == "__main__":
    main()
