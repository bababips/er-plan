"""Вердикт по кадрам мест: этот кадр показывает МЕСТО или нет.

Два источника правды, в порядке силы:

1. **Происхождение** (`WIKI_SOURCES.json`): кадр скачан со страницы самого места и назван в честь
   места — значит, это место. То же правило, что у иконок: имя файла на источнике — доказательство.
   Исключение одно: скриншот карты или экрана загрузки на странице места местом не является.
2. **Зрение** (`DESCRIPTIONS.jsonl` от D:\\Tools\\image-vision): нужно только для старых кадров
   MapGenie, у которых происхождения нет.

Зачем переписано (22.11.2026). Первая версия решала по полю `kind` из общего промпта вкусового
профиля. Тот промпт отвечает на вопрос «что в кадре главное», а не «это место или предмет в руках»:
фигура в капюшоне на фоне настоящей локации получала `character_fullbody` и выбрасывалась. Итог —
0 кадров вики из 99 и 9 из 77. Модель отвечала на другой вопрос, и это была не её ошибка.

    python classify_places.py [описания.jsonl]
"""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "media", "shots", "places")
OUT = os.path.join(DIR, "CLASSES.json")
KEEP_KINDS = {"location", "interior"}

# на странице места иногда лежит карта подземелья или экран загрузки: это не вид места
NOT_PLACE = re.compile(r"(Legacy_Dungeon_Map|_Map_|loading_screen|Inventory|_Menu|HUD)", re.I)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.environ.get("TEMP", "."), "places-vision", "descriptions.jsonl")
    wiki_path = os.path.join(DIR, "WIKI_SOURCES.json")
    wiki = json.load(open(wiki_path, encoding="utf-8")) if os.path.exists(wiki_path) else {}
    vision = {}
    if os.path.exists(src):
        for line in open(src, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            name = os.path.basename(r.get("file", ""))
            if name:
                vision[name] = r

    data, why = {}, {"wiki": 0, "vision": 0, "не место": 0, "нет доказательства": 0}
    for f in sorted(x for x in os.listdir(DIR) if x.endswith(".jpg")):
        rec, reason = {"place": False, "by": "", "note": ""}, "нет доказательства"
        if f in wiki:
            fname = wiki[f]["file"]
            if NOT_PLACE.search(fname):
                reason, rec["note"] = "не место", "на странице места: " + fname
            else:
                rec.update(place=True, by="wiki", note=wiki[f]["page"] + " · " + fname)
                reason = "wiki"
        elif f in vision and (vision[f].get("kind") or "") in KEEP_KINDS:
            rec.update(place=True, by="vision",
                       note=(vision[f].get("subject") or "")[:120])
            reason = "vision"
        elif f in vision:
            reason, rec["note"] = "не место", (vision[f].get("subject") or "")[:120]
        data[f] = rec
        why[reason] += 1

    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists(src):
        shutil.copyfile(src, os.path.join(DIR, "DESCRIPTIONS.jsonl"))

    total = sum(1 for _ in os.listdir(DIR) if _.endswith(".jpg"))
    shown = sum(1 for v in data.values() if v["place"])
    print(f"кадров: {total} | показываются как место: {shown} | "
          f"со страницы места: {why['wiki']} | по зрению: {why['vision']} | "
          f"не место: {why['не место']} | без доказательства: {why['нет доказательства']}")


if __name__ == "__main__":
    main()
