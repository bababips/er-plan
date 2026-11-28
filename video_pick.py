"""Finds one item-specific guide per item and cuts eight candidate frames from it.

Why this exists: a timestamp is not evidence (README, "why the YouTube route failed"). So the video
is chosen by its own title, and the picture is chosen later by looking at frames — the card only
ever shows a frame that a human or a vision pass has seen.

Modes:
  python video_pick.py search     -> videos/candidates.json (one chosen video per item)
  python video_pick.py frames     -> media/shots/video/_cand/<slug>/f01..f08.jpg + index.json
  python video_pick.py --only "Academy Glintstone Staff"    (narrow any mode)
"""
import difflib, json, os, re, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(HERE, 'videos')
CAND = os.path.join(HERE, 'media', 'shots', 'video', '_cand')
YTDLP = r'D:\Tools\yt-dlp.exe'
FFMPEG = r'C:\Users\Vlad\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe'


def slug(name):
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9 ]+', ' ', s)


def items():
    return json.load(open(os.path.join(VDIR, 'items.json'), encoding='utf-8'))


def search(name):
    q = f'ytsearch8:{name} Elden Ring location'
    out = subprocess.run([YTDLP, '--no-warnings', '--skip-download', '--flat-playlist',
                          '--print', '%(id)s\t%(duration)s\t%(title)s\t%(uploader)s', q],
                         capture_output=True, text=True, encoding='utf-8', errors='replace')
    rows = []
    for line in out.stdout.splitlines():
        p = line.split('\t')
        if len(p) == 4 and re.match(r'^[\w-]{11}$', p[0]):
            try:
                dur = int(float(p[1]))
            except ValueError:
                continue
            rows.append({'id': p[0], 'duration': dur, 'title': p[2], 'channel': p[3]})
    return rows


def score(item, cand):
    t = norm(cand['title'])
    words = [w for w in norm(item['name']).split() if len(w) > 2]
    # опечатка в названии видео («Glinstone») не должна стоить карточке кадра
    hit = sum(1 for w in words if w in t or any(difflib.SequenceMatcher(None, w, x).ratio() > 0.85
                                                for x in t.split()))
    s = hit * 10.0 / max(1, len(words))
    if words and hit == len(words):
        s += 6
    if re.search(r'\blocation\b|\bhow to get\b|\bwhere to find\b', t):
        s += 2
    d = cand['duration']
    # короткий ролик — это дорога к предмету, а не сборник: кадр из него осмыслен
    if 25 <= d <= 120:
        s += 5
    elif 120 < d <= 360:
        s += 3
    elif d > 900:
        s -= 6
    if re.search(r'\ball\b|every|compilation|tier list|ranked', t):
        s -= 4
    return s


def best(item):
    rows = search(item['name'])
    if not rows:
        return None
    for r in rows:
        r['score'] = round(score(item, r), 2)
    rows.sort(key=lambda r: -r['score'])
    top = rows[0]
    top['alternatives'] = [r['id'] for r in rows[1:4]]
    return top


