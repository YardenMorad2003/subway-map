"""More roofs above 110th Street that were flat on the map: Mother Cabrini's shrine, Cardinal Hayes High School, the old Morrisania Hospital under its red tiles, the Grinnell, International House, schools and churches.

Heights are the city's laser scan of 2017, in metres above the sea, and `g` is the ground taken off them; outlines are the city's (uptown-lots.json). Brick, stone, windows and tile colors are by eye or a guess.
"""
import numpy as np

from kit import circle, rect
from uptown_campus import box, gable, hip, look, lot, solid
from uptown_landmarks import of
from uptown_quads import sloped
from uptown_roofs import house, vault
from uptown_spires import SLATE, TILE, pitch, spire

COPPER = '7f9a86'


def shrines():
    """Churches."""
    out = []; g = 68; b = lot('Saint Frances Xavier Cabrini Shrine and Cabrini High School', 1064382); w, t, s = of('buff'); hall = of('buff', True)[0]
    b.prism([(-17, 59), (-22, 36.6), (5, 33.4), (15, 32.4), (20.4, 35), (23.6, 40), (22.6, 46), (17, 51), (6, 51.4)], 0, 84.8 - g, hall); b.prism(circle(15, 42, 3, 10), 84.8 - g, 86.2 - g, s)
    b.prism([(17, 51), (23.6, 46), (30, 43), (33, 43), (34, 36), (31, 31), (24, 32), (15, 28), (5, 19.6), (5, 33.4), (15, 32.4), (20.4, 35), (23.6, 40)], 0, 79.8 - g, w)
    for r, z in (((-29, -12, -16, 24), 80.3), ((-16, 18, 10, 19.6), 79.6), ((0, -46, 9, 8), 84.8), ((6.6, -46, 19, 8), 89.7), ((-15, -57, 10, -46), 83.6), ((-18, -23, -8, -15), 83.5), ((-8, -23, 0, -15), 87.3), ((19, -25, 27, -13), 89.6), ((27, -24, 30, -15), 80.8), ((30, -21, 35, -17), 80.8), ((0, -22, 6, -15), 91)): b.prism(box(*r), 0, z - g, w)
    b.prism([(-26, -35), (-15, -34), (-13, -66), (-23, -69)], 0, 74.6 - g, w); b.prism([(4, 19), (11, 18), (15, 28), (5, 33)], 0, 79.7 - g, w); out.append(b)
    g = 14; b = house("Saint Benedict's Church, Throgs Neck", 2097558, g, 'buff', [(-26, -10, -20, 19.6, 21.4), (20, 12.6, 26, 18, 24.6), (8, -12.6, 14, -7, 25.6), (1, 16, 20, 18, 17), (-11, -23, -1, -12.4, 25.6), (15, -21, 24, -12.6, 25.6), (22, -20, 26, -11, 18.4)],
                         [((-20, -8.6, 26, 16), 23.6, 32.6, 'x'), ((-15, -12, -4, 21), 23.6, 32.4, 'y')], [((-1, -23, 15, -12), 26.2, 29.4, 0)], high=True, roof='8d8a85'); out.append(b)
    g = 10; b = lot('Church at 88 Saint Nicholas Avenue', 1055036); w, t, s = of('brown', True); front = [(-24.4, 8.9), (-16, -7), (-9, -7.3), (-9, 8.2)]; b.prism(front, 0, 18.4, w, False); m = (-15.4, .8)
    b.loft([(18.4, front), (19.4, front), (20.6, [((x - m[0]) * .5 + m[0], (y - m[1]) * .5 + m[1]) for x, y in front]), (22.2, [((x - m[0]) * .2 + m[0], (y - m[1]) * .2 + m[1]) for x, y in front])], s, s); pitch(b, (-9, -7, 21.4, 7.2), 5, 8.6, w, 'x', SLATE); out.append(b)
    return out


