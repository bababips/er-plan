#!/usr/bin/env python
"""DLC layer: exact pins on the Realm of Shadow sheet.

Coordinates are computed, not fitted. MapGenie renders every map with Mapbox GL, so a location's
(longitude, latitude) is a plain Web-Mercator position on the tile grid — verified against the tiles
of the DLC map at z=13. Translating that pixel space into the wiki sheet needs two constants, both
measured once by matching the stitched MapGenie tiles to the sheet (SIFT + affine, scale 0.2499).

What the numbers mean:
    world  = web-mercator pixel of the location at z=13
    panel  = world - (origin of the art inside the stitched tiles)
    sheet  = (panel - offset) / scale        # wiki sheet media/maps/realm-of-shadow.webp

Run:  python dlc.py
Writes media/dlc_pins.json and crops in media/pins/dlc__<slug>__<i>.jpg
"""
import json
import math
import os
import re

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, "media", "maps", "realm-of-shadow.webp")
SOURCE = "D:/Caches/Temp/mg638.json"
OUT = os.path.join(HERE, "media", "dlc_pins.json")
PINS = os.path.join(HERE, "media", "pins")

# origin of the art inside the stitched z=13 tiles (tile 4074,4076 + bbox of the non-empty area)
P0X, P0Y = 4074 * 256 + 698, 4076 * 256 + 80
SCALE = 0.2499           # sheet px -> panel px (scale ×4, as measured by SIFT)
OX, OY = 236.5, 229.9    # panel px at sheet (0,0)

# (название в MapGenie, подпись места в карточке)
TITLES = {
    "Two-Headed Turtle Talisman": [("Two-Headed Turtle Talisman", "Rivermouth Cave")],
    "Braided Cord Robe": [("Shadow Keep", "Shadow Keep")],
    "Dryleaf Robe": [("Recluses' River Downstream", "Recluses' River"), ("Dryleaf Set", "Recluses' River")],
    "Rellana's Armor": [],                      # продаётся у Энии, вне карты
    "Milady": [("Milady", "Castle Ensis")],
    "Gravitational Missile": [("Gravitational Missile", "Finger Ruins of Dheo")],
    # память обменивается у Энии, но сам босс другой: метка ведёт к боссу, не к столу
    "Blades of Stone": [("Commander Gaius", "Scaduview")],
    "Rellana's Twin Moons": [("Rellana, Twin Moon Knight", "Castle Ensis")],
    "Thiollier's Garb": [("Thiollier's Set", "Enir-Ilim")],
}


def slug(n):
    s = n.lower().replace("é", "e").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def world(lng, lat, z=13):
    t = 256 * 2 ** z
    x = (lng + 180) / 360 * t
    r = math.radians(lat)
    y = (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * t
    return x, y


def to_sheet(lng, lat):
    x, y = world(lng, lat)
    return ((x - P0X - OX) / SCALE, (y - P0Y - OY) / SCALE)


def clean(t):
    t = (t or "").replace("**", "")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.split(r"\s*(Type|Granted Affinity|Utility|Armor):\s*", t)[0]
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", lambda m: m.group(1), t)
    t = re.sub(r"^(Location|Loot|Acquired|Found)\s*:?\s*", "", t, flags=re.I)
    return t[:220].rstrip(" ,;")


def main():
    data = json.load(open(SOURCE, encoding="utf-8"))
    loc = data["locations"]
    by_title = {L["title"]: L for L in loc}
    img = Image.open(SHEET).convert("RGB")
    W, H = img.size
    out = {}
    for item, titles in TITLES.items():
        pts = []
        for t, label in titles:
            L = by_title.get(t)
            if not L:
                continue
            x, y = to_sheet(float(L["longitude"]), float(L["latitude"]))
            md = [m.get("url") for m in (L.get("media") or []) if isinstance(m, dict) and m.get("url")]
            pts.append({"x": round(x, 1), "y": round(y, 1), "place": label,
                        "d": clean(L.get("description")), "m": md[0] if md else ""})
        out[slug(item)] = pts

    # кадры с кольцом вокруг точки
    os.makedirs(PINS, exist_ok=True)
    made = 0
    for sl, pts in out.items():
        for i, p in enumerate(pts):
            half = 420
            cx, cy = p["x"], H - p["y"]
            box = (int(cx - half), int(cy - half * 0.62), int(cx + half), int(cy + half * 0.62))
            box = (max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3]))
            c = img.crop(box).resize((900, int(900 * (box[3] - box[1]) / (box[2] - box[0]))), Image.LANCZOS)
            d = ImageDraw.Draw(c)
            mx = (cx - box[0]) * 900 / (box[2] - box[0])
            my = (cy - box[1]) * 900 / (box[2] - box[0])
            r = 11
            d.ellipse((mx - r, my - r, mx + r, my + r), outline=(255, 255, 255), width=3)
            d.ellipse((mx - 3, my - 3, mx + 3, my + 3), fill=(255, 255, 255))
            c.save(os.path.join(PINS, "dlc__%s__%d.jpg" % (sl, i)), quality=86)
            made += 1

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("DLC-предметов:", len(out), "| точек:", sum(len(v) for v in out.values()), "| кадров:", made)
    for sl, pts in out.items():
        for p in pts:
            print("  %-28s %-28s (%.0f, %.0f)" % (sl, p["place"], p["x"], p["y"]))


if __name__ == "__main__":
    main()
