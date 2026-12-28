"""The two football stadiums of New Jersey that stood there as blocks with a lid: MetLife Stadium in the Meadowlands and the soccer stadium in Harrison under its white roof.

The rims are read off New Jersey's aerial photo of 2020 to about two metres (the tall one leans in it by some 14 m, taken out here), the pitches are OpenStreetMap's. How high rims, tiers and roofs are is by eye, after photographs
and the published 82,500 and 25,000 seats. Seats and pitch show the photo from above.
"""
import numpy as np
import shapely

from boroughs import W, bare
from kit import Building


def rays(ring, middle, angles):
    """Where rays from the middle meet an outline."""
    e = shapely.Polygon(ring).exterior; out = []
    for a in angles: d = np.array([np.cos(a), np.sin(a)]); p = shapely.intersection(e, shapely.LineString([middle, middle + d * 900])); out.append(np.array(shapely.get_parts(p)[0].coords[0]) - middle)
    return np.array(out)


def around(middle, outer, inner, n=48):
    """Rings between two outlines: ring(0) is the inner one, ring(1) the outer one, corner by corner in the same directions; more of them where the outer one is far away."""
    c = np.array(middle, float); a = np.sort(np.r_[np.linspace(0, 2 * np.pi, n, False), [np.arctan2(*(np.array(p) - c)[::-1]) % (2 * np.pi) for p in inner]]); a = a[np.r_[True, np.diff(a) > .03]]; p, q = rays(outer, c, a), rays(inner, c, a)
    return lambda t, out=0.: p * (t + out) + q * (1 - t)


def metlife():
    c = (-10509., 9276.); rim = [(185, 245), (265, 165), (350, 115), (440, 92), (540, 95), (625, 125), (665, 160), (710, 230), (750, 330), (770, 440), (775, 540), (772, 640), (700, 705), (600, 770), (500, 795), (400, 785), (300, 740), (235, 610), (190, 450), (175, 330)]
    rim = [(-10685 + x / 2.5 - 14, 9455 - y / 2.5) for x, y in rim]; field = [(-10551, 9334), (-10537, 9342), (-10486, 9345), (-10472, 9330), (-10461, 9280), (-10461, 9232), (-10478, 9212), (-10524, 9209), (-10540, 9232)]; r = around(c, rim, field)
    metal, glass, grey = W('c6c9ca', '8b9498', 'aeb3b5', bay=2.4, floor=3.1, x=(0, 1), y=(.55, .9), kind='bands', gloss=.4, shine=.25), W('9a9d9e', '3d4a55', bay=3, floor=4, x=(.04, .96), y=(.1, .9), gloss=.9), bare('8e9192')
    b = Building('MetLife Stadium', *c, 0); b.loft([(0, r(1, -.03)), (9, r(1, -.03))], glass); b.loft([(9, r(1)), (46, r(1))], metal); b.loft([(9, r(1, -.03)), (9.1, r(1))], grey)   # a skin of aluminium bands on a base of glass
    b.loft([(1.2, r(0)), (13, r(.40))], None); b.loft([(13, r(.40)), (17.5, r(.41))], glass); b.loft([(17.5, r(.41)), (25, r(.60))], None); b.loft([(25, r(.60)), (30.5, r(.61))], glass); b.loft([(30.5, r(.61)), (45, r(.93))], None); b.loft([(45, r(.93)), (45.3, r(1))], grey); b.loft([(0, r(0)), (1.2, r(0, .002))], grey)
    b.flat(np.array([(-10495.1, 9334.7), (-10542.3, 9323.5), (-10516.6, 9216.7), (-10469.4, 9227.9)]) - c, .3, bare('4c6a3f'))   # turf; the photo shows it covered up
    for k in range(4):   # the four walls of screens stand in the corners
        d = np.radians((62, 128, 242, 308)[k]); p = r(.90); i = int(np.argmin([abs(np.angle(np.exp(1j * (np.arctan2(v[1], v[0]) - d)))) for v in p])); m, o = p[i], p[(i + 1) % len(p)]; t = (o - m) / np.hypot(*(o - m)); b.beam((*(m - t * 17), 50), (*(m + t * 17), 50), (1.6, 11), W('2a2d30', '2a2d30', kind='solid', night=.6), up=(0, 0, 1))
    return b


def harrison():
    rim = [(-16852.2, 679.4), (-16857.5, 673.5), (-16867.9, 667.0), (-16879.0, 662.3), (-16949.8, 657.7), (-16966.1, 661.5), (-16979.9, 669.3), (-16988.0, 678.6), (-16991.8, 683.1), (-16996.9, 702.1), (-17001.9, 817.5), (-16998.1, 833.1), (-16988.7, 846.6), (-16976.5, 857.2), (-16960.5, 863.1), (-16890.2, 866.8), (-16874.2, 862.2), (-16864.5, 856.4), (-16856.8, 849.2), (-16849.8, 839.0), (-16844.6, 825.5), (-16843.1, 818.5), (-16839.0, 798.2), (-16836.3, 776.7), (-16835.5, 753.5), (-16836.0, 740.3), (-16838.2, 713.6), (-16840.5, 701.8), (-16844.3, 692.4)]
    hole = [(-16964, 816), (-16958, 822.5), (-16895, 825), (-16889, 819), (-16884.5, 712), (-16890.5, 705.8), (-16953, 702.5), (-16959, 708.5)]; c = (-16923., 763.); r = around(c, rim, hole, 40)
    cloth, seats, dark = W('eceeec', 'e2e5e4', kind='solid', shine=.15, night=.5), bare('3d4a5c'), bare('6d7276'); b = Building('Harrison soccer stadium', *c, 0)
    b.loft([(0, r(1, -.05)), (3.2, r(1, -.05))], dark); b.loft([(3.2, r(1, -.045)), (9, r(1)), (16, r(1)), (21, r(.93)), (24.5, r(.76)), (26, r(.4)), (25, r(0))], cloth); b.loft([(23.2, r(0, .004)), (25, r(0))], cloth); b.loft([(.6, r(.02)), (6, r(.22)), (15, r(.62))], seats); return b


def buildings(): return [metlife(), harrison()]
