"""New buildings that the map still lacks, or shows with the height of the house that stood there before.

usage: python3 tools/shapes/since2014.py site/data                       after tools/photo/gone.py and steps.py, before close.py; needs numpy, shapely, pandas and node; safe to run again
       python3 tools/shapes/since2014.py site/data --make WORK LIST.json   writes since2014.json; WORK is filled by tools/windows/fetch.sh
LIST: {"add": [building numbers], "set": [building numbers], "high": {number: metres}}

The city's 3-D model is of 2014. pack.py, missing.py and the drawn buildings already brought 97 of 100 buildings that the city's list (NYC Open Data, 5zhs-2jue, read on December 30, 2026) dates 2015 or later. since2014.json has the others: "add" was missing altogether,
"set" stood there with a height or a shape of before. Each was looked at in the city's photo of 2024; where the list and the laser scan of 2017 contradict each other about a house of 2015 to 2017, the scan was believed.
Measured: outline, year and, unless "how" says otherwise, the height (one for each building, the city's list has no setbacks). "floors": the list has no height, so 3.05 m for each floor of the tax lot's record; "near": that of the most similar house nearby; "garage": 3 m.
By rule or borrowed, as in missing.py: the style of the walls, the two colours, shops.
"""
import json
import os
import subprocess
import sys
import tempfile
import zlib
from types import SimpleNamespace

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE] + [os.path.join(HERE, '..', d) for d in ('icons', 'windows', 'photo', '')]
import clear
from missing import CELL, TALL, WIDE, Square, far, load, ring, streetward

FILE = HERE + '/since2014.json'


def rings(row):
    """[(corners in 0.1 m of the map, foot of the wall under each edge, height, which edges look onto a street)]"""
    out = []
    for p, inner, street in row['rings']:
        p = np.cumsum(np.reshape(p, (-1, 2)), 0); foot = np.zeros(len(p)); foot[inner] = np.nan; look = np.zeros(len(p), bool); look[street] = True; out.append((p, foot, row['high'], look))
    return out


