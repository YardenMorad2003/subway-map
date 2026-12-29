"""Roofs above 110th Street that were flat on the map and are not in the city's laser scan of 2017: halls, sheds, schools, a monastery, a tennis dome, sewage tanks.

Found by measuring how much of each undrawn building's roof slopes in the scan. All heights here are the scan's, in metres above the sea, and `ground` is taken off them; outlines are the city's (uptown-lots.json).
Which kind of brick or stone a building has, and its windows, are by eye or a guess.
"""
import numpy as np

from kit import circle, rect
from uptown_campus import dull, gable, hip, look, lot, solid
from uptown_landmarks import of
from uptown_quads import sloped
from uptown_spires import SLATE, pitch, spire


def house(name, bin_, ground, kind, flats=(), gables=(), hips=(), blind=False, roof=SLATE, high=False):
    """Blocks (x0, y0, x1, y1, top), gabled wings (rectangle, eaves, ridge, along) and hipped ones (rectangle, eaves, top, how far in its flat part starts or 0). `blind`: no windows."""
    b = lot(name, bin_); w, t, s = of(kind, high); w = s if blind else w; g = ground
    for x0, y0, x1, y1, z in flats: b.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0, z - g, w)
    for r, z, top, along in gables: pitch(b, r, z - g, top - g, w, along, roof)
    for r, z, top, flat in hips:
        x0, y0, x1, y1 = r; b.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0, z - g, w, False); hip(b, r, z - g, top - g, solid(roof) if abs(top - z) > .72 * (flat or min(x1 - x0, y1 - y0) / 2) else None, flat)
    return b


def vault(b, r, profile, ground, wall, roof, along='x'):
    """A round roof on the rectangle r: (distance from its middle line, height) from the eaves to the top."""
    x0, y0, x1, y1 = r; m = (y0 + y1) / 2 if along == 'x' else (x0 + x1) / 2; a, c = (x0, x1) if along == 'x' else (y0, y1); p = [(d, z - ground) for d, z in profile]; line = [(m - d, z) for d, z in p] + [(m + d, z) for d, z in p[::-1] if d]
    at = (lambda u, v, z: (u, v, z)) if along == 'x' else (lambda u, v, z: (v, u, z)); turn = 1 if along == 'x' else -1
    b.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0, p[0][1], wall, False)
    for (v, z), (w, h) in zip(line, line[1:]): b.face([at(a, v, z), at(c, v, z), at(c, w, h), at(a, w, h)][::turn], solid(roof) if abs(h - z) > .72 * abs(w - v) else None)
    for u, k in ((c, 1), (a, -1)): b.face([at(u, v, z) for v, z in line][::k * turn], wall)


