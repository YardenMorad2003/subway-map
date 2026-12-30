"""Moves the signs in site/data/s/ onto the walls of buildings that tools/icons has drawn since, and drops those that hang in the air, there and beside plain houses. The names themselves are not touched.

usage: python3 tools/signs/move.py site/data      after tools/icons/clear.py; needs numpy, shapely and pandas; safe to run again
"""
import base64
import glob
import json
import os
import sys
import zlib

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../icons', HERE + '/../windows', HERE + '/..']
from facts import houses
from tight import pack, two, unpack
from where import onto, outlines

CELL, CLOSE, REACH = 2000, 1.2, 9.
# Signs with a place of their own: text, near which place to look for it, where it goes and how high its feet are, in metres. The middle of a wall is not always free.
PLACED = [('Domino', -1480, -1724, -1484.7, -1737.3, 54), ('Sugar', -1480, -1724, -1484.7, -1737.3, 46)]
# metres: a sign this close to a wall belongs to it; one that hangs in the air may move this far


def signs(b):
    """The columns of one square, as readSigns() in shapes.js reads them."""
    n = int(np.frombuffer(b[:4].tobytes(), '<u4')[0]); c = b[4:4 + 10 * n].reshape(10, n).astype(np.int64); ends = 4 + 10 * n + np.cumsum(c[9]); return dict(x=c[0] | c[1] << 8, y=c[2] | c[3] << 8, rest=c[4:], text=[b[e - l:e].tobytes() for e, l in zip(ends, c[9])])


def packed(s, keep): return pack(np.uint32(keep.sum()).tobytes() + two(s['x'][keep]) + two(s['y'][keep]) + s['rest'][:, keep].astype(np.uint8).tobytes() + b''.join(t for t, k in zip(s['text'], keep) if k))


def walls(site, cells, marks):
    """The outlines of all houses in those squares."""
    out = [shapely.boundary(marks)]
    for f in glob.glob(f'{site}/d/*.json'):
        for k, v in json.load(open(f)).items():
            if k not in cells: continue
            at = np.array(list(map(int, k.split('_')))) * CELL; _, rings = houses(np.frombuffer(unpack(v), np.uint8), True); out.append(np.array([shapely.LinearRing(r / 10 + at) for r in rings if len(r) > 2], object))
    for m in json.load(open(f'{site}/landmarks.json')): v = (np.reshape(m['v'], (-1, 3))[:, :2] + (m['x'], m['y'])) / 10; t = v[np.reshape(m['i'], (-1, 3))]; out.append(shapely.linestrings(np.concatenate([t, t[:, :1]], 1)))
    more = HERE + '/../grounds/gone.json'; out.append(np.array([shapely.LinearRing(r) for r in json.load(open(more))] if os.path.exists(more) else [], object))   # houses in parks that tools/grounds draws
    return shapely.STRtree(np.concatenate([np.atleast_1d(o) for o in out]))


def back(tree, x, y, nx, ny, reach):
    """For a sign beside plain houses: the nearest wall straight behind it, or before it if it hangs inside a house. How far to go along the way it looks, nan where there is none."""
    out = np.full(len(x), np.nan)
    for k in range(len(x)):
        a = np.array([x[k], y[k]]); n = np.array([nx[k], ny[k]]); rings = tree.geometries[tree.query(shapely.Point(a).buffer(reach))]
        way = 1 if any(shapely.contains_xy(shapely.Polygon(r), *a) for r in rings if r.geom_type == 'LinearRing') else -1; hits = shapely.get_coordinates(shapely.intersection(shapely.LineString([a, a + n * way * reach]), rings))
        if len(hits): out[k] = way * np.hypot(*(hits - a).T).min()
    return out


