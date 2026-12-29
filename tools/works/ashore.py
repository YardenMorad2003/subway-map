"""Takes the containers and trailers of works.json out that stand in the water: the photo shows them on a barge, which our map does not have there.

usage: python3 tools/works/ashore.py site/data      after tools/works/pack.py; needs numpy and shapely; safe to run again
Water is what base.json leaves out of its land and piers.json does not cover."""
import base64
import json
import os
import sys

import numpy as np
import shapely

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lawns'))
from shores import Reader, flat, rings


def main(site):
    r = Reader(json.load(open(site + '/piers.json'))[0]); r.next, count = r.next, r.next(); land = [q for p in json.load(open(site + '/base.json'))['land'] for q in flat(rings(p))]
    for _ in range(count): c = [r.line(r.next()) for _ in range(r.next())]; land += flat(shapely.Polygon(c[0], c[1:]))
    tree = shapely.STRtree(land); works = json.load(open(site + '/works.json')); k = works['kinds']['stack']; n = k['n']; raw = {f: np.frombuffer(base64.b64decode(v), np.uint8).reshape(n, -1) for f, v in k.items() if isinstance(v, str)}
    at = {f: np.cumsum(np.frombuffer(raw[f].tobytes(), '<i4').astype(np.int64)) for f in 'xy'}; dry = np.zeros(n, bool); dry[tree.query(shapely.points(at['x'] / 10, at['y'] / 10), 'dwithin', distance=4)[0]] = True; print(int((~dry).sum()), 'containers and trailers stood in the water')
    if dry.all(): return
    for f, v in raw.items(): k[f] = base64.b64encode((np.diff(at[f][dry], prepend=0).astype('<i4') if f in at else v[dry]).tobytes()).decode()
    k['n'] = int(dry.sum()); json.dump(works, open(site + '/works.json', 'w'), separators=(',', ':'))


if __name__ == '__main__': main(sys.argv[1])
