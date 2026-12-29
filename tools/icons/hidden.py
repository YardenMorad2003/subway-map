"""Which fans, tanks, dishes and machine houses of crowns.txt lie under a drawn roof of their tower, where nobody can see them.

usage: python3 tools/icons/hidden.py site/data      after build.py; says nothing but the count when all is well
"""
import json
import sys

import numpy as np
import shapely

import crowns
from where import faces

site = sys.argv[1]; L = json.load(open(site + '/icons.json'))['list']; F = dict(zip([r[0] for r in L], faces(site))); bad = 0; n = 0
for name, at, things in crowns.rows():
    if name not in F: print('not drawn:', name); continue
    a = np.radians(at[2]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); P = []
    for p in F[name]:
        if len(p) < 3 or p[:, 2].max() < 20: continue
        m = p.mean(0); u, s, v = np.linalg.svd(p - m, full_matrices=False); k = v[2]
        if abs(k[2]) < .2: continue
        g = shapely.Polygon(p[:, :2]).buffer(0)
        if g.area < 12: continue
        P.append((g, m, k, np.ptp(p[:, 2]) < .1))
    G = shapely.STRtree([q[0] for q in P])
    for kind, *w in things:
        if kind in 'FTGD': pts, z = crowns.points(w[2:]), w[1]
        elif kind == 'M': pts, z = crowns.points(w[1:]), w[0]
        elif kind in 'BC': c = [float(v) for v in w[1].split(',')]; pts, z = np.array([[(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]]), w[0]
        else: continue
        for x, y in pts:
            n += 1; p = np.array([x, y]) @ R + at[:2]; H = []
            for i in G.query(shapely.Point(*p), 'within'):
                g, m, k, flat = P[i]; H.append((m[2] - ((p - m[:2]) @ k[:2]) / k[2], flat, g.area))
            low = max([h for h, f, A in H if f], default=0); top = low + .1 if z[0] == '+' else float(z)
            over = [h for h in H if h[0] > top + 1]
            if over: bad += 1; print(f'{name[:44]:44} {kind} z {z:>6} at {x:6.1f},{y:6.1f} under', [(round(float(h), 1), 'flat' if f else 'slope', round(A)) for h, f, A in sorted(over, key=lambda v: -v[0])[:2]])
print(n, 'places,', bad, 'hidden')
