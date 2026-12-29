"""Gathers what is on record about the taller houses of the Upper East Side and writes east-side.json, which east_side.py draws from.

usage: TALL=tall-models.pkl python3 tools/icons/east_side_rows.py WORK site/data      site/data as it was before these houses were drawn: their colours and the walls on a street are read from d/
WORK: tall.csv and lpc.csv (team/buildings/ in the project files), pluto.csv (NYC Open Data 64uk-42ks: bbl, address, yearbuilt, numfloors, bldgclass of districts 108 and 111) and foot.geojson (5zhs-2jue, the building footprints).
A row: building number, address, year, floors, use, material and second material and style where the landmarks list has them, colour of the front and of the other walls (true share of light), the directions in which it
looks onto a street (degrees, 0 east, 90 north), and its walls against a neighbour (x and y of both ends in decimetres from the building's middle).
"""
import csv
import glob
import json
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/..', HERE + '/../windows']
from kit import Model
from tight import unpack
from where import outlines

TWICE = {1795023, 1795025, 1090474, 1090675, 1051485, 1087283}   # the city's model has their walls in that of a neighbour already
A = np.radians(29.24); inside = lambda x, y: (lambda u, v: -3625 < u < -1900 and 2385 < v < 6535 or -1990 < u < -1540 and 1350 < v < 4650)(x * np.cos(A) - y * np.sin(A), x * np.sin(A) + y * np.cos(A))


def zigzag(v): return np.where(v & 1, -(v + 1 >> 1), v >> 1)


