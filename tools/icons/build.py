"""Draws the famous buildings that ordinary walls can't do justice, and writes site/data/icons.json.

usage: python3 tools/icons/build.py site/data [NAME ...]      (needs numpy and shapely)

Outlines and heights come from the city's footprints and 3-D Building Model; what makes each building itself (curves, crowns, braces, window patterns, colours)
was drawn by hand from photographs and published descriptions. Small ornament is left out. The simpler shapes that stood here go out of
landmarks.json and tall.json (put a building back there by hand if it is ever taken out of the list below); run tools/shapes/pack.py next, which leaves these places out of d/ and f/.
"""
import importlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shapely

from bricks import fired
from ground import floors
from heights import settled
from kit import ALIKE, STYLES, save
from tops import dress
from crowns import clear as clear_tops, crowned, lit, warned
from ledges import narrow, painted
from rims import famous, rimmed
from where import clear
from fronts import front


def from_(b, file): b.file = file; return b


def single(all_):
    """Where two files draw the same building (the same ground and the same height), the one with more faces stays. No two have the same name."""
    def ground(b): g = shapely.make_valid(np.array([shapely.Polygon(p[:, :2] + (b.x, b.y)) for _, p in b.faces])); return shapely.union_all(g[shapely.area(g) > .5])
    marks, high = np.array([ground(b) for b in all_]), [max(p[:, 2].max() for _, p in b.faces) for b in all_]; gone = set()
    for i, j in sorted({(min(p), max(p)) for p in shapely.STRtree(marks).query(marks, predicate='intersects').T.tolist() if p[0] != p[1]}):
        new, old = (i, j) if getattr(all_[i], 'young', False) else (j, i)   # a house younger than the laser scan, and what the scan showed there before
        if getattr(all_[new], 'young', False) and not getattr(all_[old], 'young', False) and high[old] < .8 * high[new] and marks[old].intersection(marks[new]).area > .5 * marks[old].area:
            if old not in gone: gone.add(old); print('older than the house of today:', all_[old].name, f'({high[old]:.0f} m) gives way to', all_[new].name, f'({high[new]:.0f} m)')
            continue
        same = marks[i].intersection(marks[j]).area / marks[i].union(marks[j]).area * (min(high[i], high[j]) > .85 * max(high[i], high[j]) or all_[i].name == all_[j].name)
        if i in gone or j in gone or same < (.2 if all_[i].name == all_[j].name and all_[i].file != all_[j].file else .5):
            if same > .2: print('look at', all_[i].name, 'and', all_[j].name, 'which share ground')
            continue
        less, more = sorted((i, j), key=lambda k: len(all_[k].faces)); gone.add(less); print('drawn twice:', all_[less].name, 'gives way to', all_[more].name)
    out, names = [b for k, b in enumerate(all_) if k not in gone], set()
    for b in out:
        first = b.name + (', Brooklyn' if b.name in names and b.y < -2000 and b.x > -4300 else ''); n = 2; b.name = first
        while b.name in names: b.name = f'{first} ({n})'; n += 1
        names.add(b.name)
    return out

def roofed(all_):
    """A level face with a pattern of windows is a roof that was taken for a wall: it gets the photo from above, like other roofs. Which way it faces says nothing, the city's model turns some over."""
    for b in all_:
        n = 0
        for k, (id_, p) in enumerate(b.faces):
            if not id_ or STYLES[id_][2] == 3: continue
            a = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; l = np.linalg.norm(a)
            if l > 12 and abs(a[2]) > .985 * l: b.faces[k] = (0, p); n += l
        if n > 400: print(f'{b.name}: {n:.0f} square metres of roof had windows')


KNOWN = {'plazas', 'midtown', 'spires', 'needles', 'downtown', 'halls', 'civic', 'ellis'}   # the famous ones, whose windows were looked up building by building
NOBODYS = re.compile(r'\b(Hotel|Hyatt|Marriott|Hilton|Sheraton|Westin|Inn|Club|Lucerne|Hospital|Medical|Mount Sinai|Presbyterian|Clinic|School|College|Hall|University|Institute|Church|Court|Museum|Library|Building|Works|Prison|Jail)\b')


def looked_up(all_):
    """Their windows stay as they are drawn: -1 in the column of the thick piers. Those of all others in brick and stone are drawn as an even row, and together() in site/js/wall-styles.js puts them in pairs and threes by chance; styled() in site/js/icons.js also hangs balconies on blocks of flats
    with low floors, but not on hotels, clubs, hospitals and schools: -2."""
    for s in {int(s) for b in all_ if b.file in KNOWN for s, _ in b.faces} - {0}:
        if not STYLES[s][3]: STYLES[s][3] = -1
    for s in {int(s) for b in all_ if NOBODYS.search(b.name) for s, _ in b.faces} - {0}:
        if not STYLES[s][3]: STYLES[s][3] = -2


def merged(all_):
    """Files write down the same wall more than once, and the table of styles has room for 16,384 rows (columns of 4,096 in site/js/icons.js): equal rows become one, those that no wall wears go, and so do the differences between walls without windows whose colours nobody can tell apart."""
    used, first, new = {s for b in all_ for s, _ in b.faces}, {tuple(STYLES[0]): 0}, []
    for k, r in enumerate(STYLES):
        if k and k in used and r[2] == 3: c = [round((round(v ** (1 / 2.2) * 64) / 64) ** 2.2, 4) for v in r[8:11]]; r = [1, 1, 3, 0, 0, 0, 0, 0, *c, round(r[11], 2), *c, 0, 0, 0, 0, 0, 0, 0, 0, r[23]]   # icons.js reads no more than colour, shine and floodlight of these
        new.append(first.setdefault(tuple(r), len(first)) if k in used else 0)
    for b in all_: b.faces = [(new[s], p) for s, p in b.faces]
    print(len(STYLES), 'styles,', len(first), 'different ones in use'); STYLES[:] = [list(k) for k in first]




