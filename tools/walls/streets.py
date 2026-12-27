"""Which walls look onto a street, and which one.

usage: python3 tools/walls/streets.py      after shapes/roofs.py; needs the city's street centrelines (NYC Open Data, inkn-q76z) in $PHOTO_WORK/walls/streets*.csv

Writes shapes/fronts/{i}_{j}.npy: for every corner of roofs.py the street its wall looks onto, a row of names.npy next to it, or -1. A wall does when it stands on the ground, faces a street less than
42 m away and no other building is in between.
"""
import glob
import os
from concurrent.futures import ProcessPoolExecutor

import cv2
import numba as nb
import numpy as np
import pandas as pd
import shapely

from naip import KX, KY, W
from scene import CELL, SHAPES, walls


@nb.njit(cache=True)
def clear(M, a, b, out):
    for i in range(len(a)):
        l = np.hypot(b[i, 0] - a[i, 0], b[i, 1] - a[i, 1]); out[i] = True
        for k in range(int(l) + 1):
            t = (1.5 + k) / max(l, 1.5)
            if t >= 1: break
            x, y = int(a[i, 0] + (b[i, 0] - a[i, 0]) * t), int(a[i, 1] + (b[i, 1] - a[i, 1]) * t)
            if 0 <= x < M.shape[1] and 0 <= y < M.shape[0] and M[y, x]: out[i] = False; break


def one(cell):
    i, j = cell; E = walls(i, j); M = np.zeros((CELL + 200, CELL + 200), np.uint8); corner = np.array(cell) * CELL - 100.; out = np.full(len(E['a']), -1, np.int32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            e = walls(i + a, j + b)
            if e is None: continue
            p = np.round((e['xy'] - corner) * 16).astype(np.int32)
            for r in np.flatnonzero(e['high'] > 4):
                q = p[e['at'][r]:e['at'][r + 1]]
                if q.max() >= 0 and q.min() <= len(M) * 16: cv2.fillPoly(M, [q], 1, shift=4)
    g = np.flatnonzero((E['foot'] == 0) & (E['l'] > 1.5) & (E['top'] > 4)); middle = shapely.points((E['a'][g] + E['b'][g]) / 2 + E['N'][g] * .6); a, s = TREE.query(middle, predicate='dwithin', distance=42)
    line = shapely.get_coordinates(shapely.shortest_line(middle[a], LINES[s])).reshape(-1, 4); v = line[:, 2:] - line[:, :2]; l = np.hypot(*v.T); facing = (v * E['N'][g[a]]).sum(1) / np.maximum(l, .1); ok = (facing > .6) & (l > 2); a, s, line, l, facing = a[ok], s[ok], line[ok], l[ok], facing[ok]
    free = np.zeros(len(a), bool); clear(M, line[:, :2] - corner, line[:, 2:] - corner, free); a, s, l, facing = a[free], s[free], l[free], facing[free]; o = np.lexsort((l / np.maximum(facing, .3) ** 1.5, a)); first, k = np.unique(a[o], return_index=True); out[g[first]] = s[o][k]
    np.save(f'{SHAPES}/fronts/{i}_{j}.npy', out); return len(g), len(first)


d = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(f'{W}/streets*.csv'))]); d = d[d.rw_type.isin(['1', '8', '10', '13'])]   # streets, not bridges, tunnels, ramps or paths
LINES = shapely.transform(shapely.from_wkt(d.the_geom.values), lambda c: np.c_[(c[:, 0] + 73.95) * KX, (c[:, 1] - 40.73) * KY]); TREE = shapely.STRtree(LINES)

if __name__ == '__main__':
    os.makedirs(f'{SHAPES}/fronts', exist_ok=True); np.save(f'{SHAPES}/fronts/names.npy', d.full_street_name.fillna('').values.astype(str)); cells = [tuple(int(v) for v in os.path.basename(f)[:-4].split('_')) for f in glob.glob(f'{SHAPES}/cells/*.npz')]
    with ProcessPoolExecutor(4) as pool: print('%d walls on the ground, %d of them on a street' % tuple(np.sum(list(pool.map(one, cells)), 0)))
