#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Как предмет достаётся и есть ли путь, кроме убийства.

Два знака на карте:
    черепок  — единственный путь убить: квест, лавка и другое место отсутствуют;
    вопрос   — убить можно, но есть другой путь (квест, выбор стороны, другое место).

Запуск: python acq.py  ->  media/acq.json
        {"items": {slug: {k, w, alt?, note?}}, "points": {"slug@Place": {k, w, alt?, note?}}}

k:   npc | boss | enemy | corpse | shop
alt: предложение о другом пути; есть alt — знак «?», нет alt — «☠»

`verify_pins.py` проверяет, что каждая точка с «падает с» размечена, что запись без метки
не висит и что знак соответствует данным (alt есть — вопрос, alt нет — черепок).
"""
import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(HERE, "map.html")
OUT = os.path.join(HERE, "media", "acq.json")

SEED_ALT = "Семян на карте 35, а нужно 30 — это можно пропустить."
STONE_ALT = "Камней памяти на карте семь — можно взять другие."
SMITH_ALT = ("Всего таких обвязок четыре, по одной на каждый уровень камней ковки — "
             "нужны все, одна другую не заменяет.")
SOMBER_ALT = ("Всего таких обвязок пять, по одной на каждый уровень тёмных камней — "
              "нужны все, одна другую не заменяет.")

# --- предмет целиком -------------------------------------------------------
ITEMS = {
    "repeating-thrust": ("boss", "Ночной всадник на мосту у озера Агил"),
    "hoarfrost-stomp": ("enemy", "невидимый жук в мелкой воде юго-восточнее поместья Кария"),
    "carian-piercer": ("enemy", "жук во дворе с пальцекрысами в поместье Кария"),
    "lorettas-greatbow": ("boss", "Лоретта, королевский рыцарь"),
    "academy-glintstone-staff": ("npc", "Топс, чародей в церкви Ирит", {
        "alt": "Топса убивать не нужно: закончи его цепочку — он отдаст посох сам.",
        "note": "Мирный NPC и владелец лавки камней: убийство необратимо."}),
    "godfrey-icon": ("boss", "Годефрой Сшитый, вечная темница Золотой линии"),
    "greenburst-crystal-tear": ("boss", "аватар Эрдтри в малых катакомбах Эрдтри"),
    "magic-shrouding-cracked-tear": ("boss", "аватар Эрдтри у деревни Пламени безумия"),
    "fingerprint-armor": ("boss", "Вайк, рыцарь Круглого стола"),
    "gravekeeper-cloak": ("enemy", "дуэлянты в Лейнделле и на плато Альтус"),
    "lazuli-robe": ("enemy", "колдуны-лазуриты"),
    "blue-silver-mail-armor": ("enemy", "альбинаурские лучники на волках"),
    "raya-lucarian-robe": ("enemy", "колдуны Райя Лукария"),
    "golden-vow-ash-of-war": ("enemy", "рыцарь-копейщик Годрика в катакомбах Смерти"),
    "braided-cord-robe": ("boss", "мстительный Рогатый у Шэдоу-Кип", {
        "alt": "Есть выбор стороны: поможешь Леде — Рогатый нападает; встанешь за него — "
               "одеяние не выпадет вовсе."}),
    # обвязки не взаимозаменяемы: каждая открывает свой уровень камней у близнецов-дев,
    # поэтому «можно не брать» — неправда, и знак у них черепок, а не вопрос
    "smithing-stone-miners-bell-bearing": ("boss", "кристаллит в тоннеле Райя Лукария", {
        "note": SMITH_ALT}),
    "somberstone-miners-bell-bearing": ("boss", "падающий зверь в тоннеле Селлии", {
        "note": SOMBER_ALT}),
    "lord-of-bloods-robe": ("shop", "Эния за поминание Мога"),
    "rellanas-armor": ("shop", "Эния за 15 000 рун после Релланы"),
    "carian-regal-scepter": ("shop", "Эния за поминание Ренналы"),
    "golden-seed": None,
    "memory-stone": None,
    "talisman-pouch": None,
    "sacred-tear": None,
}

# --- отдельные точки --------------------------------------------------------
POINTS = {
    "golden-seed@Limgrave": ("npc", "Кеннет Хейт", {
        "alt": SEED_ALT,
        "note": "Мирный NPC и начало его цепочки: убьёшь — она оборвётся."}),
    "golden-seed@Fringefolk Hero's Grave": ("boss", "язвенный древесный дух", {"alt": SEED_ALT}),
    "golden-seed@Stormveil Castle": ("boss", "язвенный древесный дух под замком", {"alt": SEED_ALT}),
    "golden-seed@Subterranean Shunning-Grounds": ("boss", "язвенный древесный дух в нижней части Лейнделла", {"alt": SEED_ALT}),
    "golden-seed@Minor Erdtree Church": ("boss", "язвенный древесный дух у внешней стены", {"alt": SEED_ALT}),
    "golden-seed@Giants' Mountaintop Catacombs": ("boss", "язвенный древесный дух в катакомбах", {"alt": SEED_ALT}),
    "golden-seed@War-Dead Catacombs": ("boss", "гнилой древесный дух в катакомбах павших воинов", {"alt": SEED_ALT}),
    "golden-seed@Elphael, Brace of the Haligtree": ("boss", "язвенный древесный дух в гнилом пруду", {"alt": SEED_ALT}),
    "golden-seed@Stormhill Shack": ("corpse", "", {"note": "Награда за просьбу Родерики — никого убивать не нужно."}),
    "memory-stone@Academy of Raya Lucaria": ("boss", "красный волк Радагона", {"alt": STONE_ALT}),
    "memory-stone@Hermit Village": ("boss", "королева полулюдей в деревне отшельников", {"alt": STONE_ALT}),
    "talisman-pouch@Stormhill Shack": ("boss", "Маргит, падший предвестник"),
    "talisman-pouch@Leyndell, Royal Capital": ("boss", "Годфри, первый эльденский лорд"),
    # источник у этих точек уже назван в строке маршрута — второй раз его не повторяем
    "smithing-stone-miners-bell-bearing@Raya Lucaria Crystal Tunnel": ("boss", "", {"note": SMITH_ALT}),
    "smithing-stone-miners-bell-bearing@Crumbling Farum Azula": ("boss", "", {"note": SMITH_ALT}),
    "somberstone-miners-bell-bearing@Sellia Crystal Tunnel": ("boss", "", {"note": SOMBER_ALT}),
    "somberstone-miners-bell-bearing@Altus Tunnel": ("boss", "", {"note": SOMBER_ALT}),
    "sacred-tear@Stormcaller Church": ("corpse", "", {"note": "У подножия статуи — просто лежит."}),
}


def slug(n):
    s = unicodedata.normalize("NFD", n.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def main():
    html = open(MAP, encoding="utf-8").read()
    mk = json.loads(re.search(r"var MK=(\[.*?\]);", html, re.S).group(1))

    def pack(k, w, extra=None):
        rec = {"k": k, "w": w}
        extra = extra or {}
        for f in ("alt", "note"):
            if extra.get(f):
                rec[f] = extra[f]
        rec["sign"] = "q" if rec.get("alt") else "skull"
        return rec

    out = {"_note": "как достаётся предмет и есть ли путь кроме убийства. "
                    "alt есть -> знак «?», alt нет -> «☠». Правится здесь, не в build.py.",
           "items": {}, "points": {}}
    for sl, v in ITEMS.items():
        if v:
            out["items"][sl] = pack(v[0], v[1], v[2] if len(v) > 2 else None)
    for key, v in POINTS.items():
        out["points"][key] = pack(v[0], v[1], v[2] if len(v) > 2 else None)

    kill = re.compile(r"падает с|выпадает|награда за победу|убить", re.I)
    missing = []
    for m in mk:
        txt = " ".join(filter(None, [m.get("rt") or "", m.get("pd") or ""]))
        if not kill.search(txt):
            continue
        if slug(m["n"]) + "@" + (m.get("pl") or "") in out["points"] or slug(m["n"]) in out["items"]:
            continue
        missing.append(f'{m["n"]} @ {m.get("pl")}: {txt[:80]}')

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    all_rec = list(out["items"].values()) + list(out["points"].values())
    print(f'записей: предметов {len(out["items"])}, точек {len(out["points"])}; '
          f'черепок: {sum(1 for r in all_rec if r["sign"] == "skull")}, '
          f'вопрос: {sum(1 for r in all_rec if r["sign"] == "q")}')
    if missing:
        print("БЕЗ ЗАПИСИ (" + str(len(missing)) + "):")
        for x in missing:
            print("  !", x)
    else:
        print("все метки с «падает с» размечены")


if __name__ == "__main__":
    main()
