#!/usr/bin/env python3
"""Puts the road of a bridge with two floors under its elevated line: the laser scan saw the tracks of the 7 train from above and only here and there the road below, so the road jumped up and down by six metres.

usage: python3 tools/bridges/double.py site/data      after dips.py; a second run changes nothing

ROADS holds the height of the road along its middle, read off the lowest places of the scan's own outline (to about half a metre); outline, lanes and columns within the given distance get it. Lanes and decks that cross below stay.
"""
import base64
import json
import math
import sys
import zlib

from dips import read, write

ROADS = [   # half the width, then [x, y, height] along the middle of the road
    (22, [(9112, 2850, 4.2), (9190, 2885, 5.4), (9244, 2913, 6.3), (9285, 2934, 8.5), (9366, 2976, 10.2), (9450, 3020, 9.9), (9480, 3036, 9.0), (9502, 3048, 8.2), (9526, 3062, 5.2), (9542, 3071, 4.0)]),   # Roosevelt Avenue over the Flushing River
    (25, [(1322, 1795, 1.2), (1265, 1850, 3.2), (1206, 1925, 3.0), (1160, 1980, 4.6), (1146, 2002, 4.0), (1120, 2035, 2.8), (1104, 2043, 2.2)])]   # Queens Boulevard over the Sunnyside Yards

site = sys.argv[1]; file = json.load(open(f'{site}/bridges.json')); moved = 0


def height(x, y, wide, line, way=None):
    """The road's height at a place, or None if the place (or the way of a lane there) doesn't belong to it."""
    best = (1e9, 0)
    for (ax, ay, ah), (bx, by, bh) in zip(line, line[1:]):
        u, v = bx - ax, by - ay; l = math.hypot(u, v); t = ((x - ax) * u + (y - ay) * v) / l / l; k = min(1, max(0, t)); off = math.hypot(ax + u * k - x, ay + v * k - y)
        if way and abs(way[0] * u + way[1] * v) < .8 * l * math.hypot(*way): continue
        best = min(best, (off, ah + (bh - ah) * k))
    return best[1] if best[0] <= wide else None


for wide, line in ROADS:
    X, Y = [p[0] for p in line], [p[1] for p in line]
    for i in range(int(min(X) // 1000), int(max(X) // 1000) + 1):
        for j in range(int(min(Y) // 1000), int(max(Y) // 1000) + 1):
            key = f'{i}_{j}'
            if key not in file['tiles']: continue
            decks, lanes, rows = read(zlib.decompress(base64.b64decode(file['tiles'][key]), -15)); was = moved; at = lambda q: (i * 1000 + q[0] / 10, j * 1000 + q[1] / 10)
            for _, rings in decks:
                H = [[height(*at(q), wide, line) for q in r] for r in rings]
                if sum(h is not None for h in H[0]) < .8 * len(H[0]): continue   # another road, below
                for r, hs in zip(rings, H):
                    for q, h in zip(r, hs):
                        if h is not None and q[2] != round(h * 10): q[2] = round(h * 10); moved += 1
            for _, l in lanes:
                for k, q in enumerate(l):
                    a, b = l[max(0, k - 1)], l[min(len(l) - 1, k + 1)]; h = height(*at(q), wide, line, (b[0] - a[0], b[1] - a[1])) if a is not b else None
                    if h is not None and q[2] != round(h * 10): q[2] = round(h * 10); moved += 1
            for q, _ in rows:
                h = height(*at(q), wide, line)
                if h is not None and q[3] > round(h * 10): q[3] = round(h * 10); moved += 1
            if moved > was: z = zlib.compressobj(9, zlib.DEFLATED, -15); file['tiles'][key] = base64.b64encode(z.compress(write(decks, lanes, rows)) + z.flush()).decode()
if moved: json.dump(file, open(f'{site}/bridges.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(moved, 'heights of roads under an elevated line set')
