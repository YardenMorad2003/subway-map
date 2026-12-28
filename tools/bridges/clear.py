#!/usr/bin/env python3
"""Takes the boxes that stood for the towers of the great bridges out of the buildings, because bridge-shapes.js draws the towers now.

usage: python3 tools/bridges/clear.py site/data      (run it again after tools/shapes/pack.py or tools/tight.py; what is cleared already is left alone)

A building stays in its list, so that nothing else has to be packed anew, but all its corners fall on one point.
"""
import base64
import json
import math
import os
import sys
import zlib

import numpy as np

HIGH, NEAR = 60, 60   # metres: only what is as high as a tower, and starts this close to the middle of one
KEEP = {92}           # the tram's tower beside the Queensboro Bridge


def pack(b): z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return base64.b64encode(z.compress(bytes(b)) + z.flush()).decode()
def unpack(s): return bytearray(zlib.decompress(base64.b64decode(s), -15))
def two(b, at, n): a = np.frombuffer(b, np.uint8, 2 * n, at).astype(np.int64); return a[:n] | a[n:] << 8
def signed(b, at, n): v = two(b, at, n); return np.where(v & 1, -(v + 1 >> 1), v >> 1)
def nought(b, at, n, i): b[at + i] = 0; b[at + n + i] = 0


def tower(x, y, h, cell, towers): return h > HIGH and round(h) not in KEEP and any(math.hypot(cell[0] * 2000 + x - a, cell[1] * 2000 + y - c) < NEAR for a, c in towers)


def real(b, cell, towers):
    """A square of d/, see tools/shapes/pack.py."""
    B, R, C = np.frombuffer(b, '<u4', 3).tolist(); roofs = np.frombuffer(b, np.uint8, B, 28); at = 28 + 5 * B; n = two(b, at, R); top = two(b, at + 2 * R, R); X = at + 5 * R; Y = X + 2 * C; dx, dy = signed(b, X, C), signed(b, Y, C); r = c = x = y = done = 0
    for k in range(B):
        x += dx[c]; y += dy[c]; e = r + int(roofs[k]); end = c + int(n[r:e].sum())
        if tower(x / 10, y / 10, top[r:e].max() / 10, cell, towers) and (dx[c + 1:end].any() or dy[c + 1:end].any()):
            for i in range(c + 1, end): nought(b, X, C, i); nought(b, Y, C, i)
            done += 1
        r, c = e, end
    return done


def boxes(b, cell, towers):
    """A square of f/ or m/, see tools/tight.py."""
    n, m, c = np.frombuffer(b, '<u4', 3).tolist(); x, y = (np.cumsum(signed(b, 12 + 2 * n * k, n)) / 16384 * 2000 for k in (0, 1)); w = 12 + 4 * n; done = 0
    for k in range(n):
        if tower(x[k], y[k], b[w + 3 * n + k] / 4, cell, towers) and b[w + k] + b[w + n + k]: b[w + k] = b[w + n + k] = 0; done += 1
    s = w + 4 * n; many = np.frombuffer(b, np.uint8, m, s).copy(); high = two(b, s + m, m); x, y = (np.cumsum(signed(b, s + 3 * m + 2 * m * k, m)) * .25 + 1000 for k in (0, 1)); X = s + 7 * m; at = 0
    for k in range(m):
        e = at + int(many[k]) - 1
        if tower(x[k], y[k], high[k] / 10, cell, towers) and any(b[X + q * c + i] for q in range(4) for i in range(at, e)):
            for i in range(at, e): nought(b, X, c, i); nought(b, X + 2 * c, c, i)
            done += 1
        at = e
    return done


if __name__ == '__main__':
    site = sys.argv[1]; towers = [(b['at'][0] + b['way'][0] * t[0], b['at'][1] + b['way'][1] * t[0]) for b in json.load(open(f'{site}/bridges.json'))['great'] for t in b.get('towers') or []]
    for kind, side, work in (('d', 3, real), ('f', 12, boxes), ('m', 6, boxes)):
        files = {}
        for x, y in towers:
            for i in {math.floor((x + q) / 2000) for q in (-NEAR, NEAR)}:
                for j in {math.floor((y + q) / 2000) for q in (-NEAR, NEAR)}: files.setdefault(f'{site}/{kind}/{i // side}_{j // side}.json', set()).add((i, j))
        for f, cells in files.items():
            if not os.path.exists(f): continue
            data = json.load(open(f)); done = 0
            for cell in cells:
                k = f'{cell[0]}_{cell[1]}'
                if k in data: b = unpack(data[k]); n = work(b, cell, towers); done += n; data[k] = pack(b) if n else data[k]
            if done: json.dump(data, open(f, 'w'), separators=(',', ':')); print(f, done)
