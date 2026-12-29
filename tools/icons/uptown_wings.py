"""Schools, convents, churches and train shops above 110th Street and in the Bronx with gables, hips, vaults and sawtooth roofs that were flat on the map.

Heights are the city's laser scan of 2017 in metres above the sea, with the ground `g` taken off; outlines are the city's (uptown-lots.json). Brick, stone and windows are by eye or a guess.
"""
import numpy as np

from kit import circle, rect
from uptown_campus import box, gable, hip, look, lot, solid
from uptown_landmarks import of
from uptown_listed import fan, ridged
from uptown_quads import sloped
from uptown_roofs import house, vault
from uptown_spires import SLATE, TILE, pitch, spire


def schools():
    out = []; H = house; g = 52; b = H('Fieldston School, gymnasium', 2102718, g, 'gray', [(-22, -18, 3, 22, 69.9), (-20, -18.2, -6, -9, 70.7), (3, -16, 22, 19, 59.4), (13, -16, 31, 10, 61.7)], [((-46, -17, -22, 14), 68.4, 71.4, 'y'), ((31, -16, 51, 10), 62.8, 68.4, 'y')]); pitch(b, (5, -12, 10, 12), 7.4, 8.8, solid('8a969a'), 'y', '9fb0b4'); out.append(b)
    g = 48.5; b = H('School at 4401 Cayuga Avenue', 2098730, g, 'red', [(17, 0, 30.4, 19, 49.8)], hips=[((-25, 3, -8, 28), 53.6, 59.3, 6.6), ((-7, 5, 7, 29.4), 52.2, 54.6, 3.4)], roof='8f8d88'); w = of('red')[0]; ridged(b, [(-19, -29), (-24, 3), (-1, 4), (3, -26)], 3, 6.8, w); b.prism([(2.4, -22), (19, -22), (27, -20), (29, -17), (30.4, 0), (17, 0), (17, -2), (0, -2)], 0, 3.2, w); out.append(b)
    g = 11.5; b = H('School at 941 Hutchinson River Parkway', 2097744, g, 'red', [(-5, -45, 7, -19, 14.6), (-24, -18, -11, -2, 15), (17, -17, 21, -2, 15.4), (-30, 12, -25, 16, 14.8), (27, 12, 33, 16, 14.8)], [((-4.8, -19, 8, 10), 25.6, 29.7, 'y')], [((-14, 6.4, 17, 22), 25.8, 30.2, 0), ((-25, -2, -11, 25), 26, 30.6, 0), ((14, -2, 27, 25), 26, 30.4, 0)], roof='7d6a5c'); s = of('red')[1]; b.prism(rect(2, 14, 3.4, 3.4, 0), 17, 20.6, s); b.loft([(20.6, rect(2, 14, 3.8, 3.8, 0)), (22, rect(2, 14, .2, .2, 0))], solid(SLATE)); out.append(b)
    out.append(H('Hall at 1930 Sedgwick Avenue, Bronx Community College', 2100248, 50.8, 'buff', hips=[((-7.4, -23.6, 7.4, 23.6), 66, 69.4, 0)]))
    g = 10.4; b = H('Public School 125, West 123rd Street', 1059526, g, 'buff', [(-53, 5, -40, 13, 32.4), (-53, -14, -35, 5, 32.4), (-35, -14, -26, -4, 32.4), (43, -3, 48, 7, 37.2)], hips=[((-26, -2, -10, 12.4), 39.8, 44, 0), ((27, -2, 43, 12.4), 39.8, 44, 0), ((-26, -14.6, 43, 3.4), 42.2, 47.2, 0)]); b.prism(box(-1, -6, 18, -1.6), 35, 37.4, solid('8a969a')); out.append(b); return out