if __name__ == '__main__':
    site = sys.argv[1]; marks = outlines(site); near = shapely.STRtree(marks); files = {f: json.load(open(f)) for f in glob.glob(f'{site}/s/*.json') if not f.endswith('index.json')}; all_ = [(f, k, signs(np.frombuffer(unpack(v), np.uint8))) for f, d in files.items() for k, v in d.items()]
    n = [len(s['x']) for *_, s in all_]; at = np.repeat([list(map(int, k.split('_'))) for _, k, _ in all_], n, 0) * CELL; x, y = (np.concatenate([s[a] for *_, s in all_]) / 10 + at[:, q] for q, a in enumerate('xy'))
    rest = np.concatenate([s['rest'] for *_, s in all_], 1); size, turn = rest[3], rest[1] * np.pi / 128; z = rest[0] * np.where(size > 40, 2., .1); nx, ny = np.cos(turn), np.sin(turn)
    X, Y = x.copy(), y.copy(); X, Y = onto(site, X, Y, z, nx, ny); p = shapely.points(X, Y); by = np.zeros(len(p), bool); by[near.query(p, 'dwithin', 14)[0]] = True; by &= z < 40   # only near drawn buildings; what hangs high up on a crown was placed by hand
    tree = walls(site, {f'{int(a)}_{int(b)}' for a, b in np.unique(np.c_[x[by], y[by]] // CELL, axis=0)}, marks); k = np.flatnonzero(by); held = np.zeros(len(k), bool); held[tree.query(p[k], 'dwithin', CLOSE)[0]] = True; loose = k[~held]
    gone = np.zeros(len(x), bool); text = [t.decode() for *_, s in all_ for t in s['text']]
    for t, a, b, px, py, up in PLACED:
        for i in [i for i, q in enumerate(text) if q == t and np.hypot(x[i] - a, y[i] - b) < 40]: X[i], Y[i], loose = px, py, loose[loose != i]; rest[0, i] = round(up / (2 if size[i] > 40 else .1))
    if len(loose):
        lx, ly = onto(site, X[loose], Y[loose], z[loose], nx[loose], ny[loose], REACH, REACH); found = np.hypot(lx - X[loose], ly - Y[loose]) > .3; X[loose[found]], Y[loose[found]] = lx[found], ly[found]
        inside = shapely.contains(shapely.union_all(marks[np.unique(near.query(p[loose], 'dwithin', 14)[1])]), p[loose]); gone[loose[~found]] = True; print(found.sum(), 'more moved further,', (~found).sum(), 'dropped, of them', (inside & ~found).sum(), 'inside a building')
    rest_ = np.flatnonzero(~by & (z < 40)); all_walls = walls(site, {f'{int(a)}_{int(b)}' for a, b in np.unique(np.c_[x, y] // CELL, axis=0)}, marks); held = np.zeros(len(rest_), bool); held[all_walls.query(shapely.points(X[rest_], Y[rest_]), 'dwithin', CLOSE)[0]] = True; loose = rest_[~held]   # and those beside plain houses, some of which are gone or changed
    step = back(all_walls, X[loose], Y[loose], nx[loose], ny[loose], REACH); there = ~np.isnan(step); X[loose[there]] += nx[loose[there]] * step[there]; Y[loose[there]] += ny[loose[there]] * step[there]; gone[loose[~there]] = True; print(there.sum(), 'signs beside plain houses put back on a wall,', (~there).sum(), 'dropped')
    start = 0
    for f, k, s in all_:
        c = slice(start, start + len(s['x'])); start = c.stop; o = np.array(list(map(int, k.split('_')))) * CELL; new = [np.clip(np.round((v[c] - o[q]) * 10), 0, 65535).astype(np.int64) for q, v in enumerate((X, Y))]
        gone[c] |= (new[0] > CELL * 10) | (new[1] > CELL * 10) | (new[0] < 0) | (new[1] < 0)   # moved out of its square
        if gone[c].any() or (new[0] != s['x']).any() or (new[1] != s['y']).any() or (rest[0, c] != s['rest'][0]).any(): s['x'], s['y'] = new; s['rest'][0] = rest[0, c]; files[f][k] = packed(s, ~gone[c])
    for f, d in files.items(): json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(len(x), 'signs before,', int((~gone).sum()), 'now')
