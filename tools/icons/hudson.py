"""The towers on the New Jersey side of the Hudson from Jersey City to Fort Lee, which stood there as plain blocks, some of them 20 to 40 m too high.

hudson.json has the outlines (Overture Maps and OpenStreetMap) and for each tower the height of its roof and of the machine floor on it: from the laser scan of 2014 where it shows the tower, else from volunteers, or 2.95 m for each floor,
which is what the towers in the scan come to. Colours and windows were read off photographs by eye; `guess` marks those that were drawn without one, by what is usual for their age and kind.
"""
import json
import os

import numpy as np
import shapely

from airports import parts
from boroughs import W, bands, bare, brick, grid, panes
from kit import Building
from parts import stacked

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hudson.json')))


def tower(name, wall, base=None, foot=0., top=None, back=4.5, side=None, crown=None):
    """Walls in one style, another below `foot`, a machine floor that stands `back` metres in. side(direction, middle) may choose another style; crown is a band around the last 3 m."""
    roof, high, x, y, ring = LIST[name]; b = Building(name, x, y, 0); g = shapely.make_valid(shapely.Polygon(ring)); cuts = [0, *([foot] if base else []), *([roof - 3] if crown else []), roof]; looks = [*([base] if base else []), wall, *([crown] if crown else [])]
    blocks = [(q, lo, hi, hi, '', None, False, str(i), '') for q in parts(g) for i, (lo, hi) in enumerate(zip(cuts, cuts[1:]))]; inner = parts(shapely.buffer(g, -back, join_style='mitre'), 25)
    if high - roof > 1: blocks += [(q, roof, high, high, '', None, False, 'top', '') for q in inner]
    for p, tag, _ in stacked(blocks):
        if tag is None: b.face(p, None); continue
        look = (top or bare('a9a69e')) if tag == 'top' else looks[int(tag)] if tag.isdigit() else wall
        if side and tag.isdigit() and looks[int(tag)] is wall: d = p[1] - p[0]; look = side(np.degrees(np.arctan2(-d[0], d[1])) % 360, p.mean(0)) or wall
        b.face(p, look)
    return b


def lattice(b, look, step=10.5, wide=1.1, high=None):
    """White beams that cross in front of the glass, on every wall wider than 5 m."""
    for _, p in list(b.faces):
        if np.ptp(p[:, 2]) < 20: continue
        q = p[p[:, 2] < p[:, 2].min() + .1]; a, c = q[0], q[1]; d = (c - a)[:2]; l = np.hypot(*d); d = d / l; n = np.array([d[1], -d[0]])
        if l < 5: continue
        k = max(1, round(l / step)); s = l / k; top = p[:, 2].max(); at = lambda u, z: (*(a[:2] + d * u + n * .25), z)
        for i in range(k):
            for z in np.arange(p[:, 2].min(), top - 1, 2 * s):
                e = min(z + 2 * s, top); f = (e - z) / (2 * s) * s
                for u, v in ((i * s, i * s + f), ((i + 1) * s, (i + 1) * s - f)): b.face([at(u - wide / 2, z), at(u + wide / 2, z), at(v + wide / 2, e), at(v - wide / 2, e)], look)


