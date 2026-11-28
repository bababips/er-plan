#!/usr/bin/env python
"""Builds index.html for the Elden Ring collection page.

Reads er_items.json (parsed once from the old page) plus the RU-name and region maps below.
Media: media/<slug>.webm (+ media/<slug>.jpg poster). Missing media falls back to the icon.

Run:  python build.py
"""
import json, os, re, html

HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS = os.path.join(HERE, 'er_items.json')
OUT = os.path.join(HERE, 'index.html')

# Общие отметки: маленький worker на Cloudflare (sync/worker.js + KV).
# Пусто — синхронизации в странице нет вовсе, Save/Load работают как раньше.
SYNC_API = "https://er-plan-sync.eldenringer.workers.dev/api/marks"
# A page opened without ?room= still joins this room: the browser copy of marks
# is a cache, the room is the copy that survives clearing site data. The code is
# printed in this repository, so it can never be a secret — it only names a bucket.
DEFAULT_ROOM = "lantern"
SYNC_LAYER = os.path.join(HERE, "sync", "sync_layer.js")

# A guide clip per item: a frame of the spot and a link at the second the thing is picked up.
# The search parts live in videos/ (SPEC.md there); one entry per item, `video: null` is an honest gap.
VIDEOS = {}
_vdir = os.path.join(HERE, "videos")
if os.path.isdir(_vdir):
    for _name in sorted(os.listdir(_vdir)):
        if not (_name.startswith("part-") and _name.endswith(".json")):
            continue
        try:
            with open(os.path.join(_vdir, _name), encoding="utf-8") as _f:
                for _e in json.load(_f):
                    if _e.get("video"):
                        VIDEOS[_e["id"]] = _e
        except Exception as _exc:
            print("videos: cannot read", _name, _exc)


def sync_js():
    # Слой общей комнаты вставляется после форматирования страницы, поэтому
    # фигурные скобки в нём обычные, а не удвоенные.
    if not SYNC_API or not os.path.exists(SYNC_LAYER):
        return ""
    src = open(SYNC_LAYER, encoding="utf-8").read()
    src = src.replace("__SYNC_API__", SYNC_API)
    return src.replace("__DEFAULT_ROOM__", DEFAULT_ROOM).rstrip()

# Как достаётся предмет: media/acq.json. Точка важнее предмета — одно семя лежит у дерева,
# другое падает с мирного NPC, и это разные решения для человека.
AQ_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media", "acq.json")
AQ = json.load(open(AQ_PATH, encoding="utf-8")) if os.path.exists(AQ_PATH) else {"items": {}, "points": {}}
AQ_POINTS, AQ_ITEMS = AQ.get("points", {}), AQ.get("items", {})


def aq_text(rec, generic=False):
    """Одна строка правды: кто умирает и есть ли подвох.

    generic — у предмета несколько точек, и назвать одну из них источником было бы враньём
    на всех остальных: говорим только «с босса», без конкретного места.
    """
    k, w = rec.get("k"), (rec.get("w") or "").strip()
    alt = (rec.get("alt") or "").strip()
    note = (rec.get("note") or "").strip()
    if k == "boss":
        # черепок: это босс, выбора нет — говорим не «когда брать», а «что придётся сделать»
        head = ('Босс в этом месте — без боя не забрать.' if (generic or not w)
                else f'Босс: {w}. Без боя не забрать.')
        return head + (" " + note if note else "")
    if k == "npc":
        # вопрос: убить можно, но это выбор — и вот чем он обойдётся
        if alt:
            return alt + (" " + note if note else "")
        return note or f'Мирный NPC: {w}. Убьёшь — его цепочка оборвётся.'
    if k == "quest":
        # восклицательный: награда за просьбу, убивать никого не надо
        head = f'Награда за просьбу: {w}.' if w else 'Награда за просьбу.'
        return head + (" " + note if note else "")
    if k == "enemy":
        # обычный враг — ни выбора, ни подвоха, поэтому и знака нет
        head = 'Падает с обычного врага в этом месте.' if (generic or not w) else f'Падает с {w}.'
        return head + (" " + note if note else "")
    if k == "corpse":
        return note or 'С тела: убивать никого не нужно.'
    if k == "shop":
        return f'Покупается: {w}.'
    return ""


KILLT = {sl: aq_text(rec) for sl, rec in AQ_ITEMS.items() if aq_text(rec)}

RU = {"Golden Seed": "Золотое семя", "Sacred Tear": "Священная слеза",
      "Memory Stone": "Камень памяти", "Talisman Pouch": "Мешочек для талисманов",
      "Smithing-Stone Miner's Bell Bearing": "Обвязка рудокопа: камни ковки",
      "Somberstone Miner's Bell Bearing": "Обвязка рудокопа: тёмные камни", 
 "Great Épée": "Большая шпага",
 "Misericorde": "Милосердие",
 "Dark Moon Greatsword": "Двуручный меч Тёмной луны",
 "Repeating Thrust": "Повторяющийся выпад",
 "Hoarfrost Stomp": "Топот инея",
 "Carian Grandeur": "Величие Карии",
 "Carian Retaliation": "Карийская кара",
 "Magic Glintblade": "Магический блистающий клинок",
 "Terra Magica": "Терра Магика",
 "Thops's Barrier": "Барьер Топса",
 "Carian Piercer": "Карийский пронзатель",
 "Glintstone Icecrag": "Ледяная глыба блистания",
 "Loretta's Greatbow": "Большой лук Лоретты",
 "Eternal Darkness": "Вечная тьма",
 "Meteorite Staff": "Метеоритный посох",
 "Academy Glintstone Staff": "Академический посох блистания",
 "Azur's Glintstone Staff": "Посох блистания Азура",
 "Carian Regal Scepter": "Карийский королевский скипетр",
 "Green Turtle Talisman": "Талисман зелёной черепахи",
 "Graven-School Talisman": "Талисман школы гравен",
 "Radagon Icon": "Икона Радагона",
 "Godfrey Icon": "Икона Годфри",
 "Graven-Mass Talisman": "Талисман гравен-массы",
 "Dragoncrest Greatshield Talisman": "Талисман большого щита драконьего герба",
 "Two-Headed Turtle Talisman": "Талисман двуглавой черепахи",
 "Flask of Wondrous Physick": "Фляга чудодейственного снадобья",
 "Greenburst Crystal Tear": "Кристальная слеза зелёного всплеска",
 "Magic-Shrouding Cracked Tear": "Треснувшая слеза магического покрова",
 "Azur's Glintstone Robe": "Мантия блистания Азура",
 "Black Knife Armor": "Доспех Чёрного ножа",
 "Blue Silver Mail Armor": "Кольчуга синего серебра",
 "Braided Cord Robe": "Мантия плетёного шнура",
 "Carian Knight Armor": "Доспех карийского рыцаря",
 "Dryleaf Robe": "Мантия сухого листа",
 "Fia's Robe": "Мантия Фии",
 "Fingerprint Armor": "Доспех отпечатков пальцев",
 "Gravekeeper Cloak": "Плащ хранителя могил",
 "Greathood": "Великий капюшон",
 "Lazuli Robe": "Лазуритовая мантия",
 "Lord of Blood's Robe": "Мантия Повелителя крови",
 "Lusat's Glintstone Crown": "Венец блистания Лузата",
 "Lusat's Robe": "Мантия Лузата",
 "Navy Hood": "Тёмно-синий капюшон",
 "Preceptor's Big Hat": "Большая шляпа наставника",
 "Raya Lucarian Robe": "Мантия Райи Лукарии",
 "Rellana's Armor": "Доспех Релланы",
 "Ruler's Robe": "Мантия правителя",
 "Spellblade's Pointed Hat": "Остроконечная шляпа заклинателя клинков",
 "Thiollier's Garb": "Одеяние Тиолье",
 "Claymore": "Клеймор",
 "Knight's Greatsword": "Рыцарский двуручник",
 "Milady": "Миледи",
 "Carian Glintstone Staff": "Карийский посох блистания",
 "Greatblade Phalanx": "Фаланга больших клинков",
 "Gavel of Haima": "Молот Хаймы",
 "Cannon of Haima": "Пушка Хаймы",
 "Adula's Moonblade": "Лунный клинок Адулы",
 "Ranni's Dark Moon": "Тёмная луна Ранни",
 "Zamor Ice Storm": "Ледяная буря Замора",
 "Meteorite": "Метеорит",
 "Meteorite of Astel": "Метеорит Астела",
 "Shard Spiral": "Спираль осколков",
 "Gravity Well": "Гравитационный колодец",
 "Gravitational Missile": "Гравитационный снаряд",
 "Blades of Stone": "Каменные клинки",
 "Rellana's Twin Moons": "Двойные луны Релланы",
 "Assassin's Cerulean Dagger": "Лазурный кинжал убийцы",
 "Stonebarb Cracked Tear": "Треснувшая слеза каменного шипа",
 "Lost Ashes of War": "Утраченный пепел войны",
}

# progression order of the world; index = how late the area is reached
# этапы прохождения: он читает мир как «до замка / после замка / после лифта»
STAGES = [
    ("Before Stormveil", ["Limgrave", "Weeping Peninsula", "Caelid"]),
    ("After Stormveil", ["Liurnia of the Lakes"]),
    ("Altus Plateau", ["Altus Plateau", "Mt. Gelmir"]),
    ("Leyndell", ["Leyndell"]),
    ("Mountaintops", ["Mountaintops of the Giants", "Consecrated Snowfield"]),
    ("Haligtree", ["Miquella's Haligtree", "Crumbling Farum Azula"]),
    ("Land of Shadow", ["Land of Shadow"]),
]

ZONES = ["Limgrave", "Weeping Peninsula", "Liurnia of the Lakes", "Caelid", "Altus Plateau",
         "Mt. Gelmir", "Leyndell", "Mountaintops of the Giants", "Consecrated Snowfield",
         "Miquella's Haligtree", "Crumbling Farum Azula", "Land of Shadow"]

REGION = {"Rock Sling": "Caelid", "Golden Seed": "All regions", "Sacred Tear": "All regions",
          "Memory Stone": "All regions", "Talisman Pouch": "All regions",
          "Smithing-Stone Miner's Bell Bearing": "All regions",
          "Somberstone Miner's Bell Bearing": "All regions", 
 "Great Épée": "Limgrave", "Misericorde": "Limgrave", "Repeating Thrust": "Limgrave",
 "Green Turtle Talisman": "Limgrave", "Flask of Wondrous Physick": "Limgrave",
 "Dark Moon Greatsword": "Liurnia of the Lakes", "Hoarfrost Stomp": "Liurnia of the Lakes",
 "Carian Grandeur": "Liurnia of the Lakes", "Carian Retaliation": "Liurnia of the Lakes",
 "Magic Glintblade": "Liurnia of the Lakes", "Terra Magica": "Liurnia of the Lakes",
 "Thops's Barrier": "Liurnia of the Lakes", "Carian Piercer": "Liurnia of the Lakes",
 "Glintstone Icecrag": "Liurnia of the Lakes", "Loretta's Greatbow": "Liurnia of the Lakes",
 "Academy Glintstone Staff": "Liurnia of the Lakes", "Azur's Glintstone Staff": "Liurnia of the Lakes",
 "Graven-School Talisman": "Liurnia of the Lakes", "Radagon Icon": "Liurnia of the Lakes",
 "Magic-Shrouding Cracked Tear": "Liurnia of the Lakes", "Carian Knight Armor": "Liurnia of the Lakes",
 "Lazuli Robe": "Liurnia of the Lakes", "Preceptor's Big Hat": "Liurnia of the Lakes",
 "Raya Lucarian Robe": "Liurnia of the Lakes", "Blue Silver Mail Armor": "Liurnia of the Lakes",
 "Carian Regal Scepter": "Liurnia of the Lakes",
 "Eternal Darkness": "Caelid", "Meteorite Staff": "Caelid",
 "Greenburst Crystal Tear": "Caelid", "Lusat's Glintstone Crown": "Caelid", "Lusat's Robe": "Caelid",
 "Godfrey Icon": "Altus Plateau", "Navy Hood": "Altus Plateau", "Ruler's Robe": "Altus Plateau",
 "Azur's Glintstone Robe": "Mt. Gelmir",
 "Gravekeeper Cloak": "Leyndell", "Fia's Robe": "Leyndell", "Lord of Blood's Robe": "Leyndell",
 "Spellblade's Pointed Hat": "Leyndell",
 "Fingerprint Armor": "Mountaintops of the Giants", "Greathood": "Mountaintops of the Giants",
 "Graven-Mass Talisman": "Consecrated Snowfield", "Black Knife Armor": "Consecrated Snowfield",
 "Dragoncrest Greatshield Talisman": "Miquella's Haligtree",
 "Two-Headed Turtle Talisman": "Land of Shadow", "Braided Cord Robe": "Land of Shadow",
 "Dryleaf Robe": "Land of Shadow", "Rellana's Armor": "Land of Shadow", "Thiollier's Garb": "Land of Shadow",
 "Claymore": "Limgrave", "Knight's Greatsword": "All regions",
 "Carian Glintstone Staff": "Liurnia of the Lakes", "Greatblade Phalanx": "Liurnia of the Lakes",
 "Gavel of Haima": "Liurnia of the Lakes", "Cannon of Haima": "Liurnia of the Lakes",
 "Adula's Moonblade": "Liurnia of the Lakes", "Ranni's Dark Moon": "Liurnia of the Lakes",
 "Meteorite": "Liurnia of the Lakes", "Shard Spiral": "Liurnia of the Lakes",
 "Gravity Well": "Liurnia of the Lakes", "Assassin's Cerulean Dagger": "Liurnia of the Lakes",
 "Stonebarb Cracked Tear": "Caelid",
 "Zamor Ice Storm": "Mountaintops of the Giants", "Meteorite of Astel": "Consecrated Snowfield",
 "Milady": "Land of Shadow", "Gravitational Missile": "Land of Shadow",
 "Blades of Stone": "Land of Shadow", "Rellana's Twin Moons": "Land of Shadow",
 "Lost Ashes of War": "All regions",
}

QUESTS = []
_qpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quests.json")
if os.path.exists(_qpath):
    QUESTS = json.load(open(_qpath, encoding="utf-8")).get("quests", [])
# предмет -> квест, который его открывает. Такой предмет не получает метки на карте:
# на карте только то, куда можно прийти и забрать.
QUEST_OF = {name: q for q in QUESTS for name in q["items"]}

# План сборки — отдельный файл, а не разметка в скрипте: тот же список читает icons.py,
# когда иконки для пунктов плана нет в каталоге. Пункт плана живёт и без метки на карте.
_plan_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan.json")
PLAN = json.load(open(_plan_path, encoding="utf-8")) if os.path.exists(_plan_path) else {}