def edges(b):
    """All edges of a square of d/ (see tools/shapes/pack.py): both ends, what stands below (3: a wall on a street), and the colours of the house's other walls and front."""
    B, R, C, *_ = np.frombuffer(b[:28].tobytes(), '<u4').astype(int); at = 28
    def one(n): nonlocal at; at += n; return b[at - n:at]
    def two(n): lo = one(n).astype(np.int64); return lo | one(n).astype(np.int64) << 8
    roofs, wall, face, _, _ = (one(B) for _ in range(5)); n = two(R); two(R); one(R); d = np.stack([zigzag(two(C)), zigzag(two(C))], 1); edge = np.repeat(one(-(-C // 4)), 4)[:C] >> np.tile([0, 2, 4, 6], -(-C // 4))[:C] & 3
    first = np.r_[0, np.cumsum(n)[:-1]]; of = np.repeat(np.arange(B), roofs); lead = np.r_[0, np.cumsum(roofs)[:-1]]; four = first[n == 4]; d[four + 3] -= d[four + 1]; start = np.cumsum(d[first[lead]], 0); step = d.copy()
    begin = start[of] + np.where(np.isin(np.arange(R), lead)[:, None], 0, d[first]); step[first] = 0; run = np.cumsum(step, 0); roof = np.repeat(np.arange(R), n); p = run - run[first][roof] + begin[roof]; after = np.arange(C) + 1; after[first + n - 1] = first
    return p / 10, p[after] / 10, edge, wall[of[roof]], face[of[roof]]


def plain(work, site):
    out = []
    for f in glob.glob(f'{site}/d/*.json'):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_'))
            if -2 <= i <= 1 and 0 <= j <= 4: p, q, *r = edges(np.frombuffer(unpack(v), np.uint8)); at = (i * 2000, j * 2000); out.append((p + at, q + at, *r))
    return [np.concatenate(c) for c in zip(*out)]


def title(a):
    out = []
    for w in a.replace(' AVENUE', ' Avenue').replace(' STREET', ' Street').split():
        out.append(w if w in ('Avenue', 'Street') else {'5': 'Fifth', '3': 'Third', '2': 'Second', '1': 'First'}.get(w, w) if out and w in '1235' and 'AVENUE' in a else w + {'1': 'st', '2': 'nd', '3': 'rd'}.get(w[-1] if w[-2:] not in ('11', '12', '13') else '', 'th') if out and w.isdigit() else w.capitalize())
    return ' '.join(out)


def main(work, site):
    p, q, edge, side, front = plain(work, site); palette = json.load(open(f'{site}/looks.json'))['palette']; mids = shapely.STRtree(shapely.points((p + q) / 2)); hexed = lambda k: '%02x%02x%02x' % tuple(palette[k][:3])
    feet = [f for f in json.load(open(f'{work}/foot.geojson'))['features'] if f['geometry']]; shapes = np.array([shapely.make_valid(shapely.transform(shapely.from_geojson(json.dumps(f['geometry'])), lambda c: (c + (73.95, -40.73)) * (84478, 111049))) for f in feet]); near = shapely.STRtree(shapes); foot = {f['properties']['bin']: f['properties'] for f in feet}
    lots = {r['bbl'].split('.')[0]: r for r in csv.DictReader(open(f'{work}/pluto.csv'))}; lpc = {}
    for r in csv.DictReader(open(f'{work}/lpc.csv')): lpc.setdefault(r['bin'], r)
    rows, drawn = [], shapely.union_all(outlines(site))
    for r in csv.DictReader(open(f'{work}/tall.csv')):
        x, y = float(r['x']), float(r['y']); b = r['bin']
        if not inside(x, y) or int(b) in TWICE: continue
        faces, g, c = Model.read(b); g = shapely.make_valid(g); f = foot.get(b, {}); lot = lots.get((f.get('mappluto_bbl') or r['bbl']).split('.')[0]) or lots.get(r['bbl'].split('.')[0]) or {}; l = lpc.get(b, {})
        k = mids.query(g.buffer(.6), predicate='contains')
        if len(k) < 3 or np.hypot(*(q[k] - p[k]).T).sum() < .7 * g.length or shapely.area(shapely.intersection(drawn, g)) > .4 * g.area: continue   # drawn by hand already
        long_ = np.hypot(*(q[k] - p[k]).T); most = lambda v: hexed(int(np.bincount(v[k], long_).argmax())); s = k[edge[k] == 3]; ways = {}
        for a, e in zip(p[s], q[s]):   # corners run counter-clockwise, so outwards is to the right
            d = e - a; n = np.hypot(*d); w = round(float(np.degrees(np.arctan2(-d[0], d[1])))) % 360; m = next((o for o in ways if abs((o - w + 180) % 360 - 180) < 12), w); ways[m] = ways.get(m, 0) + n
        ways = [w for w, n in ways.items() if n > 4]; other = near.query(g.buffer(4)); own = shapely.area(shapely.intersection(shapes[other], g)) > .4 * shapely.area(shapes[other]); others = shapely.union_all(shapes[other[~own]]).buffer(.05); party = []
        for t in shapely.get_parts(g):
            if t.geom_type != 'Polygon': continue
            o = np.array(shapely.simplify(shapely.geometry.polygon.orient(t), .3).exterior.coords)
            for a, e in zip(o, o[1:]):
                d = e - a; n = np.hypot(*d)
                if n < 3: continue
                out = np.array([d[1], -d[0]]) / n; hit = [shapely.contains_xy(others, *(a + d * t_ + out * 1.8)) for t_ in np.linspace(.08, .92, 9)]
                if sum(hit) > 4: party.append([round(float(v) * 10) for v in (*(a - c), *(e - c))])
        rows.append([int(b), title(lot.get('address') or '') or r['name'] or r['address'].split(' / ')[0], int(f.get('construction_year') or r['year'].split('.')[0] or 0) or int(lot.get('yearbuilt') or 0), float(lot.get('numfloors') or 0), lot.get('bldgclass', ''), *(l.get(v, '').replace('Not determined', '').strip('0') for v in ('mat_prim', 'mat_sec', 'style_prim')), most(front), most(side), ways, party, float(r['high'])])
    json.dump(rows, open(HERE + '/east-side.json', 'w'), separators=(',', ':')); print(len(rows), 'houses')


if __name__ == '__main__': main(*sys.argv[1:3])
