"""Lift houses, stair houses and large machines on the flat roofs of new buildings, which the laser scan of 2017 can't know.

usage: python3 tools/shapes/new_roofs.py site/data      after on_roofs.py (which rewrites what stands on roofs) and since2014.py, before tools/roofs/settle.py; needs numpy and shapely; safe to run again: a building that has something on its roof is left alone

new_roofs.json: {building number: [x, y, half width, half depth, turn in radians, height], ...}, metres. Buildings that the city's list dates 2017 or later, 11 m and higher, whose roofs were bare on the map.
Read off the city's photo of spring 2024: something that throws a shadow on the roof, where it is and how wide. Guessed: its depth, where the photo doesn't show its far edge, and its height, from the length of a shadow that often is cut short (2.4 to 4.5 m).
How sure: tried on 360 buildings of 2015 and 2016, where the scan can be asked, 4 of 10 boxes lay on something that the scan has, against 1 of 10 by chance, and it found a fifth of what is there; many of the others are plain to see in the photo but were built after the scan.
After that small, thin and very large ones were dropped (45 m2 at most); in 40 roofs looked at by eye about three boxes in four sat on something real. So some are a parapet or a change of the roof's colour, and many real ones are missing. Buildings younger than the photo stay bare here (site/js/roof-crowd.js makes something up on large ones).
"""
import json
import os
import sys

import numpy as np
import shapely
import shapely.affinity

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE] + [os.path.join(HERE, '..', d) for d in ('icons', 'windows', 'photo', '')]
from missing import CELL, Square


def box(x, y, w, d, a): return shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-w, -d, w, d), a, (0, 0), use_radians=True), x, y)


def main(site):
    files, put, bare = {}, 0, 0
    for l in json.load(open(f'{HERE}/new_roofs.json')).values(): i, j = int(l[0][0] // CELL), int(l[0][1] // CELL); files.setdefault(f'{i // 3}_{j // 3}', {}).setdefault((i, j), []).append(l)
    for name, squares in files.items():
        f = f'{site}/d/{name}.json'; d = json.load(open(f)); near = {(i + a, j + b) for i, j in squares for a in (-1, 0, 1) for b in (-1, 0, 1)}; more = {}
        for s in near:   # a house belongs to the square of its first corner, which may be the next one
            k = f'{s[0]}_{s[1]}'
            if k not in d: continue
            q = Square(d[k]); S, of = q.shapes(np.array(s) * CELL); flat = (q.kind[q.n > 2] & 7) == 0; top = q.top[q.n > 2] / 10; tree = shapely.STRtree(S); lead = np.flatnonzero(q.n > 2) - q.lead[of]; new = {}
            for l in (l for t, ls in squares.items() if abs(t[0] - s[0]) < 2 and abs(t[1] - s[1]) < 2 for l in ls):
                B = [box(*b[:5]) for b in l]
                for b, g in zip(l, B):
                    on = [r for r in tree.query(g.centroid, 'within') if flat[r] and top[r] > 8]
                    if not on: continue
                    r = max(on, key=lambda r: top[r])
                    if q.many[of[r]] or lead[r] > 254 or shapely.area(shapely.intersection(S[r].buffer(-.3), g)) < .9 * g.area: continue
                    new.setdefault(of[r], []).append((lead[r], *np.round((np.array(b[:2]) - np.array(s) * CELL) * 10 - q.start[of[r]]).astype(int), round(b[2] * 5), round(b[3] * 5), round(b[4] / np.pi * 256) % 256, round(b[5] * 10)))
            if not new: continue
            T = q.things.reshape(9, -1); at = np.r_[0, np.cumsum(q.many)]; z = lambda v: -2 * v - 1 if v < 0 else 2 * v; parts = []
            for b in range(len(q.many)):
                if b in new: parts.append(np.array([[o, z(x) & 255, z(y) & 255, z(x) >> 8, z(y) >> 8, w, e, t, h] for o, x, y, w, e, t, h in new[b]]).T[[0, 1, 3, 2, 4, 5, 6, 7, 8]]); q.many[b] = len(new[b]); put += len(new[b]); bare += 1
                elif q.many[b]: parts.append(T[:, at[b]:at[b + 1]])
            q.things = np.concatenate(parts, 1).ravel(); more[k] = q.text()
        if more: d.update(more); json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(put, 'lift houses and machines on the roofs of', bare, 'new buildings')


if __name__ == '__main__': main(sys.argv[1])