def convents():
    out = []; H = house; g = 60; b = H('Retreat house at 5655 Arlington Avenue', 2086267, g, 'gray', [(-32, -31, -7, -19, 66), (-31, 7, -24, 26, 62.8)],
        [((-7, -57, 6, 12), 66.6, 72, 'y'), ((-4, -30.6, 23, -20.6), 66.4, 70, 'x'), ((-24, -7, -11, 33), 67.4, 72.6, 'y'), ((-22, 25, 27, 35), 67.8, 71.9, 'x'), ((-16, 1, 5, 12), 66.6, 70.6, 'x')], [((25, 19.6, 48, 37.4), 71.2, 75.2, 0)], roof='85604f'); w, t, s = of('gray')
    b.prism(circle(0, -26, 2.4, 8), 0, 16.6, s); b.loft([(16.6, circle(0, -26, 2.7, 8)), (19, circle(0, -26, .1, 8))], solid('85604f')); [gable(b, (x0, y - 1.2, x1, y + 1.2), 7.4, 9.6, t, 'x', solid('85604f')) for y in range(-52, -32, 5) for x0, x1 in ((-6.8, -2.6), (1.6, 5.8))]; out.append(b)
    g = 38; b = H('Hebrew Home at Riverdale, Palisade Avenue wing', 2100720, g, 'red', [(-2, 24, 13, 47, 53.2), (-13, 42, -2, 47, 53.2), (13, -4, 25, 23, 41), (-4, -6, 13, 24, 45), (23.4, -15.6, 27.4, -11.6, 56.6)], [((-22, -29, -4, -4), 58.6, 62.4, 'y')],
        [((-16, 23.4, -2, 42), 54, 58.8, 4.4), ((-20.6, -4, -4, 23.4), 55.8, 58.8, 5), ((-20.6, -56, -4, -29), 55.6, 59.4, 0), ((-4, -21.6, 33.6, -6), 47.4, 50.2, 0)], roof='8c5344'); [gable(b, (x0, y - 1.4, x1, y + 1.4), 20.6, 22.8, of('red')[1], 'x', None) for y in range(-26, -5, 5) for x0, x1 in ((-21.8, -17), (-9, -4.2))]; out.append(b)
    g = 30.6; b = H('Convent at 2200 Belmont Avenue', 2012410, g, 'buff', [(15, 6, 34, 28, 44.8), (-25, -8, -12, 29, 43.1), (-27, -24, -17, -8, 43.1), (-17, -24, -8, -8, 38)], [((-16.4, -36, -3, -24.4), 43.4, 46.2, 'x')], [((-13, 6, 15.4, 24.4), 47, 50.8, 0), ((-27, -43, -16, -22), 45.8, 49, 0), ((23, -4.6, 34, 6), 49.6, 52.8, 0)]); w = of('buff')[0]
    ridged(b, [(24, -4), (9.4, -19), (16.6, -25), (33.6, -8.6)], 15.6, 19.6, w); fan(b, [(9.4, -19), (8, -21), (9.6, -24), (13, -25.4), (16.6, -25)], 12, (13, -22, 14.4), w); out.append(b); return out


def churches():
    out = []; H = house; g = 19.3; b = H('Saint Thomas Aquinas Church, Crotona Parkway', 2117986, g, 'buff', [(0, -12, 19, 13, 25.6), (1, -11.6, 11, 11.6, 32.4), (-22, -10.6, -18, 10.6, 36)], [((-18, -9, 9, 9), 32, 40.4, 'x')], high=True, roof='77787a'); w, t, s = of('buff', True); fan(b, [(9, -9), (13, -8), (17, -4), (17, 4), (13, 8), (9, 9)], 12.6, (9, 0, 21), w, '77787a')
    for y in (-6, 6): b.prism(circle(-20.6, y, 2.6, 10), 0, 22.6, s); b.loft([(22.6, circle(-20.6, y, 2.8, 10)), (24.2, circle(-20.6, y, 2, 10)), (25.2, circle(-20.6, y, .2, 10))], solid('7f9a86'))
    out.append(b); g = 32.5; b = H('Church at 1885 University Avenue', 2009056, g, 'buff', [(4.2, -17, 11.8, -9, 53.2), (-4, -18, 4.2, -13, 37.4), (4, 12, 15, 17, 41)], [((-9, -13, 4.2, 17), 43.4, 47.2, 'y')], high=True); out.append(b)
    g = 8.7; b = H('Saint Charles Borromeo Church and school', 1060426, g, 'gray', [(-33, 9.4, 28, 23, 23.7), (-33, -2, -9, 9.4, 16.9), (-6, -3, 14, 6, 15.8), (-3, -31, .4, -3, 20.4), (14.4, -31, 20, -3, 20.8), (-6, -12, -3, -7, 20), (20, -13, 23, -8, 20)]); w, t, s = of('gray', True)
    b.prism([(.4, -34.6), (14.4, -34.6), (14.4, -4), (13, -.4), (9.6, 1.4), (5.4, 1.4), (1.8, -.4), (.4, -4)], 0, 18.6, w); gable(b, (2.4, -35, 12.4, -31), 18.6, 23.4, s, 'y', solid(SLATE)); spire(b, -.4, -32.4, 5, 30, 41, 's', w, t, s, solid(SLATE)); spire(b, 16.6, -32.4, 5, 27, 36, 's', w, t, s, solid(SLATE)); out.append(b); return out