def put(site, rows):
    paint = json.load(open(f'{site}/looks.json'))['palette']; shapes = np.array([shapely.make_valid(shapely.union_all([shapely.make_valid(shapely.Polygon(p / 10)) for p, *_ in rings(r)])) for r in rows], object); marks = shapely.buffer(shapes, .8, join_style='mitre')
    places = clear.near(site, marks)   # the house of before, or ours of an earlier run
    if places:
        with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(places, t); t.flush(); subprocess.run(['node', f'{HERE}/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
    away = clear.far(site, marks, 'f'); files, distant, lost = {}, [], 0; colour = lambda c: min(range(len(paint)), key=lambda e: 1e4 * (paint[e][3] != c[3]) + sum(abs(v - w) for v, w in zip(paint[e][:3], c)))
    drawn = clear.outlines(site); tree = shapely.STRtree(drawn); i, j = tree.query(shapes, 'intersects'); own = np.bincount(i, shapely.area(shapely.intersection(shapes[i], drawn[j])), len(rows)) > .3 * shapely.area(shapes)   # drawn by hand since
    for r, g, skip in zip(rows, shapes, own):
        if skip: lost += 1; continue
        c = shapely.get_coordinates(shapely.point_on_surface(g))[0]; s = np.floor(c / CELL).astype(int); files.setdefault(f'{s[0] // 3}_{s[1] // 3}', []).append((f'{s[0]}_{s[1]}', s * CELL * 10, r))
        if r['high'] >= TALL and g.area > 40 or g.area >= WIDE: distant += [(v, r['high']) for v in shapely.get_parts(shapely.simplify(g, .5)) if v.geom_type == 'Polygon' and v.area > 15 and len(v.exterior.coords) < 250]
    for name, here in files.items():
        f = f'{site}/d/{name}.json'; d = json.load(open(f))
        for k in {k for k, _, _ in here}:
            if k not in d: lost += sum(a == k for a, _, _ in here); continue
            q = Square(d[k])
            for a, corner, r in here:
                if a == k: q.add([(p - corner, foot, high, look) for p, foot, high, look in rings(r)], colour(r['wall']), colour(r['face']), r['small'], r['style'])
            d[k] = q.text()
        json.dump(d, open(f, 'w'), separators=(',', ':'))
    far(site, distant); print(len(rows), 'new buildings on the list,', len(places), 'older shapes taken out of d/,', away, 'out of f/,', len(distant), 'into f/,', lost, 'left out (drawn by hand, or no such square)')


def make(site, W, wish):
    import glob
    import pandas as pd
    from scipy.spatial import cKDTree
    from styles import ID, pick
    squares, _, P, whose, tops = load(site); D = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(f'{W}/raw/foot.*.csv'))], ignore_index=True); D = D[D.the_geom.notna()].drop_duplicates('the_geom').reset_index(drop=True); num = lambda v: pd.to_numeric(v, errors='coerce').fillna(0).values
    G = shapely.make_valid(shapely.transform(shapely.from_wkt(D.the_geom.values), lambda p: (p - (-73.95, 40.73)) * (84478, 111049))); bins = D.bin.fillna('').str.split('.').str[0].values; bbl = D.base_bbl.fillna('').str.split('.').str[0].values; area, high, year = shapely.area(G), num(D.height_roof) * .3048, num(D.construction_year).astype(int)
    lot = pd.read_csv(f'{W}/raw/pluto.csv', dtype=str); lot['bbl'] = lot.bbl.str.split('.').str[0]; lot = lot.drop_duplicates('bbl').set_index('bbl'); fact = lambda k, n: lot[n].get(bbl[k], ''); text = lambda v: '' if v != v or v is None else str(v)
    lots = pd.Series((high > 14) & (area > 45)).groupby(bbl).sum(); streets = [shapely.LineString(np.cumsum(np.reshape(s[2:], (-1, 2)), 0) / 10) for l in json.load(open(f'{site}/streets.json')).values() for s in l if len(s) > 5]; lines = shapely.STRtree(streets); paint = json.load(open(f'{site}/looks.json'))['palette']
    mid = shapely.point_on_surface(P); spot = cKDTree(shapely.get_coordinates(mid)); foot = shapely.STRtree(G); everything = shapely.STRtree(np.concatenate([P, clear.outlines(site)])); at = {b: k for k, b in enumerate(bins)}; rows = []
    for b in [*wish['add'], *wish['set']]:
        k = at[b]; c = shapely.get_coordinates(shapely.point_on_surface(G[k]))[0]; how, h = 'list', high[k]; best, twin, near_h = 1e9, None, None
        if b in wish['high']: how, h = 'scan', wish['high'][b]
        for n in spot.query_ball_point(c, 220):
            r = foot.query(mid[n], predicate='within')
            if not len(r) or not high[r[0]] or r[0] == k: continue
            r = r[0]; off = np.hypot(*(shapely.get_coordinates(mid[n])[0] - c)) / 60 + abs(year[r] - year[k]) / 20 + (abs(high[r] - h) / 10 if h else 0) + .7 * (text(fact(r, 'bldgclass'))[:1] != text(fact(k, 'bldgclass'))[:1]) + .7 * abs(np.log(area[r] / area[k])); s, o = whose[n]; q = squares[s]
            off += 9 * (paint[q.face[o]][3] in (1, 5) and (h > 16 or area[k] > 400))
            if off < best: best, twin, near_h = off, (q.wall[o], q.face[o], q.small[o] >> 1), high[r]
        floors = pd.to_numeric(fact(k, 'numfloors'), errors='coerce')
        if not h: how, h = ('garage', 3.) if area[k] < 60 and text(D.bin[k])[1:2] != '' and (near_h or 9) < 5 or area[k] < 45 else ('floors', round(floors * 3.05 + .6, 1)) if floors and floors > 0 and year[k] <= 2025 else ('near', near_h or 7.)
        if twin is None: print(b, 'has no house nearby to borrow from'); continue
        parts = [q for q in shapely.get_parts(shapely.simplify(G[k], .15)) if q.geom_type == 'Polygon' and q.area >= 8]; R = [(*ring(q), h) for q in parts]; look = streetward(R, everything, lines) if h > 0 else []; front = max((np.hypot(*(np.roll(a, -1, 0) - a).T)[e].max() for (a, *_), e in zip(R, look) if e.any()), default=0)
        units = pd.to_numeric(fact(k, 'unitsres'), errors='coerce'); r = SimpleNamespace(kind=paint[twin[1]][3], high=h, front=front, area=area[k], year=int(year[k]), bldgclass=text(fact(k, 'bldgclass')), l_style_prim='', l_style_sec='', l_build_type='', unitsres=units if units == units else 0, numbldgs=lots.get(bbl[k], 1), estate=lots.get(bbl[k], 1) > 3)
        rows.append(dict(bin=b, year=int(year[k]), high=round(float(h), 1), how=how, why='add' if b in wish['add'] else 'set', wall=paint[twin[0]], face=paint[twin[1]], small=int((2 * twin[2] if front else 0) + (area[k] < 45 and h < 5)), style=int(ID[pick(r, zlib.crc32(b.encode()) / 2 ** 32)]),
                         rings=[[np.diff(np.round(a * 10).astype(int), axis=0, prepend=0).ravel().tolist(), np.flatnonzero(np.isnan(f)).tolist(), np.flatnonzero(e).tolist()] for (a, f, _), e in zip(R, look)]))
    open(FILE, 'w').write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in rows) + '\n]\n'); print(len(rows), 'written,', {w: sum(r['how'] == w for r in rows) for w in ('list', 'scan', 'floors', 'near', 'garage')})


if __name__ == '__main__':
    site = sys.argv[1]
    if '--make' in sys.argv: make(site, sys.argv[3], json.load(open(sys.argv[4])))
    else: put(site, json.load(open(FILE)))
