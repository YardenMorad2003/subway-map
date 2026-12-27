"""Packs the signs for the map: site/data/s.

usage: python3 tools/signs/pack.py site/data      after names.py and tools/walls/colours.py

Writes s/{X}_{Y}.json, each 6 x 6 squares of 2 km: {"i_j": bytes, deflated, in base64}, and s/index.json: "files", and "colours", [board, letters] each. The bytes of a square with n signs, where numbers of
two bytes are stored as all their low bytes, then all their high bytes:
  uint32 n   [n] x, y: 2 bytes each, 0.1 m from the square's corner   [n] middle height, 0.1 m, or 2 m for letters over 2 m   [n] the way it faces, 256ths of a turn from east
  [n] width, 0.2 m   [n] height of a letter, 0.05 m   [n] colour; the same for board and letters means no board   [n] bytes of text   all texts, UTF-8

looks.json next to this file has the colours: real ones for well-known chains, made up to suit the kind of shop for all others. It also has the names on well-known places, by hand: the building (its city
number, and where it is), the way the name faces in degrees from east, its foot in metres, or from the roof if it is text, and whether it stands alone, without the names the lists have there, which are
mostly food stands. The signs on roofs and towers were still there according to what we found in December 2026.
"""
import base64
import glob
import hashlib
import json
import os
import re
import sys
import zlib

import numpy as np
import pandas as pd

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('walls', 'icons')]
from naip import RAW
from scene import CELL, SHAPES, walls
from where import onto
BLOCK, SMALL, LARGE = 6, .95, 1.7; HERE = os.path.dirname(os.path.abspath(__file__)); LOOKS = json.load(open(HERE + '/looks.json')); KIND = {k: a for a, v in LOOKS['kinds'].items() for k in v}; COLOURS = []


def colour(pair):
    if tuple(pair) not in COLOURS: COLOURS.append(tuple(pair))
    return COLOURS.index(tuple(pair))


def choose(text, kind):
    for chain, pair in LOOKS['chains'].items():
        if re.search(chain, text, re.I): return colour(pair)
    own = LOOKS['own'][KIND.get(kind, 'shop')]; return colour(own[int(hashlib.md5((text + kind).encode()).hexdigest(), 16) % len(own)])


def famous(f, bins, at, high):
    """Where a well-known name goes: on the longest of the foremost walls that face the right way at its height."""
    b = np.flatnonzero(bins == f['bin']); b = b[np.hypot(*(at[b] - f['at']).T).argmin()]; E = walls(*(int(v) for v in at[b] // CELL)); own = E['building'] == b; v = np.array([np.cos(np.radians(f['faces'])), np.sin(np.radians(f['faces']))]); top, size = high[b], f['size']; roof = isinstance(f['foot'], str)
    foot = top + float(f['foot']) if roof else f['foot']; middle = (E['a'] + E['b']) / 2; k = np.flatnonzero(own & (E['N'] @ v > .8) & (E['foot'] <= min(foot, top - 2) + size * .3) & (E['top'] >= min(foot, top - 3) - 1)); e = k[(middle[k] @ v + E['l'][k] * .3).argmax()]; N, p = E['N'][e], middle[e]
    if roof:   # in the middle of the upper part
        q = own & (E['top'] >= min(foot, top - 3) - 1) & (E['foot'] <= min(foot, top) + 1); s = np.array([-N[1], N[0]]); w = E['a'][q] @ s; p = s * (w.min() + w.max()) / 2 + N * (middle[k] @ N).max()
    return dict(x=p[0], y=p[1], nx=N[0], ny=N[1], w=min(f['wide'], max(len(f['text']) * size * .95, 3)), text=f['text'], building=b, colour=colour([f['board'] or f['letters'], f['letters']]), size=size, z=foot + size / 2)


one = lambda v: np.clip(np.round(np.asarray(v, float)), 0, 255).astype(np.uint8).tobytes()
def two(v): v = np.clip(np.round(np.asarray(v, float)), 0, 65535).astype(np.uint16); return (v & 255).astype(np.uint8).tobytes() + (v >> 8).astype(np.uint8).tobytes()


if __name__ == '__main__':
    site = sys.argv[1]; Z = pd.read_pickle(RAW + '/signs/names.pkl'); foot, corner, high, at = (np.load(f'{SHAPES}/tidy_{k}.npy') for k in ('foot', 'roof_at', 'top', 'at')); high = np.maximum.reduceat(high, corner[:-1]); bins = np.where(foot >= 0, pd.read_pickle(RAW + '/foot.pkl').bin.astype(str).values[np.maximum(foot, 0)], '')
    palette, look = np.array(json.load(open(site + '/looks.json'))['palette']), np.load(f'{SHAPES}/looks.npy'); bright = palette[look[Z.building, 1], :3] @ [.3, .59, .11]; Z['size'] = np.where(Z.big, LARGE, SMALL); Z['z'] = np.where(Z.big, np.minimum(7.2, Z.top - 1.4), np.minimum(3.95, Z.top - .9))
    Z['colour'] = [colour(['2b2723'] * 2 if l > 135 else ['f6f1e2'] * 2) if big else choose(t, k) for t, k, big, l in zip(Z.text, Z.kind, Z.big, bright)]   # large names have no board: dark letters on light walls
    known = [famous(f, bins, at, high) for f in LOOKS['famous']]; Z = Z[~Z.building.isin([k['building'] for k, f in zip(known, LOOKS['famous']) if f['alone']]) & ~Z.text.str.contains('Guggenheim')]; Z = pd.concat([Z, pd.DataFrame(known)], ignore_index=True); blocks = {}
    if os.path.exists(site + '/icons.json'): Z['x'], Z['y'] = onto(site, Z.x, Z.y, Z.z, Z.nx, Z.ny)
    for (i, j), g in Z.groupby([(Z.x // CELL).astype(int), (Z.y // CELL).astype(int)]):
        g = g.assign(part=(g.x % CELL) // 250 * 8 + (g.y % CELL) // 250).sort_values(['part', 'x']); text = [t.encode() for t in g.text]; size = np.round(g['size'] * 20) / 20
        b = np.uint32(len(g)).tobytes() + two((g.x - i * CELL) * 10) + two((g.y - j * CELL) * 10) + one(np.where(size > 2, g.z / 2, g.z * 10)) + one(np.round(np.arctan2(g.ny, g.nx) * 128 / np.pi) % 256) + one(g.w * 5) + one(size * 20) + one(g.colour) + one([len(t) for t in text]) + b''.join(text)
        z = zlib.compressobj(9, zlib.DEFLATED, -15); blocks.setdefault(f'{i // BLOCK}_{j // BLOCK}', {})[f'{i}_{j}'] = base64.b64encode(z.compress(b) + z.flush()).decode()
    os.makedirs(site + '/s', exist_ok=True)
    for f in glob.glob(site + '/s/*.json'): os.remove(f)
    for k, v in blocks.items(): json.dump(v, open(f'{site}/s/{k}.json', 'w'), separators=(',', ':'))
    json.dump(dict(colours=COLOURS, files=sorted(blocks)), open(site + '/s/index.json', 'w'), separators=(',', ':')); print(len(Z), 'signs in', len(blocks), 'files,', sum(os.path.getsize(f) for f in glob.glob(site + '/s/*')) // 1000, 'KB')
