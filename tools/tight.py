"""Rewrites the houses outside the city (site/data/m/ and f/) and the trees (t/) in about three quarters of the space.

usage: python3 tools/tight.py site/data      (needs numpy; run it after tools/metro and tools/photo, files that are done already are left alone)

Each square becomes the base64 of deflated bytes. Neighbours in the list are neighbours on the ground, so that only small steps have to be stored; all numbers go in columns, low bytes first.
Houses: number of boxes, of other shapes and of their corners (4 bytes each); steps in x and y in units of 2000 / 16384 m (sign in the last bit), half width, half depth, steps in the turn, height.
Then the other shapes, sorted by their first corner: number of corners (one byte), height in dm, x and y of the first corner (steps from the shape before) and of the others (steps from corner to corner), in units of 25 cm.
Trees: steps in x and y in units of 2000 / 4096 m, then the byte for size and kind; where crowns are measured (tools/trees/crowns.py) two more bytes for them, and up to four empty ones and their number, so that the length tells one from the other. trees.js shuffles them, because any first part of its list has to be an even sample.
"""
import base64
import glob
import json
import sys
import zlib

import numpy as np

two = lambda v: (v & 255).astype(np.uint8).tobytes() + (v >> 8).astype(np.uint8).tobytes()
signed = lambda v: np.where(v >= 0, 2 * v, -2 * v - 1)
steps = lambda v: signed(np.diff(v, prepend=0)).astype(np.int64)


def pack(b): z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return base64.b64encode(z.compress(b) + z.flush()).decode()
def unpack(s): return zlib.decompress(base64.b64decode(s), -15)


def order(x, y):
    """Along a curve that keeps neighbours together."""
    k = np.zeros(len(x), np.int64)
    for i in range(16): k |= ((x >> i) & 1) << (2 * i) | ((y >> i) & 1) << (2 * i + 1)
    return np.argsort(k, kind='stable')


def houses(cell):
    b = np.frombuffer(base64.b64decode(cell[0]), np.uint8).reshape(-1, 8).astype(np.int64); x, y = (np.clip(np.round((b[:, i] | b[:, i + 1] << 8) / 65535 * 16384), 0, 16383).astype(np.int64) for i in (0, 2)); o = order(x, y)
    r = np.frombuffer(base64.b64decode(cell[1]), '<i2').astype(np.int64); at, shapes = 0, []
    while at < len(r): n = int(r[at + 1]); c = r[at + 2:at + 2 + 2 * n].reshape(-1, 2); at += 2 + 2 * n; shapes += [(int(r[at - 2 - 2 * n]) & 65535, c)] if n < 256 else []
    first = np.array([c[0] for _, c in shapes], np.int64).reshape(-1, 2); p = order(first[:, 0] + 32768 >> 0, first[:, 1] + 32768); shapes = [shapes[i] for i in p]; first = first[p]
    rest = np.concatenate([np.diff(c, axis=0) for _, c in shapes]) if shapes else np.zeros((0, 2), np.int64)
    return pack(np.array([len(b), len(shapes), len(rest)], '<u4').tobytes() + two(steps(x[o])) + two(steps(y[o])) + b[o, 4].astype(np.uint8).tobytes() + b[o, 5].astype(np.uint8).tobytes() + (np.diff(b[o, 6], prepend=0) & 255).astype(np.uint8).tobytes() + b[o, 7].astype(np.uint8).tobytes()
                + bytes(len(c) for _, c in shapes) + two(np.array([h for h, _ in shapes], np.int64)) + two(steps(first[:, 0])) + two(steps(first[:, 1])) + two(signed(rest[:, 0]).astype(np.int64)) + two(signed(rest[:, 1]).astype(np.int64)))


def trees(x, y, kind):
    """`kind`: size step, kind and place in the lowest byte, what is measured of the crown in the two above it (0: nothing)."""
    o = order(x, y); kind = np.asarray(kind)[o].astype(np.int64); b = two(steps(x[o])) + two(steps(y[o])) + (kind & 255).astype(np.uint8).tobytes()
    if (kind >> 8).any(): b += two(kind >> 8); spare = (2 - len(b)) % 5; b += bytes(spare) + bytes([spare])
    return pack(b)


def felled(text):
    """x, y and kind of a square's trees again."""
    b = np.frombuffer(unpack(text), np.uint8); new = len(b) % 5 == 3; n = (len(b) - 1 - int(b[-1])) // 7 if new else len(b) // 5; back = lambda k: np.cumsum((lambda v: np.where(v & 1, -(v + 1) // 2, v // 2))(b[n * k:n * (k + 1)].astype(np.int64) | b[n * (k + 1):n * (k + 2)].astype(np.int64) << 8)); return back(0), back(2), b[n * 4:n * 5].astype(np.int64) | (b[n * 5:n * 6].astype(np.int64) << 8 | b[n * 6:n * 7].astype(np.int64) << 16 if new else 0)


HIGH = np.array([2.57, 3.22, 2.82, 3.35, 2.76, 2.67, 3.45, 2.23])   # how high the top of each kind is, in half crowns, on 1.2 m of trunk: table in site/js/trees-near.js
WIDE = np.array([1.18, 1.12, .80, .60, 1.2, .98, .7, 1.02])   # and half its width
SIZES = 1.05 + 4.05 * np.linspace(0, 1, 16) + 4.9 * np.linspace(0, 1, 16) ** 3   # half crowns in metres at the 16 steps


def other(kind, sort):
    """The same trees as another kind; where they are measured they stay as high and wide as they are."""
    kind = np.asarray(kind, np.int64); was = kind >> 4 & 7; big = SIZES[kind & 15] * HIGH[was] / HIGH[sort]; step = np.abs(SIZES - big[..., None]).argmin(-1); wide = np.clip(np.round((kind >> 8 & 15) + np.log(HIGH[sort] / HIGH[was] * WIDE[was] / WIDE[sort]) / np.log(1.1)), 1, 15).astype(np.int64)
    return np.where(kind >> 8 & 15, kind & ~0xfff | kind & 128 | wide << 8 | sort << 4 | step, kind & ~127 | sort << 4 | kind & 15)


def loose(text): b = np.frombuffer(base64.b64decode(text), np.uint8).reshape(-1, 4).astype(np.int64); return b[:, 0] | (b[:, 1] & 15) << 8, b[:, 1] >> 4 | b[:, 2] << 4, b[:, 3]


if __name__ == '__main__':
    site = sys.argv[1]; index = json.load(open(f'{site}/index.json')); tight = set(index.get('tight', []))
    for kind in 'mft':
        if kind in tight: continue
        was = now = 0
        for f in glob.glob(f'{site}/{kind}/*.json'):
            text = open(f).read(); v = {k: trees(*loose(c)) if kind == 't' else houses(c) for k, c in json.loads(text).items()}; new = json.dumps(v, separators=(',', ':')); open(f, 'w').write(new); was += len(text); now += len(new)
        tight.add(kind); print(kind, was // 1000, 'KB, now', now // 1000)
    index['tight'] = sorted(tight); json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':'))
