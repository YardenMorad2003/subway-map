#!/usr/bin/env python3
"""The two long wooden boardwalks by the sea, Coney Island with Brighton Beach and South Beach on Staten Island, as ground of their own kind (19) in site/data/l/: in the photo they are as grey as a dull lawn, and were drawn as one.

usage: python3 tools/lawns/boards.py WORK site/data      (after pack.py; what it added before goes first. The outlines are the city's own, "Boardwalk" of its map drawn from the air, NYC Open Data p9cw-7gsv, fetched if WORK/raw/boardwalk.geojson is not there. The Rockaways' boardwalk is of concrete since 2017 and is left out.)
"""
import base64, json, os, sys, urllib.request, zlib

import numpy as np, shapely
from shapely.geometry import shape

from pack import CELL, Trail, number, squeeze
from read import metres

BOARDS, PLACES = 19, [(-2496, -17404), (-10683, -16661)]
coarse = lambda k: 8 if k < 3 or k == 18 else 1


class Text:
    """Reads what pack.py writes."""
    def __init__(self, text): self.b, self.i, self.at = zlib.decompress(base64.b64decode(text), -15), 0, np.zeros(2, int)
    def n(self):
        v, k = 0, 1
        while True:
            c = self.b[self.i]; self.i += 1; v += (c & 127) * k; k *= 128
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    def line(self, n, by=1):
        if by > 1: self.at = (self.at + 4) // 8 * 8
        out = []
        for _ in range(n): self.at = self.at + (self.n() * by, self.n() * by); out.append(self.at / 4)
        return np.array(out).reshape(-1, 2)


def with_(text, more, kind=BOARDS):
    """A square of l/ with these rings (in metres from its corner) as boards, or another kind of ground of its own."""
    t = Text(text); shapes = [(k, [t.line(t.n(), coarse(k)) for _ in range(t.n())]) for k in (t.n() for _ in range(t.n()))]; lines = [(k, t.n(), t.line(t.n())) for k in (t.n() for _ in range(t.n()))]
    n = t.n(); columns = [[t.n() for _ in range(n)] for _ in range(3)]; spots = t.line(n); marks = [(k, t.line(1), t.n(), t.n(), t.n()) for k in (t.n() for _ in range(t.n()))]; assert t.i == len(t.b)
    shapes = [s for s in shapes if s[0] != kind] + [(kind, r) for r in more]; out = bytearray(); w = Trail(out, 0, 0); number(out, len(shapes))
    for k, rings in shapes:
        number(out, k); number(out, len(rings))
        for r in rings: number(out, len(r)); coarse(k) > 1 and w.rough(); w.go(r, coarse(k))
    number(out, len(lines))
    for k, wide, c in lines: number(out, k); number(out, wide); number(out, len(c)); w.go(c)
    number(out, n)
    for c in columns: [number(out, v) for v in c]
    w.go(spots); number(out, len(marks))
    for k, p, *rest in marks: number(out, k); w.go(p); [number(out, v) for v in rest]
    return squeeze(out)


if __name__ == '__main__':
    work, site = sys.argv[1:3]; raw = f'{work}/raw/boardwalk.geojson'; os.makedirs(f'{work}/raw', exist_ok=True)
    if not os.path.exists(raw): urllib.request.urlretrieve('https://data.cityofnewyork.us/resource/p9cw-7gsv.geojson?$limit=5000', raw)
    all_ = [shapely.make_valid(shapely.transform(shape(f['geometry']), metres)) for f in json.load(open(raw))['features'] if f['geometry']]
    own = [min(all_, key=lambda g: g.centroid.distance(shapely.Point(p))) for p in PLACES]; squares = {}
    for g in own:
        g = g.simplify(.3); x0, y0, x1, y1 = g.bounds; print(round(g.area), 'm2 at', *np.round(g.centroid.coords[0]))
        for i in range(int(x0 // CELL), int(x1 // CELL) + 1):
            for j in range(int(y0 // CELL), int(y1 // CELL) + 1):
                q = g.intersection(shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL)); parts = [p for p in shapely.get_parts(q) if p.geom_type == 'Polygon' and p.area > 20]
                if parts: squares.setdefault((i, j), []).extend([[np.asarray(r.coords)[:-1] - (i * CELL, j * CELL) for r in (p.exterior, *p.interiors)] for p in parts])
    files = {}
    for (i, j), rings in squares.items(): files.setdefault(f'{site}/l/{i // 3}_{j // 3}.json', {})[f'{i}_{j}'] = rings
    for f, sq in files.items():
        if not os.path.exists(f): print('no file', f); continue
        v = json.load(open(f))
        for k, rings in sq.items():
            if k in v: v[k] = with_(v[k], rings); print(f, k, len(rings), 'pieces')
            else: print('no square', k)
        open(f, 'w').write(json.dumps(v, separators=(',', ':')))
