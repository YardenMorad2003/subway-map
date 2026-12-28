"""Finds the streets paved with stone blocks and the historic districts, for the close-up ground.

usage: python3 tools/streets/pave.py WORK site/data      (needs numpy and shapely; WORK holds historic.geojson and segments.pkl, see fetch.sh; run after pack.py, whose roads it cuts)

site/data/pave.json: `old`, the outlines of historic districts (metres of the map: x, y, x, y ...), where many sidewalks are bluestone and curbs granite; and `setts`, for each square of 2000 m,
the parts of its roads that are paved with stone, as polygons of rings of x, y, x, y ... in steps of 10 cm from the square's corner. Districts: NYC Landmarks Preservation Commission. Surfaces: OpenStreetMap, through Overture.
"""
import base64
import glob
import json
import pickle
import sys
import zlib

import numpy as np
import shapely
from shapely.ops import substring

CELL, TILE = 2000, 500


def metres(g): return shapely.transform(g, lambda c: np.stack([(c[:, 0] + 73.95) * 84478, (c[:, 1] - 40.73) * 111049], 1))
def polygons(g): return [p for p in shapely.get_parts(shapely.get_parts(g)).tolist() if p.geom_type == 'Polygon']


def roads(data):
    """The roads of every square, read back from site/data/g/; see pack.py."""
    out = {}
    for f in glob.glob(data + '/g/*.json'):
        for k, v in json.load(open(f)).items():
            b = zlib.decompress(base64.b64decode(v), -15); at = 8; X, Y = (int(q) * CELL for q in k.split('_')); found = []
            def signed():
                nonlocal at; v = s = 0
                while True:
                    c = b[at]; at += 1; v |= (c & 127) << s; s += 7
                    if c < 128: return -(v + 1 >> 1) if v & 1 else v >> 1
            for t in range(16):
                for _ in range(signed()):
                    kind = signed(); signed(); rings = []
                    for _ in range(signed()):
                        x = y = 0; ring = []
                        for _ in range(signed()): x += signed(); y += signed(); ring.append((X + t % 4 * TILE + x / 10, Y + t // 4 * TILE + y / 10))
                        rings.append(ring)
                    if kind == 0 and rings: found.append(shapely.Polygon(rings[0], rings[1:]))
            out[k] = shapely.make_valid(np.array(found, object)) if found else np.array([], object)
    return out


def main(work, data):
    old = [metres(shapely.geometry.shape(f['geometry'])) for f in json.load(open(work + '/historic.geojson'))['features'] if f['geometry']]
    old = [np.round(shapely.get_coordinates(p.exterior)[:-1]).astype(int).ravel().tolist() for p in polygons(shapely.simplify(shapely.union_all(shapely.make_valid(old)), 4)) if p.area > 1500]
    stone, other = [], []
    for r in pickle.load(open(work + '/segments.pkl', 'rb')):
        if r['subtype'] != 'road' or r['class'] in ('footway', 'steps', 'path', 'cycleway', 'bridleway', 'track', 'motorway'): continue
        line = metres(shapely.from_wkb(r['geometry'])); spans = [s.get('between') or (0, 1) for s in r['road_surface'] or [] if s['value'] == 'paving_stones']
        for a, z in spans: stone.append(substring(line, a, z, normalized=True))
        if not spans and r['class'] != 'service': other.append(line)
    wide = shapely.buffer(np.array(stone, object), 8.5, cap_style='flat'); near = shapely.STRtree(wide); other = np.array(other, object); crossing = shapely.union_all(shapely.buffer(other[np.unique(near.query(other, 'intersects')[0])], 5.2, cap_style='flat')); setts, n = {}, 0
    for k, r in roads(data).items():
        X, Y = (int(q) * CELL for q in k.split('_')); hit = near.query(shapely.box(X, Y, X + CELL, Y + CELL), 'intersects')
        if not len(hit) or not len(r): continue
        g = shapely.simplify(shapely.difference(shapely.intersection(shapely.union_all(r), shapely.union_all(wide[hit])), crossing), .1); some = []
        for p in polygons(g):
            if p.area < 25: continue
            some.append([np.round((shapely.get_coordinates(q)[:-1] - (X, Y)) * 10).astype(int).ravel().tolist() for q in shapely.get_rings(p)]); n += p.area
        if some: setts[k] = some
    f = data + '/pave.json'; text = json.dumps({'old': old, 'setts': setts}, separators=(',', ':')); open(f, 'w').write(text); print(len(old), 'districts,', len(stone), 'stretches of stone,', round(n / 1e4, 1), 'hectares,', len(text) // 1000, 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
