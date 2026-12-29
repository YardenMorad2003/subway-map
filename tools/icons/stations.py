"""Large buildings that nothing on the map stood for, found by laying OpenStreetMap's buildings (by way of Overture Maps) over it: stations above their tracks, train and bus workshops, halls below a bridge. The program that
gathers the city's houses leaves out what stands on a railroad, and these went with it: their roofs lay flat on the ground, in the photograph.

stations.json has the outlines: middle, turn, corners. What stands where on a roof is read off the aerial photos of the city (2024) and New Jersey (2020). Heights are the city's or OpenStreetMap's for the whole, by eye for the
parts; tracks at Newark, Jamaica and Coney Island run 8 m up on this map, and roofs clear them. Walls follow photographs, but for those marked GUESS.
"""
import json
import os

import numpy as np

from boroughs import W, bands, bare, brick, grid, panes
from kit import Building, circle, rect

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stations.json')))
quad = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def start(name, title=None): x, y, turn, lot, *_ = LIST[name]; b = Building(title or name, x, y, turn); return b, lot


def slab(b, outline, low, high, edge, top=None): b.prism(outline, low, high, edge, top, floor=edge)


def newark():
    """Newark Penn Station of 1935: six tracks and their platforms on a bank between two long limestone walls, roofed from end to end; the waiting room in front, and the PATH trains' platform a floor higher, over the middle."""
    b, _ = start('Newark Penn Station'); stone, hall = W('b8aa90', '474f52', bay=12.5, floor=15.4, x=(.34, .66), y=(.6, .82), deep=.5), W('bfb299', '45525a', '8f8672', bay=7.6, floor=19, x=(.28, .72), y=(.22, .74), deep=.7)
    tan, glass, grey, dark = bare('a8987a'), W('8d9290', '6b7a7e', bay=2.2, floor=3, x=(.1, .9), y=(0, 1)), bare('85898a'), bare('3d4041'); xs = np.array([-188, -150, -108, -66, -19, 27, 73, 105, 138, 171]); up, down = np.interp(xs, [-192, -182, -86, -19, 73, 174], [15, 17, 30, 34, 36, 29]), np.interp(xs, [-185, -130, -54, 168], [-42, -39, -38, -42])
    at = lambda i, f, z: (xs[i], up[i] + (down[i] - up[i]) * f, z)
    for i in range(len(xs) - 1):
        for f0, f1, look, z0, z1 in ((0, .09, tan, 14.4, 14.4), (.09, .13, glass, 14.4, 15.6), (.13, .17, glass, 15.6, 14.4), (.17, .3, tan, 14.4, 14.4), (.3, .33, grey, 14.6, 14.6), (.33, .47, tan, 14.4, 14.4), (.53, .66, tan, 14.4, 14.4), (.66, .7, grey, 14.6, 14.6), (.7, .83, tan, 14.4, 14.4), (.83, .87, glass, 14.4, 15.6), (.87, .91, glass, 15.6, 14.4), (.91, 1, tan, 14.4, 14.4)):
            b.face([at(i, f1, z1), at(i + 1, f1, z1), at(i + 1, f0, z0), at(i, f0, z0)], look)
        for f0, f1 in ((0, .47), (.53, 1)): b.face([at(i, f0, 13.7), at(i + 1, f0, 13.7), at(i + 1, f1, 13.7), at(i, f1, 13.7)], dark)
        for f, z0 in ((0, 0), (.47, 13.7), (.53, 13.7), (1, 0)): p, q = at(i, f, 0)[:2], at(i + 1, f, 0)[:2]; q, p = (p, q) if f in (0, .53) else (q, p); b.wall(q, p, z0, 15.4 if f in (0, 1) else 14.4, stone if f in (0, 1) else dark)
    for i, s in ((0, 1), (len(xs) - 1, -1)):
        for f0, f1 in ((0, .47), (.53, 1)): p, q = at(i, f0, 0)[:2], at(i, f1, 0)[:2]; b.wall(*((p, q) if s > 0 else (q, p)), 13.2, 14.6, stone)
    b.prism([(-19, 33.6), (73, 35.6), (73, 58.5), (-19, 59.4)], 0, 19, hall, bare('77756d')); b.prism(rect(27, 47, 70, 14), 19, 21.5, hall, bare('77756d')); path = bands('8b8d8b', '3b4448', floor=5, bay=3, y=(.35, .85))
    b.prism(quad(3, -6.5, 152, 6.5), 14.4, 19.4, path, bare('4d5153')); b.prism(quad(49, 6.5, 75, 35), 14.4, 20.4, path, bare('4d5153')); return b


