#!/usr/bin/env python3
"""Packs what the city's lists know about the ground for the photo seen from the air: site/data/y/, painted into the photo by site/js/ground-paint.js (computers only).

usage: python3 tools/opendata/ground.py WORK site/data      (after check.py and photo.py pools; a few seconds)

site/data/y/{i // 3}_{j // 3}.json = {"i_j": the base64 of deflated bytes} for squares of 2000 m. The bytes are whole numbers, one byte for every 7 bits, the sign last. For each of the square's 16 tiles of 500 m (from the
south-west, eastwards): how many shapes; for each its kind, a number of its own, how many rings, and for each ring its number of corners and the corners, in 10 cm from the tile's corner, each as a step from the one before (the count begins anew with every tile).
Kinds: 0 a pool in the ground, 1 a round one that stands on it, 2 a parking lot (shown in the city's photo of 2024, because the cars drawn in the lots are the ones of that photo), 3 a bed of a community garden (the number is its crop), 4 the ground of a garden.
"""
import base64, collections, json, os, pickle, sys, zlib

import numpy as np, shapely

CELL, TILE = 2000, 500; POOL, ROUND, LOT, BED, PLOT = range(5)


def number(out, v):
    v = int(v); v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)


def lost(old, new):
    """Is there no pool any more in 2024? Its inside is then earth or lawn like the 2 m around it. (Grey and alike is no sign: most covers are.)"""
    d, r, g, b = new; return d > 0 and (d < 14 and r > b * 1.16 or d < 15 and old[0] < 15 and g > r * 1.02 and g > b * 1.12)


def pools(work):
    """The pools that are still there, those of a circle's shape as circles."""
    l = pickle.load(open(work + '/checked.pkl', 'rb'))['swimming-pools']; seen = np.load(work + '/pools.npy') if os.path.exists(work + '/pools.npy') else None; gone = 0
    for n, (g, _) in enumerate(l):
        if seen is not None and lost(*seen[n]): gone += 1; continue
        c, r = shapely.get_coordinates(g.centroid)[0], np.sqrt(g.area / np.pi); far = np.hypot(*(shapely.get_coordinates(g.exterior) - c).T)
        if r < 5.6 and far.max() < r * 1.09 and 4 * np.pi * g.area / g.length ** 2 > .94: a = np.arange(12) * np.pi / 6; yield ROUND, n & 63, shapely.Polygon(c + r * 1.012 * np.c_[np.cos(a), np.sin(a)])
        else: yield POOL, n & 63, g.simplify(.18)
    print(gone, 'pools are earth or lawn in the photo of 2024')


def lots(work):
    for n, (g, _) in enumerate(pickle.load(open(work + '/checked.pkl', 'rb'))['parking-lots']): yield LOT, 0, shapely.make_valid(g.simplify(.35))


def main(work, site):
    tiles = collections.defaultdict(list); count = collections.Counter()
    for make in (lots, pools):   # holes run the other way round than outlines, as the painter fills by winding
        for kind, own, g in make(work):
            count[kind] += 1; wide = 1.2 if kind in (POOL, ROUND) else 0; x0, y0, x1, y1 = g.bounds
            for i in range(int((x0 - wide) // TILE), int((x1 + wide) // TILE) + 1):
                for j in range(int((y0 - wide) // TILE), int((y1 + wide) // TILE) + 1):
                    q = g if kind in (POOL, ROUND) or g.within(shapely.box(i * TILE, j * TILE, i * TILE + TILE, j * TILE + TILE)) else shapely.clip_by_rect(g, i * TILE - 2, j * TILE - 2, i * TILE + TILE + 2, j * TILE + TILE + 2)   # a pool whole: its rim must not run along the edge of a tile
                    tiles[i, j] += [(kind, own, p) for p in shapely.get_parts(shapely.get_parts(q)) if p.geom_type == 'Polygon' and p.area > 4]
    squares = collections.defaultdict(dict)
    for i, j in sorted({(a // 4, b // 4) for a, b in tiles}):
        out = bytearray()
        for t in range(16):
            a, b = i * 4 + t % 4, j * 4 + t // 4; l = tiles.get((a, b), []); number(out, len(l)); at = np.zeros(2, int)
            for kind, own, g in sorted(l, key=lambda s: (s[0], int(s[2].centroid.x // 60), s[2].centroid.y)):
                rings = [shapely.get_coordinates(r)[:-1] for r in shapely.get_rings(g)]; rings = [r for k, r in enumerate(rings) if not k or shapely.Polygon(r).area > 6]; number(out, kind); number(out, own); number(out, len(rings))
                rings = [r if shapely.is_ccw(shapely.LinearRing(r)) == (k == 0) else r[::-1] for k, r in enumerate(rings)]
                for r in rings:
                    number(out, len(r))
                    for p in np.round((r - (a * TILE, b * TILE)) * 10).astype(int): number(out, p[0] - at[0]); number(out, p[1] - at[1]); at = p
        z = zlib.compressobj(9, zlib.DEFLATED, -15); squares[i // 3, j // 3][f'{i}_{j}'] = base64.b64encode(z.compress(bytes(out)) + z.flush()).decode()
    os.makedirs(site + '/y', exist_ok=True); size = 0
    for (i, j) in {(int(k.split('_')[0]) // 3, int(k.split('_')[1]) // 3) for k in json.load(open(site + '/p/index.json'))[0]} | set(squares): text = json.dumps(squares.get((i, j), {}), separators=(',', ':')); size += len(text); open(f'{site}/y/{i}_{j}.json', 'w').write(text)   # also an empty one wherever the city's photo is asked for, so that nobody asks in vain
    print(dict(count), 'in', len(squares), 'files,', round(size / 1e3), 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
