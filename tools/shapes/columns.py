"""Takes forests of tall thin boxes, and heaps of boxes, off the roofs: where a roof on the map is not quite the one that the laser saw (a floor more, a park with trees on it), on_roofs.py cut the difference into dozens of pillars.

usage: python3 tools/shapes/columns.py site/data      on_roofs.py calls it at its end; safe to run again

A pillar is higher than 5 m and more than 1.6 times as high as it is thin. One to three on a building are chimneys and lifts and stay; from four on they all go, with what stands on them. More than ten water tanks on one roof are trees: then everything up to 10 m wide goes.
A heap is something else: where a roof sags or slopes a little, the laser scan left dozens of boxes of all sizes on it, higgledy-piggledy. At least 22 boxes within 15 m that cover a fifth of the roof there, 30 and more in one heap, half of them 1.5 m high or more: they all go. Rows of coolers are lower or fewer.
Machines of the city's own list (odd angles, machines.py) always stay.
All numbers are by eye, from pictures of forty such roofs with pillars and twenty with heaps. Works on site/data/d/ and, for the drawn buildings, on site/data/tops.json, where a building is not named: there pillars count as a forest if four stand within 20 m on the same height.
"""
import glob
import json
import sys

import numpy as np
from scipy.spatial import cKDTree

from on_roofs import STACKED, one, packed, signed, unpack, unzip


def pillars(w, d, h): return (d > 0) & (h > 5) & (h > 1.6 * np.minimum(w, d))


def heaps(x, y, w, d, h):
    """Which boxes lie in a heap; all in metres."""
    n = len(h); out = np.zeros(n, bool); some = np.flatnonzero((d > 0) & (np.maximum(w, d) < 12))
    if len(some) < 30: return out
    p = np.c_[x, y][some]; area = (w * d)[some]; tree = cKDTree(p); near = tree.query_ball_point(p, 15); hot = np.array([len(q) >= 22 and area[q].sum() > .2 * np.pi * 225 for q in near]); left = set(np.flatnonzero(hot))
    while left:
        heap, ask = set(), [left.pop()]
        while ask:
            a = ask.pop(); heap.add(a)
            for b in tree.query_ball_point(p[a], 12):
                if b in left: left.discard(b); ask.append(b)
        k = np.array(sorted(heap)); k = np.unique(np.concatenate([tree.query_ball_point(p[a], 7) for a in k]).astype(int))   # its rim goes too
        if len(heap) >= 30 and np.median(h[some[list(heap)]]) >= 1.5: out[some[k]] = True
    return out


def plain(raw):
    """A square of d/, and how many things went."""
    D = unpack(raw); T = D['T']; on, w, d, h = T[0], T[3] / 2.5, T[4] / 2.5, T[6] / 10; n = len(h); of = np.repeat(np.arange(D['B']), D['many'])
    cool = (T[5] & 1 > 0) & (d > 0); tall = pillars(w, d, h) & ~cool; tanks = np.bincount(of[d == 0], minlength=D['B']); gone = tall & (np.bincount(of[tall], minlength=D['B'])[of] > 3) | (tanks[of] > 10) & (np.where(d > 0, np.minimum(w, d), 0) < 10); gone |= heaps((D['start'][of, 0] + T[1]) / 10, (D['start'][of, 1] + T[2]) / 10, w, d, np.where(cool, .5, h)); gone &= ~cool
    if not gone.any(): return raw, 0
    lead = np.maximum.accumulate(np.where(on != STACKED, np.arange(n), 0)); gone |= gone[lead]; keep = ~gone; many = np.bincount(of[keep], minlength=D['B']); head = D['head'].copy(); head[5] = keep.sum(); at = 28 + 3 * D['B']; b = [t[keep] for t in T]
    return head.astype('<u4').tobytes() + raw[28:at] + many.astype(np.uint8).tobytes() + raw[at + D['B']:D['before']] + one(b[0]) + signed(b[1]) + signed(b[2]) + b''.join(one(v) for v in b[3:7]) + raw[D['after']:], int(gone.sum())


def drawn(raw):
    """The same for a square of tops.json, whose rows have 13 bytes."""
    n = int(np.frombuffer(raw[:4], '<u4')[0])
    if not n: return raw, 0
    b = np.frombuffer(raw[4:], np.uint8).reshape(-1, n); z, x, y = (b[k].astype(int) | b[k + 1].astype(int) << 8 for k in (0, 2, 4)); w, d, h = b[6] / 2.5, b[7] / 2.5, b[9] / 10; tall = np.flatnonzero(pillars(w, d, h)); gone = np.zeros(n, bool)
    if len(tall) > 3: p = np.c_[x[tall], y[tall], z[tall] * 20] / 10; near = cKDTree(p).query_ball_point(p, 20); gone[tall[[len(q) > 3 for q in near]]] = True
    cool = (b[8] & 1 > 0) & (b[7] > 0); gone |= heaps(x / 10, y / 10, w, d, np.where(cool, .5, h)); gone &= ~cool
    if not gone.any(): return raw, 0
    for k in np.flatnonzero(gone): gone |= (np.hypot(x - x[k], y - y[k]) < 10 * max(w[k], d[k]) / 2 + 1) & (np.abs(z - z[k] - 10 * h[k]) < 3)   # what stood on top of it
    return np.uint32((~gone).sum()).tobytes() + b[:, ~gone].tobytes(), int(gone.sum())


def clean(site):
    for name, files, work in (('plain', sorted(glob.glob(f'{site}/d/*.json')), plain), ('drawn', [f'{site}/tops.json'], drawn)):
        n = squares = 0
        for f in files:
            d = json.load(open(f)); before = n
            for k, v in d.items():
                new, less = work(unzip(v))
                if less: d[k] = packed(new); n += less; squares += 1
            if n > before: json.dump(d, open(f, 'w'), separators=(',', ':'))
        print(n, 'pillars, trees and heaps taken off the roofs of', name, 'buildings, in', squares, 'squares')


if __name__ == '__main__': clean(sys.argv[1])
