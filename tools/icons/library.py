"""The houses round the New York Public Library and Bryant Park, seen from close above.

Known: outlines, steps and heights (the city's 3-D model and laser scan); what 500 Fifth Avenue is made of (landmark report LP-2427); the plan of the new roof on the library's
branch at 455 Fifth Avenue (the city's photos of 2022 and 2024) and its height (56 m, by its architects). By eye: every colour, how windows are grouped, the slope of that roof, the arches and round windows of 10 East 40th Street."""
import numpy as np
from kit import NAMES, Building, circle, modelled, rect, style
from midtown_east import DARK, GLASS, GRID, OLD, block, ledged, sided, solid, tower, trimmed
from ornament import Front, grown, ledge

HELD = {}


def tame(colour, keep=.62):
    """Buff brick as bricks are looks like butter in the sun of the map: a part of its yellow goes, as in midtown_east.calm(), but less of it."""
    c = np.array([int(colour[i:i + 2], 16) for i in (0, 2, 4)], float); grey = c @ (.3, .59, .11); return ''.join(f'{int(round(v)):02x}' for v in (np.clip(grey + (c - grey) * keep, 0, 255) if c[0] > c[1] > c[2] and c[1] / c[0] > .8 else c))


def wall(name, colour, glass='22272c', sill=None, *more, **own):
    """A style in the colour as given, or the one that looks the same already: the brick here is buff and tan, and keeps it. `sill` may be how dark the wall between two floors is beside the piers."""
    colour = tame(colour); k = {}; [k.update(m) for m in more]; k.update(own); sill = ''.join(f'{int(int(colour[i:i + 2], 16) * sill):02x}' for i in (0, 2, 4)) if isinstance(sill, float) else sill; key = (colour, glass, sill, *sorted(k.items()))
    if key not in HELD: HELD[key] = style('library ' + name, colour, glass, sill, **k)
    return HELD[key]


def upright(n): return abs(n[2]) < .3


def hip(b, x0, x1, y0, y1, low, high, ridge, look, cap=None):
    """A roof with four slopes over a rectangle; ridge = (x, y from, y to, half its width)."""
    x, a, c, w = ridge; b.loft([(low, block(x0, x1, y0, y1)), (high, [(x - w, a), (x + w, a), (x + w, c), (x - w, c)])], look, cap or look)


def fifth_500():
    """Buff brick, windows in pairs between piers. In the middle of the south front, over the door on Fifth Avenue and down the bare north wall dark grey terra cotta runs up in unbroken stripes; every step ends in a pleated crest."""
    buff, dark = '9c876a', '47474a'; pairs = wall('500 fifth', buff, '23282d', .93, bay=1.75, floor=3.6, x=(.12, .9), y=(.24, .8), every=2, thick=.22, gloss=.6, vary=.7, deep=.3); stripes = wall('500 fifth stripes', buff, '1f2327', dark, bay=2.15, floor=3.6, x=(.2, .8), y=(.26, .84), gloss=.6, vary=.6, deep=.4)
    crest, bare, grey = wall('500 fifth crest', 'ab987c', '6d604d', '6d604d', bay=.95, floor=9., x=(.55, 1.), y=(0, 1), gloss=.1, vary=0.), wall('500 fifth north', buff, '8d7a60', bay=3.1, floor=7.2, x=(.0, .46), y=(0, 1), gloss=.02, vary=.12), solid('500 fifth channel', dark); foot = wall('500 fifth foot', 'a59a85', '23282b', '76877b', bay=5.4, floor=4.4, x=(.13, .87), y=(.2, .88), gloss=.8, vary=.4, deep=.4)

    def look(z, n, c, low, high, area):
        if not upright(n): return None
        if z < 17.6: return foot
        if abs(n[1]) > .7: return (bare if -8.4 < c[0] < 13.4 else pairs) if c[1] > 14.4 else stripes if -7 < c[0] < 10.9 and c[1] > -5 else pairs
        return pairs
    b = modelled('500 Fifth Avenue', 1034199, look, cuts=[17.6]); [trimmed(b, k, crest, 2.4, 3) for k in (pairs, stripes, bare)]
    north = Front(b, (16.7, 15.2), (-24.8, 15)); [north.pane(16.7 - x - .6, 16.7 - x + .6, 19, top, grey, .12) for x, top in ((8.1, 204.5), (3.4, 211.), (-1.4, 211.))]   # their places by eye, from a photograph in the report
    for x, y0, y1, low, high in ((16.72, 4.2, 9.2, 84.5, 196.4), (21.6, 4.2, 9.2, 77.4, 82.), (24.4, 4.2, 9.2, 66.9, 75.), (28.55, 4.2, 9.2, 53.2, 64.4), (31.45, 4.2, 9.2, 17.6, 50.8)): b.wall((x + .1, y0), (x + .1, y1), low, high, stripes)
    steel, fan = wall('roof louvres', '6f7170', '2f3233', None, bay=1.2, floor=.7, x=(.04, .96), y=(.35, .85), gloss=.1, vary=0.), solid('roof fan', '1d1f20'); b.prism(block(-1.4, 5.2, -1.6, 14.2), 215, 219, steel, solid('roof steel', '85878a'))
    for y in (1, 6.3, 11.6): b.flat(circle(1.9, y, 2.1, 8), 219.08, fan)
    for x, y, high in ((-3.2, 3, 229), (-3.2, 12, 224)): b.beam((x, y, 215), (x, y, high), .22, fan)
    return b