SECTIONS = [("weapon", "Weapons"), ("ash", "Ashes of War"), ("sorcery", "Sorceries"),
            ("talisman", "Talismans"), ("flask", "Flask"), ("tear", "Crystal Tears"),
            ("armor", "Armor"), ("steed", "Steed"), ("essence", "Essentials")]

KIND2SEC = {"Essentials": "essence", "Оружие": "weapon", "Пепел войны": "ash", "Колдунство": "sorcery", "Посох": "weapon",
            "Талисман": "talisman", "Предмет": "flask", "Слеза": "tear", "Броня": "armor",
            "Скакун": "steed"}

KIND_EN = {"essence": "Essential", "weapon": "Weapon", "ash": "Ash of War", "sorcery": "Sorcery", "staff": "Staff",
           "talisman": "Talisman", "flask": "Item", "tear": "Crystal Tear", "armor": "Armor",
           "steed": "Steed Regalia"}


def slug(name):
    s = name.lower()
    s = s.replace("é", "e").replace("'", "").replace("’", "")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def esc(t):
    return html.escape(t or "")


_SHOT_WH = {}


def shot_wh(rel):
    """Ширина и высота кадра в пикселях. Браузеру они нужны заранее: по ним он держит место,
    пока картинка грузится, и карточка не прыгает вверх-вниз на «до/после»."""
    if rel in _SHOT_WH:
        return _SHOT_WH[rel]
    wh = (0, 0)
    try:
        from PIL import Image
        with Image.open(os.path.join(HERE, rel)) as im:
            wh = im.size
    except Exception:
        pass
    _SHOT_WH[rel] = wh
    return wh


def split_meta(item, sec):
    """Splits the wiki 'effect' blob into a short stat line and a description sentence."""
    eff = (item.get("effect") or "").strip()
    parts = [p.strip(" ·") for p in re.split(r"\s*·\s*", eff) if p.strip(" ·")]
    stats, desc = [], []
    for p in parts:
        if re.match(r"^(Skill|FP)\b", p, re.I):
            stats.append(p)
        else:
            desc.append(p)
    if sec in ("weapon", "staff") and not stats:
        desc = [d for d in desc if d.lower() != "skill: no skill"]
    return stats, " ".join(desc)


MOVE_LABEL = {"regular": "Regular attack", "strong": "Strong attack", "charge": "Charged attack",
              "guard-counter": "Guard counter", "rolling": "Rolling attack", "feint": "Feint attack",
              "crouching": "Crouching attack", "backstep": "Backstep attack", "guarding": "Guarding attack"}

MAP_SLUG = {"Limgrave": "limgrave", "Weeping Peninsula": "weeping-peninsula",
            "Liurnia of the Lakes": "liurnia-of-the-lakes", "Caelid": "caelid",
            "Altus Plateau": "altus-plateau", "Mt. Gelmir": "mt-gelmir", "Leyndell": "leyndell",
            "Mountaintops of the Giants": "mountaintops-of-the-giants",
            "Consecrated Snowfield": "consecrated-snowfield"}


def scan_clips(name):
    """All clips for an item: the base one, then any <slug>--<move>.webm variants."""
    sl = slug(name)
    out = []
    base = os.path.join(HERE, "media", sl + ".webm")
    if os.path.exists(base):
        out.append(("Skill", "media/" + sl + ".webm", "media/" + sl + ".jpg"))
    order = {"regular": 0, "strong": 1, "charge": 2, "guard-counter": 3, "rolling": 4}
    vfiles = [f for f in os.listdir(os.path.join(HERE, "media")) if f.startswith(sl + "--") and f.endswith(".webm")]
    vfiles.sort(key=lambda f: (order.get(f[len(sl) + 2:-5], 9), f))
    for f in vfiles:
        if True:
            move = f[len(sl) + 2:-5]
            poster = os.path.join(HERE, "media", f[:-5] + ".jpg")
            out.append((MOVE_LABEL.get(move, move.replace("-", " ").capitalize()),
                        "media/" + f, ("media/" + f[:-5] + ".jpg") if os.path.exists(poster) else ""))
    return out


def build_media_prefix(name):
    sl = slug(name)
    webm = os.path.join(HERE, "media", sl + ".webm")
    if not os.path.exists(webm):
        variants = sorted((f for f in os.listdir(os.path.join(HERE, "media"))
                           if f.startswith(sl + "--") and f.endswith(".webm")),
                          key=lambda f: (0 if f.endswith("--regular.webm") else 1, f))
        if variants:
            f = variants[0]
            poster = os.path.join(HERE, "media", f[:-5] + ".jpg")
            return "media/" + f, ("media/" + f[:-5] + ".jpg") if os.path.exists(poster) else ""
    jpg = os.path.join(HERE, "media", sl + ".jpg")
    if os.path.exists(webm):
        return "media/" + sl + ".webm", ("media/" + sl + ".jpg") if os.path.exists(jpg) else ""
    old = {"repeating-thrust": "media/repeating-thrust.webp",
           "hoarfrost-stomp": "media/hoarfrost-stomp.webp",
           "carian-grandeur": "media/carian-grandeur.webp"}
    if sl in old and os.path.exists(os.path.join(HERE, old[sl].split("/")[1])):
        return old[sl], ""
    # статичный игровой кадр вместо клипа, если он есть
    for ext in (".webp", ".jpg", ".png"):
        shot = os.path.join(HERE, "media", "shots", sl + ext)
        if os.path.exists(shot):
            return "media/shots/" + sl + ext, ""
    return "", ""


