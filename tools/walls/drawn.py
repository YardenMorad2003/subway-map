"""What records and photos know about the walls of the buildings drawn by hand, for tools/icons/bricks.py.

usage: python3 tools/walls/drawn.py FACTS TABLE site/data      after again.py, which makes TABLE; $PHOTO_WORK as for again.py, with raw/foot.*.csv and raw/pluto.csv (tools/photo/fetch.sh) and raw/lpc_full.csv (as for reports.py)

site/data/icons.json must be as drawn: UNFIRED=1 python3 tools/icons/build.py site/data leaves the step out that paint.json is for.
Writes tools/icons/paint.json. `red`: for every drawn building the photos show, how red its front looks among the drawn ones, 0 to 9, by its place [x, y] in whole metres; `front`: fronts whose colour on record is another than the drawn one:
[x, y, colour as drawn, colour on record, the ways the street fronts face in degrees, 1 if only those walls have it (before 1945) or 0 for all, why]. Elsewhere only a record changes a colour: where photos and a drawn front disagreed about light or dark on 146 landmarks, the drawing was right 7 times out of 10.
Not so on the Upper East Side, where 12 of 13 red landmarks had been drawn pale: there older buildings without a record take the colour of TABLE (`again`), which goes by photos and by what such houses are made of. Famous buildings and those over 110 m stay as they are: what is on record there is often the small old house at their foot.
"""
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree
from scipy.stats import norm

import again as A
import colours as C
import looks as K
from naip import KX, KY, RAW, W

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, HERE + '/../icons')
from fold import unfolded

famous = re.findall(r"name: (?:'([^']+)'|\"([^\"]+)\")", open(HERE + '/../../site/js/famous-list.js').read()); FAMOUS = {a or b for a, b in famous}
metres = lambda c: (c - (-73.95, 40.73)) * (KX, KY); LUM = np.array([.3, .59, .11]); number = lambda v: pd.to_numeric(v, errors='coerce').fillna(0)
WANTED = {'red': '895a4d', 'orange': '9a6750', 'dark': '5f4a41', 'tan': 'a08a6c', 'yellow': 'b39a6c', 'white': 'c6c1b5', 'grey': '86827b', 'black': '46403c', 'stone': 'a69d8b', 'brown': '6d4f43'}   # red, grey: measured bricks (again.py SPECTRA); the others by eye


def outlines():
    f = pd.concat([pd.read_csv(p, dtype=str) for p in sorted(glob.glob(f'{RAW}/raw/foot.*.csv'))], ignore_index=True); g = shapely.make_valid(shapely.transform(shapely.from_wkt(f.the_geom.values), metres)); return f, g


def faces(site):
    """The upright walls of the drawn buildings: building, style, area, middle, way it faces, colour, share of windows; and their outlines from above."""
    d = json.load(open(site + '/icons.json')); v = unfolded(d).astype(float); S = np.array(d['styles'], float); at, rows, plans = 0, [], []
    for n, r in enumerate(d['list']):
        flat = []
        for _ in range(int(r[4])):
            s, k = int(v[at]), int(v[at + 1]); p = v[at + 2:at + 2 + 3 * k].reshape(-1, 3) / 20; at += 2 + 3 * k; c = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; a = np.linalg.norm(c)
            if abs(c[2]) > 1: flat.append(shapely.Polygon(p[:, :2]).buffer(0))
            if 0 < s < d['base']['first'] and a > 6 and abs(c[2]) < .5 * a: m = p.mean(0); h = np.hypot(c[0], c[1]); rows.append((n, s, a, r[1] + m[0], r[2] + m[1], c[0] / h, c[1] / h))
        plans.append(shapely.make_valid(shapely.transform(shapely.union_all(flat), lambda c: c + (r[1], r[2]))))
    q = pd.DataFrame(rows, columns='i s area x y nx ny'.split()); q[['kind', 'r', 'g', 'b']] = S[q.s.values][:, [2, 8, 9, 10]]; q['share'] = np.where(q.kind == 3, 0, (S[q.s, 5] - S[q.s, 4]) * (S[q.s, 7] - S[q.s, 6])); return d['list'], q, np.array(plans)


