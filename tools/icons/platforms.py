"""Finds the plain houses that are really the platforms of elevated stations and writes tools/icons/platforms.json, outlines which clear.py takes out of site/data.

The city's list of buildings has some platforms as buildings, 4 to 10 m wide and up to 160 m long. Seen from the street they were houses with walls, windows and shops, standing in the road under the tracks.
usage: python3 tools/icons/platforms.py site/data      once, when d/ is new; what is on the list already stays on it. Needs numpy, shapely.
"""
import glob
import json
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../windows', HERE + '/..']
from facts import houses
from tight import unpack

CELL, RAISED, REACH = 2000, 3., 13.   # metres: a square, how high a line must lie, how far from it a platform reaches
SHARE, RULES = .9, ((30., 5.5, 65., 13.), (22., 4.4, 170., 8.))   # so much of it beside the line; and either of these: at least so long, so many times longer than wide, so near a station's middle, its own middle so near the tracks


def raised(net):
    """The lines that lie high, the ground beside them as shapes, and the middles of all stations."""
    n = np.array(net['nodes'], float).reshape(-1, 3) / 10; line = [shapely.LineString([a[:2], b[:2]]) for s in net['shapes'] for a, b in zip(n[s[1]], n[s[1]][1:]) if min(a[2], b[2]) > RAISED]
    line = shapely.unary_union(line); return line, shapely.get_parts(shapely.buffer(line, REACH)), np.array([s[2:4] for s in net['stations']], float) / 10


def platforms(site):
    line, parts, stops = raised(json.load(open(f'{site}/network.json'))); tree = shapely.STRtree(parts); found = []
    for f in sorted(glob.glob(f'{site}/d/*.json')):
        for k, v in json.load(open(f)).items():
            at = np.array([int(q) * CELL for q in k.split('_')])
            if not tree.query(shapely.box(*at, *(at + CELL))).size: continue
            rings = [r / 10 + at for r in houses(np.frombuffer(unpack(v), np.uint8))[1]]; shape = shapely.make_valid(np.array([shapely.Polygon(r) if len(r) > 2 else shapely.Point(r[0]) for r in rings], object)); box = shapely.get_coordinates(shapely.oriented_envelope(shape[shapely.area(shape) > 20])).reshape(-1, 5, 2)
            for i, e in zip(np.flatnonzero(shapely.area(shape) > 20), box):
                w, l = sorted((np.hypot(*(e[1] - e[0])), np.hypot(*(e[2] - e[1])))); m = e[:4].mean(0)
                stop = np.hypot(*(stops - m).T).min(); off = shapely.distance(line, shapely.Point(m))
                if not any(l >= long_ and l >= w * slim and stop <= near and off <= mid for long_, slim, near, mid in RULES): continue
                if shapely.area(shapely.intersection(shape[i], shapely.unary_union(parts[tree.query(shape[i])]))) > SHARE * shapely.area(shape[i]): found.append(np.round(rings[i], 1).tolist())
    return found


if __name__ == '__main__':
    out = HERE + '/platforms.json'; old = json.load(open(out)) if os.path.exists(out) else []; new = platforms(sys.argv[1]); json.dump(old + new, open(out, 'w'), separators=(',', ':')); print(len(new), 'platforms that stood as houses,', len(old), 'known before')
