"""Writes the colours of walls into site/data/d/, whatever else has changed those files since.

usage: python3 tools/walls/put.py TABLE site/data       TABLE comes from again.py; safe to run again, and needed again after tools/shapes/pack.py

known.json comes last: houses of Ladies' Mile and Madison Square North whose front the city's landmark reports (LP-1609, LP-2097) describe, and 80 Clarkson Street (limestone, New York YIMBY 2025), by a place inside them, [x, y, front, side or null, address], colours that take the nearest place of their kind in the palette.
A table with a `palette` of its own replaces the one of looks.json, place by place (see again() in again.py): the numbers in d/, tall.json and the rest stay good.
Two bytes for each building, both a place in the palette of looks.json: its sides and back, and its street front. Buildings the table doesn't know keep theirs.
"""
import base64, glob, json, os, sys, zlib

import numpy as np
import shapely
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'windows'))
from facts import CELL, houses
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'photo'))
import looks as K

def known(palette, cells):
    """Places of known.json by square: {(i, j): [(point, front, side)]}, colours as their numbers in the palette."""
    out = {}; P = np.array(palette, float); lab = K.lab(P[:, :3]); at = {}
    def near(c):
        if c not in at: k = np.flatnonzero(P[:, 3] == int(c[7:])); at[c] = int(k[((lab[k] - K.lab(np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)]], float))) ** 2).sum(1).argmin()])
        return at[c]
    for x, y, front, side, _ in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'known.json'))): out.setdefault((int(x // cells), int(y // cells)), []).append((shapely.Point(x, y), near(front), near(side) if side else None))
    return out


if __name__ == '__main__':
    table, site = sys.argv[1:3]; T = np.load(table); newer = next((f for f in (table.replace('.npz', '-8.npz'), table.replace('.npz', '-7.npz'), table.replace('.npz', '-6.npz'), table.replace('.npz', '-5.npz')) if os.path.exists(f)), '')   # -6: -5 with the tones seen in the 1980s tax photos (tax_learn.py); -7: the same with dark brick a step lighter (lift.py before tax_learn.py); -8: four more colours of siding for guessed houses (siding.py)
    if 'palette' not in T and newer: T = np.load(newer); print('taking', newer)   # a table with a palette of its own means nothing to earlier versions of this file, so it lies beside the old one
    tree = cKDTree(np.c_[T['x'], T['y']]); side, front = T['side'], T['front']
    if 'palette' in T: d = json.load(open(f'{site}/looks.json')); n = min(len(d['palette']), len(T['palette'])); assert n >= 251 and [p[3] for p in d['palette']][:n] == T['palette'][:n, 3].tolist(), 'the kinds of the palette have changed'; d['palette'] = T['palette'].tolist(); d['true'] = 1; json.dump(d, open(f'{site}/looks.json', 'w'), separators=(',', ':'))   # a table may add colours at the end (siding.py), up to 255
    told = known(json.load(open(f'{site}/looks.json'))['palette'], CELL); total = new = by_report = 0
    for f in sorted(glob.glob(f'{site}/d/*.json')):
        d = json.load(open(f)); changed = False
        for k, v in d.items():
            i, j = map(int, k.split('_')); b = np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8).copy(); h, rings = houses(b); B = len(h['x']); total += B
            gap, at = tree.query(np.c_[h['x'] + i * CELL * 10, h['y'] + j * CELL * 10], distance_upper_bound=5); q = np.flatnonzero(np.isfinite(gap))
            if not len(q) and (i, j) not in told: continue
            b[28 + B + q], b[28 + 2 * B + q] = side[at[q]], front[at[q]]; new += len(q)
            for at_, f_, s_ in told.get((i, j), ()):
                n = next((n for n in range(B) if len(rings[n]) > 2 and h['high'][n] > 5 and shapely.make_valid(shapely.Polygon(rings[n] / 10 + (i * CELL, j * CELL))).contains(at_)), None)
                if n is not None: b[28 + 2 * B + n] = f_; b[28 + B + n] = b[28 + B + n] if s_ is None else s_; by_report += 1
            z = zlib.compressobj(9, zlib.DEFLATED, -15); d[k] = base64.b64encode(z.compress(b.tobytes()) + z.flush()).decode(); changed = True
        if changed: json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(new, 'of', total, 'buildings;', by_report, 'after the landmark reports')