def thrifty(all_, base, most=150):
    """The table of styles has room for 16,384 rows. The walls, ground floors and parapets of buildings marked `thrifty` therefore take the row of one that looks the same, if there is one, the largest walls first; if more than `most` new rows are left, looks a little further apart count as the same too. Brick stays brick: icons.js takes walls for that by how red they are."""
    first, last = base['first'], base['first'] + len(base['kinds']); part = lambda s: ((0, '') if s < first else (1, base['kinds'][s - first]) if s < last else (2, '')) + (STYLES[s][9] < .55 * STYLES[s][8],); area, there = {}, set()
    for b in all_:
        for s, p in b.faces:
            if not getattr(b, 'thrifty', False): there.add(int(s))
            elif s: area[int(s)] = area.get(int(s), 0) + np.linalg.norm(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0))
    rows = np.array(STYLES, float); own = sorted(area.keys() - there, key=lambda s: -area[s]); groups = {}
    for s in sorted(there - {0}): groups.setdefault((*part(s), rows[s][2]), []).append(s)
    for wide in np.arange(1, 4, .05):
        to, held = {}, {k: list(v) for k, v in groups.items()}
        for s in own:
            g = held.setdefault((*part(s), rows[s][2]), []); off = np.abs(rows[g] - rows[s]) / ALIKE if g else np.ones((0, 24)); off = off[:, [8, 9, 10, 11, 23]] if rows[s][2] == 3 else off
            if len(off) and off.max(1).min() <= wide: to[s] = g[int(off.max(1).argmin())]
            else: g.append(s)
        if len(own) - len(to) <= most: break
    for b in all_:
        if getattr(b, 'thrifty', False): b.faces = [(to.get(int(s), s), p) for s, p in b.faces]
    print(len(own), 'styles of their own for', sum(getattr(b, 'thrifty', False) for b in all_), 'thrifty buildings,', len(own) - len(to), f'left (as far apart as {wide:.2f})', [sum(part(s)[0] == k for s in own if s not in to) for k in range(3)])


PARTS = ['plazas', 'midtown', 'spires', 'needles', 'downtown', 'west', 'homes', 'halls', 'more', 'midtown_east', 'library', 'midtown_west', 'lower', 'wallst', 'village', 'midrise', 'ships', 'boroughs', 'civic', 'ellis', 'estates', 'hudson', 'industry', 'airports', 'jersey', 'newer', 'newark', 'upper_west', 'brooklyn', 'flatiron', 'river', 'staten', 'east_side', 'stgeorge', 'lifts', 'scanned', 'tracks', 'churches', 'jersey_more', 'stepped', 'jersey_steps', 'jersey_sights', 'towns', 'towns_sights', 'uptown', 'last', 'fronts']

if __name__ == '__main__':
    site, *only = sys.argv[1:]; all_ = [from_(b, p) for p in PARTS if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), p + '.py')) for b in importlib.import_module(p).buildings()]
    if only: all_ = [b for b in all_ if any(o.lower() in b.name.lower() for o in only)]
    all_ = single(all_); importlib.import_module('shapes_east').shaped(all_); importlib.import_module('boxes_east').boxed(all_); importlib.import_module('boxes_north').shaped(all_); importlib.import_module('fronts_east').fronted(all_); importlib.import_module('fronts_bronx').fronted(all_); importlib.import_module('fronts_campus').fronted(all_); importlib.import_module('fronts_north').front(all_); importlib.import_module('fronts_avenue').front(all_); importlib.import_module('shapes_north').shaped(all_); importlib.import_module('steep').steeped(all_); roofed(all_); dress(all_); os.environ.get('UNFIRED') or fired(all_); looked_up(all_); merged(all_); lit(all_); base = floors(all_); slim = narrow(all_, famous()); rimmed(all_); painted(slim); settled(all_); crowned(all_); warned(all_); thrifty(all_, base); front(all_, base); importlib.import_module('fronts_south').front(all_, base); importlib.import_module('shapes_south').repair(all_, base); importlib.import_module('glass_tints').tinted(all_); sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shapes')); importlib.import_module('large').stepped(all_); save(all_, f'{site}/icons.json', base=base)   # shapes_south (job 146): repaired shapes of well-known buildings below 59th Street, with the patterns the building has; fronts: real fronts from 14th to 59th Street, on the finished walls; fronts_south: real fronts below 14th Street, on the finished walls; fronts_east (job 114): the rhythm of real fronts east of Manhattan and in New Jersey, on the walls as first drawn; fronts_north (job 115): real fronts from 59th Street up, before floors() so that its walls get ground floors like any others; fronts_bronx (job 138): fronts in the Bronx, on Staten Island and in Newark, with the recipes of fronts_east; fronts_campus (job 149): fronts of campuses and hospitals, mostly from memory and marked so
    if not only: clear(site); importlib.import_module('plain').back(site); clear_tops(site)
