"""Иконки предметов — с их собственной страницы на вики, а не поиском картинок.

Почему так. Иконки когда-то набирались подбором изображений, и в этом не было ничего, что связало бы
файл с предметом: у пяти талисманов оказалась ОДНА картинка (мраморная фигура), а «черепаший талисман
первого уровня» нёс чужой арт, поэтому на карте его не узнавали. Источник теперь записывается рядом
(media/icons/SOURCES.json): имя файла на вики, страница и предмет. Проверка `verify_icons.py` сверяет
эту запись и падает, если иконка не от предмета или две штуки делят одну картинку.

Имя файла на вики.gg: "ER Icon <Тип> <Название>.png". Варианты "ER SB Icon" (Shadow of the Erdtree)
и "ER 1.00 Icon" (старая версия арта) пропускаются.
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from io import BytesIO

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(HERE, "media", "icons")
SOURCES = os.path.join(ICONS, "SOURCES.json")
PLAN_ICONS = os.path.join(HERE, "media", "plan_icons")
PLAN_SOURCES = os.path.join(PLAN_ICONS, "SOURCES.json")
API = "https://eldenring.wiki.gg/api.php?"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
SIZE = 256


def slug(n):
    s = unicodedata.normalize("NFD", n)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("'", "").replace("’", "").replace("-", " ")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def api(**kw):
    kw.setdefault("format", "json")
    kw.setdefault("action", "query")
    url = API + urllib.parse.urlencode(kw)
    req = urllib.request.Request(url, headers=UA)
    return json.load(urllib.request.urlopen(req, timeout=45))


def norm(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def candidates(item_name):
    """Все файлы-кандидаты: иконка называется по предмету, тип — по роду предмета."""
    queries = [item_name]
    if "(Ash of War)" in item_name:
        queries = ["Ash of War " + item_name.replace(" (Ash of War)", ""), item_name]
    seen, out = set(), []
    for q in queries:
        for r in api(list="search", srsearch=q, srnamespace="6", srlimit="25")["query"]["search"]:
            t = r["title"]
            if t in seen:
                continue
            seen.add(t)
            out.append(t)
    return out


def score(title, item_name):
    """Чем больше, тем вернее файл. Отрицательных кандидатов отбрасываем."""
    low = title.lower()
    if "icon" not in low:
        return -99
    stem = norm(title.replace("File:", "").replace("ER Icon", ""))
    want = norm(item_name.replace(" (Ash of War)", ""))
    sc = 0
    if want and want in stem:
        sc += 4
    if stem.endswith(want):
        sc += 2
    if " sb " in low or "shadow of the erdtree" in low:
        sc -= 6            # арт из DLC-версии
    if "1.00" in low:
        sc -= 6            # старый арт
    if "altered" in low:
        sc -= 5            # изменённая форма одежды
    if re.search(r"type [ab]\b", low):
        sc -= 3
    if "(ash of war)" in item_name.lower() and "ash of war" not in low:
        sc -= 4            # у пепла своя иконка, а не иконка заклинания
    if "(ash of war)" not in item_name.lower() and "ash of war" in low:
        sc -= 4
    return sc


def find_icon_file(item_name):
    """Файл иконки предмета. Возвращает (title, generic, reason)."""
    best, best_sc = "", -99
    for t in candidates(item_name):
        sc = score(t, item_name)
        if sc > best_sc:
            best, best_sc = t, sc
    if best_sc >= 4:
        return best, False, ""
    # у колокольчиков на вики одна общая иконка на все ступени
    if "bell bearing" in item_name.lower():
        for t in candidates("Light Bell Bearing"):
            if "icon" in t.lower() and "sb" not in t.lower() and "1.00" not in t.lower():
                return t, True, ""
    return "", False, "на вики нет файла иконки этого предмета (лучший кандидат: %s)" % (best or "нет")


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return Image.open(BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert("RGBA")


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    force = "-f" in sys.argv
    items = json.load(open(os.path.join(HERE, "er_items.json"), encoding="utf-8"))
    src = json.load(open(SOURCES, encoding="utf-8")) if os.path.exists(SOURCES) else {}
    os.makedirs(ICONS, exist_ok=True)
    made = skipped = failed = 0
    for it in items:
        sl = slug(it["name"])
        if only and sl not in only:
            continue
        dst = os.path.join(ICONS, sl + ".png")
        rec = src.get(sl) or {}
        # файл от предмета уже есть и запись на месте — не трогаем
        if not force and os.path.exists(dst) and rec.get("item") == it["name"]:
            skipped += 1
            continue
        title, generic, why = find_icon_file(it["name"])
        if not title:
            failed += 1
            print("  нет иконки:", it["name"], "—", why)
            continue
        info = api(titles=title, prop="imageinfo", iiprop="url")["query"]["pages"]
        url = list(info.values())[0]["imageinfo"][0]["url"]
        im = fetch(url)
        if im.size != (SIZE, SIZE):
            im = im.resize((SIZE, SIZE), Image.LANCZOS)
        im.save(dst, "PNG", optimize=True)
        src[sl] = {"item": it["name"], "file": title, "url": url}
        if generic:
            src[sl]["generic"] = True
        made += 1
        print("  иконка:", it["name"], "←", title)
        time.sleep(0.2)
    json.dump(src, open(SOURCES, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    print(f"иконок: скачано {made}, уже было {skipped}, не нашлось {failed}; записей о источнике: {len(src)}")

    # Пункты плана сборки (plan.json) — отдельная папка: в каталоге их нет, метки на карте
    # им не положено, но иконка на странице плана нужна та же, что у плитки.
    plan_path = os.path.join(HERE, "plan.json")
    plan = json.load(open(plan_path, encoding="utf-8")) if os.path.exists(plan_path) else {}
    pnames = [r["name"] for g in plan.get("groups", []) for r in g.get("rows", [])]
    psrc = json.load(open(PLAN_SOURCES, encoding="utf-8")) if os.path.exists(PLAN_SOURCES) else {}
    os.makedirs(PLAN_ICONS, exist_ok=True)
    pmade = pskipped = pfailed = 0
    for name in pnames:
        sl = slug(name)
        if os.path.exists(os.path.join(ICONS, sl + ".png")):
            continue                    # у предмета есть карточка — иконка уже своя
        if only and sl not in only:
            continue
        dst = os.path.join(PLAN_ICONS, sl + ".png")
        if not force and os.path.exists(dst) and psrc.get(sl, {}).get("item") == name:
            pskipped += 1
            continue
        title, generic, why = find_icon_file(name)
        if not title:
            pfailed += 1
            print("  нет иконки для плана:", name, "—", why)
            continue
        info = api(titles=title, prop="imageinfo", iiprop="url")["query"]["pages"]
        url = list(info.values())[0]["imageinfo"][0]["url"]
        im = fetch(url)
        if im.size != (SIZE, SIZE):
            im = im.resize((SIZE, SIZE), Image.LANCZOS)
        im.save(dst, "PNG", optimize=True)
        psrc[sl] = {"item": name, "file": title, "url": url}
        if generic:
            psrc[sl]["generic"] = True
        pmade += 1
        print("  иконка плана:", name, "←", title)
        time.sleep(0.2)
    if pmade or os.path.exists(PLAN_SOURCES):
        json.dump(psrc, open(PLAN_SOURCES, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    print(f"иконок плана: скачано {pmade}, уже было {pskipped}, не нашлось {pfailed}")


if __name__ == "__main__":
    main()
