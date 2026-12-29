"""The plain buildings outside the city, as site/data/m/ has them (tools/tight.py describes the bytes)."""
import functools
import glob
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
from tight import unpack

CELL = 2000


def boxes(site, x0, y0, x1, y1):
    """[x, y, width, depth, turn in degrees, height] of every simple box in a part of the map."""
    out = []; back = lambda v: np.where(v & 1, -(v + 1) // 2, v // 2)
    for f in glob.glob(f'{site}/m/*.json'):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_'))
            if (i + 1) * CELL < x0 or i * CELL > x1 or (j + 1) * CELL < y0 or j * CELL > y1: continue
            b = np.frombuffer(unpack(v), np.uint8); B, S, E = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12
            def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
            def both(n): return one(n) | one(n) << 8
            X, Y, wide, deep, turn, tall = np.cumsum(back(both(B))), np.cumsum(back(both(B))), one(B), one(B), np.cumsum(one(B)) & 255, one(B); out.append(np.c_[X / 16384 * CELL + i * CELL, Y / 16384 * CELL + j * CELL, wide, deep, turn, tall])
    out = np.concatenate(out) if out else np.zeros((0, 6)); return out[(out[:, 0] > x0) & (out[:, 0] < x1) & (out[:, 1] > y0) & (out[:, 1] < y1)]


def odd(site, x0, y0, x1, y1):
    """Outlines of the other buildings of m/, those too large or too crooked for a box."""
    out = []; back = lambda v: np.where(v & 1, -(v + 1) // 2, v // 2); import shapely
    for f in glob.glob(f'{site}/m/*.json'):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_'))
            if (i + 1) * CELL < x0 or i * CELL > x1 or (j + 1) * CELL < y0 or j * CELL > y1: continue
            b = np.frombuffer(unpack(v), np.uint8); B, S, E = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12 + 8 * B; n = b[at:at + S].astype(int); at += 3 * S
            def both(n): nonlocal at; at += 2 * n; return back(b[at - 2 * n:at - n].astype(np.int64) | b[at - n:at].astype(np.int64) << 8)
            x, y, u, w = np.cumsum(both(S)), np.cumsum(both(S)), both(E), both(E); ends = np.cumsum(n - 1); mid = ((i + .5) * CELL, (j + .5) * CELL)
            out += [shapely.Polygon((np.r_[[[0, 0]], np.cumsum(np.c_[u[e - c:e], w[e - c:e]], 0)] + (x[q], y[q])) / 4 + mid) for q, (c, e) in enumerate(zip(n - 1, ends)) if c > 1]
    return [g for g in out if g.intersects(shapely.box(x0, y0, x1, y1))]


@functools.cache
def drawn(site):
    """Outlines of the buildings drawn one by one (icons.json), which are no longer among the plain ones."""
    import importlib.util, shapely
    spec = importlib.util.spec_from_file_location('icons_clear', os.path.dirname(os.path.abspath(__file__)) + '/../icons/clear.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return shapely.STRtree(shapely.make_valid(np.array(m.outlines(site), object)))


def shapes(site, x0, y0, x1, y1):
    """Outlines of the buildings in a part of the map: the plain ones in the city (d/) and outside it (m/), and the drawn ones."""
    import shapely
    sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)) + '/../windows']; from facts import houses
    t = drawn(site); out = odd(site, x0, y0, x1, y1) + list(t.geometries[t.query(shapely.box(x0, y0, x1, y1))])
    for x, y, w, d, t, _ in boxes(site, x0, y0, x1, y1): c, s, u, v = math.cos(t * math.pi / 256), math.sin(t * math.pi / 256), w * .2, d * .2; out.append(shapely.Polygon([(x + a * u * c - b * v * s, y + a * u * s + b * v * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    for f in glob.glob(f'{site}/d/*.json'):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_'))
            if (i + 1) * CELL < x0 or i * CELL > x1 or (j + 1) * CELL < y0 or j * CELL > y1: continue
            out += [shapely.Polygon(r / 10 + (i * CELL, j * CELL)) for r in houses(np.frombuffer(unpack(v), np.uint8))[1] if len(r) > 2]
    return [g if g.is_valid else g.buffer(0) for g in out]
