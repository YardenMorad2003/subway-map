#!/usr/bin/env python3
"""Measures the approaches of the great bridges for site/js/bridge-ends.js: python3 tools/bridges/ends.py site/data

For each approach listed in ENDS it follows the raised deck that leads off the bridge and prints, in the bridge's own coordinates (s along it, o across), the deck's two edges and its height every 10 m,
and where a street of the city's plan (streets.json) passes below it. Writes the table that site/js/bridge-ends.js reads: python3 tools/bridges/ends.py site/data > site/js/bridge-ends-data.js. What stands there (stone arches, steel) is set by hand in bridge-ends.js."""
import base64, json, math, sys, zlib

ENDS = [('Brooklyn', -945, -545), ('Brooklyn', 545, 835), ('Manhattan', -1045, -460), ('Manhattan', 460, 900), ('Williamsburg', -900, -430), ('Williamsburg', 430, 900), ('Queensboro', -900, -570), ('Queensboro', 570, 1100)]


def decks(raw):
    b = zlib.decompress(base64.b64decode(raw), -15); at = 0
    def u():
        nonlocal at; v = 0; k = 1
        while True:
            c = b[at]; at += 1; v += (c & 127) * k; k *= 128
            if c < 128: return v
    def n():
        v = u(); return -(v + 1) // 2 if v & 1 else v // 2
    out = []
    for _ in range(n()):
        kind = n(); rings = []
        for _ in range(n()):
            x = y = h = 0; r = []
            for _ in range(n()): x += n(); y += n(); h += n(); n(); r.append((x / 10, y / 10, h / 10))
            rings.append(r)
        out.append((kind, rings))
    return out


def main(data):
    file = json.load(open(data + '/bridges.json')); streets = json.load(open(data + '/streets.json')); cache = {}; found = []
    for name, s0, s1 in ENDS:
        B = next(b for b in file['great'] if b['name'] == name); l = math.hypot(*B['way']); ux, uy = B['way'][0] / l, B['way'][1] / l
        so = lambda x, y: ((x - B['at'][0]) * ux + (y - B['at'][1]) * uy, -(x - B['at'][0]) * uy + (y - B['at'][1]) * ux)
        rings = []
        for key, raw in file['tiles'].items():
            ti, tj = map(int, key.split('_')); c = so(ti * 1000 + 500, tj * 1000 + 500)
            if c[0] < s0 - 800 or c[0] > s1 + 800 or abs(c[1]) > 900: continue
            if key not in cache: cache[key] = decks(raw)
            for kind, rs in cache[key]:
                if not kind: rings.append([so(p[0] + ti * 1000, p[1] + tj * 1000) + (p[2],) for p in rs[0]])
        rows = []; mid = 0; inward = s0 < 0; at = list(range(int(s1 if inward else s0), int(s0 if inward else s1), -10 if inward else 10))
        for s in at:   # from the bridge outward, following the deck that holds the middle
            best = None
            for r in rings:
                c = sorted((a[1] + (b[1] - a[1]) * (s - a[0]) / (b[0] - a[0]), a[2] + (b[2] - a[2]) * (s - a[0]) / (b[0] - a[0])) for a, b in zip(r, r[1:] + r[:1]) if (a[0] - s) * (b[0] - s) < 0)
                for i in range(0, len(c) - 1, 2):
                    if c[i][0] - 3 <= mid <= c[i + 1][0] + 3 and c[i + 1][0] - c[i][0] > 8 and (best is None or c[i + 1][0] - c[i][0] > best[1] - best[0]): best = (c[i][0], c[i + 1][0], (c[i][1] + c[i + 1][1]) / 2)
            if not best: continue
            lo, hi, h = best; lo = max(lo, mid - 24); hi = min(hi, mid + 24); mid = (lo + hi) / 2; rows.append([s, round(lo, 1), round(hi, 1), round(h, 1)])
        rows.sort(); under = []
        for key, list_ in streets.items():
            ti, tj = map(int, key.split('_')); c = so(ti * 2000 + 1000, tj * 2000 + 1000)   # squares of 2 km, tenths of a metre
            if c[0] < s0 - 2500 or c[0] > s1 + 900 or abs(c[1]) > 2500: continue
            for kind, title, x, y, *rest in list_:
                pts = [so(x / 10, y / 10)]
                for i in range(0, len(rest), 2): x += rest[i]; y += rest[i + 1]; pts.append(so(x / 10, y / 10))
                for a, b in zip(pts, pts[1:]):
                    if a[1] == b[1] or max(a[0], b[0]) < rows[0][0] - 30 or min(a[0], b[0]) > rows[-1][0] + 30: continue
                    for row in rows:
                        m = (row[1] + row[2]) / 2
                        if (a[1] - m) * (b[1] - m) > 0: continue
                        t = (m - a[1]) / (b[1] - a[1]); s = a[0] + (b[0] - a[0]) * t; slant = abs(math.atan2(b[1] - a[1], b[0] - a[0]))
                        if abs(s - row[0]) <= 5 and min(slant, math.pi - slant) > .6 and row[3] > 5.5: under.append((round(s, 1), kind, title, round(row[3], 1)))
        under.sort(); found.append({'name': name, 'side': -1 if s0 < 0 else 1, 'at': B['at'], 'way': [round(ux, 6), round(uy, 6)], 'rows': rows, 'under': under})
    print('// Written by tools/bridges/ends.py from the raised decks and the street plan: for each approach of a great bridge, in that bridge\'s own coordinates (s along it, o across), the two edges and the height')
    print('// of the deck that leads off it every 10 m (rows: s, o of one edge, o of the other, height), and the streets that pass below (under: s, class, name, height of the deck there).')
    print('export const MEASURED = [\n' + ',\n'.join('  ' + json.dumps(f, ensure_ascii=False, separators=(',', ':')) for f in found) + ',\n];')


main(sys.argv[1])
