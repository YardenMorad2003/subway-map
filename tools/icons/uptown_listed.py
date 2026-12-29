"""Small landmarks from the city's own list, above 110th Street and in the Bronx, that were still plain boxes: country houses, village churches, a snuff mill, a gatehouse, the Hall of Fame, St. Luke's Hospital.

Heights are the city's laser scan of 2017 in metres above the sea, with the ground `g` taken off; outlines are the city's (uptown-lots.json). Windows, columns and the exact stone are by eye or a guess.
"""
import numpy as np

from kit import circle, rect
from uptown_campus import box, gable, hip, lot, solid
from uptown_kit import column, colonnade, dome
from uptown_landmarks import of
from uptown_quads import sloped
from uptown_roofs import house
from uptown_spires import SLATE, TILE, pitch, spire

COPPER = '7f9a86'


def ridged(b, quad, z, top, wall, roof=None):
    """A gabled wing on any four corners a, b, c, d: the ridge runs from the middle of a-d to the middle of b-c."""
    a, e, c, d = [np.array(p, float) for p in quad]; m, n = (a + d) / 2, (e + c) / 2; k = solid(roof) if roof else None; at = lambda p, h: (*p, h)
    b.prism(quad, 0, z, wall, False); one = lambda f: b.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[-1], f[0]))[2] > 0 else f[::-1], k)
    one([at(a, z), at(e, z), at(n, top), at(m, top)]); one([at(c, z), at(d, z), at(m, top), at(n, top)]); mid = (m + n) / 2
    for p, q, r in ((a, d, m), (e, c, n)): f = [at(p, z), at(q, z), at(r, top)]; u = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[:2]; b.face(f if u @ (r - mid) > 0 else f[::-1], wall)


def fan(b, line, z, apex, wall, roof=None):
    """An apse: walls along the line, counter-clockwise, and a roof that rises to one point."""
    for p, q in zip(line, line[1:]): b.face([(*p, 0), (*q, 0), (*q, z), (*p, z)], wall); b.face([(*p, z), (*q, z), apex], solid(roof) if roof else None)