def shops():
    out = []; H = house; glass = look('shed glass', wall='6d706e', glass='2e363a', kind='bands', bay=1.6, floor=2.2, x=(.03, .97), y=(.06, .94), gloss=.5); g = 17; b = H('East 180th Street Yard, maintenance shop', 2124019, g, 'gray', [(8, 1, 32, 115, 24.4), (32, 14, 39, 102, 22), (8, -114, 22, 1, 24.8), (22, -114, 40, 1, 29.6), (-50, -12, -38, -6, 20)], [((-38, -114, 8, 115), 30.2, 31.9, 'y')]); b.prism(box(-23, -112, -6, 113), 13.4, 16, glass); out.append(b)
    g = 45.7; b = H('239th Street Yard, car shop', 2071147, g, 'gray', [(-22, 58, 20, 88, 55.1), (10, 88, 26, 108, 55), (-22, -93, -15, 58, 48.8), (17.4, 0, 26, 58, 48.9), (-22, -118, -6, -93, 47.6)], blind=True); s = of('gray')[2]; step = 151 / 22
    for k in range(22):
        y = -93 + step * k; e = y + step; z = (4.2, 7.4); b.face([(-15, y, z[0]), (17.4, y, z[0]), (17.4, e, z[1]), (-15, e, z[1])], None); b.face([(17.4, e, z[0]), (-15, e, z[0]), (-15, e, z[1]), (17.4, e, z[1])], glass); b.face([(17.4, y, 0), (17.4, e, 0), (17.4, e, z[1]), (17.4, y, z[0])], s); b.face([(-15, e, 0), (-15, y, 0), (-15, y, z[0]), (-15, e, z[1])], s)
    b.face([(-15, -93, 0), (17.4, -93, 0), (17.4, -93, 4.2), (-15, -93, 4.2)], s); out.append(b)
    b = H('West 135th Street Marine Transfer Station', 1062477, 0, 'gray', [(-27, -24, 27, 24, 7.6), (4, 18.4, 27, 24, 13.7)], [((-27, -18.4, 27, 18.4), 13.9, 17.8, 'x'), ((-20, -9.6, 17, 9), 18.2, 20.1, 'x')], blind=True); out.append(b)
    g = 37.5; b = H('2505 Jerome Avenue', 2014381, g, 'buff', [(-18, -37.6, 18, -27, 45.8), (-18, -27, -12, 38, 46.4)], blind=True); vault(b, (-12, -27, 18, 37.6), [(15, 45.8), (10, 47.2), (5, 48.3), (0, 48.8)], g, of('buff')[2], SLATE, 'y'); out.append(b)
    g = 36.5; b = H('1 West Fordham Road', 2014361, g, 'buff', [(-12.2, 30, 18.6, 43.6, 57.2), (-18.4, -16, -6, -5, 54)]); w = of('buff')[0]; b.prism([(-4, -42.6), (6, -37), (14.6, -26), (16, -21), (17.4, -4), (-4, -4)], 0, 4.8, w); b.prism([(-19, -51), (-4, -42.6), (-4, -5), (-18, -5)], 0, 8.7, w); vault(b, (-12, -4, 18, 30), [(15, 53), (10.5, 54.5), (5, 56.6), (0, 57.6)], g, of('buff')[2], SLATE, 'y'); out.append(b)
    g = 21; b = H('Bronx Zoo, service building', 2116718, g, 'brown', [(-10, -14, -5, 14, 25.7)]); w = of('brown')[0]; sloped(b, [(0, -14), (10, -14), (10, 14), (0, 14)], [8.8, 5.9, 5.9, 8.8], w); sloped(b, [(-5, -14), (0, -14), (0, 14), (-5, 14)], [7.3, 8.8, 8.8, 7.3], w); b.prism(rect(.3, 0, 2.8, 4.4, 0), 6, 9.6, solid('cfc8b8')); out.append(b); return out


