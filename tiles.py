"""Split the two map sheets into 512 px tiles so the browser never has to
upload a whole 80-megapixel texture to show one screen.
"""
import json, math, os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TILE = 512
WORLDS = [
    ("world", ["media/maps/world-2411.webp", "media/maps/world-4823.webp", "media/maps/worldmap.webp"]),
    ("dlc", ["media/maps/dlc-1219.webp", "media/maps/dlc-2439.webp", "media/maps/realm-of-shadow.webp"]),
]

def main():
    manifest = {}
    for name, files in WORLDS:
        levels = []
        for path in files:
            full = os.path.join(HERE, path)
            im = Image.open(full).convert("RGB")
            w, h = im.size
            cols, rows = math.ceil(w / TILE), math.ceil(h / TILE)
            outdir = os.path.join(HERE, "media", "tiles", name, str(w))
            os.makedirs(outdir, exist_ok=True)
            for c in range(cols):
                for r in range(rows):
                    box = (c * TILE, r * TILE, min(w, (c + 1) * TILE), min(h, (r + 1) * TILE))
                    im.crop(box).save(os.path.join(outdir, f"{c}_{r}.webp"), "WEBP", quality=85, method=6)
            levels.append({"w": w, "h": h, "cols": cols, "rows": rows,
                           "dir": f"media/tiles/{name}/{w}"})
            print(f"{name} {w}x{h}: {cols}x{rows} = {cols * rows} плиток")
        manifest[name] = levels
    with open(os.path.join(HERE, "media", "tiles", "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(HERE, "media", "tiles")) for f in fs)
    print("всего", round(total / 1048576, 1), "МБ")

if __name__ == "__main__":
    main()