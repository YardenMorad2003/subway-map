"""Hoboken, Newport, Exchange Place, Journal Square, The Beacon and the cliff up to Fort Lee: what still stood there as plain blocks and shows from the air.

jersey.json has for each building its steps: [height, outlines]. Along the water (east of about Jersey Avenue) they were read out of the laser scan of 2014, which also shows machine floors, courts and set-backs; the outlines are OpenStreetMap's and Overture's.
Later buildings and those further inland are in no free scan: their height is OpenStreetMap's or 3.1 m for each floor, and the steps of 55 Hudson Street, the Journal Square Urby and The Beacon are guesses after photographs. Four more towers (Vantage's second, 351 Marin Boulevard, Bisby, Sip Avenue) stood there as wide as their lot; how thick the tower on the podium is follows from their number of flats.
Colours and windows were read off photographs by eye, never measured; the ground floors are made up.
"""
import json
import os

import numpy as np
import shapely
import shapely.affinity

from boroughs import W, bands, bare, brick, grid, panes
from kit import Building
from parts import stacked

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jersey.json')))
WHITE, STONE, TAN, GREY, DARK = 'dddcd4', 'd3c6ab', 'b59f7c', 'a5a6a3', '4a4d50'


def built(name, *looks, side=None, change=None):
    """looks: (up to this height, wall), ..., wall for the rest. side(direction, middle of the wall, low) may choose another one."""
    x, y, rows = LIST[name]; rows = [(z, shapely.union_all([shapely.Polygon(r[0], r[1:]).buffer(0) for r in parts])) for z, parts in rows]; rows = change(rows) if change else rows
    *cuts, rest = looks; tops = [z for z, _ in cuts]; walls = [w for _, w in cuts] + [rest]; b = Building(name, x, y, 0); low = 0; blocks = []
    for z, g in rows:
        edges = [low, *[t for t in tops if low < t < z], z]
        for lo, hi in zip(edges, edges[1:]): blocks += [(q, lo, hi, hi, '', None, False, str(sum(t <= lo for t in tops)), '') for q in shapely.get_parts(g) if q.geom_type == 'Polygon']
        low = z
    for p, tag, _ in stacked(blocks):
        if tag is None or not tag.isdigit(): b.face(p, None); continue
        look = walls[int(tag)]
        if side: d = p[1] - p[0]; look = side(np.degrees(np.arctan2(-d[0], d[1])) % 360, p.mean(0), p[:, 2].min()) or look
        b.face(p, look)
    b.rows = rows; return b


def hip(b, g, low, rise, look, share=.0):
    """A pyramid, or with share a hip roof with a flat top, on the box around g."""
    c = np.array(shapely.oriented_envelope(g).exterior.coords)[:4]; m = c.mean(0); top = m + (c - m) * max(share, .03); q = shapely.Polygon(c).exterior.is_ccw; c, top = (c, top) if q else (c[::-1], top[::-1])
    for i in range(4): j = (i + 1) % 4; b.face([(*c[i], low), (*c[j], low), (*top[j], low + rise), (*top[i], low + rise)], look)
    b.face([(*p, low + rise) for p in top], look)


