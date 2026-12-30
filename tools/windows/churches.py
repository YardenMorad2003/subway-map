#!/usr/bin/env python3
"""Gives churches and synagogues the tall round-headed windows of the style 'bank or temple', instead of the rows of small windows and the fire escapes of an apartment house that styles.py gives a building of their age and size.

    python3 tools/windows/churches.py find site/data LOTS.csv FOOT.pkl     writes churches.json. LOTS: bbl and bldgclass of the city's lots (64uk-42ks on NYC Open Data), FOOT: the city's outlines with base_bbl
    python3 tools/windows/churches.py site/data                            after tools/walls/put.py and tools/windows/put.py; safe to run again

On record: that the lot is a church (class M1), and in the laser scan of 2017 that the roof is steep; a shop with a chapel in it keeps its shop front. Made up: that its windows look like this. The wall keeps its colour as nearly as the palette has it for stone.
"""
import json
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', d) for d in ('shapes', 'icons', 'windows')]
from missing import CELL, KX, KY, Square
FILE = HERE + '/churches.json'


def find(site, lots, foot):
    import pandas as pd
    m = pd.read_csv(lots); own = set(m.bbl[m.bldgclass == 'M1'].astype(np.int64)); f = pd.read_pickle(foot); f = f[pd.to_numeric(f.base_bbl, errors='coerce').fillna(0).astype(np.int64).isin(own)]
    G = shapely.make_valid(shapely.from_wkb(f.g.values)); b = shapely.total_bounds(G[:50]); G = shapely.transform(G, lambda p: (p - (-73.95, 40.73)) * (KX, KY)) if abs(b[0] + 74) < 1 else G; tree = shapely.STRtree(G); out = []
    for name in sorted(os.listdir(site + '/d')):
        for k, v in json.load(open(f'{site}/d/{name}')).items():
            q = Square(v)
            if not len(q.n): continue
            S, of = q.shapes(np.array([int(a) for a in k.split('_')]) * CELL); area = shapely.area(S); total = np.bincount(of, area, len(q.roofs)); steep = np.bincount(of, area * ((q.kind & 7)[q.n > 2] > 0), len(q.roofs)); want = (total > 130) & (steep > .35 * total)
            for b in np.flatnonzero(want):
                o = np.flatnonzero(of == b); g = S[o[area[o].argmax()]]; p = shapely.point_on_surface(g)
                if len(tree.query(p, 'within')): out.append([round(p.x, 1), round(p.y, 1), round(float(total[b]))])
    open(FILE, 'w').write('[' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in out) + ']\n'); print(len(out), 'churches with a steep roof')


def put(site):
    from styles import ID
    rows = json.load(open(FILE)); paint = json.load(open(f'{site}/looks.json'))['palette']; stone = [i for i, c in enumerate(paint) if c[3] == 2]; near = lambda c: min(stone, key=lambda i: sum((a - b) ** 2 for a, b in zip(paint[i][:3], paint[c][:3]))); files, n = {}, 0
    for x, y, a in rows: i, j = int(x // CELL), int(y // CELL); files.setdefault(f'{i // 3}_{j // 3}', {}).setdefault((i, j), []).append((x, y, a))
    for name, cells in files.items():
        d = json.load(open(f'{site}/d/{name}.json'))
        for (i, j), l in cells.items():
            for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):   # a house belongs to the square of its first corner
                k = f'{i + a}_{j + b}'
                if k not in d: continue
                q = Square(d[k])
                if not len(q.n) or not q.styled: continue
                S, of = q.shapes(np.array([i + a, j + b]) * CELL); tree = shapely.STRtree(S); total = np.bincount(of, shapely.area(S), len(q.roofs))
                for x, y, size in l:
                    for h in tree.query(shapely.Point(x, y), 'within'):
                        h = of[h]
                        if abs(total[h] - size) > .1 * size + 5 or q.style[h] == ID['bank or temple']: continue
                        q.style[h] = ID['bank or temple']; q.wall[h], q.face[h] = near(q.wall[h]), near(q.face[h]); q.small[h] &= 1; n += 1
                d[k] = q.text()
        json.dump(d, open(f'{site}/d/{name}.json', 'w'), separators=(',', ':'))
    print(len(rows), 'churches on the list,', n, 'have church windows now')


if __name__ == '__main__': find(*sys.argv[2:5]) if sys.argv[1] == 'find' else put(sys.argv[1])
