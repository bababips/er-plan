"""Кадр места со страницы самого места на wiki.gg → media/shots/places/<ключ>.jpg

Зачем. Кадры с MapGenie у локации почти всегда одни: студийный снимок персонажа с предметом.
Проверка зрением (classify_places.py) показала 9 кадров места из 77 — это не «место», а предмет
в руках. Страница места на вики держит ровно то, что просил Влад: как выглядит вход, где благодать,
где подвох.

Правило происхождения то же, что у иконок: файл берётся со страницы этого места, имя файла и
страница пишутся в WIKI_SOURCES.json. Кадр, который зрение не признало местом, не показывается.

    python places_wiki.py            # только то, чего нет
    python places_wiki.py --place "Minor Erdtree Catacombs"
"""
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "media", "shots", "places")
SRC = os.path.join(OUT, "WIKI_SOURCES.json")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
API = "https://eldenring.wiki.gg/api.php"
WIDTH = 1000

# Имена служебных картинок: иконки, экраны перемещения, логотипы DLC.
BAD = re.compile(r"(ER_?Icon|Icon_|_Icon|Travel_Screen|Map_Icon|Location_Icon|SOTE|Logo|"
                 r"Banner|Achievement|Trophy|Emblem|Sigil|Cover)", re.I)
# эти имена — карта подземелья или экран загрузки: место на них не видно
NOT_VIEW = re.compile(r"(Legacy_Dungeon_Map|_Map_|loading_screen)", re.I)


def api(**kw):
    kw.setdefault("format", "json")
    u = API + "?" + urllib.parse.urlencode(kw)
    for attempt in range(3):
        try:
            r = urllib.request.Request(u, headers=UA)
            return json.load(urllib.request.urlopen(r, timeout=45))
        except Exception:
            time.sleep(2 + attempt * 3)
    return {}


def places():
    """место для каждого маркера: ключ файла берём из кадра-кропа"""
    html = open(os.path.join(HERE, "map.html"), encoding="utf-8").read()
    m = re.search(r"MK=(\[.*?\]);\s*\n", html, re.S)
    if not m:
        sys.exit("не нашла MK в map.html — сначала build.py")
    out = []
    for mk in json.loads(m.group(1)):
        crop = mk.get("c") or ""
        if not crop.endswith(".jpg") or mk.get("s"):
            continue
        key = os.path.basename(crop)[:-4]
        if mk.get("pl"):
            out.append((key, mk["pl"]))
    return out


def find_page(title):
    """точное название может не совпасть: «Sellia Town of Sorcery» на вики с запятой"""
    r = api(action="query", list="search", srsearch=title, srlimit=1)
    hits = ((r.get("query") or {}).get("search")) or []
    if hits:
        t = hits[0].get("title") or ""
        # только если запрос действительно про это место
        words = [w for w in re.sub(r"[^a-z0-9 ]+", " ", title.lower()).split() if len(w) > 3]
        if words and sum(1 for w in words if w in t.lower()) >= max(1, len(words) - 1):
            return t
    return ""


def page_images(title):
    r = api(action="parse", page=title, prop="images")
    if not ((r.get("parse") or {}).get("images")):
        alt = find_page(title)
        if alt and alt != title:
            print("  страница найдена поиском:", title, "->", alt)
            title = alt
            r = api(action="parse", page=title, prop="images")
    imgs = ((r.get("parse") or {}).get("images")) or []
    return [i for i in imgs if i.lower().endswith((".png", ".jpg", ".jpeg"))
            and not BAD.search(i) and not NOT_VIEW.search(i)]


def score(fname, title):
    """чем ближе имя файла к названию места, тем выше"""
    t = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
    f = re.sub(r"[^a-z0-9]+", " ", fname.lower())
    s = 0
    words = [w for w in t.split() if len(w) > 3]
    s += 3 * sum(1 for w in words if w in f)
    if "grace" in f:
        s += 2          # кадр с благодатью: видно, откуда идти
    if re.search(r"_up|_entrance|_approach|outside|_exterior", f):
        s += 2
    if re.search(r"_2|_3|_4", f):
        s += 1
    return s


def image_url(fname):
    r = api(action="query", titles="File:" + fname, prop="imageinfo", iiprop="url",
            iiurlwidth=WIDTH)
    pages = (r.get("query") or {}).get("pages") or {}
    for p in pages.values():
        ii = (p.get("imageinfo") or [{}])[0]
        return ii.get("thumburl") or ii.get("url") or ""
    return ""


def save(key, url):
    r = urllib.request.Request(url, headers=UA)
    raw = urllib.request.urlopen(r, timeout=60).read()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > WIDTH:
        im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    path = os.path.join(OUT, key + ".jpg")
    im.save(path, quality=86)
    return im.size


def main():
    only = None
    if "--place" in sys.argv:
        only = sys.argv[sys.argv.index("--place") + 1]
    src = json.load(open(SRC, encoding="utf-8")) if os.path.exists(SRC) else {}
    # кадр, который зрение не признало местом, не считается готовым: его перекачиваем
    cpath = os.path.join(OUT, "CLASSES.json")
    classes = json.load(open(cpath, encoding="utf-8")) if os.path.exists(cpath) else {}
    got = missed = 0
    for key, place in places():
        if only and only.lower() not in place.lower():
            continue
        f = key + ".jpg"
        if os.path.exists(os.path.join(OUT, f)) and classes.get(f, {}).get("place"):
            continue
        imgs = page_images(place)
        if not imgs:
            print("  нет страницы:", place)
            missed += 1
            continue
        imgs.sort(key=lambda f: -score(f, place))
        done = False
        for fname in imgs[:2]:
            url = image_url(fname)
            if not url:
                continue
            try:
                size = save(key, url)
            except Exception as e:
                print("  ошибка загрузки:", fname, e)
                continue
            src[key + ".jpg"] = {"page": place, "file": fname, "url": url,
                                 "w": size[0], "h": size[1]}
            print("  +", key, "|", fname)
            got += 1
            done = True
            break
        if not done:
            missed += 1
            print("  нечего взять:", place)
        json.dump(src, open(SRC, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"скачано: {got} | без кадра: {missed}")


if __name__ == "__main__":
    main()
