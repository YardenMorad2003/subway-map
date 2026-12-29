#!/usr/bin/env python3
"""Takes the holes and humps out of the roadways of bridges and raised highways: where the laser scan has cars, a swing span under repair or a second road below, a deck fell by ten metres and rose again within a few car lengths, and Broadway Bridge had waves.

usage: python3 tools/bridges/dips.py site/data      after join.py, then tracks.py and lifts.mjs again; a second run changes next to nothing

Along every lane, over the squares' borders too, whatever dips below both of its sides within 90 m is filled up to the lower one, and whatever rises above both within 60 m is cut down; steps at the ends of ramps stay. What was changed is then rounded off over 15 m. The outline of the deck, its walls and its columns follow the nearest lane at their height.
Made up, therefore: the height of these places. Real roads have no such steps, but how high they lie there nobody measured.
"""
import base64
import json
import sys
import zlib

import numpy as np
from scipy.ndimage import gaussian_filter1d, grey_closing, grey_opening
from scipy.spatial import cKDTree

STEP, HOLE, HUMP, LEAST = 3., 90., 60., .5   # metres


class Bytes:
    """A square of bridges.json, see pack.py: number by number."""
    def __init__(self, d): self.d, self.at = d, 0
    def n(self):
        v, k = 0, 1
        while True:
            c = self.d[self.at]; self.at += 1; v += (c & 127) * k; k *= 128
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    def line(self, size):
        out, was = [], [0, 0, 0]
        for _ in range(self.n()): q = [self.n() for _ in range(size)]; was = [a + b for a, b in zip(was, q)]; out.append(was + q[3:])
        return out


def read(d):
    b = Bytes(d); decks = [[b.n(), [b.line(4) for _ in range(b.n())]] for _ in range(b.n())]; lanes = [[[b.n() for _ in range(5)], b.line(3)] for _ in range(b.n())]; rows = [[[b.n() for _ in range(6)], [b.n() for _ in range(b.n())]] for _ in range(b.n())]
    return decks, lanes, rows


def write(decks, lanes, rows):
    out = bytearray()
    def n(v):
        v = 2 * v if v >= 0 else -2 * v - 1
        while v > 127: out.append(v & 127 | 128); v >>= 7
        out.append(v)
    def line(l):
        n(len(l)); was = [0, 0, 0]
        for p in l:
            for a, b in zip(p, was): n(a - b)
            for v in p[3:]: n(v)
            was = p[:3]
    n(len(decks))
    for kind, rings in decks:
        n(kind); n(len(rings))
        for r in rings: line(r)
    n(len(lanes))
    for head, l in lanes:
        for v in head: n(v)
        line(l)
    n(len(rows))
    for head, l in rows:
        for v in head: n(v)
        n(len(l))
        for v in l: n(v)
    return bytes(out)


