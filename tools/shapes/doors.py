#!/usr/bin/env python3
"""Gives houses in site/data/d/ that show the street no front at all one on the street, and takes away fronts in back gardens.

usage: python3 tools/shapes/doors.py site/data      (needs numpy, opencv and shapely; after pack.py, missing.py, clear.py and whatever else writes d/, and after the streets in g/; safe to run again; half a minute on four cores)

tools/walls/streets.py asks for the middle line of a street within 42 m of a wall with nothing in between. That left out about one house in eleven, and it found a second front, with a door and a stoop, where the next street can be
seen across the gardens. Here each wall on the ground looks straight ahead over the city's own drawing of sidewalks and roadways. Of two fronts back to back a small house keeps the one nearer to its street, if that makes 5 m or more. Where a house looks onto a street is real; the doors are made up, as before."""
import json
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'bridges'))
import clear  # noqa: E402     there is another clear.py in tools/icons
sys.path[:0] = [os.path.join(HERE, '..', 'roofs'), HERE]
from common import CELL, Roofs, packed, unzip  # noqa: E402
from on_roofs import unpack  # noqa: E402

SITE, EDGE, NEAR = sys.argv[1], 50, 22   # EDGE: metres around a square that count too; NEAR: how far a house may stand from the sidewalk
SIZE = (CELL + 2 * EDGE) * 2; roofs, streets = None, {}


def dots(p): return [np.round(((p + EDGE) * 2 - .5) * 16).astype(np.int32)]


def surfaces(i, j):
    """Sidewalks (1) and roadways (0) of a square of g/ as rings in metres from its corner."""
    f = f'{SITE}/g/{i // 3}_{j // 3}.json'
    if f not in streets: streets[f] = json.load(open(f)) if os.path.exists(f) else {}
    if f'{i}_{j}' not in streets[f]: return []
    b = clear.unpack(streets[f][f'{i}_{j}']); v = clear.numbers(bytes(b[8:8 + int.from_bytes(b[:4], 'little')]))[0]; at, out = 0, []
    for t in range(16):
        count = v[at]; at += 1
        for _ in range(count):
            kind, many = v[at], v[at + 2]; at += 3; rings = []
            for _ in range(many): c = v[at]; rings.append(np.cumsum(np.array(v[at + 1:at + 1 + 2 * c]).reshape(-1, 2), 0) / 10 + (t % 4 * 500, t // 4 * 500)); at += 1 + 2 * c
            if rings and len(rings[0]) > 2: out.append((kind, rings))
    return out


def square(i, j):
    """The new bytes of a square of d/, and how many houses got a front and how many lost one."""
    raw = bytearray(unzip(roofs.raw(i, j))); D = unpack(bytes(raw)); B, R, C, S, F = (int(v) for v in D['head'][:5]); at = D['before'] - 3 * S - 2 * F - -(-C // 4); four = np.frombuffer(bytes(raw[at:at - (-C // 4)]), np.uint8); code = np.stack([four >> k & 3 for k in (0, 2, 4, 6)], 1).ravel()
    n, first, of = D['n'], D['first'], D['of']; p = D['p'] / 10; roof = np.repeat(np.arange(R), n); e = np.arange(C) + 1; e[first + n - 1] = first; q = p[e]; home = of[roof]; high = np.zeros(B); np.maximum.at(high, of, D['top'])
    area = np.bincount(of, np.abs(np.add.reduceat(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0], first)) / 2, B)
    built, ground = np.zeros((SIZE, SIZE), np.int32), np.zeros((SIZE, SIZE), np.uint8)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            away = np.array([a, b]) * CELL
            for want in (0, 1):   # sidewalks last
                for kind, rings in surfaces(i + a, j + b):
                    if kind == want and (rings[0] + away).max(0).min() > -EDGE and (rings[0] + away).min(0).max() < CELL + EDGE: cv2.fillPoly(ground, [dots(r + away)[0] for r in rings], 2 - kind, shift=4)
            if a or b:
                for r in roofs.rings(i + a, j + b) if roofs.raw(i + a, j + b) else []:
                    c = r[0] - np.array([i, j]) * CELL
                    if (c.max(0) > -EDGE).all() and (c.min(0) < CELL + EDGE).all(): cv2.fillPoly(built, dots(c), B + 1, shift=4)
    x, y = i * CELL, j * CELL
    for r in roofs.icons:
        if r[4] < x + CELL + EDGE and r[6] > x - EDGE and r[5] < y + CELL + EDGE and r[7] > y - EDGE: cv2.fillPoly(built, dots(r[0] - (x, y)), B + 1, shift=4)
    for r in range(R): cv2.fillPoly(built, dots(p[first[r]:first[r] + n[r]]), int(of[r]) + 1, shift=4)
    side = q - p; long = np.hypot(*side.T); k = np.flatnonzero((code[:C] % 3 == 0) & (long > 1.5)); own = home[k]; middle = (p[k] + q[k]) / 2; out = np.stack([side[k, 1], -side[k, 0]], 1) / long[k, None]
    get = lambda A, z: A[np.clip(((z[:, 1] + EDGE) * 2).astype(int), 0, SIZE - 1), np.clip(((z[:, 0] + EDGE) * 2).astype(int), 0, SIZE - 1)]
    out[get(built, middle + out * .8) == own + 1] *= -1; sees = np.full(len(k), 99.); open_ = np.ones(len(k), bool)
    for s in np.arange(1, 45, .5): z = middle + out * s; open_ &= get(built, z) == 0; now = get(ground, z); ok = open_ & (now > 0) & (sees > 90); sees[ok] = s + 3 * (now[ok] == 2)
    was = code[k] == 3; new = was.copy(); best = np.full(B, 99.); wide = long[k] > 2.4; np.minimum.at(best, own[wide], sees[wide]); has = np.bincount(own, was, B) > 0
    lead = np.full(B, -1); o = np.lexsort((-long[k], sees)); o = o[wide[o]]; u, at_ = np.unique(own[o], return_index=True); lead[u] = o[at_]; same = (out * out[lead[own]]).sum(1)   # which way the wall looks that is nearest to a street
    house = (area >= 40) & (high >= 4) & ~has & (best < NEAR); new |= house[own] & wide & (sees < np.minimum(best[own] + 8, NEAR)) & ((same > .8) | (area[own] > 300))
    garden = was & (area[own] < 300) & (best[own] < 14) & (sees > best[own] + 5) & (same < -.7) & was[lead[own]]; new &= ~garden
    code[k] = np.where(new, 3, 0); c = code.reshape(-1, 4); raw[at:at - (-C // 4)] = (c[:, 0] | c[:, 1] << 2 | c[:, 2] << 4 | c[:, 3] << 6).astype(np.uint8).tobytes()
    return packed(bytes(raw)), int(house.sum()), int((np.bincount(own, garden, B) > 0).sum())


def tile(name):
    all_ = json.load(open(f'{SITE}/d/{name}')); got = lost = 0
    for key, v in all_.items(): i, j = map(int, key.split('_')); all_[key], a, b = square(i, j); got += a; lost += b
    return name, all_, got, lost


if __name__ == '__main__':
    roofs = Roofs(SITE)   # the other processes get a copy
    with Pool(min(4, os.cpu_count())) as pool: done = pool.map(tile, sorted(os.listdir(f'{SITE}/d')), 1)
    for name, all_, *_ in done: json.dump(all_, open(f'{SITE}/d/{name}', 'w'), separators=(',', ':'))   # only now: the squares look at each other
    print(f'{sum(d[2] for d in done)} houses got a front on the street, {sum(d[3] for d in done)} lost one in the garden')
