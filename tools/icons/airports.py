"""The terminals and garages of LaGuardia and Kennedy, and Newark's terminals, which were brown houses with rows of windows: halls of glass under white roofs, and open parking decks.

Outlines are the city's footprints (airports.json; Newark's are OpenStreetMap's), that of Terminal 4's concourse A is traced on the city's aerial photo of 2024. Heights are the city's too, except where a line below says otherwise; how high glass, eaves, jetways and footbridges are is by eye, after photographs.
"""
import json
import os

import numpy as np
import shapely
import shapely.affinity
from shapely.ops import nearest_points

from boroughs import W, bands, bare
from kit import Building, circle
from parts import stacked

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'airports.json')))


def parts(g, least=12): return [shapely.simplify(q, .7) for q in shapely.get_parts(shapely.make_valid(g)) if q.geom_type == 'Polygon' and q.area > least]


class Port:
    """One building of an airport, or a piece of it, in the map's directions around the middle of its outline."""
    def __init__(self, name, piece='', within=None):
        self.high, x, y, ring = LIST[name]; g = shapely.make_valid(shapely.Polygon(ring)); g = shapely.affinity.translate(g, x, y); g = g & within if within is not None else g; a, b, c, d = g.bounds; self.x, self.y = round((a + c) / 2, 1), round((b + d) / 2, 1)
        self.g = shapely.affinity.translate(g, -self.x, -self.y); self.b = Building(name + piece, self.x, self.y, 0)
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


def pieces(name, high, roof=None, long=420, within=None):
    """A concourse, cut across into pieces: nothing in icons.json may reach further than 300 m from its middle."""
    whole = Port(name, '', within); a, b, c, d = whole.g.bounds; n = int(np.ceil(max(c - a, d - b) / long)); out = []
    for k in range(n):
        e = (c - a) / n if c - a > d - b else (d - b) / n; strip = shapely.box(a + k * e, b - 9, a + k * e + e, d + 9) if c - a > d - b else shapely.box(a - 9, b + k * e, c + 9, b + k * e + e); strip = shapely.affinity.translate(strip, whole.x, whole.y)
        p = Port(name, f', gates {k + 1}', strip if within is None else strip & within); p.gates(p.g, high, 3.4, p.white if roof else None); out.append(p.b)
    return out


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
    main = shapely.Polygon([(7150, 4372), (7205, 4412), (7252, 4352), (7284, 4378), (7312, 4356), (7388, 4283), (7420, 4296), (7450, 4236), (7424, 4190), (7352, 4186), (7302, 4236), (7262, 4262)]); p = Port('LaGuardia Terminal C', '', main); p.hall(p.g, 27, 2.4, 1.4, p.white); return [*out, p.b, *pieces('LaGuardia Terminal C', 14.5, True, 420, shapely.box(5000, 3000, 9000, 6000).difference(shapely.buffer(main, .1)))]


def kennedy():
    p4 = Port('JFK Terminal 4'); p4.hall(p4.g, 28, 2.6, 1.5); p8 = Port('JFK Terminal 8'); p8.hall(p8.g, 27.5, 2.4, 1.2); p1 = Port('JFK Terminal 1'); p1.hall(p1.g, 22.5, 2.2, 1.2)
    pier = shapely.Polygon([(13700, -9900), (13838, -9906), (14000, -9906), (14000, -10300), (13700, -10300)]); new = Port('JFK New Terminal One', '', shapely.box(12000, -11000, 16000, -8000).difference(pier)); new.hall(new.g, 23, 2.6, 1.6, new.white)   # opened in 2026; the city has only the height of the building site, so both heights are guesses, like that of Terminal 6
    return [p4.b, p8.b, p1.b, new.b, *pieces('JFK New Terminal One', 15, True, 420, pier), *pieces('JFK Terminal 5', 13.6), *pieces('JFK Terminal 6', 15, True), *pieces('JFK Terminal 4, concourse A', 14), *pieces('JFK Terminal 4, concourse B', 14)]


def newark():
    """Outlines from OpenStreetMap, where Terminal A is already the new one of 2023; heights by eye. The hall of each terminal is higher than its piers; Terminal B's gates are three round houses on the apron."""
    area = lambda points: shapely.Polygon(points); every = shapely.box(-20500, -5700, -18400, -3200)
    main = area([(-20170, -4968), (-20062, -4968), (-20048, -5040), (-19932, -5095), (-19932, -5160), (-20060, -5228), (-20170, -5262)]); a = Port('Newark Terminal A', '', main); a.hall(a.g, 22, 2.2, 1.6, a.white); out = [a.b, *pieces('Newark Terminal A', 14, True, 420, every.difference(main))]
    yard = area([(x, y) for x, y in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'airports.json')))['Newark yard']]); main = area([(-19170, -4236), (-19060, -4262), (-19145, -4398), (-19105, -4412), (-19208, -4512), (-19290, -4500)]).difference(yard); b = Port('Newark Terminal B', '', main); b.hall(b.g, 20, 2.4, 1.2); out.append(b.b); round_ = shapely.union_all([shapely.Point(p).buffer(56, 12) for p in ((-18949, -4225), (-19053, -4455), (-19167, -4678))])
    for i, p in enumerate(shapely.get_parts(round_)): s = Port('Newark Terminal B', f', round house {i + 1}', p); s.hall(s.g, 12.5, 1.6, .8); out.append(s.b)
    link = Port('Newark Terminal B', ', footbridges', every.difference(shapely.union_all([main, round_, yard]))); link.put(link.g, 4.5, 10, link.glass, link.white); out.append(link.b)
    main = area([(-19535, -3860), (-19535, -3640), (-19440, -3640), (-19420, -3704), (-19330, -3672), (-19266, -3677), (-19182, -3721), (-19163, -3775), (-19130, -3817), (-19091, -3880), (-19098, -3949), (-19152, -3960)]); c = Port('Newark Terminal C', '', main); c.hall(c.g, 21, 2.4, 1.4); return [*out, c.b, *pieces('Newark Terminal C', 14, None, 420, every.difference(main))]


def buildings(): return laguardia() + kennedy() + newark() + [garage(n) for n in LIST if 'garage' in n]
