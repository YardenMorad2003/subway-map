"""The terminals and garages of LaGuardia and Kennedy, which were brown houses with rows of windows: halls of glass under white roofs, and open parking decks.

Outlines are the city's footprints (airports.json), that of Terminal 4's concourse A is traced on the city's aerial photo of 2024. Heights are the city's too, except where a line below says otherwise; how high glass, eaves, jetways and footbridges are is by eye, after photographs.
"""
import json
import os

import numpy as np
import shapely
from shapely.ops import nearest_points

from boroughs import W, bands, bare
from kit import Building, circle
from parts import stacked

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'airports.json')))


def parts(g, least=12): return [shapely.simplify(q, .7) for q in shapely.get_parts(shapely.make_valid(g)) if q.geom_type == 'Polygon' and q.area > least]


class Port:
    """One building of an airport, in the map's directions around the middle of its outline."""
    def __init__(self, name):
        self.high, x, y, ring = LIST[name]; self.g = shapely.make_valid(shapely.Polygon(ring)); self.x, self.y = x, y; self.b = Building(name, x, y, 0)
        self.glass, self.white, self.dark = W('d9dedf', '4d6470', 'c3cbcd', bay=3.6, floor=5.6, x=(.05, .95), y=(.12, .9), gloss=1, shine=.35), bare('efece2', .15, .6), bare('5b6063')

    def put(self, g, low, high, wall, roof=None):
        for f, tag, _ in stacked([(q, low, high, high, '', None, False, 'wall', '') for q in parts(g)]):
            look = roof if tag is None else self.dark if tag == 'under' else wall; look is False or self.b.face(f, look)

    def hall(self, g, high, eave=1.8, out=.7, roof=None):
        """Glass from the ground to the eaves, a white edge that stands out, the roof as the aerial photo shows it, or white where the photo is older than the building."""
        self.put(g, 0, high - eave, self.glass, False); self.put(shapely.buffer(g, out, join_style='mitre'), high - eave, high, self.white, roof)

    def gates(self, g, high, wide=3.4, roof=None):
        """A concourse: its body, and the fixed ends of the jetways, which are the narrow pieces of the outline, on their legs."""
        body = shapely.buffer(shapely.buffer(g, -wide, join_style='mitre'), wide, join_style='mitre'); self.hall(body, high, 1.4, .3, roof)
        for q in parts(g.difference(shapely.buffer(body, .2)), 14): self.put(q, 4.3, 7.4, self.white, self.white); self.b.prism(circle(*q.representative_point().coords[0], .5, 6), 0, 4.3, self.dark, False)

    def at(self, *points): return shapely.Polygon([(a - self.x, b - self.y) for a, b in points])   # a cut, given in metres on the map


def garage(name):
    p = Port(name); decks = bands('cdc8bd', '2b2d2e', floor=3.3, bay=8, y=(.36, .9), gloss=.1); p.put(p.g, 0, p.high, decks); return p.b


def bridge(p, neck, low, high):
    """A footbridge high enough for planes to pass below; its height is a guess from the planes that do."""
    p.put(neck, low, high, p.glass); [p.put(shapely.buffer(neck, .4, join_style='mitre'), a, a + .9, p.white, p.white if a > low else None) for a in (low, high - .4)]
    c = np.array(shapely.oriented_envelope(neck).exterior.coords)[:4]; l = [np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))]; a, d = ((c[0] + c[3]) / 2, (c[1] + c[2]) / 2) if l[0] > l[1] else ((c[0] + c[1]) / 2, (c[2] + c[3]) / 2)
    for t in (.12, .88):
        m = shapely.Point(*(a + (d - a) * t)); m = m if neck.contains(m) else nearest_points(neck, m)[0]; p.b.prism(circle(m.x, m.y, 2.2, 8), 0, low, p.white, False)


def laguardia():
    p = Port('LaGuardia Terminal B'); p.hall(p.g, 27, 2.6, 1.6, p.white); out = [p.b]
    for name, neck, end in (('east', [(6762, 4855), (6680, 4789), (6707, 4765), (6733, 4812), (6790, 4861)], (6790, 4872)), ('west', [(6563, 5018), (6545, 4927), (6535, 4915), (6516, 4880), (6552, 4878), (6570, 4982), (6581, 5001)], (6572, 5028))):
        q = Port(f'LaGuardia Terminal B, {name} gates'); n = q.at(*neck); rest = q.g.difference(shapely.buffer(n, .1)); q.gates(rest, 17.5, 3.4, q.white); bridge(q, q.g & n, 15.6, 23); m = shapely.Point(end[0] - q.x, end[1] - q.y); q.hall(shapely.buffer(rest, -1.5) & shapely.buffer(m, 21, quad_segs=3), 24.5, 1.6, .4, q.white); out.append(q.b)
    p = Port('LaGuardia Terminal C'); main = p.at((7150, 4372), (7205, 4412), (7252, 4352), (7284, 4378), (7312, 4356), (7388, 4283), (7420, 4296), (7450, 4236), (7424, 4190), (7352, 4186), (7302, 4236), (7262, 4262)); p.hall(p.g & main, 27, 2.4, 1.4, p.white); p.gates(p.g.difference(shapely.buffer(main, .1)), 14.5, 3.4, p.white); return [*out, p.b]


def kennedy():
    p5 = Port('JFK Terminal 5'); p5.gates(p5.g, 13.6); p4 = Port('JFK Terminal 4'); p4.hall(p4.g, 28, 2.6, 1.5); p8 = Port('JFK Terminal 8'); p8.hall(p8.g, 27.5, 2.4, 1.2); p1 = Port('JFK Terminal 1'); p1.hall(p1.g, 22.5, 2.2, 1.2); p6 = Port('JFK Terminal 6'); p6.gates(p6.g, 15, 3.4, p6.white)   # Terminal 6 opened in 2026, after the last photo: its height is a guess
    new = Port('JFK New Terminal One'); pier = new.at((13700, -9900), (13838, -9906), (14000, -9906), (14000, -10300), (13700, -10300)); new.hall(new.g.difference(pier), 23, 2.6, 1.6, new.white); new.gates(new.g & pier, 15, 3.4, new.white); arms = [Port(f'JFK Terminal 4, concourse {k}') for k in 'AB']; [a.gates(a.g, 14) for a in arms]; return [p5.b, p4.b, *(a.b for a in arms), p8.b, p1.b, p6.b, new.b]   # opened in 2026; the city has only the height of the building site, so both heights are guesses


def buildings(): return laguardia() + kennedy() + [garage(n) for n in LIST if 'garage' in n]