def hoboken():
    brown, pale = brick('9a5341', '3b464d', floor=3.9, bay=3.1, x=(.18, .82), y=(.26, .8)), grid('d6cfc0', '46525a', floor=3.9, bay=3.1, x=(.16, .84), y=(.26, .84)); out = []
    for n in ('I', 'II'):
        b = built(f'Waterfront Corporate Center {n}', (6.5, W('8d8a83', '333c42', bay=5, floor=5.5, x=(.12, .88), y=(.1, .84), deep=.5)), (31.5, brown), (54.6, pale), bare('b9b6ad')); z, g = b.rows[-1]; [hip(b, q, z, 5, bare('b8bdbd', .1)) for q in shapely.get_parts(g) if q.area < 260 and q.centroid.x > 0]; out.append(b)   # the lantern over the door on the river
    out.append(built('Waterfront Corporate Center III', (6, W('8d8a83', '333c42', bay=5, floor=5, x=(.1, .9), y=(.1, .86))), (23, W('9b5744', '465a66', 'd8d4ca', bay=4.4, floor=4, x=(.1, .9), y=(.2, .9))), (46.5, W('e3e3de', '5f7f92', bay=3., floor=3.9, x=(.08, .92), y=(.2, .96), gloss=.95, shine=.2)), panes('c9d3d6', '6d8c9d', floor=3.9), side=lambda d, c, z: panes('b7c6cc', '587789', floor=3.9) if 6 < z < 40 and abs(c[1]) < 9 and np.hypot(*c[:2]) > 15 else None))
    tan, red = W('c9b490', '444a4c', bay=3.6, floor=2.85, x=(.14, .86), y=(.3, .84), deep=.5), brick('a35c47', '40494e', bay=3.2, floor=3., x=(.2, .8), y=(.24, .8)); out += [built(f'Marine View Plaza {n}', (5, W('a89a84', '30363a', bay=3.6, floor=4.6, x=(.1, .9), y=(.1, .8), deep=.6)), tan) for n in ('I', 'II')]
    out += [built(f'333 River Street {n}', (5, W('cbbd9f', '3f474b', bay=3.6, floor=4.4)), (35, red), W('d8cbb1', '454e53', bay=3.2, floor=3)) for n in ('south', 'north')]
    b = built('2 Hudson Place', (5, W('cbb994', '3f474b', bay=4, floor=4.6, x=(.15, .85))), brick('a8644b', '3f484d', bay=3, floor=3.8, x=(.18, .82), y=(.2, .84)), change=lambda r: r[:-1] + [(31.7, r[-2][1])]); hip(b, b.rows[-1][1], 31.7, 6, bare('7fa694'), .42); out.append(b)
    glass = W('c9ced0', '4b6b70', '5d7f82', bay=1.55, floor=3.05, x=(.06, .94), y=(.14, .95), gloss=1, shine=.35, vary=.5); fins = W('e6e7e3', '587076', bay=2.7, floor=3.05, x=(.24, .76), y=(.08, .96), gloss=.9, deep=.4)
    out += [built(n, (7, panes('8f9696', '39474b', floor=6.5, bay=2)), glass, side=lambda d, c, z: fins if z > 6 and abs(np.cos(np.radians(d - 118))) > .8 else None) for n in ('Harries Tower, Stevens Institute', 'Stevens residence tower')]
    out.append(built('Howe Center', (9, W('b8b4aa', '3a4348', bay=4, floor=4.2, x=(.1, .9))), W('e2ded2', '4c5a62', bay=2.4, floor=3.3, x=(.26, .8), y=(.1, .9), deep=.45)))
    tea = W('ddd3bd', '55656a', '9aa08f', bay=5.6, floor=4.2, x=(.08, .92), y=(.2, .86), gloss=.6, vary=.6); out += [built(f'Hudson Tea {n}', (5, W('cbbfa6', '3c4548', bay=5.6, floor=5, x=(.12, .88))), tea) for n in ('north', 'south')]
    loft, cream = W('8e4b3a', '45535a', 'cbbd9f', bay=4.6, floor=3.5, x=(.12, .88), y=(.18, .86), gloss=.75), W('d6c7a8', '4a565c', bay=3.6, floor=3.2, x=(.16, .84), y=(.2, .84), gloss=.7)
    out += [built('Harborside Lofts at Hudson Tea', (6, W('c9bb9e', '3e474b', bay=4.6, floor=5.2, x=(.12, .88))), (37, loft), cream), built('1700 Park Avenue', (13.4, W('b7a889', '434c50', bay=4.4, floor=4.2)), W('8a4d3c', '48565c', 'c8ba9c', bay=3.8, floor=3.4, x=(.12, .88), y=(.2, .86)))]
    out += [built(n, (5, W('cdbfa3', '3e474b', bay=4, floor=4.6, x=(.12, .88))), (high, wall), cream) for n, high, wall in (('1450 Garden Street', 34, brick('94503d', '434e54', bay=3.3, floor=3.1, x=(.18, .82), y=(.2, .82))), ('1450 Washington Street', 32, brick('9c5a46', '434e54', bay=3.3, floor=3.1, x=(.18, .82), y=(.2, .82))), ('1400 Hudson Street', 32, W('a08e78', '49555b', bay=3.4, floor=3.2, x=(.14, .86), y=(.2, .86), gloss=.8)))]
    max_ = brick('a2604a', '47545a', bay=3.4, floor=3.05, x=(.16, .84), y=(.2, .84), gloss=.7)
    out += [built(n, (9, W('d3c5a8', '3f484c', bay=3.6, floor=4.2, x=(.14, .86))), (33, max_), cream) for n in ('1100 Maxwell Place', 'Maxwell Place, 1025', 'Maxwell Place, 1125', 'Shipyard Lane, 14th Street')]
    ship = brick('ad6a4e', '46525a', bay=3.3, floor=3.05, x=(.18, .82), y=(.22, .82)); out += [built(n, (9, W('d6c8ab', '3f484c', bay=3.6, floor=4.2, x=(.16, .84))), (33, ship), cream) for n in ('Maxwell Place south', 'The Shipyard, Constitution Court', 'The Shipyard, Independence Court')]
    out.append(built('Machine shop corner', (9, W('d6c8ab', '3f484c', bay=3.6, floor=4.2)), brick('9a5440', '434e54', bay=3.3, floor=3.05, x=(.18, .82)))); out.append(built('The Doric', (6, W('b3a893', '343b3f', bay=4, floor=5)), W('cdbd9e', '474e50', bay=3.9, floor=2.85, x=(.12, .88), y=(.32, .86), deep=.7)))
    return out


