"""Gives houses that stand there as one block, pulled up to their highest point, the wings, steps and courtyards they really have.

usage: python3 tools/shapes/steps.py site/data                          after tools/shapes/heights.py and before close.py; needs numpy, shapely, pandas and node; safe to run again
       python3 tools/shapes/steps.py site/data LIST.json                measures the houses of the list and adds them to steps.json; needs what tools/icons/scan_tops.py needs
LIST: [[x, y, height], ...], a point on the roof in map metres and the height the map has.

The city's 3-D model of 2014 gives most houses their steps. Those it lacks, or knows as the house before, only have the outline on the ground and one height, that of the highest roof. steps.json has a row for each house that is measured:
the point on its roof, the height the map had, middle and turn, and the flat parts of its roof with their heights, as mass.py of tools/icons finds them in the city's laser scan of 2017 (to about half a metre; heights less than 3 m apart are one, and parts under 25 to 90 m2 go to their
neighbour). Listed are houses with a flat roof
and clearly lower wings or yards that the city's list doesn't have as built since the scan: a sloping roof would come out as stairs. The house keeps its colours, its kind of windows and which walls look onto a street.
Rows with "eye" are nine towers younger than the scan. Their towers, wings and yards were read by eye off the city's photo of 2024, to a metre or two; the top is the city's height, those of the lower parts are guesses. For 80 Clarkson Street, still a pit in
that photo, only the two towers of 137 and 122 m, which one stands on West Street and the limestone are known (New York YIMBY, 2025); where exactly they stand, their steps and the base are made up.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../icons']
import clear
from missing import CELL, TALL, WIDE, Square, far, ring

FILE = HERE + '/steps.json'; STEP = .3


def parts(row):
    """[(height, polygon in map metres)]"""
    a = np.radians(row['turn']); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); out = []
    for z, *rings in row['flats']:
        g = shapely.make_valid(shapely.Polygon(*[(q[0], q[1:]) for q in [[np.cumsum(np.reshape(r, (-1, 2)), 0) / 10 for r in rings]]][0])); g = max(shapely.get_parts(g), key=lambda q: q.area)
        if g.geom_type == 'Polygon' and g.area > 5: out.append((z / 10, shapely.transform(g, lambda c: c @ R + row['at'])))
    return out


def walls(flats, old):
    """For Square.add: each part as one ring, cut where the house next to it changes, with the foot of every wall. old: the edges the house had, as (from, to, kind, foot)."""
    H, G = np.array([z for z, _ in flats]), np.array([g for _, g in flats]); tree = shapely.STRtree(G); A, B, kind, foot = old; run = B - A; far_ = np.hypot(*run.T); u = run / np.maximum(far_, .01)[:, None]; out = []
    for z, g in flats:
        a, f = ring(g); b = np.roll(a, -1, 0); P, F, E = [], [], []
        for p, q, s in zip(a, b, f):
            d = q - p; l = np.hypot(*d)
            if l < .05: continue
            if np.isnan(s): P.append(p); F.append(np.nan); E.append(False); continue
            d = d / l; n = np.array([d[1], -d[0]]); t = np.arange(.25, l, .5) if l > .5 else np.array([l / 2]); m = p + d * t[:, None]; i, j = tree.query(shapely.points(m + n * .35), predicate='within'); high = np.zeros(len(t)); np.maximum.at(high, i, H[j]); state = []
            along = ((m[:, None] - A) * u).sum(2); off = np.abs((m[:, None] - A) @ n); near = np.where((along > -.6) & (along < far_ + .6) & (u @ d > .85), off, 9.); k = near.argmin(1); k = np.where(near.min(1) < 1.2, k, -1)
            for h, e in zip(high, k):
                if h: state.append((np.nan if h > z - STEP else h, False))
                elif e < 0 or kind[e] == 0: state.append((0, False))
                elif kind[e] == 3: state.append((0, True))
                elif kind[e] == 1 or foot[e] > z - STEP: state.append((np.nan, False))
                else: state.append((foot[e], False))
            last = 0; same = lambda v, w: v[1] == w[1] and (np.isnan(v[0]) and np.isnan(w[0]) or abs(v[0] - w[0]) < STEP)
            for c in range(1, len(t) + 1):
                if c == len(t) or not same(state[c], state[last]):
                    if c < len(t) and c - last < 2 and len(t) > 2: state[c] = state[last]; continue   # less than a metre
                    P.append(p + d * (t[last] - .25 if last else 0)); F.append(state[last][0]); E.append(state[last][1]); last = c
        out.append((np.array(P), np.array(F), z, np.array(E)))
    return out


def starting(rings, at):
    """The same rings, but the house begins at the corner nearest to where it began before: tools/walls/put.py and tools/windows/put.py know houses by that place."""
    far_, k, i = min((float(np.hypot(*(p - at).T).min()), k, int(np.hypot(*(p - at).T).argmin())) for k, (p, *_) in enumerate(rings)); p, f, z, e = rings[k]; return [(np.roll(p, -i, 0), np.roll(f, -i), z, np.roll(e, -i)), *rings[:k], *rings[k + 1:]]


def edges(q, b, corner):
    """The edges of a house of a square, in map metres."""
    from close import corners
    p, at, of = corners(q, corner); after = np.arange(len(p)) + 1; after[q.first[1:] - 1] = q.first[:-1]; foot = np.zeros(len(p)); foot[q.edge == 2] = q.foot / 10; w = of[at] == b; return p[w], p[after][w], q.edge[w], foot[w]


def put(site, rows):
    files, todo, gone, low = {}, {}, [], []; paint = json.load(open(f'{site}/looks.json'))['palette']
    for r in rows: i, j = int(r['x'] // CELL), int(r['y'] // CELL); files.setdefault(f'{i // 3}_{j // 3}', []).append((i, j, r))
    for name, here in files.items():
        d = json.load(open(f'{site}/d/{name}.json')); read = {}
        for i, j, r in here:
            for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):   # a house belongs to the square of its first corner
                k = f'{i + a}_{j + b}'
                if k not in d: continue
                if k not in read: q = Square(d[k]); c = np.array([i + a, j + b]) * CELL; S, of = q.shapes(c); read[k] = q, c, S, of, shapely.STRtree(S), np.flatnonzero(q.n > 2)
                q, c, S, of, tree, ok = read[k]; hit = [s for s in tree.query(shapely.Point(r['x'], r['y']), 'within') if abs(q.top[ok[s]] - r['had'] * 10) < 1.5]
                if not hit: continue
                flats = parts(r); have = lambda b: sorted(q.top[ok[of == b]] / 10)
                if any(len(have(of[s])) == len(flats) and np.allclose(have(of[s]), sorted(z for z, _ in flats), atol=.11) and shapely.union_all(S[of == of[s]]).symmetric_difference(shapely.union_all([g for _, g in flats])).area < 30 for s in hit): break   # done before
                b = of[hit[0]]; own = np.flatnonzero(of == b); whole = shapely.union_all(S[own])
                kind = int(q.kind[ok[hit[0]]]); look = [min(range(len(paint)), key=lambda e: 1e4 * (paint[e][3] != r['wall'][3]) + sum(abs(v - w) for v, w in zip(paint[e][:3], r['wall'])))] * 2 if 'wall' in r else [q.wall[b], q.face[b]]; todo.setdefault((name, k), []).append((starting(walls(flats, edges(q, b, c)), q.start[b] / 10 + c), *look, q.small[b], r.get('style', q.style[b]) if q.styled else 0, 24 if kind & 7 else kind, c)); at = q.start[b] / 10 + c; gone.append([round(float(at[0]), 1), round(float(at[1]), 1), .06])
                for g in S[own]: low.append(g.buffer(.5))
                r['now'] = [(g, z) for z, h in flats if z >= TALL or whole.area >= WIDE and h.area > 200 for g in shapely.get_parts(shapely.simplify(h, .5)) if g.geom_type == 'Polygon' and not len(g.interiors)] + [(shapely.Polygon(g.exterior), z) for z, g in flats if len(g.interiors) and (z >= TALL or whole.area >= WIDE)]; break
    if not gone: return 0
    with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(gone, t); t.flush(); subprocess.run(['node', f'{HERE}/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
    for name in sorted({n for n, _ in todo}):
        f = f'{site}/d/{name}.json'; d = json.load(open(f))
        for (n, k), l in todo.items():
            if n != name: continue
            q = Square(d[k])
            for rings, wall, face, small, style, kind, c in l: q.add([(np.round((p - c) * 10).astype(np.int64), foot, z, e) for p, foot, z, e in rings], wall, face, small, style); q.kind[-len(rings):] = kind
            d[k] = q.text()
        json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(clear.far(site, np.array(low), 'f'), 'out of f/'); far(site, [v for r in rows for v in r.pop('now', [])]); return len(gone)


def clean(row, g, top=0):
    """Heights close to the old one are the old one, what stands higher (stair houses, tanks) belongs to other programs unless the map had something as high there (top), and what is under 3.2 m is a yard. Nothing if the house was right as one block. g: the outline it had."""
    had, own, levels = row['had'], dict(row, flats=row['flats']), {}
    for z, h in parts(own): z = had if had - 2 < z < had + 2 or z > top + 1.5 else z; z >= 3.2 and levels.setdefault(round(z, 1), []).append(h)
    if not levels or max(levels) < had - max(7, .15 * had): return None
    a = np.radians(row['turn']); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); flats = []
    for z, l in sorted(levels.items()):
        for h in shapely.get_parts(shapely.buffer(shapely.buffer(shapely.union_all(shapely.buffer(l, .06, join_style='mitre')), -.4, join_style='mitre'), .34, join_style='mitre')):
            h = shapely.simplify(shapely.transform(h, lambda c: (c - row['at']) @ R.T), .12)
            if h.geom_type == 'Polygon' and h.area > 12: flats.append([round(z * 10), *(np.diff(np.round(np.array(c.coords)[:-1] * 10).astype(int), axis=0, prepend=0).ravel().tolist() for c in (h.exterior, *h.interiors) if shapely.Polygon(c).area > 9)])
    new = dict(row, flats=flats); return new if sum(z * h.area for z, h in parts(new)) < .88 * had * g.area else None


def measured(site, places):
    """Rows for steps.json from the laser scan."""
    from concurrent.futures import ThreadPoolExecutor
    from mass import measure; from missing import load
    squares, files, P, whose, tops = load(site); tree = shapely.STRtree(P); threads = ThreadPoolExecutor(12)
    def one(v):
        x, y, had = v; hit = [s for s in tree.query(shapely.Point(x, y), 'within') if abs(tops[s] - had) < .15]
        if not hit: return None
        k, b = whose[hit[0]]; g = shapely.union_all([P[s] for s in range(max(0, hit[0] - 300), min(len(P), hit[0] + 300)) if whose[s] == (k, b)]); g = max(shapely.get_parts(g), key=lambda q: q.area)
        try: m = measure('', g, threads, had * 1.1 + 8, 12, float(np.clip(.02 * g.area, 25, 90)))
        except Exception as e: print(v, repr(e), flush=True); return None
        return clean(dict(x=x, y=y, had=had, **m), g, max(tops[s] for s in range(max(0, hit[0] - 300), min(len(P), hit[0] + 300)) if whose[s] == (k, b)))
    with ThreadPoolExecutor(6) as work: return [r for r in work.map(one, places) if r]


if __name__ == '__main__':
    site, rows = sys.argv[1], json.load(open(FILE)) if os.path.exists(FILE) else []
    if len(sys.argv) > 2: new = measured(site, json.load(open(sys.argv[2]))); there = {(r['x'], r['y']) for r in new}; rows = [r for r in rows if (r['x'], r['y']) not in there] + new; open(FILE, 'w').write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in rows) + '\n]\n'); print(len(new), 'houses measured')
    else: print(len(rows), 'on the list,', put(site, rows), 'have their own shape now')
