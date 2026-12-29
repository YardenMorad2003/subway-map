"""Takes forests of tall thin boxes off the roofs: where a roof on the map is not quite the one that the laser saw (a floor more, a park with trees on it), on_roofs.py cut the difference into dozens of pillars.

usage: python3 tools/shapes/columns.py site/data      on_roofs.py calls it at its end; safe to run again

A pillar is higher than 5 m and more than 1.6 times as high as it is thin. One to three on a building are chimneys and lifts and stay; from four on they all go, with what stands on them. More than ten water tanks on one roof are trees: then everything up to 10 m wide goes.
Both numbers are by eye, from pictures of forty such roofs. Works on site/data/d/ and, for the drawn buildings, on site/data/tops.json, where a building is not named: there pillars count as a forest if four stand within 20 m on the same height.
"""
import glob
import json
import sys

import numpy as np
from scipy.spatial import cKDTree

from on_roofs import STACKED, one, packed, signed, unpack, unzip


def pillars(w, d, h): return (d > 0) & (h > 5) & (h > 1.6 * np.minimum(w, d))


def plain(raw):
    """A square of d/, and how many things went."""
    D = unpack(raw); T = D['T']; on, w, d, h = T[0], T[3] / 2.5, T[4] / 2.5, T[6] / 10; n = len(h); of = np.repeat(np.arange(D['B']), D['many'])
    tall = pillars(w, d, h); tanks = np.bincount(of[d == 0], minlength=D['B']); gone = tall & (np.bincount(of[tall], minlength=D['B'])[of] > 3) | (tanks[of] > 10) & (np.where(d > 0, np.minimum(w, d), 0) < 10)
    if not gone.any(): return raw, 0
    lead = np.maximum.accumulate(np.where(on != STACKED, np.arange(n), 0)); gone |= gone[lead]; keep = ~gone; many = np.bincount(of[keep], minlength=D['B']); head = D['head'].copy(); head[5] = keep.sum(); at = 28 + 3 * D['B']; b = [t[keep] for t in T]
    return head.astype('<u4').tobytes() + raw[28:at] + many.astype(np.uint8).tobytes() + raw[at + D['B']:D['before']] + one(b[0]) + signed(b[1]) + signed(b[2]) + b''.join(one(v) for v in b[3:7]) + raw[D['after']:], int(gone.sum())


def drawn(raw):
    """The same for a square of tops.json, whose rows have 13 bytes."""
    n = int(np.frombuffer(raw[:4], '<u4')[0])
    if not n: return raw, 0
    b = np.frombuffer(raw[4:], np.uint8).reshape(-1, n); z, x, y = (b[k].astype(int) | b[k + 1].astype(int) << 8 for k in (0, 2, 4)); w, d, h = b[6] / 2.5, b[7] / 2.5, b[9] / 10; tall = np.flatnonzero(pillars(w, d, h)); gone = np.zeros(n, bool)
    if len(tall) < 4: return raw, 0
    p = np.c_[x[tall], y[tall], z[tall] * 20] / 10; near = cKDTree(p).query_ball_point(p, 20); gone[tall[[len(q) > 3 for q in near]]] = True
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
        print(n, 'pillars and trees taken off the roofs of', name, 'buildings, in', squares, 'squares')


if __name__ == '__main__': clean(sys.argv[1])
