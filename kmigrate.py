"""Builds media/k_migrate.json — old progress keys to new ones, index by index.

The place labels were recomputed in a fixed coordinate space, so the keys changed even
though the pins themselves did not move. Vlad's marks live under the old keys, so each
item's places are paired by their order: same index, same physical pin.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NEW = os.path.join(HERE, "media", "mg_pins.json")
OLD = os.path.join(HERE, "media", "mg_pins_old.json")
OUT = os.path.join(HERE, "media", "k_migrate.json")


def keys_for(item_id, places):
    used, out = {}, []
    for p in places:
        key = item_id + "@" + p["place"]
        if key in used:
            used[key] += 1
            key = key + " " + str(used[key])
        else:
            used[key] = 1
        out.append(key)
    return out


def main():
    new = json.load(open(NEW, encoding="utf-8"))
    old = json.load(open(OLD, encoding="utf-8"))
    items = json.load(open(os.path.join(HERE, "er_items.json"), encoding="utf-8"))
    ids = {}
    for it in items:
        from re import sub
        slug = sub(r"[^a-z0-9]+", "-", it["name"].lower()).strip("-")
        ids[slug] = it["id"]

    mig, moved = {}, 0
    for slug, pts in new.items():
        if slug not in ids:
            continue
        iid = ids[slug]
        new_keys = keys_for(iid, pts)
        old_keys = keys_for(iid, old.get(slug) or [])
        for a, b in zip(old_keys, new_keys):
            if a != b:
                mig[a] = b
                moved += 1
    # карта накопительная: однажды выпущенная пара не должна исчезнуть, когда
    # «старый» набор обновят. Иначе отметка, сделанная в сентябре, теряется молча.
    if os.path.exists(OUT):
        prev = json.load(open(OUT, encoding="utf-8"))
        for k, v in prev.items():
            mig.setdefault(k, v)
    json.dump(mig, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("переезжает ключей:", moved, "| пар в карте всего:", len(mig))


if __name__ == "__main__":
    main()