def east_40th_10():
    """A steep roof of green copper with round windows, over a storey of tall arches."""
    buff = '9a8263'; main = wall('10 east 40th', buff, '22272c', .92, bay=1.95, floor=3.5, x=(.14, .88), y=(.25, .79), every=2, thick=.2, gloss=.6, vary=.7, deep=.3); foot = wall('10 east 40th foot', 'a09480', '22272b', .8, gloss=.6, vary=.5, deep=.3, bay=4.4, floor=5.5, x=(.18, .82), y=(.12, .86)); stone, bare = solid('10 east 40th stone', '9f907a'), solid('10 east 40th top', '94836a'); dark = solid('arch dark', '23272a')
    copper = wall('10 east 40th copper', '557f70', '64907f', '486c5f', bay=.75, floor=30., x=(.12, 1.), y=(0, 1), shine=.31, gloss=.1, vary=.12)
    b = modelled('10 East 40th Street', 1017601, lambda z, n, c, low, high, area: False if z > 179.6 else None if not upright(n) else foot if z < 16.5 else stone if 164.2 < z < 180 and c[0] < 6.2 else bare if 154.5 < z < 164.3 else main, cuts=[16.5, 154.6, 164.2, 179.5])
    x0, x1, y0, y1 = -7.5, 6.1, -15.2, 9.4; ledge(b, block(x0, x1, y0, y1), 178.6, 1., .8, stone); hip(b, x0 - .5, x1 + .5, y0 - .5, y1 + .5, 179.4, 188.8, (-.4, -8.6, 2.6, .45), copper)
    drum = [Front(b, *e) for e in (((x0, y0), (x1, y0)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)), ((x1, y0), (x1, y1)))]
    for f, n in zip(drum, (3, 3, 5, 5)): f.arches(n, .56, 169, 177.6, dark, steps=5)
    for f, n in zip(drum, (1, 1, 3, 3)):
        for u in f.spread(n, 1.5, f.width - 1.5): f.box(u - 1.15, u + 1.15, 180, 183, stone, -.5, -3.2, copper, False); f.panel([(u + .72 * np.cos(t), 181.5 + .72 * np.sin(t)) for t in np.arange(8) * np.pi / 4], dark, -.42)
    shaft = [Front(b, *e) for e in (((-10.3, -19.25), (9.1, -19.25)), ((7.6, 13.55), (-9.5, 13.55)), ((-11.15, 12.8), (-11, -18.4)), ((9.85, -11.3), (9.85, 5.6)))]
    for f, n in zip(shaft, (6, 5, 10, 5)): f.arches(n, .55, 156, 162.8, dark, steps=4); f.box(0, f.width, 154.2, 154.9, stone, .35); f.box(0, f.width, 163.6, 164.6, stone, .45)
    return b


