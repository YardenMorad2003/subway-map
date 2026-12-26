"""Packs the map around the city, out to the whole metro area: land and parks, main roads, county lines, towns and tall buildings.

usage: python3 tools/metro/pack.py <data/metro> site/data
"""
import json
import os
import sys

src, out = sys.argv[1:3]; read = lambda f: json.load(open(f'{src}/{f}.json')); BOX = (-456180, 456180, -466410, 399780)
def save(name, v): json.dump(v, open(f'{out}/{name}.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(name, os.path.getsize(f'{out}/{name}.json') // 1024, 'KB')
in_city_map = lambda x, y: BOX[0] < x < BOX[1] and BOX[2] < y < BOX[3]


def join(lines):
    """Pieces of one road that meet end to end become one line, and tiny leftovers go."""
    ends = {}
    for i, (k, n, p) in enumerate(lines): ends.setdefault((k, n, p[0]), []).append(i); ends.setdefault((k, n, p[-1]), []).append(i)
    used, res = set(), []
    for i, (k, n, p) in enumerate(lines):
        if i in used: continue
        used.add(i); p = list(p)
        for _ in range(2):
            while True:
                near = [j for j in ends.get((k, n, p[-1]), []) if j not in used]
                if len(near) != 1 or len(ends[k, n, p[-1]]) != 2: break
                used.add(near[0]); q = lines[near[0]][2]; p += q[1:] if q[0] == p[-1] else q[-2::-1]
            p.reverse()
        res.append((k, n, p))
    return res


wide = read('wide'); W, N, E, S = -1224931, 1465847, 1858516, -1476952   # the edges of the outlines, all inland to the north and west
beyond = [[[x1, y1, x2 - x1, 0, 0, y2 - y1, x1 - x2, 0]] for x1, y1, x2, y2 in ((-4000000, S, W, N), (-4000000, N, 2300000, 4000000), (E, 700000, 2300000, N))]   # plain land, so it doesn't look like sea
save('wide', {'land': wide['land'] + beyond, 'parks': wide['parks']})
roads = []
for k, n, *v in read('roads')['rows']:
    x = y = 0; p = []
    for a, b in zip(v[::2], v[1::2]): x += a; y += b; p.append((x, y))
    roads.append((k, n, p))
save('roads', [[k, n, *p[0], *(d for a, b in zip(p, p[1:]) for d in (b[0] - a[0], b[1] - a[1]))] for k, n, p in join(roads)])
CITY = {'Bronx': 'The Bronx', 'Kings': 'Brooklyn', 'New York': 'Manhattan', 'Richmond': 'Staten Island'}
counties = read('counties')['rows']; edges = {}
for *_, polygons in counties:
    for ring in (r for p in polygons for r in p):
        x = y = 0; p = []
        for a, b in zip(ring[::2], ring[1::2]): x += a; y += b; p.append((x, y))
        for a, b in zip(p, p[1:] + p[:1]): e = (min(a, b), max(a, b)); edges[e] = edges.get(e, 0) + 1
# Only lines between two counties: the shore already shows where the others end.
shared = join([(0, '', list(e)) for e, n in edges.items() if n == 2]); pack = lambda p: [*p[0], *(d for a, b in zip(p, p[1:]) for d in (b[0] - a[0], b[1] - a[1]))]
save('counties', {'names': [dict(name=CITY.get(n, n) if g in ('36005', '36047', '36061', '36085', '36081') else f'{n} County', state=st, metro=m, x=round(x / 10), y=round(y / 10)) for g, n, st, m, _, x, y, _ in counties], 'lines': [pack(p) for _, _, p in shared]})
save('towns', [[n, x, y, p] for n, x, y, p, _, near in read('towns')['rows'] if near or p > 60000])
if os.path.exists(f'{src}/tall.json'): save('tall_metro', read('tall'))
