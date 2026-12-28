"""Writes each building's style into site/data/d/, whatever else has changed those files since.

usage: python3 tools/windows/put.py TABLE site/data       TABLE comes from styles.py; safe to run again, and needed again after tools/shapes/pack.py

Added at the end of a square's bytes (tools/shapes/pack.py describes the rest), and the last number of the header becomes R + 1:
  [B] style, its place in the list of site/js/wall-styles.js, 127 if unknown; + 128 for a house in a row        [R] for those, in order: the number their row shares, 0 to 31
"""
import base64, glob, json, os, sys, zlib

import numpy as np
from scipy.spatial import cKDTree

from facts import CELL, houses

if __name__ == '__main__':
    table, site = sys.argv[1:3]; T = np.load(table); tree = cKDTree(np.c_[T['x'], T['y']]); style, row = T['style'], T['row'].astype(np.int64); before = after = unknown = total = 0
    for f in sorted(glob.glob(f'{site}/d/*.json')):
        d = json.load(open(f)); before += os.path.getsize(f)
        for k, v in d.items():
            i, j = map(int, k.split('_')); b = np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8); head = np.frombuffer(b[:28].tobytes(), '<u4').copy(); h = houses(b)[0]; B = int(head[0])
            had, rows = np.full(B, 127), np.zeros(B, np.int64)   # styles from before: they stay for houses that the table lacks, such as those of tools/shapes/missing.py
            if head[6]: R = int(head[6]) - 1; old, b = b[len(b) - B - R:], b[:len(b) - B - R]; had = old[:B] & 127; rows[old[:B] > 127] = old[B:].astype(np.int64) + 1
            gap, at = tree.query(np.c_[h['x'] + i * CELL * 10, h['y'] + j * CELL * 10], distance_upper_bound=15); found = np.isfinite(gap); at = np.where(found, at, 0); r = np.where(found, row[at], rows); own = np.where(found, row[at] * 2654435761 % 2 ** 32 >> 27, rows - 1)[r > 0]; s = np.where(found, style[at], had); head[6] = len(own) + 1; unknown += int((s == 127).sum()); total += B
            out = head.astype('<u4').tobytes() + b[28:].tobytes() + (s + 128 * (r > 0)).astype(np.uint8).tobytes() + own.astype(np.uint8).tobytes(); z = zlib.compressobj(9, zlib.DEFLATED, -15); d[k] = base64.b64encode(z.compress(out) + z.flush()).decode()
        json.dump(d, open(f, 'w'), separators=(',', ':')); after += os.path.getsize(f)
    print(total, 'buildings,', unknown, 'without a style;', before >> 10, 'KB before,', after >> 10, 'KB now')
