"""Packs lawns, courts, fences, piers and what stands in parks for the close-up view.

usage: python3 tools/lawns/pack.py WORK site/data      (needs numpy and shapely; run gather.py first, whose header says what is measured and what is made up)

site/data/l/{i // 3}_{j // 3}.json = {"i_j": the base64 of deflated bytes} for squares of 2000 m, listed under `l` in site/data/index.json. The bytes are whole numbers, one byte for every 7 bits,
the sign last, places in steps of 25 cm from the square's corner, each as steps from the one before (the count runs on from shape to shape). Graves, woods, rough ground and
parkland need no sharp edge and go in steps of 2 m, after the last place has been rounded to one:
1. how many surfaces; for each its kind, its number of rings, and for each ring its number of corners and the corners;
2. how many lines; for each what it is (0 to 9 a fence, 10 to 19 a sea wall, from 20 a path: 20 + kind of ground), its width in 10 cm, its number of corners and the corners;
3. how many things, then the kind of each as a step from the last one, a number of its own and its angle (128 = a full turn) likewise, and then the places;
4. how many marks (painted lines); for each its kind, place, angle (4096 = a full turn), length and width in 10 cm. Kinds are listed in gather.py and in site/js/lawn-shapes.js.
site/data/piers.json holds two such texts. First the piers that are missing from the map's own land: how many, and each as in 1. without the kind, from the map's middle. Then where the edge
of the map's land (base.json) is a beach or a bank and not a wall: how many stretches, and for each the sides passed over and the sides it has, counted through all rings of the land.
"""
import base64
import collections
import json
import os
import pickle
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

CELL, UNIT = 2000, 4   # metres; steps to a metre


def number(out, v):
    v = int(v); v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)


def squeeze(out):
    z = zlib.compressobj(9, zlib.DEFLATED, -15); return base64.b64encode(z.compress(bytes(out)) + z.flush()).decode()