def do_search(only):
    out = {}
    for it in items():
        if only and only not in it['name']:
            continue
        pick = best(it)
        if pick and pick['score'] > 6:
            out[it['id']] = {'name': it['name'], **pick, 'url': f"https://www.youtube.com/watch?v={pick['id']}"}
            print(f"ok   {it['name']}: {pick['duration']}s [{pick['score']}] {pick['title'][:60]}")
        else:
            print(f"gap  {it['name']}: no item-specific video")
    json.dump(out, open(os.path.join(VDIR, 'candidates.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'candidates: {len(out)} of {len(items())}')


def frames_for(item, cand, positions=6):
    folder = os.path.join(CAND, slug(item['name']))
    os.makedirs(folder, exist_ok=True)
    if os.path.exists(os.path.join(folder, 'index.json')):
        return 'skip'
    tmp = tempfile.mkdtemp(prefix='vid-')
    try:
        r = subprocess.run([YTDLP, '--no-warnings', '--ffmpeg-location', os.path.dirname(FFMPEG),
                            '-f', 'bv*[height<=480]/b[height<=480]/b',
                            '-o', os.path.join(tmp, 'v.%(ext)s'), '--force-overwrites', cand['url']],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        files = [os.path.join(tmp, f) for f in os.listdir(tmp) if not f.endswith('.part')]
        if not files:
            return 'no file'
        dur = cand['duration']
        shots = []
        for i in range(positions):
            t = round(dur * (0.35 + 0.61 * i / (positions - 1)))
            dst = os.path.join(folder, f'f{i + 1:02d}.jpg')
            subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-ss', str(t), '-i', files[0],
                            '-frames:v', '1', '-q:v', '3', dst], capture_output=True)
            if os.path.exists(dst) and os.path.getsize(dst) > 4000:
                shots.append({'file': os.path.basename(dst), 't': t})
        json.dump({'item': item['name'], 'id': item['id'], 'url': cand['url'],
                   'title': cand['title'], 'channel': cand['channel'], 'duration': dur,
                   'shots': shots}, open(os.path.join(folder, 'index.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        return f'{len(shots)} frames'
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def chapters(url):
    out = subprocess.run([YTDLP, '--no-warnings', '--skip-download', '--print', '%(chapters)j', url],
                         capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        data = json.loads(out.stdout.strip() or 'null')
    except ValueError:
        return []
    return data or []


def transcript(url):
    tmp = tempfile.mkdtemp(prefix='sub-')
    try:
        subprocess.run([YTDLP, '--no-warnings', '--skip-download', '--write-auto-subs',
                        '--sub-langs', 'en.*', '--sub-format', 'vtt',
                        '-o', os.path.join(tmp, '%(id)s.%(ext)s'), url], capture_output=True)
        lines = []
        for f in os.listdir(tmp):
            if not f.endswith('.vtt'):
                continue
            cur = None
            for raw in open(os.path.join(tmp, f), encoding='utf-8', errors='replace'):
                m = re.match(r'(\d\d):(\d\d):(\d\d)\.\d+ -->', raw)
                if m:
                    cur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
                elif cur is not None and raw.strip() and '-->' not in raw:
                    lines.append((cur, raw.strip()))
        return lines
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


LOCATION_WORDS = ('location', 'where to find', 'how to get', 'обзор', 'где найти', 'find it')
JUNK_WORDS = ('intro', 'outro', 'subscribe', 'thanks', 'patreon', 'recap', 'build', 'stats')


def moment(item, cand):
    """Где в видео место предмета: глава, упоминание в субтитрах, иначе последняя четверть."""
    dur = cand['duration']
    for ch in chapters(cand['url']):
        t = norm(ch.get('title', ''))
        if any(w in t for w in LOCATION_WORDS) and not any(w in t for w in JUNK_WORDS):
            return int(ch.get('start_time') or 0), f"глава «{ch.get('title')}»"
    needle = norm(item['name']).strip()
    words = [w for w in needle.split() if len(w) > 3]
    hits = [t for t, text in transcript(cand['url'])
            if needle in norm(text) or (words and all(w in norm(text) for w in words))]
    if hits:
        return hits[0], 'упоминание в субтитрах'
    return int(dur * 0.75), 'последняя четверть видео'


def do_pick(only):
    cands = json.load(open(os.path.join(VDIR, 'candidates.json'), encoding='utf-8'))
    out, gaps = [], []
    for it in items():
        if only and only not in it['name']:
            continue
        cand = cands.get(it['id'])
        if not cand:
            gaps.append(it['name'])
            continue
        t, why = moment(it, cand)
        out.append({'id': it['id'], 'name': it['name'],
                    'video': {'url': cand['url'], 't': t, 'frame_t': t,
                              'title': cand['title'], 'channel': cand['channel'],
                              'duration': cand['duration']},
                    'evidence': why, 'where_one_line': it['name'], 'note': ''})
        print(f"{it['name']}: {t // 60}:{t % 60:02d} ({why}) {cand['title'][:50]}")
    json.dump(out, open(os.path.join(VDIR, 'part-auto.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'picked: {len(out)}, gaps: {len(gaps)}')


def do_frames(only):
    path = os.path.join(VDIR, 'candidates.json')
    cands = json.load(open(path, encoding='utf-8'))
    for it in items():
        if only and only not in it['name']:
            continue
        cand = cands.get(it['id'])
        if not cand:
            continue
        print(f"{it['name']}: {frames_for(it, cand)}")


def main():
    args = sys.argv[1:]
    only = None
    if '--only' in args:
        i = args.index('--only')
        only = args[i + 1]
        del args[i:i + 2]
    mode = args[0] if args else 'search'
    if mode == 'search':
        do_search(only)
    elif mode == 'frames':
        do_frames(only)
    elif mode == 'pick':
        do_pick(only)
    else:
        print(__doc__)


if __name__ == '__main__':
    main()