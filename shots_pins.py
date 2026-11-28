"""Кадры меток: точка, а не вид региона.  — Рейна, 28.11.2026

Влад: «Скриншот неинформативен… Место — это реально скриншот точки, где айтем лежит,
чтобы его видно было (огонек)». Кадр со страницы места на вики — это благодать или общий
вид: на нём не видно ни предмета, ни подхода к нему. Такой кадр хуже, чем отсутствие кадра.

Источник точки — карточка локации MapGenie (media в mg_pins.json): её снимает игрок
в самой точке, и на кадре видно огонёк, сундук или тело. Кадры просмотрены контактными
листами и разделены на три судьбы: MG_KEYS — поставить кадр MapGenie, NONE_KEYS — кадра
не показывать вовсе, всё прочее остаётся как есть.

    python shots_pins.py
"""
import io, json, os, re, shutil, unicodedata, urllib.request
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "media", "shots", "places")
BACKUP = os.path.join(OUT, "_wiki_backup")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/157 Safari/537.36"}
W, H = 9645.0, 9119.0

MG_KEYS = """academy-glintstone-staff__0 azurs-glintstone-staff__0 green-turtle-talisman__0
radagon-icon__0 flask-of-wondrous-physick__0 black-knife-armor__0 carian-knight-armor__0
lazuli-robe__0 rulers-robe__0 golden-seed__0 golden-seed__1 golden-seed__2 golden-seed__3
golden-seed__4 golden-seed__5 golden-seed__6 golden-seed__8 golden-seed__10 golden-seed__11
golden-seed__13 golden-seed__14 golden-seed__16 golden-seed__17 golden-seed__18 golden-seed__20
golden-seed__22 golden-seed__23 golden-seed__25 golden-seed__26 golden-seed__27 golden-seed__28
golden-seed__30 golden-seed__31 golden-seed__32 golden-seed__33 golden-seed__34
sacred-tear__0 sacred-tear__1 sacred-tear__2 sacred-tear__3 sacred-tear__4 sacred-tear__5
sacred-tear__8 sacred-tear__11 talisman-pouch__1 smithing-stone-miners-bell-bearing__0
smithing-stone-miners-bell-bearing__1 smithing-stone-miners-bell-bearing__2
somberstone-miners-bell-bearing__0 somberstone-miners-bell-bearing__1""".split()

NONE_KEYS = """great-epee__0 misericorde__0 terra-magica__0 carian-piercer__0 eternal-darkness__0
meteorite-staff__0 graven-school-talisman__0 fingerprint-armor__0 golden-seed__7 golden-seed__9
golden-seed__12 golden-seed__15 golden-seed__19 golden-seed__21 golden-seed__24 golden-seed__29
sacred-tear__6 sacred-tear__7 sacred-tear__9 sacred-tear__10 memory-stone__0 memory-stone__1
memory-stone__2 memory-stone__3 memory-stone__4 memory-stone__5 memory-stone__6
talisman-pouch__0 smithing-stone-miners-bell-bearing__3 somberstone-miners-bell-bearing__2
somberstone-miners-bell-bearing__3 somberstone-miners-bell-bearing__4
azurs-glintstone-robe__0 carian-retaliation__0 glintstone-icecrag__0 godfrey-icon__0
graven-mass-talisman__0 magic-glintblade__0 magic-shrouding-cracked-tear__0 greathood__0
dlc__dryleaf-robe__1 dragoncrest-greatshield-talisman__0 rock-sling__0
carian-grandeur__0 lorettas-greatbow__0 golden-seed__33 smithing-stone-miners-bell-bearing__0
black-knife-armor__0 golden-seed__1 golden-seed__8 golden-seed__18 golden-seed__26
golden-seed__27 golden-seed__28 golden-seed__31 golden-seed__34 sacred-tear__1 sacred-tear__3
sacred-tear__4 sacred-tear__5 smithing-stone-miners-bell-bearing__2
academy-glintstone-staff__0 azurs-glintstone-staff__0 rulers-robe__0
ug__golden-seed__0 ug__golden-seed__4
""".split()

REGION_PAGES = {"Limgrave", "Weeping Peninsula", "Liurnia of the Lakes", "Caelid", "Altus Plateau",
                "Mt. Gelmir", "Mountaintops of the Giants", "Consecrated Snowfield"}


def slug(n):
    s = unicodedata.normalize("NFD", n.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s.replace("'", "")).strip("-")


