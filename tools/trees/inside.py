#!/usr/bin/env python3
"""Takes the trees out of site/data/t/ whose trunk stands in a building, a metre or more behind its wall: the land cover is some years older than many buildings, and the taller ones looked through the roofs.

usage: python3 tools/trees/inside.py site/data      (needs numpy; after the buildings and tools/trees/canopy.py, and before tools/roofs/riverside.py, whose trees do stand on a roof; safe to run again; about two minutes on four cores)"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'roofs'), os.path.join(HERE, '..')]
from common import CELL, Roofs  # noqa: E402
from tight import felled, trees  # noqa: E402

SITE, SIDE = sys.argv[1], 2000; roofs = None


def start(): global roofs; roofs = Roofs(SITE)


def tile(name):
    all_ = json.load(open(f'{SITE}/t/{name}')); count = 0
    for k, v in all_.items():
        i, j = map(int, k.split('_')); a, b, kind = felled(v); X, Y = i * SIDE + a * SIDE / 4096, j * SIDE + b * SIDE / 4096; c = np.floor(np.stack([X, Y]) / CELL).astype(int); stay = np.ones(len(a), bool)
        for ci, cj in np.unique(c, axis=1).T:
            on = np.flatnonzero((c[0] == ci) & (c[1] == cj)); x, y = X[on] - ci * CELL, Y[on] - cj * CELL
            own, fit = roofs.square(int(ci), int(cj)) if roofs.raw(int(ci), int(cj)) else (None, None)
            if own is None: continue
            inside = np.ones(len(on), bool)
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                r = own[np.clip(((y + dy) * 2).astype(int), 0, CELL * 2 - 1), np.clip(((x + dx) * 2).astype(int), 0, CELL * 2 - 1)]; inside &= (fit[r, 0] != 0) & (fit[r, 0] + fit[r, 1] * x + fit[r, 2] * y > 2.5)
            stay[on[inside]] = False
        if not stay.all(): count += int((~stay).sum()); all_[k] = trees(a[stay], b[stay], kind[stay])
    if count: json.dump(all_, open(f'{SITE}/t/{name}', 'w'), separators=(',', ':'))
    return count


if __name__ == '__main__':
    with Pool(4, start) as p: print(sum(p.map(tile, sorted(os.listdir(f'{SITE}/t')), 1)), 'trees left the buildings')
