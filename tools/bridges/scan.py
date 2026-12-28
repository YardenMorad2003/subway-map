"""Fetches the points of the city's laser scan (2017, kept by NOAA) that lie on or near bridges.

usage: python3 tools/bridges/scan.py WORK          finds the parts of the scan that hold a bridge: WORK/ts.pkl, the bridges' outlines on the map, and WORK/nodes.json
       python3 tools/bridges/scan.py WORK PART     fetches a quarter of them: WORK/pts/PART.npz with `deck` (the scan's own class for bridge decks, one point for each square metre),
                                                   `ground` (one for each 4 m) and `up` (towers and cables of the great bridges, all points)
"""
import io
import json
import os
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor

import laspy
import numpy as np
import pyproj
import shapely
from shapely.geometry import shape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from shapes import scan

DECK, GROUND, OTHER = 17, 2, 1; W = sys.argv[1]
GREAT = ('Brooklyn Bridge', 'Manhatten Bridge', 'Williamsburg Bridge', 'ED KOCH QUEENSBORO BRIDGE', 'ROBERT F KENNEDY BRG', 'BRONX-WHITESTONE BRIDGE', 'THROGS NECK BRIDGE', 'Verrazano-Narrows Bridge', 'George Washington Bridge', 'Bayonne Bridge',
         'Kosciuszko Bridge', 'Hellgate Bridge', 'HENRY HUDSON BRIDGE', 'Outerbridge Crossing', 'High Bridge/Aqueduct Bridge', 'Washington Bridge', 'ALEXANDER HAMILTON BRIDGE')   # as the city's map spells them


def find():
    F = json.load(open(f'{W}/raw/ts.geojson'))['features']; P = [f['properties'] for f in F]; G = [shapely.make_valid(shapely.transform(shape(f['geometry']), lambda c: np.c_[(c[:, 0] + 73.95) * 84478, (c[:, 1] - 40.73) * 111049])) for f in F]; pickle.dump((G, P), open(f'{W}/ts.pkl', 'wb'))
    utm = lambda g: shapely.transform(g, lambda c: np.array(scan.TO_UTM.transform(c[:, 0] / 84478 - 73.95, c[:, 1] / 111049 + 40.73)).T); tree = shapely.STRtree([utm(g.buffer(25)) for g, p in zip(G, P) if p['feat_code'] in ('2300', '2320', '2330') and g.area > 60])
    name = '{}-{}-{}-{}'.format; scan.COUNT.update(json.loads(scan.get('ept-hierarchy/0-0-0-0.json'))); level, out = [(0, 0, 0, 0)], []
    with ThreadPoolExecutor(32) as ex:
        while level:
            for r in ex.map(lambda q: json.loads(scan.get(f'ept-hierarchy/{name(*q)}.json')), [q for q in level if scan.COUNT.get(name(*q)) == -1]): scan.COUNT.update(r)
            after = []
            for d, i, j, k in level:
                if (scan.COUNT.get(name(d, i, j, k)) or 0) <= 0: continue
                s = scan.SIDE / 2 ** d; a, b = scan.WEST + i * s, scan.SOUTH + j * s
                if d >= 4 and not len(tree.query(shapely.box(a, b, a + s, b + s), predicate='intersects')): continue
                if d >= 7: out.append(name(d, i, j, k))
                if d < 8: after += [(d + 1, 2 * i + p, 2 * j + q, 2 * k + r) for p in (0, 1) for q in (0, 1) for r in (0, 1)]
            level = after
    print(len(out), 'parts of the scan'); json.dump(out, open(f'{W}/nodes.json', 'w'))


def middle(x, y, z, side):
    """The point of middle height in every square."""
    k = np.floor(x / side).astype(np.int64) * 1000003 + np.floor(y / side).astype(np.int64); o = np.lexsort((z, k)); k = k[o]; a = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; m = o[a + np.diff(np.r_[a, len(k)]) // 2]; return np.c_[x[m], y[m], z[m]].astype(np.float32)


def fetch(part):
    G, P = pickle.load(open(f'{W}/ts.pkl', 'rb')); nodes = json.load(open(f'{W}/nodes.json'))[part::4]; back = pyproj.Transformer.from_crs(6347, 4326, always_xy=True); big = shapely.union_all([g.buffer(4) for g, p in zip(G, P) if p['name'] in GREAT]); shapely.prepare(big); deck, ground, up = [], [], []
    with ThreadPoolExecutor(10) as ex:
        for q in range(0, len(nodes), 60):
            for raw in ex.map(lambda n: scan.get(f'ept-data/{n}.laz'), nodes[q:q + 60]):
                p = laspy.read(io.BytesIO(raw)); c = np.asarray(p.classification); keep = np.isin(c, (DECK, GROUND, OTHER))
                if not keep.any(): continue
                c, z = c[keep], np.asarray(p.z)[keep]; lon, lat = back.transform(np.asarray(p.x)[keep], np.asarray(p.y)[keep]); x, y = (lon + 73.95) * 84478, (lat - 40.73) * 111049
                for kind, side, to in ((DECK, 1., deck), (GROUND, 4., ground)):
                    m = c == kind
                    if m.any(): to.append(middle(x[m], y[m], z[m], side))
                i = np.flatnonzero(c == OTHER)
                if len(i) and big.intersects(shapely.box(x[i].min(), y[i].min(), x[i].max(), y[i].max())): i = i[shapely.contains_xy(big, x[i], y[i])]; up.append(np.c_[x[i], y[i], z[i]].astype(np.float32))
    np.savez(f'{W}/pts/{part}.npz', deck=np.concatenate(deck), ground=np.concatenate(ground), up=np.concatenate(up or [np.zeros((0, 3), np.float32)]))


if __name__ == '__main__': fetch(int(sys.argv[2])) if len(sys.argv) > 2 else find()
