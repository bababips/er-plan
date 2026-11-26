"""Проверка иконок: у каждого предмета своя, и её происхождение записано.

Смысл. Иконки когда-то набирались подбором картинок: пять талисманов делили один арт, а «зелёный
черепаший талисман» нёс чужую картинку — на карте его не узнавали. Теперь проверка отвечает на три
вопроса и падает, если ответ неверный:

1. у каждого предмета есть файл `media/icons/<slug>.png`;
2. рядом лежит запись о происхождении (`SOURCES.json`), и имя файла на вики называет этот же предмет
   (кроме случая, когда у предмета нет своей иконки и запись помечена `generic`);
3. ни два предмета не показывают один и тот же файл (побайтово), и ни одного лишнего файла в папке нет.

Код выхода 1 при любой ошибке.
"""
import hashlib
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(HERE, "media", "icons")
SOURCES = os.path.join(ICONS, "SOURCES.json")


def slug(n):
    s = unicodedata.normalize("NFD", n)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("'", "").replace("’", "").replace("-", " ")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def norm(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def main():
    items = json.load(open(os.path.join(HERE, "er_items.json"), encoding="utf-8"))
    src = json.load(open(SOURCES, encoding="utf-8")) if os.path.exists(SOURCES) else {}
    bad, warn = [], []
    seen = {}

    for it in items:
        sl = slug(it["name"])
        p = os.path.join(ICONS, sl + ".png")
        if not os.path.exists(p):
            bad.append((it["name"], "нет файла иконки media/icons/%s.png" % sl))
            continue
        rec = src.get(sl)
        if not rec:
            bad.append((it["name"], "нет записи о происхождении иконки"))
            continue
        if rec.get("item") != it["name"]:
            bad.append((it["name"], "иконка записана на другой предмет: %r" % rec.get("item")))
        fname = rec.get("file", "")
        want = norm(it["name"].replace(" (Ash of War)", ""))
        if not rec.get("generic") and want not in norm(fname.replace("File:", "")):
            bad.append((it["name"], "файл иконки не называет предмет: %r" % fname))
        if not fname.lower().endswith(".png"):
            warn.append((it["name"], "источник иконки не PNG: %r" % fname))
        h = hashlib.md5(open(p, "rb").read()).hexdigest()
        if h in seen and not rec.get("generic"):
            bad.append((it["name"], "та же самая иконка, что у %r" % seen[h]))
        seen.setdefault(h, it["name"])

    slugs = {slug(i["name"]) for i in items}
    orphans = sorted(f[:-4] for f in os.listdir(ICONS)
                     if f.endswith(".png") and not f.startswith("_") and f[:-4] not in slugs)
    for o in orphans:
        bad.append((o, "файл иконки, за которым нет предмета"))

    print("иконок проверено: %d | записей о происхождении: %d | лишних файлов: %d"
          % (len(items), len(src), len(orphans)))
    for name, why in bad:
        print("ОШИБКА:", name, "—", why)
    for name, why in warn[:10]:
        print("предупреждение:", name, "—", why)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
