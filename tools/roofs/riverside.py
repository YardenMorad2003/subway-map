"""Riverside State Park, between 137th and 145th Street, lies on the roof of the North River sewage works: its halls stand on that roof, not in it, and trees grow there.

usage: python3 tools/roofs/riverside.py site/data      after tools/trees/ashore.py, before settle.py; needs numpy, shapely and opencv; safe to run again; needed again after tools/shapes/pack.py or tools/roofs/pack.py

The city's list gives the halls' heights from the park's ground, 21 m above the street, so that the map hid them inside the works. Here they are lifted onto it. The walls of the works, windows of flats
before, become plain light panels. The covered rink with its green roof is not on the list: its outline is read off the city's photo of 2024, its height (8 m) is a guess.
The lawns that the summer photo showed there (tree tops and the football field, mostly) go; tools/photo/lawns.py paints the real ones. The groves have the outlines of that photo; where in a grove each tree stands, its size and its
kind are made up. site/js/trees.js lifts them onto the roof (ROOFS).
"""
import json
import sys

import numpy as np
import shapely

from common import CELL, columns, packed, unzip
from missing import Square, far
from tight import felled, trees

FILE, KEY, X, Y = '-1_1.json', '-1_5', -2000, 10000; TREES = '-1_0.json'; DECK = 21.2; RINK = [(-493, 10672), (-520.4, 10615), (-486.8, 10598), (-458.8, 10657)]; TAN = (176, 162, 138)
GROVES = [([(-541, 10862), (-485, 10842), (-472, 10808), (-480, 10772), (-512, 10757), (-552, 10752), (-570, 10790)], [(-536, 10835), (-507, 10832), (-497, 10812), (-506, 10795), (-530, 10795), (-538, 10815)]), ([(-580, 10743), (-553, 10745), (-526, 10738), (-530, 10724), (-556, 10719), (-580, 10730)], None), ([(-507, 10749), (-465, 10759), (-481, 10723), (-490, 10728)], None),
          ([(-490, 10700), (-455, 10692), (-452, 10672), (-486, 10680)], None), ([(-668, 10672), (-648, 10683), (-630, 10668), (-622, 10625), (-640, 10614), (-672, 10628)], [(-667, 10652), (-658, 10667), (-642, 10667), (-633, 10652), (-642, 10637), (-658, 10637)]), ([(-626, 10658), (-590, 10646), (-600, 10640), (-626, 10630)], None), ([(-676, 10618), (-700, 10560), (-708, 10560), (-682, 10620)], None),
          ([(-725, 10532), (-706, 10528), (-680, 10518), (-668, 10500), (-670, 10468), (-690, 10468), (-700, 10500), (-728, 10515)], None), ([(-668, 10460), (-640, 10447), (-592, 10452), (-580, 10436), (-600, 10412), (-640, 10430), (-668, 10447)], None), ([(-458, 10750), (-446, 10766), (-428, 10764), (-420, 10746), (-430, 10724), (-450, 10726)], None), ([(-418, 10838), (-396, 10860), (-350, 10838), (-352, 10806), (-400, 10798), (-420, 10812)], None)]