def newport():
    teal = bands('e3e0d6', '4f8a88', floor=3.95, bay=1.7, y=(.42, .9), gloss=.9); foot = W('c2beb4', '39474b', bay=5, floor=5.6, x=(.12, .88), y=(.1, .84), deep=.6); tube = panes('6f9ca0', '3f7f88', floor=3.95, bay=1.3); cap = bare('d9d6cc'); out = []
    out.append(built('570 Washington Boulevard', (6, foot), (54, teal), W('dcd9cf', '4f8a88', bay=6, floor=8, x=(.2, .8), y=(.2, .6)), side=lambda d, c, z: tube if c[0] < -31 and abs(c[1] - c[0] * -.09) < 9 and z > 5 else None))   # the round bay of glass on the boulevard
    out.append(built('499 Washington Boulevard', (6, foot), (62.6, teal), bare('5f8f7f')))
    out.append(built('111 Town Square Place', (6, foot), (64.6, teal), bare('cfc9bb'), side=lambda d, c, z: W('a98a72', '3f7f88', bay=7, floor=3.95, x=(.14, .86), y=(.1, .95), gloss=1) if z > 64 and abs(c[0]) < 16 else None))
    out.append(built('Garage behind 575 Washington Boulevard', bands('c3beb2', '2f3335', floor=3.2, bay=8, y=(.4, .9), gloss=.1)))
    out.append(built('Aquablu', (12, W('b9bdbd', '3f5059', bay=3, floor=5.6)), W('cfd9dc', '5b8ba0', '86a7b4', bay=1.6, floor=3.05, x=(.05, .95), y=(.18, .96), gloss=1, shine=.35, vary=.5), side=lambda d, c, z: W('d9d3c4', '5b7f90', bay=3.2, floor=3.05, x=(.2, .8), y=(.2, .86)) if z > 11 and abs(np.cos(np.radians(d - 84))) > .9 else None))
    out.append(built('The Beach at Newport', (10, W('b7b0a2', '3f4b51', bay=3.4, floor=4.6)), W('d8d6cd', '587a8b', '9fb0b5', bay=2.6, floor=3.1, x=(.12, .88), y=(.18, .9), gloss=.95, shine=.15)))
    out.append(built('Bisby at Newport', (10, W('8a8781', '3a464c', bay=3.4, floor=4.6)), W('6d747a', '4f6c7b', 'c9ccca', bay=3., floor=3.1, x=(.1, .9), y=(.16, .92), gloss=1, shine=.2)))
    out.append(built('485 Marin Boulevard', (8, W('a39a8b', '3a4449', bay=4, floor=4)), W('b98d72', '4b5a62', 'd6cbb6', bay=3.4, floor=3.1, x=(.16, .84), y=(.2, .86), gloss=.8)))
    out.append(built('Sonesta suites', (33, brick('a5583f', '434d52', bay=3.6, floor=3., x=(.24, .76))), W('dcd8cc', '434d52', bay=3.6, floor=3.), change=None))
    return out