def buildings():
    white, stone = bare('e4e2db'), bare('c9bfac'); concrete = W('b9ad9b', '4a5055', bay=3.7, floor=2.85, x=(.16, .86), y=(.26, .9), gloss=.6, deep=.5)
    out = [tower(f'Galaxy Towers {n}', concrete, top=bare('a89d8c'), back=6) for n in ('I', 'II', 'III')] + [tower('Galaxy Towers podium', W('b3a896', '4a5055', bay=4.2, floor=3.6, x=(.1, .9), y=(.4, .9), gloss=.6, deep=.5))]
    night = panes('5f7280', '35495a', floor=3.1, bay=1.5, gloss=1, shine=.4); out += [tower(f'The Modern ({n} tower)', night, W('8f949a', '39434b', bay=3, floor=4), 12) for n in ('south', 'north')]
    out += [tower(f'{n} Winston Towers', W('cdbfa3', '4a4a46', bay=3.9, floor=2.9, x=(.1, .9), y=(.36, .94), gloss=.4, deep=.7)) for n in (200, 300)]
    singh = tower('Singh Tower', panes('9aa9b0', '4e626d', floor=3., bay=1.5, gloss=1, shine=.3), W('a5553f', '3d454a', bay=3, floor=3.6), 11); lattice(singh, white); out.append(singh)
    out.append(tower('Troy Towers', W('d9d5ca', '4f585c', bay=3.3, floor=2.9, x=(.12, .88), y=(.34, .9), gloss=.6, deep=.5)))
    out.append(tower('Montgomery Greene', W('9c5246', '51606a', '8a8f92', bay=2.8, floor=3.05, x=(.12, .84), y=(.2, .86), gloss=.9), W('c9bba2', '3f474b', bay=3.6, floor=4.4, x=(.2, .8), y=(.12, .86), deep=.4), 17))
    cream = W('d9c7a4', '4a555c', '9a584a', bay=3.2, floor=3., x=(.16, .82), y=(.24, .82), gloss=.85); out.append(tower('Grove Pointe', W('9a584a', '4a555c', bay=3.2, floor=3., x=(.16, .82), y=(.24, .82), gloss=.85), W('dfd0b2', '4a555c', bay=3.4, floor=4., x=(.14, .84), y=(.16, .86)), 16, side=lambda d, c: cream if abs(c[1] - 4) < 9 else None))
    out.append(tower('The Hendrix', W('33484a', '4d8f8c', '2c4d4e', bay=1.6, floor=3.1, x=(.06, .94), y=(.14, .96), gloss=.9, shine=.25, vary=.9), W('3a4446', '3f5a5b', bay=3.4, floor=4, x=(.06, .94), y=(.1, .94), gloss=.9), 14))
    out.append(tower('The Morgan at Provost Square', brick('a4573f', '4c5a63', bay=2.9, floor=3.05, x=(.2, .84), y=(.2, .88)), brick('9a5540', '44525a', bay=4, floor=4.2, x=(.14, .86), y=(.12, .86)), 21, side=lambda d, c: panes('8fa3ad', '536d7c', floor=3.05, bay=1.5) if 235 < d < 325 and abs(c[0]) < 7 else None))
    out.append(tower('The One', W('8c4c3d', '434d54', 'cfc3b0', bay=3, floor=3.05, x=(.2, .8), y=(.2, .84), deep=.2), W('b9ada0', '3f484e', bay=4, floor=4.4), 26))
    out.append(tower('Mandalay on the Hudson', W('b98b76', '56636b', 'cbb9a4', bay=3.1, floor=2.75, x=(.1, .86), y=(.26, .84), gloss=.85), W('a8735e', '4a5459', bay=3.6, floor=4), 8)); out.append(tower('Portofino', W('dacdb4', '5b666a', bay=3.2, floor=3., x=(.16, .84), y=(.28, .86), gloss=.75, deep=.35), top=bare('cdb27e')))
    out.append(tower('The Westin Jersey City Newport', grid('cfc6b6', '465057', floor=2.95, bay=3.6, x=(.22, .78), y=(.24, .78), deep=.35), top=stone)); out.append(tower('SOHO Lofts', W('8f7c70', '465057', bay=4.2, floor=3.1, x=(.12, .88), y=(.2, .86), gloss=.8), W('74706c', '39434a', bay=5, floor=4.6), 9))
    long, end, porch = W('91614f', '59605f', bay=2.6, floor=2.8, x=(.05, .95), y=(.36, .82), gloss=.6, vary=.7), bare('84503f'), W('91614f', '3b3d3c', '6a5146', bay=6.3, floor=2.8, x=(.06, .94), y=(.42, .96), gloss=.35, vary=.6, deep=1.1)   # brown brick, blank at the ends, rows of balconies on the long sides
    out += [tower(n, long, W('6f5a4e', '39434a', bay=4, floor=3.6), 3.6, top=end, side=lambda d, c: end if min(abs(d - 81), abs(d - 261)) < 20 else porch if abs(c[1]) < 13 else None) for n in ('Metropolis Towers I', 'Metropolis Towers II')]
    guess = [('Montgomery Towers', brick('9f6350', bay=3.2, floor=2.75)), ('Waterside Square South', brick('a9765f', '4c585e', bay=3, floor=2.7)), ('Waterside Square North', brick('a9765f', '4c585e', bay=3, floor=2.7)),
             ('One Evertrust Plaza', bands('bda99a', '40494f', floor=4.2, bay=1.6, y=(.42, .92))), ('The Gotham', brick('a06350', '4b575d', bay=3, floor=3)), ('Parkside West', brick('a4705a', '4c585e', bay=3, floor=2.65)), ('Parkside East', brick('a4705a', '4c585e', bay=3, floor=2.65)), ('The Shore South', W('c9bca6', '586a74', bay=3, floor=2.7, x=(.12, .86), y=(.24, .88), gloss=.9)),
             ('The Shore North', W('c9bca6', '586a74', bay=3, floor=2.7, x=(.12, .86), y=(.24, .88), gloss=.9)), ('The Pacific', W('a05f4b', '4c585e', 'cfc3b0', bay=3, floor=2.85, x=(.24, .76), y=(.24, .82), deep=.2)), ('A1 Apartments', W('a9a8a3', '4e5f69', bay=2.8, floor=3.15, x=(.1, .88), y=(.2, .9), gloss=.95)), ('VYV South', panes('aab4b8', '56697a', floor=3.45, bay=1.7)), ('VYV North', panes('aab4b8', '56697a', floor=3.45, bay=1.7)),
             ('88 Regent Street', panes('99a5aa', '50636e', floor=3., bay=1.6)), ('Portside Towers West', brick('b07d66', '4c585e', bay=3, floor=3.05)), ('Portside Towers East', brick('b07d66', '4c585e', bay=3, floor=3)), ('The Laguna', W('d3d0c8', '56656e', bay=3, floor=3, x=(.1, .88), y=(.2, .9), gloss=.95))]
    return out + [tower(n, w) for n, w in guess]
