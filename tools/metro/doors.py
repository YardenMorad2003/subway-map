#!/usr/bin/env python3
"""On which side the houses outside the city have their front door: site/data/e/, for street-walls.js.

usage: python3 tools/metro/doors.py FOLDER site/data      (needs numpy and shapely; again whenever site/data/m/ changes; two minutes)

FOLDER holds tl_2023_*_roads.zip of all counties around the city, from https://www2.census.gov/geo/tiger/TIGER2023/ROADS/ (US Census Bureau, public domain): the middle lines of all streets, a few metres exact. Missing ones are fetched.
A house looks towards the nearest neighbourhood or main street within 70 m of its middle. Real: where houses and streets are. A guess: that the door is on that side; at a corner it may be on the other street. The door itself is made up.
Like site/data/r/ in blocks of 24 x 24 squares, one wherever there are houses; for each square of m/ outside those with records of their own (fronts-nj.json) four bits a house in the same order, the first in the low half: 0 none, else 1 + the direction in steps of 24 degrees, from the east against the clock."""
import glob
import json
import os
import struct
import sys
import urllib.request
import zipfile
from multiprocessing import Pool

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
from tight import pack, unpack  # noqa: E402

FOLDER, SITE = sys.argv[1:3]; KX, KY, LON0, LAT0, CELL, FAR = 84478, 111049, -73.95, 40.73, 2000, 70
COUNTIES = '34003 34013 34017 34019 34021 34023 34025 34027 34029 34031 34035 34037 34039 34041 36027 36059 36071 36079 36087 36103 36119 09120 09140 09190'.split()   # Bergen Essex Hudson Hunterdon Mercer Middlesex Monmouth Morris Ocean Passaic Somerset Sussex Union Warren, Dutchess Nassau Orange Putnam Rockland Suffolk Westchester, three regions of Connecticut


def roads(county):
    """Middle lines of main (S1200) and neighbourhood streets (S1400) in metres of the map."""
    name = f'tl_2023_{county}_roads'; file = f'{FOLDER}/{name}.zip'
    if not os.path.exists(file): urllib.request.urlretrieve(f'https://www2.census.gov/geo/tiger/TIGER2023/ROADS/{name}.zip', file)
    z = zipfile.ZipFile(file); shp, dbf = z.read(name + '.shp'), z.read(name + '.dbf'); count, first, size = struct.unpack('<IHH', dbf[4:12]); at, off, code = 32, 1, None
    while dbf[at] != 13:
        if dbf[at:at + 11].split(b'\0')[0] == b'MTFCC': code = off
        off += dbf[at + 16]; at += 32
    at, out = 100, []
    for n in range(count):
        long = struct.unpack('>I', shp[at + 4:at + 8])[0] * 2; rec = shp[at + 8:at + 8 + long]; at += 8 + long
        if dbf[first + n * size + code:][:5] not in (b'S1200', b'S1400'): continue
        parts, points = struct.unpack('<II', rec[36:44]); starts = [*struct.unpack(f'<{parts}I', rec[44:44 + 4 * parts]), points]; p = np.frombuffer(rec, '<f8', points * 2, 44 + 4 * parts).reshape(-1, 2); xy = np.stack([(p[:, 0] - LON0) * KX, (p[:, 1] - LAT0) * KY], 1)
        out += [xy[a:b] for a, b in zip(starts, starts[1:]) if b - a > 1]
    return out


def middles(text):
    """The middle of every house of a square, in metres, in the order of blocks() in site/js/shapes.js."""
    b = np.frombuffer(unpack(text), np.uint8); boxes, shapes, corners = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12
    def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
    def signed(n): v = one(n) | one(n) << 8; return np.where(v & 1, -(v + 1) // 2, v // 2)
    X, Y = np.cumsum(signed(boxes)) / 16384 * CELL, np.cumsum(signed(boxes)) / 16384 * CELL; at += 4 * boxes   # width, depth, turn, height
    many = one(shapes); at += 2 * shapes; x, y = np.cumsum(signed(shapes)) * .25 + 1000, np.cumsum(signed(shapes)) * .25 + 1000; dx, dy = signed(corners) * .25, signed(corners) * .25; assert at == len(b)
    k = 0; out = np.zeros((shapes, 2))
    for q, n in enumerate(many): c = np.cumsum(np.stack([np.r_[x[q], dx[k:k + n - 1]], np.r_[y[q], dy[k:k + n - 1]]], 1), 0); k += n - 1; out[q] = (c.min(0) + c.max(0)) / 2
    return np.r_[np.stack([X, Y], 1), out]


def file(name):
    """The bytes for all squares in a file of m/, and how many houses they hold and how many of those look onto a street."""
    out, all_, told = {}, 0, 0
    for key, text in json.load(open(f'{SITE}/m/{name}')).items():
        if key in known: out[key] = None; continue
        i, j = map(int, key.split('_')); p = middles(text) + np.array([i, j]) * CELL; code = np.zeros(len(p) + len(p) % 2, np.uint8); a, s = tree.query_nearest(shapely.points(p), max_distance=FAR, all_matches=False); all_ += len(p); told += len(a)
        to = shapely.get_coordinates(shapely.shortest_line(shapely.points(p[a]), tree.geometries[s])).reshape(-1, 2, 2); v = to[:, 1] - to[:, 0]; code[a] = 1 + np.round(np.arctan2(v[:, 1], v[:, 0]) / (2 * np.pi / 15)).astype(int) % 15
        out[key] = pack((code[::2] | code[1::2] << 4).tobytes()) if len(a) else None
    return out, all_, told


if __name__ == '__main__':
    lines = []; known = set(json.load(open(f'{SITE}/fronts-nj.json')))
    for c in COUNTIES: found = roads(c); lines += [q for l in found for q in (l[k:k + 9] for k in range(0, len(l) - 1, 8))]; print(c, len(found), end='  ', flush=True)   # in short pieces, or their boxes overlap too much
    tree = shapely.STRtree(np.array([shapely.LineString(l) for l in lines], object)); tree.query(shapely.Point(0, 0)); os.makedirs(f'{SITE}/e', exist_ok=True); size = 0; blocks = {}
    for f in glob.glob(f'{SITE}/e/*.json'): os.remove(f)
    with Pool(min(4, os.cpu_count())) as pool: done = pool.map(file, sorted(os.listdir(f'{SITE}/m')), 4)
    for out, *_ in done:
        for key, v in out.items(): i, j = map(int, key.split('_')); blocks.setdefault(f'{i // 24}_{j // 24}', {}).update({key: v} if v else {})
    for k, v in blocks.items(): t = json.dumps(v, separators=(',', ':')); size += len(t); open(f'{SITE}/e/{k}.json', 'w').write(t)
    print(f'\n{sum(d[2] for d in done)} of {sum(d[1] for d in done)} houses look onto a street, {size >> 10} KB in {len(blocks)} files')
