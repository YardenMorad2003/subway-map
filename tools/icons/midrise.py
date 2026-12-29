"""The big ordinary buildings below 22nd Street that make up the picture from the air: printing houses, lofts, offices, apartment houses, housing projects, hospitals and piers, 1880 to today.

Shapes come from the city's 3-D model (a building number) or from OpenStreetMap (parts-lower.json). In the tables: the wall's colour as a photo in the sun shows it, floors (from the city's tax lots) and the height of the
main roof (the city's footprints), how far the building is turned, and the sides that no tall neighbour touches. The colour of most walls was measured from the air for this map (tools/looks), others are from published descriptions.
Made up: which of the kinds of window below a building gets, its base and crown, and the plain brick with few windows on walls towards the neighbours.
"""
import numpy as np
import shapely

import mass
from kit import Building, Model, ccw, circle, dressed, modelled
from lower import GRID, S, glazed, osm, solid
from ornament import Front, dome, fronts, lean, parapets

ASH, BUFF, RED = '8f8272', 'a08a6e', '7a5648'   # common brick towards the neighbours

# Kinds of building: shaft (bay in metres, window), base (floors, colour, bay, window), top (floors), cornice (out, high)
KINDS = {
    'loft': dict(shaft=dict(bay=2.0, x=(.035, .965), y=(.2, .86), every=3, thick=.17, glass='4a565b', gloss=.6, vary=.55, deep=.3), cornice=(.25, .9)),   # printing houses of 1925 to 1930: concrete frame, wide steel windows from pier to pier
    'pier': dict(shaft=dict(bay=3.0, x=(.14, .86), y=(.22, .84), every=2, thick=.2, glass='434d52', gloss=.6, vary=.5, deep=.35), base=(2, None, dict(bay=6., x=(.1, .9), y=(.1, .86))), cornice=(.9, 1.2)),   # lofts of 1890 to 1915: pairs of windows between piers
    'office': dict(shaft=dict(bay=2.6, x=(.25, .75), y=(.2, .8), glass='3b4246', gloss=.6, vary=.5, deep=.3), base=(3, 1.06, dict(bay=5.2, x=(.16, .84), y=(.12, .86))), top=(2, 1.05, dict(bay=2.6, x=(.2, .8), y=(.14, .84))), cornice=(1.1, 1.5)),   # three parts like a column
    'setback': dict(shaft=dict(bay=2.6, x=(.26, .74), y=(.2, .8), glass='3b4246', gloss=.6, vary=.5, deep=.3), base=(3, 1.08, dict(bay=5.2, x=(.16, .84), y=(.12, .86)))),   # 1920s, stepping back
    'flats': dict(shaft=dict(bay=3.4, x=(.3, .7), y=(.26, .78), glass='3e474c', gloss=.6, vary=.65, deep=.25), base=(2, 'd2c7b0', dict(bay=3.4, x=(.28, .72), y=(.18, .8)))),   # apartment houses of the 1920s
    'white': dict(shaft=dict(bay=3.8, x=(.16, .84), y=(.32, .82), glass='4c575d', gloss=.75, vary=.65, deep=.12)),   # 1950s and 60s: wide windows in smooth brick
    'towers': dict(shaft=dict(bay=3.3, x=(.24, .76), y=(.32, .8), glass='454e53', gloss=.6, vary=.75, deep=.12)),   # co-ops and projects
    'bpc': dict(shaft=dict(bay=2.9, x=(.18, .82), y=(.26, .84), glass='47525a', gloss=.75, vary=.55, deep=.18), base=(2, 'c9beab', dict(bay=2.9, x=(.2, .8), y=(.16, .86)))),   # Battery Park City: brick on two floors of stone
    'bands': dict(shaft=dict(bay=1.6, x=(.05, .95), y=(.36, .92), kind='bands', glass='3c474d', gloss=.8, vary=.4, deep=.25)),
    'steel': dict(shaft=dict(bay=2.7, x=(.3, .7), y=(.3, .7), glass='39444a', gloss=.8, vary=.4, shine=.4, deep=.15)),   # plates of stainless steel with portholes, drawn square
    'port': dict(shaft=dict(bay=3.5, x=(.26, .74), y=(.26, .72), glass='3d484e', gloss=.75, vary=.5, deep=.3)),   # one large porthole to a room, drawn square
    'glass': dict(shaft=dict(bay=1.5, x=(.05, .95), y=(.16, .98), glass='46565f', gloss=1, vary=.3, shine=.35)),
}


STOREYS = 2.6, 2.8, 3., 3.3, 3.6, 4., 4.4, 4.8, 5.4, 6.   # heights of a floor: only so many, so that houses share their walls


def times(hex_, k): return '%02x%02x%02x' % tuple(int(round(min(255, int(hex_[i:i + 2], 16) * k ** (1 / 2.2)))) for i in (0, 2, 4))


def inner(faces, inv, mid):
    """The level faces of the city's model as (height, outline), to tell the inside of a wall from its outside."""
    out = []
    for p in faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; a = np.linalg.norm(n)
        if a > 2 and abs(n[2]) > .8 * a: out.append((p[:, 2].max(), shapely.make_valid(shapely.Polygon((p[:, :2] - mid) @ inv))))
    return out


def shell(g, high):
    """Walls and a roof on an outline, for buildings of which the city's model has the ground only."""
    p = ccw(np.array(shapely.simplify(max(shapely.get_parts(g), key=lambda q: q.area), .15).exterior.coords)[:-1, :2]); q = np.roll(p, -1, 0); up = lambda v, z: np.c_[v, np.full(len(v), z)]
    return [np.array([(*a, 0), (*b, 0), (*b, high), (*a, high)]) for a, b in zip(p, q)] + [up(np.array(t.exterior.coords)[:3], high) for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.Polygon(p)))]


def house(name, bin_, kind, wall, floors, high, turn, free, side=None, slope=None, least=1.2, base=None, top=None, sill=None, cornice=None, **own):
    """One row of a table. `free`: the sides (N, E, S, W in its own axes) with a street or a yard; a wall flush with another side gets plain brick."""
    k = KINDS[kind]; f = min(STOREYS, key=lambda q: abs(q - high / floors)); shaft = {**k['shaft'], **own}; look = S(wall, shaft.pop('glass'), sill, floor=f, **shaft); tiers, cuts = [], []
    b_, t_ = k.get('base') if base is None else base, k.get('top') if top is None else top
    if b_: n, c, more = b_; cuts.append(round(n * f, 2)); tiers.append((cuts[-1], S(wall if c is None else c if isinstance(c, str) else times(wall, c), '3b4246', floor=f, gloss=.6, deep=.35, **more)))
    if t_: n, c, more = t_; cuts.append(round(high - n * f, 2)); tiers.append((cuts[-1], look)); tiers.append((999, S(c if isinstance(c, str) else times(wall, c), '3b4246', floor=f, gloss=.6, deep=.35, **more)))
    else: tiers.append((999, look))
    common = side or (wall if kind in ('flats', 'towers', 'white', 'bpc', 'bands', 'steel', 'port', 'glass') else (RED, ASH, RED, BUFF, RED)[sum(map(ord, name)) % 5]); plain = S(common, '3b4246', bay=6.4, floor=3.6, x=(.42, .58), y=(.3, .72), gloss=.5, vary=.6)
    yard = S(common, '3b4246', bay=3.4, floor=3.6, x=(.3, .7), y=(.24, .78), gloss=.6, vary=.65) if kind in ('office', 'pier') else None   # courts and backs of old houses: common brick too, but with windows
    faces, g, mid = (mass if str(bin_) in mass.HELD else Model).read(bin_); faces = faces or shell(g, high); a = np.radians(turn); inv = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); inside = inner(faces, inv, mid); q = (np.concatenate([np.array(p.exterior.coords)[:, :2] for p in shapely.get_parts(g) if p.geom_type == 'Polygon']) - mid) @ inv; lo, hi = q.min(0), q.max(0)
    def out(n, c, z):
        """Outward direction of a wall, by where there is a roof above."""
        d = np.array(n[:2]) / max(np.hypot(n[0], n[1]), 1e-6); s = [any(h > z and r.contains(shapely.Point(c[:2] + d * e)) for h, r in inside) for e in (.5, -.5)]; return d if s[1] and not s[0] else -d if s[0] and not s[1] else d * np.sign(d @ np.array(c[:2]) or 1)
    house_ = S(wall, kind='solid')
    def pick(z, n, c, low, high_, area):
        if abs(n[2]) > .97 or abs(n[2]) > .6 and not slope: return None
        if abs(n[2]) > .12 and slope: return slope
        if low > high - 1 and high_ - low < 13 and kind != 'glass': return house_   # stairs, lifts and tanks on the roof
        d = out(n, c, z); j = int(abs(d[1]) > abs(d[0])); way = ('EW', 'NS')[j][0 if d[j] > 0 else 1]; edge = (hi[j] - c[j]) if d[j] > 0 else (c[j] - lo[j])
        if way not in free and abs(d[j]) > .9 and (edge < 2.5 or yard): return plain if edge < 2.5 else yard
        return next(s for h, s in tiers if z <= h)
    b = dressed(name, faces, mid, pick, turn, least, cuts); c_ = k.get('cornice') if cornice is None else cornice
    if c_: crown(b, free, high, *c_, S(times(wall, 1.05) if isinstance(c_, tuple) and len(c_) < 3 else c_[2], kind='solid'))
    return b


