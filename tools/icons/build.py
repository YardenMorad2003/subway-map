"""Draws the famous buildings that ordinary walls can't do justice, and writes site/data/icons.json.

usage: python3 tools/icons/build.py site/data [NAME ...]      (needs numpy and shapely)

Outlines and heights come from the city's footprints and 3-D Building Model; what makes each building itself (curves, crowns, braces, window patterns, colours)
was drawn by hand from photographs and published descriptions. Small ornament is left out. The simpler shapes that stood here go out of
landmarks.json and tall.json (put a building back there by hand if it is ever taken out of the list below); run tools/shapes/pack.py next, which leaves these places out of d/ and f/.
"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shapely

from ground import floors
from heights import settled
from kit import STYLES, save
from tops import dress
from rims import rimmed
from where import clear


def single(all_):
    """Where two files draw the same building (the same ground and the same height), the one with more faces stays."""
    def ground(b): g = shapely.make_valid(np.array([shapely.Polygon(p[:, :2] + (b.x, b.y)) for _, p in b.faces])); return shapely.union_all(g[shapely.area(g) > .5])
    marks, high = np.array([ground(b) for b in all_]), [max(p[:, 2].max() for _, p in b.faces) for b in all_]; gone = set()
    for i, j in sorted({(min(p), max(p)) for p in shapely.STRtree(marks).query(marks, predicate='intersects').T.tolist() if p[0] != p[1]}):
        same = marks[i].intersection(marks[j]).area / marks[i].union(marks[j]).area * (min(high[i], high[j]) > .85 * max(high[i], high[j]))
        if i in gone or j in gone or same < .5:
            if same > .2: print('look at', all_[i].name, 'and', all_[j].name, 'which share ground')
            continue
        less, more = sorted((i, j), key=lambda k: len(all_[k].faces)); gone.add(less); print('drawn twice:', all_[less].name, 'gives way to', all_[more].name)
    return [b for k, b in enumerate(all_) if k not in gone]

def roofed(all_):
    """A level face with a pattern of windows is a roof that was taken for a wall: it gets the photo from above, like other roofs. Which way it faces says nothing, the city's model turns some over."""
    for b in all_:
        n = 0
        for k, (id_, p) in enumerate(b.faces):
            if not id_ or STYLES[id_][2] == 3: continue
            a = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; l = np.linalg.norm(a)
            if l > 12 and abs(a[2]) > .985 * l: b.faces[k] = (0, p); n += l
        if n > 400: print(f'{b.name}: {n:.0f} square metres of roof had windows')


def merged(all_):
    """Files write down the same wall more than once, and the table of styles may not be longer than a phone's largest picture is high (4,096 rows): equal rows become one, and those that no wall wears go. Of a wall without windows icons.js reads only the colour, the shine and the floodlight, so those that differ in nothing else are equal too; their colours go in 64 steps, too fine to see."""
    used, first, new = {s for b in all_ for s, _ in b.faces}, {tuple(STYLES[0]): 0}, []
    for k, row in enumerate(STYLES):
        if k and row[2] == 3: c = [round((round(v ** (1 / 2.2) * 64) / 64) ** 2.2, 4) for v in row[8:11]]; row = [1, 1, 3, 0, 0, 0, 0, 0, *c, round(row[11], 2), *c, 0, 0, 0, 0, 0, 0, 0, 0, row[23]]
        new.append(first.setdefault(tuple(row), len(first)) if k in used else 0)
    for b in all_: b.faces = [(new[s], p) for s, p in b.faces]
    print(len(STYLES), 'styles,', len(first), 'different ones in use'); STYLES[:] = [list(k) for k in first]


PARTS = ['plazas', 'midtown', 'spires', 'needles', 'downtown', 'west', 'homes', 'halls', 'more', 'midtown_east', 'midtown_west', 'lower', 'wallst', 'village', 'midrise', 'ships', 'boroughs', 'civic', 'ellis', 'estates', 'hudson', 'industry', 'airports', 'uptown']

if __name__ == '__main__':
    site, *only = sys.argv[1:]; all_ = [b for p in PARTS if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), p + '.py')) for b in importlib.import_module(p).buildings()]
    if only: all_ = [b for b in all_ if any(o.lower() in b.name.lower() for o in only)]
    all_ = single(all_); roofed(all_); dress(all_); merged(all_); base = floors(all_); rimmed(all_); settled(all_); save(all_, f'{site}/icons.json', base=base)   # settled() last: tops and parapets are measured from the heights as drawn
    if not only: clear(site)