def schools():
    out = []; H = house; g = 42.7; b = H('Music Building, Lehman College', 2097318, g, 'gray', [(-13, -15.4, 9, 20, 58.2), (-8, 3, 5, 20, 64.6), (-8, 20, 5, 27, 51.4)], hips=[((-32, -14, -13, 5), 57.2, 58.8, 4), ((9, -15, 29, 5), 57.2, 58.8, 4)], roof=COPPER, high=True); w, t, s = of('gray', True)
    b.prism([(-32, -2), (-36, -2), (-40, -6), (-40, -11), (-36, -14), (-32, -14)], 0, 6.8, w); b.prism([(29, -13.6), (33, -14), (36, -10), (36, -6), (33, -2), (29, -3)], 0, 6.8, w); b.prism(box(9, 5, 29, 13), 0, .7, s)
    for x in (-10.6, 6.6): b.prism(circle(x, -15.6, 2.3, 8, 22.5), 0, 18.4, s); b.loft([(18.4, circle(x, -15.6, 2.4, 8, 22.5)), (20, circle(x, -15.6, .2, 8, 22.5))], solid(COPPER))
    spire(b, -11, .5, 3.8, 28, 31.4, 'p', s, t, s, solid(COPPER)); spire(b, 7, .5, 3.8, 31, 34.4, 'p', s, t, s, solid(COPPER)); out.append(b)
    g = 11; b = lot('Cardinal Hayes High School', 2002452); w, t, s = of('buff'); P = lambda p, z, c=w: b.prism(p, 0, z - g, c); a = lambda r, n0, n1, n: [(8.6 + r * np.cos(q), 4.4 + r * np.sin(q)) for q in np.radians(np.linspace(n0, n1, n))]
    P([(-56, -20), (-56, -25), (-35, -32), (-16, -36), (2, -36), (2, -19), (-47, -19)], 16.1); P([(-47, -19), (12, -19), (12, -36), (28.6, -36), (27, 62), (12, 61), (12, 38), (6, 38), (-4, 33), (-13, 27), (-19, 18), (-23.4, 6), (-25, -1), (-47, -1.3)], 36.5); P([(28.6, -36), (33, -36), (29, 62), (27, 62)], 33.7)
    P([(-20, -9), (18, -9), (18, 0), (-20, 0)], 40); P([(12, 0), (18, 0), (18, 33), (12, 33)], 39.8); arc = a(27.4, 172, 96, 8); P(arc + a(20.6, 96, 172, 8), 41.6); P([(-3, 14), (-9, 6.4), (3, -4.6), (10, 3.4)], 42.2); P(box(-26, -1, -20, 5.6), 44, s); P(box(5.6, 33, 12, 39.4), 44, s); out.append(b)
    g = 53.2; b = H('Lavelle School for the Blind', 2097396, g, 'red', [(-45, 11, -30, 26, 61.6), (-45, -27, -30, -11, 61.6), (-2, 11, 51, 28, 59.5), (-2, -29, 49, -15, 59.5), (9, -15, 12, 11, 59.5), (-30, -5, 9, -2, 56.3)],
                    [((-30, 17.6, -9, 24.4), 61, 63.9, 'x'), ((-28, 19, -22, 27), 61, 65.6, 'y'), ((-15, 13, -9, 24.4), 61, 63.9, 'y'), ((-30, -25.4, -15, -19), 60.6, 63.3, 'x'), ((-25.6, -29, -20.6, -19), 60.6, 63, 'y'), ((-15, -27, -9, -14), 61, 64, 'y')], [((-44, -11, -31, 11), 62.6, 69.4, 0)], roof='6f6a66'); [gable(b, (-45, y - 3, -36, y + 3), 9.2, 13.6, of('red')[2], 'x', None) for y in (0,)]; out.append(b)
    g = 6; b = H('Preston High School, the old waterfront villa', 2097763, g, 'white', [(-34, -37, 1, 22, 13.4), (1, -17, 8, 13, 13.2), (1, 13, 11, 22, 13.4), (-1, -34, 3, -24, 11), (22, 13.6, 49, 24, 20.5), (27, 24, 44, 26.6, 20.5), (33, 26.6, 37, 32, 20.5), (23, 0, 51, 4, 12.6), (27, 4, 43, 13.6, 12.6), (23, 7, 46, 13.6, 12.6)],
                    hips=[((12, 13, 22, 27), 25.2, 27.4, 0), ((49, 12, 59, 27), 25.2, 27.4, 0)]); out.append(b)
    g = 29.2; b = H('New York Institute for Special Education, main hall', 2050178, g, 'red', [(-74, -11, -36, 10, 36.8), (-36, -12, -24, 13, 37.1), (-24, -10, -14, 9, 35.2), (37, -9, 42, 4, 40.4), (62, -12, 74, 12, 37.3), (52, -11, 62, 8, 36.6)],
                    [((12, -4, 26, 22), 42.6, 47.5, 'y')], [((-14, -11, -3.6, 9), 40, 43.2, 0), ((-3.6, -10, 40, 6), 42.6, 47.6, 0), ((41, -12, 53, 9), 39.6, 43, 0)], roof='6a6662'); w, t, s = of('red'); c = solid('dcd9d0')
    b.prism(rect(19, -2, 4, 4, 0), 16, 20.4, c); b.prism(circle(19, -2, 1.5, 8), 20.4, 22.6, c); b.loft([(22.6, circle(19, -2, 1.7, 8)), (25.3, circle(19, -2, .06, 8))], solid(COPPER))
    for x in (4, 9.4, 28.6, 34): gable(b, (x - 1.2, -10.2, x + 1.2, -6.4), 13.4, 15.9, c, 'y', None)
    out.append(b); return out


