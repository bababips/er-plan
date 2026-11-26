#!/usr/bin/env python3
# sync_progress.py — map Vlad's local found-marks (elden-ring-progress.json,
# exported from map.html) onto Fextralife marker uids, for the /build page.
#
# Input : path to elden-ring-progress.json (array of "itemid@place" keys)
# Output: printed uids + a report; --write updates D:/Tools/elden-map/worker.js
#         BUILD_TICKS and reminds to deploy.
import json, re, sys, math, unicodedata

MAP_HTML = 'D:/Tools/er-plan/map.html'
DATA_JS  = 'D:/Caches/Temp/er-map-data.js'   # cached proxied widget data
WORKER   = 'D:/Tools/elden-map/worker.js'
TOL      = 0.010   # max distance (map fraction) between pin and marker

# er-plan pin (x,y percent of world image, top-down) -> fextralife fraction
# coords. Robust affine fitted on 15 inlier place-pin pairs (affine2.py,
# 22.11.2026): median err 0.00085, max 0.00118.
def to_fl(x, y):
    return (0.009112 * x + 0.045745, 0.008659 * y + 0.066164)

def norm(t):
    t = unicodedata.normalize('NFD', t)
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return t.lower().replace('\\', '').strip()

AL = {'Black Knife Armor': ['Black Knife Set'], 'Fingerprint Armor': ['Fingerprint Set'],
      "Preceptor's Big Hat": ["Preceptor's Set"], "Ruler's Robe": ["Ruler's Set"],
      'Gravekeeper Cloak': ['Rotten Gravekeeper Cloak'], 'Great Épée': ['Great Epee'],
      'Golden Vow (Ash of War)': ['Ash of War: Golden Vow']}

# --- local pins from map.html ---
s = open(MAP_HTML, encoding='utf-8', errors='replace').read()
i = s.find('var MK=['); j = s.find('];', i)
MK = json.loads(s[i+7:j+1])
byk = {m['k']: m for m in MK}

# --- fextralife markers from cached data ---
d = open(DATA_JS, encoding='utf-8', errors='replace').read()
cands = []
for chunk in d.split("\n\t\t{")[1:]:
    ps = chunk.lstrip()
    if not ps.startswith("uid: '") or "tooltip: '" not in ps:
        continue
    uid = re.match(r"uid:\s*'([^']+)'", ps).group(1)
    tm = re.search(r"tooltip: '((?:[^'\\]|\\.)*)'", ps)
    if not tm:
        continue
    tip = tm.group(1).replace("\\'", "'")
    xm = re.search(r'\n\t+x: ([\d.]+)', ps); ym = re.search(r'\n\t+y: ([\d.]+)', ps)
    cands.append({'uid': uid, 'tip': tip, 'x': float(xm.group(1)), 'y': float(ym.group(1))})
print('fextralife markers with tooltip+coords:', len(cands))

# --- match ---
found = json.load(open(sys.argv[1], encoding='utf-8'))
ticks, report = {}, []
for k in found:
    m = byk.get(k)
    if not m:
        report.append('NO PIN   ' + k); continue
    if m.get('w'):
        report.append('DLC SKIP ' + k + '  (' + m['n'] + ' · ' + m.get('pl', '') + ')'); continue
    nn = norm(m['n'])
    variants = [nn] + [norm(a) for a in AL.get(m['n'], [])]
    near = []
    for c in cands:
        ct = norm(c['tip'])
        if any(v in ct for v in variants) or any(v and ct in v for v in variants):
            fx, fy = to_fl(m['x'], m['y'])
            dist = math.hypot(c['x'] - fx, c['y'] - fy)
            near.append((dist, c))
    if not near:
        report.append('NO MARK  ' + k + '  (' + m['n'] + ' · ' + m.get('pl', '') + ')'); continue
    near.sort(key=lambda t: t[0])
    dist, c = near[0]
    if dist > TOL:
        report.append('FAR %.4f %s  -> %s  (%s · %s)' % (dist, k, c['tip'], m['n'], m.get('pl', '')))
        continue
    if c['uid'] in ticks:
        report.append('DUP      %s also matched by %s (kept first)' % (c['uid'], k)); continue
    ticks[c['uid']] = (m['n'], m.get('pl', ''), round(dist, 4))

print('\nmatched:', len(ticks), 'of', len(found))
for uid, (n, pl, dist) in sorted(ticks.items(), key=lambda x: x[1][2]):
    print('  %s  %.4f  %s · %s' % (uid, dist, n, pl))
print('\nreport:')
for r in report: print(' ', r)

if '--write' in sys.argv:
    w = open(WORKER, encoding='utf-8').read()
    block = 'const BUILD_TICKS = ' + json.dumps(sorted(ticks)) + ';'
    if 'const BUILD_TICKS' in w:
        w = re.sub(r'const BUILD_TICKS = \[[^\]]*\];', block, w)
    else:
        w = w.replace('const BUILD_ALIASES = ', block + '\nconst BUILD_ALIASES = ', 1)
    open(WORKER, 'w', encoding='utf-8').write(w)
    print('\nworker.js BUILD_TICKS updated:', len(ticks), 'uids — now: wrangler deploy')
