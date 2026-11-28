"""Finds candidate guide videos for an item and the moments its name is spoken.

Input: an item name (or a batch of them). Output: for each item, a short list of videos with
duration and the seconds where the item or its place is mentioned in the automatic subtitles.
The picker still decides — a spoken name is a hint, not proof; the frame check in build.py
refuses a clip whose picture was never looked at.

Run:  python video_search.py "Academy Glintstone Staff" ["Misericorde" ...]
      python video_search.py --batch 2        (batch part-2 from videos/BATCHES.md)
"""
import json, os, re, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
YTDLP = r'D:\Tools\yt-dlp.exe'


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9 ]+', ' ', s)


def search(name, n=6):
    q = f'ytsearch{n}:{name} Elden Ring location how to get'
    out = subprocess.run([YTDLP, '--no-warnings', '--skip-download', '--flat-playlist',
                          '--print', '%(id)s\t%(duration)s\t%(title)s\t%(uploader)s', q],
                         capture_output=True, text=True, encoding='utf-8', errors='replace')
    rows = []
    for line in out.stdout.splitlines():
        p = line.split('\t')
        if len(p) == 4 and p[0]:
            rows.append({'id': p[0], 'duration': p[1], 'title': p[2], 'channel': p[3]})
    return rows


def transcript(vid):
    tmp = tempfile.mkdtemp(prefix='sub-')
    subprocess.run([YTDLP, '--no-warnings', '--skip-download', '--write-auto-subs',
                    '--sub-langs', 'en.*,ru.*', '--sub-format', 'vtt',
                    '-o', os.path.join(tmp, '%(id)s.%(ext)s'),
                    f'https://www.youtube.com/watch?v={vid}'],
                   capture_output=True)
    lines = []
    for f in os.listdir(tmp):
        if not f.endswith('.vtt'):
            continue
        with open(os.path.join(tmp, f), encoding='utf-8', errors='replace') as fh:
            cur = None
            for raw in fh:
                m = re.match(r'(\d\d):(\d\d):(\d\d)\.\d+ -->', raw)
                if m:
                    cur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
                elif cur is not None and raw.strip() and '-->' not in raw:
                    lines.append((cur, raw.strip()))
    return lines


def hits(lines, needles):
    found = []
    for t, text in lines:
        t2 = norm(text)
        if any(n in t2 for n in needles):
            found.append(t)
    return sorted(set(found))


def describe(name):
    needle = norm(name).strip()
    words = [w for w in needle.split() if len(w) > 3]
    rows = search(name)
    print(f'\n== {name}')
    for r in rows[:4]:
        lines = transcript(r['id'])[:0] if False else transcript(r['id'])
        hs = hits(lines, [needle] + ([' '.join(words)] if words else []))
        day = r['duration'] or '?'
        print(f"   https://www.youtube.com/watch?v={r['id']}  {day}s  {r['title'][:70]}  [{r['channel']}]")
        print('      mentions:', ', '.join(ts(h) for h in hs[:12]) or 'none')


def ts(t):
    return f'{t // 60}:{t % 60:02d}'


def main():
    args = sys.argv[1:]
    if args and args[0] == '--batch':
        n = args[1]
        text = open(os.path.join(HERE, 'videos', 'BATCHES.md'), encoding='utf-8').read()
        items = json.load(open(os.path.join(HERE, 'videos', 'items.json'), encoding='utf-8'))
        names = {i['name'] for i in items}
        block = re.search(rf'## part-{n} [^\n]*\n((?:- .*\n)+)', text)
        todo = [ln[2:].split(' ', 1)[1].strip() for ln in block.group(1).splitlines()]
        names = [x for x in todo if x in names]
    else:
        names = args
    for nm in names:
        describe(nm)


if __name__ == '__main__':
    main()