def once(T):
    """Goes over all lanes once: how many corners moved, how many km of lanes, and by how much where."""
    L = []   # every lane: its square, its number there, its corners in metres
    for k, (_, lanes, _) in T.items():
        i, j = map(int, k.split('_')); L += [(k, m, np.array(l, float) / 10 + (i * 1000, j * 1000, 0)) for m, (_, l) in enumerate(lanes)]
    L = [l for l in L if len(l[2]) > 1]; ends = np.array([p for l in L for p in (l[2][0], l[2][-1])]); mate = {}   # the squares' borders cut the lanes; who goes on where
    for a, b in cKDTree(ends * (1, 1, .4)).query_pairs(1.): mate.setdefault(a, []).append(b); mate.setdefault(b, []).append(a)
    def on(e):   # the only lane that goes on at this end, as its other end
        m = [x for x in mate.get(e, []) if x // 2 != e // 2]; return m[0] if len(m) == 1 and len([x for x in mate[m[0]] if x // 2 != m[0] // 2]) == 1 else None
    done, X, D, count, worst = set(), [], [], 0, []
    for a in range(len(L)):
        if a in done: continue
        e, seen = 2 * a, {a}   # back to where the road begins
        while (m := on(e)) is not None and m // 2 not in seen: e = m ^ 1; seen.add(m // 2)
        chain = []
        while e // 2 not in done:
            done.add(e // 2); p = L[e // 2][2]; chain.append(p if e % 2 == 0 else p[::-1]); m = on(e ^ 1)
            if m is None: break
            e = m
        p = np.concatenate(chain); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
        if s[-1] < 12: continue
        t = np.linspace(0, s[-1], max(3, int(s[-1] / STEP) + 1)); x, y, z = (np.interp(t, s, p[:, q]) for q in range(3)); step = t[1]; w = lambda v: 2 * int(v / step / 2) + 1; pad = w(HOLE); Z = np.pad(z, pad, mode='edge')
        new = grey_closing(Z, w(HOLE)); fill = new - Z; new = np.where(fill > 0, new, Z); cut = new - grey_opening(new, w(HUMP)); d = fill - cut; bad = np.zeros(len(d), bool); a_ = 0   # only what is really a hole or a hump, not the gentle waves of a road
        while a_ < len(d):
            if abs(d[a_]) < .05: a_ += 1; continue
            b_ = a_
            while b_ < len(d) and abs(d[b_]) >= .05: b_ += 1
            bad[a_:b_] = np.abs(d[a_:b_]).max() > LEAST; a_ = b_
        d = np.where(bad, d, 0)
        if bad.any(): h = gaussian_filter1d(Z + d, 5 / step); near = gaussian_filter1d(bad.astype(float), 5 / step); d = np.where(near > .02, h - Z, 0)
        d = d[pad:-pad]; count += int((np.abs(d) > .3).sum()); X.append(np.c_[x, y, z]); D.append(d); k = int(np.abs(d).argmax()); worst.append((abs(d[k]), round(x[k]), round(y[k]), round(float(z[k]), 1), round(float(d[k]), 1)))
    X, D = np.concatenate(X), np.concatenate(D); tree = cKDTree(X * (1, 1, 3))
    def shift(p, reach=16.):   # by how much a place moves: as the nearest lane at its height, half as important as nearness
        far, k = tree.query(p * (1, 1, 3), k=4, distance_upper_bound=reach); ok = np.isfinite(far); w = np.where(ok, 1 / (far + .5) ** 2, 0); return (np.where(ok, D[np.minimum(k, len(D) - 1)], 0) * w).sum(1) / np.maximum(w.sum(1), 1e-9)
    moved = 0
    for k, (decks, lanes, rows) in T.items():
        i, j = map(int, k.split('_')); at = np.array([i * 1000, j * 1000, 0.])
        for line in [r for _, rings in decks for r in rings] + [l for _, l in lanes] + [[h] for h, _ in rows]:
            if not line: continue
            row = len(line[0]) == 6; p = np.array([[q[0], q[1], q[3] if row else q[2]] for q in line], float) / 10 + at; m = shift(p, 25. if row else 16.)
            for q, v in zip(line, m):
                v = int(round(v * 10))
                if v: q[3 if row else 2] = max(0, q[3 if row else 2] + v); moved += 1
    return moved, count * STEP / 1000, worst


if __name__ == '__main__':
    file = f'{sys.argv[1]}/bridges.json'; B = json.load(open(file)); T = {}
    for k, v in B['tiles'].items():
        raw = zlib.decompress(base64.b64decode(v), -15); T[k] = read(raw); assert write(*T[k]) == raw, k
    worst, most = [], [0, 0]
    for _ in range(5):   # a filled hole can show the next one
        moved, long, w = once(T); worst += w; most = [max(most[0], moved), max(most[1], long)]
        if moved < 100: break
    for k, t in T.items(): raw = write(*t); c = zlib.compressobj(9, zlib.DEFLATED, -15); B['tiles'][k] = base64.b64encode(c.compress(raw) + c.flush()).decode()
    json.dump(B, open(file, 'w'), separators=(',', ':'), ensure_ascii=False); seen = []
    for v, x, y, z, d in sorted(worst, reverse=True):
        if v > 1 and all(np.hypot(x - a, y - b) > 90 for a, b in seen): seen.append((x, y)); print(f'[{x}, {y}] at {z} m: {d:+} m')
    print(most[0], 'corners moved,', most[1], 'km of lanes')
