#!/usr/bin/env python3
"""Takes the holes and humps out of the roadways of bridges and raised highways: where the laser scan has cars, a swing span under repair or a second road below, a deck fell by ten metres and rose again within a few car lengths, and Broadway Bridge had waves.

usage: python3 tools/bridges/dips.py site/data      after join.py, then tracks.py and lifts.mjs again; a second run changes next to nothing

Along every lane, over the squares' borders too, whatever dips below both of its sides within 90 m is filled up to the lower one, and whatever rises above both within 60 m is cut down; steps at the ends of ramps stay. What was changed is then rounded off over 15 m. Over up to 300 m of water a road runs in one even curve from bank to bank, as the bridges over the Harlem River do; the scan had waves of two metres there. The outline of the deck, its walls and its columns follow the nearest lane at their height.
The outline is then put level with the lanes on it, and of columns higher than 30 m every second row goes. Made up, therefore: the height of these places. Real roads have no such steps, but how high they lie there nobody measured.
"""
import base64
import json
import sys
import zlib

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d, grey_closing, grey_opening
from scipy.spatial import cKDTree

STEP, HOLE, HUMP, LEAST, SPAN, SPIKE, TALL = 3., 90., 60., .5, 300., 50., 4.   # metres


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


def once(T, land):
    """Goes over all lanes once: how many corners moved, how many km of lanes, and by how much where."""
    L = []   # every lane: its square, its number there, its corners in metres
    for k, (_, lanes, _) in T.items():
        i, j = map(int, k.split('_')); L += [(k, m, np.array(l, float) / 10 + (i * 1000, j * 1000, 0)) for m, (_, l) in enumerate(lanes)]
    L = [l for l in L if len(l[2]) > 1]; ends = np.array([p for l in L for p in (l[2][0], l[2][-1])]); out = np.array([v / max(np.hypot(*v), 1e-6) for l in L for v in ((l[2][0] - l[2][1])[:2], (l[2][-1] - l[2][-2])[:2])]); mate = {}   # the squares' borders and every crossing cut the lanes; who goes on where
    for a, b in cKDTree(ends * (1, 1, .4)).query_pairs(1.):
        if a // 2 != b // 2: mate.setdefault(a, []).append(b); mate.setdefault(b, []).append(a)
    ahead = lambda e: max(((-out[e] @ out[x], x) for x in mate.get(e, [])), default=(0, None))   # where two roads cross on two levels, the plan joins their corners: the road goes on straight ahead
    def on(e):   # the lane that goes on at this end, as its other end
        c, m = ahead(e); return m if c > .9 and ahead(m)[1] == e else None
    done, X, D, count, worst, own = set(), [], [], 0, [], {}
    for a in range(len(L)):
        if a in done: continue
        e, seen = 2 * a, {a}   # back to where the road begins
        while (m := on(e)) is not None and m // 2 not in seen: e = m ^ 1; seen.add(m // 2)
        chain = []
        while e // 2 not in done:
            done.add(e // 2); chain.append(e); m = on(e ^ 1)
            if m is None: break
            e = m
        p = np.concatenate([L[e // 2][2][::1 if e % 2 == 0 else -1] for e in chain]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
        if s[-1] < 12: continue
        t = np.linspace(0, s[-1], max(3, int(s[-1] / STEP) + 1)); x, y, z = (np.interp(t, s, p[:, q]) for q in range(3)); step = t[1]; w = lambda v: 2 * int(v / step / 2) + 1; pad = w(HOLE); Z = np.pad(z, pad, mode='edge')
        low = np.minimum(Z, grey_opening(Z, w(SPIKE))); Z1 = np.where(Z - low > TALL, low, Z)   # first the spikes, or the hole between two of them would be filled
        new = grey_closing(Z1, w(HOLE)); fill = new - Z1; new = np.where(fill > 0, new, Z1); cut = new - grey_opening(new, w(HUMP)); d = Z1 - Z + fill - cut; bad = np.zeros(len(d), bool); a_ = 0   # only what is really a hole or a hump, not the gentle waves of a road
        while a_ < len(d):
            if abs(d[a_]) < .05: a_ += 1; continue
            b_ = a_
            while b_ < len(d) and abs(d[b_]) >= .05: b_ += 1
            bad[a_:b_] = np.abs(d[a_:b_]).max() > LEAST; a_ = b_
        d = np.where(bad, d, 0)
        if bad.any(): h = gaussian_filter1d(Z + d, 5 / step); near = gaussian_filter1d(bad.astype(float), 5 / step); d = np.where(near > .02, h - Z, 0)
        d = d[pad:-pad]; wet = np.ones(len(x), bool); wet[land.query(shapely.points(x, y), predicate='intersects')[0]] = False
        for a_, b_ in np.flatnonzero(np.diff(np.r_[0, wet.astype(int), 0])).reshape(-1, 2):
            a_, b_ = max(a_ - 2, 0), min(b_ + 2, len(x)); u = np.linspace(0, 1, b_ - a_); h = (z + d)[a_:b_]; line = h[0] + (h[-1] - h[0]) * u; arc = u * (1 - u)
            if a_ > 4 and b_ < len(x) - 4 and 40 < (b_ - a_) * step < SPAN and abs(h[-1] - h[0]) < 4 and np.abs(r := line + arc * max(0, (arc * (h - line)).sum() / (arc * arc).sum()) - h).max() > .25: d[a_:b_] += r
        count += int((np.abs(d) > .3).sum()); X.append(np.c_[x, y, z]); D.append(d); k = int(np.abs(d).argmax()); worst.append((abs(d[k]), round(x[k]), round(y[k]), round(float(z[k]), 1), round(float(d[k]), 1))); v = np.interp(s, t, d); at = 0
        for e in chain: n = len(L[e // 2][2]); own[L[e // 2][:2]] = v[at:at + n][::1 if e % 2 == 0 else -1]; at += n
    X, D = np.concatenate(X), np.concatenate(D); tree = cKDTree(X * (1, 1, 3))
    def shift(p, reach=16.):   # by how much a place moves: as the nearest lane at its height, half as important as nearness
        far, k = tree.query(p * (1, 1, 3), k=4, distance_upper_bound=reach); ok = np.isfinite(far); w = np.where(ok, 1 / (far + .5) ** 2, 0); return (np.where(ok, D[np.minimum(k, len(D) - 1)], 0) * w).sum(1) / np.maximum(w.sum(1), 1e-9)
    moved = 0
    for k, (decks, lanes, rows) in T.items():
        i, j = map(int, k.split('_')); at = np.array([i * 1000, j * 1000, 0.])
        for m, line in [(None, r) for _, rings in decks for r in rings] + [(m, l) for m, (_, l) in enumerate(lanes)] + [(None, [h]) for h, _ in rows]:
            if not line: continue
            row = len(line[0]) == 6; p = np.array([[q[0], q[1], q[3] if row else q[2]] for q in line], float) / 10 + at; move = own.get((k, m), np.zeros(len(p))) if m is not None else shift(p, 25. if row else 16.)
            for q, v in zip(line, move):
                v = int(round(v * 10))
                if v: q[3 if row else 2] = max(0, q[3 if row else 2] + v); moved += 1
    return moved, count * STEP / 1000, worst


def edges(T):
    """The outline of a deck lies as high as the lanes on it, where the scan had it off by more than half a metre (bushes, water below the edge, a second road)."""
    moved = 0; P = []
    for k, (_, lanes, _) in T.items():
        i, j = map(int, k.split('_'))
        for _, l in lanes:
            p = np.array(l, float) / 10 + (i * 1000, j * 1000, 0); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))] if len(p) > 1 else [0]
            if s[-1] > 3: t = np.linspace(0, s[-1], int(s[-1] / STEP) + 2); P.append(np.c_[[np.interp(t, s, p[:, q]) for q in range(3)]].T)
    A = np.concatenate(P); who = np.repeat(np.arange(len(P)), [len(p) for p in P]); pts = shapely.points(A[:, :2]); tree = shapely.STRtree(pts)
    for k, (decks, _, _) in T.items():
        i, j = map(int, k.split('_'))
        for _, rings in decks:
            R = [np.array(r, float)[:, :3] / 10 + (i * 1000, j * 1000, 0) for r in rings if len(r) > 2]
            if not R: continue
            g = shapely.make_valid(shapely.Polygon(R[0][:, :2], [r[:, :2] for r in R[1:]])); near = tree.query(g.buffer(15), predicate='intersects')
            if not len(near): continue
            inside = shapely.intersects(g.buffer(.5), pts[near]); ids, n = np.unique(who[near], return_inverse=True); mine = np.bincount(n, inside) > .6 * np.bincount(n); q = near[mine[n] & inside]   # the lanes that run along it, not those that cross it
            if not len(q): continue
            t = cKDTree(A[q] * (1, 1, 2))
            for r in rings:
                if len(r) < 3: continue
                p = np.array(r, float)[:, :3] / 10 + (i * 1000, j * 1000, 0); far, m = t.query(p * (1, 1, 2)); z = A[q[m], 2]; flat = np.hypot(*(p - A[q[m]])[:, :2].T)
                for v, a, b, f in zip(r, p[:, 2], z, flat):
                    if f < 16 and .5 < abs(a - b) < 6: v[2] = max(0, int(round(b * 10))); moved += 1
    return moved


def thin(T):
    """Columns higher than 30 m stand twice as far apart: every 23 m they made a curtain under the ramps of the George Washington Bridge."""
    R = sorted((i * 1000 + h[0] / 10, j * 1000 + h[1] / 10, h[2] / 128 * np.pi, k, m) for k, (_, _, rows) in T.items() for i, j in [map(int, k.split('_'))] for m, (h, _) in enumerate(rows) if h[3] > 300); kept, out = [], {}
    for x, y, a, k, m in R:
        u = np.array([np.cos(a), np.sin(a)]); near = False
        for x1, y1, a1 in kept[::-1][:400]:
            d = np.array([x - x1, y - y1])
            if np.hypot(*d) < 32 and abs(np.sin(a - a1)) < .35 and min(abs(d @ u), abs(d @ (-u[1], u[0]))) < 5 and np.hypot(*d) > 8: near = True; break
        if near: out.setdefault(k, set()).add(m)
        else: kept.append((x, y, a))
    for k, gone in out.items(): T[k][2][:] = [r for m, r in enumerate(T[k][2]) if m not in gone]
    return sum(map(len, out.values())), len(R)


if __name__ == '__main__':
    file = f'{sys.argv[1]}/bridges.json'; B = json.load(open(file)); T = {}
    for k, v in B['tiles'].items():
        raw = zlib.decompress(base64.b64decode(v), -15); T[k] = read(raw); assert write(*T[k]) == raw, k
    rings = lambda p: [np.cumsum(np.asarray(r, float).reshape(-1, 2), axis=0) / 10 for r in (p if isinstance(p[0], list) else [p])]; land = shapely.STRtree(shapely.make_valid(np.array([shapely.Polygon(r[0], [h for h in r[1:] if len(h) > 2]) for r in map(rings, json.load(open(f'{sys.argv[1]}/base.json'))['land']) if len(r[0]) > 2], object)))
    worst, most = [], [0, 0]
    for _ in range(5):   # a filled hole can show the next one
        moved, long, w = once(T, land); worst += w; most = [max(most[0], moved), max(most[1], long)]
        if moved < 100: break
    print(edges(T), 'corners of decks put level with their lanes;', '%d of %d rows of tall columns taken out' % thin(T))
    for k, t in T.items(): raw = write(*t); c = zlib.compressobj(9, zlib.DEFLATED, -15); B['tiles'][k] = base64.b64encode(c.compress(raw) + c.flush()).decode()
    json.dump(B, open(file, 'w'), separators=(',', ':'), ensure_ascii=False); seen = []
    for v, x, y, z, d in sorted(worst, reverse=True):
        if v > 1 and all(np.hypot(x - a, y - b) > 90 for a, b in seen): seen.append((x, y)); print(f'[{x}, {y}] at {z} m: {d:+} m')
    print(most[0], 'corners moved,', most[1], 'km of lanes')