def secaucus():
    """Secaucus Junction of 2003, where two railroads cross: a hall in the form of a cross with a glass star on its roof, and a long wing over the platforms of the line to New York. Heights inside the outline are guesses."""
    b, lot = start('Secaucus Junction'); wall = W('bdb39c', '5f7772', bay=8, floor=6.5, x=(.12, .88), y=(.25, .85), deep=.4); low, high = W('b3aa95', '454f4f', bay=9, floor=14, x=(.08, .92), y=(.38, .82), deep=.8), 18.5; roof, dark, star, frame = bare('b9b19d'), bare('34383a'), panes('a9b7b3', '7d9a97', floor=2.4, bay=2.4), bare('d5d4cc')
    b.prism([(-45, -20), (165, -21), (167, 24), (-45, 28)], 0, 14, low, roof); b.prism([(-57, 57), (-98, 57), (-98, 39), (-107, 39), (-110, 35), (-110, 29), (-120, 29), (-121, -18), (-112, -18), (-108, -22), (-51, -22), (-41, -18), (-41, 30), (-49, 38), (-57, 38)], 0, high, wall, roof); b.prism(quad(-96, -62, -50, -22), 0, 15.5, wall, roof); b.prism([(-50, -60), (-34, -58), (-34, -36), (-23, -29), (-33, -23), (-34, -21), (-50, -22)], 0, 5, wall, frame)
    for x0, x1 in ((-38, -3), (25, 79), (109, 118)): b.flat(quad(x0, 13.5, x1, 25), 14.06, dark)
    for x, y in ((11.5, 8.5), (94, 7.5)): b.loft([(14, rect(x, y, 8, 8)), (18, rect(x, y, .2, .2))], star, None)
    x, y = -66, 7.5
    for dx, dy, l in ((0, 1, 26), (1, 0, 25), (0, -1, 29), (-1, 0, 31)):
        n = np.array([-dy, dx]); d = np.array([dx, dy]); m = np.array([x, y]); w = 8.5; p = lambda a, s, z: (*(m + d * a + n * s), z)
        b.face([p(5, -w, high), p(l, -w, high), p(l - 3, 0, high + 6), p(5, 0, high + 6)], star); b.face([p(l, w, high), p(5, w, high), p(5, 0, high + 6), p(l - 3, 0, high + 6)], star); b.face([p(l, -w, high), p(l, w, high), p(l - 3, 0, high + 6)], star)
    b.loft([(high, rect(x, y, 19, 19, 45)), (high + 6, rect(x, y, 15, 15, 45)), (high + 15, rect(x, y, .3, .3, 45))], star, None)
    for x0, x1 in ((-87, -78), (-70, -61)): slab(b, quad(x0, -142, x1, -62), 5.6, 6.2, frame, roof); [b.box((x0 + x1) / 2, v, .6, .6, 0, 5.6, dark, False) for v in (-136, -118, -100, -82)]
    way = np.array([(-24, -54), (10, -85), (140, -87)]); side = np.array([(-22.5, -51.6), (11, -82), (140, -84)])
    for i in (0, 1): slab(b, [way[i], way[i + 1], side[i + 1], side[i]], 4.2, 4.6, frame, frame)
    return b


