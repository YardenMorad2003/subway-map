#!/usr/bin/env python3
"""Boats for the ten city piers of Sheepshead Bay, which no map calls a marina, so that pack.py left them empty: excursion and fishing boats beside the piers, small ones at moorings in the bay. All of them are made up; the piers are real.

usage: python3 tools/water/sheepshead.py site/data      (after pack.py; what it added before goes first)
"""
import base64, json, math, os, random, sys

import numpy as np
import shapely
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bridges'))
import clear

BOX, BAY = (180, -16330, 850, -16255), [(120, -16372), (1000, -16372), (1000, -16455), (640, -16462), (420, -16420), (120, -16392)]   # metres: the piers, and the open water south of them
TOUR, WAY = 3, 4   # as KINDS in pack.py

if __name__ == '__main__':
    f = sys.argv[1] + '/water.json'; w = json.load(open(f)); rand = random.Random(8)
    v = clear.numbers(bytes(clear.unpack(json.load(open(sys.argv[1] + '/piers.json'))[0])))[0]; at = 1; x = y = 0; piers = []
    for _ in range(v[0]):
        at += 1
        for k in range(v[at - 1]):
            n = v[at]; q = np.cumsum(np.array(v[at + 1:at + 1 + 2 * n]).reshape(-1, 2), 0) + (x, y); x, y = q[-1].tolist(); at += 1 + 2 * n
            if not k: piers.append(shapely.make_valid(shapely.Polygon(q / 4)))
    near = [p for p in piers if shapely.box(*BOX).contains(p.centroid)]; block = shapely.union_all([p for p in piers if p.distance(shapely.Point(520, -16300)) < 900])
    tied = np.array(w['tied'], float).reshape(-1, 4); tied = tied[~((tied[:, 0] > BOX[0]) & (tied[:, 0] < BOX[2]) & (tied[:, 1] > BOX[1] - 20) & (tied[:, 1] < BOX[3]))].tolist(); hulls = []
    for p in near:
        c = np.array(p.minimum_rotated_rectangle.exterior.coords); a, b, d = c[:3]; e, g = (b - a, d - b) if np.hypot(*(b - a)) > np.hypot(*(d - b)) else (d - b, b - a); l = np.hypot(*e); t = e / l; t = t if t[1] < 0 else -t; m = np.array([-t[1], t[0]]); half = np.hypot(*g) / 2; mid = np.array(p.minimum_rotated_rectangle.centroid.coords[0])
        if l < 35: continue
        for side in (1, -1):
            for s in (l / 2 - 13, l / 2 - 40):   # from the end of the pier towards the quay
                if s < -l / 2 + 14 or rand.random() < .3: continue
                kind, wide = (WAY, 7.6); o = mid + t * s + m * side * (half + wide / 2 + .8); hull = shapely.LineString([o - t * 11, o + t * 11]).buffer(3.6)
                if hull.intersects(block) or any(hull.distance(h) < 2 for h in hulls): continue
                hulls.append(hull); tied.append([round(float(o[0]), 1), round(float(o[1]), 1), round(float((math.atan2(t[1], t[0]) + (math.pi if rand.random() < .4 else 0)) % (2 * math.pi)), 3), kind])
    tied = [b for b in tied if math.hypot(b[0] - 745.5, b[1] + 16286.4) > 5]   # this one came to lie half on the quay
    w['tied'] = [int(v) if v == int(v) else v for b in tied for v in b]
    m = w['moored']; read = lambda k, t: np.frombuffer(base64.b64decode(m[k]), t); fine = read('fine', 'u1').reshape(-1, 2); all_ = np.c_[read('x', '<i2'), read('y', '<i2'), fine, read('turn', 'u1'), read('kind', 'u1')].astype(int); bay = shapely.Polygon(BAY)
    all_ = [r for r in all_.tolist() if not bay.contains(shapely.Point(r[0], r[1]))]; new = []
    for _ in range(4000):
        q = (rand.uniform(120, 1000), rand.uniform(-16465, -16372))
        if len(new) < 70 and bay.contains(shapely.Point(q)) and all(math.hypot(q[0] - r[0], q[1] - r[1]) > 21 for r in new): new.append((round(q[0]), round(q[1]), rand.randrange(256), rand.randrange(256), (150 + rand.randrange(-9, 10)) % 256, rand.choice((7, 8, 9, 10, 12)) + (128 if rand.random() < .4 else 0)))   # all swing with the same wind
    M = np.array(sorted(all_ + [list(r) for r in new], key=lambda r: (r[0] // 2000, r[1] // 2000))); put = lambda a, t: base64.b64encode(np.asarray(a).astype(t).tobytes()).decode()
    w['moored'] = {'x': put(M[:, 0], '<i2'), 'y': put(M[:, 1], '<i2'), 'fine': put(M[:, 2:4], 'u1'), 'turn': put(M[:, 4], 'u1'), 'kind': put(M[:, 5], 'u1')}
    json.dump(w, open(f, 'w'), separators=(',', ':')); print(len(near), 'piers,', len(hulls), 'boats beside them,', len(new), 'at moorings')
