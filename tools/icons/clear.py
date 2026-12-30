"""Takes the plain shapes out of site/data where icons.json, or grounds.json with its stadiums and park buildings, has something drawn by hand: from d/ (the city), m/ (outside it) and f/ (both, from further away).

usage: python3 tools/icons/clear.py site/data      after build.py; needs numpy, shapely, pandas and node; safe to run again
"""
import base64
import glob
import json
import os
import subprocess
import sys
import tempfile
import zlib
from multiprocessing import Pool

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../windows', HERE + '/..', HERE + '/../photo']
from facts import houses
from fit import drop
from tight import pack, signed, steps, two, unpack
from where import outlines, under

CELL = 2000
TORN = [[(-1378, 2385), (-1409, 2399), (-1421, 2371), (-1390, 2357)],
        [(-4076.7, 2583), (-4102.1, 2537.9), (-4081.7, 2527.4), (-4078.4, 2519.4), (-4065.4, 2512.1), (-4063.1, 2516.5), (-4066.2, 2518.2), (-4040.5, 2562.8)],
        [(-8051.6, -4440.9), (-8042.2, -4436.3), (-8011.3, -4479.4), (-8014.1, -4487.8), (-8022.5, -4485.9), (-8045, -4455)],
        [(-5570.3, -2923.3), (-5584.4, -2911.4), (-5589.3, -2917.2), (-5575.2, -2929.1)]]   # still on the city's list, but gone in its photos of 2022 and 2024: a temporary house on the lawn of the United Nations, a block 59 m high over the square of Manhattan West, the tent on Liberty Island where visitors were checked, and beside Castle Clinton the stacked containers of a building site, which stood there as an apartment house of six floors
TOWERS = [(8880.5, 1549.5, 12.2), (8871.3, 1553.1, 10), (8884.1, 1559.9, 9.4)]   # the New York State Pavilion's lookout towers, x, y and radius of each: tools/places/rides.py draws them, and the city's list has the discs on top as a round house down to the ground


def drawn(site):
    """The ground of everything drawn by hand, or gone: no plain house may stand there."""
    marks = outlines(site)
    for more in (HERE + '/../grounds/gone.json', HERE + '/platforms.json'):   # what tools/grounds draws, and the platforms of elevated stations that the city lists as buildings (platforms.py)
        if os.path.exists(more): marks = np.r_[marks, [shapely.make_valid(shapely.Polygon(r)) for r in json.load(open(more))]]
    marks = np.r_[marks, [shapely.Polygon(r).buffer(1) for r in TORN]]
    return np.r_[marks, [shapely.unary_union([shapely.Point(x, y).buffer(r + 1) for x, y, r in TOWERS])]]


def near(site, marks):
    """[x, y, .06] for each building of d/ that stands mostly inside one of the marks: its first corner, as tools/places/clear.mjs wants it."""
    out, box = [], shapely.bounds(marks); cells = {(i, j) for a, b, c, d in box for i in range(int((a - 60) // CELL), int((c + 60) // CELL) + 1) for j in range(int((b - 60) // CELL), int((d + 60) // CELL) + 1)}
    for f in glob.glob(f'{site}/d/*.json'):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_'))
            if (i, j) not in cells: continue
            h, rings = houses(np.frombuffer(unpack(v), np.uint8)); at = (i * CELL, j * CELL); shapes = shapely.make_valid(np.array([shapely.Polygon(r / 10 + at) if len(r) > 2 else shapely.Point(r[0] / 10 + at) for r in rings], object))
            for b in np.flatnonzero(under(shapes, marks)): out.append([round(float(h['x'][b]) / 10 + at[0], 1), round(float(h['y'][b]) / 10 + at[1], 1), .06])
    return out


def thin(job):
    """One file of m/ or f/, which keep no names: a shape goes if it lies mostly inside a mark, a box if its middle does. tools/tight.py describes the bytes. How many went, and for each square changed how many there were and which stay."""
    f, marks = job; blocks, gone, left = json.load(open(f)), 0, {}; back = lambda v: np.where(v & 1, -(v + 1) // 2, v // 2); tree = shapely.STRtree(marks)
    for k, v in blocks.items():
        i, j = map(int, k.split('_')); corner = np.array([i * CELL, j * CELL]); mid = corner + CELL / 2
        if not tree.query(shapely.box(*(mid - CELL), *(mid + CELL))).size: continue
        b = np.frombuffer(unpack(v), np.uint8); B, S, E = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12
        def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
        def both(n): return one(n) | one(n) << 8
        X, Y, wide, deep, turn, tall = np.cumsum(back(both(B))), np.cumsum(back(both(B))), one(B), one(B), np.cumsum(one(B)) & 255, one(B)
        n, high, x, y = one(S), both(S), np.cumsum(back(both(S))), np.cumsum(back(both(S))); u, w = back(both(E)), back(both(E)); assert at == len(b), k
        ends = np.cumsum(n - 1); parts = [np.r_[[[0, 0]], np.cumsum(np.c_[u[e - c:e], w[e - c:e]], 0)] + (x[q], y[q]) for q, (c, e) in enumerate(zip(n - 1, ends))]
        g = shapely.make_valid(np.array([shapely.Polygon(p / 4 + mid) if len(p) > 2 else shapely.Point(p[0] / 4 + mid) for p in parts], object)); keep = ~under(g, marks) if S else np.zeros(0, bool)
        house = np.ones(B, bool)
        if B: house[tree.query(shapely.points(np.c_[X, Y] / 16384 * CELL + corner), 'within')[0]] = False
        if keep.all() and house.all(): continue
        gone += int((~keep).sum() + (~house).sum()); left[k] = B + S, np.flatnonzero(np.r_[house, keep]); stay = np.repeat(keep, n - 1); column = lambda v: v.astype(np.uint8).tobytes()
        blocks[k] = pack(np.array([house.sum(), keep.sum(), stay.sum()], '<u4').tobytes() + two(steps(X[house])) + two(steps(Y[house])) + column(wide[house]) + column(deep[house]) + column(np.diff(turn[house], prepend=0) & 255) + column(tall[house])
                         + column(n[keep]) + two(high[keep]) + two(steps(x[keep])) + two(steps(y[keep])) + two(signed(u[stay]).astype(np.int64)) + two(signed(w[stay]).astype(np.int64)))
    if gone: json.dump(blocks, open(f, 'w'), separators=(',', ':'))
    return gone, left


def far(site, marks, kind):
    with Pool(4) as pool: done = pool.map(thin, [(f, marks) for f in glob.glob(f'{site}/{kind}/*.json')], 4)
    drop(site, kind, {k: v for _, left in done for k, v in left.items()}); return sum(n for n, _ in done)   # the colours of their roofs go too, or those of all others in the square would no longer fit


if __name__ == '__main__':
    site = sys.argv[1]; marks = drawn(site)
    places = near(site, marks)
    if places:
        with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(places, t); t.flush(); subprocess.run(['node', f'{HERE}/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
    left = near(site, marks); print(len(marks), 'drawn buildings;', len(places) - len(left), 'plain ones taken out of d/,', len(left), 'left there,', far(site, marks, 'm'), 'out of m/,', far(site, marks, 'f'), 'out of f/')