def main():
    items = json.load(open(ITEMS, encoding="utf-8"))
    pins_path = os.path.join(HERE, "media", "pins.json")
    pins_meta = json.load(open(pins_path, encoding="utf-8")) if os.path.exists(pins_path) else {}
    for it in items:
        it["sec"] = KIND2SEC.get(it["kind"], "armor")
        # иконка шапки карточки: файл со страницы предмета, base64 — только запасной путь.
        # Раньше шапка брала только base64, и у новых предметов в ней стояла битая картинка.
        _ic = "media/icons/" + slug(it["name"]) + ".png"
        it["_icon"] = _ic if os.path.exists(os.path.join(HERE, _ic)) else (it.get("icon") or "")
        it["region"] = REGION.get(it["name"], ZONES[0])
        it["ru"] = RU.get(it["name"], "")
        it["order"] = it["rank"] * 100 + it["avail"]
        it["stats"], it["desc"] = split_meta(it, it["sec"])
        w = (it.get("where") or "").strip()
        for pref in (it["region"], it["region"].split(" of ")[0]):
            if pref and w.lower().startswith(pref.lower() + " "):
                w = w[len(pref):].strip()
                break
        it["where"] = w[:1].upper() + w[1:] if w else w
        it["media"], it["poster"] = build_media_prefix(it["name"])

    by_type, by_zone, by_name = {}, {}, {}
    for it in items:
        by_name[it["name"]] = it
        if it["name"] in QUEST_OF:
            continue          # такой предмет показывается под своим квестом, не в категории
        by_type.setdefault(it["sec"], []).append(it)
        by_zone.setdefault(it["region"], []).append(it)

    def tile(it):
        return (f'<button class="tile" type="button" data-card="k{it["id"]}" '
                f'data-order="{it["order"]}" data-secorder="{it["secorder"]}">'
                f'<span class="tile-ic"><img alt="" src="{{ICON_{it["id"]}}}"></span>'
                f'<span class="tile-name">{esc(it["name"])}</span></button>')

    # icons are stored in er_items.json as base64 data URIs (parsed once from the first build)
    fallback = next((i["icon"] for i in items if i.get("icon")), "")
    for it in items:
        it.setdefault("icon", fallback)

    WATCH_SVG = ('<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true">'
                 '<path fill="currentColor" d="M21.6 7.2a2.5 2.5 0 0 0-1.76-1.77C18.28 5 12 5 12 5'
                 's-6.28 0-7.84.43A2.5 2.5 0 0 0 2.4 7.2C2 8.77 2 12 2 12s0 3.23.4 4.8a2.5 2.5 0 0 0 1.76 1.77'
                 'C5.72 19 12 19 12 19s6.28 0 7.84-.43a2.5 2.5 0 0 0 1.76-1.77C22 15.23 22 12 22 12'
                 's0-3.23-.4-4.8z"/><path fill="#0b0b0c" d="M10 15.2V8.8l5.4 3.2-5.4 3.2z"/></svg>')

    TICK = ('<svg viewBox="0 0 16 16" width="11" height="11">'
            '<path d="M3 8.5l3.2 3.2L13 4.9" fill="none" stroke="currentColor" stroke-width="2.2" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    def card(it):
        q = esc(it["name"].replace(" ", "+"))
        meta = [it["region"], it["type"]]
        stats = [x for x in it["stats"] if "version of this spell" not in x.lower()]
        stats = [x for x in stats if not (x.lower().startswith("skill:")
                 and x.split(":", 1)[1].strip().lower() in
                 (it["name"].split(":")[-1].strip().lower(), "no skill", "-"))]
        statline = " · ".join(stats)
        clips = scan_clips(it["name"])
        it["has_strip"] = len(clips) > 1

        if it["media"]:
            if it["media"].endswith(".webm"):
                poster = f' poster="{it["poster"]}"' if it["poster"] else ""
                media = (f'<div class="shot-wrap"><video class="shot" muted loop playsinline preload="none" '
                         f'data-src="{it["media"]}"{poster}></video>')
                media += "</div>"
            else:
                media = f'<div class="shot-wrap"><img class="shot" alt="" src="{it["media"]}"></div>'
            if it["has_strip"]:
                chips = "".join(
                    f'<button class="vchip{" on" if i == 0 else ""}" type="button" data-src="{c[1]}" '
                    f'data-poster="{c[2]}">{esc(c[0])}</button>' for i, c in enumerate(clips))
                media += f'<div class="vstrip">{chips}</div>'
            head = media
            cls = "card"
            opener = ""
        else:
            head = (f'<div class="objhead"><span class="objart"><img alt="" src="{it["_icon"]}"></span>'
                    f'<div class="objtext">')
            cls = "card card--object"
            opener = ""

        own = '<span class="own">already yours</span>' if it.get("owned") else ""
        if dlc_pins.get(slug(it["name"])):
            own += '<span class="own">on the Realm of Shadow map</span>'
        if it["name"] in QUEST_OF:
            own += '<span class="own">квест · ' + esc(QUEST_OF[it["name"]]["name"]) + '</span>'
        elif it["id"] in no_pin:
            if off_by_item.get(slug(it["name"])):
                own += '<span class="own">под землёй · вне этой карты</span>'
            elif it["id"] in offsheet_place:
                where_chip = ("дворец Мохгвина" if offsheet_place[it["id"]].startswith("Mohgwyn")
                              else "Круглый стол")
                own += '<span class="own">вне карты · ' + where_chip + '</span>'
            else:
                own += '<span class="own">no pin on the map yet</span>'

        title = (f'<h3 id="t{it["id"]}">{esc(it["name"])}{own}</h3>'
                 f'<p class="meta">{esc(" · ".join(meta))}{(" · " + esc(statline)) if statline else ""}</p>'
                 + (f'<p class="desc">{esc(it["desc"])}</p>' if it["desc"] else ""))

        slugname = slug(it["name"])
        pinfile = os.path.join(HERE, "media", "pins", slugname + ".jpg")
        dlcfile = os.path.join(HERE, "media", "pins", "dlc__" + slugname + "__0.jpg")
        # у предмета Земель теней кадр берётся с их листа, даже если старый наземный файл остался
        if os.path.exists(dlcfile):
            pinfile = dlcfile
            slugname = "dlc__" + slugname + "__0"
        # блок точки осмыслен только там, где точка одна: у семян и слёз их тридцать,
        # и «PIN · Stormhill Shack» на карточке предмета было бы ложью
        item_sl0 = slug(it["name"])
        dpoints = dlc_pins.get(item_sl0) or []
        mpoints = mg_pins.get(item_sl0) or []
        singles = dpoints if dpoints else mpoints
        maptag = ""
        qrec = QUEST_OF.get(it["name"])
        if (not qrec and os.path.exists(pinfile) and len(singles) <= 1
                and not off_by_item.get(item_sl0) and it["id"] not in offsheet_place):
            if dpoints:
                p0, r0 = dpoints[0], (route_dlc.get(item_sl0, []) or [""])[0]
                shot0 = f"media/shots/places/dlc__{item_sl0}__0.jpg"
            elif mpoints:
                p0, r0 = mpoints[0], (route_pts.get(item_sl0, []) or [""])[0]
                shot0 = f"media/shots/places/{item_sl0}__0.jpg"
            else:
                info0 = extra_pins.get(item_sl0) or pins_meta.get(item_sl0) or {}
                p0, r0 = {"place": info0.get("place", "")}, ""
                shot0 = f"media/shots/places/{item_sl0}__0.jpg"
            place0 = p0.get("place", "")
            # тот же глаз, что и у метки: файл без вердикта «это место» на странице не появляется
            has_shot = bool(show_shot(shot0))
            sw, sh = shot_wh(shot0) if has_shot else (0, 0)
            dims = f' width="{sw}" height="{sh}"' if sw and sh else ""
            maptag = (f'<div class="pinblock">'
                      f'<p class="pinlabel">{("PIN · " + esc(place0)) if place0 else ""}</p>'
                      f'<span class="pinshot"{"" if has_shot else " hidden"}>'
                      f'<img alt="" loading="lazy"{dims}'
                      f'{(" src=\"" + shot0 + "\"") if has_shot else ""}></span>'
                      f'<span class="pincrop"><img alt="" loading="lazy" '
                      f'src="media/pins/{slugname}.jpg"></span>'
                      f'<p class="pinhow">{esc(r0)}</p><p class="pinsrc"></p></div>')
        offhtml = ""
        if qrec:
            offhtml = (f'<p class="pinhow"><b>Не по метке: квест «{esc(qrec["name"])}».</b> '
                       f'{esc(qrec["why"])} Старт — {esc(qrec["start"])}.</p>')
        item_sl = slug(it["name"])
        offs = off_by_item.get(item_sl, [])
        if offs:
            lines = []
            ru_ug = route_ug.get(item_sl, [])
            # ОДНА точка под землёй — один абзац: где искать и через какой вход.
            # Много точек — не список из тридцати строк: регионы, сколько и почему метки нет.
            # («Тупейшее перечисление ВСЕХ мест» — его слова про первую версию.)
            if len(offs) == 1:
                o = offs[0]
                how = ru_ug[0] if ru_ug else ""
                lines.append(f'<p class="pinhow"><b>Под землёй: {esc(o["ug"])}.</b> {esc(how)}'
                             f'{(" Вход: " + esc(o["entry"]) + ".") if o.get("entry") else ""}</p>')
                lines.append('<p class="pinhow"><span class="note">Метки на этой карте нет: пин '
                             'ставится на настоящую позицию предмета, а не на вход.</span></p>')
            else:
                regions = []
                for o in offs:
                    if o["ug"] not in regions:
                        regions.append(o["ug"])
                need = it.get("need")
                head_txt = f'{len(offs)} из {need}' if need else str(len(offs))
                lines.append(f'<p class="pinhow"><b>Под землёй: {esc(", ".join(regions))}.</b> '
                             f'Так лежат {head_txt} — меток на этой карте нет: пин ставится на настоящую '
                             f'позицию предмета, а не на вход в подземье.</p>')
            shots = [f"media/shots/places/ug__{item_sl}__{j}.jpg" for j in range(len(offs))]
            shots = [x for x in shots if os.path.exists(os.path.join(HERE, x))]
            if shots:
                lines.append('<span class="ugshots">' + "".join(
                    f'<img alt="" loading="lazy" src="{x}">' for x in shots) + "</span>")
            offhtml = "".join(lines)
        if it["id"] in offsheet_place:
            info_off = extra_pins.get(item_sl) or {}
            note_off = ""
            where_off = offsheet_place[it["id"]].replace(" (вне карты)", "")
            line = ("Метки нет: этого места нет на листе — дорога к нему не через карту."
                    if where_off.startswith("Mohgwyn")
                    else "Метки нет: Круглого стола нет на листе карты.")
            offhtml += f'<p class="pinhow"><span class="note">{esc(line)}</span></p>'
        ru = it.get("where_ru") or ""
        hint = it.get("hint_ru") or ""
        hinttag = f'<p class="hint"><b>Why the pin is here</b>{esc(hint)}</p>' if hint else ""
        where = (f'<div class="where">{maptag}{offhtml}<p>{esc(ru)}</p>{hinttag}</div>') if (ru or maptag or offhtml) else ""
        # Как добраться: кадр места и ссылка на видео с нужной секунды. Картинка места уже стоит
        # на карточке — тогда кадр не дублируем, остаётся только ссылка.
        clip = ""
        _v = VIDEOS.get(it["id"])
        if _v:
            _vv = _v["video"]
            _t = int(_vv.get("t") or 0)
            _link = _vv["url"]
            if _t:
                _link += ("&" if "?" in _link else "?") + f"t={_t}"
            _frame = f"media/shots/video/{slug(it['name'])}.jpg"
            _pictured = ("src=\"media/shots" in maptag) or ("src=\"media/shots" in offhtml)
            _img = ""
            if not _pictured and os.path.exists(os.path.join(HERE, _frame)):
                _img = (f'<a class="clipshot" href="{esc(_link)}" target="_blank" rel="noopener">'
                        f'<img alt="" loading="lazy" src="{_frame}"></a>')
            _mm = f"{_t // 60}:{_t % 60:02d}" if _t else ""
            _cap = "Как добраться — видео" + (f", {_mm}" if _mm else "")
            _ch = _vv.get("channel") or ""
            clip = (f'<div class="clip">{_img}<p class="clipline">'
                    f'<a href="{esc(_link)}" target="_blank" rel="noopener">{_cap}</a>'
                    + (f'<span class="clipsrc">{esc(_ch)}</span>' if _ch else "") + "</p></div>")

        kt = KILLT.get(slug(it["name"]), "")
        killtag = f'<p class="killline">{esc(kt)}</p>' if kt else ""
        if it["media"]:
            body = head + f'<div class="card-body">{title}{where}{clip}{killtag}__FOOT__</div>'
        else:
            body = f'{head}{title}</div></div><div class="card-body">{where}{clip}{killtag}__FOOT__</div>'

        onmap = ('' if it["id"] in no_pin else
                 f'<a class="onmap" href="map.html?v={stamp}#k{it["id"]}" target="_blank" '
                 f'rel="noopener">On the map ↗</a>')
        if it.get("need"):
            foot = (f'<div class="card-foot"><button class="got" type="button" aria-pressed="false">'
                    f'<span class="box" aria-hidden="true">{TICK}</span>'
                    f'<span>Collected</span></button>'
                    f'<span class="prog" data-id="{esc(it["id"])}" '
                    f'data-need="{it["need"]}">0 / {it["need"]} found</span>'
                    f'{onmap}</div>')
        else:
            foot = (f'<div class="card-foot"><button class="got" type="button" aria-pressed="false">'
                    f'<span class="box" aria-hidden="true">{TICK}</span>'
                    f'<span>Collected</span></button>'
                    f'{onmap}</div>')
        return (f'<div class="{cls}" id="k{it["id"]}" role="dialog" aria-modal="true" '
                f'aria-labelledby="t{it["id"]}" hidden>'
                + (body.replace("__FOOT__", foot) if "__FOOT__" in body else body)
                + "</div>")

    def section(sid, title, group, zone=False):
        ts = "".join(tile(i) for i in group)
        cls = ' class="zsec"' if zone else ""
        return f'<section data-group="{sid}"{cls}><h2>{title}</h2><div class="grid">{ts}</div></section>'

    quests_html = ""
    if QUESTS:
        blocks = []
        for q in QUESTS:
            tiles = "".join(tile(by_name[name]) for name in q["items"] if name in by_name)
            steps = "".join(f"<li>{esc(x)}</li>" for x in q["steps"])
            blocks.append(
                f'<div class="quest"><h3>{esc(q["name"])}'
                f'<span class="qru">{esc(q["ru"])}</span></h3>'
                f'<p class="qstart"><b>Старт:</b> {esc(q["start"])}</p>'
                f'<p class="qwhy">{esc(q["why"])}</p>'
                f'<ol class="qsteps">{steps}</ol>'
                f'<div class="grid qgrid">{tiles}</div></div>')
        qn = sum(len(q["items"]) for q in QUESTS)
        quests_html = ('<div class="qview">'
                       f'<p class="qlead">Без этих цепочек {qn} предметов из билда не появятся. '
                       'Меток на карте у них нет и не будет: на карте только то, что можно прийти '
                       'и взять.</p><div class="qwrap">'
                       + "".join(blocks) + "</div></div>")
    type_sections = []
    for sid, title in SECTIONS:
        # Essentials — в самом низу списка (его слова, 28.11.2026): это не то, что он ищет,
        # когда открывает страницу, а то, что дособирается по ходу
        if sid in by_type:
            group = sorted(by_type[sid], key=lambda i: i["order"])
            type_sections.append(section(sid, title, group))

    zone_sections = []
    used = set()
    for title, regions in STAGES:
        group = [i for r in regions for i in by_zone.get(r, [])]
        if group:
            zone_sections.append(section("s-" + slug(title), title, group, zone=True))
            used.update(regions)
    rest = [i for z in ZONES if z not in used for i in by_zone.get(z, [])]
    if rest:
        zone_sections.append(section("s-other", "Elsewhere", rest, zone=True))

    W, H = 9645, 9119
    def favicon(path, size=64, pad=0.06):
        from PIL import Image as _Im
        import io as _io, base64 as _b64
        im = _Im.open(os.path.join(HERE, path)).convert("RGBA")
        side = int(max(im.size) * (1 + pad * 2))
        canvas = _Im.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
        canvas = canvas.resize((size, size), _Im.LANCZOS)
        buf = _io.BytesIO(); canvas.save(buf, "PNG", optimize=True)
        return "data:image/png;base64," + _b64.b64encode(buf.getvalue()).decode()

    fav_items = favicon("media/icons/_fav_grace.png")
    import time
    stamp = str(int(time.time()))
    fav_map = favicon("media/icons/_fav_compass.png")
    mk = []
    # точные точки предметов с карты MapGenie; у кого их нет — старый пин по ориентиру
    mg_path = os.path.join(HERE, "media", "mg_pins.json")
    mg_pins = json.load(open(mg_path, encoding="utf-8")) if os.path.exists(mg_path) else {}
    # предметы, у которых нет точной точки: ориентир или «вне карты», с честной пометкой
    extra_path = os.path.join(HERE, "media", "extra_pins.json")
    extra_pins = json.load(open(extra_path, encoding="utf-8")) if os.path.exists(extra_path) else {}
    dlc_path = os.path.join(HERE, "media", "dlc_pins.json")
    dlc_pins = json.load(open(dlc_path, encoding="utf-8")) if os.path.exists(dlc_path) else {}
    DW, DH = 4879, 5940
    off_path = os.path.join(HERE, "media", "off_map.json")
    off_map = json.load(open(off_path, encoding="utf-8")) if os.path.exists(off_path) else []
    off_by_item = {}
    for o in off_map:
        off_by_item.setdefault(o["item"], []).append(o)
    routes_path = os.path.join(HERE, "media", "routes_ru.json")
    routes_ru = json.load(open(routes_path, encoding="utf-8")) if os.path.exists(routes_path) else {}
    route_pts = routes_ru.get("points", {})
    route_ug = routes_ru.get("underground", {})
    route_dlc = routes_ru.get("dlc", {})
    no_pin = set()
    # какие кадры мест действительно показывают место (classify_places.py), а какие — предмет
    # в руках персонажа: такой кадр не показывается вовсе
    classes_path = os.path.join(HERE, "media", "shots", "places", "CLASSES.json")
    place_ok = {}
    if os.path.exists(classes_path):
        place_ok = {k: v.get("place") for k, v in
                    json.load(open(classes_path, encoding="utf-8")).items()}
    wiki_path = os.path.join(HERE, "media", "shots", "places", "WIKI_SOURCES.json")
    WIKI_SRC = json.load(open(wiki_path, encoding="utf-8")) if os.path.exists(wiki_path) else {}

    # Кадр, снятый со страницы РЕГИОНА, — это кадр региона, а не этой точки: на странице
    # «Limgrave» нашлось фото пещеры, и оно стояло на семени у Кеннета Хейта.
    REGION_PAGES = {"Limgrave", "Weeping Peninsula", "Liurnia of the Lakes", "Caelid",
                    "Altus Plateau", "Mt. Gelmir", "Mountaintops of the Giants",
                    "Consecrated Snowfield", "Siofra River", "Ainsel River",
                    "Shadow of the Erdtree", "Gravesite Plain", "Scadu Altus",
                    "Cerulean Coast", "Charo's Hidden Grave", "Ancient Ruins of Rauh",
                    "Abyssal Woods", "Jagged Peak", "Lands Between"}

    def show_shot(path):
        """путь к кадру места — только если он проверен как место и не снят со страницы региона"""
        if not path or not os.path.exists(os.path.join(HERE, path)):
            return ""
        base = os.path.basename(path)
        if not place_ok.get(base):
            return ""
        page = (WIKI_SRC.get(base) or {}).get("page", "")
        if page in REGION_PAGES:
            return ""
        return path

    offsheet_place = {}
    for it in items:
        # предмет падает случайно с целого класса врагов: одна метка соврёт, что место одно
        if it.get("pin") == "anywhere":
            no_pin.add(it["id"])
            continue
        if it["name"] in QUEST_OF:
            no_pin.add(it["id"])
            continue
        sl = slug(it["name"])
        big = "media/icons/" + sl + ".png"
        icon = big if os.path.exists(os.path.join(HERE, big)) else it.get("icon", "")
        dpts = dlc_pins.get(sl)
        if dpts:
            for i, p in enumerate(dpts):
                crop = f"media/pins/dlc__{sl}__{i}.jpg"
                shot = show_shot(f"media/shots/places/dlc__{sl}__{i}.jpg")
                sw, sh = shot_wh(shot) if shot else (0, 0)
                mk.append({"id": "k" + it["id"], "n": it["name"], "r": RU.get(it["name"], ""),
                           "k": it["id"] + "@" + p["place"], "pl": p["place"], "pd": p.get("d", ""),
                           "rt": (route_dlc.get(sl, [])[i] if i < len(route_dlc.get(sl, [])) else ""),
                           "w": 1, "i": icon,
                           "c": crop if os.path.exists(os.path.join(HERE, crop)) else "",
                           "s": shot, "sw": sw, "sh": sh,
                           "x": round(p["x"] / DW * 100, 3), "y": round((DH - p["y"]) / DH * 100, 3)})
            continue
        pts = mg_pins.get(sl)
        if pts:
            used = {}
            for i, p in enumerate(pts):
                key = it["id"] + "@" + p["place"]
                if key in used:
                    used[key] += 1
                    key = key + " " + str(used[key])
                else:
                    used[key] = 1
                crop = f"media/pins/{sl}__{i}.jpg"
                if not os.path.exists(os.path.join(HERE, crop)):
                    crop = f"media/pins/{sl}.jpg"
                shot = show_shot(f"media/shots/places/{sl}__{i}.jpg")
                sw, sh = shot_wh(shot) if shot else (0, 0)
                mk.append({"id": "k" + it["id"], "n": it["name"], "r": RU.get(it["name"], ""),
                           "k": key, "pl": p["place"], "pd": p.get("d", ""),
                           "rt": (route_pts.get(sl, [])[i] if i < len(route_pts.get(sl, [])) else ""),
                           "i": icon,
                           "c": crop if os.path.exists(os.path.join(HERE, crop)) else "",
                           "s": shot, "sw": sw, "sh": sh,
                           "x": round(p["x"] / W * 100, 3), "y": round((H - p["y"]) / H * 100, 3)})
            continue
        # квест: предмет не берётся с земли, метка наведёт на пустое место
        if it["name"] in QUEST_OF:
            no_pin.add(it["id"])
            continue
        # подземный предмет не получает наземную метку: пин на входе — это ложная позиция
        if off_by_item.get(sl):
            no_pin.add(it["id"])
            continue
        # ручной якорь важнее старого справочника: у него есть подпись места
        info = extra_pins.get(sl) or pins_meta.get(sl)
        if not info:
            no_pin.add(it["id"])
            continue
        # мест, которых на этом листе нет физически: Круглый стол и дворец Мохгвина.
        # Якорь «Круглый стол (вне карты)» рисовал точку в море у Лимгрейва, и три предмета
        # стояли друг на друге. Нет листа — нет метки; предмет объясняется в карточке.
        offsheet = ((info.get("place") or "").startswith("Круглый стол")
                    or (info.get("place") or "").startswith("Mohgwyn"))
        if offsheet:
            no_pin.add(it["id"])
            offsheet_place[it["id"]] = info.get("place", "")
            continue
        mk.append({"id": "k" + it["id"], "n": it["name"], "r": RU.get(it["name"], ""),
                   "k": it["id"], "pl": info.get("place", ""), "pd": info.get("d", ""), "rt": "", "i": icon,
                   "x": round(info["x"] / W * 100, 3), "y": round((H - info["y"]) / H * 100, 3),
                   "ap": 1 if info.get("approx") else 0})
    # кто умирает ради этой точки: запись точки важнее записи предмета
    spots = {}
    for m in mk:
        spots[slug(m["n"])] = spots.get(slug(m["n"]), 0) + 1
    for m in mk:
        own = AQ_POINTS.get(slug(m["n"]) + "@" + (m.get("pl") or ""))
        rec = own or AQ_ITEMS.get(slug(m["n"]))
        if rec:
            # предмет лежит в нескольких местах, а своей записи у точки нет — не выдаём
            # одно место за источник всех остальных
            t = aq_text(rec, generic=(not own and spots.get(slug(m["n"]), 0) > 1))
            if t:
                m["aq"] = {"k": rec.get("k"), "s": rec.get("sign") or "", "t": t}
    markers_json = json.dumps(mk, ensure_ascii=False)
    # листы карты нарезаны на плитки 512 px: браузеру незачем поднимать в память
    # восьмидесятимегапиксельную текстуру, чтобы показать один экран
    tiles_path = os.path.join(HERE, "media", "tiles", "manifest.json")
    if not os.path.exists(tiles_path):
        raise SystemExit("нет нарезки карты: запусти python tiles.py (одна папка media/tiles на оба листа)")
    with open(tiles_path, encoding="utf-8") as fh:
        tiles = json.load(fh)
    tiles_json = json.dumps(tiles, ensure_ascii=False)
    # почему у предмета нет метки: under (подземье), offsheet (Круглого стола и Мохгвина
    # нет на листе) или none (причина не названа — это ошибка, её ловит verify_pins.py)
    reason = {}
    for it in items:
        if it["id"] not in no_pin:
            continue
        if it.get("pin") == "anywhere":
            reason[it["id"]] = "anywhere"
        elif it["name"] in QUEST_OF:
            reason[it["id"]] = "quest"
        elif off_by_item.get(slug(it["name"])):
            reason[it["id"]] = "under"
        elif it["id"] in offsheet_place:
            reason[it["id"]] = "offsheet"
        else:
            reason[it["id"]] = "none"
    nopin_json = json.dumps(reason, ensure_ascii=False, sort_keys=True)
    ids_json = json.dumps([i["id"] for i in items])
    # квестовые предметы: метки нет, а поиск обязан найти и отправить в список
    qi = []
    for it in items:
        if it["name"] in QUEST_OF:
            qi.append({"n": it["name"], "r": RU.get(it["name"], ""), "id": it["id"],
                       "q": QUEST_OF[it["name"]]["name"]})
    qitems_json = json.dumps(qi, ensure_ascii=False)
    # места по предметам: по ним считается и «найдено N из M», и «предмет собран целиком»
    places = {}
    for m in mk:
        places.setdefault(m["id"][1:], []).append(m["k"])
    places_json = json.dumps(places, ensure_ascii=False)
    first_place = {}
    for m in mk:
        first_place.setdefault(m["id"][1:], m.get("pl") or "")
    pinlbl_json = json.dumps(first_place, ensure_ascii=False)
    kmig_path = os.path.join(HERE, "media", "k_migrate.json")
    mig_json = json.dumps(json.load(open(kmig_path, encoding="utf-8")) if os.path.exists(kmig_path) else {},
                          ensure_ascii=False)
    need_json = json.dumps({i["id"]: i["need"] for i in items if i.get("need")})
    rank_json = json.dumps({i["id"]: [i["order"], i["secorder"]] for i in items})
    own_json = json.dumps([i["id"] for i in items if i.get("owned")])
    cards = "".join(card(i) for i in items)
    total = len(items)

    css_source = """
:root{{
  --bg:#0b0b0c; --sunk:#131315; --line:#26262a; --ink:#f2f2f3; --dim:#8b8b92; --dimmer:#5e5e66;
}}
*{{box-sizing:border-box}}
html{{background:var(--bg); overflow-y:scroll; scrollbar-gutter:stable}}
html.locked, html.locked body{{overflow:hidden}}
body{{margin:0; background:var(--bg); color:var(--ink);
  font:15px/1.5 "Segoe UI",system-ui,-apple-system,sans-serif;
  -webkit-user-select:text; user-select:text; -webkit-tap-highlight-color:transparent}}
.bar, .tile, .ctl, .search, .chip, .vchip, .got, .prog, .mark, .mk{{-webkit-user-select:none; user-select:none}}
.card .meta, .card .chip, .card figure, .card .got, .card .vstrip, .card .prog{{-webkit-user-select:none; user-select:none}}
img,video{{-webkit-user-drag:none; user-drag:none; pointer-events:none}}
.wrap{{max-width:1120px; margin:0 auto; padding:26px 24px 64px}}
.bar{{display:flex; align-items:center; gap:10px; margin:0 0 26px}}
.bar .count{{color:var(--dim); font-size:13px}}
.bar .syncst{{color:var(--dimmer); font-size:12px}}
.bar .syncst.on::before{{content:"●"; margin-right:6px; font-size:9px; vertical-align:1px; color:#8f8f96}}
.bar .spacer{{flex:1}}
.bar-btn{{font:inherit; font-size:13px; color:#8f8f96; background:none; border:0; padding:4px 0;
  cursor:pointer; text-decoration:underline; text-decoration-thickness:1px; text-underline-offset:3px}}
.bar-btn:hover{{color:var(--ink)}}
.seg{{display:flex; border:1px solid var(--line); border-radius:7px; overflow:hidden}}
.seg[hidden]{{display:none}}
.seg button{{appearance:none; background:transparent; border:0; color:var(--dim);
  font:inherit; font-size:13px; padding:7px 13px; cursor:pointer}}
.seg button+button{{border-left:1px solid var(--line)}}
.seg button[aria-pressed="true"]{{background:var(--ink); color:var(--bg)}}
.maplink{{display:inline-flex; align-items:center; gap:7px; text-decoration:none; color:var(--ink);
  font-size:13px; padding:7px 12px; border:1px solid var(--line); border-radius:7px; background:var(--sunk)}}
.maplink:hover{{background:#1b1b1f}}
section{{margin:0 0 34px}}
h2{{font-size:12px; font-weight:600; letter-spacing:.14em; text-transform:uppercase;
  color:var(--dimmer); margin:0 0 12px}}
section.zsec h2{{color:var(--dimmer); font-size:12px; letter-spacing:.14em; margin-bottom:12px}}
.grid{{display:grid; grid-template-columns:repeat(auto-fill,minmax(132px,1fr)); gap:10px}}
.tile{{appearance:none; background:var(--sunk); border:1px solid var(--line); border-radius:10px;
  padding:14px 10px 11px; display:flex; flex-direction:column; align-items:center; gap:9px;
  cursor:pointer; color:inherit; font:inherit; text-align:center; transition:border-color .12s, background .12s}}
.tile:hover{{border-color:#3a3a41; background:#17171a}}
.tile:focus-visible{{outline:2px solid var(--ink); outline-offset:2px}}
.tile.done{{opacity:.34; filter:grayscale(1)}}
.tile.done .tile-name{{text-decoration:line-through; text-decoration-thickness:1px}}
.own{{margin-left:10px; font-size:11px; letter-spacing:.08em; text-transform:uppercase; color:var(--dim);
  border:1px solid var(--line); border-radius:5px; padding:2px 7px; vertical-align:middle}}
.card .pinblock{{margin:0 0 18px}}
.card .pinblock .pinlabel{{margin:0 0 10px}}
.card .pinshot{{display:block; margin:0 0 10px}}
.card .pinshot[hidden]{{display:none}}
.card .pinshot img{{display:block; width:100%; height:auto; border-radius:8px; border:1px solid #2a2a30;
  background:#0c0c0e}}
.card .ugshots{{display:grid; grid-template-columns:1fr 1fr; gap:8px; margin:10px 0 2px}}
.card .ugshots img{{display:block; width:100%; border-radius:8px; border:1px solid #2a2a30}}
.card .pinlabel{{margin:6px 0 0; font-size:12px; letter-spacing:.12em; text-transform:uppercase;
  color:var(--dim)}}
.card .pinlabel:empty{{display:none}}
.card .pinhow{{margin:8px 0 0; font-size:13.5px; color:#e8e8ee}}
.card .pinsrc{{margin:4px 0 0; font-size:12.5px; color:#8d8d97}}
.card .note{{color:#8d8d97; font-size:12.5px}}
/* как добраться: кадр места из гида и ссылка на ту же секунду. Только там, где места на
   карточке ещё нет — второй кадр того же места дублировал бы первый. */
.card .clip{{margin:16px 0 0}}
.card .clipshot{{display:block; line-height:0; border-radius:10px; overflow:hidden; cursor:pointer}}
.card .clipshot img{{display:block; width:100%; height:auto}}
.card .clipline{{margin:10px 0 0; font-size:13.5px; display:flex; align-items:baseline;
  gap:10px; flex-wrap:wrap}}
.card .clipline a{{color:#e8e8ee; text-decoration:none; border-bottom:1px solid #3a3a44;
  padding-bottom:1px}}
.card .clipline a:hover{{border-bottom-color:#e8e8ee}}
.card .clipsrc{{color:#8d8d97; font-size:12.5px}}
/* Карточка, открытая с метки, отвечает на один вопрос: как найти и как зайти.
   Тест «зачем» для каждого блока (его формулировка, 22.11.2026):
   кроп карты — человек и так смотрит на карту с этой точкой; строка региона — регион виден
   на карте; эффект и клип — это про предмет, а не про место; «On the map» — он на карте;
   слово «PIN» — подпись для нас, а не для него. Остаётся: что ищу, где это, как выглядит
   место, как войти, отметка. */
.card.pincard .pincrop, .card.pincard .meta, .card.pincard .desc,
.card.pincard .shot-wrap, .card.pincard .vstrip, .card.pincard .onmap,
.card.pincard .hint, .card.pincard .ugshots, .card.pincard .prog{{display:none}}
/* имя места: снимок себя не называет, а маршрут называет примету, не точку */
.card.pincard .pinlabel{{display:block; margin:0 0 8px; color:var(--dim); font-size:12px;
  letter-spacing:.1em; text-transform:uppercase}}
/* карточка, открытая с метки, отвечает про эту метку: строки про остальные точки предмета
   (подземный перечень, «x из y») в ней не нужны */
.card.pincard .where > p, .card.pincard .where > span{{display:none}}
.card.pincard .pinshot{{display:block; margin:18px 0 0}}
.card.pincard .pinshot img{{border-radius:10px}}
.card.pincard .pinhow{{margin:8px 0 0; font-size:15px; line-height:1.62}}
.qview{{padding:6px 0 40px}}
.qlead{{margin:8px 0 16px; font-size:14px; color:var(--dim); line-height:1.6; max-width:760px}}
.qwrap{{display:flex; flex-direction:column; gap:18px}}
.quest{{background:var(--sunk); border:1px solid var(--line); border-radius:14px; padding:20px 22px}}
.quest h3{{margin:0; font-size:17px; font-weight:600; letter-spacing:-.01em}}
.quest .qru{{margin-left:10px; font-size:12.5px; color:var(--dim); font-weight:400}}
.quest .qstart{{margin:10px 0 0; font-size:13.5px; color:#b9b9bf}}
.quest .qwhy{{margin:8px 0 0; font-size:13px; color:var(--dim); line-height:1.6}}
.quest .qsteps{{margin:12px 0 0; padding-left:20px; font-size:13.5px; color:#b9b9bf; line-height:1.62}}
.quest .qsteps li{{margin:0 0 6px}}
.quest .qgrid{{margin:16px 0 0; grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}}
/* вкладка плана сборки: строки «что берём» и «что проверить» */
.pview{{padding:6px 0 48px; max-width:780px}}
.phead{{display:flex; align-items:baseline; gap:12px; margin:0 0 10px}}
.phead .ptitle{{margin:0; font-size:22px; font-weight:600; letter-spacing:-.01em; color:#ececf0}}
.phead .psub{{font-size:11px; letter-spacing:.14em; text-transform:uppercase; color:var(--dim)}}
.plead{{margin:0 0 28px; font-size:14px; color:var(--dim); line-height:1.62; max-width:640px}}
.pwrap{{display:flex; flex-direction:column; gap:26px}}
.pgroup{{margin:0}}
.pgroup h2{{margin:0 0 10px}}
.prows{{list-style:none; margin:0; padding:0; border-top:1px solid var(--line)}}
.prows li{{border-bottom:1px solid var(--line)}}
.prow{{display:flex; align-items:center; gap:14px; width:100%; padding:9px 2px; background:none; border:0; font:inherit; color:inherit; text-align:left}}
button.prow{{cursor:pointer; text-decoration:none}}
button.prow:hover .pname{{color:#fff}}
button.prow:focus-visible{{outline:2px solid var(--ink); outline-offset:2px}}
.prow .pic{{display:block; width:44px; height:44px; flex:0 0 44px}}
.prow .pic img{{width:44px; height:44px; object-fit:contain; display:block; transform:scale(1.24)}}
.prow .pbody{{display:flex; flex-direction:column; gap:2px; min-width:0; flex:1}}
.prow .pname{{font-size:14px; color:#dcdce0}}
.prow .pnote{{font-size:12.5px; color:var(--dim); line-height:1.45}}
.prow .pstate{{font-size:10.5px; letter-spacing:.09em; text-transform:uppercase; color:#7d7d86; flex:0 0 auto}}
.prow.s-in .pstate{{color:#c9c9cf}}
.presearch .plist{{margin:0; padding-left:18px; font-size:13.5px; color:#b9b9bf; line-height:1.7}}
.presearch .plist li{{margin:0 0 6px}}
.pfoot{{margin:12px 0 0; font-size:12.5px; color:var(--dimmer)}}
.card .pinhow:empty, .card .pinsrc:empty{{display:none}}
.card .hint{{margin:10px 0 0; padding:10px 12px; border-left:2px solid var(--line); color:var(--dim);
  font-size:13.5px; line-height:1.62}}
.card .onmap{{margin-left:auto; color:var(--dim); font-size:13px; text-decoration:none;
  border-bottom:1px solid var(--line); padding-bottom:1px}}
.card .onmap:hover{{color:var(--ink)}}
.card .hint b{{display:block; color:var(--ink); font-size:11px; letter-spacing:.1em; text-transform:uppercase;
  margin:0 0 5px}}
.tile-ic{{width:72px; height:72px; display:block}}
.tile-ic img{{width:100%; height:100%; object-fit:contain}}
.tile-name{{font-size:12.5px; line-height:1.25; color:#d9d9dc}}
.overlay{{position:fixed; inset:0; background:rgba(6,6,7,.82); display:flex; align-items:flex-start;
  justify-content:center; padding:max(24px,5vh) 24px; z-index:20; overflow:auto}}
.overlay .card{{margin:auto}}
.overlay[hidden]{{display:none}}
.card{{position:relative; width:min(760px,100%); overflow:hidden;
  background:#101012; border:1px solid var(--line); border-radius:14px}}

.card--object .card-body{{padding-top:24px}}
.card .shot{{display:block; width:100%; aspect-ratio:16/9; object-fit:contain; background:#000}}
.shot-wrap{{position:relative}}
.ytshot{{display:block; position:relative; width:100%; padding:0; border:0; background:#000; cursor:pointer}}
.ytshot .shot{{filter:brightness(.82); transition:filter .15s ease, transform .3s ease}}
.ytshot:hover .shot{{filter:brightness(.95)}}
.playbtn{{position:absolute; left:50%; top:50%; width:54px; height:54px; margin:-27px 0 0 -27px;
  border-radius:50%; background:rgba(12,12,14,.72); border:1px solid rgba(255,255,255,.5);
  color:#fff; display:flex; align-items:center; justify-content:center}}
.ytshot:hover .playbtn{{background:rgba(12,12,14,.9); border-color:#fff}}
.ytframe{{display:block; width:100%; height:min(272px,32vh); border:0; background:#000}}
.objhead{{display:flex; align-items:flex-start; gap:16px; padding:22px 24px 0}}
.objart{{flex:0 0 92px; width:92px; height:92px; border-radius:12px; display:flex;
  align-items:center; justify-content:center;
  background:radial-gradient(100% 100% at 50% 35%, #1c1c20 0%, #101012 75%)}}
.objart img{{width:74px; height:74px; object-fit:contain}}
.objtext{{flex:1; min-width:0}}
.card--object .card-body{{padding-top:16px}}
.chip{{position:absolute; left:14px; bottom:14px; font-size:11px; letter-spacing:.1em;
  text-transform:uppercase; color:#e6e6e8; background:rgba(10,10,11,.72);
  border:1px solid rgba(255,255,255,.16); border-radius:6px; padding:5px 9px; pointer-events:none}}
.vstrip{{display:flex; flex-wrap:wrap; gap:6px; padding:10px 22px 0}}
.vchip{{appearance:none; font:inherit; font-size:11.5px; letter-spacing:.04em; text-transform:uppercase;
  color:#8f8f96; background:transparent; border:1px solid var(--line); border-radius:6px;
  padding:5px 9px; cursor:pointer}}
.vchip:hover{{color:var(--ink); border-color:#3a3a41}}
.vchip.on{{color:var(--bg); background:var(--ink); border-color:var(--ink)}}
.card-body{{padding:22px 24px 20px; -webkit-user-select:text; user-select:text}}
.card{{-webkit-user-select:text; user-select:text}}
.card p, .card h3, .card .objtext{{-webkit-user-select:text; user-select:text}}
.card .meta, .card .chip, .card figure, .card .got, .card .vstrip{{-webkit-user-select:none; user-select:none}}
.card h3{{margin:0; font-size:21px; font-weight:600; letter-spacing:-.01em}}
.card .meta{{margin:8px 0 0; font-size:11.5px; letter-spacing:.09em; color:#7c7c84;
  text-transform:uppercase; line-height:1.55; white-space:normal; overflow-wrap:anywhere}}
.card .desc{{margin:12px 0 0; font-size:14px; color:#b9b9bf}}
.where{{margin:16px 0 0; border-top:1px solid var(--line); padding-top:14px}}
.where p{{margin:0; font-size:13.5px; line-height:1.62; color:#a9a9b0}}
.pincrop{{display:block; margin:0 0 14px}}
.pincrop img{{display:block; width:100%; height:172px; object-fit:cover; object-position:center;
  border-radius:9px}}
.pincrop:hover img{{border-color:#3a3a41}}
.pincrop img{{display:block; width:100%; height:300px; object-fit:cover; border-radius:8px;
  border:1px solid var(--line)}}

.card-foot{{display:flex; align-items:center; gap:9px; margin:18px 0 0}}
.got{{appearance:none; font:inherit; font-size:13px; padding:9px 15px; border-radius:8px;
  display:inline-flex; align-items:center; gap:7px;
  border:1px solid var(--line); background:var(--sunk); color:var(--ink); cursor:pointer}}
.got:hover{{background:#1e1e23; border-color:#3b3b43}}
.got:active{{transform:translateY(1px)}}
.got .box{{width:15px; height:15px; border-radius:4px; border:1.5px solid #6a6a73;
  display:flex; align-items:center; justify-content:center; color:transparent}}
.got .box svg{{opacity:0}}
.got:hover .box{{border-color:#9a9aa2}}
.got.on{{background:var(--ink); color:var(--bg); border-color:var(--ink)}}
.got.on .box{{border-color:var(--bg); background:transparent; color:var(--bg)}}
.got.on .box svg{{opacity:1}}
  padding:3px 0; display:flex; align-items:center; gap:8px; cursor:pointer; text-align:left}}
.pl .box{{width:15px; height:15px; border-radius:4px; border:1.5px solid #6a6a73; flex:0 0 auto;
  display:flex; align-items:center; justify-content:center; color:transparent}}
.pl .box svg{{opacity:0}}
.pl:hover .box{{border-color:#9a9aa2}}
.pl.on{{color:#6f6f77}}
.pl.on .box{{background:var(--ink); border-color:var(--ink); color:var(--bg)}}
.pl.on .box svg{{opacity:1}}
.watch{{display:inline-flex; align-items:center; gap:8px; font-size:13px; padding:8px 14px 8px 11px;
  border-radius:8px; border:1px solid var(--line); background:var(--sunk); color:#c9c9cf;
  text-decoration:none}}
.watch:hover{{background:#1b1b1f; color:var(--ink)}}
@media (max-width:560px){{
  .wrap{{padding:18px 14px 44px}}
  .grid{{grid-template-columns:repeat(auto-fill,minmax(104px,1fr)); gap:8px}}
  .tile-ic{{width:58px; height:58px}}
  .card-body{{padding:16px 16px 14px}}
  .bar{{flex-wrap:wrap}}
}}
"""

    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Elden Ring — collection</title>
<link rel="icon" href="{fav_items}">
<link rel="stylesheet" href="app.css?v={stamp}">
</head>
<body>
<div class="wrap">
  <div class="bar">
    <span class="count"><b id="done">0</b> / {total} collected</span>
    <button class="bar-btn" type="button" id="exp">Save</button>
    <label class="bar-btn" for="imp">Load</label><input id="imp" type="file" accept=".json,application/json" hidden>
    <span class="spacer"></span>
    <div class="seg" id="sortSeg" role="group" aria-label="Sort">
      <button type="button" data-sort="order" aria-pressed="true">Order</button>
      <button type="button" data-sort="zone" aria-pressed="false">By stage</button>
      <button type="button" data-sort="quest" aria-pressed="false">Quests</button>
    </div>
    <a class="maplink" href="map.html?v={stamp}" target="_blank" rel="noopener">Map
      <svg viewBox="0 0 14 14" width="12" height="12" aria-hidden="true"><path d="M3.5 10.5L10.5 3.5M5 3.5h5.5V9" stroke="currentColor" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
    </a>
  </div>
  <div id="typeView">{"".join(type_sections)}</div>
  <div id="zoneView" hidden>{"".join(zone_sections)}</div>
  <div id="questView" hidden>{quests_html}</div>
</div>
<div class="overlay" id="ov" hidden></div>
<div id="cards" hidden>{cards}</div>
<script>
(function(){{
  var MIG={mig_json}, PLACES={places_json}, PINLBL={pinlbl_json}, NOPIN={nopin_json}, QI={qitems_json};
  var KEY='erplan.v2.done', done=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
  // переименование мест не должно стирать отметки: старый ключ переезжает в новый
  (function(){{
    var changed=false;
    Object.keys(MIG).forEach(function(k){{
      if(done.has(k) && !done.has(MIG[k])){{ done.add(MIG[k]); done.delete(k); changed=true; }}
    }});
    if(changed) localStorage.setItem(KEY,JSON.stringify([...done]));
  }})();
  //__SYNC__
  function itemDone(id){{
    if(done.has(id)) return true;
    var ps=PLACES[id];
    if(!ps||!ps.length){{
      // предмет без известных мест: подходит любой его ключ — отметка не пропадает
      var hit=false;
      done.forEach(function(k){{ if(k.indexOf(id+'@')===0) hit=true; }});
      return hit;
    }}
    for(var i=0;i<ps.length;i++){{ if(!done.has(ps[i])) return false; }}
    return true;
  }}
  function countFound(id){{
    var ps=PLACES[id]||[], c=0;
    ps.forEach(function(k){{ if(done.has(k)) c++; }});
    return c;
  }}
  function setDone(on,k){{
    if(on) done.add(k); else done.delete(k);
    localStorage.setItem(KEY,JSON.stringify([...done]));
  }}
  // вторая страница в соседней вкладке меняет то же хранилище — забираем и перерисовываем
  window.addEventListener('storage',function(e){{
    if(e.key!==KEY) return;
    done=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
    if(typeof paint==='function') paint(); else if(typeof repaint==='function') repaint();
  }});
  window.addEventListener('focus',function(){{
    var v=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
    var same=v.size===done.size;
    if(same){{ v.forEach(function(k){{ if(!done.has(k)) same=false; }}); }}
    if(same) return;
    done=v;
    if(typeof paint==='function') paint(); else if(typeof repaint==='function') repaint();
  }});
  function wireSaveLoad(refresh){{    var exp=document.getElementById('exp'), imp=document.getElementById('imp');
    if(exp) exp.addEventListener('click',function(){{
      var blob=new Blob([JSON.stringify([...done],null,1)],{{type:'application/json'}});
      var a=document.createElement('a');
      a.href=URL.createObjectURL(blob); a.download='elden-ring-progress.json'; a.click();
      setTimeout(function(){{URL.revokeObjectURL(a.href);}},2000);
    }});
    if(imp) imp.addEventListener('change',function(){{
      var f=imp.files&&imp.files[0]; if(!f) return;
      var rd=new FileReader();
      rd.onload=function(){{
        try{{
          var v=JSON.parse(rd.result);
          if(Array.isArray(v)){{ v.forEach(function(k){{ done.add(k); }}); }}
        }}catch(e){{}}
        localStorage.setItem(KEY,JSON.stringify([...done])); refresh(); imp.value='';
      }};
      rd.readAsText(f);
    }});
  }}
  var ov=document.getElementById('ov'), cards=document.getElementById('cards');
  var counter=document.getElementById('done');
  var NEED={need_json};
  function found(id){{ return countFound(id); }}
  function paintProg(){{
    document.querySelectorAll('.prog').forEach(function(p){{
      var id=p.dataset.id, need=+p.dataset.need, c=Math.min(found(id),need);
      p.textContent=c+' / '+need+' found';
      p.classList.toggle('on', c>=need);
    }});
  }}
  function paint(){{
    paintProg();
    document.querySelectorAll('.tile').forEach(function(t){{
      var id=t.dataset.card.slice(1);
      var full=NEED[id]?found(id)>=NEED[id]:itemDone(id);
      t.classList.toggle('done',full);
    }});
    document.querySelectorAll('.got').forEach(function(b){{
      var c=b.closest('.card'); if(!c) return;
      b.classList.toggle('on',itemDone(c.id.slice(1)));
      b.setAttribute('aria-pressed',itemDone(c.id.slice(1))?'true':'false');
    }});
    var n=0; Object.keys(PLACES).forEach(function(id){{ if(itemDone(id)) n++; }});
    counter.textContent=n;
    if(typeof paintMarkers==='function') paintMarkers();
  }}
  wireSaveLoad(paint);
  function open(id,noHash){{
    var src=cards.querySelector('#'+id); if(!src)return;
    if(!noHash && location.hash!=='#'+id) history.pushState({{card:id}},'','#'+id);
    var node=src.cloneNode(true); node.hidden=false;
    ov.innerHTML=''; ov.appendChild(node); ov.hidden=false; ov.scrollTop=0;
    // браузер прыгает к #hash после setState — возвращаем карточку к началу
    requestAnimationFrame(function(){{ ov.scrollTop=0; }});
    setTimeout(function(){{ ov.scrollTop=0; }},120);
    document.documentElement.classList.add('locked');
    var v=node.querySelector('video[data-src]');
    if(v){{ v.src=v.dataset.src; var p=v.play(); if(p&&p.catch)p.catch(function(){{}}); }}
    node.querySelectorAll('.vchip').forEach(function(b){{
      b.addEventListener('click',function(){{
        var v=node.querySelector('video'); if(!v) return;
        node.querySelectorAll('.vchip').forEach(function(x){{x.classList.remove('on');}});
        b.classList.add('on');
        v.src=b.dataset.src; if(b.dataset.poster) v.poster=b.dataset.poster;
        var p=v.play(); if(p&&p.catch)p.catch(function(){{}});
      }});
    }});
    node.querySelectorAll('details').forEach(function(d){{
      d.addEventListener('toggle',function(){{
        /* карточка растёт вниз: ничего не двигается, компенсация не нужна */
      }});
    }});
    var gb=node.querySelector('.got');
    if(gb) gb.addEventListener('click',function(){{
      var k=id.slice(1), on=!itemDone(k), ps=PLACES[k]||[];
      if(ps.length){{
        ps.forEach(function(x){{ if(on) done.add(x); else done.delete(x); }});
      }} else if(on){{ done.add(k); }} else {{ done.delete(k); }}
      done.delete(k);   // ключ «предмет целиком» больше не нужен
      localStorage.setItem(KEY,JSON.stringify([...done])); paint();
    }});
    paint();
  }}
  document.addEventListener('click',function(e){{
    var b=e.target&&e.target.closest?e.target.closest('.pl'):null; if(!b) return;
    var k=b.dataset.k;
    if(done.has(k)) done.delete(k); else done.add(k);
    localStorage.setItem(KEY,JSON.stringify([...done]));
    paint();
  }});
  function close(fromPop){{
    var v=ov.querySelector('video'); if(v){{ v.pause(); v.removeAttribute('src'); v.load(); }}
    ov.hidden=true; ov.innerHTML=''; document.documentElement.classList.remove('locked');
    if(!fromPop && location.hash) history.replaceState(null,'',location.pathname+location.search);
  }}
  window.addEventListener('popstate',function(){{
    var id=(location.hash||'').slice(1);
    if(id && cards.querySelector('#'+id)) open(id,true); else close(true);
  }});
  document.addEventListener('click',function(e){{
    var t=e.target.closest('.tile, .prow'); if(t && t.dataset.card){{ open(t.dataset.card); return; }}
    if(e.target===ov) close();
  }});
  document.addEventListener('keydown',function(e){{ if(e.key==='Escape') close(); }});
  document.querySelectorAll('.seg button[data-sort]').forEach(function(b){{
    b.addEventListener('click',function(){{
      document.querySelectorAll('.seg button[data-sort]').forEach(function(x){{x.setAttribute('aria-pressed','false');}});
      b.setAttribute('aria-pressed','true');
      // «order» — это обычный вид по типам, а не пятый режим
      var m=b.dataset.sort;
      mode = m==='zone' ? 'zone' : (m==='quest' ? 'quest' : 'type');
      document.getElementById('typeView').hidden=mode!=='type';
      document.getElementById('zoneView').hidden=mode!=='zone';
      document.getElementById('questView').hidden=mode!=='quest';
      var os=document.getElementById('orderSeg'); if(os) os.hidden=mode!=='zone';
      window.scrollTo(0,0);
    }});
  }});
  function applyOrder(){{
    document.querySelectorAll('#zoneView .grid').forEach(function(g){{
      Array.prototype.slice.call(g.children).sort(function(a,b){{
        return (+a.dataset.order)-(+b.dataset.order);
      }}).forEach(function(k){{g.appendChild(k);}});
    }});
  }}
  applyOrder();
  paint();
  (function(){{
    var h=location.hash.replace('#','');
    if(h && document.getElementById(h)) open(h,true);
  }})();
}})();
</script>
</body>
</html>'''

    # иконка плитки — файл со страницы предмета (media/icons/<slug>.png), base64 только запасной путь.
    # Пока здесь стоял вшитый base64, плитки показывали СТАРЫЕ иконки: у зелёной черепахи был чужой арт.
    for it in items:
        sl_icon = "media/icons/" + slug(it["name"]) + ".png"
        doc = doc.replace("{ICON_" + it["id"] + "}",
                          sl_icon if os.path.exists(os.path.join(HERE, sl_icon)) else it["icon"])

    map_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Elden Ring — map</title>
<link rel="icon" href="{fav_map}">
<link rel="stylesheet" href="app.css?v={stamp}">
<style>
:root{{--bg:#0b0b0c; --line:#26262a; --ink:#f2f2f3}}
*{{box-sizing:border-box}}
html,body{{margin:0; height:100%; background:var(--bg); color:var(--ink);
  font:15px/1.5 "Segoe UI",system-ui,-apple-system,sans-serif; overflow:hidden;
  -webkit-user-select:none; user-select:none}}
.bar{{position:fixed; top:0; left:0; right:0; z-index:9; display:flex; align-items:center; gap:12px;
  padding:12px 24px 20px; background:linear-gradient(to bottom, rgba(8,8,10,.92) 0%, rgba(8,8,10,.5) 55%, rgba(8,8,10,0) 100%)}}
.bar .count{{font-size:13px; color:#9a9aa2}}
.bar a{{margin-left:auto; color:#dcdce0; text-decoration:none; font-size:13px; padding:6px 11px;
  border:1px solid var(--line); border-radius:7px; background:rgba(16,16,18,.75)}}
.bar a:hover{{background:#1b1b1f}}
.bar-btn{{font:inherit; font-size:13px; color:#8f8f96; background:none; border:0; padding:4px 0;
  cursor:pointer; text-decoration:underline; text-decoration-thickness:1px; text-underline-offset:3px}}
.bar-btn:hover{{color:var(--ink)}}
.hold{{position:fixed; inset:0; overflow:hidden; cursor:grab; touch-action:none}}
.hold.dragging{{cursor:grabbing}}
.stage{{position:absolute; top:0; left:0; transform-origin:0 0; will-change:transform}}
/* Карта рисуется на холсте размером с экран, а не масштабируется как картинка:
   браузеру больше не надо пересчитывать пиксели гигантского листа при каждом движении. */
#mapcv{{position:absolute; top:0; left:0; width:100%; height:100%; display:block}}
.mkl{{position:absolute; inset:0; pointer-events:none; visibility:hidden}}
.mkl.ready{{visibility:visible}}
/* Метки живут внутри того же слоя, что и карта: панорама — одна трансформация слоя,
   а не сто шесть отдельных. Отсюда origin в углу и обратный масштаб в transform. */
.mk{{position:absolute; top:0; left:0; width:var(--msz,24px); height:var(--msz,24px); margin:0; padding:0; border:0;
  background:none; cursor:pointer; pointer-events:auto; transform-origin:0 0}}
/* «здесь кто-то должен умереть»: черепок в углу метки */
.mk .kd{{position:absolute; right:-10px; top:-10px; width:22px; height:22px; border-radius:50%;
  background:#101013; border:1px solid rgba(255,255,255,.62); box-sizing:border-box; z-index:4;
  display:flex; align-items:center; justify-content:center; color:#f4f4f7;
  font:600 15px/1 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; font-style:normal}}
.mk .kd svg{{width:16px; height:16px; display:block}}
.card .killline{{margin:10px 0 0; font-size:13.5px; line-height:1.55; color:#c9c9cf}}
.mk .dot{{position:absolute; inset:0; border-radius:50%; box-sizing:border-box; padding:4px;
  background:rgba(14,14,16,.92); border:2px solid #e8e8ea; display:flex; align-items:center;
  justify-content:center}}
.mk .dot img{{width:100%; height:100%; object-fit:contain; pointer-events:none}}
/* вблизи пин — точка, а иконка висит облачком над ней, чтобы не закрывать место */
.mk .bub{{position:absolute; left:50%; top:50%; width:46px; height:46px; margin:-64px 0 0 -23px;
  border-radius:50%; box-sizing:border-box; padding:5px; background:#1b1b20;
  border:2px solid #e8e8ea; display:flex; align-items:center; justify-content:center;
  opacity:0; transform:scale(.9); transition:opacity .12s ease, transform .12s ease; pointer-events:none}}
.mk .bub img{{width:100%; height:100%; object-fit:contain; filter:brightness(1.18) saturate(1.06)}}
.mk .stem{{position:absolute; left:50%; top:50%; width:1px; height:0; background:#e8e8ea; opacity:.6;
  transform-origin:0 0; display:none; pointer-events:none}}
.mk.pin .stem{{display:block}}
.mk.pin .dot{{inset:calc(50% - 5px); padding:0; border-width:2px; border-color:#fff;
  background:#16161a; box-shadow:0 0 0 1px rgba(0,0,0,.55)}}
.mk.pin .dot img{{opacity:0}}
.mk.pin .bub{{opacity:1; transform:translate(var(--bx,0px),var(--by,0px)) scale(1);
  pointer-events:auto; cursor:pointer}}
/* гасит пузырёк только в режиме пина; вне него пузырька нет вовсе —
   правило «.mk.done .bub» без .pin красило второй круг над каждой собранной меткой */
.mk.pin.done .bub{{opacity:.55}}
.mk:hover .dot{{border-color:#de2d2d}}
.mk.done:hover .dot{{border-color:#6a6a73}}
.mk.done{{opacity:.55}}
.mk.done .dot{{border-color:#9a9aa2}}
.mk .nxt{{position:absolute; left:50%; top:-11px; transform:translate(-50%,-100%); white-space:nowrap;
  font-family:Georgia,'Times New Roman',serif; font-size:10px; letter-spacing:.26em; text-indent:.26em;
  color:#fff; text-shadow:0 0 12px rgba(0,0,0,.95), 0 1px 3px rgba(0,0,0,.95);
  display:none; pointer-events:none}}
.mk.pin .nxt{{top:-104px; transform:translate(calc(-50% + var(--bx,0px)), calc(-100% + var(--by,0px)))}}
.mk.next .nxt{{display:block}}
.mk.next .dot{{border-color:#fff;
  box-shadow:0 0 0 2px rgba(8,8,10,.95), 0 0 0 4.5px #fff, 0 0 20px 5px rgba(255,255,255,.30)}}
.mk.pin.next .dot{{box-shadow:0 0 0 2px rgba(8,8,10,.95), 0 0 0 4px #fff, 0 0 24px 6px rgba(255,255,255,.35)}}
.mk.pin.next .bub{{border-color:#fff; box-shadow:0 0 0 2px rgba(255,255,255,.85), 0 0 22px rgba(255,255,255,.28)}}
.mk .lbl{{position:absolute; left:50%; top:-6px; transform:translate(-50%,-100%); white-space:nowrap;
  font-size:12.5px; line-height:1.25; padding:5px 9px; border-radius:7px; background:rgba(12,12,14,.95);
  border:1px solid #2a2a2f; color:#fff; opacity:0; pointer-events:none; text-align:center}}
.mk .lbl b{{display:block; font-weight:600}}
.mk .lbl i{{display:block; font-style:normal; font-size:11px; color:#a9a9b2; margin-top:2px}}
.mk:hover .lbl{{opacity:1}}
.mk.hit .lbl{{opacity:1}}
.layers{{position:fixed; left:24px; top:56px; z-index:10; display:flex; gap:6px}}
.laybtn{{height:32px; padding:0 12px; border-radius:7px; border:1px solid var(--line);
  background:rgba(16,16,18,.9); color:#a8a8b0; font:inherit; font-size:13px; cursor:pointer}}
.laybtn:hover{{color:#eee; border-color:#3a3a42}}
.laybtn.on{{color:#fff; border-color:#5a5a66; background:rgba(30,30,35,.95)}}
.search{{position:fixed; left:24px; top:100px; z-index:10; width:280px}}
.search input{{width:100%; height:38px; padding:0 12px; border-radius:8px; border:1px solid var(--line);
  background:rgba(16,16,18,.92); color:var(--ink); font:inherit; font-size:14px}}
.search input:focus{{outline:none; border-color:#3a3a42}}
.qres{{margin:6px 0 0; background:rgba(16,16,18,.97); border:1px solid var(--line); border-radius:8px;
  overflow:hidden; max-height:340px; overflow-y:auto}}
.qres button{{display:block; width:100%; text-align:left; padding:9px 12px; background:none; border:0;
  border-bottom:1px solid #1e1e22; color:var(--ink); font:inherit; font-size:14px; cursor:pointer}}
.qres button:last-child{{border-bottom:0}}
.qres button:hover, .qres button.sel{{background:#202026}}
.qres small{{display:block; color:var(--dim); font-size:12px; margin-top:2px}}
.ctl{{position:fixed; right:24px; bottom:24px; display:flex; gap:6px; z-index:9}}
.ctl button{{min-width:38px; height:38px; padding:0 12px; border-radius:8px; border:1px solid var(--line);
  background:rgba(16,16,18,.92); color:var(--ink); font:inherit; font-size:15px; cursor:pointer}}
.ctl button:hover{{background:#1d1d21}}
/* знаки на метках читаются только если помнить, что они значат */
.legend{{position:fixed; left:24px; bottom:24px; display:flex; gap:16px; align-items:center;
  font-size:12.5px; color:var(--dim); z-index:9; pointer-events:none;
  background:rgba(16,16,18,.92); border:1px solid var(--line); border-radius:8px; padding:7px 11px}}
.legend span{{display:flex; align-items:center; gap:6px}}
.legend i{{width:18px; height:18px; border-radius:50%; background:#101013; box-sizing:border-box;
  border:1px solid rgba(255,255,255,.62); display:flex; align-items:center; justify-content:center;
  color:#f4f4f7; font:600 13px/1 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; font-style:normal}}
.legend i svg{{width:13px; height:13px; display:block}}
</style>
</head>
<body>
<div class="bar"><span class="count"><b id="done">0</b> / {total} collected</span>
  <button class="bar-btn" type="button" id="exp">Save</button>
  <label class="bar-btn" for="imp">Load</label><input id="imp" type="file" accept=".json,application/json" hidden>
  <a href="index.html?v={stamp}">← Items</a></div>
<div class="hold" id="hold"><canvas id="mapcv"></canvas><div class="stage" id="stage"><div class="mkl" id="mkl"></div></div></div>
<div class="overlay" id="ov" hidden></div>
<div id="cards" hidden>""" + cards + f"""</div>
<div class="layers"><button type="button" class="laybtn on" data-w="0">The Lands Between</button><button
  type="button" class="laybtn" data-w="1">Realm of Shadow</button></div>
<div class="search"><input id="q" type="search" placeholder="Find item or place…" autocomplete="off"
  spellcheck="false"><div class="qres" id="qres" hidden></div></div>
<div class="legend" id="legend"></div>
<div class="ctl"><button type="button" data-zoom="in">+</button><button type="button" data-zoom="out">−</button><button type="button" data-zoom="reset">Fit</button><button type="button" id="num">Next</button></div>
<script>
(function(){{
  var MIG={mig_json}, PLACES={places_json}, PINLBL={pinlbl_json}, NOPIN={nopin_json}, QI={qitems_json};
  var KEY='erplan.v2.done', done=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
  // переименование мест не должно стирать отметки: старый ключ переезжает в новый
  (function(){{
    var changed=false;
    Object.keys(MIG).forEach(function(k){{
      if(done.has(k) && !done.has(MIG[k])){{ done.add(MIG[k]); done.delete(k); changed=true; }}
    }});
    if(changed) localStorage.setItem(KEY,JSON.stringify([...done]));
  }})();
  //__SYNC__
  function itemDone(id){{
    if(done.has(id)) return true;
    var ps=PLACES[id];
    if(!ps||!ps.length){{
      // предмет без известных мест: подходит любой его ключ — отметка не пропадает
      var hit=false;
      done.forEach(function(k){{ if(k.indexOf(id+'@')===0) hit=true; }});
      return hit;
    }}
    for(var i=0;i<ps.length;i++){{ if(!done.has(ps[i])) return false; }}
    return true;
  }}
  function countFound(id){{
    var ps=PLACES[id]||[], c=0;
    ps.forEach(function(k){{ if(done.has(k)) c++; }});
    return c;
  }}
  function setDone(on,k){{
    if(on) done.add(k); else done.delete(k);
    localStorage.setItem(KEY,JSON.stringify([...done]));
  }}
  // вторая страница в соседней вкладке меняет то же хранилище — забираем и перерисовываем
  window.addEventListener('storage',function(e){{
    if(e.key!==KEY) return;
    done=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
    if(typeof paint==='function') paint(); else if(typeof repaint==='function') repaint();
  }});
  window.addEventListener('focus',function(){{
    var v=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
    var same=v.size===done.size;
    if(same){{ v.forEach(function(k){{ if(!done.has(k)) same=false; }}); }}
    if(same) return;
    done=v;
    if(typeof paint==='function') paint(); else if(typeof repaint==='function') repaint();
  }});
  function wireSaveLoad(refresh){{    var exp=document.getElementById('exp'), imp=document.getElementById('imp');
    if(exp) exp.addEventListener('click',function(){{
      var blob=new Blob([JSON.stringify([...done],null,1)],{{type:'application/json'}});
      var a=document.createElement('a');
      a.href=URL.createObjectURL(blob); a.download='elden-ring-progress.json'; a.click();
      setTimeout(function(){{URL.revokeObjectURL(a.href);}},2000);
    }});
    if(imp) imp.addEventListener('change',function(){{
      var f=imp.files&&imp.files[0]; if(!f) return;
      var rd=new FileReader();
      rd.onload=function(){{
        try{{
          var v=JSON.parse(rd.result);
          if(Array.isArray(v)){{ v.forEach(function(k){{ done.add(k); }}); }}
        }}catch(e){{}}
        localStorage.setItem(KEY,JSON.stringify([...done])); refresh(); imp.value='';
      }};
      rd.readAsText(f);
    }});
  }}
  var MK={markers_json};
  var ITEMS={ids_json};
  var RANK={rank_json}, OWN={own_json}, LASTKEY='erplan.v2.last';
  var NEED={need_json};
  function found(id){{ return countFound(id); }}
  function paintProg(){{
    document.querySelectorAll('.prog').forEach(function(p){{
      var id=p.dataset.id, need=+p.dataset.need, c=Math.min(found(id),need);
      p.textContent=c+' / '+need+' found';
      p.classList.toggle('on', c>=need);
    }});
  }}
  var hold=document.getElementById('hold'), stage=document.getElementById('stage'), mkl=document.getElementById('mkl'),
      cv=document.getElementById('mapcv'), cx=cv.getContext('2d',{{alpha:false}});
  var st={{x:0,y:0,s:0.3}};
  // три уровня одной карты: издалека лёгкая, вблизи подробная
  // два листа: 0 — Междуземье, 1 — Земли теней. У каждого свои размеры и свои уменьшенные копии
  var TILEM={tiles_json};
  // w/h — полный размер листа, а не первый (самый мелкий) уровень: от него считается и посадка
  // карты, и предел приближения. С первым уровнем потолок зума падал вчетверо, и «сильно зумить»
  // пропадало — ровно это и случилось при переходе на плитки
  var WORLDS=[{{w:TILEM.world[TILEM.world.length-1].w, h:TILEM.world[TILEM.world.length-1].h, lv:TILEM.world}},
              {{w:TILEM.dlc[TILEM.dlc.length-1].w, h:TILEM.dlc[TILEM.dlc.length-1].h, lv:TILEM.dlc}}];
  var cur=0, LV=WORLDS[0].lv, lv=0, FULL=WORLDS[0].w;
  function W(){{ return WORLDS[cur]; }}
  function setWorld(i){{
    if(i===cur) return;
    cur=i; LV=WORLDS[i].lv; lv=0; FULL=WORLDS[i].w;
    document.querySelectorAll('.laybtn').forEach(function(b){{ b.classList.toggle('on', +b.dataset.w===cur); }});
    mkl.dataset.pin=''; mkl.dataset.sig='';
    fit(); schedule();
  }}

  // Карта рисуется куском холста размером с экран. Файлы листов не подменяются
  // у картинки в разметке — они просто источники для рисования, и держит их только память.
  var cw=0, ch=0, pics={{}};
  function pic(src){{
    var im=pics[src];
    if(!im){{
      im=new Image();
      im.onload=function(){{ apply(); }};
      im.src=src; pics[src]=im;
    }}
    return im;
  }}
  function sizeCv(){{
    var d=window.devicePixelRatio||1, w=hold.clientWidth, h=hold.clientHeight;
    var nw=Math.round(w*d), nh=Math.round(h*d);
    if(nw!==cv.width || nh!==cv.height){{ cv.width=nw; cv.height=nh; }}
    cw=w; ch=h;
  }}
  // Рисуем только те плитки, что попали в кадр, плюс по одной в запас со всех сторон,
  // чтобы при сдвиге не появлялась пустота. Границы плиток округляются одной и той же
  // формулой — поэтому между ними нет щелей.
  var TILE=512;
  function drawMap(k){{
    sizeCv();
    cx.setTransform(1,0,0,1,0,0);
    cx.fillStyle='#0b0b0c'; cx.fillRect(0,0,cv.width,cv.height);
    var L=LV[lv], d=window.devicePixelRatio||1, step=TILE*k*d;
    if(!(step>0)) return false;
    var ox=st.x*d, oy=st.y*d;
    var c0=Math.max(0, Math.floor(-ox/step)-1), c1=Math.min(L.cols-1, Math.floor((cv.width-ox)/step)+1);
    var r0=Math.max(0, Math.floor(-oy/step)-1), r1=Math.min(L.rows-1, Math.floor((cv.height-oy)/step)+1);
    for(var c=c0;c<=c1;c++) for(var r=r0;r<=r1;r++){{
      var im=pic(L.dir+'/'+c+'_'+r+'.webp');
      if(!im.complete || !im.naturalWidth) continue;
      var x0=Math.round(ox+c*step), y0=Math.round(oy+r*step);
      var x1=Math.round(ox+(c+1)*step), y1=Math.round(oy+(r+1)*step);
      cx.drawImage(im, x0, y0, x1-x0, y1-y0);
    }}
    return true;
  }}
  var raf=0, mkey='';
  function apply(){{
    if(raf) return;
    raf=requestAnimationFrame(function(){{
      raf=0;
      // масштаб в координатах полной карты: им же меряются смещения пузырьков
      pickLevelNow();
      var sf=st.s, k=sf*FULL/LV[lv].w;
      var ready=drawMap(k);
      stage.style.transform='translate3d('+st.x+'px,'+st.y+'px,0) scale('+k+')';
      // метки внутри слоя двигаются вместе с картой, поэтому на панораме их не трогаем:
      // пересчёт нужен только когда меняется масштаб, уровень картинки или лист
      var key=Math.round(sf*4000)+':'+lv+':'+cur;
      if(key!==mkey){{ mkey=key; placeMarkers(k, sf); }}
      if(ready) firstPaint();
    }});
  }}
  // уровень выбирается тут же, в том же кадре: подробные плитки должны приходить
  // по ходу приближения, а не одним прыжком после того, как колесо остановилось
  function pickLevelNow(){{
    var need=st.s*FULL*(window.devicePixelRatio||1), pick=LV.length-1;
    for(var i=0;i<LV.length;i++){{ if(LV[i].w>=need){{ pick=i; break; }} }}
    if(pick!==lv) lv=pick;
  }}
  // следующий уровень грузится, пока он ещё не нужен: иначе первый шаг колеса вглубь
  // ждёт, пока приедут и распакуются новые плитки
  function prefetchNext(){{
    var i=lv+1; if(i>=LV.length) return;
    var L=LV[i], d=window.devicePixelRatio||1, k=st.s*FULL/L.w, step=512*k*d;
    if(!(step>8)) return;
    var ox=st.x*d, oy=st.y*d, n=0;
    var c0=Math.max(0,Math.floor(-ox/step)-1), c1=Math.min(L.cols-1,Math.floor((cv.width-ox)/step)+1);
    var r0=Math.max(0,Math.floor(-oy/step)-1), r1=Math.min(L.rows-1,Math.floor((cv.height-oy)/step)+1);
    for(var c=c0;c<=c1;c++) for(var r=r0;r<=r1;r++){{ pic(L.dir+'/'+c+'_'+r+'.webp'); if(++n>40) return; }}
  }}
  var lvT=0;
  function schedule(){{ clearTimeout(lvT); lvT=setTimeout(function(){{
    prefetchNext();
  }},80); }}
  function fit(){{ var w=hold.clientWidth,h=hold.clientHeight;
    st.s=Math.min(w/FULL,h/W().h); st.x=(w-FULL*st.s)/2; st.y=(h-W().h*st.s)/2;
    apply(); schedule(); }}
  function zoomAt(mx,my,f){{ var ns=Math.min(1.6,Math.max(0.1,st.s*f));
    st.x=mx-(mx-st.x)*(ns/st.s); st.y=my-(my-st.y)*(ns/st.s); st.s=ns; apply(); schedule(); }}
  // черепок нарисован линией, а не взят эмодзи: эмодзи в системе разный и в 22 px кашеобразный
  var SKULL='<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.6C7.4 2.6 3.7 6 3.7 10.3c0 2.6 1.3 4.8 3.3 6.1v2.3c0 1 .9 1.9 1.9 1.9h.9v-1.5h1.1v1.5h1.1v-1.5h1.1v1.5h1.1v-1.5h1.1v1.5h.9c1 0 1.9-.9 1.9-1.9v-2.3c2-1.3 3.3-3.5 3.3-6.1 0-4.3-3.7-7.7-8.3-7.7z"/><ellipse cx="9.2" cy="9.8" rx="1.65" ry="1.9" fill="#101013"/><ellipse cx="14.8" cy="9.8" rx="1.65" ry="1.9" fill="#101013"/><path fill="#101013" d="M12 12.5l.95 1.85h-1.9z"/><path stroke="#101013" stroke-width="1.1" d="M10.7 17.2v1.5M13.3 17.2v1.5"/></svg>';
  var lg=document.getElementById('legend');
  if(lg) lg.innerHTML='<span><i>'+SKULL+'</i>босс, без боя не забрать</span>'
    + '<span><i>?</i>убить можно, но с последствиями</span>'
    + '<span><i>!</i>награда за просьбу</span>';
  MK.forEach(function(m){{
    var b=document.createElement('button'); b.type='button'; b.className='mk';
    m.kk=m.k||m.id.slice(1);
    m.lay=m.w||0;
    var wd=WORLDS[m.lay];
    m.wx=m.x/100*wd.w; m.wy=m.y/100*wd.h;
    var pn=m.pl||'';
    b.setAttribute('aria-label',pn?m.n+' · '+pn:m.n); b.setAttribute('data-id',m.id);
    if(m.aq) b.className='mk'+(m.aq.k==='npc'?' kdnpc':'');
    // знак — это вопрос «что меня ждёт», а не степень нужности: босс, выбор с подвохом,
    // награда за просьбу. Обычный враг, тело и лавка остаются без знака
    var kd='';
    if(m.aq && m.aq.s){{
      var gl = m.aq.s==='q' ? '?' : (m.aq.s==='quest' ? '!' : SKULL);
      kd='<i class="kd kd-'+m.aq.s+'" aria-hidden="true">'+gl+'</i>';
    }}
    b.innerHTML=kd+'<span class="nxt">NEXT</span><span class="stem"></span><span class="bub"><img alt="" src="'+m.i+'"></span><span class="dot"><img alt="" src="'+m.i+'"></span><span class="lbl"><b>'+m.n+'</b>'+(m.pl?'<i>'+m.pl+'</i>':'')+'</span>';
    b.addEventListener('click',function(e){{ e.stopPropagation(); openCard(m.id,m.kk); }});
    m.b=b; mkl.appendChild(b);
  }});
  function placeMarkers(stageK, sf){{
    var k=sf;
    // метка крупнее по мере приближения: издалека точка, вблизи читаемая иконка
    var eff=sf;
    var msz=eff>0.22?26:38, pin=eff>0.5;
    // положения считаются в пикселях текущего файла картинки, обратный масштаб держит
    // метку одного размера на экране при любом приближении
    var f=LV[lv].w/FULL, inv=1/stageK;
    if(mkl.dataset.sz!==String(msz)){{ mkl.style.setProperty('--msz',msz+'px'); mkl.dataset.sz=msz; }}
    if(mkl.dataset.pin!==String(pin)+':'+cur){{
      mkl.dataset.pin=String(pin)+':'+cur;
      MK.forEach(function(m){{ if(m.b) m.b.classList.toggle('pin', pin && m.lay===cur); }});
    }}
    // точка всегда стоит там, где лежит предмет. Смещаются только пузырьки вблизи,
    // и считаем их в координатах карты — тогда панорамирование не дрожит
    var sig=Math.round(k*2000)+':'+String(pin)+':'+cur;
    if(mkl.dataset.sig!==sig){{
      mkl.dataset.sig=sig;
      computeBubbles(pin ? 54/k : 0);
    }}
    MK.forEach(function(m){{
      if(!m.b) return;
      m.b.style.display = (m.lay===cur) ? '' : 'none';
      if(m.lay!==cur) return;
      m.b.style.transform='translate3d('+(m.wx*f).toFixed(1)+'px,'+(m.wy*f).toFixed(1)+'px,0)'
                        +' scale('+inv.toFixed(4)+') translate(-50%,-50%)';
      var bxs=(m.bx||0)*k, bys=(m.by||0)*k;
      m.b.style.setProperty('--bx', bxs.toFixed(1)+'px');
      m.b.style.setProperty('--by', bys.toFixed(1)+'px');
      var stl=m.b.querySelector('.stem');
      if(stl){{
        // пузырёк висит на 41 px выше точки: линия идёт от точки к центру пузырька
        var vx=bxs, vy=bys-41, len=Math.hypot(vx,vy);
        // элемент поворачивается вокруг точки: его «низ» должен смотреть в центр пузырька,
        // поэтому угол считается от вертикали, а не от горизонтали
        var ang=Math.atan2(-vx, vy)*180/Math.PI;
        stl.style.height=Math.max(0,len-23).toFixed(1)+'px';
        stl.style.transform='rotate('+ang.toFixed(1)+'deg)';
      }}
    }});
    if(!mkl.classList.contains('ready')) mkl.classList.add('ready');
  }}
  // веер пузырьков: центр пузырька отодвигается от точки, пока соседи не перестанут слипаться
  function computeBubbles(sepm){{
    MK.forEach(function(m){{ m.bx=0; m.by=0; }});
    if(sepm<=0) return;              // издалека пузырьков нет — и разводить нечего
    var MV=MK.filter(function(m){{ return m.b && m.lay===cur; }});
    var cl=[];
    MV.forEach(function(m){{
      if(!m.b) return;
      for(var i=0;i<cl.length;i++){{
        var c=cl[i];
        if(Math.abs(c.x-m.wx)<sepm && Math.abs(c.y-m.wy)<sepm){{ c.v.push(m); return; }}
      }}
      cl.push({{x:m.wx, y:m.wy, v:[m]}});
    }});
    cl.forEach(function(c){{
      var n=c.v.length;
      var R=n<2 ? 0 : (sepm*0.98)/(2*Math.sin(Math.PI/n));
      c.v.forEach(function(m,i){{
        if(!R){{ m.bx=0; m.by=0; return; }}
        var a=-Math.PI/2+i*2*Math.PI/n;
        m.bx=Math.cos(a)*R; m.by=Math.sin(a)*R;
      }});
    }});
    // соседние кластеры тоже могут слипнуться: расталкиваем уже сами пузырьки
    for(var it=0; it<24; it++){{
      var moved=false;
      for(var i2=0; i2<MV.length; i2++) for(var j2=i2+1; j2<MV.length; j2++){{
        var a2=MV[i2], b2=MV[j2];
        var ux=(b2.wx+b2.bx)-(a2.wx+a2.bx), uy=(b2.wy+b2.by)-(a2.wy+a2.by);
        var d=Math.hypot(ux,uy);
        if(d>=sepm) continue;
        if(d<0.01){{ ux=1; uy=0; d=1; }}
        var push=(sepm-d)/2, nx=ux/d*push, ny=uy/d*push;
        a2.bx-=nx; a2.by-=ny; b2.bx+=nx; b2.by+=ny; moved=true;
      }}
      if(!moved) break;
    }}
  }}
  var ov=document.getElementById('ov'), cards=document.getElementById('cards');
  function openCard(id,key){{
    var src=cards.querySelector('#'+id); if(!src) return;
    var node=src.cloneNode(true); node.hidden=false;
    ov.innerHTML=''; ov.appendChild(node); ov.hidden=false; ov.scrollTop=0;
    // браузер прыгает к #hash после setState — возвращаем карточку к началу
    requestAnimationFrame(function(){{ ov.scrollTop=0; }});
    setTimeout(function(){{ ov.scrollTop=0; }},120);
    document.documentElement.classList.add('locked');
    var mark=key||id.slice(1);
    var mm=MK.filter(function(x){{ return x.kk===mark; }})[0];
    // клип играет только там, где он виден: у карточки места он скрыт, а звук из невидимого
    // видео — это баг, который слышно, но не видно
    var v=node.querySelector('video[data-src]');
    if(v && !mm){{ v.src=v.dataset.src; var pr=v.play(); if(pr&&pr.catch)pr.catch(function(){{}}); }}
    if(mm){{
      // режим «карточка на карте»: приоритет — место и как забрать
      node.classList.add('pincard');
      // У предмета с несколькими точками карточка не содержит блока точки вовсе: он собирался
      // один раз на предмет. Поэтому для метки блок строится здесь, из её собственных данных.
      var block=node.querySelector('.pinblock');
      if(!block){{
        block=document.createElement('div'); block.className='pinblock';
        block.innerHTML='<p class="pinlabel"></p><span class="pinshot"><img alt="" loading="lazy">'
                        + '</span><p class="pinhow"></p><p class="pinsrc"></p>';
        var where=node.querySelector('.where');
        if(where){{ where.insertBefore(block, where.firstChild); }}
        else {{
          where=document.createElement('div'); where.className='where';
          where.appendChild(block);
          var body=node.querySelector('.card-body')||node;
          var foot=body.querySelector('.card-foot');
          if(foot) body.insertBefore(where, foot); else body.appendChild(where);
        }}
      }}
      var wr=node.querySelector('.where > p:not([class])');
      if(wr && mm.rt) wr.hidden=true;
      var im=node.querySelector('.pincrop img');
      if(im && mm.c) im.src=mm.c;
      var lb=node.querySelector('.pinlabel');
      if(lb) lb.textContent=mm.pl||'';
      var how=node.querySelector('.pinhow');
      if(how) how.textContent=mm.rt||'';
      // Блок точки остаётся внутри .where: сначала предмет (иконка, имя, тип) — потом место.
      // Вынос его на самый верх карточки делал из карточки ребус: карта раньше названия.
      var ps=node.querySelector('.pinshot');
      if(ps){{
        var psi=ps.querySelector('img');
        if(mm.s){{
          // размеры ставим до src: картинка займёт своё место заранее, и карточка не прыгнет,
          // когда она догрузится
          if(mm.sw && mm.sh){{ psi.setAttribute('width',mm.sw); psi.setAttribute('height',mm.sh); }}
          psi.src=mm.s; ps.hidden=false;
        }} else if(psi && psi.getAttribute('src')){{
          // у предмета с одной точкой карточка уже несёт кадр этого места: у метки своего файла
          // может не быть, и снимок пропадал ровно там, где он и нужен, — на карте (28.11.2026)
          ps.hidden=false;
        }} else {{ ps.hidden=true; }}
      }}
      // «кто должен умереть» — про ЭТУ точку, а не про предмет: у семян это разные случаи
      var kl=node.querySelector('.killline');
      if(mm.aq){{
        if(!kl){{
          kl=document.createElement('p'); kl.className='killline';
          var wr0=node.querySelector('.where');
          var body0=node.querySelector('.card-body')||node;
          if(wr0 && wr0.parentNode) wr0.parentNode.insertBefore(kl, wr0.nextSibling);
          else body0.appendChild(kl);
        }}
        kl.textContent=mm.aq.t; kl.hidden=false;
      }}
      // у карточки с метки свой маршрут: общая подсказка «почему пин здесь» повторяла бы его
      var hnt=node.querySelector('.hint');
      if(hnt && mm.rt) hnt.hidden=true;
      var src2=node.querySelector('.pinsrc');
      // английская строка — только там, где русского маршрута ещё нет
      if(src2) src2.textContent=(mm.rt?'':(mm.pd||''));
    }}
    node.querySelectorAll('.vchip').forEach(function(ch){{
      ch.addEventListener('click',function(){{
        var vv=node.querySelector('video'); if(!vv) return;
        node.querySelectorAll('.vchip').forEach(function(x){{x.classList.remove('on');}});
        ch.classList.add('on'); vv.src=ch.dataset.src;
        if(ch.dataset.poster) vv.poster=ch.dataset.poster;
        var p2=vv.play(); if(p2&&p2.catch)p2.catch(function(){{}});
      }});
    }});
    var gb=node.querySelector('.got');
    if(gb) gb.addEventListener('click',function(){{
      if(done.has(mark)){{
        done.delete(mark);
      }} else {{
        done.add(mark);
        var pt=MK.filter(function(x){{return x.kk===mark;}})[0];
        if(pt) localStorage.setItem(LASTKEY, JSON.stringify({{x:pt.wx,y:pt.wy}}));
      }}
      localStorage.setItem(KEY,JSON.stringify([...done]));
      this.classList.toggle('on', done.has(mark));
      repaint();
    }});
    if(gb) gb.classList.toggle('on', done.has(mark));
  }}
  function closeCard(){{ var v=ov.querySelector('video'); if(v){{v.pause();v.removeAttribute('src');}}
    ov.hidden=true; ov.innerHTML=''; document.documentElement.classList.remove('locked'); }}
  ov.addEventListener('click',function(e){{ if(e.target===ov) closeCard(); }});
  document.addEventListener('keydown',function(e){{ if(e.key==='Escape') closeCard(); }});
  var NKEY='erplan.v2.num', mode=localStorage.getItem(NKEY)||'off';
  function lastPoint(){{ try{{ return JSON.parse(localStorage.getItem(LASTKEY)||'null'); }}catch(e){{ return null; }} }}
  function paintNext(){{
    MK.forEach(function(m){{ if(m.b) m.b.classList.remove('next'); }});
    if(mode==='off') return;
    var cand=MK.filter(function(m){{ return m.b && m.lay===cur && !m.b.classList.contains('done') && !OWN[m.id.slice(1)]; }});
    if(!cand.length) return;
    var last=lastPoint();
    cand.forEach(function(m){{
      var pr=RANK[m.id.slice(1)]||[999,999];
      m._t=pr[0]*10000+pr[1]*1000;
      m._s=(mode==='near' && last) ? Math.hypot(m.wx-last.x,m.wy-last.y) : m._t;
    }});
    cand.sort(mode==='near'
      ? function(a,b){{ return (a._s-b._s)||(a._t-b._t); }}
      : function(a,b){{ return (a._t-b._t); }});
    cand[0].b.classList.add('next');
  }}
  var numBtn=document.getElementById('num');
  function paintMode(){{
    if(numBtn){{
      numBtn.textContent = mode==='near' ? 'Next: nearest' : 'Next: order';
      numBtn.classList.add('on');
      numBtn.dataset.mode = mode;
    }}
    paintNext();
  }}
  if(numBtn) numBtn.addEventListener('click',function(){{
    mode = mode==='near' ? 'order' : 'near';
    localStorage.setItem(NKEY,mode); paintMode();
  }});
  function repaint(){{
    paintProg();
    var full=0;
    ITEMS.forEach(function(it){{
      if(itemDone(it)) full++;
    }});
    document.getElementById('done').textContent=full;
    MK.forEach(function(m){{
      if(!m.b) return;
      m.b.classList.toggle('done', done.has(m.kk) || done.has(m.id.slice(1)));
      m.b.style.display='';
    }});
    paintNext();
  }}
  repaint();
  wireSaveLoad(repaint);
  paintMode();
  function focusHash(){{
    var h=location.hash.replace('#k','');
    if(!h) return false;
    var m=MK.filter(function(x){{return x.id.slice(1)===h;}})[0];
    if(!m) return false;
    var iw=W().w, ih=W().h;
    st.s=1.1;
    st.x=-(m.x/100)*iw*st.s+window.innerWidth/2;
    st.y=-(m.y/100)*ih*st.s+window.innerHeight/2;
    apply(); schedule(); return true;
  }}
  // первый кадр: как только лист нарисован, ставим вид — fit или точку из ссылки
  var firstLoad=true;
  function firstPaint(){{
    if(!firstLoad) return;
    firstLoad=false;
    if(!focusHash()) fit();
  }}
  // поиск: имя предмета или место, клик ведёт к метке и открывает карточку
  var q=document.getElementById('q'), qres=document.getElementById('qres'), qsel=0;
  function qnorm(t){{
    return String(t||'').normalize('NFD').replace(/[̀-ͯ]/g,'')
      .toLowerCase().replace(/ё/g,'е').replace(/[^a-zа-я0-9]+/g,' ').trim();
  }}
  function qhits(term){{
    var t=qnorm(term); if(t.length<2) return [];
    var out=[];
    MK.forEach(function(m){{
      var hay=qnorm(m.n)+' '+qnorm(m.r)+' '+qnorm(m.pl);
      if(hay.indexOf(t)<0) return;
      out.push(m);
    }});
    out.sort(function(a,b){{
      var an=qnorm(a.n).indexOf(t)===0?0:1, bn=qnorm(b.n).indexOf(t)===0?0:1;
      return an-bn || a.n.length-b.n.length;
    }});
    // предмет, открывающийся квестом, метки не имеет: он находится и ведёт в список
    QI.forEach(function(x){{
      var hay=qnorm(x.n)+' '+qnorm(x.r)+' '+qnorm(x.q);
      if(hay.indexOf(t)>=0) out.push({{n:x.n, r:x.r, q:x.q, kid:x.id, qmode:1}});
    }});
    // у расходника сорок точек: в подсказках он один, а не восемь раз
    var seen={{}}, uniq=[];
    out.forEach(function(m){{ if(seen[m.id]) return; seen[m.id]=1; uniq.push(m); }});
    return uniq.slice(0,8);
  }}
  function qpaint(){{
    var hits=qhits(q.value);
    if(!hits.length){{ qres.hidden=true; qres.innerHTML=''; return; }}
    qsel=Math.min(qsel,hits.length-1);
    qres.innerHTML=hits.map(function(m,i){{
      var sub = m.qmode ? ('квест · ' + m.q + ' · карточка в списке')
                        : ((m.pl||'') ? ('PIN · ' + m.pl) : '');
      return '<button type="button" data-i="'+i+'" class="'+(i===qsel?'sel':'')+'">'+m.n+
             '<small>'+sub+'</small></button>';
    }}).join('');
    qres.hidden=false;
    [...qres.querySelectorAll('button')].forEach(function(b,i){{
      b.addEventListener('click',function(){{ qgo(hits[i]); }});
    }});
  }}
  function qgo(m){{
    if(!m) return;
    if(m.qmode){{ location.href='index.html#k'+m.kid; return; }}
    if(m.lay!==cur) setWorld(m.lay);   // предмет на другом листе — сначала переключаем лист
    st.s=Math.max(st.s,1.1);
    st.x=-(m.x/100)*FULL*st.s+window.innerWidth/2;
    st.y=-(m.y/100)*W().h*st.s+window.innerHeight/2;
    apply(); schedule();
    // поиск — это «покажи, где», а не «открой»: карточку человек откроет сам, если захочет
    MK.forEach(function(x){{ if(x.b) x.b.classList.remove('hit'); }});
    if(m.b){{ m.b.classList.add('hit'); setTimeout(function(){{ m.b.classList.remove('hit'); }},1600); }}
    q.value=''; qres.hidden=true;
  }}
  if(q){{
    q.addEventListener('input',function(){{ qsel=0; qpaint(); }});
    q.addEventListener('keydown',function(e){{
      var hits=qhits(q.value);
      if(e.key==='ArrowDown'){{ qsel=Math.min(qsel+1,hits.length-1); qpaint(); e.preventDefault(); }}
      else if(e.key==='ArrowUp'){{ qsel=Math.max(0,qsel-1); qpaint(); e.preventDefault(); }}
      else if(e.key==='Enter'){{ qgo(hits[qsel]||hits[0]); e.preventDefault(); }}
      else if(e.key==='Escape'){{ q.value=''; qres.hidden=true; }}
    }});
    document.addEventListener('click',function(e){{
      if(!e.target.closest('.search')) qres.hidden=true;
    }});
  }}
  hold.addEventListener('wheel',function(e){{ e.preventDefault(); var r=hold.getBoundingClientRect();
    zoomAt(e.clientX-r.left,e.clientY-r.top,e.deltaY<0?1.18:0.85); }},{{passive:false}});
  var drag=null;
  hold.addEventListener('pointerdown',function(e){{ if(e.target.closest('.mk'))return;
    drag={{x:e.clientX-st.x,y:e.clientY-st.y}}; hold.classList.add('dragging'); hold.setPointerCapture(e.pointerId); }});
  hold.addEventListener('pointermove',function(e){{ if(!drag)return; st.x=e.clientX-drag.x; st.y=e.clientY-drag.y; apply(); }});
  hold.addEventListener('pointerup',function(){{ drag=null; hold.classList.remove('dragging'); }});
  document.querySelectorAll('.laybtn').forEach(function(b){{
    b.addEventListener('click',function(){{ setWorld(+b.dataset.w); }});
  }});
  document.querySelectorAll('.ctl button').forEach(function(b){{
    b.addEventListener('click',function(){{
      var r=hold.getBoundingClientRect();
      if(b.dataset.zoom==='in') zoomAt(r.width/2,r.height/2,1.3);
      else if(b.dataset.zoom==='out') zoomAt(r.width/2,r.height/2,0.77);
      else if(b.dataset.zoom==='reset') fit();
    }});
  }});
  window.addEventListener('resize',fit);
  apply();
}})();
</script>
</body>
</html>"""
    layer = sync_js()
    doc = doc.replace("  //__SYNC__", layer)
    map_doc = map_doc.replace("  //__SYNC__", layer)
    assert "__SYNC__" not in doc and "__SYNC__" not in map_doc, "слой комнаты не вставился"
    open(os.path.join(HERE, "map.html"), "w", encoding="utf-8").write(map_doc)

    open(os.path.join(HERE, "app.css"), "w", encoding="utf-8").write(css_source.replace("{{", "{").replace("}}", "}"))
    open(OUT, "w", encoding="utf-8").write(doc)
    print("written", OUT, len(doc.encode("utf-8")), "bytes on disk;", len(items), "items")


if __name__ == "__main__":
    main()