def on_street(q, g):
    """Which walls look onto a street less than 45 m away, with no building in between."""
    s = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(f'{W}/streets*.csv'))]); s = s[s.rw_type.isin(['1', '8', '10', '13'])]; lines = shapely.transform(shapely.from_wkt(s.the_geom.values), metres); x, y, nx, ny = (q[c].values for c in ('x', 'y', 'nx', 'ny'))
    p = shapely.points(x + nx * .6, y + ny * .6); a, b = shapely.STRtree(lines).query(p, predicate='dwithin', distance=45); e = shapely.get_coordinates(shapely.shortest_line(p[a], lines[b])).reshape(-1, 4); w = e[:, 2:] - e[:, :2]; l = np.hypot(*w.T); ok = (w[:, 0] * nx[a] + w[:, 1] * ny[a]) / np.maximum(l, .1) > .6; a, w = a[ok], w[ok]
    hit, tree = np.zeros(len(a), bool), shapely.STRtree(g)
    for t in (shapely.points(x[a] + w[:, 0] * .55, y[a] + w[:, 1] * .55), shapely.points(x[a] + nx[a] * 5, y[a] + ny[a] * 5)): hit[tree.query(t, predicate='within')[0]] = True
    out = np.zeros(len(q), bool); out[a[~hit]] = True; return out


def family(front, fields):
    """The colour a record names, or None: report first, then the database."""
    if front in WANTED: return front
    t = str(front or fields[0]).lower(); has = lambda *w: any(k in t for k in w)
    if has('stucco', 'terra cotta', 'wood', 'not determined', 'steel', 'glass'): return None
    if has('limestone', 'marble') and any('rick' in str(f) for f in fields[1:]): return None   # stone below, brick above: the drawing knows better
    return 'white' if has('white') else 'orange' if has('orange', 'iron-spot brick, orange') else 'yellow' if has('yellow', 'ochre') else 'tan' if has('buff', 'tan ', 'beige', 'roman brick') else 'grey' if has('gray', 'grey') else 'dark' if has('brown brick', 'dark brick') else 'black' if has('black') else 'red' if has('red brick', 'flemish', 'philadelphia', 'red roman') else 'stone' if has('limestone', 'marble') else 'brown' if has('brownstone') else None


def off(want, l, a, z):
    """Does a drawn colour (light it sends back, red against green, red against blue, as logarithms) contradict the record?"""
    return dict(red=l > .22 or a < .30, orange=l > .27 or a < .30, dark=l > .20, black=l > .10, tan=l < .15 or a > .52 or l > .50, yellow=l < .17 or a > .55 or z < .35, white=l < .30, grey=l < .12 or a > .35 or l > .55, stone=l < .17 or a > .45, brown=l > .24)[want]


def uptown_east(x, y): u, w = .4885 * x + .8726 * y, .8726 * x - .4885 * y; return 2230 < u < 5400 and -3500 < w < -1200   # 59th to 96th Street, Fifth Avenue to the river