def crown(b, free, high, out, tall, look, *_):
    """A cornice along the free sides, where a wall reaches the main roof."""
    own = [np.c_[p[:, :2] @ b.R.T, p[:, 2]] for i, p in b.faces if i]
    for way in free:
        j, s = dict(E=(0, 1), W=(0, -1), N=(1, 1), S=(1, -1))[way]; w = [q for q in own if np.ptp(q[:, j]) < .8 and np.ptp(q[:, 1 - j]) > 5 and abs(q[:, 2].max() - high) < 3]
        if not w: continue
        m = max(s * q[:, j].mean() for q in w); w = [q for q in w if s * q[:, j].mean() > m - 1]; lo, hi, z = min(q[:, 1 - j].min() for q in w), max(q[:, 1 - j].max() for q in w), max(q[:, 2].max() for q in w); at = [(lo, s * m), (hi, s * m)] if j else [(s * m, lo), (s * m, hi)]
        f = Front(b, *(at if (way in 'SE') else at[::-1])); f.box(-out * .9, f.width + out * .9, z - tall, z + .05, look, out)


def table(rows): return [house(*r[:8], **(r[8] if len(r) > 8 else {})) for r in rows]



# name, building number, kind, wall, floors, height of the main roof, turn, free sides, more
ROWS = [
    # printing district and Tribeca
    ('345 Hudson Street', 1010378, 'loft', 'b99d76', 17, 80.9, -7.0, 'NES'),
    ('375 Hudson Street', 1010379, 'bands', 'aaa195', 18, 80.6, -7.2, 'NESW'),
    ('395 Hudson Street', 1010382, 'loft', 'c2b291', 10, 49.4, -7.3, 'NESW'),
    ('350 Hudson Street', 1009750, 'loft', 'd2cab9', 9, 42.5, -7.0, 'NSW'),
    ('435 Hudson Street', 1010402, 'loft', 'b99970', 9, 42.9, -7.2, 'NES'),
    ('200 Varick Street', 1008118, 'loft', 'd0bd99', 12, 52.3, -7.0, 'NSW'),
    ('180 Varick Street', 1008117, 'loft', 'c2b08f', 17, 76.6, -6.5, 'NSW'),
    ('225 Varick Street', 1009758, 'loft', 'cbb089', 12, 55, -6.9, 'NES'),
    ('201 Varick Street (Federal Building)', 1009755, 'loft', 'b7a688', 12, 60.6, -7.1, 'NESW'),
    ('160 Varick Street', 1007825, 'loft', 'd8c6a2', 12, 53.3, -6.6, 'NSW'),
    ('150 Varick Street', 1007817, 'loft', 'c8b08c', 10, 40.5, -6.8, 'NESW'),
    ('250 Hudson Street', 1009723, 'loft', 'c3ab88', 14, 68.2, -7.6, 'NESW'),
    ('200 Hudson Street', 1002854, 'loft', 'b59c7a', 12, 49.9, -7.3, 'NESW'),
    ('100 Avenue of the Americas', 1007098, 'loft', 'c3b28f', 16, 67.8, -32.9, 'NESW'),
    ('155 Avenue of the Americas', 1007385, 'loft', 'cfbd98', 15, 69, -6.8, 'NEW'),
    ('131 Varick Street', 1009740, 'loft', 'aa7259', 11, 46.2, -7.4, 'NESW'),
    ('119 Varick Street', 1009728, 'loft', 'd0c2a6', 12, 53.3, -7.4, 'NE'),
    ('78 Vandam Street', 1010362, 'pier', 'd5c9b2', 10, 41.6, -7.2, 'NES'),
    ('145 Hudson Street', 1002803, 'loft', 'aea698', 16, 61.3, -7.7, 'NESW'),
    ('93 Hudson Street', 1075728, 'loft', 'a59f94', 16, 68.3, -7.2, 'NE'),
    ('40 Worth Street', 1001622, 'setback', 'd0c5af', 16, 81.8, -31.0, 'NESW'),
    ('The Printing House (421 Hudson Street)', 1067116, 'loft', 'd6c8ac', 10, 46.3, -6.9, 'NESW'),
    ('27 North Moore Street (The Ice House)', 1002167, 'flats', 'a5624c', 14, 50, -7.5, 'NS'),
    ('60 Walker Street', 1002310, 'setback', 'b8a07d', 26, 105.8, -31.0, 'ES'),
    # Ladies' Mile and Union Square
    ('225 Park Avenue South', 1017861, 'office', 'c6b99f', 19, 84.8, -29.1, 'NSW'),
    ('215 Park Avenue South', 1017860, 'office', 'b8ad9b', 20, 79.7, -29.0, 'NW'),
    ('233 Park Avenue South', 1017862, 'pier', 'cdbb96', 12, 49.7, -29.1, 'NW'),
    ('230 Park Avenue South', 1016152, 'office', 'b08468', 13, 55.5, -29.2, 'NE'),
    ('260 Park Avenue South', 1016213, 'office', 'b08066', 12, 54.3, -28.9, 'NES'),
    ('254 Park Avenue South', 1016212, 'office', 'bdaf95', 13, 50.5, -28.9, 'ES'),
    ('100 Fifth Avenue', 1080621, 'office', 'cfc2a6', 19, 84.4, -28.8, 'ESW'),
    ('114 Fifth Avenue', 1015394, 'office', 'bfa27c', 18, 77.8, -29.1, 'NEW'),
    ('55 Fifth Avenue', 1009373, 'office', 'b3ab9c', 19, 80.5, -28.7, 'SW'),
    ('79 Fifth Avenue', 1016079, 'office', 'cfc3ab', 16, 72.7, -28.7, 'NW'),
    ('80 Fifth Avenue', 1009717, 'office', 'cdbfa4', 17, 67, -29.0, 'NE'),
    ('110 Fifth Avenue', 1015393, 'office', 'b9aa92', 11, 46.3, -29.1, 'ES'),
    ('109 Fifth Avenue', 1016145, 'pier', 'ddd2bc', 13, 57.9, -28.9, 'SW'),
    ('130 Fifth Avenue', 1015451, 'pier', 'c0a37e', 11, 47.2, -29.1, 'ES'),
    ('122 Fifth Avenue', 1015420, 'pier', 'bcb3a3', 11, 45.6, -28.9, 'NES'),
    ('148 Fifth Avenue', 1015478, 'pier', 'd6d0c2', 11, 46.8, -29.3, 'NE'),
    ('Presbyterian Building (154 Fifth Avenue)', 1015499, 'office', 'd2c5ab', 13.5, 61.8, -28.9, 'ES'),
    ('Mohawk Building (160 Fifth Avenue)', 1015500, 'office', 'c7ad8a', 9, 42.2, -28.9, 'NE'),
    ('149 Fifth Avenue', 1016239, 'office', 'cfc3ab', 16, 61.6, -28.9, 'ESW'),
    ('902 Broadway', 1016201, 'office', 'cfc3ab', 20, 83.6, -28.9, 'NSW'),
    ('915 Broadway', 1016226, 'setback', 'c6b99f', 20, 77, -29.5, 'NE'),
    ('41 Union Square West', 1016089, 'office', 'a57c62', 16, 60.4, -28.9, 'NE'),
    ('15 Union Square West', 1016065, 'glass', '5f6164', 12, 57, -29.0, 'NE'),
    ('Arnold Constable (881 Broadway)', 1080756, 'pier', 'c9bca2', 8, 41.6, -28.9, 'NESW'),
    ('Simpson Crawford Building', 1014732, 'pier', 'ddd3be', 8, 41, -29.0, 'NE'),
    ('125 West 18th Street', 1014717, 'loft', 'aa7259', 9, 41.8, -29.0, 'NS'),
    ('568 Broadway', 1007942, 'pier', 'cfc3ab', 12, 54.2, -32.5, 'ESW'),
    ('584 Broadway', 1079998, 'pier', 'bdaf95', 12, 52.8, -35.1, 'EW'),
    ('592 Broadway', 1007944, 'pier', 'c6b99f', 12, 52.5, -36.9, 'EW'),
    ('278 Park Avenue South (Gramercy Place)', 1068310, 'towers', 'b2aba0', 27, 84.1, -29.4, 'NE'),
    ('20 West 22nd Street', 1015540, 'office', 'd0c8b8', 16, 61.3, -29.0, 'NS'),
    ('22 West 15th Street (Grosvenor House)', 1015294, 'towers', 'ad8d68', 25, 76.5, -29.3, 'N'),
    ('90 Seventh Avenue', 1013776, 'flats', 'c4ae86', 19, 58.1, -29.0, 'NE'),
    # Financial District and City Hall
    ('80 Maiden Lane', 1001015, 'office', 'd9c9a8', 26, 100.8, -39.6, 'NS'),
    ('42 Broadway', 1000812, 'office', 'c0a988', 21, 86.2, -30.3, 'EW'),
    ('50 Broad Street', 1000820, 'office', 'bcaf9e', 20, 78.3, 0.9, 'EW'),
    ('32 Broadway', 1078979, 'office', 'c6b99f', 18, 71.6, -26.3, 'EW'),
    ('40 Exchange Place', 1000825, 'office', 'aea597', 20, 82.8, 3.9, 'EW'),
    ('67 Wall Street', 1000829, 'office', 'b3977a', 25, 98.7, -37.1, 'NE'),
    ('44 Wall Street', 1001017, 'setback', 'c3b193', 24, 99.9, -34.5, 'NES'),
    ('90 John Street', 1001127, 'setback', 'b98f6a', 29, 108.2, -39.4, 'NESW'),
    ('3 Hanover Square', 1000831, 'setback', 'ad8d6e', 23, 96.4, -73.0, 'ESW'),
    ('11 Park Place', 1001399, 'office', 'c6b99f', 18, 75, -30.9, 'NS'),
    ('299 Broadway', 1001648, 'office', 'aea597', 18, 71.5, -30.6, 'NE'),
    ('291 Broadway', 1001649, 'office', 'dbd0ba', 19, 84.7, -30.5, 'ES'),
    ('253 Broadway (Postal Telegraph Building)', 1082757, 'office', 'c9bfac', 15, 62.2, -30.8, 'ES'),
    ('2 Lafayette Street (Court Square Building)', 1001672, 'office', 'd8cdb7', 21, 84.6, -31.0, 'NESW'),
    ('170 Broadway', 1001088, 'office', 'c9c2b3', 19, 74.9, -34.3, 'NW'),
    ('217 Broadway', 1001232, 'office', 'cfc4ae', 10, 46.2, -32.3, 'ES'),
    ('52 William Street', 1001006, 'office', 'aba295', 20, 91.2, -34.6, 'NW'),
    ('40 Rector Street', 1088750, 'office', 'b9ad97', 18, 68.9, -17.1, 'ESW'),
    ('71 West Street', 1001060, 'office', 'b8ab92', 18, 73.2, -17.1, 'EW'),
    ('85 John Street', 1001185, 'setback', 'a8795a', 14, 61.5, -41.3, 'ES'),
    ('Louis J. Lefkowitz State Office Building', 1001830, 'office', 'd4cdba', 9, 43.6, -32.0, 'NESW'),
    ('New York City Family Court', 1001842, 'glass', 'cfcabc', 12, 53.1, -32.8, 'NESW'),
    ('American Stock Exchange (86 Trinity Place)', 1001033, 'office', 'd6cbaf', 14, 66.1, -26.6, 'EW'),
    ('One Pace Plaza', 1001357, 'bands', 'b8ae9c', 18, 74.5, -51.4, 'NESW'),
    ('NewYork-Presbyterian Lower Manhattan Hospital', 1001352, 'white', 'a5705a', 10, 41.4, -51.6, 'NESW'),
    ('Southbridge Towers 1', 1087916, 'towers', 'b09a7d', 27, 74.1, -40.9, 'ESW'),
    ('Southbridge Towers 2', 1090791, 'towers', 'b09a7d', 27, 77.7, -44.8, 'NEW'),
    ('Southbridge Towers 3', 1083355, 'towers', 'b09a7d', 27, 77, -40.4, 'NESW'),
    ('Southbridge Towers 4', 1083350, 'towers', 'b09a7d', 27, 74.1, -40.8, 'NESW'),
    ('Southbridge Towers 5', 1083349, 'towers', 'b09a7d', 27, 79.8, -41.2, 'NES'),
    # Battery Park City
    ('Tribeca Park (400 Chambers Street)', 1085774, 'bpc', 'b59273', 27, 81.4, -30.8, 'NSW'),
    ('Tribeca Bridge Tower (450 North End Avenue)', 1085459, 'bpc', '92614f', 25, 82.3, -30.7, 'NSW'),
    ('Tribeca Green (325 North End Avenue)', 1086507, 'bpc', 'ae8468', 24, 78.1, -30.8, 'NESW'),
    ('The Verdesian (211 North End Avenue)', 1086547, 'bpc', 'a86c54', 24, 69.5, -30.7, 'NESW'),
    ('River & Warren (212 Warren Street)', 1085929, 'bpc', 'cdbea3', 27, 83.8, -30.5, 'NESW'),
    ('201 Warren Street', 1089767, 'bpc', 'a98a72', 25, 73.8, -10.4, 'NES'),
    ('225 Rector Place', 1000053, 'bpc', '995e4a', 23, 64.3, -16.4, 'NESW'),
    ('333 Rector Place', 1000055, 'bpc', 'a0644e', 13, 42.1, -16.6, 'NES'),
    ('Liberty House (377 Rector Place)', 1000061, 'bpc', 'c0a688', 25, 78.3, -16.6, 'SW'),
    ('Liberty Terrace (380 Rector Place)', 1000544, 'bpc', 'a78e7a', 26, 71.6, -13.5, 'NESW'),
    ('Liberty View (99 Battery Place)', 1080815, 'bpc', '8a5a48', 28, 88.4, -29.1, 'NESW'),
    ('320 Albany Street', 1000301, 'bpc', '92644f', 15, 48.5, -16.6, 'NSW'),
    ('Conrad New York Downtown', 1085867, 'bpc', 'a96e58', 15, 49.7, -30.8, 'NESW'),
    ('300 Vesey Street (New York Mercantile Exchange)', 1085502, 'glass', '9f8f80', 16, 79.4, -30.8, 'NESW'),
    ('Stuyvesant High School', 1084587, 'bpc', 'cdb89a', 12, 53.7, -30.8, 'NES'),
    # Village
    ('Washington Square Village 1', 1077833, 'towers', 'dcd7c9', 17, 48.6, -32.9, 'NSW'),
    ('Washington Square Village 2', 1077834, 'towers', 'dcd7c9', 17, 47.7, -32.8, 'NES'),
    ('Washington Square Village 3', 1077835, 'towers', 'dcd7c9', 17, 48.3, -32.9, 'NSW'),
    ('Washington Square Village 4', 1077836, 'towers', 'dcd7c9', 17, 48.2, -32.8, 'NES'),
    ('Kaufman Management Center', 1078952, 'bpc', 'c9ad8a', 12, 50.5, -32.8, 'NESW'),
    ('2 Fifth Avenue', 1008850, 'white', 'ddd2bb', 20, 63.1, -29.1, 'NES'),
    ('1 University Place', 1008832, 'flats', 'c0a98a', 21, 64.2, -32.7, 'SW'),
    ('24 Fifth Avenue', 1009482, 'flats', '9c5e4b', 21, 68.5, -29.0, 'ES'),
    ('Brevoort Apartments (11 Fifth Avenue)', 1009222, 'white', 'c8b592', 20, 55.8, -29.1, 'NSW'),
    ('20 University Place', 1009223, 'white', 'd9ccb0', 25, 74.7, -29.3, 'NES'),
    ('Stewart House (70 East 10th Street)', 1008954, 'white', 'e2dfd6', 21, 62.5, -28.9, 'NESW'),
    ('29 Washington Square West', 1008892, 'flats', 'aa7159', 20, 65.6, -32.8, 'NE'),
    ('Lipton Hall (35 Washington Square West)', 1008875, 'white', 'aa7159', 18, 60.8, -32.8, 'NE'),
    ('2 Horatio Street', 1067567, 'flats', 'a4664f', 19, 60.4, -0.1, 'NEW'),
    ('299 West 12th Street', 1011455, 'flats', 'b07c62', 20, 61.9, -0.5, 'NSW'),
    ('302 West 12th Street', 1067716, 'flats', 'b07c62', 20, 62.8, -40.8, 'SW'),
    ('John Adams (101 West 12th Street)', 1010619, 'white', 'c09a7f', 21, 57.4, -28.5, 'NES'),
    ('The Vermeer (77 Seventh Avenue)', 1014515, 'white', 'a5705a', 21, 57.3, -29.0, 'NSW'),
    ('Salvation Army Headquarters (120 West 14th Street)', 1010639, 'setback', 'b3906d', 16, 63.5, -28.9, 'NS'),
    ('60 Gramercy Park North', 1017989, 'flats', 'a2664f', 20, 65.9, -29.0, 'NS'),
    ('Gramercy Park Hotel', 1017990, 'flats', 'ab8066', 18, 61.3, -29.0, 'ES'),
    ('Washington Irving High School', 1017828, 'office', 'bfa78c', 13, 61.3, -28.9, 'NSW'),
    ('14 West 4th Street (Merchants Building)', 1008629, 'pier', 'b58c6c', 14, 67.4, -32.6, 'NESW'),
    ('Tisch School of the Arts (715 Broadway)', 1088447, 'office', 'b8b2a4', 12, 58.5, -32.9, 'NEW'),
    ('726 Broadway', 1008796, 'office', 'bdb5a6', 10, 47.6, -32.8, 'EW'),
    # East Side
    ('Mount Sinai Beth Israel', 1081661, 'towers', 'cdbfa6', 14, 58.6, -28.9, 'NESW'),
    ('Bernstein Pavilion', 1020418, 'white', 'b98f74', 10, 43.2, -29.0, 'NSW'),
    ('NYU Langone Orthopedic Hospital', 1020429, 'bands', 'cfc3a8', 17, 65.5, -28.8, 'NSW'),
    ('Gouverneur Hospital', 1003224, 'bands', 'a4745f', 14, 53.1, 7.3, 'NESW'),
    ('Seward Park Cooperative 1', 1077605, 'towers', 'a9705a', 21, 56.5, -40.1, 'NESW'),
    ('Seward Park Cooperative 2', 1077607, 'towers', 'a9705a', 21, 56.7, -40.8, 'NESW'),
    ('Seward Park Cooperative 3', 1082653, 'towers', 'a9705a', 20, 57.3, -53.4, 'NESW'),
    ('Seward Park Cooperative 4', 1082654, 'towers', 'a9705a', 20, 57.8, -64.1, 'NESW'),
    ('East River Houses 1', 1083400, 'towers', 'a4604a', 20, 61.4, 2.6, 'NESW'),
    ('East River Houses 2', 1083401, 'towers', 'a4604a', 20, 58.7, 2.4, 'NESW'),
    ('East River Houses 3', 1083419, 'towers', 'a4604a', 20, 59.1, 13.3, 'NESW'),
    ('East River Houses 4', 1083420, 'towers', 'a4604a', 20, 61.1, 13.1, 'NESW'),
    ('Hillman Houses 1', 1004065, 'towers', '9f5c47', 12, 37.2, -21.9, 'NESW'),
    ('Hillman Houses 2', 1076783, 'towers', '9f5c47', 12, 37.3, -21.8, 'NESW'),
    ('Hillman Houses 3', 1076784, 'towers', '9f5c47', 12, 39.2, -21.5, 'NESW'),
    ('265 Cherry Street (Two Bridges) 1', 1077589, 'towers', '9c8c7c', 26, 71.2, 7.3, 'NESW'),
    ('265 Cherry Street (Two Bridges) 2', 1077590, 'towers', '9c8c7c', 26, 71.1, 7.3, 'NESW'),
    ("Land's End (286 South Street)", 1003142, 'towers', '9d8272', 27, 70.8, 7.7, 'NESW'),
    ('275 South Street', 1003144, 'towers', 'd3cfc3', 19, 52.3, 7.8, 'NESW'),
    ('Two Bridges Tower (82 Rutgers Slip)', 1085945, 'towers', 'cab796', 21, 62, 7.0, 'NESW'),
    ('Grand Street Guild', 1083423, 'towers', '997f6a', 26, 72.2, -21.6, 'ESW'),
    ('45 Pike Street', 1077512, 'towers', 'c3a888', 20, 54.3, 6.3, 'NESW'),
    ('190 Allen Street', 1087667, 'glass', '4c6473', 20, 68, -21.0, 'ESW'),
    ('The Ludlow (101 Ludlow Street)', 1005320, 'towers', 'b7ad97', 20, 66.4, -20.8, 'ES'),
    ('Avalon Chrystie Place (95 East Houston Street)', 1087241, 'bpc', 'a4806f', 14, 45.9, -21.8, 'NEW'),
    ('50 Bowery', 1090946, 'glass', 'c3b7a0', 22, 70.7, -25.2, 'EW'),
    # Chelsea and the riverfront
    ('85 Tenth Avenue', 1012277, 'loft', 'a06a53', 11, 52.6, -28.9, 'NESW'),
    ('99 Tenth Avenue', 1012278, 'loft', 'c9b58d', 11, 42.1, -29.0, 'NESW'),
    ('Gansevoort Hotel', 1087054, 'glass', '8f9a9c', 13, 50.9, -6.7, 'NES'),
    ('Bayard Rustin Educational Complex', 1013096, 'office', 'cbb08c', 10, 50.9, -29.0, 'NS'),
    ('521 West Street', 1012154, 'loft', 'aa7259', 10, 37.4, -0.3, 'NESW'),
    ('150 Charles Street', 1089743, 'bpc', 'a3705b', 17, 57.3, 10.9, 'NS'),
    # more that stood there as plain boxes
    ('160 Water Street (Pearl House)', 1001135, 'glass', '4a4d4f', 30, 103.3, -47.1, 'ESW'),
    ('110 Wall Street', 1000872, 'glass', '3f4244', 27, 106.8, -40.2, 'SW'),
    ('201 Pearl Street', 1087832, 'bpc', 'bdb6a3', 28, 90.1, -49.1, 'ES'),
    ("St. Margaret's House (49 Fulton Street)", 1001290, 'towers', 'c3b393', 21, 60.6, -58.1, 'NESW'),
    ('Lafayette Hall (80 Lafayette Street)', 1001870, 'office', 'a87058', 19, 78.5, -33.6, 'NES'),
    ('Grand Chelsea (270 West 17th Street)', 1076135, 'bpc', 'b08b6d', 21, 63.4, -28.9, 'NSW'),
    ('100 Gold Street', 1001289, 'bands', 'c6bfb2', 10, 40.3, -44.9, 'NESW'),
    ('Palladium Hall (140 East 14th Street)', 1085790, 'bpc', 'b4957a', 16, 50.6, -29.1, 'NS'),
    ('75 Park Place', 1001415, 'bands', 'bfbfb4', 14, 58.7, -30.9, 'NESW'),
    ('35 Irving Place', 1017821, 'pier', 'a5624c', 12, 48.8, -29.1, 'ES'),
    ('65 West 13th Street (The Greenwich)', 1009706, 'pier', 'd6cdb8', 13, 54.9, -29.1, 'NSW'),
    ('River Lofts (92 Laight Street)', 1002832, 'flats', 'a5624c', 14, 49.7, -8.1, 'NESW'),
    ('The Victoria (7 East 14th Street)', 1016062, 'white', 'e6e3da', 21, 57.4, -29.0, 'NSW'),
    ('The Westminster (180 West 20th Street)', 1086049, 'bpc', 'cbb492', 15, 45, -29.0, 'NSW'),
    ('125 Barclay Street', 1001417, 'loft', '978267', 11, 44.4, -11.2, 'NESW'),
    ('SoHo Grand Hotel', 1087764, 'flats', 'b89272', 17, 56.5, -32.0, 'NESW'),
    ('40 Delancey Street', 1087549, 'bpc', 'aa7a62', 19, 60.3, -21.1, 'SW'),
    ('156 William Street', 1001281, 'white', '8c5546', 13, 54.2, -33.2, 'SW'),
    ('Rutherford Place (305 Second Avenue)', 1069344, 'flats', 'b3937a', 12, 51.5, -29.0, 'NES'),
    ('63 East 9th Street', 1009099, 'white', '906a50', 14, 38.1, -29.1, 'NES'),
    ('Silver Center (32 Waverly Place)', 1008820, 'pier', 'cfbd9b', 11, 49.4, -32.8, 'NSW'),
    ('11 West 19th Street', 1015472, 'pier', 'cfbf9f', 11, 46.4, -29.3, 'NS'),
    ('Gramercy Park Towers (205 Third Avenue)', 1019580, 'white', 'e6e4dc', 20, 53.8, -29.1, 'NESW'),
    ('549 Broadway (Rouss Building)', 1007576, 'pier', 'bdb5a8', 12, 47.9, -33.3, 'EW'),
    ('120 West 21st Street', 1014753, 'bpc', 'c5a987', 15, 44.5, -29.0, 'NE'),
    ('329 Second Avenue', 1019603, 'white', 'cfcabd', 21, 59.5, -28.8, 'NES'),
    ('323 Hudson Street', 1010375, 'bands', 'c4b89f', 11, 48.5, -7.1, 'ES'),
    ('111 Worth Street', 1086161, 'bpc', 'c0a783', 20, 57.7, -31.9, 'ES'),
    ('Second Avenue telephone building (204 Second Avenue)', 1006480, 'office', 'b07a60', 13, 59.4, -29.0, 'NW'),
    ('Water Street Plaza (125 Maiden Lane)', 1087484, 'bands', 'cdc7a8', 16, 69.5, -46.1, 'NESW'),
    ('5 Hanover Square', 1000832, 'office', 'd3cebc', 24, 91.6, 14.8, 'NES'),
    ('52 Broadway', 1000814, 'bands', 'b9b5a4', 20, 79.2, -31.1, 'NEW'),
    ('Police Academy (235 East 20th Street)', 1019613, 'bands', 'cdbfa8', 9, 40.2, -27.6, 'NS'),
    ('205 Hudson Street', 1002933, 'loft', 'bba583', 12, 52.7, -7.5, 'NES'),
    ('Dream Downtown', 1088885, 'steel', 'b7bab9', 13, 52.1, -28.8, 'NS'),
    ('Maritime Hotel', 1013044, 'port', 'e4e1d8', 13, 50.8, -28.8, 'NSW'),
]


