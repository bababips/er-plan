"""Кадры мест с MapGenie → media/shots/places/<ключ>.jpg

Ключ совпадает с ключом кадра-кропа, поэтому build.py находит снимок по тому же правилу,
что и карту точки: <slug>__<i> для наземных, dlc__<slug>__<i> для Земель теней,
ug__<slug>__<i> для подземных (там метки на листе нет, но фото места есть).

Правило выбора — правило Влада: кадр показывает САМО МЕСТО в игре. Снимок с открытым меню
(инвентарь, карта, журнал) не годится: в нём место закрыто панелью. Такие файлы не удаляются
молча — скрипт печатает их, а список исключений лежит в SKIP.
"""
import json, os, io, sys, urllib.request
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "media")
OUT = os.path.join(MEDIA, "shots", "places")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Referer": "https://mapgenie.io/"}

# кадры, которые показывают меню, а не место. Формат: ключ файла -> причина.
SKIP = {
    "terra-magica__0": "инвентарь закрывает половину кадра",
    "fingerprint-armor__0": "скриншот карты с подсказкой, а не место",
    "somberstone-miners-bell-bearing__2": "скриншот карты с карточкой предмета",
    "somberstone-miners-bell-bearing__3": "скриншот карты, место не видно",
    "ug__golden-seed__2": "кадр почти чёрный, место не читается",
}

WIDTH = 1280


def load(name):
    p = os.path.join(MEDIA, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def fetch(url):
    r = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(r, timeout=45).read()


def save(raw, path):
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > WIDTH:
        im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    im.save(path, "JPEG", quality=82, optimize=True)
    return os.path.getsize(path)


def main():
    mg = load("mg_pins.json")
    dlc = load("dlc_pins.json")
    off = load("off_map.json")
    off = off if isinstance(off, list) else []

    jobs = []
    for sl, pts in mg.items():
        for i, p in enumerate(pts):
            if p.get("m"):
                jobs.append((f"{sl}__{i}", p["m"]))
    for sl, pts in dlc.items():
        for i, p in enumerate(pts):
            if p.get("m"):
                jobs.append((f"dlc__{sl}__{i}", p["m"]))

    # подземные: ключ по порядку точки у предмета, как off_map идёт в карточке
    seen = {}
    for o in off:
        if not o.get("m"):
            continue
        j = seen.get(o["item"], 0)
        seen[o["item"]] = j + 1
        jobs.append((f"ug__{o['item']}__{j}", o["m"]))

    os.makedirs(OUT, exist_ok=True)
    made = skipped = failed = 0
    for key, url in jobs:
        if key in SKIP:
            skipped += 1
            continue
        dst = os.path.join(OUT, key + ".jpg")
        if os.path.exists(dst) and os.path.getsize(dst) > 2000:
            skipped += 1
            continue
        try:
            save(fetch(url), dst)
            made += 1
        except Exception as e:
            failed += 1
            print("  не взялось:", key, url, e)
    have = len([f for f in os.listdir(OUT) if f.endswith(".jpg")])
    print(f"кадров мест: скачано {made}, уже было {skipped}, ошибок {failed}, в папке {have} из {len(jobs)} заявленных")
    if SKIP:
        print("исключены по причине «в кадре меню»:")
        for k, why in sorted(SKIP.items()):
            print(f"  {k} — {why}")


if __name__ == "__main__":
    main()