def houses():
    """Country houses, a mill, a school."""
    out = []; H = house; g = 40.5; b = H('Wave Hill House', 2101020, g, 'gray', [(-4, -16, 8.4, 1.6, 55.2), (-2, -26, 6, -16, 51.1), (0, -33, 5, -26, 49)], [((-8, 8, 3.4, 24), 48.6, 53.2, 'y')], [((-10, .6, 7.4, 8.4), 50.8, 54, 0)]); w, t, s = of('gray')
    fan(b, [(3.4, 24), (1.8, 27), (-.6, 28.4), (-4, 28.4), (-6.4, 27), (-8, 24)], 8.1, (-2.3, 24, 12.7), w, SLATE); [b.prism(rect(x, y, 1.6, .9, 0), 14, 16.4, s) for x, y in ((-3, -13), (7.4, -13), (7.4, -1), (3, 22))]; out.append(b)
    g = 47; b = H('Greyston, the William E. Dodge House', 2086089, g, 'gray', [(-10, 5, 5, 9.4, 53)], [((-10, -11, -2.8, 6), 56.4, 61, 'y'), ((5, -7.4, 12, 9.4), 56.6, 61, 'y'), ((-13, -5, 0, 2), 55.6, 59.4, 'x')], [((-10, -7.4, 12, 5.4), 56.6, 61, 3.6), ((8.6, -8, 18.4, 2.2), 56.8, 60.6, 0)], roof='67625c'); w, t, s = of('gray')
    b.prism([(-17, -1), (-13, -4), (-13, -7), (-10, -7), (-10, 9.6), (-14, 9.6), (-17, 5)], 0, 5.4, w); [b.prism(rect(x, y, 1.6, 1, 0), 12, 16.4, s) for x, y in ((-1, 2.4), (3.4, -3), (13.6, -3), (-6.4, 1))]; out.append(b)
    g = 23.3; b = H('Sunnyslope', 2086641, g, 'gray', [(-9, 0, -6.6, 12, 27), (2, 2, 12, 6.4, 27.8)], [((-8, 3, -1, 12), 29.6, 33, 'y'), ((-9, -8, 9, 0), 33.6, 37.4, 'x'), ((.8, -11, 8.6, 6), 33.6, 37.2, 'y'), ((-7, -4, 0, 5), 33.4, 37, 'y')], roof='8c5344'); s = of('gray')[2]; [b.prism(rect(x, y, 1.3, .9, 0), 12, 15.6, s) for x, y in ((-3.6, 0), (4, -5))]; out.append(b)
    g = 13; b = H('Lorillard Snuff Mill', 2115604, g, 'gray', gables=[((-6, -17, 6, 17), 23.4, 27.4, 'y')]); out.append(b)
    g = 27.5; b = H('Hamilton Grange', 1089115, g, 'white', [(-9.4, -7, 9.2, 6.8, 28.4)], hips=[((-5.6, -7, 7, 6.8), 35.6, 37.2, 3)]); c = solid('d2cfc5')
    for r in ((-9.6, -7.2, -5.6, 7), (7, -7.2, 9.4, 6.6), (-2, 6.8, 3, 9.2), (-2, -9.4, 2.6, -7)): b.prism(box(*r), 3.9, 4.6, c)
    for x in (-9.2, 9): [column(b, x, y, .16, .9, 3.9, c, 5) for y in (-6.6, -2.2, 2.2, 6.2)]
    [b.prism(rect(x, y, 1.5, 1, 0), 8.6, 11.2, solid('93513f')) for x in (-2.7, 3.9) for y in (-3, 3)]; out.append(b)
    g = 15.4; b = lot('Dyckman Farmhouse', 1075616); w, t, s = of('gray'); roof = solid('6e5f52'); m = .2
    b.prism(box(-6.4, -4.6, 6.6, 8), 0, 4, w, False)
    for k in (-1, 1): p = [(m + k * d, z) for d, z in ((7.4, 3.8), (3.6, 6.8), (0, 9))]; [b.face([(x, -4.6, z), (x, 8, z), (u, 8, h), (u, -4.6, h)][::k], roof) for (x, z), (u, h) in zip(p, p[1:])]
    prof = [(m - 7.4, 3.8), (m + 7.4, 3.8), (m + 3.6, 6.8), (m, 9), (m - 3.6, 6.8)]; white = solid('cfccc2'); b.face([(x, -4.6, z) for x, z in prof], white); b.face([(x, 8, z) for x, z in prof][::-1], white); pitch(b, (-4, -10, 2, -4.6), 2.4, 5, w, 'y', '6e5f52'); [b.prism(rect(m, y, 1.4, .9, 0), 8, 10.4, solid('93513f')) for y in (-4, 7.4)]; out.append(b)
    g = 22.4; b = H('Public School 15, Eastchester', 2067131, g, 'red', gables=[((-7.2, 1, 7.6, 11), 30.2, 34.8, 'x'), ((-7, -11, 7.2, -2), 30.2, 34.8, 'x'), ((-3.4, -4, 3.8, 3), 30.2, 33.8, 'y'), ((-3, 5, 3.4, 11.3), 30.2, 34.4, 'y'), ((-3, -11.3, 3.4, -5), 30.2, 34.4, 'y')]); w, t, s = of('red'); spire(b, .2, -.6, 2.6, 13.4, 19, 'p', solid('cfc8b8'), t, t, solid(SLATE)); out.append(b)
    g = 9; b = H('Huntington Free Library', 2041853, g, 'red', [(-6, 11, 8.6, 17.4, 16.6), (3, 0, 5, 6, 14), (5, 12.4, 8, 15.8, 21.6)], [((-13.8, 4.6, -6, 16.8), 15.6, 20.4, 'y'), ((-6, 5, 9.4, 11), 15.4, 19.4, 'x')]); w = of('red')[0]; p = [(10, .6), (-3, 1.6), (-5, -23), (7.4, -24)]; q = [(5.6, -2.6), (.8, -2.3), (-.8, -19.4), (4, -19.7)]; b.prism(p, 0, 8.4, w, False); b.loft([(8.4, p[::-1]), (11.8, q[::-1])], solid(SLATE), None); out.append(b)
    return out