def exchange_place():
    out = []; lime = lambda wall: ((11.5, W(wall, '333d44', bay=5.4, floor=5.6, x=(.18, .82), y=(.1, .84), deep=.7)), (42.5, grid(wall, '3d474d', floor=3.9, bay=2.9, x=(.2, .8), y=(.24, .8), deep=.35)), (48.6, W(wall, '333d44', bay=2.9, floor=6, x=(.16, .84), y=(.1, .8), deep=.5)), bare('b9b2a2'))   # its top floor has tall round-headed windows
    out += [built('70 Hudson Street', *lime('d0c2a6')), built('90 Hudson Street', *lime('d6c9ae')), built('15 Exchange Place', *lime('ddd1b8')[:-1], bare('cfc4ad')), built('1 Exchange Place', (11.7, W('d9ccb2', '39434a', bay=4, floor=5.4, x=(.2, .8), y=(.12, .84), deep=.5)), W('cfc6b4', '50646f', bay=2.8, floor=3.4, x=(.2, .8), y=(.2, .84)))]
    rust = brick('b0674a', '46545b', floor=3.3, bay=3.3, x=(.2, .8), y=(.26, .82), gloss=.7); out.append(built('Hyatt Regency on the pier', (14.2, W('d9cdb4', '3f4c53', bay=5, floor=4.6, x=(.08, .92), y=(.24, .86))), rust))
    graphite, base, white = W('50555a', '46606e', bay=4.2, floor=4.1, x=(.1, .9), y=(.12, .9), gloss=.95, deep=.4), W('cdc1a8', '39444b', bay=3.4, floor=4.3, x=(.1, .9), y=(.26, .82), deep=.4), W('e4e4df', '55707e', bay=3., floor=4.1, x=(.1, .9), y=(.12, .92), gloss=.95, deep=.4)
    out.append(built('Harborside 1, 2 and 3', (17.4, base), (38, graphite), bands('dfdfd8', '4f7d7c', floor=2.6, bay=1.7, y=(.4, .92)), side=lambda d, c, z: white if 17 < z < 38 and (abs(c[1] + 118) < 26 or abs(c[1] - 60) < 14) and 60 < d < 200 else None))   # clad anew in 2021: dark frames, white ones at the entrances
    out.append(built('Harborside 4A', (25, bands('b9b2a4', '2f3436', floor=3.2, bay=7, y=(.4, .9), gloss=.15)), (36.4, W('b2a899', '4c6069', bay=3.2, floor=3.8, x=(.1, .9), y=(.3, .86))), bare('b5b2aa')))
    out.append(built('30 Montgomery Street', (7, W('b9ab93', '333c41', bay=5, floor=6, x=(.12, .88), y=(.1, .84))), (60.6, W('d9d4c6', '4c6a72', bay=3.2, floor=3.9, x=(.1, .9), y=(.36, .88), gloss=.85, deep=.3)), bare('cbc6b9'))); out.append(built('95 Greene Street', (6, W('a99f8d', '333c41', bay=5, floor=5.4)), (35.2, W('9a5a45', '485a62', 'cdbfa3', bay=4.2, floor=3.9, x=(.1, .9), y=(.26, .84))), bare('b5b2aa')))
    dark = W('58758c', '3d5a70', '4a667c', bay=1.5, floor=3.05, x=(.05, .95), y=(.18, .97), gloss=1, shine=.35, vary=.45); mid = W('c6baa2', '42505a', bay=4.2, floor=4.4, x=(.12, .88), y=(.14, .88), deep=.5)
    out.append(built('55 Hudson Street', (27.2, mid), (189, dark), panes('9fb2bd', '587b90', floor=5, bay=1.5)))   # opens in 2027; stood here as one block as wide as its lot
    out.append(built('Vantage, second tower', (18, W('a89f90', '414d55', bay=4, floor=4.4, x=(.12, .88))), W('7f929d', '56758a', '6a8293', bay=1.5, floor=3.05, x=(.04, .96), y=(.2, .96), gloss=1, shine=.3)))
    out.append(built('International Financial Center', (9, W('d0c7b2', '3b464c', bay=4.6, floor=4.4, x=(.1, .9))), (85, W('dcd3be', '3a464e', floor=3.9, bay=5.2, x=(.08, .92), y=(.46, .78), gloss=.85, deep=.2)), W('dcd3be', '30383c', bay=7, floor=7, x=(.14, .86), y=(.3, .62), deep=.8)))
    out.append(built('351 Marin Boulevard', (24, W('8f8a80', '414d55', bay=4, floor=4., x=(.12, .88))), W('9aa3a6', '56707f', '7f8d93', bay=2.9, floor=3.05, x=(.1, .9), y=(.16, .92), gloss=.95, shine=.2)))
    out.append(built('Paulus Hook Towers', (5, W('b9ad98', '39434a', bay=4, floor=4.6)), W('c4ae8d', '454d50', bay=3.3, floor=2.8, x=(.18, .82), y=(.3, .84), deep=.4))); out.append(built('Warren Street lofts', (5, W('c9bb9e', '3e474b', bay=4, floor=4.6)), brick('96513e', '434e54', bay=3.6, floor=3.3, x=(.16, .84), y=(.2, .84))))
    return out


