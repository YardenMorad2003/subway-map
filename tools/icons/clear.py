"""Takes the plain shapes out of site/data where icons.json has a building drawn by hand: from d/ (near) and f/ (further away).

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

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../windows', HERE + '/..']
from facts import houses
from tight import pack, signed, steps, two, unpack
from where import outlines, under

CELL = 2000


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


def far(site, marks):
    """The same for f/, which keeps no names: a shape goes if it lies mostly inside a mark. tools/tight.py describes the bytes."""
    gone = 0; back = lambda v: np.where(v & 1, -(v + 1) // 2, v // 2)
    for f in glob.glob(f'{site}/f/*.json'):
        blocks, changed = json.load(open(f)), False
        for k, v in blocks.items():
            i, j = map(int, k.split('_')); mid = np.array([i * CELL + CELL / 2, j * CELL + CELL / 2])
            if not shapely.STRtree(marks).query(shapely.box(*(mid - CELL), *(mid + CELL))).size: continue
            b = np.frombuffer(unpack(v), np.uint8); B, S, E = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12 + 8 * B
            def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
            def both(n): return one(n) | one(n) << 8
            n, high, x, y = one(S), both(S), np.cumsum(back(both(S))), np.cumsum(back(both(S))); u, w = back(both(E)), back(both(E)); assert at == len(b), k
            ends = np.cumsum(n - 1); parts = [np.r_[[[0, 0]], np.cumsum(np.c_[u[e - c:e], w[e - c:e]], 0)] + (x[q], y[q]) for q, (c, e) in enumerate(zip(n - 1, ends))]
            g = shapely.make_valid(np.array([shapely.Polygon(p / 4 + mid) if len(p) > 2 else shapely.Point(p[0] / 4 + mid) for p in parts], object)); keep = ~under(g, marks) if S else np.zeros(0, bool)
            if keep.all(): continue
            gone += int((~keep).sum()); changed = True; stay = np.repeat(keep, n - 1)
            blocks[k] = pack(np.array([B, keep.sum(), stay.sum()], '<u4').tobytes() + b[12:12 + 8 * B].tobytes() + n[keep].astype(np.uint8).tobytes() + two(high[keep]) + two(steps(x[keep])) + two(steps(y[keep])) + two(signed(u[stay]).astype(np.int64)) + two(signed(w[stay]).astype(np.int64)))
        if changed: json.dump(blocks, open(f, 'w'), separators=(',', ':'))
    return gone


if __name__ == '__main__':
    site = sys.argv[1]; marks = outlines(site); places = near(site, marks)
    if places:
        with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(places, t); t.flush(); subprocess.run(['node', f'{HERE}/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
    left = near(site, marks); print(len(marks), 'drawn buildings;', len(places) - len(left), 'plain ones taken out of d/,', len(left), 'left there,', far(site, marks), 'out of f/')