def sheds():
    """Halls without much of a wall: what one sees from the air is the roof."""
    out = []; white = solid('deddd8'); steel = solid('a9a69e'); glass = look('shed glass', wall='6d706e', glass='2e363a', kind='bands', bay=1.6, floor=2.2, x=(.03, .97), y=(.06, .94), gloss=.5)
    b = lot('Stadium Tennis Center, Mill Pond Park', 2097177); q = lambda w, d: [(-w, -d), (w, -d), (w, d), (-w, d)]
    b.loft([(0, q(30.8, 54.6)), (3.6, q(30.6, 54.4)), (9.1, q(25, 50.6)), (13.6, q(19.8, 45)), (15.5, q(15, 39.4))], white); b.loft([(15.5, q(15, 39.4)), (17.6, q(8, 32)), (18.4, q(2, 25))], None, None); out.append(b)
    b = lot('240th Street Yard, train shed', 2084012); s = of('gray')[2]; step = 7.66; b.prism([(-81, -13.4), (64.6, -13.4), (64.6, 13.4), (-81, 13.4)], 0, 10.4, s, False)
    for k in range(19):
        x = -81 + step * k; e = x + step; b.face([(x, -13.4, 13.2), (e, -13.4, 10.9), (e, 13.4, 10.9), (x, 13.4, 13.2)], None); b.face([(x, 13.4, 10.4), (x, -13.4, 10.4), (x, -13.4, 13.2), (x, 13.4, 13.2)], glass)
        b.face([(x, -13.4, 10.4), (e, -13.4, 10.4), (e, -13.4, 10.9), (x, -13.4, 13.2)], s); b.face([(e, 13.4, 10.4), (x, 13.4, 10.4), (x, 13.4, 13.2), (e, 13.4, 10.9)], s)
    b.prism([(64.6, -13.6), (80.6, -13.6), (80.6, 13), (64.6, 13.4)], 0, 19.9, of('gray')[0]); out.append(b)
    b = lot('Jack Coffey Field, stands, Fordham University', 2116668); sloped(b, [(-11, -48), (13, -48), (13, 48), (-11, 48)], [12.7, 2.8, 2.8, 12.7], steel); w = of('red')[0]
    for y0, y1 in ((-21, -3), (5, 20)): b.prism([(-14, y0), (-10.6, y0), (-10.6, y1), (-14, y1)], 0, 16.6, w)
    out.append(b); b = lot('Hunts Point Wastewater Treatment Plant, twelve tanks', 2118134); c = solid('b3afa6'); b.prism([(-37, -24), (37, -24), (37, 24), (-37, 24)], 0, 4.8, c)
    for x in (-36.2, -12.4, 12.4, 36.2):
        for y in (-24, 0, 24): b.prism(circle(x, y, 11.2, 20), 0, 4.9, c, False); b.loft([(4.9, circle(x, y, 11.2, 20)), (7.6, circle(x, y, 1.4, 20))], None, None); b.prism(circle(x, y, 1.1, 6), 7.4, 8.3, solid('6d6a64'))
    b.prism([(-37, -52), (-13, -53), (-12.6, -34), (-37, -34)], 0, 6.2, c); out.append(b)
    for name, n in (('east', 2097546), ('west', 2097547)): out.append(house(f'Storehouse on the Jacobi campus, {name}', n, 9, 'brown', hips=[((-13, -46.6, 13, 46.6), 13.4, 17.6, 0)]))
    for name, n, r, ridge, low in (('2144 Webster Avenue', 2011136, (-23.6, -21, 24, 21.6), 29.6, 19.9), ('2112 Webster Avenue', 2011133, (-9, -17.6, 18, 17.4), 26.6, 19.7)):
        b = house(name, n, 12.6, 'gray', gables=[(r, ridge - 7.2 if n == 2011136 else 22, ridge, 'x')]); b.prism(b.lot, 0, low - 12.6, of('gray')[0]); out.append(b)
    b = house('900 East 136th Street', 2004031, 2.7, 'brown', [(-53, -15, 53, -11.6, 9.6), (-53, 11.6, 53, 15, 8.6)], blind=True); vault(b, (-53, -11.6, 53, 11.6), [(11.6, 11.8), (9.4, 13), (4.6, 15.4), (0, 17.2)], 2.7, of('brown')[2], SLATE); out.append(b)
    out.append(house('Jerome Yard, long shed', 2015443, 43.5, 'gray', gables=[((-8.6, -61, 8.6, 61), 49, 57.2, 'y')], roof='4d4b48'))
    out.append(house('1171 Oak Point Avenue', 2006769, 4.7, 'gray', hips=[((-15, -45, 15, 45), 16.1, 18.8, 5)], blind=True))
    out.append(house('250 Coster Street', 2007012, 6.9, 'gray', hips=[((-15, -30, 15, 61), 12.7, 15.1, 3.6), ((-15, -61, 15, -30), 12.7, 15.1, 3.6)], blind=True))
    out.append(house('1290 Viele Avenue', 2007013, 6.9, 'gray', hips=[((-15, -61, 15, 61), 12.6, 15, 3.6)], blind=True)); out.append(house('1301 Ryawa Avenue', 2007014, 7.4, 'gray', hips=[((-30, -54, 30, 54), 11.8, 14.3, 4.6)], blind=True))
    b = house('Van Cortlandt Park, white shed', 2123975, 10.9, 'white', gables=[((-15, -25, 7, 26.4), 17.7, 21.3, 'y')], blind=True); sloped(b, [(7, -25), (15.4, -25), (13.6, 26.4), (7, 26.4)], [6.8, 4.4, 4.4, 6.8], of('white')[2]); out.append(b)
    b = lot('Van Cortlandt Park, salt barn', 2120048); vault(b, (-15, -17, 15, 17), [(15, 15.6), (13.4, 16.8), (9.4, 19.8), (4.6, 22.4), (0, 23.8)], 10.8, solid('b9a68b'), 'c4b195', 'y'); out.append(b)
    b = house('3859 Ninth Avenue', 1081900, 2.8, 'gray', [(14, -11, 29, 15, 8.2), (29, -2, 34, 15, 8.2)], blind=True); q = lambda w, d: [(-9 - w, -d), (-9 + w, -d), (-9 + w, d), (-9 - w, d)]; b.prism(q(23, 15), 0, 5.6, of('gray')[2], False)
    b.loft([(5.6, q(23, 15)), (6.9, q(21.6, 13.4)), (8.4, q(19, 10.8)), (9.2, q(16, 7.4)), (9.4, q(13, 4))], None, None); out.append(b)
    out.append(house('1132 Oak Point Avenue', 2004155, 2.5, 'gray', [(-21, -105, -9, -62, 18.2), (-21, -62, -9, 131, 16.2), (8, -7, 12, 94, 10)], [((-9, -105, 8, 131), 10, 11.9, 'y'), ((8, -105, 34, -7), 9.6, 12.9, 'y')], blind=True))
    return out