class Trail:
    """Writes places as steps from the last one."""
    def __init__(self, out, i, j): self.out, self.corner, self.at = out, np.array([i, j]) * CELL, np.zeros(2, int)
    def rough(self): self.at = (self.at + 4) // 8 * 8   # the reader does the same before a rough shape
    def go(self, c, by=1):   # `by`: only every so many steps, for what needs no sharp edge
        for q in (np.round((np.asarray(c) - self.corner) * UNIT / by) * by).astype(int): number(self.out, (q[0] - self.at[0]) // by); number(self.out, (q[1] - self.at[1]) // by); self.at = q


def cell(job):
    i, j, ground, rows, things, marks = job; out = bytearray(); t = Trail(out, i, j); square = shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL); shapes, l = [], []
    for k, g in ground:
        for q in shapely.get_parts(shapely.get_parts(shapely.intersection(shapely.from_wkb(g), square))):
            if q.geom_type != 'Polygon' or q.area < 3: continue
            q = shapely.set_precision(q, 1 / UNIT); shapes += [(k, p) for p in shapely.get_parts(q) if p.geom_type == 'Polygon' and p.area > 2]
    shapes.sort(key=lambda s: (s[0], int(s[1].centroid.x // 250), s[1].centroid.y)); number(out, len(shapes))
    for k, q in shapes:
        rings = [shapely.get_coordinates(r)[:-1] for r in shapely.get_rings(q)]; rings = [r for n, r in enumerate(rings) if not n or shapely.Polygon(r).area > 6]; number(out, k); number(out, len(rings))
        for r in rings: number(out, len(r)); (k < 3 or k == 18) and t.rough(); t.go(r, 8 if k < 3 or k == 18 else 1)
    for k, w, g in rows: l += [(k, w, q) for q in shapely.get_parts(shapely.line_merge(shapely.intersection(shapely.from_wkb(g), square))) if q.geom_type == 'LineString' and q.length > .4]
    l.sort(key=lambda s: (s[0], int(s[2].centroid.x // 250), s[2].centroid.y)); number(out, len(l))
    for k, w, g in l: c = shapely.get_coordinates(g); number(out, k); number(out, round(w * 10)); number(out, len(c)); t.go(c)
    things.sort(key=lambda s: (s[0], s[1] // 100, s[2])); number(out, len(things))
    
    for column in ([t[0] for t in things], [t[4] for t in things], [round(t[3] / 2 / np.pi * 128) % 128 for t in things]): [number(out, v) for v in np.diff(column, prepend=0)]
    for _, x, y, _, _ in things: t.go([(x, y)])
    number(out, len(marks))
    for k, x, y, turn, a, b in marks: number(out, k); t.go([(x, y)]); number(out, round(turn / 2 / np.pi * 4096) % 4096); number(out, round(a * 10)); number(out, round(b * 10))
    return f'{i}_{j}', len(shapes) + len(l) + len(things), squeeze(out)


def main(work, site):
    d = pickle.load(open(work + '/lawns.pkl', 'rb')); index = json.load(open(site + '/index.json')); have = set(index['g']); cells = collections.defaultdict(lambda: ([], [], [], []))
    rows = [(k, 0, g) for k, g in d['fences']] + [(10 + k, 0, g) for k, g in d['shore'] if k == 0] + [(20 + k, w, g) for k, w, g in d['paths']]
    for at, items in ((0, d['ground']), (1, rows)):
        b = shapely.bounds(shapely.from_wkb([x[-1] for x in items])) // CELL
        for x, (w, s, e, n) in zip(items, b.astype(int)): [cells[i, j][at].append(x) for i in range(w, e + 1) for j in range(s, n + 1)]
    for at in (2, 3):
        for x in d[('things', 'marks')[at - 2]]: cells[int(x[1] // CELL), int(x[2] // CELL)][at].append(x)
    files = collections.defaultdict(dict); names = []; os.makedirs(site + '/l', exist_ok=True); [os.remove(f'{site}/l/{f}') for f in os.listdir(site + '/l')]
    with ProcessPoolExecutor(4) as pool:
        for k, n, text in pool.map(cell, [(i, j, *v) for (i, j), v in sorted(cells.items()) if f'{i}_{j}' in have], chunksize=4):
            if n: i, j = map(int, k.split('_')); files[f'{i // 3}_{j // 3}'][k] = text; names.append(k)
    for f, v in files.items(): json.dump(v, open(f'{site}/l/{f}.json', 'w'), separators=(',', ':'))
    index['l'] = sorted(names); json.dump(index, open(site + '/index.json', 'w'), separators=(',', ':')); out = bytearray(); g = polygons_near(shapely.from_wkb(d['piers'])); t = Trail(out, 0, 0); number(out, len(g))
    for q in g:
        rings = [shapely.get_coordinates(r)[:-1] for r in shapely.get_rings(q)]; number(out, len(rings))
        for r in rings: number(out, len(r)); t.go(r)
    json.dump([squeeze(out), squeeze(natural(json.load(open(site + '/base.json'))['land'], d['shore']))], open(site + '/piers.json', 'w'), separators=(',', ':'))
    size = sum(os.path.getsize(f'{site}/l/{f}') for f in os.listdir(site + '/l')); print(len(names), 'squares,', len(files), 'files,', size // 1000, 'KB; largest', max(os.path.getsize(f'{site}/l/{f}') for f in os.listdir(site + '/l')) // 1000, 'KB; piers', os.path.getsize(site + '/piers.json') // 1000, 'KB')


def natural(land, shore):
    """Which sides of the map's land are a beach or a bank: those near one in the city's records, and not at a sea wall."""
    trees = [shapely.STRtree(shapely.from_wkb([g for k, g in shore if k == kind])) for kind in (0, 1)]; out = bytearray(); runs = []; at = last = 0
    for ring in (r for p in land for r in p):
        c = np.cumsum(np.array(ring, float).reshape(-1, 2), 0) / 10; mid = shapely.points((c + np.roll(c, -1, 0)) / 2); near = np.zeros((2, len(c)), bool)
        for t, n, far in zip(trees, near, (1.5, 9)): n[t.query(mid, 'dwithin', distance=far)[0]] = True
        on = np.diff((near[1] & ~near[0]).astype(int), prepend=0, append=0); runs += [(at + a, b - a) for a, b in zip(np.nonzero(on > 0)[0], np.nonzero(on < 0)[0])]; at += len(c)
    number(out, len(runs))
    for a, n in runs: number(out, a - last); number(out, n); last = a + n
    return out


def polygons_near(g): return sorted(g, key=lambda q: (q.centroid.y // 2000, q.centroid.x))


if __name__ == '__main__': main(*sys.argv[1:3])