def fifth_455():
    """The library's branch: the stone shop of 1914 with a new green metal roof like a crooked hat, cut open behind for the machines, over a storey of glass; round it a terrace with beds of plants."""
    stone = wall('455 fifth', 'a39c8d', '23292d', '555a58', bay=4.3, floor=5., x=(.12, .88), y=(.2, .86), gloss=.75, vary=.5, deep=.4); hat = wall('455 fifth hat', '587062', '7f9a8c', '587062', bay=1.1, floor=2.6, x=(.07, 1.), y=(.07, 1.), shine=.31, gloss=.25, vary=.1); pane = wall('455 fifth glass', '3c4442', '2c3a3c', None, bay=1.6, floor=5., x=(.04, .96), y=(.03, .92), shine=.3, gloss=1.); floor_, plants, metal = solid('terrace', '8d877b'), solid('planting', '45583a'), solid('roof steel', '85878a')
    b = modelled('455 Fifth Avenue (Library branch)', 1017602, lambda z, n, c, low, high, area: False if z > 30.55 and not (c[0] > 8.1 and high < 33.8) else (floor_ if 29.5 < z < 30.2 else None) if not upright(n) else stone, cuts=[30.02])
    low, up = 35., 1.335; at = lambda x, y, d: (x, y, low + up * d); w, e, s, n = -24.5, 14.9, -4.4, 24.3; well = (-19, 8.5); apex = at(.5, 9.9, 14.4); under = [(w, s), (1.2, s), (6.4, 4.1), (e, 5.1), (e, n), (w, n)]
    b.prism(grown(under, -1.4), 30, low, pane, False); b.flat(under, low, solid('roof fan', '1d1f20'))
    b.face([at(e, n, 0), at(w, n, 0), at(well[0], n - 5.5, 5.5), at(*well, 15.8), apex], hat); b.face([at(e, 5.1, 0), at(e, n, 0), apex, at(1.2, s, 13.7), at(6.4, 4.1, 8.5)], hat); b.face([at(w, n, 0), at(w, s, 0), at(well[0], s, 5.5), at(well[0], n - 5.5, 5.5)], hat); b.face([at(well[0], n - 5.5, 5.5), at(*well, 5.5), at(*well, 15.8)], hat)
    b.box(-9, 2, 8, 5, low, 39.5, metal, metal); [b.flat(circle(x, 2, 1.7, 8), 39.58, solid('roof fan', '1d1f20')) for x in (-11, -7)]
    for x0, x1, y0, y1 in ((-26.6, -25.6, -3, 24), (-20, -6, 28.6, 29.8), (-4, 9, 25.6, 29.6), (12, 25, 28.6, 29.8), (20, 25.8, 15, 24)): b.prism(block(x0, x1, y0, y1), 30, 31, plants, plants)
    return b


def west_40th_8():
    """A hipped roof of red tiles on a tall narrow house beside 452 Fifth Avenue; its slopes are from the laser scan."""
    brick = wall('8 west 40th', '8f7a62', '20252a', .9, bay=1.9, floor=3.75, x=(.17, .83), y=(.24, .78), every=3, thick=.2, gloss=.6, vary=.7, deep=.3); stone = wall('8 west 40th stone', 'a2978a', '20252a', .8, bay=3.1, floor=4.4, x=(.18, .82), y=(.14, .84), gloss=.6, vary=.5, deep=.3); tile = wall('8 west 40th tiles', '5f4236', '6b4a3c', '4d362d', bay=.8, floor=1.1, x=(.14, 1.), y=(.16, 1.), gloss=.05, vary=.3)
    b = sided(modelled('8 West 40th Street', 1016048, lambda z, n, c, low, high, area: False if z > 77.1 else None if not upright(n) else stone if z < 13.5 or z > 68 else brick, cuts=[13.5, 68, 77])); ledge(b, block(-9.7, 9.7, -13.4, 13.3), 76.2, 1.1, .7, solid('8 west 40th cornice', '9a8d7a')); hip(b, -9.9, 9.9, -13.6, 13.5, 77.3, 88.8, (0, -4.5, 4, .5), tile); return b


def grill():
    """The restaurant behind the library, 1995: glass doors behind a trellis of wood and woven aluminium with vines, 18 feet high (so its architects). On its roof, and beside it on the terrace, the white canopies that the city's photos of 2016 and 2018 show, in their places; they are gone in winter. How they are held up, the pattern of the trellis and the colours are by eye."""
    b = Building('Bryant Park Grill', -2781.7, 2575, GRID); at = lambda px, py: (px * .12 - 48.5, 57.7 - py * .12)   # px, py: places in a cutting of the photo, 12 cm to a pixel
    door = wall('grill doors', '5d5344', '2b2f2c', '4a4338', bay=1.35, floor=3.9, x=(.1, .9), y=(.06, .9), every=3, thick=.16, gloss=.6, vary=.4, deep=.3); vines = wall('grill vines', '69675a', '3d5230', '69675a', bay=.34, floor=.34, x=(.12, 1.), y=(.12, 1.), gloss=.03, vary=.9); deck = solid('grill deck', '7d7466'); cloth = solid('grill cloth', 'c9c6bd'); steel = solid('grill steel', '6d6f6d'); trellis = wall('grill arbour', '35524a', '24382f', None, bay=.6, floor=30., x=(.3, 1.), y=(0, 1), shine=.31, gloss=.05, vary=.2)
    b.prism(rect(0, 0, 15.6, 32.4), 0, 3.9, door, False); b.prism(rect(0, 0, 16.4, 33.2), 3.9, 6.3, vines, False); b.flat(rect(0, 0, 16.4, 33.2), 5.6, deck)
    b.box(3.9, -.3, 6.4, 10.2, 5.6, 8.5, steel); b.face([(1.3, 10.3, 7.8), (6.7, 10.3, 7.8), (6.7, 16.5, 8.5), (1.3, 16.5, 8.5)], trellis)   # not level, or the coolers of on_roofs.py would stand on it
    def canopy(px, py, low, w=3.4):
        x, y = at(px, py); q = rect(x, y, w, w); [b.face([(*q[i], low), (*q[(i + 1) % 4], low), (x, y, low + .9)], cloth) for i in range(4)]; b.prism(circle(x, y, .06, 3), 0 if low < 5 else 5.6, low + .1, steel, False)
    for px, py in ((368, 381), (375, 411), (403, 411), (354, 441), (382, 441), (354, 470), (382, 470), (354, 497), (382, 497), (354, 525), (382, 525), (411, 525), (354, 553), (382, 553), (411, 553), (357, 582), (387, 582), (415, 582)): canopy(px, py, 7.9)
    for px, py in ((344, 10), (342, 38), (342, 66), (345, 94)): canopy(px, py, 2.9)
    return b


