#!/usr/bin/env python
"""Builds map crops with a real pin for every item.

Source of truth: the wiki's DataMaps definition (Map:ELDEN RING). It gives
- the full map image `ER Map Lands Between 1.13.webp`, 9645x9119, and
- 238 named landmarks with pixel coordinates in that image,
  where px = x and py = image_height - y (the CRS counts y from the bottom).

For every item we take the landmark named in its "where to find" text, so the pin sits on a place
the source actually knows, not on my guess. When the text only names a region, the pin is marked
approximate and the region name is used.

Run:  python pins.py [--refresh]
"""
import json, os, re, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "media")
PINS = os.path.join(MEDIA, "pins")
MAP = os.path.join(MEDIA, "maps", "worldmap.webp")
LANDMARKS = os.path.join(HERE, "landmarks.json")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/157.0.0.0 Safari/537.36", "Accept": "application/json"}
REGIONS = {"PlaceNameLimgrave", "PlaceNameLiurnia", "PlaceNameAltus", "PlaceNameCaelid",
           "PlaceNameMountaintops", "PlaceNameSiofra", "PlaceNameAinsel", "PlaceNameDeeproot"}


def api(query):
    url = "https://eldenring.wiki.gg/api.php?" + query
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))


def fetch_landmarks():
    q = "action=parse&page=%s&prop=wikitext&format=json" % urllib.parse.quote("Map:ELDEN RING")
    text = api(q)["parse"]["wikitext"]["*"].replace("&quot;", '"')
    data = json.loads(text)
    out = []
    for group, markers in data["markers"].items():
        for m in markers:
            out.append({"name": m["name"], "x": m["x"], "y": m["y"],
                        "group": group, "region": group in REGIONS})
    json.dump(out, open(LANDMARKS, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return out


def fetch_map():
    if os.path.exists(MAP) and "--refresh" not in sys.argv:
        return
    os.makedirs(os.path.dirname(MAP), exist_ok=True)
    q = "action=query&titles=%s&prop=imageinfo&iiprop=url&format=json" % urllib.parse.quote(
        "File:ER Map Lands Between 1.13.webp")
    url = list(api(q)["query"]["pages"].values())[0]["imageinfo"][0]["url"]
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
    open(MAP, "wb").write(data)
    print("карта скачана:", len(data) // 1024, "КБ")


MULTI = {}
_ep = os.path.join(HERE, "essentials_pins.json")
if os.path.exists(_ep):
    MULTI = json.load(open(_ep, encoding="utf-8"))

ALIAS = {
    "pastor of vows": "Church of Vows",
    "schoolhouse classroom": "Academy of Raya Lucaria",
    "debate parlor": "Academy of Raya Lucaria",
    "main caria manor gate": "Caria Manor",
    "royal moongazing grounds": "Caria Manor",
    "academy of raya lucaria": "Academy of Raya Lucaria",
    "raya lucaria academy": "Academy of Raya Lucaria",
    "inner raya lucaria": "Academy of Raya Lucaria",
    "third church of marika": "Third Church of Marika",
    "swamp of aeonia": "Swamp of Aeonia",
    "street of sages ruins": "Street of Sages Ruins",
}
NAME = {}


def match(where, landmarks):
    """Longest landmark name that occurs in the location text; regions are a weaker fallback."""
    text = " " + (where or "").lower() + " "
    for phrase, name in ALIAS.items():
        if phrase in text:
            hit = next((m for m in landmarks if m["name"] == name), None)
            if hit:
                return hit
    best = None
    for m in landmarks:
        n = m["name"].lower()
        if len(n) < 5:
            continue
        if n in text:
            if m.get("region"):
                continue                      # регион — не ориентир: пина не будет
            if NAME.get(m["name"], 0) > 1:
                continue                      # имя неоднозначно (11 «Minor Erdtree») — не гадаем
            score = len(n)
            if best is None or score > best[0]:
                best = (score, m)
    return best[1] if best else None


def slugify(name):
    s = name.lower().replace("é", "e").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def main():
    from PIL import Image, ImageDraw

    landmarks = fetch_landmarks() if not os.path.exists(LANDMARKS) else json.load(open(LANDMARKS, encoding="utf-8"))
    for m in landmarks:
        NAME[m["name"]] = NAME.get(m["name"], 0) + 1
        m["region"] = str(m.get("group", "")).startswith("PlaceName")
    fetch_map()
    img = Image.open(MAP).convert("RGB")
    W, H = img.size
    os.makedirs(PINS, exist_ok=True)

    items = json.load(open(os.path.join(HERE, "er_items.json"), encoding="utf-8"))
    # точные точки с MapGenie важнее ориентира: кадр centred на самом предмете
    mg_path = os.path.join(HERE, "media", "mg_pins.json")
    mg = json.load(open(mg_path, encoding="utf-8")) if os.path.exists(mg_path) else {}
    out = {}
    for it in items:
        m = match(it.get("where"), landmarks)
        pts = mg.get(slugify(it["name"]))
        if pts:
            # mg_pins хранит y вверх от низа листа, картинка — сверху вниз
            px, py = pts[0]["x"], H - pts[0]["y"]
            m = {"name": pts[0]["place"], "x": px, "y": H - py, "region": False}
        elif m:
            px, py = m["x"], H - m["y"]
        else:
            continue
        half_w, half_h = 760, 470          # 1.6:1 window around the pin
        # пин обязан стоять внутри кадра с запасом, иначе он «указывает за край карты»
        margin = 120
        cx = min(max(px, half_w), W - half_w)
        cy = min(max(py, half_h), H - half_h)
        if abs(px - cx) > half_w - margin or abs(py - cy) > half_h - margin:
            print("  край листа, пин у рамки:", it["name"], round(px), round(py))
        crop = img.crop((int(cx - half_w), int(cy - half_h), int(cx + half_w), int(cy + half_h)))
        crop = crop.resize((900, int(900 * (2 * half_h) / (2 * half_w))), Image.LANCZOS)
        d = ImageDraw.Draw(crop)
        mx = (px - (cx - half_w)) * 900 / (2 * half_w)
        my = (py - (cy - half_h)) * 900 / (2 * half_w)
        # маленькая точка: ориентир на карте важнее иконки предмета
        r_out, r_in = 9, 3
        d.ellipse([mx - r_out, my - r_out, mx + r_out, my + r_out], fill=(10, 10, 12, 120))
        d.ellipse([mx - r_out + 1, my - r_out + 1, mx + r_out - 1, my + r_out - 1],
                  outline=(240, 240, 243, 255), width=2)
        d.ellipse([mx - r_in, my - r_in, mx + r_in, my + r_in], fill=(240, 240, 243, 255))
        slug = slugify(it["name"])
        crop.save(os.path.join(PINS, slug + ".jpg"), quality=86)
        out[slug] = {"item": it["name"], "landmark": m["name"], "approximate": m.get("region", False),
                     "x": m["x"], "y": m["y"]}

    # кадр на каждое место: имя файла — <slug>__<номер>, номер совпадает с порядком точек
    def place_crop(slug, idx, px, py):
        half_w, half_h = 640, 400
        cx = min(max(px, half_w), W - half_w)
        cy = min(max(py, half_h), H - half_h)
        c = img.crop((int(cx - half_w), int(cy - half_h), int(cx + half_w), int(cy + half_h)))
        c = c.resize((900, int(900 * (2 * half_h) / (2 * half_w))), Image.LANCZOS)
        dr = ImageDraw.Draw(c)
        mx = (px - (cx - half_w)) * 900 / (2 * half_w)
        my = (py - (cy - half_h)) * 900 / (2 * half_w)
        dr.ellipse([mx - 11, my - 11, mx + 11, my + 11], fill=(10, 10, 12, 140))
        dr.ellipse([mx - 10, my - 10, mx + 10, my + 10], outline=(240, 240, 243, 255), width=2)
        dr.ellipse([mx - 3, my - 3, mx + 3, my + 3], fill=(240, 240, 243, 255))
        c.save(os.path.join(PINS, slug + '__' + str(idx) + '.jpg'), quality=84)

    for slug, pts in mg.items():
        for i, pt in enumerate(pts):
            place_crop(slug, i, pt['x'], H - pt['y'])
    # у предметов без точной точки тоже должен быть кадр места
    extra_path = os.path.join(HERE, 'media', 'extra_pins.json')
    if os.path.exists(extra_path):
        for slug, e in json.load(open(extra_path, encoding='utf-8')).items():
            if slug in mg:
                continue
            half_w, half_h = 760, 470
            px, py = e['x'], H - e['y']
            cx = min(max(px, half_w), W - half_w)
            cy = min(max(py, half_h), H - half_h)
            crop = img.crop((int(cx - half_w), int(cy - half_h), int(cx + half_w), int(cy + half_h)))
            crop = crop.resize((900, int(900 * (2 * half_h) / (2 * half_w))), Image.LANCZOS)
            dr = ImageDraw.Draw(crop)
            mx = (px - (cx - half_w)) * 900 / (2 * half_w)
            my = (py - (cy - half_h)) * 900 / (2 * half_w)
            dr.ellipse([mx - 9, my - 9, mx + 9, my + 9], fill=(10, 10, 12, 130))
            dr.ellipse([mx - 8, my - 8, mx + 8, my + 8], outline=(240, 240, 243, 255), width=2)
            crop.save(os.path.join(PINS, slug + '.jpg'), quality=85)

    # дополнительные пины: у расходных предметов мест много, карточка одна
    more = []
    for name, places in MULTI.items():
        for place in places:
            m = next((x for x in landmarks if x["name"] == place), None)
            if not m:
                print("  нет ориентира:", place)
                continue
            more.append({"item": name, "landmark": place, "x": m["x"], "y": m["y"]})
    json.dump(more, open(os.path.join(MEDIA, "pins_more.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("дополнительных пинов:", len(more))

    json.dump(out, open(os.path.join(MEDIA, "pins.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    rough = [v["item"] for v in out.values() if v["approximate"]]
    print("пинов:", len(out), "| из них приблизительных (только регион):", len(rough))
    if rough:
        print("  ", ", ".join(rough))


if __name__ == "__main__":
    main()
