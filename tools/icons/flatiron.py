"""Ladies' Mile, Madison Square, NoMad, Gramercy and Murray Hill: the lofts, hotels and apartment houses of 28 to 75 m between 14th and 40th Street, Third and Seventh Avenue. The towers there are in midtown_west.py, midtown_east.py and midrise.py.

Measured: shape, steps and heights (the city's 3-D model), which walls look onto a street (the city's footprints and street lines).
On record: what the fronts of the buildings in the two historic districts are made of, and often the colour of their brick and of the walls towards the neighbours (designation reports LP-1609 and LP-2097 of the Landmarks Preservation Commission).
For the others the front's tone is the one that the aerial photos of 2019 to 2024 gave for it (tools/walls), nearest in PAINT. Made up or by eye: the plan of windows, its floors, cornices, soot, and the brick of sides that no report describes.

One row for each building in flatiron-rows.txt. Hundreds of them share the few walls here: a colour in PAINT, a plan of windows in PLANS and one of a few heights of floors.
"""
import os

import numpy as np
import shapely

from kit import NAMES, Building, Model, ccw, dressed, style
from midrise import inner, shell

# Colours give back the share of light that a wall with its soot does: limestone .3 to .35, new white brick .55, red brick .15 to .2, brownstone .1
PAINT = dict(white='bab7af', pale='aaa69b', lime='948f86', ash='7a7771', sand='918a7b', buff='847969', gold='81715c', tan='716455', orange='7a604f', rose='816b60', red='6e5047', wine='573f39', brown='564a40', stone='635244', grey='6a6967', dark='444240', black='26282a', pink='978377', concrete='868279', steel='868b8f', copper='455a50', rust='463a33', iron='2f3331', gilt='a07a34')
FOOT = dict(sand='lime', buff='tan', gold='tan', orange='red', rose='red', wine='red', brown='tan', stone='tan', pink='lime', grey='ash', dark='iron', black='iron', concrete='ash', steel='ash', white='pale')   # what the lowest two floors are made of
#          bay, window across, window up, a thicker pier every so many bays and its share
PLANS = {
    'triple': dict(bay=1.85, x=(.06, .94), y=(.24, .86), every=3, thick=.34, deep=.4),       # a wide bay from pier to pier with three sashes: the loft of 1900 to 1915
    'pair': dict(bay=2.15, x=(.12, .88), y=(.22, .82), every=2, thick=.36, deep=.4),         # two sashes between brick piers
    'broad': dict(bay=5.6, x=(.09, .91), y=(.16, .84), deep=.45),                          # one wide window, as from Chicago
    'one': dict(bay=2.7, x=(.27, .73), y=(.2, .78), deep=.35),                            # single windows: offices, hotels
    'steel': dict(bay=1.7, x=(.02, .98), y=(.26, .88), every=4, thick=.2, deep=.3),          # steel sash in thin brick: the workshops of the 1920s
    'iron': dict(bay=1.5, x=(.1, .9), y=(.12, .86), deep=.5),                              # cast-iron fronts
    'home': dict(bay=3.3, x=(.31, .69), y=(.27, .77), deep=.3),                           # apartment houses before the war
    'wide': dict(bay=4., x=(.15, .85), y=(.34, .82), deep=.12),                           # white brick of 1950 to 1975
    'new': dict(bay=2.9, x=(.1, .9), y=(.12, .9), deep=.2),                               # brick or stone round big panes, since 1985
    'glass': dict(bay=1.5, x=(.04, .96), y=(.13, .98)),
}


def wall(paint, plan, floor, sill=None):
    """A front; those that look alike are one."""
    n = f'flatiron {paint} {plan} {floor} {sill or ""}'
    if n in NAMES: return n
    if plan == 'glass': return style(n, PAINT[paint], '30383d', PAINT[sill or 'iron'], floor=floor, shine=.35, gloss=1, vary=.35, **PLANS[plan])
    return style(n, PAINT[paint], '23282b', PAINT[sill] if sill else near(paint) if plan in ('one', 'home', 'wide', 'new') else None, floor=floor, gloss=.65, vary=.6, **PLANS[plan])


def near(paint): return ''.join(f'{round(int(PAINT[paint][i:i + 2], 16) * .93):02x}' for i in (0, 2, 4))   # the same wall between two floors; where it is exactly the same, icons.js makes dark panels of it


def bare(paint): n = f'flatiron {paint}'; return n if n in NAMES else style(n, PAINT[paint], kind='solid')


def brick(paint, floor, yard):
    """Common brick with few windows on the line to the neighbour, more on the yard."""
    floor = 3.8; n = f'flatiron {paint} {"yard" if yard else "line"}'
    return n if n in NAMES else style(n, PAINT[paint], '24282b', near(paint), floor=floor, gloss=.5, vary=.65, deep=.15, bay=2.7 if yard else 7.5, x=(.2, .8) if yard else (.43, .57), y=(.24, .8))


