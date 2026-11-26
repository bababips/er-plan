#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Точные координаты предметов с публичной карты MapGenie (api/v1/maps/413/data).
Пины ставятся по настоящим точкам предметов, а не по центрам ориентиров.

Запуск: python mgpins.py   ->  media/mg_pins.json  {slug: [{x, y, place}, ...]}

Координаты MapGenie (lon, lat) переводятся в пиксели нашей карты 9645x9119
аффинным преобразованием, подобранным по 270 ориентирам, чьи имена совпадают
в обоих источниках (медианная ошибка ~6-9 px).
"""
import json, os, re, unicodedata, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = "D:/Caches/Temp/mg413.json"
URL = "https://mapgenie.io/api/v1/maps/413/data"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/157 Safari/537.36", "Accept": "application/json"}
FULL_W, FULL_H = 9645, 9119


def slug(n):
    # та же нормализация, что в build.py и pins.py: иначе «Great Épée» даёт здесь
    # "great-p-e", а в сборке "great-epee", и точная точка молча теряется
    s = unicodedata.normalize("NFD", n.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def norm(s):
    # диакритика нормализуется: «Great Épée» в данных и «Great Épée» на карте
    # могут отличаться способом записи É, и exact-match молча не срабатывает
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[’']", "", s).replace("-", " ").lower().strip()


def data():
    if not os.path.exists(CACHE):
        raw = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=120).read()
        open(CACHE, "wb").write(raw)
    return json.load(open(CACHE, encoding="utf-8"))


def fit(loc, landmarks):
    pts = [(float(L["longitude"]), float(L["latitude"]), landmarks[L["title"]]["x"], landmarks[L["title"]]["y"])
           for L in loc if L["title"] in landmarks]
    A = np.array([[p[0], p[1], 1] for p in pts])
    cx = np.linalg.lstsq(A, np.array([p[2] for p in pts]), rcond=None)[0]
    cy = np.linalg.lstsq(A, np.array([p[3] for p in pts]), rcond=None)[0]
    return cx, cy, len(pts)


# MapGenie расходится с игрой в названии одного скина: «Funereal Knight» против
# «Funereal Night». Без этого списка точка молча теряется.
ALIAS = {
    "Spectral Steed Regalia: Funereal Night": "Spectral Steed Attire: Funereal Knight",
}

SETS = {
    "Azur's Glintstone Robe": "Azur’s Glintstone Set",
    "Black Knife Armor": "Black Knife Set",
    "Blue Silver Mail Armor": "Blue Silver Set",
    "Carian Knight Armor": "Carian Knight Set",
    "Fia's Robe": "Fia's Set",
    "Fingerprint Armor": "Fingerprint Set",
    "Lusat's Glintstone Crown": "Lusat's Set",
    "Lusat's Robe": "Lusat's Set",
    "Preceptor's Big Hat": "Preceptor's Set",
    "Spellblade's Pointed Hat": "Spellblade's Set",
    "Gravekeeper Cloak": "Rotten Gravekeeper Cloak",
    "Lazuli Robe": "Lazuli Glintstone Crown",
    "Golden Vow (Ash of War)": "Ash of War: Golden Vow",
}
TIERS = {
    "Smithing-Stone Miner's Bell Bearing": "Smithing-Stone Miner's Bell Bearing [%d]",
    "Somberstone Miner's Bell Bearing": "Somberstone Miner's Bell Bearing [%d]",
}
TIER_COUNT = {"Smithing-Stone Miner's Bell Bearing": 4, "Somberstone Miner's Bell Bearing": 5}

# Подземные реки живут в своей системе координат и за пределы листа не проецируются.
# Такие точки ставим по ориентиру подземного края, который на листе есть, и честно называем.
# куда ведёт вход в каждое подземье: метка ставится у входа, а не у самого лута,
# и подпись говорит это прямым текстом
ENTRANCE = {
    "Siofra River": "Siofra River Well",
    "Siofra Aqueduct": "Siofra River Well",
    "Nokron, Eternal City": "Siofra River Well",
    "Ainsel River": "Ainsel River Well",
    "Ainsel River Main": "Ainsel River Well",
    "Nokstella, Eternal City": "Ainsel River Well",
    "Deeproot Depths": "Subterranean Shunning-Grounds",
    "Night's Sacred Ground": "Subterranean Shunning-Grounds",
    "Mohgwyn Palace": "Mohgwyn Palace",
    "Mohgwyn Dynasty Mausoleum": "Mohgwyn Palace",
}

UNDERGROUND = {
    "Siofra River": ["Siofra River", "Siofra Aqueduct", "Nokron, Eternal City", "Hallowhorn Grounds"],
    "Ainsel River": ["Ainsel River Main", "Nokstella, Eternal City", "Lake of Rot",
                     "Grand Cloister", "Uhl Palace Ruins"],
    "Deeproot Depths": ["Deeproot Depths", "Night's Sacred Ground"],
    "Mohgwyn Palace": ["Mohgwyn Palace", "Mohgwyn Dynasty Mausoleum"],
}



BY_TITLE = None
BY_NORM = None


def desc(L, n=240):
    """Строка MapGenie «где именно лежит» — то, что человек читает в карточке вместо общих слов."""
    t = (L.get("description") or "").replace("**", "")
    t = re.sub(r"\s+", " ", t).strip()
    # в описании MapGenie после места идут «Type:», «Weapon Skill:» — в карточке это шум
    t = re.split(r"\s*Type:\s*", t)[0]
    # ссылки mapgenie в описании — мусор в карточке: оставляем только текст
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", lambda m: m.group(1), t)
    return t[:n].rstrip(" ,;") if t else ""


def shot(L):
    """Первый опубликованный кадр места из карточки локации MapGenie ('' если его нет)."""
    for m in (L.get("media") or []):
        u = m.get("url") if isinstance(m, dict) else ""
        if u:
            return u
    return ""


def find_locations(it):
    """Локации MapGenie для предмета — тем же правилом, что и в main()."""
    name = it["name"]
    found = []
    if name in TIERS:
        for i in range(1, TIER_COUNT[name] + 1):
            found += BY_TITLE.get(TIERS[name] % i, [])
    for cand in (name, "Ash of War: " + name, SETS.get(name, ""), ALIAS.get(name, "")):
        if cand and cand in BY_TITLE and not found:
            found = BY_TITLE[cand]
    if not found:
        found = BY_NORM.get(norm(name), [])
    if not found and name in SETS:
        found = BY_NORM.get(norm(SETS[name]), [])
    return found


def main():
    d = data()
    loc = d["locations"]
    raw = json.load(open(os.path.join(HERE, "landmarks.json"), encoding="utf-8"))
    import collections
    cnt = collections.Counter(m["name"] for m in raw)
    landmarks = {m["name"]: m for m in raw
                 if cnt[m["name"]] == 1 and "GUGR" not in m.get("group", "")
                 and not m["group"].startswith(("PlaceName", "SubRegion"))}
    cx, cy, n = fit(loc, landmarks)
    print("калибровка по %d ориентирам" % n)

    def px(L):
        lon, lat = float(L["longitude"]), float(L["latitude"])
        return (round(cx[0] * lon + cx[1] * lat + cx[2], 1), round(cy[0] * lon + cy[1] * lat + cy[2], 1))

    by_title = collections.defaultdict(list)
    for L in loc:
        by_title[L["title"]].append(L)
    by_norm = collections.defaultdict(list)
    for t, v in by_title.items():
        by_norm[norm(t)] += v

    reg = {r["id"]: r["title"] for r in d.get("regions", [])}
    # landmarks.json и спроецированные точки живут в одном пространстве: y вверх от низа листа
    named = [(m["name"], m["x"], m["y"]) for m in landmarks.values()]

    def label(L, x, y):
        best, dist = None, 1e9
        for n_, lx, ly in named:
            dd = (lx - x) ** 2 + (ly - y) ** 2
            if dd < dist:
                best, dist = n_, dd
        if best and dist <= 260 ** 2:
            return best
        return reg.get(L.get("region_id"), L["title"])

    items = json.load(open(os.path.join(HERE, "er_items.json"), encoding="utf-8"))
    global BY_TITLE, BY_NORM
    BY_TITLE, BY_NORM = by_title, by_norm
    lm_by_name = {m["name"]: m for m in raw}
    ug_land = {}
    for m in raw:
        if "GUGR" in m.get("group", ""):
            ug_land.setdefault(m["name"], m)
    ug_used = {}
    offmap = []
    out, missing, dropped = {}, [], []
    for it in items:
        name = it["name"]
        found = []
        if name in TIERS:
            for i in range(1, TIER_COUNT[name] + 1):
                found += by_title.get(TIERS[name] % i, [])
        for cand in (name, "Ash of War: " + name, SETS.get(name, ""), ALIAS.get(name, "")):
            if cand and cand in by_title and not found:
                found = by_title[cand]
        if not found:
            found = by_norm.get(norm(name), [])
        if not found and name in SETS:
            found = by_norm.get(norm(SETS[name]), [])
        if not found:
            missing.append(name)
            continue
        places, seen = [], set()
        for L in found:
            key = (px(L), L["title"])
            if key in seen:
                continue
            seen.add(key)
            x, y = px(L)
            # подземные реки и Layer_GUGR живут в своей системе координат — такие точки
            # проецируются за пределы листа и врут, поэтому их не берём
            rname = reg.get(L.get("region_id"))
            if rname == "Roundtable Hold":
                continue      # Круглый стол не на листе карты
            if not (0 <= x <= FULL_W and 0 <= y <= FULL_H):
                anchors = [a for a in UNDERGROUND.get(rname, []) if a in ug_land]
                if not anchors:
                    dropped.append(L["title"])
                    continue
                ent = ENTRANCE.get(rname)
                offmap.append({"item": slug(name), "ug": rname, "d": desc(L),
                               "m": shot(L),
                               "entry": ent or "", "entry_pl": lm_by_name.get(ent, {}).get("x", 0)})
                continue
            places.append({"x": x, "y": y, "place": label(L, x, y), "d": desc(L), "m": shot(L)})
        out[slug(name)] = places

    json.dump(out, open(os.path.join(HERE, "media", "mg_pins.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(offmap, open(os.path.join(HERE, "media", "off_map.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("подземных точек без метки на листе: %d" % len(offmap))
    print("предметов с точными точками: %d из %d, точек всего: %d"
          % (len(out), len(items), sum(len(v) for v in out.values())))
    if missing:
        print("без координат MapGenie (%d): %s" % (len(missing), ", ".join(missing)))
    if dropped:
        print("отброшено точек вне листа карты (подземье): %d" % len(dropped))


if __name__ == "__main__":
    main()
