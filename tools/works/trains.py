"""Trains parked in the yards: along every yard track of OpenStreetMap, a train where the aerial photo shows one (New York City 2016, New Jersey 2020): a bright or even strip as wide as a train with its shade beside it.

Real: the tracks, and where trains stood on the day of the photo. By the owner of the track: length and stripe of the cars. Made up: which kind of freight car it is."""
import math
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from photo import Photo

CELL = 600; NJ = lambda x, y: x < -7000 + max(0, y - 500) * .28 - (0 if y > -4500 else 2700)   # west of the Hudson, without Staten Island: see source()
A_LINES = [(6645, 12660), (9135, 12662), (8520, 18975), (3300, 14600), (4100, 15700), (5966, -7281), (8933, 2595), (1230, 10429)]   # yards of the numbered lines, whose cars are 15.6 m long
KIND = [('New York City Transit', 'car', 18.4, None), ('Staten Island Rapid', 'car', 22.9, '#2458a0'), ('Port Authority Trans', 'car', 15.6, None), ('Long Island Rail', 'car', 25.9, '#27508f'), ('Metro-North', 'car', 25.9, '#a3262c'), ('New Jersey Transit', 'car', 25.9, '#5a4a86'), ('Amtrak', 'car', 25.9, '#2b5f94'), ('Herzog', 'car', 27, '#5a4a86'), ('Alstom', 'car', 27, '#5a4a86')]


def source(x, y):
    """Which photo shows a place: the city's inside the five boroughs, else New Jersey's; None outside both."""
    if -25300 < x < -8600 and y < -8600 and (x > -19900 or y < -10200) and y < -8600: return '2016'   # Staten Island
    if NJ(x, y): return 'nj' if y < 24000 else None
    return '2016' if x < 20300 and y < 20500 else None


def runs(ok, least, gap):
    """Where a row of yes and no says yes for at least `least` steps, not counting gaps up to `gap`."""
    out, a, last = [], None, None
    for i, v in enumerate(ok):
        if v: a = i if a is None else a; last = i
        elif a is not None and i - last > gap: out.append((a, last)); a = None
    if a is not None: out.append((a, last))
    return [r for r in out if r[1] - r[0] >= least]


def cell(job):
    """The trains of one square: its tracks as (points, name of the owner)."""
    (cx, cy), ways = job; x0, y0 = cx * CELL, cy * CELL; src = source(x0 + CELL / 2, y0 + CELL / 2)
    if not src: return []
    p = Photo(x0 - 30, y0 - 30, x0 + CELL + 30, y0 + CELL + 30, 18, src); a = p.a.astype(np.float32).mean(2); rows = []
    for pts, who in ways:
        q = np.array(pts); d = np.hypot(*np.diff(q, axis=0).T); L = np.concatenate([[0], np.cumsum(d)]); s = np.arange(2, L[-1] - 2, 1.)
        if len(s) < 14: continue
        X, Y = np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 1]); ex, ey = np.interp(s + 1.5, L, q[:, 0]) - np.interp(s - 1.5, L, q[:, 0]), np.interp(s + 1.5, L, q[:, 1]) - np.interp(s - 1.5, L, q[:, 1]); l = np.hypot(ex, ey) + 1e-6; ex, ey = ex / l, ey / l; mine = (X >= x0) & (X < x0 + CELL) & (Y >= y0) & (Y < y0 + CELL)
        if mine.sum() < 14: continue
        off = np.arange(-4., 4.1, .4); lum = np.stack([a[tuple(np.clip(v.astype(int), 0, n - 1) for v, n in zip(p.where(X - ey * o, Y + ex * o)[::-1], a.shape))] for o in off], 1); smooth = np.stack([np.convolve(lum[:, i], np.ones(7) / 7, 'same') for i in range(len(off))], 1)
        rows.append((X, Y, ex, ey, mine, off, smooth, lum, who, p.at(X, Y)))
    if not rows: return []
    ground = np.median(np.concatenate([r[6][:, 8:13].ravel() for r in rows])); best = None
    for sun in np.arange(0, 2 * math.pi, math.pi / 8):   # the shade falls the same way for the whole square: the way that finds the clearest edges
        out = []
        for X, Y, ex, ey, mine, off, sm, lum, who, col in rows:
            across = -ey * math.cos(sun) + ex * math.sin(sun); ok = np.zeros(len(X), bool)
            for k in (-2, -1, 0, 1, 2):   # the photo or the map may be a metre off
                mid = sm[:, 8 + k:13 + k].mean(1); shade = np.where(across > 0, sm[:, 15 + k:17 + k].mean(1), sm[:, 4 + k:6 + k].mean(1)); ok |= (mid - shade > .20 * ground + 6) & (shade < .78 * ground) & (sm[:, 8 + k:13 + k].std(1) < .15 * ground + .1 * mid) & (mid > .5 * ground)
            out.append(ok & (np.abs(across) > .25) & mine)
        n = sum(sum(b - a for a, b in runs(o, 14, 5)) for o in out)
        if best is None or n > best[0]: best = (n, sun, out)
    found = []
    for r, ok in zip(rows, best[2]):
        X, Y, ex, ey, *_, who, col = r
        for a_, b_ in runs(ok, 14, 7): found.append((who, [(round(float(X[i]), 1), round(float(Y[i]), 1)) for i in range(a_, b_ + 1)], [int(v) for v in np.median(col[a_:b_ + 1], 0)], [[int(v) for v in c] for c in col[a_:b_ + 1]]))
    return found


def trains(osm):
    cells = defaultdict(list)
    for o in osm:
        t = o[2]
        if t.get('railway') not in ('rail', 'subway', 'light_rail') or t.get('service') not in ('yard', 'siding') or o[0] not in 'wa' or t.get('tunnel', 'no') != 'no' or t.get('layer', '0') != '0' or t.get('bridge', 'no') != 'no': continue
        who = t.get('operator') or t.get('owner') or ''; done = set()
        for (x, y), (u, v) in zip(o[3], o[3][1:]):
            n = int(math.dist((x, y), (u, v)) // 100) + 1
            for i in range(n + 1): done.add((math.floor((x + (u - x) * i / n) / CELL), math.floor((y + (v - y) * i / n) / CELL)))
        for c in done: cells[c].append((o[3], who))
    with ProcessPoolExecutor(3) as pool: return [f for r in pool.map(cell, sorted(cells.items()), chunksize=4) for f in r]


if __name__ == '__main__':
    import json, sys
    all_ = trains(json.load(open(sys.argv[1]))); json.dump(all_, open(sys.argv[2], 'w'), separators=(',', ':')); print(len(all_), 'trains', sum(len(t[1]) for t in all_) / 1000, 'km')
