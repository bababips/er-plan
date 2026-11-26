#!/usr/bin/env python3
# Fit MK-pin percent coords -> fextralife fraction coords using pins whose
# place name equals a fextralife marker tooltip; robust refit (drops
# wrong-region name collisions). Prints the coefficients for sync_progress.
import json, re, math, unicodedata

def norm(t):
    t = unicodedata.normalize('NFD', t)
    return ''.join(c for c in t if unicodedata.category(c) != 'Mn').lower()

s = open('D:/Tools/er-plan/map.html', encoding='utf-8', errors='replace').read()
i = s.find('var MK=['); j = s.find('];', i)
MK = json.loads(s[i+7:j+1])
d = open('D:/Caches/Temp/er-map-data.js', encoding='utf-8', errors='replace').read()
TIP = re.compile(r"tooltip: '((?:[^'\\]|\\.)*)'")
fl = []
for chunk in d.split("\n\t\t{")[1:]:
    ps = chunk.lstrip()
    if not (ps.startswith("uid: '") and "tooltip: '" in ps):
        continue
    tm = TIP.search(ps)
    xm = re.search(r'\n\t+x: ([\d.]+)', ps); ym = re.search(r'\n\t+y: ([\d.]+)', ps)
    if tm and xm:
        fl.append((tm.group(1).replace("\\'", "'"), float(xm.group(1)), float(ym.group(1))))

pairs = []
for m in MK:
    if m.get('w'):
        continue
    pl = m.get('pl', '')
    if not pl:
        continue
    np = norm(pl)
    for tip, x, y in fl:
        if norm(tip) == np:
            pairs.append((pl, m['x'], m['y'], x, y))
            break
print('pin/tooltip-identical pairs:', len(pairs))

def lsolve(rows, rhs):
    A = [[sum(r[i] * r[j] for r in rows) for j in range(3)] for i in range(3)]
    B = [sum(r[i] * b for r, b in zip(rows, rhs)) for i in range(3)]
    M = [row[:] + [B[i]] for i, row in enumerate(A)]
    for c in range(3):
        piv = max(range(c, 3), key=lambda r: abs(M[r][c])); M[c], M[piv] = M[piv], M[c]
        for r in range(3):
            if r != c and M[c][c]:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][3] / M[i][i] for i in range(3)]

def fit(ps):
    rows = [(p[2], p[1], 1.0) for p in ps]  # (pin_y, pin_x, 1)
    cx = lsolve(rows, [p[3] for p in ps])
    cy = lsolve(rows, [p[4] for p in ps])
    errs = []
    for p in ps:
        fx = cx[0] * p[2] + cx[1] * p[1] + cx[2]
        fy = cy[0] * p[2] + cy[1] * p[1] + cy[2]
        errs.append((math.hypot(fx - p[3], fy - p[4]), p))
    return cx, cy, errs

work = list(pairs)
for _ in range(6):
    cx, cy, errs = fit(work)
    errs.sort(key=lambda t: t[0])
    keep = [e[1] for e in errs[:max(10, int(len(errs) * 0.75))]]
    if len(keep) == len(work):
        break
    work = keep
cx, cy, errs = fit(work)
errs.sort()
print('robust pairs:', len(work), 'of', len(pairs))
print('coeff fl_x = %.6f*pin_y + %.6f*pin_x + %.6f' % tuple(cx))
print('coeff fl_y = %.6f*pin_y + %.6f*pin_x + %.6f' % tuple(cy))
print('err median %.5f  p90 %.5f  max %.5f (%s)' % (errs[len(errs)//2][0], errs[int(len(errs)*0.9)][0], errs[-1][0], errs[-1][1]))