def later():
    out = []; H = house; brown = '5f4b42'; g = 6.7; b = lot("Saint Joseph's School for the Deaf", 2079869); w, t, s = of('red'); ridged(b, [(-28, -27.6), (-34.4, 19), (-49.6, 16), (-40, -30)], 17.6, 21.6, w, brown); ridged(b, [(-34, 19), (-26.6, 11.6), (12.6, 46.4), (5.4, 55)], 14.8, 17.6, w, brown); ridged(b, [(-24, -25), (31, -39.6), (32.4, -30), (-21.6, -15.6)], 14.8, 17.6, w, brown)
    for x, y in ((-33.4, 10.4), (-26, -20.4)): b.prism(circle(x, y, 3.8, 10), 0, 20.6, w); b.loft([(20.6, circle(x, y, 4.1, 10)), (24.6, circle(x, y, .2, 10))], solid('77787a'))
    ridged(b, [(23.6, 17), (29, 1.4), (50.4, 9.4), (46.6, 24.6)], 12.8, 14.4, w); b.prism([(32.4, -34.4), (35.4, -30.8), (44, -34), (46, -36.6), (43, -46.6), (31, -43.4)], 0, 9, w); fan(b, [(35.4, -30.8), (32.4, -34.4), (31, -43.4), (43, -46.6), (46, -36.6), (44, -34), (35.4, -30.8)], 9, (38.6, -38.6, 11.6), w, brown)
    b.prism([(-42, -38.6), (-34, -42), (-30, -28), (-38, -28)], 0, 2.8, w); out.append(b)
    out.append(H('Hayes Library, Manhattan College', 2098896, 23, 'red', [(-20, -25, -9, 22, 43.4), (-17, 22, -3, 29, 39.2), (-9, -21, -1, 22, 39.2), (-1, -21, 19, -12, 31.2), (0, 8, 19, 18.4, 31.2), (19, -12, 24, 9, 30.6), (-19.4, -22, -14.6, -17, 46)], hips=[((-1, -12, 19, 8), 34.7, 38.2, 0)], roof='77787a'))
    g = 5; out.append(H('School at 4852 Broadway', 1064900, g, 'buff', [(-21, -22, 1, 36, 25.6), (-14.4, 6, -7, 36, 29), (-14.4, -16, -7, -8, 29), (15.4, -28, 24, -1, 14.2), (9, -1, 24, 18, 16.2), (1, -4, 9.4, 2, 25.4), (-10, -28, 1, -22, 21)], [((1, -28, 15.4, -1), 18.8, 21, 'y')]))
    g = 38; b = H('City College hall, 85 Convent Avenue', 1084073, g, 'gray', [(-22, -31, 22, 30, 56.8), (-20, -18, 20, 20, 58.2), (6, -28, 15, -22, 61.7), *[(x, y, x + 6, y + 10, 64.6) for x in (-22, 16) for y in (-19, 10)]]); s = of('gray')[2]; glass = solid('aeb8ba')
    q = lambda x0, y0, x1, y1, z: [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; o, i, d = q(-13, -10, 8, 10.6, 24.2), q(-11.4, -8.4, 6.4, 9, 24.2), q(-6.6, -7.4, 1.6, -4, 21.4)
    for k in range(4): n = (k + 1) % 4; b.face([o[k], o[n], i[n], i[k]], s); b.face([i[k], i[n], d[n], d[k]], glass); b.face([(*o[k][:2], 20.2), (*o[n][:2], 20.2), o[n], o[k]], s)
    b.face(d, glass); out.append(b)
    g = 17; b = H('Ranaqua, Bronx headquarters of the Parks Department', 2101002, g, 'red', [(-24, 22, 37, 27.6, 21.2), (-24, -27.6, 37, -22, 21.2), (-29, -26, -24, 26, 24.6), (-21, -7, 20, 8, 22.1)], [((-31, 27.6, 33, 37), 25.8, 28.8, 'x'), ((-31, -37, 33, -27.6), 25.8, 28.8, 'x')], [((-33, -11, -21, 11), 28.4, 33, 0)], roof='6f7376'); out.append(b)
    out.append(H('905 Brush Avenue', 2079871, 6.1, 'gray', [(-33, -6, 0, 25, 14), (-33, -22, 0, -6, 16.5)], blind=True)); return out


def buildings(): return schools() + convents() + churches() + shops() + later()