def pin_shots_index():
    """ключ кадра -> (кадр ИМЕННО этой точки, место).

    Кадр берётся с карточки той точки MapGenie, которая стоит в списке под тем же номером:
    имя места у неё должно совпасть с местом метки. Прежний путь — «ближайшая точка по
    координатам» — отдавал одну и ту же фотографию разным местам: у Golden Seed на Stormhill
    и в Fringefolk Hero's Grave стоял один файл, и на карточке было видно не то место.
    """
    html = open(os.path.join(HERE, "map.html"), encoding="utf-8").read()
    MK = json.loads(re.search(r"MK=(\[.*?\]);\s*\n", html, re.S).group(1))
    pins = json.load(open(os.path.join(HERE, "media", "mg_pins.json"), encoding="utf-8"))
    out = {}
    for mk in MK:
        key = os.path.basename(mk.get("c") or "")[:-4] if mk.get("c") else ""
        if not key:
            continue
        m = re.match(r"(?:dlc__)?(.+?)__(\d+)$", key)
        if not m:
            continue
        slug_, i = m.group(1), int(m.group(2))
        arr = pins.get(slug_) or []
        if i >= len(arr) or not arr[i].get("m"):
            continue
        place = (arr[i].get("place") or "").strip()
        if place and place != (mk.get("pl") or "").strip():
            continue
        out[key] = (arr[i]["m"], place)
    return out


def pin_shots():
    """ключ кадра -> (лучший кадр MapGenie, место): по названию предмета и близости точки"""
    html = open(os.path.join(HERE, "map.html"), encoding="utf-8").read()
    MK = json.loads(re.search(r"MK=(\[.*?\]);\s*\n", html, re.S).group(1))
    pins = json.load(open(os.path.join(HERE, "media", "mg_pins.json"), encoding="utf-8"))
    out = {}
    for mk in MK:
        key = os.path.basename(mk.get("c") or "")[:-4] if mk.get("c") else ""
        if not key:
            continue
        px = (mk.get("x") or 0) / 100 * W
        py = (mk.get("y") or 0) / 100 * H
        best, bd = None, 1e9
        for p in pins.get(slug(mk.get("n") or ""), []):
            if not p.get("m"):
                continue
            d = ((p["x"] - px) ** 2 + (p["y"] - py) ** 2) ** 0.5
            if d < bd:
                best, bd = p, d
        if best:
            out[key] = (best["m"], best.get("place") or "")
    return out


def save(url, path):
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > 1000:
        im = im.resize((1000, round(im.height * 1000 / im.width)), Image.LANCZOS)
    im.save(path, quality=86)


def main():
    os.makedirs(BACKUP, exist_ok=True)
    # 1. Сначала — кадр своей точки по номеру: он и заменяет чужие фото, которые стояли
    #    на карточках разных мест.
    by_index = pin_shots_index()
    keys = sorted(by_index, key=lambda k: (k.split("__")[0], int(k.split("__")[-1])))
    regot = 0
    for key in keys:
        url, place = by_index[key]
        path = os.path.join(OUT, key + ".jpg")
        if not os.path.exists(path):
            continue
        raw = None
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
        except Exception as e:
            print("не скачался кадр:", key, str(e)[:80])
            continue
        if os.path.exists(path) and not os.path.exists(os.path.join(BACKUP, key + ".jpg")):
            shutil.copy2(path, os.path.join(BACKUP, key + ".jpg"))
        save(url, path)
        regot += 1
    print("кадров по номеру точки:", regot)

    shots = pin_shots()
    classes = json.load(open(os.path.join(OUT, "CLASSES.json"), encoding="utf-8"))
    sources = json.load(open(os.path.join(OUT, "WIKI_SOURCES.json"), encoding="utf-8"))
    got = dropped = missed = 0
    for key in MG_KEYS:
        if key in by_index:
            continue          # кадр своей точки уже стоит, «ближайший» его бы затёр
        url, place = shots.get(key, ("", ""))
        path = os.path.join(OUT, key + ".jpg")
        if not url:
            print("нет кадра MapGenie:", key)
            missed += 1
            continue
        if os.path.exists(path) and not os.path.exists(os.path.join(BACKUP, key + ".jpg")):
            shutil.copy2(path, os.path.join(BACKUP, key + ".jpg"))
        save(url, path)
        classes[key + ".jpg"] = {"place": True, "by": "mapgenie", "note": place}
        sources[key + ".jpg"] = {"page": "", "file": "mapgenie", "url": url}
        got += 1
    for key in NONE_KEYS:
        path = os.path.join(OUT, key + ".jpg")
        if not os.path.exists(path):
            continue
        if not os.path.exists(os.path.join(BACKUP, key + ".jpg")):
            shutil.copy2(path, os.path.join(BACKUP, key + ".jpg"))
        shutil.move(path, os.path.join(BACKUP, key + ".jpg"))
        classes[key + ".jpg"] = {"place": False, "by": "review", "note": "вид региона, точки не видно"}
        dropped += 1
    json.dump(classes, open(os.path.join(OUT, "CLASSES.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(sources, open(os.path.join(OUT, "WIKI_SOURCES.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("кадры точек:", got, "| убрано видов:", dropped, "| без кадра MapGenie:", missed)


if __name__ == "__main__":
    main()