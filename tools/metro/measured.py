"""Gives the houses around the city, in New Jersey and in Nassau County, the heights of a laser scan.

usage: python3 tools/metro/measured.py site/data       (after buildings.py and tools/tight.py, before tools/icons/build.py; a few seconds, can be repeated, needs no network)

Most heights that buildings.py finds there are a guess after the size of the house or its number of floors. measured-nj.npz holds what the government's scans show instead (USGS 3DEP, public domain, at usgs-lidar-public.s3.amazonaws.com:
USGS_Lidar_Point_Cloud_NJ_SdL5_2014_LAS_2015 near the Hudson, NJ_NW6Co_2017 west of Newark and in Paterson, USGS_LPC_NY_LongIsland_Z18_2014_LAS_2015 for Nassau): the middle of all hits on the roof above the ground around the
house, which for a pitched roof is the middle of its slope, as low-houses.js wants it. The nearest towns were measured first; further out the old heights stay. Only houses that were off by more than a metre are in it.
Left alone: a house that the scan shows much lower than a map that calls it four floors or more (it may have been built since), one that the scan doesn't show, and a small one that comes out far too tall (a tree or a cliff).
measured-north.npz does the same for southern Westchester (NY_FEMAR2_Central_B1_2018: Yonkers, New Rochelle, White Plains), Stamford (CT_Statewide_B1_2016), Nassau's west (Mineola, Hempstead) and Paterson.
The order of the houses stays, so everything that counts them (roofs, colours) still fits.
"""
import base64
import glob
import json
import os
import sys
import zlib

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); TIGHT = os.path.dirname(HERE)
sys.path.insert(0, TIGHT)
from tight import pack, unpack   # noqa: E402


def back(v): v = v.astype(np.int64); return np.where(v & 1, -(v + 1) // 2, v // 2)


def square(text):
    """Bytes of a square, middles of its houses in metres, heights in metres, and where the heights stand in the bytes."""
    b = np.frombuffer(unpack(text), np.uint8).copy(); n, m, r = (int(q) for q in np.frombuffer(b[:12].tobytes(), '<u4')); two = lambda at, k: b[at:at + k].astype(np.int64) | b[at + k:at + 2 * k].astype(np.int64) << 8
    x, y = (np.cumsum(back(two(12 + 2 * n * k, n))) * 2000 / 16384 for k in (0, 1)); box = 12 + 7 * n; at = 12 + 8 * n; c = b[at:at + m].astype(np.int64); tall = at + m; at = tall + 2 * m
    fx, fy = np.cumsum(back(two(at, m))), np.cumsum(back(two(at + 2 * m, m))); rx, ry = back(two(at + 4 * m, r)), back(two(at + 4 * m + 2 * r, r)); mid = np.zeros((m, 2)); k = 0
    for i in range(m): q = int(c[i]) - 1; mid[i] = (fx[i] + np.cumsum(rx[k:k + q]).sum() / (q + 1), fy[i] + np.cumsum(ry[k:k + q]).sum() / (q + 1)); k += q
    return b, np.r_[np.c_[x, y], mid * .25 + 1000], np.r_[b[box:box + n] * .25, two(tall, m) / 10], n, m, box, tall


if __name__ == '__main__':
    site = sys.argv[1]; d = [np.load(f'{HERE}/measured-{n}.npz') for n in ('nj', 'north')]; d = {k: np.concatenate([q[k] for q in d]) for k in d[0]}; at, was, now = np.c_[d['x'], d['y']] / 10, d['was'] / 20, d['now'] / 20; tree = cKDTree(at); lo, hi = at.min(0) - 2000, at.max(0) + 2000
    for kind in 'mf':
        done = 0
        for f in sorted(glob.glob(f'{site}/{kind}/*.json')):
            cells = json.load(open(f)); new = 0
            for k, text in cells.items():
                i, j = map(int, k.split('_'))
                if not isinstance(text, str) or not (lo[0] <= i * 2000 <= hi[0] and lo[1] <= j * 2000 <= hi[1]): continue
                b, mid, high, n, m, box, tall = square(text)
                if not n + m: continue
                far, q = tree.query(mid + (i * 2000, j * 2000)); hit = np.flatnonzero((far < .6) & (np.abs(high - was[np.minimum(q, len(was) - 1)]) < .3))
                if not len(hit): continue
                for h in hit:
                    z = now[q[h]]
                    if h < n: b[box + h] = np.clip(round(z * 4), 4, 255)
                    else: v = int(round(z * 10)); b[tall + h - n], b[tall + m + h - n] = v & 255, v >> 8
                cells[k] = pack(b.tobytes()); new += len(hit)
            if new: json.dump(cells, open(f, 'w'), separators=(',', ':')); done += new
        print(done, f'houses of {kind}/ got their measured height')
