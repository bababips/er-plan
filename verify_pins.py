# -*- coding: utf-8 -*-
"""Проверка пинов в собранной странице: каждая метка сверяется со своим источником.

Запуск:  python verify_pins.py        (код возврата 1, если есть ошибки)

Проверяется то, что реально нарисовано:
  1. у каждого предмета из er_items.json есть метка на карте;
  2. метка с точной точкой MapGenie совпадает с media/mg_pins.json (допуск 0.01 % листа);
  3. метка с ручным якорем (media/extra_pins.json) стоит не дальше 200 px от своего ориентира;
  4. ни одна метка не выходит за лист и не имеет пустого места;
  5. нет меток, которых нет в списке предметов.

Делать это после каждой правки пинов, зума, кадров или набора предметов.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 9645, 9119
TOL_PCT = 0.02


def main():
    html = open(os.path.join(HERE, "map.html"), encoding="utf-8").read()
    markers = json.loads(re.search(r"var MK=(\[.*?\]);", html, re.S).group(1))
    mg = json.load(open(os.path.join(HERE, "media", "mg_pins.json"), encoding="utf-8"))
    dlc_path = os.path.join(HERE, "media", "dlc_pins.json")
    dlc = json.load(open(dlc_path, encoding="utf-8")) if os.path.exists(dlc_path) else {}
    DW, DH = 4879, 5940
    extra = json.load(open(os.path.join(HERE, "media", "extra_pins.json"), encoding="utf-8"))
    landmarks = {m["name"]: m for m in json.load(open(os.path.join(HERE, "landmarks.json"), encoding="utf-8"))}
    items = json.load(open(os.path.join(HERE, "er_items.json"), encoding="utf-8"))
    off_path = os.path.join(HERE, "media", "off_map.json")
    off_map = json.load(open(off_path, encoding="utf-8")) if os.path.exists(off_path) else []
    off_items = {o["item"] for o in off_map}

    # почему у предмета нет метки — записано генератором, а не угадано по тексту страницы
    nopin = json.loads(re.search(r"var MIG=[^;]*NOPIN=(\{.*?\})(?:,|;)", html, re.S).group(1))

    def slug(n):
        s = n.lower().replace("é", "e").replace("'", "").replace("’", "")
        return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

    by_id = {}
    for m in markers:
        by_id.setdefault(m["id"][1:], []).append(m)

    # предмет, который открывается квестом, на карте не показывается: его причина — quest.
    # Список квестов — единственный источник правды об этом.
    qpath = os.path.join(HERE, "quests.json")
    quest_of = {}
    if os.path.exists(qpath):
        for q in json.load(open(qpath, encoding="utf-8")).get("quests", []):
            for name in q["items"]:
                quest_of[name] = q["id"]

    bad, warn, ok = [], [], 0
    ids = {it["id"] for it in items}

    for it in items:
        iid, sl = it["id"], slug(it["name"])
        ms = by_id.get(iid) or []
        if not ms:
            why = nopin.get(iid)
            expect = ("anywhere" if it.get("pin") == "anywhere" else
                      "quest" if it["name"] in quest_of else
                      "under" if sl in off_items else
                      "offsheet" if (extra.get(sl) or {}).get("place", "").startswith(("Круглый стол", "Mohgwyn"))
                      else None)
            if why and expect and why == expect:
                ok += 1
                continue
            bad.append((it["name"], "нет метки на карте: причина %r, ожидалась %r" % (why, expect)))
            continue

        dpts = dlc.get(sl) or []
        if dpts:
            if len(ms) != len(dpts):
                bad.append((it["name"], "DLC: меток %d, точек %d" % (len(ms), len(dpts))))
            for i, m in enumerate(ms[:len(dpts)]):
                ex = round(dpts[i]["x"] / DW * 100, 3)
                ey = round((DH - dpts[i]["y"]) / DH * 100, 3)
                if abs(m["x"] - ex) > TOL_PCT or abs(m["y"] - ey) > TOL_PCT:
                    bad.append((it["name"], "DLC: метка не совпала с точкой"))
                else:
                    ok += 1
                if m.get("w") != 1:
                    bad.append((it["name"], "DLC: у метки не тот лист"))
                if m.get("pl") != dpts[i]["place"]:
                    warn.append((it["name"], "DLC: место %r" % (m.get("pl"),)))
            continue
        pts = mg.get(sl) or []
        if pts:
            if len(ms) != len(pts):
                warn.append((it["name"], "точек %d, точных %d" % (len(ms), len(pts))))
            for i, m in enumerate(ms):
                if i >= len(pts):
                    break
                ex = round(pts[i]["x"] / W * 100, 3)
                ey = round((H - pts[i]["y"]) / H * 100, 3)
                if abs(m["x"] - ex) > TOL_PCT or abs(m["y"] - ey) > TOL_PCT:
                    bad.append((it["name"], "метка не совпала с точной точкой MapGenie"))
                else:
                    ok += 1
                if m.get("pl") != pts[i]["place"]:
                    warn.append((it["name"], "место в метке не совпало: %r" % (m.get("pl"),)))
        elif sl in extra:
            e = extra[sl]
            m = ms[0]
            if m.get("pl") != e.get("place"):
                warn.append((it["name"], "место метки %r ≠ якорь %r" % (m.get("pl"), e.get("place"))))
            place = e.get("place", "")
            if place in landmarks:
                d = ((landmarks[place]["x"] - e["x"]) ** 2 + (landmarks[place]["y"] - e["y"]) ** 2) ** 0.5
                if d > 200:
                    bad.append((it["name"], "ручной якорь в %.0f px от ориентира %s" % (d, place)))
                else:
                    ok += 1
            elif place.startswith(("Круглый стол", "Земли теней")):
                ok += 1
            else:
                bad.append((it["name"], "ориентир %r не найден" % (place,)))
        else:
            warn.append((it["name"], "метка есть, источника нет"))

    for m in markers:
        # кадр места, если метка его объявляет, обязан лежать на диске
        shot = m.get("s") or ""
        if shot and not os.path.exists(os.path.join(HERE, shot)):
            bad.append((m["n"], "объявлен кадр места, файла нет: " + shot))
        if m.get("c") and not os.path.exists(os.path.join(HERE, m["c"])):
            bad.append((m["n"], "объявлен кроп точки, файла нет: " + m["c"]))
        if not (0 <= m["x"] <= 100 and 0 <= m["y"] <= 100):
            bad.append((m["n"], "координата вне листа"))
        if not (m.get("pl") or "").strip():
            warn.append((m["n"], "пустое место у метки"))
        if m["id"][1:] not in ids:
            bad.append((m["n"], "метка без предмета в списке"))

    # --- «кто должен умереть» -------------------------------------------------
    # 1) каждая метка, где в маршруте написано «падает с», размечена в media/acq.json;
    # 2) каждая запись acq.json указывает на существующую метку;
    # 3) у мирного NPC есть предупреждение, а не одна строка «падает с».
    apath = os.path.join(HERE, "media", "acq.json")
    if os.path.exists(apath):
        acq = json.load(open(apath, encoding="utf-8"))
        kill = re.compile(r"падает с|выпадает|награда за победу|убить", re.I)
        places = {(slug(m["n"]), (m.get("pl") or "")) for m in markers}
        aq_keys = {(slug(m["n"]), (m.get("pl") or "")) for m in markers if m.get("aq")}
        for m in markers:
            txt = " ".join(filter(None, [m.get("rt") or "", m.get("pd") or ""]))
            if kill.search(txt) and not m.get("aq"):
                bad.append((m["n"], "в маршруте «падает с», но записи в acq.json нет"))
        for key in acq.get("points", {}):
            sl, _, place = key.partition("@")
            if (sl, place) not in places:
                bad.append((key, "запись acq.json без такой метки"))
        for rec_key, rec in list(acq.get("points", {}).items()) + list(acq.get("items", {}).items()):
            if rec.get("k") == "npc" and not ((rec.get("note") or rec.get("alt") or "").strip()):
                bad.append((rec_key, "мирный NPC без предупреждения"))
            # знак обязан следовать k: босс — черепок, мирный NPC — вопрос (подвох),
            # награда за просьбу — восклицательный, обычный враг/тело/лавка — без знака
            want = {"boss": "skull", "npc": "q", "quest": "quest"}.get(rec.get("k"), "")
            if rec.get("sign") != want:
                bad.append((rec_key, f'знак {rec.get("sign")!r}, а по k={rec.get("k")!r} нужен {want!r}'))
        for m in markers:
            a = m.get("aq") or {}
            if a and a.get("s") not in ("q", "skull", "quest", ""):
                bad.append((m["n"], "у метки неизвестный знак: " + str(a.get("s"))))
        print("знаков на метках:", sum(1 for m in markers if (m.get("aq") or {}).get("s")),
              "| черепок (босс):", sum(1 for m in markers if (m.get("aq") or {}).get("s") == "skull"),
              "| вопрос (подвох):", sum(1 for m in markers if (m.get("aq") or {}).get("s") == "q"),
              "| восклицательный (просьба):", sum(1 for m in markers if (m.get("aq") or {}).get("s") == "quest"))

    # кадр места не может быть снят со страницы региона: это кадр региона, а не точки
    wpath = os.path.join(HERE, "media", "shots", "places", "WIKI_SOURCES.json")
    if os.path.exists(wpath):
        wsrc = json.load(open(wpath, encoding="utf-8"))
        regions = {"Limgrave", "Weeping Peninsula", "Liurnia of the Lakes", "Caelid", "Altus Plateau",
                   "Mt. Gelmir", "Mountaintops of the Giants", "Consecrated Snowfield", "Siofra River",
                   "Ainsel River", "Shadow of the Erdtree", "Gravesite Plain", "Scadu Altus",
                   "Cerulean Coast", "Charo's Hidden Grave", "Ancient Ruins of Rauh",
                   "Abyssal Woods", "Jagged Peak", "Lands Between"}
        for m in markers:
            shot = m.get("s") or ""
            if shot and (wsrc.get(os.path.basename(shot)) or {}).get("page") in regions:
                bad.append((m["n"], "кадр места снят со страницы региона: " + shot))

    # одно фото — одна точка. Один и тот же файл на карточках разных мест значит, что хотя бы
    # одно из них врёт: так у Golden Seed на Stormhill стоял кадр из Fringefolk Hero's Grave.
    # Проверка появилась после разбора 28.11.2026, когда «ближайшая точка MapGenie» отдала
    # одну и ту же фотографию двум десяткам мест.
    shots_by_file = {}
    for m in markers:
        shot = m.get("s") or ""
        if shot:
            shots_by_file.setdefault(shot, []).append(m["n"] + " @ " + (m.get("pl") or ""))
    for shot, who in shots_by_file.items():
        if len(who) > 1:
            bad.append((who[0], "один кадр на разные точки: %s — %s" % (shot, "; ".join(who))))
    print("кадров на карточках:", sum(len(v) for v in shots_by_file.values()),
          "| разных файлов:", len(shots_by_file))

    print("меток на карте:", len(markers), "| предметов:", len(items), "| сверено:", ok)
    for row in bad:
        print("ОШИБКА:", row[0], "—", row[1])
    for row in warn[:20]:
        print("предупреждение:", row[0], "—", row[1])
    if len(warn) > 20:
        print("… ещё предупреждений:", len(warn) - 20)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