def homes():
    out = []; g = 18.4; b = house('Urban Horizons, the old Morrisania Hospital', 2101464, g, 'buff', [(-29, 3.6, -11, 7, 55.3), (11, 3.6, 29, 7, 55.3), (-6, -7, 6, 4, 50.9), (-6.6, -27, 6.6, -7, 46.8), (-11, -26, -6.6, -7, 27.2), (6.6, -26, 11, -7, 27.2), (11, -18, 20, -7, 22.4)]); w, t, s = of('buff'); tile = solid(TILE)
    for x0, x1 in ((-29, -11), (11, 29)): b.prism(box(x0, 7, x1, 17), 0, 51.4 - g, w, False); b.face([(x0, 7, 55.6 - g), (x1, 7, 55.6 - g), (x1, 11.6, 57.6 - g), (x0, 11.6, 57.6 - g)], None); b.face([(x1, 17.4, 51.2 - g), (x0, 17.4, 51.2 - g), (x0, 11.6, 57.6 - g), (x1, 11.6, 57.6 - g)], tile); b.face([(x1, 7, 51.4 - g), (x0, 7, 51.4 - g), (x0, 7, 55.6 - g), (x1, 7, 55.6 - g)][::-1], w)
    for r, z, top in (((-39.4, 3.4, -28.6, 20.4), 56, 60.2), ((28.6, 3.4, 39.4, 20.4), 56, 60.2), ((-11.4, 2, 11.4, 21), 58, 65.6)): b.prism(box(*r), 0, z - g, w, False); x0, y0, x1, y1 = r; hip(b, (x0 - .5, y0 - .5, x1 + .5, y1 + .5), z - g, top - g, tile)
    b.prism(box(-7.6, -34, 7.6, -26), 0, 44.6 - g, w, False); hip(b, (-8, -34.4, 8, -25.6), 44.6 - g, 48.8 - g, tile); b.prism([(-7.6, -34), (-7.4, -35.6), (-4, -38), (4, -38), (7.4, -35.6), (7.6, -34)], 0, 42.9 - g, w); out.append(b)
    g = 27.5; b = house('International House', 1059870, g, 'lime', [(-27, -22, -16.5, 18, 66.6), (16.5, -22, 27, 18, 66.6), (-21, -12, 21, 0, 72.2), (-16.5, -16.4, 17, -12, 38.8), (-16.5, 0, -10, 18, 38.8), (11, 0, 16.5, 18, 39.6), (-20.6, 0, -16.5, 8, 72.2), (16.5, 0, 20.6, 8, 72.2)], hips=[((-10, 0, 11, 20), 52, 55.4, 5)]); w, t, s = of('lime')
    for x in (-16, 16): b.prism(rect(x, -3.4, 8.4, 10.6, 0), 0, 81.4 - g, w, False); hip(b, (x - 4.6, -9.1, x + 4.6, 2.3), 81.4 - g, 83.4 - g, solid(TILE))
    [b.prism(rect(x, -15.6, 1, 1, 0), 0, 13, s) for x in np.linspace(-13, 13, 8)]; out.append(b)
    g = 43.6; b = house('Wien Hall and Faculty House, Columbia University', 1083610, g, 'red', [(-16.5, -30, -4, 11.6, 81.7), (-20, -40, -3, -30, 71.7), (-20, 11.6, -3, 22, 71.7), (-20, -30, -16.5, 11.6, 50.5), (-30, 10, -20, 21, 50.5), (-3, -6, 6, 10, 50.4), (6, 8, 15, 22, 58.4), (7, -3, 15, 9, 67.4)], hips=[((14, -3, 32, 22), 58.4, 61.8, 5.4)], roof=TILE); w = of('red')[0]
    b.prism(box(-14, -16, -5.8, -4), 38, 41, of('red')[2], False); hip(b, (-14.3, -16.3, -5.5, -3.7), 41, 43, solid(COPPER)); b.prism([(14, -3), (14, -6), (19, -8), (23, -7), (23, -3)], 0, 16, w); out.append(b)
    g = 30.6; b = house('Andersen Hall, Manhattan School of Music', 1083664, g, 'buff', [(-30, -20, -17, 10, 50.6), (-17, -20, 21, -10, 36.3), (21, -13, 30.4, 19.6, 32.3), (-27, 9, 0, 19, 36.2), (0, 9, 21, 19.4, 32.3)]); w, t, s = of('buff'); cut = lambda x0, y0, x1, y1, c: [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    for r, c, z, k in (((-26, -10.5, 25, 9.8), 2.4, 84.6, w), ((-17.4, -9, 20, 8.4), 3, 91.4, w), ((-6.4, -6, 6, 6), 3, 97.6, s)): b.prism(cut(*r, c), 0, z - g, k)
    b.prism(circle(-.6, 0, 3.2, 12), 60, 101.4 - g, s); out.append(b)
    g = 25; b = lot('The Grinnell, 800 Riverside Drive', 1063275); w, t, s = of('buff'); o = [(-47.6, 14), (22, 25), (30, -36)]; i = [(-11, 3), (9, 9.6), (13.6, -9)]
    for k in range(3): j = (k + 1) % 3; b.prism([o[k], o[j], i[j], i[k]], 0, 56.6 - g, w)
    for p in ([(-48.6, 12.2), (-46, 16), (-37, 16.4), (-38.6, 7.2)], [(13, 24.4), (22, 25.4), (23.8, 14.6), (14.4, 13.6)], [(20.6, -31), (28, -37), (32, -35), (29.4, -24.4), (22.6, -25)]):
        m = np.mean(p, 0); q = lambda f: [tuple(m + (np.array(v) - m) * f) for v in p]; b.prism(q(1.02), 28, 61.4 - g, w, False); b.loft([(61.4 - g, q(1.1)), (64.8 - g, q(.42))], solid(COPPER), s)
    out.append(b); return out


def sheds():
    out = []; g = 13.4; b = house('Ward Theatre, Westchester Avenue', 2023898, g, 'buff', [(-24, 7.4, 27.4, 18, 18.9), (-24, 18, -13, 24, 17), (-33, -19, -19, -13, 16.8), (-24, -13, -19, 7.4, 19.8), (18, -18.8, 27.6, 7.4, 22.6), (-19, -18.8, -15, 7.4, 22.9)], blind=True); w = of('buff')[2]
    vault(b, (-15, -18.8, 18, 7.8), [(13.3, 23.2), (11, 24.5), (6, 26.6), (0, 28.1)], g, w, SLATE); out.append(b)
    g = 4.3; b = lot('New York City Children\'s Center, Bronx campus', 2096959); w, t, s = of('brown'); b.prism(b.lot, 0, 4.1, w)
    for r in ((-41, 27, -11, 41), (-17, 53, 1, 60), (-30, 41, -5, 53), (15, 34, 40, 46), (11, 46, 35, 52), (23, 52, 28, 60), (49, 18, 71, 25), (57, 2, 67, 33), (-20, -61.6, -2.4, -41)): b.prism(box(*r), 0, 5.8, w)
    for r, z in (((-63, -35, -45, -6), (6.6, 10.8)), ((-20, -20, -6, -8), (5, 10)), ((22, 3, 32, 22), (6.4, 9.6))): pitch(b, r, *z, w, 'y', SLATE)
    sloped(b, [(-40, -41), (-20.4, -41), (-20.4, -10), (-40, -10)], [6.2, 11.6, 11.6, 6.2], w); b.prism(box(26, -14, 44, 2), 0, 7.1, w); out.append(b)
    out.append(house('1154 Oak Point Avenue', 2094466, 4, 'gray', hips=[((-15, -53, 15, 53), 16.8, 19.4, 6.6)], blind=True)); g = 3.6; b = house('175 Canal Street West', 2103141, g, 'gray', [(-36, 3, -9, 20, 10.3)], blind=True); w = of('gray')[2]
    sloped(b, [(-9, -27), (22, -27), (22, -12.6), (-9, -12.6)], [7.4, 7.4, 12.5, 12.5], w); sloped(b, [(-9, -12.6), (22, -12.6), (21.8, 2.6), (-9, 2.6)], [12.5, 12.5, 5.4, 5.4], w); pitch(b, (-9, 2.6, 21.4, 20.4), 5.4, 7.2, w, 'x', SLATE); out.append(b)
    return out


def buildings(): return shrines() + schools() + homes() + sheds()