# Housing projects and co-ops of 1934 to 1975: plain brick from the ground to the roof, small windows, all houses of one project alike.
PROJECTS = [
    # name, wall, height of a floor (m), building numbers
    ('Stuyvesant Town', '995f4a', 2.75, [1082644, 1082726, 1082766, 1082768, 1082769, 1082771, 1082848, 1082849, 1082850, 1082851, 1082852, 1082853, 1082857, 1082858, 1082859, 1082860, 1082862, 1082863, 1082865, 1082866, 1082867, 1082868, 1082869, 1082870, 1082874, 1082875, 1082877, 1082879, 1082880, 1082881, 1082882, 1082883, 1082884, 1082885]),
    ('Peter Cooper Village', '9d6650', 2.8, [1083680, 1083681, 1083684, 1083685, 1083687, 1083688, 1083689, 1083691, 1083693, 1083694, 1083696, 1083697, 1083698, 1083699, 1083700, 1083701]),
    ('Baruch Houses', '9a5c47', 2.7, [1078028, 1078029, 1078030, 1078031, 1078032, 1078033, 1078034, 1078035, 1078036, 1078037, 1078038, 1078039, 1078040, 1078041, 1078042, 1078043, 1083421]),
    ('Smith Houses', '9f644e', 2.7, [1077410, 1077411, 1077412, 1077413, 1077414, 1077415, 1077416, 1077417, 1077418, 1077419, 1077420, 1077421]),
    ('Masaryk Towers', 'ad8a6e', 2.7, [1082665, 1082666, 1082667, 1086089]),
    ('Wald Houses', '9c5d48', 2.7, [1077896, 1078047, 1078048, 1078049, 1078051, 1078052, 1078054, 1078055, 1078056, 1078057, 1078058, 1078059]),
    ('Village View', 'a26a53', 2.65, [1077557, 1077558, 1077559, 1077560, 1077561]),
    ('LaGuardia Houses', '9d5f4a', 2.7, [1077514, 1077515, 1077516, 1077517, 1077518, 1083384, 1083385, 1083386, 1083387]),
    ('Rutgers Houses', 'a3674f', 2.7, [1077508, 1077509, 1077510, 1077511]),
    ('Riis Houses', '9b5b46', 2.7, [1077507, 1077538, 1077540, 1077541, 1077544, 1077545, 1077547, 1077548, 1077550, 1077551, 1077554, 1077555]),
    ('Gompers Houses', 'a67459', 2.7, [1082686, 1082687]),
    ('Two Bridges Houses', '9f6a54', 2.7, [1077586, 1077587]),
    ('Haven Plaza', 'a0745c', 2.7, [1083141, 1083144]),
    ('162 Avenue C', '9c7a64', 2.7, [1078024, 1078025]),
    ('Independence Plaza III', '8b6f60', 2.85, [1083243]),
]