def journal_square():
    dark, light, rust = W('6b6c6b', '46525a', bay=3.4, floor=3.6, x=(.14, .86), y=(.16, .88), deep=.4), W('d8cfbb', '46565f', bay=1.8, floor=3.1, x=(.2, .8), y=(.12, .95), gloss=.9, deep=.3), W('a3543f', '46565f', bay=2.9, floor=3.1, x=(.14, .86), y=(.18, .9), gloss=.9)
    out = [built('Journal Square Urby', (36, dark), light, side=lambda d, c, z: None if z < 36 else rust if 100 < (d - 0) % 360 < 250 else None)]
    out += [built(f'Journal Square tower, {n}', (14, W('7c7a75', '39444a', bay=4, floor=4.4, x=(.12, .88))), w) for n, w in (('Pavonia Avenue', W('c9cbc8', '4f6875', '8f999c', bay=2.8, floor=3.1, x=(.12, .88), y=(.16, .92), gloss=.95, shine=.15)), ('Cottage Street', W('8c918f', '4b606b', bay=2.9, floor=3.1, x=(.14, .86), y=(.18, .9), gloss=.9)), ('Sip Avenue', W('b8a48b', '4a5a63', 'dad4c6', bay=3., floor=3.1, x=(.14, .86), y=(.18, .88), gloss=.9)))]
    old = W('b8a27c', '39403f', 'a8926d', bay=3.4, floor=3.35, x=(.32, .68), y=(.28, .78), gloss=.5, vary=.6, deep=.25); top = W('b8a27c', '39403f', bay=3.4, floor=6.7, x=(.4, .6), y=(.1, .62), gloss=.4, deep=.3); base = W('c2ad88', '39403f', bay=3.4, floor=4.6, x=(.26, .74), y=(.2, .8), deep=.4)
    for n in ('Tower', 'Capitol', 'Orpheum', 'Mercury', 'Paramount', 'Hialeah'):   # Art Deco, 1928 to 1941: tan brick, small windows, blind battlements on every step
        b = built(f'The Beacon, {n}', (9, base), old); z = b.rows[-1][0]; out.append(b)
        for h, g in b.rows:   # the brick rises above the roof at the corners of every step
            c = np.array(shapely.oriented_envelope(g).exterior.coords)[:4]
            for p in c:
                q = p + (c.mean(0) - p) / np.hypot(*(c.mean(0) - p)) * 2.2
                if shapely.buffer(g, .3).contains(shapely.Point(*q)): b.prism(shapely.affinity.rotate(shapely.box(q[0] - 1.6, q[1] - 1.6, q[0] + 1.6, q[1] + 1.6), np.degrees(np.arctan2(*(c[1] - c[0])[::-1])), origin='center').exterior.coords[:-1], h - .1, h + 2.2, bare('b39d78'), bare('8f8168'))
    out.append(built('2 Journal Square', (4.6, W('cfcdc6', '2f3b45', bay=4, floor=4.6, x=(.06, .94), y=(.1, .8))), bands('dfdfda', '34506b', floor=4., bay=1.6, y=(.46, .96), gloss=.95))); out.append(built('26 Journal Square', (9, W('cfc8b8', '3b454b', bay=3.6, floor=4.5)), W('d9d3c4', '4a555a', 'b9b4a8', bay=2.9, floor=3.6, x=(.26, .74), y=(.2, .84), deep=.3)))
    out.append(steps()); red = W('b6a688', '3f4647', bay=3., floor=3.7, x=(.3, .7), y=(.24, .78), deep=.3)
    b = built('The Beacon, Margaret Hague hospital', (4.6, base), red); out.append(b); out.append(built('The Beacon, Margaret Hague hospital east', (4.6, base), red)); return out