def house(name, bin_, high, turn, free, floor, front, plan, trim, side, more=''):
    """high: the main roof; free: the sides with a street, in the house's own axes; trim: the colour of base, top and cornice band. more: words, see below."""
    more = dict(w.split('=') if '=' in w else (w, '') for w in more.split()); faces, g, mid = Model.read(bin_); faces = faces or shell(g, high); a = np.radians(turn); inv = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    inside = inner(faces, inv, mid); q = (np.concatenate([np.array(p.exterior.coords)[:, :2] for p in shapely.get_parts(g) if p.geom_type == 'Polygon']) - mid) @ inv
    top = int((high - .5) / floor + 1e-6) * floor; foot = 6.4 if floor < 3.4 else 7.8 if floor < 4 else 8.7; base = max(int(more.get('base', 3)) * floor, foot); crown = top - int(more.get('top', 2)) * floor; sill = more.get('sill'); shaft, stone = wall(front, plan, floor, sill), wall(trim, more.get('plan', plan), floor, sill if trim == front else None)
    cuts = [z for z in (base if trim != front or 'plan' in more else None, crown if trim != front and 'top' in more else None, top) if z]
    rear = dict(zip('NESW', 'SWNE')).get(free)   # behind a house with one front lies a yard, and there the workshops had nearly as many windows as in front
    lot, yard, attic, shed = brick(side, floor, False), brick(side, floor, True), bare(trim), bare(more.get('shed', side))
    def out(n, c, z):
        """Outward direction of a wall, by where there is a roof above."""
        d = np.array(n[:2]) / max(np.hypot(n[0], n[1]), 1e-6); s = [any(h > z and r.contains(shapely.Point(c[:2] + d * e)) for h, r in inside) for e in (.5, -.5)]; return d if s[1] and not s[0] else -d if s[0] and not s[1] else d * np.sign(d @ np.array(c[:2]) or 1)
    def pick(z, n, c, low, high_, area):
        if abs(n[2]) > .97: return None
        if abs(n[2]) > .12: return bare(more['slope']) if 'slope' in more else None if abs(n[2]) > .6 else shed
        d = out(n, c, z); j = int(abs(d[1]) > abs(d[0])); way = ('EW', 'NS')[j][0 if d[j] > 0 else 1]; edge = (q @ d).max() - np.array(c[:2]) @ d
        if low > high - .6 and high_ - low < 12: return shed   # stairs, lifts and tanks on the roof
        if way in free and edge < 11 or 'all' in more: return attic if z > top and high_ < high + 2.5 else stone if z < base or z > crown and 'top' in more else shaft
        return lot if edge < 1.2 and way != rear else yard
    b = dressed(name, faces, mid, pick, turn, 1.2, cuts); b.foot = (PAINT[FOOT.get(trim, trim)], foot)
    if 'bare' not in more: cornice(b, high, top, free, bare(more.get('cornice', trim)), float(more.get('out', 1.)))
    return b


def cornice(b, high, top, free, look, out):
    """A ledge along the street fronts, just below the edge of the roof: four faces for each straight piece."""
    lines = {}
    for i, p in b.faces:
        if not i or abs(p[:, 2].max() - high) > 2.4 or np.ptp(p[:, 2]) < .3 or p[:, 2].min() < top - .3: continue
        u = p[:, :2]; k = np.argmax([np.hypot(*(v - u[0])) for v in u]); t = u[k] - u[0]; l = np.hypot(*t)
        if l < 3: continue
        t = t / l; n = np.array([t[1], -t[0]]); lines.setdefault((*np.round(n if n @ u[0] > 0 else -n, 1), round(abs(n @ u[0]))), []).append((p, n if n @ u[0] > 0 else -n))
    own = np.radians([90, 0, 270, 180]) ; axes = dict(zip('NESW', np.c_[np.cos(own), np.sin(own)] @ b.R))
    for l in lines.values():
        n = l[0][1]
        if max((n @ axes[w] for w in free), default=0) < .8: continue
        p = np.concatenate([q for q, _ in l]); t = np.array([-n[1], n[0]]); u = p[:, :2] @ t; o = (p[:, :2] @ n).mean(); a, c = u.min() - out * .5, u.max() + out * .5; z = p[:, 2].max(); lo = z - min(1.5, max(.8, (z - top) * .7)); at = lambda s, v, h: (*(t * s + n * (o + v)), h); f = lambda *q: b.faces.append((NAMES[look], np.array(q)))
        f(at(a, out, lo), at(c, out, lo), at(c, out, z), at(a, out, z)); f(at(a, out, z), at(c, out, z), at(c, 0, z), at(a, 0, z)); f(at(a, 0, lo), at(c, 0, lo), at(c, out, lo), at(a, out, lo)); f(at(a, 0, lo), at(a, out, lo), at(a, out, z), at(a, 0, z)); f(at(c, out, lo), at(c, 0, lo), at(c, 0, z), at(c, out, z))


def buildings():
    rows = [l.split('|') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flatiron-rows.txt')) if l.strip() and l[0] != '#']
    return [house(r[0].strip(), int(r[1]), float(r[2]), float(r[3]), r[4].strip(), float(r[5]), *(v.strip() for v in r[6:])) for r in rows]