def main(bin_):
    """The height at which most of a building's roof lies."""
    r = inner(Model.read(bin_)[0], np.eye(2), 0); return max((h for h, _ in r if h > 8), key=lambda h: sum(q.area for k, q in r if abs(k - h) < 1))


def projects():
    out = []
    for name, wall, f, bins in PROJECTS:
        look, blank = S(wall, '474f53', floor=f, bay=3.1, x=(.26, .74), y=(.34, .8), gloss=.55, vary=.75, deep=.12), S(wall, kind='solid')
        for i, b in enumerate(bins): eaves = main(b); out.append(parapets(modelled(f'{name} {i + 1}' if len(bins) > 1 else name, b, lambda z, n, c, low, *_: None if abs(n[2]) > .6 else blank if low > eaves - 1 else look, GRID, 1.2), budget=84))
    return out



BARE = 'Spring Street Salt Shed', 'Pier 40', 'Chelsea Piers (Pier 59)', 'Chelsea Piers (Pier 60)', 'Chelsea Piers (Pier 61)'


def pile(name, x, y, turn, blocks):
    """Upright blocks, each (outline or (left, front, right, back), low, high, look, roof); a block may stand inside another."""
    b = Building(name, x, y, turn)
    for o, low, high, look, *roof in blocks: b.prism([(o[0], o[1]), (o[2], o[1]), (o[2], o[3]), (o[0], o[3])] if np.ndim(o) == 1 else o, low, high, look, *roof)
    return b