def jamaica():
    """The roof of 2003 over Jamaica's platforms, where the trains to Kennedy Airport arrive: one sheet of steel, bent over the tracks, with four strips of glass, on walls of glass."""
    b, _ = start('Jamaica Station'); steel, strip, side = bare('b4b6b5', .3), W('c5cacb', '6f8791', bay=1.6, floor=2, x=(.1, .9), y=(0, 1), shine=.3), panes('aab3b5', '57707b', floor=3.4, bay=2.4)
    ys = np.array([-34, -30, -20, -10, 0, 10, 20, 30, 34]); half = np.interp(ys, [-34, -30, -29.9, -20, -10, 0, 10, 20, 30, 30.1, 34], [28.5, 28.5, 33, 37, 39.8, 40.5, 39.5, 37, 33, 30, 30]); z = 23.6 - 6.6 * (ys / 34.) ** 2; cuts = [-20.5, -16.5, -10.5, -3, 3, 10.5, 16.5, 20.5]
    for i in range(8):
        for k in range(9):
            a = [(-half[j] if k == 0 else cuts[k - 1]) for j in (i, i + 1)]; c = [(half[j] if k == 8 else cuts[k]) for j in (i, i + 1)]; up = .7 if k % 2 else 0
            b.face([(a[0], ys[i], z[i] + up), (c[0], ys[i], z[i] + up), (c[1], ys[i + 1], z[i + 1] + up), (a[1], ys[i + 1], z[i + 1] + up)], strip if k % 2 else steel)
            if up:
                for s, e in ((a, 1), (c, -1)): f = [(s[0], ys[i], z[i]), (s[1], ys[i + 1], z[i + 1]), (s[1], ys[i + 1], z[i + 1] + up), (s[0], ys[i], z[i] + up)]; b.face(f[::-1] if e > 0 else f, steel)
        for s in (-1, 1): f = [(s * half[i], ys[i], 0), (s * half[i + 1], ys[i + 1], 0), (s * half[i + 1], ys[i + 1], z[i + 1]), (s * half[i], ys[i], z[i])]; b.face(f if s > 0 else f[::-1], side)
        b.face([(-half[i], ys[i], z[i] - .5), (-half[i + 1], ys[i + 1], z[i + 1] - .5), (half[i + 1], ys[i + 1], z[i + 1] - .5), (half[i], ys[i], z[i] - .5)], steel)
    b.wall((-28.5, -34), (28.5, -34), 13.6, z[0], side); b.wall((30, 34), (-30, 34), 13.6, z[-1], side); return b


def stillwell():
    """Coney Island's terminal of 2005: three arched sheds side by side over eight tracks, covered with solar cells; the crews' building at the north end."""
    b, _ = start('Coney Island–Stillwell Avenue'); cells, steel, street, green, flat = W('a9adae', '333d4a', bay=7.7, floor=3, x=(.1, .98), y=(0, 1), gloss=.8), bare('8fa0ab'), W('c9c5b9', '4d5a60', bay=7.7, floor=7.4, x=(.14, .86), y=(.1, .7), deep=.4), bare('8ea48e'), bare('3c4042')
    b.prism(quad(-41, -33, 68, 31), 0, 7.2, street, False)
    for y0, y1, top in ((-33, -9.2, 19.9), (-8.6, 5.8, 19.2), (6.4, 31, 19.9)):
        t = np.linspace(-1, 1, 7); ys, z = (y0 + y1) / 2 + (y1 - y0) / 2 * t, 15 + (top - 15) * (1 - t ** 2)
        for i in range(6): b.face([(-41, ys[i], z[i]), (68, ys[i], z[i]), (68, ys[i + 1], z[i + 1]), (-41, ys[i + 1], z[i + 1])], cells); b.face([(-41, ys[i + 1], z[i + 1] - .3), (68, ys[i + 1], z[i + 1] - .3), (68, ys[i], z[i] - .3), (-41, ys[i], z[i] - .3)], steel)
    for y in (-33, -8.9, 6.1, 31): b.box(13.5, y, 109, .7, 14.2, 15.1, steel); [b.box(x, y, .6, .6, 7.2, 14.2, steel, False) for x in np.arange(-40.5, 69, 15.5)]
    b.prism(quad(-80, -13, -50, 24), 0, 14.5, W('b9a988', '46525a', bay=4.5, floor=3.7, x=(.2, .8), y=(.25, .8), deep=.3), flat)
    for q in (quad(-80, -13, -50, -10.5), quad(-80, 21.5, -50, 24), quad(-53, -10.5, -50, 21.5), quad(-80, -10.5, -78, 21.5)): slab(b, q, 14.5, 15.3, green, green)
    b.prism(quad(-50, -22, -41, 23), 0, 13, street, green); return b


