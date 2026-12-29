"""Manhattan below 22nd Street: the towers of the Financial District and Tribeca, the cast-iron palaces of SoHo, the Village and the East Side.

Shapes come from the city's 3-D model (a building number) or from OpenStreetMap's parts (parts-lower.json). Which wall belongs to which building is from photographs and published descriptions, seen by eye:
colours, the width of a bay and the share of glass are close, not measured. What is a plain guess says so.
"""
import numpy as np
import shapely

from heights import moved
from kit import NAMES, Building, ccw, circle, modelled, rgb, shared, style
from ornament import finished, lean, spire
from parts import parted

GRID = -29.24


def tone(hex_, curve, tint=.62):
    """A colour made darker or lighter along a curve [(light it had, light it gets), ...], both as shares of the light that falls on it, with so much of its tint left: photos in the sun show brick and stone more colourful than they are."""
    v = np.array([(int(hex_[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]); light = v @ (.25, .67, .08); v = (light + (v - light) * tint) * np.interp(light, *zip(*curve)) / max(light, 1e-4); return '%02x%02x%02x' % tuple(int(round(255 * min(q, 1) ** (1 / 2.2))) for q in v)


# Colours below are written down as a photo in the sun shows them. Paint wants the share of light a wall really gives back: limestone in the city's air .30 to .40, buff brick .2 to .3, red brick .15 to .2, white glazed brick and marble .5 to .6, dark bronze .05; glass .03 to .12, and the sky in it comes on top.
WALL = [(0, 0), (.05, .045), (.15, .145), (.30, .205), (.45, .27), (.60, .345), (.70, .42), (.80, .56), (1, .75)]
GLASS = [(0, 0), (.03, .03), (.06, .042), (.30, .095), (.60, .17), (1, .4)]
SKIN = [(0, 0), (.04, .035), (.20, .11), (.50, .22), (.75, .36), (1, .7)]   # posts and plates of a glass front


def even(hex_): return '%02x%02x%02x' % tuple(int(round(min(v, 1) ** (1 / 2.2) * 255)) for v in shared(rgb(hex_), 32))   # a shade that others have too: the table of walls is short


def S(wall, glass='363b3f', sill=None, bay=2.6, floor=3.7, x=(.28, .72), y=(.22, .8), skin=WALL, **more):
    """A style by its looks alone, so that buildings that match share one."""
    t = .9 if skin is SKIN else .62; wall, glass, sill = even(tone(wall, skin, t)), tone(glass, GLASS, 1), sill and even(tone(sill, skin, t)); key = 'lower ' + ' '.join(map(str, (wall, glass, sill, bay, floor, *x, *y, *sorted(more.items())))); return key if key in NAMES else style(key, wall, glass, sill, bay=bay, floor=floor, x=x, y=y, **more)


def stone(wall, glass='363b3f', sill=None, **more): return S(wall, glass, sill, **{**dict(gloss=.55, vary=.5, deep=.3), **more})
def glazed(wall, glass, sill=None, **more): return S(wall, glass, sill, **{**dict(bay=1.5, floor=3.9, x=(.04, .96), y=(.14, .98), shine=.4, gloss=1, vary=.25, skin=SKIN), **more})
def solid(wall, **more): return S(wall, kind='solid', **more)


def looks(tiers, tags=None, slope=None, roof=None, steep=.6):
    """The usual look(): a style, or (up to this height, style) from the ground up; tags gives other walls by the colour in parts-lower.json."""
    tiers = tiers if isinstance(tiers, list) else [(9999, tiers)]
    def look(z, n, c, low, high, area, tag='', sloping=False):
        if abs(n[2]) > .97 or abs(n[2]) > steep and not slope: return roof
        if (sloping or abs(n[2]) > .12) and slope: return slope
        if tags and tag in tags: return tags[tag]
        return next((s for top, s in tiers if z <= top), tiers[-1][1])
    return look


def osm(name, tiers, tags=None, slope=None, roof=None, turn=GRID, change=None, title=None, steep=.6, least=0.):
    """In the shape of parts-lower.json, cut where one wall ends and the next begins."""
    return parted(name, looks(tiers, tags, slope, roof, steep), 'lower', turn, title, change, least, [t for t, _ in tiers[:-1]] if isinstance(tiers, list) else ())


def city(name, bin_, tiers, slope=None, roof=None, turn=GRID, least=0., steep=.6):
    return modelled(name, bin_, looks(tiers, None, slope, roof, steep), turn, least, [t for t, _ in tiers[:-1]] if isinstance(tiers, list) else ())


def without(b, outline, top):
    """Takes out what stands on an outline (in the building's own axes) and is no higher than that."""
    g = shapely.Polygon(outline).buffer(.25); b.faces = [(s, p) for s, p in b.faces if p[:, 2].max() > top + .1 or not shapely.covers(g, shapely.MultiPoint(p[:, :2] @ b.R.T))]; return b


def raised(b, pairs): b.faces = [(s, np.c_[p[:, :2], moved(pairs, p[:, 2])]) for s, p in b.faces]; return b


def transportation():
    """225 Broadway: steps and roof in the shape of OpenStreetMap, at the heights of the laser scan of 2017, which also shows the low wing behind it."""
    base, wall = stone('d6cbb2', bay=4.4, floor=9, x=(.2, .8), y=(.1, .85)), stone('c9ae86', bay=2.7, floor=3.65); b = osm('225 Broadway (Transportation Building)', [(18, base), (400, wall)], slope=solid('7f9a86'))
    without(b, [(25.1, 13.9), (23.5, -16.7), (-25.2, -13.9), (-23.5, 16.6)], 75); raised(b, [[87, 87], [93, 100], [105, 112], [150, 158], [166, 166.5]])
    p = [(25.1, 13.9), (23.5, -16.7), (-18.2, -14.4), (-17, 16.2)]; b.prism(p, 0, 18, base, False); b.prism(p, 18, 87, wall); b.prism([(-17, 16.2), (-17.7, -3), (-24.4, -3), (-23.5, 16.6)], 0, 60, wall); b.prism([(-17.7, -3), (-18.2, -14.4), (-25.2, -13.9), (-24.4, -3)], 0, 12, wall); return b


def warren():
    """101 Warren Street, with its forest of pines on the roof of the shops. Heights are from the laser scan of 2017; it shows the trees too, but where each one stands is made up."""
    grid = S('cdc6b4', '4a5a62', '9aa39b', bay=1.55, floor=3.5, x=(.3, .94), y=(.08, .94), gloss=.8, vary=.4, deep=.3); b = osm('101 Warren Street', grid, {'#405e5e': glazed('6f8a88', '486866', floor=3.5), '#000000': glazed('4b5a5e', '35444a', floor=3.5)}, least=.5)
    wing = [(42.3, 38.4), (60.9, 37.8), (80.1, -21.1), (21, -40.2), (22.1, -21.4), (58.5, -10.8)]; without(b, wing, 47.4); raised(b, [[16, 16], [50, 42], [53, 45], [120, 118], [130.5, 124]])
    b.prism([(42.3, 38.4), (60.9, 37.8), (77.1, -12), (58.5, -10.8)], 0, 33.5, grid); b.prism([(58.5, -10.8), (77.1, -12), (80.1, -21.1), (21, -40.2), (22.1, -21.4)], 0, 47, grid)
    rng = np.random.default_rng(101); pine = [solid('4d5f3c'), solid('435537')]; bed = shapely.Polygon([(-61, -8.5), (-67, 9.5), (33, 7), (43, 34), (55, -7), (24, -9.5)]).buffer(-1.5)
    for k, q in enumerate(q for q in ((x + rng.uniform(-1.6, 1.6), y + rng.uniform(-1.4, 1.4)) for x in np.arange(-66, 56, 6.2) for y in np.arange(-8, 36, 5.6)) if shapely.contains_xy(bed, *q)): spire(b, circle(*q, rng.uniform(2, 2.8), 5, rng.uniform(0, 72)), 17, rng.uniform(21.5, 24.5), pine[k % 2])
    return b


def moynihan():
    """Daniel Patrick Moynihan Courthouse: a slab with hollowed ends between four corner blocks, bays of two heights at its ends, and a lower wing. All of it is drawn from the laser scan of 2017."""
    base, wall, pale = stone('bdb5a6', '3a4145', bay=4.4, floor=8.6, x=(.26, .74), y=(.14, .84), deep=.5), stone('c4bcac', '3f484d', bay=2.2, floor=4.3, x=(.24, .76), y=(.24, .82)), solid('c4bcac'); b = Building('Daniel Patrick Moynihan Courthouse', -4279, -1804.2, GRID)
    slab = [(-34.5, -41), (18, -43.2), (20.5, -12.5), (-35.1, -9.8)]; west, east = [(-35.2, -13.5), (-39.5, -17.7), (-41.1, -23.7), (-40.3, -30.8), (-37, -36), (-34.7, -37)], [(18.4, -39), (21.7, -39.2), (23.8, -34.6), (25.1, -28.6), (24.8, -22.6), (22.6, -16.8), (20.1, -16.5)]
    for p, z in ((slab, 128), (west, 104), (east, 74)): b.prism(p, 0, 34.4, base, False); b.prism(p, 34.4, z, wall)
    body = ccw([(-34.4, -10.4), (-33.5, -15.5), (-28, -17.5), (-24.5, -21.5), (-23.3, -25.5), (-24.5, -29.5), (-28.5, -33.5), (-34, -35.5), (-33.9, -40.4), (17.4, -42.6), (14.5, -37), (11, -34), (8.5, -30), (8, -26), (9, -22), (12, -18.5), (16, -16.5), (19.9, -13.1)]); deck = ccw([(-19.5, -13.6), (5, -14.8), (5.5, -20), (4.6, -26), (5, -32), (7.5, -39), (-21, -37.7), (-20.3, -32), (-19.5, -25.5), (-20, -19)])
    b.prism(body, 128, 138, wall, False); b.flat(body, 138, pale, [deck]); b.prism(deck, 131, 138, pale, False); b.flat(deck, 131)
    for p in ([(-33.5, -10.8), (-21, -11.4), (-21.3, -15.4), (-33, -15)], [(5.5, -12.9), (19.2, -13.5), (16, -16.3), (12, -18), (5.7, -17.5)], [(-33.6, -36), (-33.4, -40.1), (-21, -40.6), (-21.5, -36.5)], [(4.5, -41.7), (16.8, -42.2), (14.2, -37.3), (4.6, -36.8)]): b.prism(p, 138, 140.4, pale)
    for x in (-15, -5.5, 2): b.box(x, -25.8, 7 if x < 0 else 4, 6, 131, 137, solid('a9a69c'))
    b.prism([(-24.5, -9.5), (-1.5, -11), (3, 48), (-19, 49)], 0, 47.8, wall); b.prism([(-1.5, -11), (6.5, -11.5), (10, 37.5), (2.2, 38)], 0, 32.4, wall); b.prism([(-32.3, -9.5), (-24.5, -9.8), (-20.6, 39.5), (-28.9, 40.4)], 0, 8.4, base)
    b.prism([(30.4, -44.4), (25.1, -50.2), (2.2, -46.7), (2.5, -42.4), (18, -43.1), (18.4, -39), (21.7, -39.2), (23.8, -34.6), (25.1, -28.6)], 0, 32.5, base); return b


def towers():
    """Tall ones that need no more than their own walls."""
    out = []; add = out.append
    # new glass and stone of the Financial District
    add(osm('30 Park Place', [(28, stone('cfc4ae', '333a40', bay=4.2, floor=5, x=(.22, .78), y=(.15, .85))), (232, stone('dad0bc', '434e56', bay=3.2, floor=3.45, x=(.2, .8), y=(.18, .86), every=4, thick=.14)), (400, stone('dcd3c0', '56646d', bay=3.2, floor=3.45, x=(.12, .88), y=(.1, .9), night=.12))]))
    add(osm('125 Greenwich Street', glazed('aebfc7', '7d99a8', '94aab5', floor=3.15, y=(.1, 1), shine=.55, vary=.18), change=rounded(3.2)))
    add(osm('One Manhattan Square', glazed('9fb6c4', '6d8da3', '86a2b3', floor=3.2, y=(.12, 1), every=8, thick=.2, vary=.3), {'#88674f': stone('9a7a60', bay=3)}))
    add(osm('50 West Street', glazed('b3c2ca', '678799', '86a0ae', floor=3.6, y=(.1, 1), shine=.5, vary=.2)))
    add(osm('130 William Street', [(222, stone('544d47', '3a4349', bay=3.1, floor=3.6, x=(.2, .8), y=(.14, .84), deep=.45, vary=.6)), (400, stone('6b5a44', '39424a', bay=3.1, floor=7.2, x=(.16, .84), y=(.08, .88), deep=.9))]))
    add(osm('60 Wall Street', [(20, stone('b7b3a6', '39464a', bay=6.4, floor=20, x=(.2, .8), y=(.05, .85), deep=1.2)), (400, S('a9aba2', '4a6468', '66787a', bay=1.6, floor=3.95, x=(.12, .88), y=(.2, .94), every=5, thick=.26, gloss=.9, vary=.3, deep=.2))], slope=solid('5f6f6b', shine=.15)))
    add(osm('Barclay Tower', [(17, stone('d8ccb2', bay=4, floor=8)), (178, stone('cfc0a2', '46545c', bay=2.9, floor=3.15, x=(.18, .82), y=(.22, .84))), (400, stone('d8ccb2', '56666f', bay=2.9, floor=6.3, x=(.2, .8), y=(.08, .9), night=.15))]))
    add(osm('W New York Downtown (123 Washington Street)', glazed('88949a', '45525b', '6c7880', floor=3.25, x=(.06, .94), y=(.24, .96), every=4, thick=.22, vary=.55)))
    add(osm('180 Maiden Lane', glazed('55706c', '3c5a57', '4b6562', floor=3.85, y=(.3, .98), shine=.35, vary=.2), slope=glazed('6d938b', '486f69', bay=2, floor=2.6)))
    add(osm('Millennium Hilton (55 Church Street)', glazed('15181b', '1e252b', '181c1f', bay=1.6, floor=3, x=(.03, .97), y=(.05, .97), shine=.6, vary=.2)))
    add(osm('32 Old Slip', S('9d978d', '3b4a50', '4a5558', bay=1.6, floor=3.95, kind='bands', x=(.03, .97), y=(.38, .96), gloss=.9, vary=.25), {'#505e61': glazed('3f4d52', '2e3b41', '3a474c', y=(.34, .98), vary=.25)}))
    add(osm('17 State Street', glazed('a9b9c4', '7f98a8', '93aab8', floor=3.75, y=(.08, 1), shine=.85, vary=.12), {'#ffffff': stone('d9d9d4', '4a565d', bay=1.8, floor=3.75), '#d3d2cf': glazed('b9c3c9', '8297a4', floor=3.75, shine=.7)}))
    add(transportation())
    add(osm('2 Gold Street', stone('c4b592', '434d52', bay=2.9, floor=2.95, x=(.2, .8), y=(.25, .85))))
    add(osm('125 Broad Street', S('c3bdaf', '343b40', bay=1.7, floor=3.85, x=(.16, .84), y=(.28, .84), gloss=.6, vary=.35, deep=.6)))
    add(osm('Tribeca Tower', S('b27a63', '4a555b', bay=2.8, floor=2.9, kind='bands', x=(.06, .94), y=(.34, .88), gloss=.7, vary=.5)))
    add(osm('Downtown Athletic Club', [(22, stone('a2724a', bay=3.4, floor=5.2, x=(.24, .76), y=(.12, .82))), (400, stone('b17b4e', '34383a', '8f6340', bay=2.5, floor=3.6, x=(.3, .7), y=(.24, .8), every=3, thick=.16))]))
    add(notes(osm('15 William', stone('74726d', '454f55', bay=2.9, floor=3.1, x=(.16, .84), y=(.22, .84), deep=.15), {'#ffff00': solid('d9b52c')})))
    add(osm('75 Wall Street', [(128, stone('a4876a', '3b444a', bay=1.9, floor=3.7, x=(.2, .8), y=(.26, .84), deep=.2)), (400, stone('b79c7f', '4a565d', bay=1.9, floor=3.7, x=(.2, .8), y=(.2, .86)))], {'#ffffff': S('dfe2e0', 'b9c6cc', bay=1.9, floor=3.7, x=(.1, .9), y=(.1, .9), night=.7)}))
    add(osm('10 Liberty Street', stone('bd9f80', '4a555b', bay=2.8, floor=2.95, x=(.18, .82), y=(.24, .84), deep=.2)))
    add(osm('77 Greenwich Street', [(45, stone('d5cdbc', '4f5d64', bay=3, floor=4.4, x=(.2, .8), y=(.15, .88))), (400, glazed('dfe3e3', '7f97a3', 'c3cdd0', bay=3.2, floor=3.5, x=(.1, .56), y=(.06, .98), vary=.3))]))
    add(osm('80 Pine Street', glazed('767d7f', '323c42', '5a6467', bay=1.45, floor=3.75, x=(.1, .9), y=(.36, .94), shine=.25, gloss=.8, vary=.45)))
    add(osm('60 Broad Street', glazed('8d8f8e', '39434a', '6a7072', bay=1.5, floor=3.75, x=(.1, .9), y=(.36, .94), shine=.2, gloss=.8, vary=.45)))
    add(osm('48 Wall Street (Bank of New York)', [(16, stone('c9c0ac', bay=4, floor=8, x=(.26, .74), y=(.12, .8))), (400, stone('c7bda7', bay=2.5, floor=3.65))], slope=solid('8fa593'), least=.5))
    add(osm('20 Pine Street', [(16, stone('d9d0bd', bay=4, floor=8, x=(.22, .78), y=(.1, .84))), (400, stone('d9d2c0', '3b4246', bay=2.4, floor=3.7))]))
    add(osm('Verizon Building (Barclay-Vesey)', [(18, stone('cdbb9c', bay=4.6, floor=9, x=(.2, .8), y=(.06, .78))), (400, stone('b08e6c', '3a3a3b', '8a6c52', bay=1.95, floor=4, x=(.3, .72), y=(.26, .82), every=6, thick=.2))]))
    add(osm('The Dominick', glazed('b4c0c6', '66808f', '9aabb4', floor=3.3, y=(.1, .98), every=6, thick=.14, vary=.35)))
    add(osm('61 Broadway', [(20, stone('cfc8b8', bay=4.4, floor=6.6, x=(.18, .82), y=(.1, .86))), (400, stone('cbc5b6', '3c4246', 'aba596', bay=2.5, floor=3.75, x=(.24, .76), every=2, thick=.14))]))
    add(osm('99 Washington Street', stone('d6d5ca', '57636a', bay=3, floor=2.85, x=(.2, .8), y=(.26, .86), deep=.12)))
    add(osm('32 Avenue of the Americas (AT&T Long Lines)', stone('a98a68', '37393a', '8d7054', bay=2.1, floor=3.95, x=(.3, .7), y=(.24, .8), every=4, thick=.2), {'#778899': glazed('9aa6ac', '5f737e', bay=1.6, floor=4)}, slope=solid('9aa4a8', shine=.3), least=1))
    add(osm('39 Broadway (Harriman Building)', [(18, stone('d0c4a8', bay=4.2, floor=6)), (400, stone('cfbf9d', bay=2.5, floor=3.6))]))
    add(moynihan())
    add(osm('22 Cortlandt Street', S('c8c2ac', '2f363a', 'a7a290', bay=1.6, floor=3.85, x=(.22, .82), y=(.28, .9), gloss=.7, vary=.35, deep=.3), {'#201d1f': glazed('26282a', '2c3338')}))
    add(osm('50 Broadway', stone('c6bea9', bay=2.5, floor=3.6)))
    add(osm('63 Wall Street', [(22, stone('d3c6ab', bay=3.6, floor=5)), (400, stone('d6c7a9', bay=2.3, floor=3.6))], slope=solid('8d8a7f')))
    add(osm('88 Greenwich Street', [(20, stone('d6c9a9', bay=3.4, floor=5)), (400, stone('d3c19b', bay=2.4, floor=3.5, every=4, thick=.12))], {'#606966': solid('606966')}, slope=solid('8f9b8c')))
    add(osm('Ritz-Carlton Battery Park', stone('bd9068', '46525a', bay=2.8, floor=3.2, x=(.2, .8), y=(.24, .84), deep=.2), {'#778899': glazed('a7b8c1', '69838f', floor=3.2)}, slope=glazed('a7b8c1', '69838f', floor=3.2)))
    add(osm('One Seaport Plaza', S('a48f7c', '333b41', bay=1.55, floor=3.85, kind='bands', x=(.04, .96), y=(.4, .92), gloss=.8, vary=.4)))
    add(osm('Confucius Plaza', S('a3624c', '3c4347', bay=3.2, floor=2.75, x=(.2, .8), y=(.3, .86), gloss=.5, vary=.7, deep=.3)))
    add(osm('45 Broadway', S('b5a180', '3f4d55', bay=1.6, floor=3.85, kind='bands', x=(.04, .96), y=(.42, .94), gloss=.85)))
    add(osm('120 Wall Street', [(20, stone('c7a58c', bay=3.6, floor=6.4, x=(.2, .8), y=(.1, .84))), (400, stone('e4dcc4', '3b4246', bay=2.3, floor=3.6))]))
    add(osm('116 John Street', [(14, stone('cfc5ae', bay=3.4, floor=6.5)), (400, stone('dfd7bf', '3b4246', bay=2.3, floor=3.6))]))
    add(osm('33 Whitehall Street', glazed('33475a', '2c4254', '30465a', floor=3.8, y=(.05, .98), shine=.75, vary=.15)))
    add(osm('110 William Street', S('b9b5a6', '3a4348', '9a988d', bay=1.6, floor=3.65, x=(.1, .9), y=(.34, .9), gloss=.7)))
    add(osm('2 Broadway', glazed('a3b5ad', '708883', '8b9f97', floor=3.95, y=(.26, .98), shine=.45, vary=.35)))
    add(osm('One Exchange Plaza', S('c5a987', '3f4a50', bay=1.6, floor=3.85, kind='bands', x=(.05, .95), y=(.42, .92), gloss=.8)))
    add(osm('80 Broad Street', [(16, stone('b9a58e', bay=3.4, floor=5.2)), (400, stone('d6cbb8', '383d40', bay=2.3, floor=3.6))]))
    add(osm('200 Water Street', S('b9bdb4', '3d474c', '93a097', bay=1.55, floor=3.85, x=(.08, .92), y=(.34, .94), shine=.15, gloss=.8)))
    add(warren())
    add(osm('55 Broad Street', glazed('63676a', '30383e', '4a5054', floor=3.85, x=(.08, .92), y=(.3, .96), shine=.25, vary=.4)))
    add(osm('175 Water Street', S('b3a08b', '3c464c', bay=1.6, floor=3.9, kind='bands', x=(.05, .95), y=(.4, .92), gloss=.85), {'#5b656e': glazed('7d8c96', '485a66', floor=3.9)}))
    add(osm('The Visionaire', S('c89f72', '5d707a', '9b8465', bay=1.6, floor=3.35, x=(.12, .88), y=(.28, .94), gloss=.9, vary=.35), {'': glazed('b4c2c8', '75909c', floor=3.35)}))
    add(osm('21 West Street', [(18, stone('a8764f', bay=3.2, floor=5.4)), (400, stone('b78a60', '35393b', '9b7048', bay=2.2, floor=3.6, x=(.26, .74)))]))
    add(osm('33 Maiden Lane', stone('b9a68a', '3c454a', bay=2.1, floor=4, x=(.28, .72), y=(.24, .8), deep=.35)))
    add(osm('60 Hudson Street (Western Union)', [(34, stone('9a6243', '333638', bay=2.35, floor=3.95)), (70, stone('aa7350', '333638', bay=2.35, floor=3.95)), (400, stone('bb8661', '333638', bay=2.35, floor=3.95))], least=.5))
    add(osm('40 Broad Street', stone('cdbb9b', '3f484d', bay=2.6, floor=3.3), {'#bc8985': solid('9c6f63')}))
    add(osm('222 Broadway', S('dcd5c5', '363e43', 'b9b3a5', bay=1.7, floor=3.85, x=(.2, .82), y=(.3, .88), gloss=.7)))
    add(osm('29 Broadway', S('dfddd4', '2f3437', '46484a', bay=2.1, floor=3.6, kind='bands', x=(.1, .9), y=(.34, .86), gloss=.5, vary=.4)))
    add(osm('40 Fulton Street', S('8c5f49', '363f44', bay=1.6, floor=3.85, kind='bands', x=(.05, .95), y=(.4, .9), gloss=.8)))
    add(osm('Millennium Tower Residences', stone('c79a6d', '4a575f', bay=2.8, floor=3.2, x=(.18, .82), y=(.24, .86), deep=.2)))
    add(osm('Marriott Downtown', stone('a87650', '434c51', bay=3.4, floor=2.8, x=(.2, .8), y=(.26, .84), deep=.15)))
    add(osm('Georgetown Plaza', stone('c3b395', '434c50', bay=3, floor=2.8, x=(.18, .82), y=(.3, .86), deep=.2)))
    add(osm('250 Broadway', S('8b897c', '343c41', '6e6d62', bay=1.55, floor=3.75, x=(.12, .88), y=(.36, .94), shine=.15, gloss=.8)))
    add(osm('2 Rector Street', [(20, stone('d6cdb9', bay=4, floor=6.4)), (400, stone('dcd3c0', bay=2.6, floor=3.7))], slope=solid('7fa191')))
    add(osm('20 Broad Street', S('b8bcbc', '3b454b', '8d9493', bay=1.5, floor=3.7, x=(.1, .9), y=(.34, .94), gloss=.8)))
    add(osm('45 Wall Street', stone('b9b5aa', '434d53', bay=2.8, floor=3.1, x=(.16, .84), y=(.28, .86), deep=.15)))
    add(osm('270 Broadway', stone('d8d0ba', bay=2.6, floor=3.7), {'#778899': glazed('8c9aa2', '5a6c78')}))
    add(osm('37 Wall Street', [(24, stone('cfc6b4', bay=3.8, floor=5.6, x=(.22, .78), y=(.12, .84))), (400, stone('9a6650', bay=2.6, floor=3.7))], {'#c5bfb1': stone('cfc6b4', bay=2.6)}))
    add(osm('100 Broadway (American Surety)', [(22, stone('d0c8b6', bay=4.6, floor=11, x=(.2, .8), y=(.04, .9), deep=.9)), (400, stone('d3ccb9', bay=2.5, floor=3.9))]))
    add(osm('71 Broadway (Empire Building)', [(16, stone('cfc6b0', bay=4.4, floor=8, x=(.2, .8), y=(.06, .84), deep=.6)), (400, stone('dcd2ba', bay=2.6, floor=4))]))
    add(osm('25 Broadway (Cunard Building)', [(20, stone('d0c8b4', bay=6.4, floor=18, x=(.28, .72), y=(.05, .72), deep=.8)), (400, stone('d5ccb6', bay=2.6, floor=3.9))], slope=solid('8b9a90')))
    add(osm('11 Broadway (Bowling Green Offices)', [(16, stone('c9c0ab', bay=4.2, floor=7.6, x=(.2, .8), y=(.08, .84), deep=.5)), (400, stone('e0d8bf', bay=2.2, floor=3.8, every=3, thick=.16))], slope=solid('7f9288')))
    add(osm('111 John Street', stone('d3c0a2', bay=2.4, floor=3.6), {'#b79476': stone('b2885f', bay=2.4, floor=3.6)}))
    add(osm('99 John Street', stone('d5cdb4', bay=2.4, floor=3.6)))
    add(osm('2 Wall Street', [(18, stone('d2cab8', bay=3.8, floor=6, x=(.22, .78), y=(.1, .84))), (400, stone('d0c9b9', bay=2.3, floor=3.6))]))
    add(osm('15 Beekman', S('a9a8a3', '4a545a', bay=3, floor=3.4, x=(.2, .8), y=(.2, .86), gloss=.7)))
    add(osm('123 William Street', stone('dddcc4', '39434a', bay=2, floor=3.6, x=(.2, .8), y=(.32, .86))))
    add(osm('101 Avenue of the Americas', S('94765e', '4c5f58', bay=1.6, floor=3.95, kind='bands', x=(.05, .95), y=(.4, .92), gloss=.85), {'#5e6f5f': glazed('6b7f72', '4a6158')}))
    add(osm('PUBLIC Hotel (215 Chrystie Street)', S('c9c6bd', '61757f', bay=3.4, floor=3.05, x=(.1, .9), y=(.1, .94), gloss=.95, vary=.4, deep=.7)))
    add(osm('111 Eighth Avenue', [(18, stone('a5835f', bay=6.2, floor=6, x=(.1, .9), y=(.14, .84))), (400, stone('a47d59', '3a3f42', '8f6b4c', bay=2.1, floor=4.1, x=(.14, .86), y=(.3, .84), every=3, thick=.22))], least=2))
    add(osm('101 Barclay Street', glazed('b7bfbb', '5d7570', '9aa7a1', floor=4.05, y=(.3, .96), shine=.3, vary=.25), slope=glazed('a7b8b5', '6d8783', bay=2, floor=2), least=1))
    add(osm('NoMo SoHo', S('aba89f', '48535a', bay=3.2, floor=3.1, x=(.14, .86), y=(.2, .88), gloss=.8, vary=.4), slope=glazed('c5cecd', '8fa5a3', bay=1.4, floor=1.4, night=.3)))
    add(osm('33 Beekman Street', stone('9a7f66', '414a4f', bay=2.7, floor=3.05, x=(.24, .76)), {'#848684': S('8d8f8d', '46525a', bay=2, floor=4.5, x=(.1, .9), y=(.1, .9))}))
    add(osm('90 Washington Street', stone('bca88c', '3d464a', bay=2, floor=3.6, x=(.18, .82), y=(.36, .88), deep=.15)))
    add(osm('75 Varick Street (Holland Plaza)', [(400, stone('b59f86', '39403f', bay=3.3, floor=4, x=(.12, .88), y=(.26, .86), every=2, thick=.2))], least=1))
    add(osm('Health Building', stone('d8d0b9', bay=3.4, floor=4.1, x=(.32, .68), y=(.18, .78))))
    add(osm('Civil Courthouse', S('8d8b80', '333b40', bay=3, floor=4.2, x=(.3, .7), y=(.2, .85), deep=.4), {'#ddd4b5': stone('d6ceb4', bay=3, floor=4.2)}))
    add(osm('65 Broadway (American Express)', [(16, stone('dcd3bd', bay=5.2, floor=15, x=(.24, .76), y=(.08, .86), deep=.9)), (400, stone('e0d8c3', bay=2.6, floor=3.9))]))
    add(osm("St. John's Terminal", [(16, S('8d6f5d', '3c464b', bay=6, floor=5.3, x=(.1, .9), y=(.3, .84), gloss=.6)), (400, glazed('8f9ba0', '53666f', '6d7b82', bay=3, floor=4.4, y=(.12, .94), every=3, thick=.12))], least=2))
    # in the city's own shape
    add(city('14 Wall Street (Bankers Trust)', 1001025, [(24, stone('cdc5b4', bay=4.4, floor=11, x=(.2, .8), y=(.05, .88), deep=.8)), (128, stone('d2cab8', bay=2.4, floor=3.75)), (400, stone('d0c7b4', bay=2.6, floor=8, x=(.24, .76), y=(.1, .84), deep=.6))], slope=solid('b5ad9b', night=.25)))
    add(city('Equitable Building (120 Broadway)', 1001026, [(22, stone('cfc5b0', bay=4.8, floor=10.5, x=(.18, .82), y=(.05, .88), deep=.7)), (146, stone('d8cfba', bay=2.6, floor=3.85, x=(.22, .78), every=-3, thick=.5)), (400, stone('dad2be', bay=4.6, floor=8, x=(.2, .8), y=(.06, .86), deep=.7))]))
    add(city('15 Broad Street and the House of Morgan', 1078988, [(27, stone('d3c9b5', bay=5.2, floor=12, x=(.3, .7), y=(.1, .8), deep=.6)), (400, stone('d3c7ae', bay=2.5, floor=3.85))]))
    add(city('290 Broadway (Ted Weiss Federal Building)', 1083094, S('c6bdae', '3f4b52', bay=1.6, floor=4.05, x=(.24, .76), y=(.26, .82), every=5, thick=.2, gloss=.8), slope=solid('b5ada0')))
    add(city('75 Broad Street (ITT Building)', 1000849, [(16, stone('d0c6af', bay=4.6, floor=14, x=(.24, .76), y=(.1, .8), deep=.6)), (400, stone('d2c7ae', bay=2.5, floor=3.7))]))
    add(city('1 Battery Park Plaza', 1000021, S('6d655c', '2f3438', '57514a', bay=1.5, floor=3.8, x=(.24, .92), y=(.3, .96), gloss=.8, vary=.35, deep=.3)))
    add(city('1 State Street Plaza', 1000018, S('55504b', '2c3236', '454240', bay=1.5, floor=3.8, x=(.2, .92), y=(.3, .96), gloss=.85, vary=.35, deep=.25)))
    add(city('85 Broad Street', 1066031, S('957a66', '38434a', bay=1.65, floor=4, x=(.2, .8), y=(.3, .84), gloss=.8, vary=.35, deep=.35)))
    add(city('88 Pine Street (Wall Street Plaza)', 1000876, S('e3e3dc', '2a3237', bay=6.1, floor=3.9, kind='bands', x=(.05, .95), y=(.36, .92), shine=.15, gloss=.9, vary=.25, deep=.3)))
    add(city('17 Battery Place (Whitehall Building)', 1082634, [(16, stone('cbbfa7', bay=4, floor=7.2)), (400, stone('bd9a78', bay=2.5, floor=3.65))]))
    add(city('115 Broadway (U.S. Realty Building)', 1001030, [(18, stone('cfc6b4', bay=4.2, floor=8, x=(.18, .82), y=(.06, .88), deep=.6)), (400, stone('d3cbb9', '3a4044', 'b9b1a0', bay=2.2, floor=3.8, x=(.28, .74), every=3, thick=.14))]))
    add(city('Walker Tower', 1013854, stone('bd9a74', '3b4143', 'a07f5d', bay=2.3, floor=3.9, x=(.2, .8), y=(.22, .84), every=3, thick=.2)))
    add(city('One Fifth Avenue', 1008847, [(14, stone('c9bda6', bay=3.6, floor=6.4)), (400, stone('b7966e', '34383a', bay=2.7, floor=3.2, every=4, thick=.12))]))
    add(city('770 Broadway (Wanamaker Annex)', 1008952, stone('c4bba8', '353b3e', bay=3.4, floor=4.6, x=(.14, .86), y=(.14, .84), every=3, thick=.2)))
    add(city('200 Park Avenue South (Everett Building)', 1016131, [(12, stone('cfc6b3', bay=5, floor=6)), (400, stone('d3cbb8', '363c40', bay=2.5, floor=3.9, x=(.14, .86), y=(.22, .84), every=3, thick=.2))]))
    add(city('99 Seventh Avenue (Barneys)', 1014572, stone('c7b48c', '3a4144', bay=2.6, floor=4, x=(.16, .84), y=(.26, .84), every=3, thick=.18)))
    add(city('346 Broadway (New York Life)', 1001835, [(400, stone('d6d0c0', bay=2.7, floor=4.3, x=(.26, .74), y=(.16, .82), every=4, thick=.12))]))
    add(city('66 Leonard Street (Textile Building)', 1001877, stone('cfc3ab', '383d40', bay=2.6, floor=4.3, x=(.18, .82), y=(.18, .84), every=3, thick=.16)))
    add(city('Westbeth', 1012047, stone('bda98a', '3c4244', bay=3.4, floor=4.2, x=(.14, .86), y=(.24, .84))))
    return out


def rounded(r):
    def change(blocks): return [(shapely.simplify(shapely.buffer(shapely.buffer(b[0], -r), r, quad_segs=4), .15), *b[1:]) if b[0].area > 40 * r else b for b in blocks]
    return change


def notes(b):
    """Yellow bricks among the grey, like notes stuck to the wall; where they stick is made up."""
    look, rng, more = NAMES[solid('d9b52c')], np.random.default_rng(15), []
    for s, p in b.faces:
        if s in (0, look) or np.ptp(p[:, 2]) < 25 or len(p) != 4: continue
        z0, z1 = p[:, 2].min(), p[:, 2].max(); a, c = p[p[:, 2] < z0 + .1][:2, :2]; L = np.hypot(*(c - a))
        if L < 6: continue
        d = (c - a) / L; n = np.array([d[1], -d[0]])
        for _ in range(int(L * (z1 - z0) / 330)):
            u, z = 2.9 * rng.integers(0, max(1, int(L / 2.9))) + .1, 3.1 * rng.integers(4, max(5, int((z1 - 4) / 3.1))); q = a + d * u + n * .06; e = q + d * .55; more.append((look, np.array([(*q, z), (*e, z), (*e, z + 3), (*q, z + 3)])))
    b.faces += more; return b


def others():
    """The next tall ones, and a few lower ones everybody passes. Colours marked in OpenStreetMap guided those without a published description."""
    out = []; add = out.append
    add(city('26 Broadway (Standard Oil Building)', 1000811, [(23, stone('cfc5ae', bay=4.4, floor=11, x=(.22, .78), y=(.06, .8), deep=.7)), (118, stone('d6ccb4', bay=2.5, floor=3.9)), (400, stone('d8ceb6', bay=3.2, floor=8, x=(.26, .74), y=(.1, .82), deep=.7))], slope=solid('d3c9b2')))
    add(city('90 Church Street (Federal Office Building)', 1001230, [(12, stone('b9b2a4', bay=3.6, floor=6, x=(.24, .76), y=(.16, .84), deep=.5)), (400, stone('d3cbba', '3a4145', 'bdb5a4', bay=3.1, floor=4.05, x=(.26, .74), y=(.2, .9), deep=.4))]))
    add(city('59 Maiden Lane (Home Insurance)', 1079043, S('bfc2bf', '30383d', '6f7675', bay=1.55, floor=3.9, x=(.24, .8), y=(.32, .96), gloss=.8, vary=.3, deep=.3)))
    add(city('100 Wall Street', 1000875, glazed('626e75', '36434c', '49545b', bay=1.5, floor=3.8, x=(.08, .92), y=(.34, .96), shine=.25, vary=.35)))
    add(city('7 Hanover Square', 1000855, [(27, stone('c8bba6', bay=2.35, floor=4.4, x=(.2, .8), y=(.2, .86), gloss=.7)), (400, stone('9a5c48', '39444a', bay=2.35, floor=3.9, x=(.2, .8), y=(.28, .84), gloss=.7, deep=.15))]))
    add(biplane(city('77 Water Street', 1000863, S('8f9594', '2b3439', bay=1.5, floor=3.95, kind='bands', x=(.03, .97), y=(.4, .96), shine=.2, gloss=.9, vary=.25))))
    add(osm('Bellevue Hospital', stone('bfb5a3', '3a4246', bay=3.2, floor=3.95, x=(.14, .86), y=(.4, .8), deep=.6)))
    add(osm('Liberty Luxe', stone('a87c63', '48555c', bay=2.8, floor=3.1, x=(.16, .84), y=(.24, .86), deep=.15), {'#84938c': glazed('a9b5b2', '62787a', floor=3.1)}))
    add(city('Liberty Green', 1087848, stone('a87c63', '48555c', bay=2.8, floor=3.1, x=(.14, .86), y=(.22, .88), deep=.15)))
    add(osm('Riverhouse', stone('b08478', '51616a', bay=2.8, floor=3.2, x=(.1, .9), y=(.16, .92), deep=.15)))
    add(osm('Hilary Gardens', S('c6b293', '434b50', bay=3.4, floor=2.75, x=(.12, .88), y=(.34, .88), gloss=.6, deep=.4)))
    add(city('11 Wall Street', 1078982, [(16, stone('dcd6c8', bay=3.6, floor=7.4, x=(.22, .78), y=(.1, .84))), (400, stone('e2dccd', bay=2.5, floor=3.8))]))
    add(city('111 Wall Street', 1000868, glazed('9aa8ae', '566a75', '7d8d95', bay=1.5, floor=4, x=(.05, .95), y=(.2, .98), shine=.45, vary=.35)))
    add(osm('33 Park Row', [(20, S('46403c', '53626a', '8a6248', bay=2.8, floor=5, x=(.06, .94), y=(.14, .94), gloss=.95, vary=.5)), (400, S('46403c', '4d5c64', '946a4c', bay=2.8, floor=3.7, x=(.06, .66), y=(.12, .96), gloss=.95, vary=.4, deep=.5))]))
    add(osm('Greenwich West', stone('bfae93', '414b50', '8d7a62', bay=2.7, floor=3.25, x=(.12, .88), y=(.2, .86), vary=.35), change=rounded(3)))
    add(osm('200 Chambers Street', glazed('9fb0ab', '5e7577', '84958f', floor=3.15, x=(.05, .95), y=(.18, .96), shine=.35, vary=.4)))
    for n in (200, 400, 600): add(osm(f'Gateway Plaza {n}', S('d2c4a2', '3f474b', 'b7a684', bay=3, floor=2.65, x=(.14, .86), y=(.34, .86), gloss=.55, deep=.25)))
    add(city('95 Wall Street', 1000864, glazed('403d3a', '2b3034', '35322f', floor=3.6, x=(.08, .92), y=(.3, .96), shine=.25, vary=.35)))
    add(city('100 William Street', 1001116, S('4b514f', '23292d', bay=1.6, floor=3.95, kind='bands', x=(.02, .98), y=(.46, .9), gloss=.85, vary=.25, deep=.4)))
    add(osm('25 Water Street', S('bfc0bd', '3f4a50', bay=3.1, floor=4.15, x=(.2, .8), y=(.2, .86), gloss=.7, deep=.2), {'new': glazed('a3b0b6', '5f747f', floor=3.2)}, change=topped))
    add(osm('Park Towers', S('d3c6aa', '444c50', bay=3, floor=2.75, x=(.16, .84), y=(.32, .86), gloss=.6, vary=.6)))
    add(osm('90 Broad Street', [(16, stone('bdb4a2', bay=3.6, floor=5.2)), (400, stone('c3baa8', bay=2.4, floor=3.7))]))
    add(bowery360())
    add(osm('99 Wall Street', stone('ded5bd', bay=2.4, floor=3.6)))
    add(city('Broad Exchange Building (25 Broad Street)', 1000824, [(16, stone('cdc4b2', bay=4, floor=7, x=(.24, .76), y=(.08, .84), deep=.5)), (72, stone('c0b19b', bay=2.5, floor=3.9)), (400, stone('d0c5b0', bay=2.5, floor=3.9, every=2, thick=.2))]))
    add(city('257 Park Avenue South', 1017947, [(16, stone('cfc4ad', bay=4.4, floor=7, x=(.16, .84), y=(.08, .84))), (400, stone('b89d7c', '383d40', '9b8263', bay=2.4, floor=4.1, x=(.16, .84), y=(.24, .84), every=4, thick=.14))]))
    add(city('150 Broadway (Westinghouse Building)', 1001087, [(16, stone('d0c6b0', bay=3.8, floor=6)), (400, stone('c3b290', bay=2.4, floor=3.7))]))
    add(osm('100 Maiden Lane', [(14, stone('cdc5b2', bay=3.8, floor=6)), (400, stone('dfd8c4', bay=2.4, floor=3.6))]))
    add(osm('150 William Street', [(16, stone('cdc4b0', bay=4, floor=6.4)), (400, stone('d3cab5', bay=2.6, floor=3.7))], {'#7b7c76': solid('7b7c76')}, slope=solid('8a8f88')))
    add(osm('1 Whitehall Street', stone('b0a798', '3b4347', bay=1.7, floor=3.6, x=(.12, .88), y=(.36, .88), deep=.2)))
    add(city('100 Church Street', 1001409, S('c3c6c1', '323a3f', bay=1.6, floor=3.7, kind='bands', x=(.05, .95), y=(.38, .9), gloss=.7, vary=.4)))
    add(osm('570 Broome', S('b3b2ad', '46525a', '8f8f8b', bay=4.6, floor=9.7, x=(.09, .91), y=(.04, .95), shine=.1, gloss=.95, deep=.7)))
    add(osm('Zero Irving', glazed('a7b1b5', '5d737e', '8b979c', bay=1.6, floor=4.1, y=(.16, .98), shine=.4, vary=.4)))
    add(city('80 Eighth Avenue', 1013711, stone('bda882', bay=2.4, floor=3.75)))
    add(city('The Solaire', 1086174, [(14, stone('b9a58f', '46525a', bay=2.8, floor=3.6, x=(.14, .86), y=(.2, .88))), (77.5, stone('a8705a', '4a5a64', bay=2.8, floor=3, x=(.16, .84), y=(.24, .86), deep=.15)), (400, solid('39486a', shine=.3))]))
    add(city('15 Maiden Lane', 1001097, stone('cfc4a6', bay=2.4, floor=3.7), slope=solid('8d9a8c')))
    add(osm('The Caledonia', stone('a9775b', '47545b', bay=2.8, floor=3.05, x=(.16, .84), y=(.24, .86), deep=.15), {'#b1afa2': glazed('a9b1ae', '667a80', floor=3.05), '#bebfaf': glazed('b9bfb8', '788a8c', floor=3.3)}, least=.5))
    add(city('180 Water Street', 1001134, glazed('2a2d30', '343f46', '232629', bay=1.6, floor=3.5, x=(.07, .93), y=(.2, .97), shine=.35, vary=.4)))
    add(osm('80 John Street', stone('c0b494', bay=2.4, floor=3.6)))
    return out


def bowery360():
    """Straight up from the outline of the lot; its real steps to the north and east are left out, because their size isn't known."""
    b = Building('360 Bowery', -3545.6, -326.5, -32.2); b.prism([(19.4, -10.3), (11.9, 12.8), (-19.1, 12.8), (-19.5, -12.7), (-11.8, -12.8), (-11.6, -6.7)], 0, 97.5, S('4c4d4f', '4a565d', 'c49b8a', bay=1.6, floor=4.3, x=(.09, .91), y=(.28, .98), gloss=.95, vary=.35, deep=.5)); return b


def topped(blocks):
    """25 Water Street's ten new storeys of glass; 3.2 m each and 2 m in from the edge are a guess."""
    b = max(blocks, key=lambda q: q[0].area); return [*blocks, (shapely.buffer(b[0], -2, join_style='mitre'), b[2], b[2] + 32, b[2] + 32, *b[4:7], 'new', *b[8:])]


def biplane(b):
    """The steel copy of a biplane of the First World War on the roof, with a short green runway. It is there; which way it points and its exact place are a guess."""
    green, steel = solid('6f7f5c'), solid('c3c7c9', shine=.4); c, s = np.cos(.73), np.sin(.73)
    def at(u, v): return -11 + u * c - v * s, 6 + u * s + v * c
    def slab(u0, u1, v0, v1, z0, z1, look): b.prism([at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)], z0, z1, look, look)
    slab(-11, 11, -2.6, 2.6, 107, 107.15, green)
    slab(-3, 3, -.45, .45, 108.2, 109.1, steel); slab(1.2, 2.7, -4.2, 4.2, 108.1, 108.2, steel); slab(1.4, 2.9, -4.2, 4.2, 109.7, 109.8, steel); slab(-3.2, -2.3, -1.4, 1.4, 108.8, 108.9, steel); slab(-3.3, -2.6, -.06, .06, 108.9, 109.9, steel)
    for v in (-3, 3): slab(1.9, 2.1, v - .05, v + .05, 108.2, 109.7, steel)
    slab(1.6, 2.3, -.9, -.7, 107.15, 108.2, steel); slab(1.6, 2.3, .7, .9, 107.15, 108.2, steel); return b


# how light the stone is today, by eye: 1 as drawn, less with a century of soot, more after a cleaning
SOOT = {'30 Park Place': 1.1, 'Barclay Tower': 1, 'Equitable Building (120 Broadway)': .84, 'Verizon Building (Barclay-Vesey)': .92, '90 Church Street (Federal Office Building)': .86, '26 Broadway (Standard Oil Building)': .92, '14 Wall Street (Bankers Trust)': .88, '20 Pine Street': 1.05, '120 Wall Street': 1.08, '116 John Street': 1.05, '99 Wall Street': 1.08,
        '99 Washington Street': 1.12, '88 Pine Street (Wall Street Plaza)': 1.12, '77 Greenwich Street': 1.08, '61 Broadway': .92, '11 Broadway (Bowling Green Offices)': .95, '25 Broadway (Cunard Building)': .88, '71 Broadway (Empire Building)': .9, '65 Broadway (American Express)': 1.04, '15 Broad Street and the House of Morgan': .92, '770 Broadway (Wanamaker Annex)': .84,
        '111 Eighth Avenue': .92, 'Westbeth': .86, 'Bellevue Hospital': .84, 'Civil Courthouse': .86, 'Health Building': .92, '346 Broadway (New York Life)': 1, '200 Park Avenue South (Everett Building)': .95}


@lean
def buildings(): return finished(towers() + others(), SOOT, ['One Manhattan Square'])