def odd():
    """Those with a shape of their own. Outlines are from the city's footprints and its aerial photograph, main heights from the footprints; heights of the lower parts are by eye unless it says otherwise."""
    out = []; add = out.append; white, dark, mech = solid('dcdcd6'), solid('3c4043'), solid('a9aaa6')
    fins = S('a3a5a1', '4d5a60', bay=1.4, floor=5.2, x=(.34, .96), y=(.1, .97), gloss=.8, vary=.3, shine=.25, deep=.5)   # curtain wall behind 2,600 upright fins of pierced metal
    add(pile('Spring Street Garage (Sanitation Department)', -5091.5, -354.3, -8.5, [([(-24.5, -65), (33, -65), (33, 63.5), (-33.5, 63.5)], 0, 37, fins), ((-8, -47, 19, 44), 37, 39.6, white), ((-21, -64, -8, -50), 37, 40.5, white)]))
    b = Building('Spring Street Salt Shed', -5115.8, -456.3, -16.); salt, foot = solid('d3d6d8'), solid('8f9294')   # 'a crystal of salt' of pale blue-white concrete, leaning outwards on its way up; its roof falls away from the river as in the laser scan of 2017
    top = np.array([(-16.8, 12.8), (-15, 1), (-12.6, -3.4), (4.6, -12.2), (16.6, -18), (16.6, -5), (15.4, -1), (16.6, 5), (16.8, 18.2), (0, 14.6)]); low = top * .86 + (.4, .2); high = np.array([20.6, 19.4, 18.4, 15.4, 14.2, 14, 14, 14, 14.6, 17.4]); n = len(top)
    for i in range(n): j = (i + 1) % n; b.face([(*low[i], 2.2), (*low[j], 2.2), (*top[j], high[j])], salt); b.face([(*low[i], 2.2), (*top[j], high[j]), (*top[i], high[i])], salt); b.face([(*low[i] * .97, 0), (*low[j] * .97, 0), (*low[j] * .97, 2.2), (*low[i] * .97, 2.2)], foot)
    b.face([(*top[k], high[k]) for k in (0, 1, 2, 3, 8, 9)], None); [b.face([(*top[3], high[3]), (*top[k], high[k]), (*top[k + 1], high[k + 1])], salt) for k in (4, 5, 6, 7)]; add(b)
    tile = S('8b9c8f', '3f4a4d', '6d5b48', bay=3.0, floor=4.4, x=(.16, .84), y=(.12, .88), gloss=.75, vary=.4, deep=.6); high_ = S('8b9c8f', '3f4a4d', '6d5b48', bay=3.0, floor=8.8, x=(.16, .84), y=(.08, .92), gloss=.75, vary=.4, deep=.6)   # 22 floors, green glazed tile and bronze, two towers of 320 feet; the steps between them are by eye
    add(pile('7 Hudson Square (Disney)', -4783.5, -427.9, -7., [((-60, -32, 60, 32), 0, 41, tile), ((-55, -30, 56, 27), 41, 52, tile), ((-31, -27, 31, 24), 52, 61, tile), ((-55, -14, -31, 24), 52, 88, tile), ((-55, -14, -31, 24), 88, 97.5, high_), ((31, -23, 56, 27), 52, 88, tile), ((31, -23, 56, 27), 88, 97.5, high_), ((-15, -18, 14, 22), 61, 64, mech), ((-52, -11, -35, 20), 97.5, 101, mech), ((35, -20, 53, 10), 97.5, 101, mech)]))
    lower = glazed('4a5154', '39454b', '444c50', bay=3, floor=4.5, x=(.05, .95), y=(.1, .95)); pale = S('b3bec2', '8fa3ab', 'a4b1b6', bay=1.2, floor=5.8, x=(.05, .95), y=(.08, .93), gloss=.9, vary=.25, shine=.35, night=.12)   # small houses below, two floors of clear and ribbed glass on top of them
    add(pile('Pier 17', -4356.3, -2718.1, -49.8, [((-50, -28, 50, 28), 0, 9, lower, False), ([(-52, -30), (52, -30), (52, -6), (47, -6), (47, 6), (52, 6), (52, 30), (-52, 30)], 9, 20.7, pale), ((-43, -10, -27, 10), 20.7, 25.5, mech), ((-43, -24, -20, -12), 20.7, 24, white), ((3, 13, 34, 24), 20.7, 27, dark)]))
    iron_ = S('e0dbcc', '3a4247', 'cfc9b8', bay=3.6, floor=5.0, x=(.14, .86), y=(.12, .86), gloss=.7, vary=.4, deep=.4); brick = S('8f6b5a', '3b4246', bay=5, floor=5, x=(.38, .62), y=(.3, .72)); cream, gold = solid('e0dbcc'), solid('d9ab3a', shine=.16)   # cast iron painted white, round corners under golden domes; the two floors behind the parapet are from 2006
    b = pile("Hugh O'Neill Building", -3746.9, 1277.1, -29., [([(0, -28.6), (20, -28.6), (23, -25), (23, 25), (20, 28), (0, 28)], 0, 24.8, [iron_, iron_, iron_, iron_, iron_, brick]), ((-24, -28.6, 0, -10), 0, 24.8, [iron_, brick, brick, brick]), ((-24, -24, 1, -10.2), 24.8, 32, glazed('9aa09f', '55636a', floor=3.1)), ((.2, -21, 17.4, 20.6), 24.8, 28, glazed('9aa09f', '55636a', floor=3.1)), ((.2, -18, 12.4, 16.2), 28, 31.3, glazed('9aa09f', '55636a', floor=3.1))])   # what stands on the roof is from the laser scan
    for y in (-25, 25): b.loft([(0, circle(19.6, y, 4.2, 10)), (28, circle(19.6, y, 4.2, 10))], S('e0dbcc', '3a4247', 'cfc9b8', bay=2.6, floor=5.0, x=(.14, .86), y=(.12, .86), gloss=.7, deep=.4)); b.loft([(28, circle(19.6, y, 4.6, 10)), (28.8, circle(19.6, y, 4.6, 10))], cream); dome(b, 19.6, y, 4.2, 28.8, 5.2, gold, 10, 4); b.loft([(34, circle(19.6, y, .8, 6)), (36.6, circle(19.6, y, .1, 6))], gold)
    f = Front(b, (23, -25), (23, 25)); f.box(0, f.width, 23.8, 25.9, cream, .9); f.gable(19, 31, 25.9, 2.6, cream, .7, -.6); f = Front(b, (0, -28), (20, -28)); f.box(0, f.width, 23.8, 25.9, cream, .9); add(b)
    glass, frit = glazed('b4c0c2', '71848c', '9fb0b5', bay=1.5, floor=4.3, y=(.1, .98), vary=.35), glazed('c2cbca', '788a90', 'aab8ba', bay=1.5, floor=3.3, y=(.16, .96), vary=.4)   # clear glass with a white pattern against birds; towers on a base of five floors
    add(pile('Paulson Center', -4015.9, -378.2, -32.8, [((-22, -57, 31, 55), 0, 25, glass), ((-20, 25, 13, 41), 25, 60.4, frit), ((-4, 9, 28, 25), 25, 45, frit), ((-20, -8, 13, 8), 25, 60.4, frit), ((0, -55, 26, -36), 25, 60.4, frit), ((-16, 28, 9, 39), 60.4, 63.5, mech), ((-16, -6, 9, 5), 60.4, 63.5, mech), ((5, -52, 22, -40), 60.4, 63.5, mech)]))
    shop = S('4b4f50', '3a4448', bay=4.2, floor=5.6, x=(.1, .9), y=(.05, .85), gloss=.7)   # Tuckahoe marble above, iron shop fronts below
    main, court = S('ddd8ca', '3b4246', 'cfc9ba', bay=3.1, floor=4.37, x=(.32, .68), y=(.2, .78), gloss=.6, vary=.5, deep=.35, start=5.6), solid('a9a598')   # heights and the narrow court are from the laser scan
    b = pile('280 Broadway (Sun Building)', -4699, -1752.6, -32.2, [((-35, -22.5, 34.5, 22.5), 0, 5.6, shop), ((-35, -22.5, -13.5, 22.5), 5.6, 31.8, main), ((-13.5, -22.5, 34.5, -4.6), 5.6, 31.8, main), ((-13.5, 4.2, 34.5, 22.5), 5.6, 31.8, main), ((26.6, -4.6, 34.5, 4.2), 5.6, 31.8, main), ((-13.5, -4.6, 26.6, 4.2), 5.6, 12, court), ((-20.5, -5, -13.5, 4), 31.8, 36.6, court), ((19, 6, 34, 14.4), 31.8, 40, court), ((27, -13.4, 34, 6), 31.8, 37.5, court)]); [f.box(-.8, f.width + .8, 30.6, 32.4, solid('ddd8ca'), 1.1) for f in fronts(b, [(-35, -22.5), (34.5, -22.5), (34.5, 22.5), (-35, 22.5)])[::2] + fronts(b, [(-35, -22.5), (34.5, -22.5), (34.5, 22.5), (-35, 22.5)])[3:]]; add(b)
    # the sheds of 1910, rebuilt in 1995: halls with a raised roof on the piers, a lower house along the highway. Shapes and the dark blue roofs are from OpenStreetMap
    blue, navy = S('8794a0', '39444a', '6d7982', bay=6, floor=5.8, x=(.12, .88), y=(.2, .8), gloss=.6, vary=.4), solid('39454e', shine=.1)
    out += [osm(f'Chelsea Piers (Pier {n})', blue, slope=navy, least=2, steep=.99) for n in (59, 60, 61)]
    add(osm('Pier 57', [(8, S('cfd2c4', '39454b', bay=6, floor=8, x=(.06, .94), y=(.06, .82), gloss=.8, vary=.4)), (99, S('b9c2ae', '3e4a4f', '9aa58f', bay=3.2, floor=4.6, x=(.1, .9), y=(.2, .85), gloss=.7, vary=.4))], {'#bdaa7f': S('b49f78', '3b4549', bay=5, floor=5, x=(.12, .88), y=(.15, .85), gloss=.6)}, least=2))
    # a square of car decks around a ball field; heights, the lower deck inside and the ramp up from it are from the laser scan
    deck = S('b7b1a2', '3a3f42', 'a39c8c', bay=9, floor=6.2, x=(.08, .92), y=(.3, .82), gloss=.3, vary=.4, deep=.6); b = Building('Pier 40', -5316.9, -57.8, -6.1); o, m, h = [(-102, -117.4), (145.5, -117.4), (137.6, 117.5), (-102, 117.1)], ccw([(-63.5, -76.5), (93.5, -76.5), (93.5, 76.5), (-63.5, 76.5)]), ccw([(-46, -49), (85.5, -49), (85.5, 60.5), (-46, 60.5)])
    b.prism(o, 0, 12.4, deck, False); b.flat(ccw(o), 12.4, None, [m]); b.prism(m, 6, 12.4, deck, False); b.flat(m, 6, None, [h]); b.prism(h, .4, 6, deck, False); b.flat(h, .4, None)
    ramp = [(-63.5, -69), (24, -69), (24, -56), (-63.5, -56)]; b.face([(*ramp[0], 12.4), (*ramp[1], 6), (*ramp[2], 6), (*ramp[3], 12.4)], mech); [b.face([(*ramp[i], 6), (*ramp[j], 6), (*ramp[i], 12.4)], mech) for i, j in ((0, 1), (3, 2))]
    for q, z in (((108, -4, 124, 34), 18.5), ((-73, 73, -67, 80), 15.4), ((93, 74, 99, 82), 15.4), ((-73, -57, -67, -49), 15.4), ((88, -56, 99, -50), 15.4)): b.prism([(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])], 12.4, z, mech)
    add(b)
    add(osm('Battery Parking Garage', S('b3ad9d', '2b2d2e', 'a49d8d', bay=12, floor=2.85, kind='bands', x=(.02, .98), y=(.42, .95), gloss=.1, vary=.3, deep=.5), least=2))
    # shops of the Ladies' Mile, 1877 to 1902: cast iron and pale stone; windows by eye
    f_ = dict(gloss=.65, vary=.45, deep=.4)
    b = osm('Adams Dry Goods (675 Avenue of the Americas)', S('cdbd9d', '3c464b', bay=4.4, floor=5., x=(.12, .88), y=(.14, .84), every=2, thick=.14, **f_)); crown(b, 'NES', max(p[:, 2].max() for _, p in b.faces), 1.2, 1.4, solid('cdbd9d')); add(b)
    # outlines and heights of these two from the laser scan: the older half of Altman's is a floor lower, Cammeyer's has two more floors behind its cornice
    def store(wall, floor, **own): return S(wall, '3c464b', bay=4.4, floor=floor, x=(.12, .88), y=(.14, .84), every=2, thick=.14, **f_, **own)
    b = Building('B. Altman Building (615 Avenue of the Americas)', -3818.5, 1146.7, GRID)
    for q in (((-22, -28, 24, -8.6), 0, 24.6, store('cdc8b8', 4.92)), ((-22, -8.6, 24, 29), 0, 20.8, store('cdc8b8', 5.2)), ((14.6, -23, 23, -12.6), 24.6, 28.4, mech), ((-4, 25, 4, 28.6), 20.8, 24.4, mech), ((-16, 14.8, 8.4, 22.2), 20.8, 22.8, mech), *(((x - 2.6, -20.4, x + 2.6, -13.8), 24.6, 25.8, white) for x in (-11.2, -3.4, 4, 11))): b.prism([(q[0][0], q[0][1]), (q[0][2], q[0][1]), (q[0][2], q[0][3]), (q[0][0], q[0][3])], *q[1:])
    [(f.box(-.6, f.width + .6, z - 1.4, z + .05, solid('cdc8b8'), 1.2)) for f, z in ((Front(b, (-22, -28), (24, -28)), 24.6), (Front(b, (24, -28), (24, -8.6)), 24.6), (Front(b, (24, -8.6), (24, 29)), 20.8), (Front(b, (24, 29), (-22, 29)), 20.8))]; add(b)
    b = Building('Cammeyer Building (650 Avenue of the Americas)', -3708.7, 1183.3, GRID); wall = store('cfc4ae', 4.25); up = S('b5ab98', '46525a', bay=3, floor=3.6, x=(.1, .9), y=(.1, .9), gloss=.8, vary=.4, start=25.6)
    b.prism([(-26, -17.4), (5, -17.4), (5, -11), (26, -11), (26, 18.8), (-26, 18.8)], 0, 25.6, wall); b.prism([(5, -17.4), (26, -17.4), (26, -11), (5, -11)], 0, 7.6, solid('8a8276')); b.prism([(-22, -17.4), (2, -17.4), (2, -8), (26, -8), (26, 3), (-5, 3), (-5, -3.4), (-22, -3.4)], 25.6, 29.3, up); b.prism([(-3, -7), (26, -7), (26, 1.6), (-3, 1.6)], 29.3, 31.6, mech); b.prism([(13.4, -7), (25.8, -7), (25.8, -2.4), (13.4, -2.4)], 31.6, 35, mech)
    [f.box(-1, f.width + 1, 24.2, 26.2, solid('cfc4ae'), 1.2) for f in (Front(b, (26, 18.8), (-26, 18.8)), Front(b, (-26, 18.8), (-26, -17.4)))]; add(b)
    # the East Side
    brick = S('a08a72', '48545a', bay=3.1, floor=3.2, x=(.16, .84), y=(.2, .86), gloss=.75, vary=.5, deep=.25); add(osm('One Essex Crossing (202 Broome Street)', [(18, glazed('8f8a80', '52616a', bay=3, floor=4.5)), (99, brick)]))
    add(pile('The Suffolk (55 Suffolk Street)', -3177.9, -1447.3, -21.3, [((5.5, -29, 29.5, 29), 0, 20, brick), ((-30, 20, 5.5, 29), 0, 9, brick), ((8, -8, 27, 27), 20, 107, S('a2917f', '4a565c', bay=3.0, floor=3.1, x=(.2, .8), y=(.2, .84), gloss=.75, vary=.5, deep=.2)), ((9.5, -21, 25.5, -8), 20, 24, mech), ((11, -5, 25, 24), 107, 112, mech)]))   # brick; its colour and the height of the base are guesses
    add(osm('The Rollins (145 Clinton Street)', S('a59d92', '4a565c', '6f7173', bay=3.0, floor=3.3, x=(.18, .82), y=(.2, .86), gloss=.75, vary=.5, deep=.2)))
    # steps from the laser scan of 2017; the building stands 6.5 degrees off its neighbours' axes
    b = Building('Hotel Indigo (180 Orchard Street)', -3207.2, -920.5, GRID); c, s = np.cos(np.radians(6.5)), np.sin(np.radians(6.5)); glass_, tan = glazed('9a968c', '4d5a61', '7f7d76', bay=2.8, floor=3.2, x=(.08, .92), y=(.2, .96), vary=.45), S('a07560', '48535a', bay=2.8, floor=3.2, x=(.2, .8), y=(.22, .84), gloss=.7)
    for x0, y0, x1, y1, low_, top_, look in ((-26.5, -19.9, -20.3, 8, 0, 20, tan), (-20.3, -19.9, -6.3, 3.6, 0, 41.6, tan), (-17, 3.6, 20.2, 19.2, 0, 41.6, glass_), (-12.8, 3.6, 12, 19.2, 41.6, 60.4, glass_), (-7.3, 3.6, 6.8, 19.2, 60.4, 74, glass_), (-5.6, 4.2, 6, 18.6, 74, 82, glass_), (-3, 5, 5.2, 18, 82, 87.5, mech), (-26.5, 8, -17, 19.5, 0, 8, tan), (-6.3, -17, 1.5, 3.6, 0, 8, tan), (20.2, 8, 27, 17, 0, 8, tan)): b.prism([(x * c - y * s, x * s + y * c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], low_, top_, look)
    add(b)
    metal = S('d2d5d2', '566871', 'b7bcba', bay=3.1, floor=3.15, x=(.1, .9), y=(.14, .88), every=2, thick=.1, gloss=.9, vary=.45, shine=.2)
    add(pile('The Artisan (180 Broome Street)', -3079.5, -1405.6, -21.2, [((-30, -28, 29, 31.5), 0, 18, S('a9a49a', '4a575e', bay=4.5, floor=4.5, x=(.08, .92), y=(.12, .88), gloss=.8, vary=.4)), ((5.2, -9, 25.2, 28.2), 18, 85, metal), ((5.2, -19, 25.2, -9), 18, 79, metal), ((-26, 10, -6, 23.5), 18, 22, mech), ((9, -5, 21, 24), 85, 89, mech)]))
    bronze = S('9b8467', '47545b', '6f6049', bay=2.9, floor=3.2, x=(.14, .86), y=(.16, .88), gloss=.85, vary=.45, shine=.15, deep=.15)
    add(pile('The Essex (Essex Crossing)', -3213.9, -1340.5, -20.9, [((-25.5, -37.5, 25, 37.2), 0, 21.6, glazed('6f6d68', '4c5a61', bay=3, floor=5.4)), ((-20.2, 5.5, 7.4, 33.3), 21.6, 87, bronze), ((-15, 12, 3, 29), 87, 92.5, mech), ((9, -25, 21, -8), 21.6, 28, mech)]))
    b = osm('Seward Park Campus (350 Grand Street)', S('c3b69c', '3c464b', bay=2.8, floor=4.4, x=(.16, .84), y=(.18, .84), every=3, thick=.16, **f_), least=2); top = max(p[:, 2].max() for _, p in b.faces); b.faces = [(i, np.c_[p[:, :2], np.where(p[:, 2] > 20, p[:, 2] + 26.5 - top, p[:, 2])]) for i, p in b.faces]; up = S('c3b69c', '3c464b', bay=5.6, floor=5.6, x=(.16, .84), y=(.2, .8), start=26.5, **f_)   # a school of six floors with two gyms on its wings, as in the laser scan
    b.prism([(-10.5, 28.3), (13.5, 31.5), (12, 45.5), (-11.5, 42.3)], 26.5, 32, up); b.prism([(-12.4, -45.6), (30, -40.2), (28, -21.9), (-3.4, -26), (-4.4, -20), (-14.4, -19.4)], 26.5, 32.6, up); b.prism([(20.8, -5.2), (25.6, -4.6), (23.8, 12.8), (19.2, 12.2)], 26.5, 33, up); add(b)
    # Hudson Square and City Hall
    add(osm('330 Hudson Street', S('cdbfa4', '414c51', bay=4.6, floor=4.0, x=(.12, .88), y=(.16, .84), **f_), {'#667799': glazed('7f8f99', '52646f', '6b7a83', floor=4)}))
    add(osm('UPS Building (Greenwich Street)', S('bda98a', '434d51', bay=6, floor=5.6, x=(.1, .9), y=(.36, .82), gloss=.5, vary=.5, deep=.3), least=2))
    # a triangle of dark brown brick with slits for windows and a round tower at each corner; its steps are from the laser scan
    b = Building('Murry Bergtraum High School', -4355.0, -2076.1, GRID); slits = dict(glass='2f3537', bay=2.4, x=(.38, .62), y=(.2, .85), gloss=.6, vary=.3, deep=.5); look, up = (S('745042', slits['glass'], floor=f, **{k: v for k, v in slits.items() if k != 'glass'}) for f in (5.8, 4.4))
    b.prism([(-45, -18.4), (6, -48.4), (9, -44), (21.4, -40), (21.4, -3), (24.6, -3), (24.6, 22), (20.4, 22), (9, 28), (6, 31.6), (-45, 2), (-43, -2), (-43, -14)], 0, 17.4, look); b.prism([(-43, -14.4), (6.6, -43.8), (14, -40), (20.4, -38), (20.4, 19.6), (14, 22), (6.6, 27.2), (-43, -2)], 17.4, 26.2, up)
    b.prism([(-44, -13.4), (-32, -13.4), (3, -33.6), (10, -42), (17, -42), (14.4, -28), (14.4, 13), (20, 28), (10, 28), (5, 18), (-32, -2.8), (-44, -2.8)], 17.4, 30.4, up); b.prism([(2, -16.6), (13.2, -16.6), (13.2, -1), (2, -1)], 30.4, 32.4, mech); b.prism([(24.6, -1), (30.6, -1), (30.6, 22), (24.6, 22)], 0, 11, look)
    for x, y in ((-48.4, -8.2), (16.8, 29.6), (17, -46.8)): b.prism(circle(x, y, 6, 14), 0, 34.2, look)
    add(b)
    low_iron = glazed('c3cfd1', '71878f', 'a9b8bb', bay=1.6, floor=4.2, y=(.1, .98), vary=.3)
    add(pile('Trinity Commons (76 Trinity Place)', -5319.9, -2394.5, -20.1, [([(-23, -20.5), (20, -20.5), (24.3, 20), (9, 20.5), (7.7, 10.5), (-24, 13.5)], 0, 24, low_iron), ([(-17.5, -17), (18, -17), (18, 1), (12, 7), (-17.5, 7)], 24, 132, low_iron), ((-14, -14, 14, 3), 132, 135, mech)]))
    return out


@lean
def buildings(): return [parapets(b) for b in table(ROWS)] + projects() + [parapets(b, .9) if b.name not in BARE else b for b in odd()]
