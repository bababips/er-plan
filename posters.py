"""Постеры клипов: кадр из середины ролика, а не первый попавшийся.

Зачем. Постер виден раньше, чем человек нажмёт play. У «Hoarfrost Stomp» постером оказался кадр с огнём —
кадр настоящий, из того же ролика, но эффекта на нём нет, и предмет выглядел чужим. Кадр берётся на 45 %
длительности: ролик нарезан вокруг показа умения, и его середина почти всегда и есть умение.

Имя файла совпадает с именем клипа: media/<base>.webm → media/<base>.jpg.
"""
import glob
import os
import re
import subprocess
import sys

import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "media")
FF = imageio_ffmpeg.get_ffmpeg_exe()
AT = 0.45
WIDTH = 960


def duration(path):
    r = subprocess.run([FF, "-nostdin", "-i", path], capture_output=True, text=True, errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr or "")
    if not m:
        return 0.0
    h, mm, ss = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mm * 60 + ss


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    force = "-f" in sys.argv
    made = skipped = failed = 0
    for clip in sorted(glob.glob(os.path.join(MEDIA, "*.webm"))):
        base = os.path.splitext(os.path.basename(clip))[0]
        if only and base not in only:
            continue
        dst = os.path.join(MEDIA, base + ".jpg")
        if os.path.exists(dst) and not force:
            skipped += 1
            continue
        dur = duration(clip)
        if dur <= 0.3:
            failed += 1
            print("  не смогла прочитать длительность:", base)
            continue
        t = dur * AT
        r = subprocess.run([FF, "-nostdin", "-v", "error", "-ss", "%.2f" % t, "-i", clip,
                            "-frames:v", "1", "-vf", "scale=%d:-2" % WIDTH, "-y", dst],
                           capture_output=True, text=True)
        if r.returncode or not os.path.exists(dst):
            failed += 1
            print("  не вышло:", base, r.stderr.strip()[:120])
        else:
            made += 1
    print(f"постеров: сделано {made}, уже было {skipped}, ошибок {failed}")


if __name__ == "__main__":
    main()