def works():
    """Workshops: buses and subway cars at East New York, PATH's at Harrison, those of the freight yard at Croxton."""
    out = []; red, metal, pale, dark, white, sun = W('96604c', '4a5457', bay=7, floor=7, x=(.12, .88), y=(.3, .82), deep=.35), W('b9b7ac', '5a676c', bay=9, floor=7, x=(.1, .9), y=(.55, .85), deep=.1), bare('d3d1c8'), bare('43474a'), bare('dfddd4'), bare('2c3747', .35)
    b, lot = start('East New York workshops'); b.prism(lot, 0, 14.7, red, None); b.prism(quad(-88, -79, 79, -49.5), 0, 12, metal, None); b.box(-20, 30, 90, 1.2, 14.7, 16.2, dark); b.box(40, 0, 1.2, 60, 14.7, 16.2, dark); b.box(-10, -8, 90, 1.2, 14.7, 16.2, dark); out.append(b)
    b, lot = start('PATH workshops, Harrison'); b.prism([(-91, 9), (-91, 22), (-99, 22), (-99, 46), (-17, 46), (-17, 38), (11, 38), (11, 48), (88, 48), (88, 38), (86, 38), (86, 21), (79, 21), (79, 9)], 0, 11, metal, white); b.prism(quad(-91, -8, -62, 9), 0, 7, metal, white); b.prism(quad(-62, -51, 79, 9), 0, 14.5, metal, white)
    for q in (quad(-59, -31, -42, 6), quad(-42, -20, -28, 6), quad(-33, -39, -12, -10), quad(-6, -15, 15, 5), quad(51, -28, 77, 6), quad(43, -45, 77, -30)): slab(b, q, 14.5, 14.9, sun, sun)
    for x in range(-65, 60, 21): b.box(x, 27, 8, 3, 11, 12.2, pale, white)
    out.append(b)
    for n, h in (('Warehouse at Croxton Yard', 7.5), ('Workshop 1, Croxton Yard', 6), ('Workshop 2, Croxton Yard', 5), ('Workshop 3, Croxton Yard', 6.5)): b, lot = start(n); b.prism(lot, 0, h, metal, None); out.append(b)
    b, lot = start('Garage on Hudson Street, Jersey City'); b.prism(lot, 0, 9.6, bands('b9b2a4', '2b2d2e', floor=3.2, bay=8, y=(.38, .9), gloss=.1), None); out.append(b); return out