def churches():
    out = []; H = house; g = 51.3; b = H('Riverdale Presbyterian Church', 2087605, g, 'gray', [(-3, 12, 2.2, 16, 58.8), (4, -11, 9, -4.4, 61.2)], [((-4.6, -10, 4.8, 13.4), 58.2, 65.4, 'y'), ((0, -4.8, 11, 3.4), 58.6, 64.2, 'x')], roof='7d766d'); w, t, s = of('gray')
    sloped(b, [(-12, -6), (-4.6, -6), (-4.6, 4), (-12, 4)], [7.4, 10.4, 10.4, 7.4], w); fan(b, [(-4.4, -10), (-4, -11.6), (-2, -14), (2, -14), (4, -11.6), (4.6, -10)], 7.6, (.1, -10, 14), w, '7d766d'); spire(b, 6, 6.4, 3.2, 11.6, 18.6, 'p', w, t, s, solid('7d766d')); out.append(b)
    g = 50; b = H('Riverdale Presbyterian Church, parish house', 2098757, g, 'gray', gables=[((-5.4, -9, 7, 12), 57.6, 62, 'y'), ((-5.6, 8.6, 7.2, 14), 57.6, 61.9, 'x'), ((-7, -12, 6.4, -6.4), 57.8, 61.9, 'x'), ((-7, -15, 0, -9), 56.2, 60.3, 'y')], roof='7d766d'); out.append(b)
    g = 32.5; b = H('Bedford Park Congregational Church', 2016972, g, 'gray', gables=[((-10, -7, 10, 6.4), 36.6, 41.7, 'x')], roof='6a625a'); w, t, s = of('gray'); k = solid('7d6a58')
    for x in (-3, 2): gable(b, (x - 1.6, -7, x + 1.6, -1.4), 5.4, 8.4, k, 'y', solid('6a625a')); gable(b, (x - 1.6, 1.2, x + 1.6, 6.4), 5.4, 8.4, k, 'y', solid('6a625a'))
    spire(b, -7, -4.8, 4, 9.4, 13.6, 'p', w, t, s, solid('6a625a')); out.append(b)
    g = 37.5; b = H('Highbridge Community Church', 2092387, g, 'gray', [(9.6, -4, 14, 9, 41.5)], [((-12, -7, 8.6, 7.6), 42.4, 48.8, 'x')], high=True); w, t, s = of('gray', True); fan(b, [(6, -9), (8.4, -9), (10, -7.6), (10, 8.4), (6, 9)], 6, (6.4, .3, 11), w, SLATE); spire(b, -9.1, -8.4, 5.4, 16.8, 20.6, 'p', w, t, s, solid(SLATE)); spire(b, 4.4, -.4, 1.2, 12, 16, 'p', s, s, s, solid(SLATE)); out.append(b)
    g = 8.6; b = H('Mount Morris Ascension Presbyterian Church', 1053368, g, 'gray', [(-15, -5, 15, 15, 24.1), (-11, -15, 15, -5, 23.4), (-15, -15, -10, -12, 27)], hips=[((-5, -10, 5, -4.4), 23.6, 25.4, 0)], high=True); w, t, s = of('gray', True); copper = solid(COPPER)
    b.prism(rect(.9, 5, 10, 10, 0), 15, 17.6, s); b.prism(circle(.9, 5, 4.5, 16), 17.4, 19, s); dome(b, .9, 5, 4.4, 19, 25.4, copper, 16, 5); b.prism(circle(.9, 5, .7, 6), 25.2, 27, copper); out.append(b)
    g = 11.7; b = lot("Saint Mark's Methodist Church", 1060904); w, t, s = of('gray', True); ridged(b, [(-8.8, 14), (-10, 28.2), (10, 26.6), (8.7, 14)], 14.8, 18.8, w); ridged(b, [(-6, -19), (-8, 1), (7.8, 1), (6, -19)], 14.4, 18.5, w); ridged(b, [(-4.8, -31), (-6, -19), (6, -19), (5.2, -31)], 11.6, 15.6, w); fan(b, [(-4.8, -31), (-3.4, -33.6), (3.4, -33.4), (5.2, -31)], 11.6, (.2, -31, 15.6), w)
    p = [(-8.6, 1), (8.2, 1), (8.9, 14), (-9.2, 14)]; b.prism(p, 0, 23.4, w); [spire(b, x * .96, y + (.8 if y < 5 else -.8), 1.8, 24.4, 26.6, 'p', s, s, s, s) for x, y in p]; out.append(b)
    g = 31.7; b = H('Convent Avenue Baptist Church', 1060948, g, 'gray', [(6.8, -18.6, 16, -9, 40)], [((-16, -9, 13.4, 12.6), 44.6, 50.4, 'x')], high=True); w, t, s = of('gray', True); spire(b, -13, 9.8, 6, 21, 23.4, 'n', w, t, s, solid(SLATE))
    for x in (-7, -.6, 5.8): gable(b, (x - 2.2, 6, x + 2.2, 12.9), 13, 17, w, 'y', None); gable(b, (x - 2.2, -9.3, x + 2.2, -3), 13, 17, w, 'y', None)
    out.append(b); g = 16.6; b = H('Saint James Presbyterian Church', 1081816, g, 'lime', [(-15, 5.6, 14, 9, 26), (-15, -9, 14, -5.6, 26.2)], [((-15, -5.6, 13, 5.6), 28, 34, 'x')], high=True); w, t, s = of('lime', True); fan(b, [(13, -5.6), (17, -2), (17, 2), (13, 5.6)], 11.4, (11.4, 0, 17.4), w, SLATE); spire(b, 12.4, -7, 4.2, 25, 34.6, 's', w, t, s, s); out.append(b)
    g = 26.5; b = H('Trinity Episcopal Church of Morrisania', 2004541, g, 'red', [(-9, -1, -5, 20, 34.7), (5, -5, 7, 20, 34.9)], [((-5, -5, 5, 20), 37.6, 42.8, 'y'), ((-12, -16, 15, -5), 34.6, 37, 'x')], high=True); out.append(b)
    g = 9.5; b = H('Third Baptist Church, Alexander Avenue', 2000639, g, 'buff', [(6, -13, 14.6, -4, 17.1)], [((-14, -10.6, 13, 11.6), 21.6, 26.4, 'x'), ((-13.95, -10.55, 12.95, 11.55), 21.6, 26.4, 'y')], high=True); w, t, s = of('buff', True); spire(b, -10.6, 8.4, 5.2, 20.6, 24.4, 'n', w, t, s, s); out.append(b)
    g = 8.7; out.append(H('Mount Olive Fire Baptized Holiness Church', 1059200, g, 'brown', [(-7, -14, 7, -4.6, 17.5), (-5, -12, 0, -6, 20)], [((-6.4, -4.6, 6.4, 15), 17.2, 23.4, 'y')], high=True))
    g = 15.9; b = lot("Saint Margaret's Church, Longwood", 2005412); w, t, s = of('buff', True); ridged(b, [(-23, 10), (1, 15.2), (3.6, 3.4), (-20, -2)], 6.9, 12.6, w); b.prism([(3.4, 3.4), (-2.4, 2), (-2, -4), (-3, -9), (21, -16), (24, -9), (23, -7), (5.4, 0)], 0, 8, of('buff')[0]); b.prism(circle(-20, -.8, 2.5, 10), 0, 12.4, s); out.append(b)
    g = 7; b = H('Mount Olivet Baptist Church, the old Temple Israel', 1057632, g, 'lime', [(-15, -14, 13, 13, 25.6), (-11, -9, 10, 9, 26.6), (-15, 13, -10, 16, 13.7), (9, 13, 15, 16, 13.7)], high=True); w, t, s = of('lime', True)
    b.prism([(13, -14), (15.4, -14), (15.4, 13), (13, 13)], 14.6, 18.8, s, floor=s); b.prism([(13, -14), (15.4, -14), (15.4, 13), (13, 13)], 0, 1.6, s); [b.prism(box(13, y, 15.4, y + 4.4), 1.6, 14.6, s) for y in (-14, 8.6)]; colonnade(b, (14.6, -7), (14.6, 6), 4, .75, 1.6, 14.6, s); out.append(b); return out


