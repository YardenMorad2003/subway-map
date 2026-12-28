"""Reads the city's drawings of its streets into map metres, for lines.py and pack.py.

usage: python3 tools/streets/read.py WORK      (needs numpy and shapely; WORK/raw holds what fetch.sh downloaded; writes WORK/{road,line,median,plaza,bikes,side}.pkl)
"""
import json
import mmap
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

FILES = {'road': [f'rb{i}' for i in range(6)], 'line': ['inkn-q76z'], 'median': ['ees7-4ufv'], 'plaza': ['k5k6-6jex'], 'bikes': ['mzxg-pwib']}
START = b'{"type":"Feature",'
metres = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]


def shape(g):
    c = g['coordinates']
    return {'MultiPolygon': lambda: shapely.MultiPolygon([shapely.Polygon(p[0], p[1:]) for p in c]), 'Polygon': lambda: shapely.Polygon(c[0], c[1:]), 'MultiLineString': lambda: shapely.MultiLineString(c), 'LineString': lambda: shapely.LineString(c)}.get(g['type'], lambda: shapely.Point(c))()


def small(file):
    d = [x for x in json.load(open(file))['features'] if x['geometry']]; g = shapely.transform(np.array([shape(x['geometry']) for x in d], object), metres); return shapely.to_wkb(g), [x['properties'] for x in d]


def part(job):
    """A piece of the sidewalk file, which is too large to read at once."""
    file, start, end = job
    with open(file, 'rb') as f: f.seek(start); b = f.read(end - start)
    found = [json.loads((lambda t: t[:t.rindex(b'}}') + 2])(START + m)) for m in b.split(START)[1:]]; found = [x for x in found if x['geometry']]
    return shapely.to_wkb(shapely.make_valid(shapely.simplify(shapely.transform(np.array([shape(x['geometry']) for x in found], object), metres), .08))), [x['properties']['sub_code'] for x in found]


if __name__ == '__main__':
    work = sys.argv[1]
    with ProcessPoolExecutor(3) as pool:
        for name, files in FILES.items():
            r = list(pool.map(small, [f'{work}/raw/{f}.geojson' for f in files])); g = np.concatenate([shapely.from_wkb(a) for a, _ in r]); p = [q for _, b in r for q in b]
            if g[0].geom_type.endswith('Polygon'): g = shapely.make_valid(shapely.simplify(g, .06))
            pickle.dump((shapely.to_wkb(g), p), open(f'{work}/{name}.pkl', 'wb')); print(name, len(g))
        file = f'{work}/raw/52n9-sdep.geojson'; n = os.path.getsize(file)
        with open(file, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m: cut = [0] + [c for c in (m.find(START, n * k // 16) for k in range(1, 16)) if c >= 0] + [n]
        r = list(pool.map(part, [(file, a, b) for a, b in zip(cut, cut[1:])])); g = np.concatenate([a for a, _ in r]); pickle.dump((g, [q for _, b in r for q in b]), open(f'{work}/side.pkl', 'wb')); print('side', len(g))
