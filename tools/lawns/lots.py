#!/usr/bin/env python3
"""The car parks that lie inside parks, cemeteries and the like, as ground of their own kind (20) in site/data/l/: from close by the ground of a park is guessed from the photo, grey counts as a dull lawn there, and the cars behind the Brooklyn Museum stood on grass.

usage: python3 tools/lawns/lots.py WORK site/data      (after pack.py; what it added before goes first. The outlines are the city's own, "Parking Lot" of its map drawn from the air, NYC Open Data 7cgt-uhhz, fetched if WORK/raw/parking.geojson is not there.)
"""
import json, os, sys, urllib.request

import numpy as np, shapely
from shapely.geometry import shape

from boards import Text, coarse, with_
from pack import CELL
from read import base, metres

PARKED, SOFT = 20, (0, 1, 2, 18)   # graves, woods, rough and parks that the map's own list lacks


def soft(text, corner):
    """The outlines of what counts as green in a square of l/."""
    t = Text(text); out = []
    for _ in range(t.n()):
        k = t.n(); rings = [t.line(t.n(), coarse(k)) for _ in range(t.n())]
        if k in SOFT and len(rings[0]) > 2: out.append(shapely.make_valid(shapely.Polygon(rings[0] + corner, [r + corner for r in rings[1:] if len(r) > 2])))
    return out


if __name__ == '__main__':
    work, site = sys.argv[1:3]; raw = f'{work}/raw/parking.geojson'; os.makedirs(f'{work}/raw', exist_ok=True)
    if not os.path.exists(raw): urllib.request.urlretrieve('https://data.cityofnewyork.us/resource/7cgt-uhhz.geojson?$limit=60000&$select=the_geom', raw)
    all_ = [shapely.make_valid(shapely.transform(shape(f['geometry']), metres)) for f in json.load(open(raw))['features'] if f['geometry']]; all_ = np.array([g for g in all_ if g.area > 250], object); print(len(all_), 'car parks in the city')
    parks = list(base(site)[1]); files = {}
    for name in sorted(os.listdir(f'{site}/l')): files[name] = json.load(open(f'{site}/l/{name}')); [parks.extend(soft(v, np.array([int(n) for n in k.split('_')]) * CELL)) for k, v in files[name].items()]
    parks = np.array(parks, object); tree = shapely.STRtree(parks); squares, many, wide = {}, 0, 0
    for g in all_:
        near = parks[tree.query(g, 'intersects')]
        if not len(near) or shapely.intersection(shapely.union_all(near), g).area < .5 * g.area: continue
        g = shapely.make_valid(g.simplify(.5)); x0, y0, x1, y1 = g.bounds; many += 1; wide += g.area
        for i in range(int(x0 // CELL), int(x1 // CELL) + 1):
            for j in range(int(y0 // CELL), int(y1 // CELL) + 1):
                q = g.intersection(shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL))
                squares.setdefault(f'{i}_{j}', []).extend([[np.asarray(r.coords)[:-1] - (i * CELL, j * CELL) for r in (p.exterior, *p.interiors)] for p in shapely.get_parts(q) if p.geom_type == 'Polygon' and p.area > 40])
    print(many, 'of them in parks,', round(wide / 1e4), 'hectares, in', len(squares), 'squares'); lost = set(squares)
    for name, v in files.items():
        for k in v: v[k] = with_(v[k], squares.get(k, []), PARKED); lost.discard(k)
        open(f'{site}/l/{name}', 'w').write(json.dumps(v, separators=(',', ':')))
    print('no square for', sorted(lost))