if __name__ == '__main__':
    facts, table, site = sys.argv[1:4]; T = np.load(table); near = cKDTree(np.c_[T['x'], T['y']])
    F = pd.read_pickle(facts); D = C.D = A.buildings(F); C.kinds(); LOOK, SEEN = C.seen(); f, g = outlines(); names, q, plans = faces(site); q['street'] = on_street(q, g); tree = shapely.STRtree(g); a, b = tree.query(plans, predicate='intersects'); size = shapely.area(shapely.intersection(plans[a], g[b])); own = np.full(len(plans), -1)
    for k in np.lexsort((size, a)): own[a[k]] = b[k] if size[k] > .4 * shapely.area(g[b[k]]) else own[a[k]]
    # how red the photos show each
    at = np.full(len(g), -1); u, w = tree.query(shapely.points(D.x.values, D.y.values), predicate='within'); at[w] = u; n = np.where(own >= 0, at[own], -1); m = np.maximum(n, 0); trust = np.where(n >= 0, SEEN[m, 1, 1], 0); show = np.where(n >= 0, LOOK[m, 1, 1, 1], 0); k = .85 * trust / (trust + 8); mid = np.median(show[trust > 8]); wide = show[trust > 8].std()
    t = norm.cdf(k * ((show - mid) / wide).clip(-2.5, 2.5) + np.sqrt(1 - k * k) * np.random.default_rng(5).normal(size=len(names))); red = [[round(r[1]), round(r[2]), int(min(9, v * 10))] for r, v, j in zip(names, t, trust) if j > 3]
    # what the records say
    l = pd.read_csv(f'{RAW}/raw/lpc_full.csv', dtype=str).drop_duplicates('bin').set_index('bin'); told = json.load(open(HERE + '/reports.json')); year = np.where(own >= 0, number(f.construction_year).values[own], 0); fronts, seen, again = [], 0, 0
    w = q[(q.kind != 3) & q.street].copy(); w['w'] = w.area * (1 - w.share.clip(0, .85)); main = w.groupby(['i', 's']).agg(w=('w', 'sum'), r=('r', 'first'), g=('g', 'first'), b=('b', 'first')).reset_index().sort_values('w').drop_duplicates('i', keep='last').set_index('i'); ways = w.assign(t=(np.degrees(np.arctan2(w.ny, w.nx)) / 5).round() * 5)
    for i, r in enumerate(names):
        b_ = f.bin.values[own[i]] if own[i] >= 0 else None
        if b_ is None or i not in main.index or r[3] > 110 or r[0] in FAMOUS: continue
        e = told.get(b_, {}); fields = l.loc[b_, ['mat_prim', 'mat_sec', 'mat_third']].tolist() if b_ in l.index else ['']; coat = r[3] < 26 and e.get('paint') or None; other = any(k in str(v).lower() for v in fields[:2] for k in ('stone', 'marble', 'terra')) and 'rick' not in str(fields[0]); front = None if other else e.get('front'); want = family(front, fields); c = main.loc[i, ['r', 'g', 'b']].values.astype(float); light = float(c @ LUM); x, z = np.log(c[0] / c[1]), np.log(c[0] / c[2])
        why = 'painted ' + coat if coat else str(front or fields[0])
        if not coat and not want:
            j = n[i]; gap, k = near.query([F.x.values[D.row.values[j]], F.y.values[D.row.values[j]]]) if j >= 0 and D.row.values[j] >= 0 else (99, 0)
            if gap > 5 or not uptown_east(r[1], r[2]) or not 1700 < year[i] < 1946 or T['palette'][T['front'][k], 3] not in (0, 1, 2): continue
            new = '%02x%02x%02x' % tuple(int(v) for v in T['palette'][T['front'][k], :3]); v = (A.rgb(new) / 255) ** 2.2; differs = abs(np.log(light / (v @ LUM))) > .35 or abs(x - np.log(v[0] / v[1])) > .25; why = 'again'; again += 1
        else: seen += 1
        if coat: new = A.PAINT[coat][0]; v = (A.rgb(new) / 255) ** 2.2; differs = abs(np.log(light / (v @ LUM))) > .35 or abs(x - np.log(v[0] / v[1])) > .3
        elif want: new = WANTED[want]; differs = off(want, light, x, z)
        if not differs: continue
        v = (A.rgb(new) / 255) ** 2.2 * np.exp(np.random.default_rng(i).normal(0, .1)); hexed = lambda v: ''.join('%02x' % int(round(255 * float(k) ** (1 / 2.2))) for k in np.clip(v, 0, 1)); o = ways[ways.i == i].groupby('t').area.sum(); o = [int(k) for k in o.index[o > .1 * o.sum()]]
        fronts.append([round(r[1]), round(r[2]), hexed(c), hexed(v), o, int(year[i] < 1945), why]); print(r[0], '|', *fronts[-1][2:4], '|', why, '|', *fields[:2])
    json.dump(dict(red=red, front=fronts), open(HERE + '/../icons/paint.json', 'w'), separators=(',', ':')); print(len(names), 'drawn buildings,', len(red), 'seen in the photos,', seen, 'with a colour on record,', sum(v[6] != 'again' for v in fronts), 'of them drawn in another;', again, 'on the Upper East Side without,', sum(v[6] == 'again' for v in fronts), 'of them changed')
