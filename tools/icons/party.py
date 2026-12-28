"""Walls towards the neighbours. On nearly every tall house of before 1946 the stone or the good brick went to the street, and the walls on the line to the next lot were left in common brick with few windows. From the air one sees both.

usage: python3 tools/icons/party.py FOOTPRINTS.geojson lower wallst village      finds those walls for the buildings of these files and writes party-lower.json (x and y of both ends, metres from the building's middle).
FOOTPRINTS: the city's building footprints of the area (NYC Open Data, 5zhs-2jue), for the neighbours and the year.
"""
import importlib
import json
import os
import sys

import numpy as np
import shapely

from kit import NAMES, STYLES, style

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'party-lower.json')
# finished on all sides, or no house of stone or brick in the usual sense, or the year on record is wrong
NOT = {'100 Broadway (American Surety)', '14 Wall Street (Bankers Trust)', 'Liberty Tower', 'Bellevue Hospital', 'Grace Church', 'Judson Memorial Church', 'Battery Maritime Building', 'Citizens Savings Bank', 'Bowery Savings Bank (Capitale)',
       'Thurgood Marshall Courthouse', 'One Fifth Avenue', 'Christodora House', 'Chelsea Market', '44 Union Square (Tammany Hall)'}
UNDATED = {'99 Wall Street', '120 Wall Street'}   # old, though the city's list gives no year


def lot_walls(buildings):
    """Gives those of the buildings that are in the file their brick walls. Which brick, and how many windows, is a guess."""
    known = json.load(open(FILE))
    for b in buildings:
        lines = [(np.array(s[:2]), np.array(s[2:]) - s[:2]) for s in known.get(b.name, ())]; area = {}
        if not lines: continue
        for i, p in b.faces:
            if i and STYLES[i][2] != 3: area[i] = area.get(i, 0) + np.ptp(p[:, 2]) * np.hypot(*np.ptp(p[:, :2], axis=0))
        front = STYLES[max(area, key=area.get)][8:11]
        for k, (i, p) in enumerate(b.faces):
            if not i or np.ptp(p[:, 2]) < 3 or STYLES[i][2] == 3: continue
            if any(held(p[:, :2], a, d) for a, d in lines): b.faces[k] = (common(b.name, front, STYLES[i][1]), p)
    return buildings


def held(q, a, d): l = np.hypot(*d); t = (q - a) @ d / l; return np.abs((q - a) @ (-d[1], d[0]) / l).max() < .4 and t.min() > -.5 and t.max() < l + .5   # is the wall over the points q a part of the one from a along d


def common(name, front, floor):
    """Common brick for a building with a front of that colour: tan, grey or brown behind pale stone, else the same brick a little darker."""
    key = sum(map(ord, name)); floor = floor if floor < 6 else 3.8; pale = np.dot(front, (.25, .67, .08)) > .26 and front[0] < 2.6 * front[2]
    r, g, b = [(.30, .24, .16), (.26, .22, .165), (.34, .28, .195), (.22, .175, .13)][key % 4] if pale else [.88 * v for v in front]; bay = (3.6, 4.4, 5.2)[key % 3]; n = f'common {r:.3f} {g:.3f} {b:.3f} {bay} {floor}'
    if n not in NAMES: STYLES[NAMES[style(n, '808080', '363b3f', bay=bay, floor=floor, x=(.36, .64), y=(.26, .72), gloss=.5, vary=.7, deep=.15)]][8:15] = [r, g, b, 0, .8 * r, .8 * g, .8 * b]
    return NAMES[n]


def find(b, houses, years, tree):
    """The walls of a building that stand against a neighbour's lot, or None if it is young or has no walls of stone or brick."""
    level = [shapely.make_valid(shapely.Polygon(p[:, :2])) for _, p in b.faces if np.ptp(p[:, 2]) < .5 * np.ptp(p[:, :2], axis=0).min() and p[:, 2].mean() > 5]
    if not level or b.name in NOT: return None
    own = shapely.buffer(shapely.union_all(level), .05); at = shapely.transform(own, lambda c: c + (b.x, b.y)); near = tree.query(at.buffer(6)); shared = shapely.area(shapely.intersection(houses[near], at)); mine = (shared > .45 * shapely.area(houses[near])) | (shared > .4 * at.area)
    year = max((years[i] for i, s in zip(near, shared) if s > .4 * at.area), default=0)
    if year > 1946 or not year and b.name not in UNDATED: return None
    others = shapely.union_all(houses[near[~mine]]); walls = []; stone, whole = 0, 0; has = lambda g, q: sum(shapely.contains_xy(g, *z) for z in q)
    for i, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; area = np.linalg.norm(n); s = STYLES[i] if i else None
        if np.ptp(p[:, 2]) < 4 or area < 15 or abs(n[2]) > .1 * area: continue
        d = n[:2] / np.hypot(*n[:2]); t = np.array([-d[1], d[0]]); u = p[:, :2] @ t; low, high = u.min(), u.max(); c = p[:, :2].mean(0); c = c - t * (c @ t)
        if high - low < 4: continue
        whole += area
        if not s or s[2] or s[11] >= .15 or s[21] <= .05: continue
        stone += area; q = [c + t * (low + (high - low) * k) for k in (.2, .5, .8)]; one, two = has(own, [z + d * 1.2 for z in q]), has(own, [z - d * 1.2 for z in q])
        if min(one, two) > 1 or max(one, two) < 2: continue
        if has(others, [z + (-d if one > two else d) * 1.8 + (b.x, b.y) for z in q]) > 1: walls.append((c + t * low, c + t * high))
    if stone < .5 * whole: return None
    out = []
    for a, z in sorted(walls, key=lambda w: -np.hypot(*(w[1] - w[0]))):   # parts of a longer one go without saying
        if not any(held(np.array([a, z]), np.array(w[:2]), np.array(w[2:]) - w[:2]) for w in out): out.append([round(float(v), 1) for v in (*a, *z)])
    return out or None


if __name__ == '__main__':
    path, *files = sys.argv[1:]; f = [q for q in json.load(open(path))['features'] if q['geometry']]; houses = np.array([shapely.make_valid(shapely.transform(shapely.from_geojson(json.dumps(q['geometry'])), lambda c: (c + (73.95, -40.73)) * (84478, 111049))) for q in f])
    json.dump({}, open(FILE, 'w')); years = [int(q['properties'].get('construction_year') or 0) for q in f]; tree = shapely.STRtree(houses)   # emptied first, so that the walls are looked at as they were drawn
    found = {b.name: w for m in files for b in importlib.import_module(m).buildings() if (w := find(b, houses, years, tree))}; json.dump(dict(sorted(found.items())), open(FILE, 'w'), separators=(',', ':'), ensure_ascii=False); print(len(found), 'buildings,', sum(map(len, found.values())), 'walls')
