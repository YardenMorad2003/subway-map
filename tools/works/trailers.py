"""Trailers and lone containers in the lots of industry, freight yards and markets, found on the aerial photos like the stacks in the ports (boxes.py).

usage: python3 tools/works/trailers.py OSM.json site/data OUT.jsonl      goes on where it stopped; about an hour on three processors. pack.py reads the file.
Real: that a bright or colourful bar of about 12 x 2.5 m lay there on the day of the photo, in a row with others, on ground that OpenStreetMap calls industry, port, depot or railway, and not on a roof. Which of them are trailers, and which containers or trucks, is made up."""
import json
import math
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from scipy.spatial import cKDTree

from boxes import PORTS, find
from plain import CELL, shapes
from trains import source

SIDE = 400; warnings.filterwarnings('ignore')


def outline(o): r = o[3] if o[0] != 'm' else o[3][0][0]; return shapely.make_valid(shapely.Polygon(r)) if len(r) > 3 else None


def square(job):
    """All of one square of 2 km."""
    (i, j), cells, site = job; roofs = shapely.STRtree(shapes(site, i * CELL + 1, j * CELL + 1, i * CELL + CELL - 1, j * CELL + CELL - 1)); out = []
    for x, y, ground in cells:
        src = source(x + SIDE / 2, y + SIDE / 2)
        if not src: continue
        l = [v for v in find([(x, y), (x + SIDE, y), (x + SIDE, y + SIDE), (x, y + SIDE)], src, None, 1, '', True) if v[5] > 12]
        if not l: continue
        p = shapely.points(np.array([v[:2] for v in l])); on = shapely.contains(ground, p); on[np.unique(roofs.query(p, 'dwithin', distance=1.)[0])] = False; l = [v for v, ok in zip(l, on) if ok]
        if len(l) < 3: continue
        q = np.array([v[:2] for v in l]); by = cKDTree(q)
        for k, v in enumerate(l):
            near = [n for n in by.query_ball_point(q[k], 9) if n != k and l[n][2] == v[2]]; c, s = math.cos(math.radians(v[2])), math.sin(math.radians(v[2])); beside = sum(abs((q[n] - q[k]) @ (c, s)) < 4 for n in near)   # side by side with others, as in a row
            if beside >= 1 and not (sum(v[4]) < 240 and v[4][2] >= v[4][0]): out.append([v[0], v[1], round(v[2], 1), v[4]])
    return (i, j), out


if __name__ == '__main__':
    osm, site, path = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]; ground = shapely.union_all([g for o in osm if o[0] in 'am' and o[2].get('landuse') in ('industrial', 'port', 'railway', 'depot') and (g := outline(o)) is not None and g.area > 4000]).difference(shapely.union_all([shapely.Polygon(v[0]) for v in PORTS.values()])); shapely.prepare(ground)
    done = {tuple(json.loads(l)[0]) for l in open(path)} if os.path.exists(path) else set(); jobs = {}
    for i in range(-68, 40):
        for j in range(-45, 45):
            b = shapely.box(i * SIDE, j * SIDE, i * SIDE + SIDE, j * SIDE + SIDE); k = (i * SIDE // CELL, j * SIDE // CELL)
            if k not in done and ground.intersects(b) and (g := ground.intersection(b)).area > .1 * SIDE * SIDE: jobs.setdefault(k, []).append((i * SIDE, j * SIDE, g))
    del osm; order = sorted(jobs, key=lambda k: math.hypot(k[0] + 3.5, k[1] + .5)); print(len(jobs), 'squares,', sum(map(len, jobs.values())), 'cells', flush=True)   # Manhattan's neighbours first
    with ProcessPoolExecutor(3) as pool, open(path, 'a') as f:
        for k, out in pool.map(square, [(k, jobs[k], site) for k in order]): f.write(json.dumps([k, out], separators=(',', ':')) + '\n'); f.flush(); print(k, len(out), flush=True)
