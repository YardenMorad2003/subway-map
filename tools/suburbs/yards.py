#!/usr/bin/env python3
"""Back yards of the suburbs for the view from the air: fences, hedges and garden sheds behind small houses.

  python3 tools/suburbs/yards.py WORK site/data     after tools/suburbs/streets.py (it reads WORK/segs.pkl and site/data/m/); 11 minutes
  python3 tools/suburbs/yards.py trim WORK site/data   only takes the yards on parking lots out of the files that are there (the full run does it too); half a minute
  python3 tools/suburbs/yards.py list site/data     after copying built y_*.json files into site/data/w/: names them in w/index.json

All of it is made up. No free drawing of lot lines covers the suburbs of three states, so a yard is laid out from what is known:
the outline of the house and the street it faces. Behind six houses in ten a line runs across the back of the yard, 7 to 16 m
behind the house, and one or two lines run from there to the back of the house. Where another house stands behind, the back line lies halfway between the two. A piece is left out where it would cross a
house, come near a street, or lie beside or across a piece that another yard has already (two yards share one fence).
The aerial photo below shows the real hedges and fences, flat; these stand up near them, not on them.

Writes site/data/w/y_I_J.json, 6 x 6 squares of 2 km to a file, each the base64 of deflated bytes, eight for a yard:
  x and y of the corner at the back, two bytes each, in 32nds of a metre from the square's corner
  which way the back line runs from there, in 256ths of a turn; the side lines run to its left
  how long the back line is and how long the side lines are, in quarters of a metre
  a byte: what it is (0 boards, 1 white pickets, 2 hedge) | 4 back line | 8 side line at the corner | 16 side line at the far end | 32 a shed in the corner | 64 the shed at the far end
and adds `yards` (the files) to w/index.json.
"""
import base64, collections, importlib.util, json, os, pickle, sys, zlib
import numpy as np, shapely
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'jersey'), os.path.join(HERE, '..', 'metro')]
spec = importlib.util.spec_from_file_location('suburb_streets', os.path.join(HERE, 'streets.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
CELL, P2, chance = S.CELL, S.P2, S.chance
YARD = dict(least=45, most=420, far=42, share=.6, back=(7., 16.), beside=(2., 4.5), shed=.18, clear=.7, street=3.2, twice=2.6)


def trim(work, site):
    """Take away the yards that would stand on a parking lot (WORK/grounds.pkl of tools/suburbs/grounds.py): behind the houses of a town centre lies asphalt, not a garden."""
    if not os.path.exists(f'{work}/grounds.pkl'): print('no grounds.pkl: yards on parking lots stay'); return
    lots = [shapely.Polygon(c.astype(float)) for k, c in pickle.load(open(f'{work}/grounds.pkl', 'rb')) if k == 'lot']; lots = [g.buffer(1.5) for g in lots if g.is_valid]; tree = shapely.STRtree(lots); gone = kept = 0
    for name in sorted(f for f in os.listdir(f'{site}/w') if f.startswith('y_')):
        v = json.load(open(f'{site}/w/{name}'))
        for key, text in list(v.items()):
            i, j = map(int, key.split('_')); b = np.frombuffer(zlib.decompress(base64.b64decode(text), -15), np.uint8).reshape(-1, 8); x = (b[:, 0] + b[:, 1] * 256.) / 32 + i * CELL; y = (b[:, 2] + b[:, 3] * 256.) / 32 + j * CELL; a = b[:, 4] / 256 * 2 * np.pi; l = b[:, 5] / 4; s = b[:, 6] / 4
            mx = x + np.cos(a) * l / 2 - np.sin(a) * s / 2; my = y + np.sin(a) * l / 2 + np.cos(a) * s / 2; on = np.zeros(len(b), bool)
            for px, py in ((x, y), (x + np.cos(a) * l, y + np.sin(a) * l), (mx, my)): hit = tree.query(shapely.points(px, py), predicate='intersects')[0]; on[hit] = True
            gone += on.sum(); kept += (~on).sum(); z = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
            if on.all(): del v[key]
            else: v[key] = base64.b64encode(z.compress(b[~on].tobytes()) + z.flush()).decode()
        open(f'{site}/w/{name}', 'w').write(json.dumps(v, separators=(',', ':')))
    print(gone, 'yards on parking lots taken away,', kept, 'stay')


def main():
    work, site = sys.argv[1:3]
    if work == 'trim': return trim(*sys.argv[2:4])
    if work == 'list':   # the files were copied in: only name them in the index
        index = json.load(open(f'{site}/w/index.json')); index['yards'] = sorted(f[2:-5] for f in os.listdir(f'{site}/w') if f.startswith('y_')); json.dump(index, open(f'{site}/w/index.json', 'w'), separators=(',', ':')); print(len(index['yards']), 'files of yards'); return
    segs = [s for s in pickle.load(open(f'{work}/segs.pkl', 'rb')) if s['sort'] <= 5]
    for s in segs: s['g'] = shapely.LineString(s['c'])
    own = {P2(s['c'][len(s['c']) // 2]) for s in segs}; shapes = shapely.polygons([shapely.LinearRing(h) for h in S.houses(site, {(i + a, j + b) for i, j in own for a in (-1, 0, 1) for b in (-1, 0, 1)})]); shapes = shapes[shapely.is_valid(shapes)]
    area = shapely.area(shapes); mids = shapely.get_coordinates(shapely.centroid(shapes)); print(len(shapes), 'houses,', len(segs), 'streets')
    lines = np.array([s['g'] for s in segs], object); tree = shapely.STRtree(lines); ht = shapely.STRtree(shapes); wide = np.array([s['w'] for s in segs])
    taken = collections.defaultdict(list)   # points on the pieces that stand already, in a grid of 4 m
    def twice(a, b):   # beside a piece that stands already, or across one
        n = max(3, int(np.hypot(*(b - a)))); hit = 0
        for t in np.linspace(.1, .9, n):
            p = a + (b - a) * t; d = min((np.hypot(p[0] - q[0], p[1] - q[1]) for i in (-1, 0, 1) for j in (-1, 0, 1) for q in taken[int(p[0] // 4) + i, int(p[1] // 4) + j]), default=9.)
            if d < .9: return True
            hit += d < YARD['twice']
        return hit > .4 * n
    def take(a, b):
        for t in np.linspace(0, 1, max(2, int(np.hypot(*(b - a))) + 1)): p = a + (b - a) * t; taken[int(p[0] // 4), int(p[1] // 4)].append(p)
    def free(a, b, k):
        g = shapely.LineString([a, b])
        if any(q != k for q in ht.query(g, predicate='dwithin', distance=YARD['clear'])) or k in ht.query(shapely.LineString([a + (b - a) * .15, b]), predicate='dwithin', distance=.3): return False
        near = tree.query(g, predicate='dwithin', distance=16.)
        return not any(shapely.distance(g, lines[q]) < wide[q] / 2 + YARD['street'] for q in near) and not twice(a, b)
    out = collections.defaultdict(bytearray); count = collections.Counter()
    for k in np.argsort(mids[:, 0] * 7 + mids[:, 1]):   # in an order that does not depend on the files
        if not YARD['least'] < area[k] < YARD['most']: continue
        m = mids[k]
        if chance(*m, 11) > YARD['share']: continue
        h = shapes[k]; near = tree.query_nearest(h, max_distance=YARD['far'])
        if not len(near): continue
        s = segs[near[0]]; g = s['g']; at = g.project(shapely.Point(m)); a, b = (shapely.get_coordinates(g.interpolate(v))[0] for v in (max(0, at - 1), min(g.length, at + 1))); u = b - a; u /= np.hypot(*u) or 1; n = np.array([-u[1], u[0]]); foot = shapely.get_coordinates(g.interpolate(at))[0]
        if (m - foot) @ n < 0: n = -n; u = -u   # n points from the street to the house, and u to its left seen from the street... to the right of n
        c = shapely.get_coordinates(h) - m; along, deep = c @ u, c @ n
        if deep.min() + (m - foot) @ n < s['w'] / 2 + 2: continue
        back = deep.max() + YARD['back'][0] + (YARD['back'][1] - YARD['back'][0]) * chance(*m, 12); e0 = along.min() - YARD['beside'][0] - (YARD['beside'][1] - YARD['beside'][0]) * chance(*m, 13); e1 = along.max() + YARD['beside'][0] + (YARD['beside'][1] - YARD['beside'][0]) * chance(*m, 14)
        # the corner at the back from which the back line runs so that the house is on its left: with u = n turned right, that is the end at e1, and the line runs against u
        behind = [q for q in ht.query(shapely.LineString([m + n * (deep.max() + 1.5), m + n * (deep.max() + 40)]).buffer(3.)) if q != k]   # a house behind this one: the yards meet halfway
        if behind: gap = min(shapely.distance(shapes[q], shapely.Point(m + n * deep.max())) for q in behind); back = deep.max() + gap / 2 if gap > 5 else 0
        if not back: continue
        O = m + n * back + u * e1; A = -u; B = -n; lb = e1 - e0; ls = back - deep.max() + .25 * (deep.max() - deep.min())
        if lb > 62 or ls > 62: continue
        kind = (lambda v: 0 if v < .45 else 1 if v < .63 else 2)(chance(*m, 15)); bits = kind; far = O + A * lb
        if free(O, far, k): bits |= 4
        if free(O, O + B * ls, k): bits |= 8
        if chance(*m, 16) < .55 and free(far, far + B * ls, k): bits |= 16
        if not bits & 4: continue   # side lines alone look lost on a lawn
        if bits & 4: take(O, far)
        if bits & 8: take(O, O + B * ls)
        if bits & 16: take(far, far + B * ls)
        if bits & 4 and chance(*m, 18) < YARD['shed']:
            end = chance(*m, 19) < .5; p = (far - A * 2.6 if end else O + A * 2.6) + B * 2.4
            if not len(ht.query(shapely.Point(p), predicate='dwithin', distance=3.2)): bits |= 32 | (64 if end else 0)
        cell = P2(O); x, y = (int(round((O[i] - cell[i] * CELL) * 32)) for i in (0, 1))
        if not (0 <= x < 65536 and 0 <= y < 65536): continue
        out[cell] += bytes([x & 255, x >> 8, y & 255, y >> 8, int(round(np.arctan2(A[1], A[0]) / 2 / np.pi * 256)) % 256, min(255, int(round(lb * 4))), min(255, int(round(ls * 4))), bits]); count['yards'] += 1; count[('boards', 'white pickets', 'hedges')[kind]] += 1; count['sheds'] += bits >> 5 & 1
    files = collections.defaultdict(dict)
    for cell, b in out.items(): z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); files[cell[0] // 6, cell[1] // 6][f'{cell[0]}_{cell[1]}'] = base64.b64encode(z.compress(bytes(b)) + z.flush()).decode()
    for old in [f for f in os.listdir(f'{site}/w') if f.startswith('y_')]: os.remove(f'{site}/w/{old}')
    size = 0
    for (i, j), v in files.items(): text = json.dumps(v, separators=(',', ':')); size += len(text); open(f'{site}/w/y_{i}_{j}.json', 'w').write(text)
    index = json.load(open(f'{site}/w/index.json')); index['yards'] = sorted(f'{i}_{j}' for i, j in files); json.dump(index, open(f'{site}/w/index.json', 'w'), separators=(',', ':'))
    print(dict(count), len(out), 'squares,', len(files), 'files,', round(size / 1e6, 2), 'MB')
    trim(work, site)


if __name__ == '__main__': main()