def halls():
    """The tennis halls below the Queensboro Bridge, cloth held up by air, and the power house beside them, whose two chimneys heated Roosevelt Island's hospitals; the glass roof of the Yankees' railroad station."""
    b, _ = start('Roosevelt Island tennis halls'); cloth, club = bare('e6e6e2', .1), W('c9c5bb', '4d585c', bay=5, floor=5.5, x=(.15, .85), y=(.2, .7), deep=.3)
    def bubble(x0, x1, y0, y1, high):
        t = np.linspace(0, np.pi, 9); m, r = (y0 + y1) / 2, (y1 - y0) / 2; ring = lambda x, k: [(x, m - r * k * np.cos(a), high * k * np.sin(a) ** .8) for a in t]; e = 7.; rings = [ring(x0, .45), ring(x0 + e * .35, .8), ring(x0 + e, 1), ring(x1 - e, 1), ring(x1 - e * .35, .8), ring(x1, .45)]
        for p, q in zip(rings, rings[1:]):
            for i in range(8): b.face([p[i], q[i], q[i + 1]], cloth); b.face([p[i], q[i + 1], p[i + 1]], cloth)
        b.face(rings[0][::1], cloth); b.face(rings[-1][::-1], cloth)
    bubble(-39, 69.5, -32, -4.5, 11.7); bubble(-58, 8, 23, 39, 8.5); b.prism([(-62, -12), (-48, -31), (-40, -31), (-40, -5), (-60, -5)], 0, 6.5, club, None); out = [b]
    b, lot = start('Roosevelt Island Steam Plant'); red = W('8c5744', '3f484c', bay=6.5, floor=11, x=(.25, .75), y=(.2, .85), deep=.4); b.prism(lot, 0, 21.9, red, None); b.box(17, -1.5, 18, 7, 21.9, 25.5, red)
    for x in (-35, 29): b.loft([(0, circle(x, -10.5, 2.6, 12)), (45, circle(x, -10.5, 1.9, 12))], bare('a08a78'), bare('2b2b2b'))   # GUESS: how tall they are
    out.append(b); b, _ = start('Yankees–East 153rd Street'); slab(b, [(-36, -9), (29, -9), (29, 9), (-39, 9)], 16.2, 17, bare('c9cdcd'), bare('dcdedb')); [b.box(x, y, .7, .7, 0, 16.2, bare('8d9292'), False) for x in (-33, -12, 9, 27) for y in (-7, 7)]; b.prism(quad(29, -5, 43, 6), 0, 13, club, None); return [*out, b]


def left_out():
    """Houses that were missing for no such reason. Outlines and heights are known, but for the three of the Maritime College and the school, whose heights are guesses; so are all these walls."""
    red, tan, pale = brick('96604c', floor=3.4, bay=3.4), grid('b39d7e', '46525a', floor=3.1, bay=3, x=(.2, .8), y=(.2, .82), deep=.3), grid('b9b5aa', '46525a', floor=3.6, bay=3.6, x=(.14, .86), y=(.22, .8), deep=.3); out = []
    b, _ = start('KG school', 'School in Kew Gardens'); b.prism([(-25, -19), (-8, -19), (-7, 17), (-7, 33), (-25, 34)], 0, 16, tan, None); b.prism([(-8, -19), (43, -18), (42, -1), (18, -2), (-7.5, 0)], 0, 10, tan, None); b.prism([(-7, 0), (10, 0), (10, 15), (-7, 15)], 0, 8, tan, None); b.box(-14, 9, 5, 18, 16, 19.5, tan); out.append(b)
    b, _ = start('Boerum 78', 'Apartment house in Boerum Hill'); b.prism(quad(-22, -5, 22, 14), 0, 40.5, tan, None); b.prism(quad(-22, -14, 22, -5), 0, 37, tan, None); b.box(-15, 5, 10, 9, 40.5, 43.7, tan); out.append(b)
    b, lot = start('Wedge 54', 'Corner house on Flatbush Avenue Extension'); b.prism(lot, 0, 5, pale, None); [b.prism(p, 4, h, pale, None) for h, p in LIST['Wedge 54'][4] if h > 6]; out.append(b)
    for n, t, h, w in (('Samuels Hall', None, 11, red), ('Yocum Sailing Center', None, 8, pale), ('Fitch Building', None, 9, red), ('SI a', 'Row of shops in Stapleton 1', 9, red), ('SI b', 'Row of shops in Stapleton 2', 6.1, red), ('SI c', 'Pool house in New Brighton', 5.3, pale), ('NJ 5m', 'Workshop in Ridgefield Park', 5.5, pale)): b, lot = start(n, t); b.prism(lot, 0, h, w, None); out.append(b)
    return out


