#!/usr/bin/env python
"""Two machines, one room: a mark and a removal must travel both ways.

    python -m http.server 8731        # in the project root, first
    python sync/test_sync.py          # SERVER=... to point at the public page

Two isolated browser contexts stand in for the two machines; the mark is made
through the real interface (a marker on the map, then the card's button), not by
writing to storage, so the click path is under test as well.
"""
import json, os, random, string, sys
from playwright.sync_api import sync_playwright

SERVER = os.environ.get("SERVER", "http://127.0.0.1:8731").rstrip("/")
ROOM = os.environ.get("ROOM") or "test-" + "".join(random.choice(string.ascii_lowercase) for _ in range(6))
KEY = "erplan.v2.done"
URL = SERVER + "/map.html?room=" + ROOM
POLL_WAIT = 11000


def marks(page):
    return sorted(json.loads(page.evaluate("localStorage.getItem('%s')||'[]'" % KEY)))


def toggle(page):
    """Open the first marker's card and press its button — the way a person does it."""
    page.evaluate("document.querySelector('#mkl .mk').click()")
    page.wait_for_timeout(500)
    page.evaluate("document.querySelector('#ov .got').click()")
    page.wait_for_timeout(900)


def main():
    print("комната:", ROOM, "| страница:", URL)
    bad = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        one = browser.new_context(viewport={"width": 1200, "height": 900}).new_page()
        two = browser.new_context(viewport={"width": 1200, "height": 900}).new_page()
        errors = []
        for name, page in (("A", one), ("B", two)):
            page.on("pageerror", lambda e, name=name: errors.append(name + ": " + str(e)[:120]))
        one.goto(URL)
        one.wait_for_timeout(3000)
        toggle(one)
        first = marks(one)
        print("A отметила:", first)

        two.goto(URL)
        two.wait_for_timeout(3000)
        seen = marks(two)
        print("B увидела при загрузке:", seen)
        if not first or first != seen:
            bad.append("отметка не доехала до B")

        toggle(one)
        print("A сняла:", marks(one))
        two.wait_for_timeout(POLL_WAIT)
        if marks(two):
            bad.append("снятие не доехало до B: " + str(marks(two)))
        else:
            print("B потеряла отметку без перезагрузки: ок")

        toggle(two)
        one.wait_for_timeout(POLL_WAIT)
        if marks(one) != marks(two):
            bad.append("обратное направление разошлось: A=%s B=%s" % (marks(one), marks(two)))
        else:
            print("обратное направление: ок", marks(one))

        if errors:
            bad.append("ошибки в консоли: %s" % errors[:3])
        browser.close()

    if bad:
        for line in bad:
            print("СЛОМАНО:", line)
        return 1
    print("обе машины видят одно и то же")
    return 0


if __name__ == "__main__":
    sys.exit(main())
