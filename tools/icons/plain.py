"""Gives houses back to the ordinary city that scanned.py drew for a while: small lofts, tenements and schools from before 1945 below 22nd Street.

usage: python3 tools/icons/plain.py site/data      build.py does it at its end; clear.py may run before or after; needs numpy, shapely and pandas; safe to run again

From the air a drawn one looks no better than the plain one, whose roof has the same steps from the city's model of 2014, and from the street it looks poorer: the plain ones have windows after their year and
style on the city's list of historic houses (arches, cast iron, cornices), fire escapes, stoops and shops. clear.py had taken them out of d/ and f/. plain.json holds them as they were in d/ of commit 8174ac6,
{"i_j": a square with just these houses}, in the bytes that tools/shapes/pack.py describes. Whatever stands there by now, drawn or plain, stays. Colours and window styles are brought up to date by
tools/walls/put.py and tools/windows/put.py, what stands on the roofs by tools/shapes/on_roofs.py.
"""
import json
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../shapes', HERE + '/../windows', HERE + '/..']
from missing import CELL, TALL, WIDE, Square, far
from where import outlines

HOUSE, ROOF, SPOT = ('roofs', 'wall', 'face', 'many', 'small'), ('n', 'top', 'kind'), ('x', 'y', 'edge')


def some(q, keep):
    """A square with only the houses whose numbers are in `keep`, or the columns of those, ready to hang behind another square."""
    of = np.repeat(np.arange(len(q.roofs)), q.roofs); corner = np.repeat(of, q.n); wall = np.repeat(np.arange(len(q.n)), q.n); down = q.edge == 2; slope = (q.kind & 7) > 0; on = np.repeat(np.arange(len(q.roofs)), q.many); row = np.cumsum(q.style > 127) - 1
    house = np.isin(np.arange(len(q.roofs)), keep); out = object.__new__(Square); columns = lambda v, wide, mine: v.reshape(wide, -1)[:, mine].ravel(); out.start = q.start[house]; out.styled = q.styled
    for k in HOUSE: setattr(out, k, getattr(q, k)[house])
    for k in ROOF: setattr(out, k, getattr(q, k)[house[of]])
    for k in SPOT: setattr(out, k, getattr(q, k)[house[corner]].copy())
    first = np.r_[0, np.cumsum(out.n)][np.r_[0, np.cumsum(out.roofs)][:-1]].astype(int); step = np.diff(out.start, axis=0, prepend=np.zeros((1, 2), int)); out.x[first], out.y[first] = step.T
    out.foot = q.foot[house[corner[down]]]; out.sloping = columns(q.sloping, 3, house[of[slope]]); out.things = columns(q.things, 9, house[on]); out.style = q.style[house] if len(q.style) else q.style; out.row = q.row[row[house & (q.style > 127)]] if len(q.style) else q.row; out.styled = len(out.row) + 1 if q.styled else 0; return out


def behind(a, b):
    """The houses of square b after those of a."""
    out = object.__new__(Square); out.start = np.r_[a.start, b.start]; begin = (b.start[0] - (a.start[-1] if len(a.start) else 0))
    for k in HOUSE + ROOF + SPOT + ('foot', 'style', 'row'): setattr(out, k, np.r_[getattr(a, k), getattr(b, k)])
    out.x[len(a.x)], out.y[len(a.y)] = begin
    for k, wide in dict(sloping=3, things=9).items(): setattr(out, k, np.c_[getattr(a, k).reshape(wide, -1), getattr(b, k).reshape(wide, -1)].ravel())
    out.styled = len(out.row) + 1 if a.styled else 0; return out


def back(site):
    marks = shapely.STRtree(outlines(site)); files, many, distant = {}, 0, []
    for k, text in json.load(open(HERE + '/plain.json')).items():
        i, j = map(int, k.split('_')); corner = np.array([i, j]) * CELL; f = f'{site}/d/{i // 3}_{j // 3}.json'
        if f not in files: files[f] = json.load(open(f))
        d = files[f]; new, now = Square(text), Square(d[k]); g, of = new.shapes(corner); there = shapely.STRtree(now.shapes(corner)[0]); keep = []
        for b in range(len(new.roofs)):
            whole = shapely.union_all(g[of == b]); free = lambda tree: sum(shapely.area(shapely.intersection(whole, tree.geometries[tree.query(whole, predicate='intersects')]))) < .3 * whole.area
            if free(marks) and free(there): keep.append(b)
        if not keep: continue
        d[k] = behind(now, some(new, keep)).text(); assert len(Square(d[k]).roofs) == len(now.roofs) + len(keep); many += len(keep); tops = new.top[new.n > 2] / 10
        for p, h, b in zip(g, tops, of):
            if b in keep and (h >= TALL and p.area > (15 if h > 60 else 40) or p.area >= WIDE): distant += [(v, h) for v in shapely.get_parts(shapely.simplify(p, .8)) if v.geom_type == 'Polygon' and v.area > 15 and len(v.exterior.coords) < 250]
    if many:
        for f, d in files.items(): json.dump(d, open(f, 'w'), separators=(',', ':'))
        far(site, distant)
    print(many, 'houses given back to the ordinary city,', len(distant), 'roofs of them seen from far off as well')


if __name__ == '__main__': back(sys.argv[1])