BRICK = dict(bay=1.8, floor=3.6, x=(.18, .82), y=(.26, .8), gloss=.6, vary=.7, deep=.3)
# wall, then what wears it: city's number, name, height of the stone below. Which is brick and which stone, and all colours, are by eye; no two neighbours are alike
HOUSES = [
    (('salmon', 'a18c6d', '23282c', .93), dict(BRICK, bay=1.65, every=3, thick=.24, x=(.12, .88)), (1034198, 'Salmon Tower (11 West 42nd Street)', 21)),
    (('aeolian', 'a89c86', '23282c', .8), dict(BRICK, bay=2.3, x=(.16, .84), y=(.16, .86)), (1034197, '33 West 42nd Street (Aeolian Hall)', 16), (1035342, '501 Fifth Avenue', 14)),
    (('buff piers', '98876c', '20252a', .82), dict(BRICK, bay=1.7, every=2, thick=.26, x=(.1, .9)), (1035328, '475 Fifth Avenue', 14), (1035316, '286 Madison Avenue', 13)),
    (('stone', 'ada28f', '22272b', .92), dict(BRICK, bay=2.05, floor=3.8, y=(.24, .82)), (1035330, '485 Fifth Avenue', 12), (1016053, '24 West 40th Street', 14), (1035353, '511 Fifth Avenue', 14)),
    (('tan', '8a7153', '1e2327', .92), dict(BRICK, bay=1.9, floor=3.5), (1035312, '5 East 40th Street', 10), (1035326, '12 East 41st Street', 10)),
    (('straw', 'a3906f', '20252a', .9), dict(BRICK, bay=2.1, floor=3.55, x=(.22, .78)), (1081143, '9 East 40th Street', 10), (1035322, '292 Madison Avenue', 13)),
    (('grey tan', '91826d', '20252a', .75), dict(BRICK, bay=2.0, every=3, thick=.2), (1035324, '18 East 41st Street', 10), (1034212, '522 Fifth Avenue', 14)),
]


def houses():
    foot = wall('foot', 'a3988a', '22272b', .8, bay=3.6, floor=4.6, x=(.16, .84), y=(.14, .86), gloss=.6, vary=.5, deep=.35); out = []
    for (name, *look), more, *rows in HOUSES: s = wall(name, *look, **more); OLD.add(NAMES[s]); out += [sided(tower(title, bin_, s, (high, foot))) for bin_, title, high in rows]
    return out


def glass():
    """445 Fifth Avenue is dark glass in bronze-coloured metal; 489 Fifth Avenue has worn a new skin of large panes since 2024 (its architects, KPF)."""
    return [tower('445 Fifth Avenue', 1017603, wall('445 fifth', '3d3027', '1d1b1a', '33281f', DARK, bay=1.45, floor=3.2, x=(.1, .9), y=(.3, .97), shine=.3, gloss=.95, vary=.35)), tower('489 Fifth Avenue', 1076266, wall('489 fifth', '3b3e40', '2a363c', '30373a', GLASS, bay=3.05, floor=3.85, x=(.03, .97), y=(.13, .98)))]


def buildings():
    first = [fifth_500(), east_40th_10(), fifth_455(), west_40th_8()]; all_ = first + [ledged(b) for b in houses() + glass()] + [grill()]
    for b in all_: b.thrifty = b not in first[:2]
    return all_
