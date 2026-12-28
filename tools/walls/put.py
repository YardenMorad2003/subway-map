"""Writes the colours of walls into site/data/d/, whatever else has changed those files since.

usage: python3 tools/walls/put.py TABLE site/data       TABLE comes from again.py; safe to run again, and needed again after tools/shapes/pack.py

Two bytes for each building, both a place in the palette of looks.json: its sides and back, and its street front. Buildings the table doesn't know keep theirs.
"""
import base64, glob, json, os, sys, zlib

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'windows'))
from facts import CELL, houses

if __name__ == '__main__':
    table, site = sys.argv[1:3]; T = np.load(table); tree = cKDTree(np.c_[T['x'], T['y']]); side, front = T['side'], T['front']; total = new = 0
    for f in sorted(glob.glob(f'{site}/d/*.json')):
        d = json.load(open(f)); changed = False
        for k, v in d.items():
            i, j = map(int, k.split('_')); b = np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8).copy(); h = houses(b)[0]; B = len(h['x']); total += B
            gap, at = tree.query(np.c_[h['x'] + i * CELL * 10, h['y'] + j * CELL * 10], distance_upper_bound=5); q = np.flatnonzero(np.isfinite(gap))
            if not len(q): continue
            b[28 + B + q], b[28 + 2 * B + q] = side[at[q]], front[at[q]]; new += len(q); z = zlib.compressobj(9, zlib.DEFLATED, -15); d[k] = base64.b64encode(z.compress(b.tobytes()) + z.flush()).decode(); changed = True
        if changed: json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(new, 'of', total, 'buildings')