def halls():
    """Schools, a theater, sports halls and the Corpus Christi monastery."""
    H = house; out = []; w, t, s = of('lime', True); b = lot('Fine Arts Building, Lehman College', 2097313); g = 42.8; b.prism([(-28, -16), (27, -16), (27, 20), (-28, 20)], 0, 51.4 - g, w, False)
    for i in range(3):
        for j in range(2): x, y = -28 + 55 / 3 * i, -16 + 18 * j; hip(b, (x, y, x + 55 / 3, y + 18), 51.4 - g, 48.1 - g, None, 7.8)
    b.prism([(0, -36), (8, -36), (8, -16), (0, -16)], 0, 47.1 - g, s); out.append(b)   # Marcel Breuer's six roofs that drain into their pillars
    b = H('Old Gym, Lehman College', 2097314, 39.9, 'gray', [(-34, -6, -21, 13.4, 55.8), (21, -6, 34, 13.4, 55.8), (-16, -21, 16, -8, 45.2)], [((-21, -8, 21, 16.4), 58.2, 62.8, 'x')], high=True); s = of('gray')[2]
    for x in (-19.6, 19.6): [b.prism(rect(x, y, 2.4, 2.4, 0), 0, 23.4, s) for y in (-7.2, 15.6)]
    out.append(b); out.append(H('Gymnasium, Mount Saint Michael Academy', 2128400, 39.2, 'gray', [(-31, -29, 31, 29, 49.6)], [((-22, -18.4, 22, 19), 48.9, 54, 'x')]))
    b = H('School at 1900 Sedgwick Avenue', 2118366, 20.5, 'red', [(-7, 49, 6, 55, 32.6), (-7, 0, 7, 6, 32.4), (-2, -48, 14, -30, 23.7), (-1, -76, 17, -48, 31.6)], hips=[((-10.8, 55, 9, 85), 29, 32.4, 0), ((-11, 6, 10.4, 49), 28.4, 31.2, 0), ((-9, -30, 10.4, 0), 27.2, 30, 0)], roof='7a4a45'); b.prism([(-1, -48), (-16, -48), (-20, -65), (-15, -73), (-1, -76)], 0, 3.3, of('red')[0])
    [gable(b, (-11.2, y - 2.6, -2, y + 2.6), 7.9, 10.3, of('red')[2], 'x', None) for y in (13, 21.5, 33.5, 42)]; out.append(b)
    out.append(H('School at 2155 St. Raymond Avenue', 2087071, 7.7, 'buff', [(-25, 3, 3, 19, 14.6), (-25, -16, 38, 3, 13.6), (-25, -35, 38, -16, 20.5)], [((-25, 19, 3, 52), 13.7, 18.8, 'y')]))
    out.append(H('Public School 81, Riverdale', 2084806, 45.2, 'red', [(-14, -68, -2, -63, 58)], [((-16, 19, 1, 43), 59.8, 61.8, 'y')], [((-17, -26, 2, 19), 61.2, 65.4, 0), ((1, 24, 39, 43), 56.2, 59.9, 0), ((-17, -63, 2, -26), 60.4, 64.8, 0)]))
    b = H('School at 3050 Webster Avenue', 2086851, 22.7, 'red', [(-27, -26, -5, -12, 44.1), (-26, 17, -7, 22, 37.9), (-26, -63, -7, -58, 37.9), (19, -25, 40, -20, 35.2), (19, 14, 40, 18, 35.2), (-26, 38, -16, 56, 34.4), (-20, 33, 13, 42, 28.1), (13, -34, 19, 50, 31.7), (-5, -25, 13, -19, 31.7)],
          [((-27, -12, -6, 17), 39.3, 44.3, 'y'), ((-27, -58, -6, -26), 39.3, 44.3, 'y'), ((19, -20, 40, 14), 35, 38.7, 'y'), ((-16, 42, 13, 55), 32.6, 36, 'x')]); [gable(b, (-27.2, y - 2.6, -19, y + 2.6), 16.6, 19.6, of('red')[2], 'x', None) for y in (-8, -.6, 7, 14, -54, -46.6, -39, -31)]; out.append(b)
    out.append(H('Bronx Psychiatric Center, hipped pavilion', 2096969, 4.5, 'red', [(-46, -10, 22, 26.4, 13.7), (-31, 26, -15, 45, 12.1)], hips=[((-46, -24, 15, -8.6), 14.4, 17.1, 0), ((21, -31, 36, 37), 14.1, 17.5, 0), ((35, -11, 62, 14), 14.1, 17.2, 0), ((-26, -50, -5, -20), 14.1, 17.2, 0)]))
    b = lot('Riverbank State Park, athletic hall', 1090427); vault(b, (-17.6, -34, 17.6, 33.6), [(17.6, 28.3), (11.6, 30.2), (5, 31.6), (0, 31.9)], 18.7, of('gray')[2], '7d8a62', 'y'); out.append(b)
    out.append(H('Gymnasium at 1551 East 172nd Street', 2117662, 17.5, 'brown', [(9, -30, 16, 30, 18.6)], [((-16, 1, 10, 30), 21.3, 28.4, 'y'), ((-16, -30, 9, .6), 26.8, 30.7, 'x')], blind=True))
    b = H('2927 Frederick Douglass Boulevard', 1088672, 3, 'red', [(-8, -29, -2, -24, 11), (-7, 23, -1, 30, 11)]); w = of('red')[0]; vault(b, (-.6, -22, 20.4, 22), [(10.5, 11.8), (6, 13.7), (0, 14.4)], 3, w, SLATE, 'y'); sloped(b, [(-19, -24), (-.6, -23), (-.6, 22), (-19, 24)], [4.6, 8.7, 8.7, 4.6], w); out.append(b)
    out.append(H('Horace Mann School, sports hall', 2109451, 38.9, 'red', [(-15, -6, 28, 19, 44)], [((-27, -20, -8.6, 14), 45.3, 50.4, 'y'), ((-17, -20, 22, -6), 45, 48.6, 'x')], [((-7, -5, 20.4, 14), 47.1, 49.4, 4.4)]))
    b = H('708 East Tremont Avenue', 2009975, 27.6, 'red', [(-15, 17, 15, 30, 50.7), (-15, 15.8, 15, 17, 38)], [((-15, -17, 15.4, 15.8), 44.3, 50.4, 'y')], blind=True); [b.prism([(x0, -31), (x1, -31), (x1, -17), (x0, -17)], 0, z - 27.6, of('red')[0]) for x0, x1, z in ((-11, 15, 48.3), (-15, -11, 44.5))]; out.append(b)
    out.append(H('School at 2195 Andrews Avenue North', 2096013, 49.3, 'gray', [(13, -67, 19, 27, 60.6), (0, -31, 15, -8, 69.4), (0, -73, 19, -67, 66), (-34, 22, -13, 28, 61), (-34, -16, -13, -10, 61), (-3, 30, 5, 62, 53.3), (-13, -7, -1, 28, 56), (3, 27, 18, 30, 60), (3, 66, 19, 70, 60.6)],
               [((-1, -8, 13, 27), 64.6, 68.7, 'y'), ((-2, -67, 13, -31), 64.6, 68.7, 'y'), ((-34, -10, -13, 22), 60.4, 64.7, 'y'), ((5, 30, 19, 66), 58.4, 61.2, 'y')]))
    b = H('Corpus Christi Monastery, Hunts Point', 2096501, 26.3, 'red', [(13, -4, 19, 16, 31.3), (13, 16, 23, 30, 31.3), (8, -47.6, 30, -40, 30.3), (8, -29, 30, -23.6, 30.3), (24.4, -40, 30, -29, 30.3), (8, -40, 13.6, -29, 30.3)],
          [((-30, -24, -19, 37), 34.4, 40.7, 'y'), ((-30, 20, 2, 31), 34.4, 40.8, 'x'), ((-30, -24, 14, -13), 34.4, 40.7, 'x'), ((14, -23.6, 30, -13.6), 33.6, 39, 'x'), ((0, -47.8, 8, -24), 30, 33.4, 'y'), ((.6, -14, 13.4, 41), 36.4, 43, 'y')]); b.prism(rect(7, 4, 2.6, 2.6, 0), 15, 19.6, of('red')[2]); b.loft([(19.6, rect(7, 4, 3, 3, 0)), (22.6, rect(7, 4, .1, .1, 0))], solid(SLATE)); out.append(b)
    b = H('Immaculate Conception Church, East Gun Hill Road', 2057020, 31.2, 'buff', [(-10, -23, 8, -9, 38.8), (-4.4, 16, 4.4, 22, 49.7)], [((-10, -9, 10, 17), 47.8, 52.6, 'y')], high=True); w, t, s = of('buff', True); b.prism(circle(0, -9, 5.4, 12), 0, 15.4, w)
    for x in (-7.2, 7.2): spire(b, x, 19.2, 5.6, 27.4, 29.8, 'p', w, t, s, solid(SLATE))
    out.append(b); b = H('Jewish Home, West Kingsbridge Road', 2095383, 54, 'red', [(-24, -22, -4, 14, 63.5), (18, -42, 28, -18, 66)], [((-7, -38, 27, -22), 67.4, 74.2, 'x')], roof='5d4a45'); w = of('red')[0]
    for p, z in (([(-16, 44), (-5, 15), (46, 11), (48, 39)], 63.6), ([(-22, 14), (-12, 4), (-5, 14), (-16, 22)], 68.8), ([(-44, -6), (-41, -36), (-38, -42), (-24, -42), (-24, -5)], 60)): b.prism(p, 0, z - 54, w)
    out.append(b); out.append(H('Hall at 4481 Manhattan College Parkway', 2098901, 30.4, 'red', [(-17, -30, 16, -22, 40.8), (-17, 18, 16, 30, 40.8), (-16, -22, -10, 18, 40.8), (10, -22, 15.6, 18, 33)], hips=[((-10, -23, 10, 23), 44, 48.4, 0)])); return out


def buildings(): return sheds() + halls()
