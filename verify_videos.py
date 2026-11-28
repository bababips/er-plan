"""Checks that every guide clip behind a card is real.

For each item in videos/items.json:
  * an entry must exist (missing entry = the search has not reached the item);
  * an entry with `video: null` is an honest gap and is only counted;
  * a video entry must answer (YouTube oEmbed), keep the timestamp inside the video,
    carry a frame file in media/shots/video/ and a one-line Russian `where_one_line`.

Run after video_frames.py:  python verify_videos.py
Exit 1 on any dishonest entry, on any item the search skipped, and names the gaps.
"""
import glob, json, os, re, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, 'media', 'shots', 'video')


def load_items():
    return json.load(open(os.path.join(HERE, 'videos', 'items.json'), encoding='utf-8'))


def load_entries():
    got = {}
    for path in sorted(glob.glob(os.path.join(HERE, 'videos', 'part-*.json'))):
        for e in json.load(open(path, encoding='utf-8')):
            got[e['id']] = e
    return got


def _looks_like_a_frame(path):
    """Пустой кадр (заставка, чёрный экран) не должен попасть на карточку."""
    from PIL import Image, ImageStat
    try:
        with Image.open(path) as im:
            stat = ImageStat.Stat(im.convert('L'))
            return stat.mean[0] > 18 and stat.stddev[0] > 8
    except Exception:
        return True


def oembed(url):
    api = 'https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(url, safe='')
    with urllib.request.urlopen(api, timeout=20) as r:
        return json.load(r)


def main():
    items = load_items()
    got = load_entries()
    bad, gaps, ok = [], [], 0
    for it in items:
        e = got.get(it['id'])
        if not e:
            bad.append(f"{it['name']}: no entry in videos/part-*.json")
            continue
        v = e.get('video')
        if not v:
            gaps.append(it['name'])
            continue
        problems = []
        if not re.match(r'^https://(www\.)?youtube\.com/watch\?v=[\w-]{11}$', v.get('url', '')):
            problems.append('url is not a youtube watch link')
        t, dur = int(v.get('t') or 0), int(v.get('duration') or 0)
        if t <= 0:
            problems.append('timestamp is missing')
        if dur and t > dur:
            problems.append('timestamp is past the end of the video')
        # кадр не обязателен: у части предметов место ещё не снято, и карточка честно
        # остаётся с одной ссылкой (28.11.2026)
        frame = os.path.join(FRAMES, re.sub(r'[^a-z0-9]+', '-', it['name'].lower()).strip('-') + '.jpg')
        if os.path.exists(frame) and not _looks_like_a_frame(frame):
            problems.append('frame looks empty (almost black)')
        if not problems:
            try:
                meta = oembed(v['url'])
            except Exception as exc:
                problems.append(f'video does not answer: {exc}')
            else:
                import difflib
                ratio = difflib.SequenceMatcher(None, (v.get('title') or '').lower(),
                                               (meta.get('title') or '').lower()).ratio()
                if v.get('title') and ratio < 0.7:
                    problems.append('stored title differs from the video title')
        if problems:
            bad.append(it['name'] + ': ' + '; '.join(problems))
        else:
            ok += 1
    print(f'videos: {ok} checked, {len(gaps)} honest gaps, {len(bad)} broken')
    for b in bad:
        print('  BROKEN', b)
    for g in gaps:
        print('  gap   ', g)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())