def steps():
    """The former Pollak hospital: from a slab of 19 floors two wings come down floor by floor, like stairs."""
    old = W('b8a27c', '39403f', bay=3.2, floor=3.4, x=(.2, .8), y=(.28, .78), gloss=.5, vary=.6, deep=.25)
    def change(rows):
        z, g = rows[0]; e = np.array(shapely.oriented_envelope(g).exterior.coords)[:4]; a = min((np.degrees(np.arctan2(*(e[1] - e[0])[::-1])) % 90 + k * 90 for k in range(4)), key=lambda t: abs((t - 55 + 180) % 360 - 180)); q = shapely.affinity.rotate(g, -a, origin=(0, 0)); w, s, o, n = q.bounds; deep = o - w; out = []
        for k in range(12): out.append((z - 3.4 * (11 - k), shapely.affinity.rotate(q & shapely.box(w + (deep - 17) * (k / 11.5), s - 1, o + 1, n + 1), a, origin=(0, 0))))
        return out
    return built('The Beacon, Criterion', (4.6, W('c2ad88', '39403f', bay=3.2, floor=4.4, x=(.2, .8), deep=.4)), old, change=change)


def palisades():
    """The towers on the cliff from Weehawken to Fort Lee. Their walls were read off the state's aerial photo of 2020, which shows them aslant, and off photographs; bays are guesses."""
    slab = lambda wall, glass='3d4549', **k: W(wall, glass, **{**dict(bay=3.7, floor=2.85, x=(.12, .88), y=(.32, .88), gloss=.6, deep=.6), **k}); foot = W('aaa394', '333a3e', bay=4, floor=4.8, x=(.12, .88), y=(.1, .82), deep=.5); out = []
    white, tan, long_ = slab('dcd8cd', x=(.14, .62)), slab('c8b592'), bands('d3d0c6', '394349', floor=2.9, bay=3.6, y=(.34, .95), gloss=.7, deep=.7)
    out += [built(f'Horizon House {k}', (4.8, foot), white) for k in range(1, 6)] + [built(f'Mediterranean Towers {k}', (4.8, foot), slab('c9c8c1')) for k in ('South', 'North')] + [built(f'The Colony {k}', (4.8, foot), long_) for k in ('north', 'south')]
    out += [built('Atrium Palace', (4.8, foot), slab('bfae92', bay=6.4, x=(.08, .58))), built('Palisade Avenue apartments', (4.8, foot), slab('8b8377')), built('Cliffside Park apartments', (4.8, foot), slab('cfc3a9', bay=5, x=(.1, .9))), built('The Palisades', (4.8, foot), slab('dccdbb', bay=4.4)), built('The Palisades, lower wing', (4.8, foot), slab('dccdbb', bay=4.4))]
    out += [built('Parker Imperial', (4.8, foot), slab('c2a784', bay=3.4, x=(.2, .8))), built('The Versailles', (4.8, foot), slab('d2c3a4', bay=3.6, x=(.16, .72))), built('Tower West', (4.8, foot), bands('b9bab5', '3d474f', floor=2.9, bay=1.8, y=(.26, .94), gloss=.9, deep=.5)), built('Riviera Towers', (4.8, foot), bands('b58f6c', '3d4448', floor=2.8, bay=3.8, y=(.38, .95), gloss=.6, deep=.9))]
    out += [built('River Road apartments', (9, foot), W('d2c6ab', '3b4448', bay=3.6, floor=3.1, x=(.18, .82), y=(.22, .84), deep=.4)), built('Overlook Terrace', (4.8, foot), brick('9a4f3d', '3f484c', floor=2.85, bay=3.6, x=(.16, .84), y=(.3, .84))), built('Excel on the Hudson', (4.8, foot), slab('c3ab8b', bay=3.4, x=(.2, .8)))]
    out.append(built('Stonehenge', (4.8, foot), bands('8a7a68', '33393c', floor=2.85, bay=3., y=(.36, .95), gloss=.6, deep=.9))); return out


def buildings(): return palisades() + hoboken() + newport() + exchange_place() + journal_square()