def buildings(): return [newark(), secaucus(), jamaica(), stillwell()] + works() + halls() + left_out()
=======
"""Two stations of New Jersey that the map left out because trains run through them: Newark's Pennsylvania Station of 1935 and Secaucus Junction.

Outlines are OpenStreetMap's; what is the hall and what the roof over the tracks is read off New Jersey's aerial photo of 2020. Heights are by eye: the tracks lie 8 and 10 metres up on this map, and trains have to fit below the roofs. Walls after photographs.
"""
import numpy as np

from boroughs import W, bare
from kit import Building, circle


def shell(b, ring, open_, low, high, look, wall, trim, roof=None):
    """Walls round an outline up to the roof; the edges in open_ (their number) end below the tracks, so that trains can drive in. The roof is as thick as its edge."""
    for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, 0))): b.wall(p, q, 0, low if i in open_ else high - 1.1, wall if i in open_ else look)
    b.prism(ring, high - 1.1, high, trim, roof, trim)


def newark():
    c = np.array([-18105., 455.]); at = lambda *p: np.array(p) - c; stone = W('cdc5b2', '39424a', 'b9b09c', bay=8.4, floor=12.6, x=(.24, .76), y=(.16, .78), gloss=.6, deep=.5); hall = W('d2cab8', '3c464e', 'bdb4a0', bay=7.2, floor=18, x=(.27, .73), y=(.2, .74), gloss=.6, deep=.6); trim, bare_ = bare('d6cfbf'), bare('b8b09f'); b = Building('Newark Penn Station', *c, 0)
    shed = at((-17955.7, 555.4), (-18001.2, 610.7), (-18078.8, 545.7), (-18144.2, 481.1), (-18189.7, 432.3), (-18255.8, 348.3), (-18212, 311.3), (-18175.2, 353.3), (-18131.4, 393.1), (-18084.9, 437.6), (-18020.9, 495.8)); shell(b, shed, (0, 5), 7.4, 14.6, stone, bare_, trim)
    front = at((-18093.7, 562.2), (-18161.2, 499.5), (-18144.2, 481.1), (-18078.8, 545.7)); b.prism(front, 0, 18, hall, False); b.prism(front, 18, 20.4, trim, bare('8f8b82'))   # the photo shows a neighbour's shadow there
    d = np.array(front[1]) - front[0]; d /= np.hypot(*d); m = np.mean(front, 0); n = np.array([d[1], -d[0]]); b.prism([m + d * s * 14 + n * t * 6 for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 20.4, 23.5, trim, bare('8f8b82')); return b


def secaucus():
    c = np.array([-10560., 3515.]); at = lambda *p: np.array(p) - c; sand, trim, glass = W('cbbd9f', '46525a', 'b8a98a', bay=4.8, floor=6.2, x=(.08, .92), y=(.3, .8), gloss=.8), bare('d8ceb6'), W('d5dad8', '7f9499', 'b9c2c2', bay=2.4, floor=3, x=(.06, .94), y=(.06, .94), gloss=1, shine=.4); b = Building('Secaucus Junction', *c, 0)
    b.prism(at((-10668.6, 3512.6), (-10659, 3496.9), (-10667.3, 3487.8), (-10672.6, 3477.4), (-10648.5, 3436.6), (-10625.6, 3446.4), (-10604.5, 3413), (-10558.7, 3442.1), (-10586.8, 3467.8), (-10583.8, 3476), (-10608.2, 3516), (-10622.1, 3518), (-10632.4, 3534.7)), 0, 19, sand, None)
    shell(b, at((-10583.8, 3476), (-10402.5, 3584), (-10425.5, 3622.9), (-10608.2, 3516)), (1, 3), 9, 17.2, sand, trim, trim)
    x, y = -10616 - c[0], 3489 - c[1]; r = lambda q: circle(x, y, q, 8, 8); b.loft([(19, r(21)), (24, r(20))], glass); b.loft([(24, r(20.6)), (24.8, r(20.6))], trim); b.loft([(24.8, r(20)), (30.5, r(7))], glass); b.loft([(30.5, r(7)), (33, r(5))], glass, trim); return b


def buildings(): return [newark(), secaucus()]
>>>>>>> /tmp/tmpimzzhdi3/c
