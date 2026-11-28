"""Cut one frame per item out of the guide video named in videos/part-*.json.

The card shows the spot, not the item icon: a frame at `frame_t` where the place is on screen.
The video link on the card opens the same clip at `t`, where the thing is picked up.

Run after the search parts land:  python video_frames.py
Skips frames that already exist, writes media/shots/video/MANIFEST.json with the provenance
(video url, seconds, title, channel) so a frame can always be traced back to its source.
"""
import glob, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'media', 'shots', 'video')
YTDLP = r'D:\Tools\yt-dlp.exe'


def slug(name):
    import re, unicodedata
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    s = re.sub(r"['\u2019]", '', s.lower())
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def ffmpeg_dir():
    exe = shutil.which('ffmpeg')
    if exe:
        return os.path.dirname(exe)
    hits = glob.glob(os.path.expandvars(
        r'%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\**\bin\ffmpeg.exe'),
        recursive=True)
    return os.path.dirname(hits[0]) if hits else ''


def entries():
    out = []
    for path in sorted(glob.glob(os.path.join(HERE, 'videos', 'part-*.json'))):
        with open(path, encoding='utf-8') as f:
            out.extend(json.load(f))
    return out


def cut(video, t, dst):
    start = max(0.0, t - 1.0)
    end = t + 1.0
    tmp = tempfile.mkdtemp(prefix='frame-')
    try:
        subprocess.run([YTDLP, '--no-warnings', '--force-overwrites',
                        '--ffmpeg-location', ffmpeg_dir(),
                        '-f', 'bv*[height<=720]/b[height<=720]/b',
                        '--download-sections', f'*{start:.2f}-{end:.2f}',
                        '-o', os.path.join(tmp, 'v.%(ext)s'), video['url']],
                       check=True, capture_output=True)
        files = [p for p in glob.glob(os.path.join(tmp, 'v.*')) if not p.endswith('.part')]
        if not files:
            raise RuntimeError('no clip downloaded')
        subprocess.run([os.path.join(ffmpeg_dir(), 'ffmpeg.exe'), '-y', '-loglevel', 'error',
                        '-ss', f'{t - start:.2f}', '-i', files[0], '-frames:v', '1', '-q:v', '3', dst],
                       check=True, capture_output=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    man_path = os.path.join(OUT, 'MANIFEST.json')
    man = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {}
    done = skipped = gaps = 0
    for e in entries():
        v = e.get('video')
        if not v:
            gaps += 1
            continue
        name = slug(e['name']) + '.jpg'
        dst = os.path.join(OUT, name)
        if os.path.exists(dst) and name in man:
            skipped += 1
            continue
        t = float(v.get('frame_t', v.get('t', 0)))
        try:
            cut(v, t, dst)
        except Exception as exc:
            print(f"FAIL {e['name']}: {exc}")
            continue
        man[name] = {'item': e['name'], 'id': e['id'], 'url': v['url'],
                     't': v.get('t'), 'frame_t': v.get('frame_t', t),
                     'title': v.get('title', ''), 'channel': v.get('channel', '')}
        json.dump(man, open(man_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        done += 1
        print(f'ok {e["name"]} -> {name}')
    print(f'frames: {done} new, {skipped} already, {gaps} items without a video')


if __name__ == '__main__':
    main()