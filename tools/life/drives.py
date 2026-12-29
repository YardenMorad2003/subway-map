#!/usr/bin/env python3
"""Finds the driveways of the city's small houses, so that no row of parked cars runs across them, and writes them to site/data/o/.

usage: python3 tools/life/drives.py site/data      (needs numpy, scipy, shapely and opencv; after the buildings and the streets, before tools/life/far.mjs; safe to run again; about two minutes on four cores)

Worked out, not known: no list of driveways is read. Where cars may park along a curb, a driveway lies wherever two houses, at least one of them under 12 m high, leave 2.3 to 6.5 m free between them,
from the front of the nearer one to 6 m behind it. A garage in the front of a house and the way into a parking lot are not found. The houses and the curbs are the city's own.

Adds "i_jd" beside "i_j" in site/data/o/: deflated, column by column, x and y of the place on the curb (16 bits each, low bytes first, 65536 = 2000 m) and half the width in tenths of a metre."""
import glob
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'roofs')]
from common import CELL, Roofs, packed, unzip  # noqa: E402

SITE = sys.argv[1]; STEP, DEEP, LOW, NARROW, WIDE = .5, 24, 12, 2.3, 6.5; roofs = None


def start(): global roofs; roofs = Roofs(SITE)


def curbs(raw):
    """The runs of curb of a square of g/ along which cars may park: x, y of the middle, angle, length, flags; as lines() in site/js/street-shapes.js."""
    b = raw[8 + int(np.frombuffer(raw[:4], '<u4')[0]):]; n, m, sorts = np.frombuffer(b[:12], '<u4').tolist(); b = np.frombuffer(b, np.uint8, offset=12); at = 0
    def one(k): nonlocal at; at += k; return b[at - k:at].astype(int)
    def two(k): return one(k) | one(k) << 8
    sort = one(sorts * 2).reshape(-1, 2); x = np.cumsum(two(n)) / 65536 * CELL; y = two(n) / 65536 * CELL; turn = two(n) / 65536 * 2 * np.pi; long = two(n) / 100; one(n); many = one(n); kind = sort[one(m)]; off = (two(m) - 32768) / 100
    q = np.repeat(np.arange(n), many); out = np.stack([x[q] - np.sin(turn[q]) * off, y[q] + np.cos(turn[q]) * off, turn[q], long[q], kind[:, 1]], 1); return out[(kind[:, 0] == 64) & (kind[:, 1] & 1 > 0)]


def square(k):
    i, j = map(int, k.split('_')); f = f'{i // 3}_{j // 3}.json'; own, fit = roofs.square(i, j); out = []; T = np.arange(1, DEEP, STEP)
    for x, y, turn, long, flags in curbs(unzip(json.load(open(f'{SITE}/g/{f}'))[k])):
        s = np.arange(0, long, STEP); ux, uy = np.cos(turn), np.sin(turn); side = 1 if int(flags) & 4 else -1; a = s - long / 2
        if len(s) < 20: continue
        X = x + ux * a[:, None] - uy * side * T; Y = y + uy * a[:, None] + ux * side * T; r, c = np.floor(Y / STEP).astype(int), np.floor(X / STEP).astype(int); inside = (r >= 0) & (c >= 0) & (r < own.shape[0]) & (c < own.shape[1])
        house = np.where(inside, own[np.clip(r, 0, own.shape[0] - 1), np.clip(c, 0, own.shape[1] - 1)], 0); first = np.where((house > 0).any(1), (house > 0).argmax(1), 999); reach = int(6 / STEP)
        # Along the curb from house to house: `p` is the last place with a house before it, and what lies 6 m deeper than its front counts as free.
        near = first.tolist(); deep = len(T) - 4; runs = []; p = None
        for q, v in enumerate(near):
            if p is not None and v > near[p] + reach or v >= deep: continue
            if p is not None and NARROW <= (q - p - 1) * STEP <= WIDE: runs.append((p, q))
            p = q
        for p, q in runs:
            if min(fit[house[p, first[p]]][0], fit[house[q, first[q]]][0]) > LOW: continue
            m = (s[p] + s[q] + STEP) / 2 - long / 2; out.append((x + ux * m, y + uy * m, min((q - p - 1) * STEP, 5.5) / 2))
    out = np.array(sorted(set(out))).reshape(-1, 3); out = out[(out[:, :2] >= 0).all(1) & (out[:, :2] < CELL).all(1)]; u = np.round(out[:, :2] / CELL * 65536).clip(0, 65535).astype(int)
    return k, len(out), packed(b''.join(v.astype(np.uint8).tobytes() for v in (u[:, 0] & 255, u[:, 0] >> 8, u[:, 1] & 255, u[:, 1] >> 8, np.round(out[:, 2] * 10))))


if __name__ == '__main__':
    files = {f: json.load(open(f)) for f in sorted(glob.glob(SITE + '/o/*_*.json'))}; name = lambda k: '{}/o/{}_{}.json'.format(SITE, *(int(v) // 3 for v in k.split('_'))); count = 0
    with Pool(4, start) as pool:
        for k, n, text in pool.imap_unordered(square, sorted((k for k in json.load(open(SITE + '/index.json'))['g'] if name(k) in files), key=name), chunksize=9):
            files[name(k)].pop(k + 'd', None); count += n
            if n: files[name(k)][k + 'd'] = text
    size = 0
    for f, v in files.items(): json.dump(v, open(f, 'w'), separators=(',', ':')); size += sum(len(t) for k, t in v.items() if k.endswith('d'))
    print(f'{count} driveways, {size / 1024:.0f} KB')
