#!/usr/bin/env python3
"""Step streets: where a street of the city goes up a hill as a stair. Writes site/data/steps.json for site/js/step-streets.js, and steps-trees.json beside this file, the trees that would stand on them.

usage: python3 tools/streets/steps.py WORK site/data      (needs numpy, OpenCV, and the first time pyarrow and shapely; WORK keeps the answers; a minute or two; after the buildings)
       python3 tools/places/clear_trees.py site/data tools/streets/steps-trees.json      (after every new set of trees)

Sources: the city's street centrelines (NYC Open Data inkn-q76z, public), kind 7, step streets; and for parks and New Jersey the paths of Overture Maps marked as steps (from OpenStreetMap, ODbL), those out in the open that do not lie on one of the first. The list also holds bridges for people and park paths: a line counts when the ground (site/data/hills.bin) rises 1.6 m or more along it, and by 9 % or more.
Measured (by the city or by OpenStreetMap's mappers): the line, and the free space between the houses beside it (from the map's buildings). Made up from these: how wide the stair is, that a wide one has two flights with a planted strip between them, and where it begins beside a cross street.
Each stair: [name, width, flights, x, y, dx, dy, ...] in tenths of a metre, from its foot to its top."""
import json
import os
import re
import sys
import urllib.request
import zlib
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'roofs'), os.path.join(HERE, '..')]
from common import CELL, Roofs  # noqa: E402

WORK, SITE = sys.argv[1], sys.argv[2].rstrip('/'); X0, Y0 = 84478, 111049; roofs, squares = None, {}
DONE = [((-1799, 4864), 70)]   # stairs the map has already: Bethesda Terrace (places.js)
NOT = re.compile(r'OPAS|BRIDGE|BIKE|LINK|TUNNEL|UPAS|UNDERPASS|OVERPASS')


def ground():
    raw = open(f'{SITE}/hills.bin', 'rb').read(); cut = raw.index(b'\n'); x, y, step, w, h, per = json.loads(raw[:cut])[0]; d = np.frombuffer(zlib.decompress(raw[cut + 1:], -15), np.uint8); n = w * h
    a = (d[:n].astype(np.uint16) | (d[n:2 * n].astype(np.uint16) << 8)).astype(np.int16).reshape(h, w).astype(np.int64); a[:, 0] = np.cumsum(a[:, 0]); g = ((np.cumsum(a, 1) + 32768) % 65536 - 32768) / per
    def at(p):
        u, v = min(max((p[0] - x) / step, 0), w - 1.01), min(max((p[1] - y) / step, 0), h - 1.01); i, j = int(u), int(v); s, t = u - i, v - j; return (g[j, i] * (1 - s) + g[j, i + 1] * s) * (1 - t) + (g[j + 1, i] * (1 - s) + g[j + 1, i + 1] * s) * t
    return at