def civic():
    """Hospitals, homes, a gatehouse, libraries and halls."""
    out = []; H = house; g = 45.5; b = H('Messiah Home for Children', 2094551, g, 'red', [(-15, -15, -2, 9, 51), (12.4, -2.4, 16, 4, 68.8)], [((-2, -27, 13.6, 28), 59.2, 67.8, 'y'), ((-15, 17.6, 5, 26), 60.4, 64.8, 'x'), ((-15, -25, 5, -15), 60.2, 64, 'x'), ((5, 19, 14.4, 27), 59.2, 65, 'x'), ((5, -26, 14.4, -18), 59.2, 65, 'x'), ((5, 7.4, 14, 13), 59.2, 63.4, 'x'), ((5, -11.6, 14, -6), 59.2, 63.4, 'x')]); out.append(b)
    g = 38; b = H('Croton Aqueduct Gatehouse, 135th Street', 1086181, g, 'gray', [(-11, -12, 9, -7.4, 40)], hips=[((-11, -7.4, 14, 7.8), 45.8, 49.6, 0)]); w, t, s = of('gray'); r = '726e68'
    fan(b, [(-11, 7), (-17, 7), (-21, 3), (-21, -2), (-17, -6), (-11, -6)], 5.4, (-11, .5, 7.9), w); b.prism(circle(14.4, 6.6, 6, 8, 22.5), 0, 3, w); b.prism(circle(14.4, 6.6, 4.4, 8, 22.5), 3, 13.4, w); b.prism(circle(14.4, 6.6, 4.8, 8, 22.5), 13.4, 14.4, s, floor=s); out.append(b)
    g = 38.6; b = H("Saint Luke's Hospital, Plant and Scrymser Pavilions", 1084029, g, 'lime', [(-31, -14, -23, 10, 74.4), (19, -9, 27, 8, 69.4), (-7, -20, 8, -13, 65.6), (-23, -14, 19, 10, 40), (-5, -7, 8, 7, 47.6)]); w, t, s = of('lime')
    for r, c in (((-31, -30.6, -7, -14), TILE), ((8, -31, 31.4, -8), TILE), ((-31, 9.4, -7, 31), COPPER), ((8, 7, 31.4, 31), SLATE)):
        x0, y0, x1, y1 = r; b.prism(box(*r), 0, 65.4 - g, w, False); b.prism(box(x0 - .5, y0 - .5, x1 + .5, y1 + .5), 65.2 - g, 66 - g, s); hip(b, r, 66 - g, 74.4 - g, solid(c), 6); [b.prism(rect(x, y, 1.6, 2.6, 0), 33, 39.4, s) for x in (x0 + 5, x1 - 5) for y in (y0 + 5, y1 - 5)]
        for x in np.linspace(x0 + 5, x1 - 5, 3): gable(b, (x - 1.5, y0 + .2, x + 1.5, y0 + 5), 30.4, 33, s, 'y', solid(c))
    out.append(b); g = 38; b = H('Leake and Watts Orphan Asylum', 1089329, g, 'red', [(-22, -11, -12, 10, 46.8), (-12, -5, -1, 5, 46.8)], [((-1.4, -14, 18, 14), 53, 56.1, 'y')]); w, t, s = of('lime'); b.prism(box(1.4, -17.4, 15.4, -14), 13, 15, s, floor=s); gable(b, (1.4, -17.4, 15.4, -13), 15, 17.6, s, 'y', None); b.prism(box(1.4, -17.4, 15.4, -14), 0, 1.4, s); colonnade(b, (2.4, -16.8), (14.4, -16.8), 6, .6, 1.4, 13, s); out.append(b)
    g = 34.3; b = H("Saint Faith's House", 1082828, g, 'red', [(5, 4, 10, 10, 47.6), (17.6, -9, 20, -2, 43), (-10, -9, -6, -6, 40.8)], [((-14, -7, 10, 5.2), 45, 50.6, 'x'), ((-20, -7, -12.8, 10), 47, 51.6, 'y'), ((9, -10, 18, 10), 46.4, 51.4, 'y')]); w, t, s = of('red'); [gable(b, (x - 1.2, -6.8, x + 1.2, -1.6), 11.6, 14.4, t, 'y', solid(SLATE)) for x in (-10.6, -6, -1.4, 3.2)]; out.append(b)
    g = 52; b = H('Hall of Philosophy and the Hall of Fame for Great Americans', 2100244, g, 'buff', hips=[((3, -12, 20, 17), 66.2, 70, 0)]); w, t, s = of('lime'); outer = [(18, 37), (8, 35), (2, 30), (-1, 21), (-1, 6), (-13, 6), (-12, -13), (-23, -17), (-32, -23), (-38, -32), (-40, -43)]; inner = [(18, 32.6), (12, 32), (7, 29), (3.6, 23), (3, 17), (-1, 0), (-7.6, 0), (-7, -18), (-16, -19), (-25, -24), (-32, -32), (-35, -43)]
    p = outer + inner[::-1]; b.prism(p, 0, .7, s); b.prism(p, 4.6, 5.4, s, floor=s)
    for l in (outer, inner):
        l = np.array(l, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(l, axis=0).T))]; c = np.mean([np.mean(outer, 0), np.mean(inner, 0)], 0)
        for u in np.arange(1, d[-1], 4): column(b, *[np.interp(u, d, l[:, k]) for k in (0, 1)], .32, .7, 4.6, s, 5)
    out.append(b); g = 25.3; b = H('American Academy of Arts and Letters', 1063246, g, 'lime', [(-15, -30, 15, 29, 32), (-15, -9, 15, 9, 38)], hips=[((-13, -30.8, 13, -9), 45.8, 49.2, 0), ((-13, 9, 13, 29.4), 45.8, 49.8, 0)], high=True); out.append(b)
    g = 20.1; out.append(H('Administration Building, Bronx Zoo', 2116678, g, 'lime', hips=[((-7, -14, 10, 14), 26.9, 29.2, 6), ((-11, -10, 6, 10), 26.9, 29.1, 6)]))
    g = 8.9; out.append(H('Fire Alarm Telegraph Bureau, the Bronx', 2101003, g, 'buff', [(-7, 15, -1, 20, 15.6)], hips=[((-12, -14, 12, -2), 17.7, 20.3, 0), ((-6, -13, 7, 16.4), 17.5, 20.3, 0)]))
    g = 7.1; b = lot('Jackie Robinson Pool, bathhouse', 1084164); w, t, s = of('red'); b.prism([(-7, -56), (6, -56), (6, 57), (-7, 57)], 0, 8.9, w); [b.prism(circle(x, y, r, 14), 0, z, s) for x, y, r, z in ((5.4, -52.4, 3.8, 12.3), (5.4, 53, 3.8, 12.3), (5, -11.6, 4.3, 13.1), (5.4, 6, 3.6, 12.8))]; [b.prism(circle(6, y, 1.4, 8), 0, 9.6, s) for y in (*range(-44, -18, 8), *range(14, 48, 8))]; out.append(b)
    g = 2.8; b = H('Bronx Grit Chamber', 2117311, g, 'buff', [(-15, -23, 15, 23, 17.7)], high=True); s = of('buff')[2]; b.prism(b.lot, 14.6, 15.5, s, floor=s); hip(b, (-4, -15, 4, 7), 14.9, 18, solid('8a969a')); out.append(b); return out


def buildings(): return houses() + churches() + civic()