site = sys.argv[1]; f = f'{site}/d/{FILE}'; d = json.load(open(f)); q = Square(d[KEY]); S, of = q.shapes(np.array([X, Y])); ring = np.flatnonzero(q.n > 2); area = shapely.area(S); works = int(np.argmax(area * shapely.dwithin(S, shapely.Point(-560, 10560), 1))); plant = S[works]; assert area[works] > 9e4
size = np.bincount(of, area); lift = [r for r in np.flatnonzero(shapely.within(shapely.point_on_surface(S), plant)) if of[r] != of[works] and size[of[r]] > 100 and q.top[ring[r]] < 200]
palette = json.load(open(f'{site}/looks.json'))['palette']; tan = min((k for k, c in enumerate(palette) if c[3] == 6), key=lambda k: sum((a - b) ** 2 for a, b in zip(palette[k], TAN))); q.wall[of[works]] = q.face[of[works]] = tan; from styles import ID; q.style[of[works]] = ID['warehouse']
corners = np.repeat(np.arange(len(q.n)), q.n); raised = np.isin(corners, ring[lift]); low = q.edge == 2; q.foot = q.foot[~raised[low]]; q.edge[raised] = 0   # inside the works they had no walls
for r in lift: q.top[ring[r]] += round(DECK * 10); q.style[of[r]] = ID['warehouse']; q.wall[of[r]] = q.face[of[r]] = tan
rink = shapely.Polygon(RINK); new = not any(q.top[ring[r]] > 250 for r in np.flatnonzero(shapely.contains(S, shapely.point_on_surface(rink))))
if new: q.add([(np.round((np.array(RINK) - (X, Y)) * 10).astype(np.int64), np.zeros(4), DECK + 8, np.zeros(4, bool))], tan, tan, 0, ID['warehouse'])
d[KEY] = q.text(); json.dump(d, open(f, 'w'), separators=(',', ':'))
if lift or new: far(site, [(S[r], q.top[ring[r]] / 10) for r in lift if area[r] > 400] + [(rink, DECK + 8)] * new)

f = f'{site}/u/{FILE}'; d = json.load(open(f)); c = columns(unzip(d[KEY])); corner = np.r_[0, np.cumsum(c['ring'])]; first = np.r_[0, np.cumsum(c['rings'])]; shapely.prepare(plant); keep = ~(shapely.contains_xy(plant, c['x'] / 10 + X, c['y'] / 10 + Y) & (c['kind'] < 2))
stay = np.array([not shapely.contains_xy(plant, c['X'][a:b].mean() / 10 + X, c['Y'][a:b].mean() / 10 + Y) for a, b in zip(corner[first[:-1]], corner[first[1:]])], bool); rings = np.repeat(stay, c['rings']); spots = np.repeat(rings, c['ring'])
which = lambda k: keep if k in ('kind', 'x', 'y', 'z', 'a', 'b', 'turn', 'h', 'tone') else spots if k in 'XY' else rings if k == 'ring' else stay; out = np.array([v.sum() for v in (keep, stay, rings, spots)], '<u4').tobytes() + b''.join(v[which(k)].tobytes() if k in ('tone', 'Tone') else v[:, which(k)].tobytes() for k, v in c['bytes'].items())
assert columns(out)['S'] == stay.sum(); d[KEY] = packed(out); json.dump(d, open(f, 'w'), separators=(',', ':'))

f = f'{site}/t/{TREES}'; d = json.load(open(f)); x, y, kind = felled(d[KEY]); luck = np.random.default_rng(145); T = []; far_off = ~shapely.contains_xy(plant, x / 4096 * CELL + X, y / 4096 * CELL + Y)
halls = shapely.unary_union([S[r] for r in np.flatnonzero(shapely.within(shapely.point_on_surface(S), plant)) if of[r] != of[works]] + [rink]).buffer(2.5)
for outer, hole in GROVES:
    g = shapely.Polygon(outer, [hole] if hole else None).intersection(plant.buffer(-2)).difference(halls); a, b, e, h = g.bounds
    for _ in range(4000):
        x1, y1, size = luck.uniform(a, e), luck.uniform(b, h), int(luck.integers(7, 12))
        if shapely.contains_xy(g, x1, y1) and all((x1 - u) ** 2 + (y1 - v) ** 2 > (.33 * (size + w)) ** 2 for u, v, w in T): T.append((x1, y1, size))
T = np.array(T); n = len(T); at = lambda v, o: np.round((v - o) / CELL * 4096).astype(np.int64); d[KEY] = trees(np.r_[x[far_off], at(T[:, 0], X)], np.r_[y[far_off], at(T[:, 1], Y)], np.r_[kind[far_off], T[:, 2].astype(np.int64) | luck.choice([0, 1, 1, 2, 4, 5], n) << 4 | luck.integers(0, 2, n) << 7]); json.dump(d, open(f, 'w'), separators=(',', ':'))
print(len(lift), 'halls lifted,', 'the rink added,' if new else '', int((~stay).sum()), 'lawns taken away,', n, 'trees planted,', int((~far_off).sum()), 'stood there')