def overture():   # [name, line] of every stair in the open air
    f = f'{WORK}/overture-steps.json'
    if not os.path.exists(f):
        import io; import urllib.parse; import pyarrow.parquet as pq; import shapely; from concurrent.futures import ThreadPoolExecutor
        sys.path.append(os.path.join(HERE, '..', 'metro')); from fetch_buildings import HOST, RELEASE, Remote, read; west, south, east, north = -74.27, 40.49, -73.69, 40.95
        listing = urllib.request.urlopen(HOST + '?list-type=2&prefix=' + urllib.parse.quote(f'release/{RELEASE}/theme=transportation/type=segment/')).read().decode()
        def groups(file):
            key, size = file[0], int(file[1]); meta = pq.read_metadata(io.BufferedReader(Remote(key, size), 1 << 16)); at = {meta.row_group(0).column(i).path_in_schema: i for i in range(meta.num_columns)}; edge = lambda g, c: meta.row_group(g).column(at['bbox.' + c]).statistics
            return [(key, size, g) for g in range(meta.num_row_groups) if edge(g, 'xmin').min < east and edge(g, 'xmax').max > west and edge(g, 'ymin').min < north and edge(g, 'ymax').max > south]
        def rows(group):
            t = read(group, ['class', 'geometry', 'names', 'road_flags', 'level_rules', 'bbox']); t = t.take([i for i, c in enumerate(t.column('class').to_pylist()) if c == 'steps']); b = lambda r: r['bbox']
            return [[(r['names'] or {}).get('primary') or '', [[round(x, 7), round(y, 7)] for x, y in shapely.from_wkb(r['geometry']).coords]] for r in t.to_pylist() if b(r)['xmin'] < east and b(r)['xmax'] > west and b(r)['ymin'] < north and b(r)['ymax'] > south and not r['road_flags'] and not any(q['value'] for q in r['level_rules'] or [])]
        with ThreadPoolExecutor(6) as pool: json.dump([r for l in pool.map(rows, [g for l in pool.map(groups, re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>', listing)) for g in l]) for r in l], open(f, 'w'))
    return json.load(open(f))


def start(): global roofs; roofs = Roofs(SITE)


def square(k): return k, roofs.square(*k) if roofs.raw(*k) else None


def house(p):
    k = (int(p[0] // CELL), int(p[1] // CELL))
    if squares.get(k) is None: return False
    own, fit = squares[k]; x, y = p[0] - k[0] * CELL, p[1] - k[1] * CELL; r = own[min(int(y * 2), CELL * 2 - 1), min(int(x * 2), CELL * 2 - 1)]; return bool(r) and fit[r, 0] + fit[r, 1] * x + fit[r, 2] * y > 2.2


def along(p, step):   # points every `step` metres, and the way to the left there
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(s[-1] / step) + 1)); q = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1); d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None]; return q, np.stack([-d[:, 1], d[:, 0]], 1), t


def main():
    f = f'{WORK}/steps.json'
    if not os.path.exists(f):
        with urllib.request.urlopen('https://data.cityofnewyork.us/resource/inkn-q76z.json?$select=physicalid,full_street_name,boroughcode,rw_type,the_geom&$where=rw_type=%277%27&$limit=5000') as r: open(f, 'wb').write(r.read())
    at = ground(); lines = [(r['full_street_name'], np.array([((x + 73.95) * X0, (y - 40.73) * Y0) for x, y in l])) for r in json.load(open(f)) if not NOT.search(r['full_street_name']) for l in r['the_geom']['coordinates']]
    roads = [np.cumsum(np.array(r[2:], float).reshape(-1, 2), 0) / 10 for l in json.load(open(f'{SITE}/streets.json')).values() for r in l if r[0]]; A = np.concatenate([p[:-1] for p in roads]); B = np.concatenate([p[1:] for p in roads]); D = B - A
    def road(p): t = np.clip(((p - A) * D).sum(1) / np.maximum((D * D).sum(1), 1e-9), 0, 1); return np.hypot(*(A + D * t[:, None] - p).T).min()
    joined = True   # pieces of one name that meet become one line
    while joined:
        joined = False
        for i, (n, p) in enumerate(lines):
            for j, (m, q) in enumerate(lines):
                if j <= i or m != n: continue
                for a, b in ((p, q), (p[::-1], q), (p, q[::-1]), (p[::-1], q[::-1])):
                    u, v = a[-1] - a[-2], b[1] - b[0]
                    if np.hypot(*(a[-1] - b[0])) < .5 and u @ v > .7 * np.hypot(*u) * np.hypot(*v) and road(b[0]) > 5: lines[i] = (n, np.r_[a, b[1:]]); lines.pop(j); joined = True; break
                if joined: break
            if joined: break
    good = []
    for n, p in lines:
        if at(p[0]) > at(p[-1]): p = p[::-1]
        while len(p) > 2:   # a short hook at an end, where the list leads round to a sidewalk, is not part of the stair
            d = np.diff(p, axis=0); l = np.hypot(*d.T); a, b = l[0] < 12 and d[0] @ d[1] < .7 * l[0] * l[1], l[-1] < 12 and d[-1] @ d[-2] < .7 * l[-1] * l[-2]
            if not (a or b): break
            p = p[1:] if a else p[:-1]
        z = [at(v) for v in along(p, 2.)[0]]
        if max(z) - min(z) > 1.5: good.append((n, p, True))
    known = np.concatenate([along(p, 1.)[0] for n, p, _ in good]); g = (known // 25).astype(int); near = {}
    for k, v in zip(map(tuple, g), known): near.setdefault(k, []).append(v)
    def ours(v): i, j = int(v[0] // 25), int(v[1] // 25); l = [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in near.get((i + a, j + b), [])]; return bool(l) and np.hypot(*(np.array(l) - v).T).min() < 12
    for n, line in overture():   # these begin and end where the stair does
        p = np.array([((x + 73.95) * X0, (y - 40.73) * Y0) for x, y in line]); q, _, t = along(p, 1.); z = [at(v) for v in q]
        if z[0] > z[-1]: p = p[::-1]
        if t[-1] > 3 and max(z) - min(z) >= 1.6 and .09 <= abs(z[-1] - z[0]) / t[-1] <= .52 and max(z) - min(z) < abs(z[-1] - z[0]) + .8 and np.mean([ours(v) for v in q]) < .3 and not any(np.hypot(*(q.mean(0) - m)) < r for m, r in DONE): good.append((n, p, False))
    with Pool(4, start) as pool: squares.update(pool.imap_unordered(square, sorted({(int(v[0] + a) // CELL, int(v[1] + b) // CELL) for _, p, _ in good for v in along(p, 20.)[0] for a in (-15, 15) for b in (-15, 15)}, key=lambda k: (k[0] // 3, k[1] // 3)), 3))
    out, trees, own, rises = [], [], [], 0
    for n, p, street in good:
        q, left, t = along(p, 1.); L = np.full((len(q), 2), 14.)
        for i, (c, l) in enumerate(zip(q, left)):
            for k in (0, 1): L[i, k] = next((e for e in np.arange(.5, 14, .5) if house(c + l * e * (1 - 2 * k))), 14.)
        if not street and np.mean([house(v) for v in q]) > .1: continue   # a stair in or on a building
        ends = [0, len(q) - 1]   # a line that ends in the middle of a cross street: the stair begins at the houses' line there, 6 to 11 m from it
        for k, way in ((0, 1), (1, -1)):
            e = ends[k]
            if street and road(q[e]) < 4: ends[k] = e + way * next((i for i in range(6, 11) if 0 <= e + way * i < len(q) and L[e + way * i].min() < 13), 9)
        a, b = ends
        if b - a < 4: continue
        z = [at(v) for v in q[a:b + 1]]; rise, long = max(z) - min(z), t[b] - t[a]
        if rise < 1.6 or rise / long < .09: continue
        free = [float(np.percentile(L[a:b + 1, k], 15)) for k in (0, 1)]; room = sum(free); shift = max(-4, min(4, (free[0] - free[1]) / 2)) if min(free) < 13 else 0; two = street and 11 < room < 27 and np.hypot(*(q[b] - q[a])) > .97 * long; wide = min(room - .6, 11.) if two else min(max(room - 1.2, 1.8), 2.8 if not street else 5.4 if room < 27 else 3.4)
        c = q[a:b + 1] + left[a:b + 1] * shift; keep = [0]   # as few corners as the line needs
        def thin(i, j):
            u = c[j] - c[i]; e = np.abs((c[i:j + 1] - c[i]) @ np.array([-u[1], u[0]])) / max(np.hypot(*u), 1e-6); k = int(e.argmax())
            if e[k] > .3: thin(i, i + k); keep.append(i + k); thin(i + k, j)
        thin(0, len(c) - 1); keep.append(len(c) - 1); c = np.round(c[keep] * 10).astype(int); rises += rise
        own.append(street); out.append([n.title().replace('  ', ' ') if street else n, round(wide * 10), 2 if two else 1, *c[0].tolist(), *np.diff(c, axis=0).ravel().tolist()])
        for u, v in zip(c[:-1] / 10, c[1:] / 10): d = v - u; trees.append([*np.round((u + v) / 2, 1).tolist(), round(float(np.hypot(*d)) / 2 + .8, 1), round(wide / 2 + .6, 1), round(float(np.degrees(np.arctan2(d[1], d[0]))), 1)])
    json.dump(out, open(f'{SITE}/steps.json', 'w'), separators=(',', ':')); json.dump({'trees': trees}, open(f'{HERE}/steps-trees.json', 'w'), separators=(',', ':'))
    print(len(out), 'stairs,', sum(o for o in own), 'of them streets,', round(rises), 'metres up in all,', sum(o[2] == 2 for o in out), 'with two flights,', os.path.getsize(f'{SITE}/steps.json'), 'bytes'); return out


if __name__ == '__main__': main()
