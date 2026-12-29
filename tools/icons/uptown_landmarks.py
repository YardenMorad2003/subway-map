"""Landmarks of Harlem, Washington Heights and the Bronx, second helping: churches, bathhouses, libraries, police stations, theaters, the Coops on Allerton Avenue.

Outlines are the city's (uptown-lots.json), heights come from its laser scan of 2017. Six kinds of stone and brick serve them all; colors, windows and ornament are by eye."""
import numpy as np

from kit import circle, rect
from uptown_campus import box, dull, gable, gothic, hip, look, lot, pinnacled, solid
from uptown_large import boxes
from uptown_quads import sloped
from uptown_spires import SLATE, TILE, pitch, spire

KINDS = dict(gray=('948e83', 'b9b2a5'), brown=('8c6a56', 'b59b83'), buff=('b59c78', 'cfc3a8'), red=('93513f', 'c6b094'), lime=('bdb5a4', 'cfc8b8'), white=('d2cfc5', 'dcd9d0'))


def of(kind, high=False): return gothic(f'{kind} {"church" if high else "house"}', *KINDS[kind], *((4.4, 9., (.3, .7), (.16, .84)) if high else (3.2, 4., (.26, .74), (.2, .8))))


def parts(name, bin_, kind, low=(), wings=(), towers=(), roof=SLATE, high=True):
    b = lot(name, bin_); w, t, s = of(kind, high)
    for *r, h in low: boxes(b, w, (*r[:4], 0, h))
    for r, z, top, along in wings: pitch(b, r, z, top, w, along, roof)
    for q in towers: spire(b, *q, w, t, s, solid(roof))
    return b


def churches():
    P = parts; out = [
        P('All Saints Church, East 129th Street', 1091727, 'brown', [(-12, -21, -6, 5, 16), (6, -21, 10.4, 5, 17)], [((-6, -21, 6, 22), 24.2, 31.5, 'y'), ((-13.4, 6, 13.4, 13.4), 26, 31.5, 'x')], [(8.8, 17.2, 6.4, 48.6, 52, 'n')]),
        P('Holyrood Episcopal Church', 1064262, 'gray', [(-23, 5, 13, 11, 10.8), (-25, -8.4, 0, -4.4, 11), (0, -11, 26, -4.4, 8.6), (13, -4.4, 26, 6, 8.6)], [((-24, -4.8, 18, 5.4), 13.4, 20, 'x'), ((8, -8, 13, 10.6), 12.4, 16.2, 'y')], [(-24, -6, 3, 17, 23, 'n'), (-24, 6.6, 3, 17, 23, 'n')]),
        P('Church of St. Joseph of the Holy Family', 1059551, 'gray', [(-9.4, 1, -5, 17, 8.6), (-2.6, 16, 4.6, 19, 12)], [((-5.2, -21, 7.4, 9.4), 10.2, 12.6, 'y'), ((-7, 9.4, 8.6, 17.4), 13, 15.8, 'x')], [(1.4, -19.6, 3.4, 17, 21.4, 'p')]),
        P("St. Peter's Church, Westchester Square", 2027258, 'gray', [(-17, 4, -4, 6.6, 9.8), (-17, -7.6, -4, -4, 9.8), (5, -11.4, 18, 11, 9.4), (6, -15, 10, -11, 11)], [((-21, -4.2, 12.4, 4.6), 13.4, 19.2, 'x'), ((-3.4, -9.8, 4.6, 12), 13.4, 19.2, 'y')], [(-19.2, 8.2, 4.8, 25, 41, 's')]),
        P("St. James' Church, Jerome Avenue", 2014129, 'gray', [(-15, -17, -11, -13.6, 14)], [((-16, -14, 12, -1), 11.4, 19, 'x'), ((-2.6, -17.4, 6, -8), 11, 15.9, 'y'), ((-.8, -1, 10.6, 22), 10.6, 15.6, 'y'), ((-2, 9, 12, 17), 10.6, 15.6, 'x')], ()),
        P("St. Ann's Church, Morrisania", 2000081, 'gray', (), [((-20, -23, -7, 9.4), 9.2, 11.4, 'y'), ((-24, -7.4, -4.4, 5), 9.2, 11.2, 'x')], ()),
        P('Christ Church, Riverdale', 2084600, 'gray', [(-14, -7, -10, -4.4, 6.4)], [((-14, -4.4, 11, 5), 8.2, 12, 'x'), ((-3.2, -9, 8.8, 9.2), 7.4, 12.2, 'y')], ()),
        P('Tremont Baptist Church', 2007587, 'gray', [(-13, -10, -10, -4, 9.2)], [((-10, -10, 10, 7.4), 13, 20.6, 'y')], [(10.6, -7, 5.4, 24.4, 26.6, 'n')])]
    b = out[0]; [boxes(b, of('brown', True)[1], (x - .5, -21.8, x + .5, -20.8, 0, 26)) for x in (-6, 6)]
    b = out[3]; b.prism(circle(12.4, 0, 4.4, 10), 0, 13.4, of('gray', True)[0], False); b.loft([(13.4, circle(12.4, 0, 4.6, 10)), (19, circle(12.4, 0, .1, 10))], solid(SLATE))
    b = out[5]; w, t, s = of('gray', True); b.prism([(-5, 1), (33, -2), (34, 11), (8, 13), (-5, 12)], 0, 9.2, w, False); b.face([(-5, 0, 9.2), (33.6, -2.6, 9.2), (33.8, 4.4, 11.8), (-7, 6.6, 11.8)], None); b.face([(-7, 6.6, 11.8), (33.8, 4.4, 11.8), (34.2, 11.6, 9.2), (-5, 13, 9.2)], None); b.face([(33.4, -2.4, 9.2), (34, 11.4, 9.2), (33.7, 4.4, 11.8)], s); v = of('white')[2]; b.prism(rect(-13.5, -20.6, 3.2, 3.2, 0), 9, 16.4, v, v); b.loft([(16.4, circle(-13.5, -20.6, 1.7, 8, 22.5)), (24, circle(-13.5, -20.6, .05, 8, 22.5))], solid(SLATE))
    b = out[6]; boxes(b, of('gray', True)[2], (-14.2, -1.6, -12.8, 1.8, 0, 15.4)); gable(b, (-14.4, -1.9, -12.6, 2.1), 15.4, 18, of('gray', True)[2], 'x', solid(SLATE)); b.loft([(12, rect(2.8, 0, 1.6, 1.6, 0)), (17, rect(2.8, 0, .1, .1, 0))], solid('8fa89d'))
    b = out[7]; b.prism([(-10, 7), (10, 7), (4, 12.4), (-4, 12.8)], 0, 13, of('gray', True)[0], False); b.loft([(13, [(-10.4, 7), (10.4, 7), (4.4, 12.8), (-4.4, 13.2)]), (20.4, [(-.3, 6.8), (.3, 6.8), (.2, 7), (-.2, 7)])], solid(SLATE))
    b = lot('Fort Washington Presbyterian Church', 1063531); w, t, s = of('red', True); v = of('white')[2]; b.prism(box(-15, -15, 14.4, 7), 0, 12.4, w, False); gable(b, (-15.4, -14.6, 14.8, 7.4), 12.4, 14.6, s, 'x', None); boxes(b, w, (-10, 7, 13, 15.4, 0, 12)); x, y = -11.4, -4.6; b.prism(rect(x, y, 5.2, 5.2, 0), 0, 19, w, v); boxes(b, v, (x - 2.9, y - 2.9, x + 2.9, y + 2.9, 18.2, 19)); b.prism(rect(x, y, 4.2, 4.2, 0), 19, 24, of('white', True)[0], v); b.prism(circle(x, y, 1.9, 8, 22.5), 24, 28.6, v, v); b.prism(circle(x, y, 1.4, 8, 22.5), 28.6, 31.4, v, v); b.loft([(31.4, circle(x, y, 1.5, 8, 22.5)), (38.6, circle(x, y, .05, 8, 22.5))], v)
    boxes(b, v, (-17.4, -11, -16.6, 1.8, 10.8, 12.6)); [b.prism(circle(-17, q, .5, 8), 0, 10.8, v, False) for q in (-10, -6.4, -2.8, .8)]; b.face([(-17.4, 2, 12.6), (-17.4, -11.2, 12.6), (-17.4, -4.6, 15.4)], v); b.face([(-15, -11.2, 12.6), (-17.4, -11.2, 12.6), (-17.4, -4.6, 15.4), (-15, -4.6, 15.4)][::-1], None); b.face([(-17.4, 2, 12.6), (-15, 2, 12.6), (-15, -4.6, 15.4), (-17.4, -4.6, 15.4)][::-1], None); out.append(b); return out


def civic():
    out = []; w, t, s = of('white'); b = lot('Morris-Jumel Mansion', 1084189); sl = solid(SLATE); b.prism(box(-9, -9, 8, 4), 0, 8.4, w, False); hip(b, (-9.6, -9.6, 8.6, 4.6), 8.4, 11.2, None, 5.4); gable(b, (-5.2, -11.6, 5.2, -4), 8.4, 11.2, t, 'y', None); boxes(b, t, (-5, -11.3, 5, -10.4, 7.6, 8.4), (-5, -11.3, 5, -9, 0, .9)); [b.prism(circle(x, -10.8, .42, 8), .9, 7.6, t, False) for x in (-4.5, -1.6, 1.6, 4.5)]; o = circle(0, 9.6, 5, 8, 22.5); b.prism(o, 0, 8.4, w, False); b.loft([(8.4, circle(0, 9.6, 5.5, 8, 22.5)), (11, circle(0, 9.6, 1.4, 8, 22.5))], None, None); boxes(b, w, (-2, 3.6, 2, 6, 0, 7.6)); boxes(b, solid(dull('8d5c49')), (-6, -4, -4.8, -2.4, 9, 13), (4.6, -4, 5.8, -2.4, 9, 13)); out.append(b)
    w, t, s = of('gray'); b = lot('Bartow-Pell Mansion', 2097423)
    for r, z, top in (((-7, -9, 7, 10), 11.4, 13.9), ((-5, 10, 5, 22), 8.2, 9.6), ((-4, -21, 6, -9), 6.8, 8.2)): b.prism(box(*r), 0, z, w, False); hip(b, (r[0] - .5, r[1] - .5, r[2] + .5, r[3] + .5), z, top, None)
    boxes(b, s, (-3, 6.4, -1.8, 8, 12, 15.4), (1.8, -7, 3, -5.4, 12, 15.4)); out.append(b)
    w, t, s = of('red'); W = of('red', True)[0]; ti = solid(TILE); b = lot('32nd Police Precinct Station House (former)', 1075506); boxes(b, w, (-16, -8, -7, 7, 0, 11)); b.prism(box(-4, -8, 15, 7), 0, 14.4, w, False); hip(b, (-4.4, -8.4, 15.4, 7.4), 14.4, 18.4, sl, 1.4); boxes(b, t, (-4.5, -8.5, 15.5, -7.8, 13.6, 14.4), (14.8, -8.5, 15.5, 7.5, 13.6, 14.4), (-4.5, 6.8, 15.5, 7.5, 13.6, 14.4), *[(x - .8, 6.6, x + .8, 7.8, 14.6, 17.2) for x in (-2, 1.4, 9.4, 13)], *[(14.4, y - .8, 15.6, y + .8, 14.6, 17.2) for y in (-5, -.4, 4)]); boxes(b, W, (3.2, 6, 7.6, 7.8, 0, 19.4)); hip(b, (3, 5.8, 7.8, 8), 19.4, 21.6, sl); out.append(b)
    b = lot('41st Police Precinct Station House ("Fort Apache")', 2005802); w, t, s = of('lime'); b.prism(box(-15, -14, 1, 14), 0, 16.8, w, False); hip(b, (-15.8, -14.8, 1.8, 14.8), 16.8, 19.6, None, 6.4); boxes(b, w, (1, 3, 15, 13.4, 0, 19.6), (1, -13.6, 15, -3, 0, 19.6), (0, -5, 11, 5, 0, 19.6)); boxes(b, solid('9b9d99'), (-1.4, -5, 8.4, 5, 19.6, 23.4)); boxes(b, t, (-15.5, -14.5, -14.6, 14.5, 15, 16.8), (-15.3, -14.3, -14.8, 14.3, 4.6, 5.3), (-16, -2.6, -14.8, 2.6, 0, 5.4)); out.append(b)
    b = lot('Kingsbridge Heights Community Center (old 50th Precinct)', 2015788); w, t, s = of('buff'); b.prism([(-18, -5), (9, -5), (19, -5), (19, 8), (17.4, 11.4), (14, 13), (-18, 13)], 0, 14.6, w); boxes(b, w, (9, -15, 19, -5, 0, 14.6), (-18, -19, -9, -5, 0, 9.9)); boxes(b, t, (-18.4, 12.6, 13.6, 13.6, 12.8, 14.2), (18.6, -15.4, 19.6, 7.6, 12.8, 14.2), (-9, -4, -2, 2.4, 14.6, 16)); out.append(b)
    w, t, s = of('red'); b = lot('Crotona Park Bath House', 2114529); boxes(b, W, (-28, -15, 27, 15, 0, 7.9), (-28, -15, -16, 17, 0, 7.9), (14, -15, 27, 17.6, 0, 7.9), (27, -15, 32, 17, 0, 5.7), (-33, -9, -28, 11, 0, 7.4), (-32, -24, -25.6, -15, 0, 4)); hip(b, (-28, -10.6, -18.6, 10.6), 7.9, 10, ti); boxes(b, s, (-32, -8.8, -27.6, -4.4, 0, 14), (-32, 4.4, -27.6, 8.8, 0, 14), (-31, -4.4, -28.6, 4.4, 0, 10.7)); boxes(b, t, (-32.4, -9.2, -27.2, -4, 13, 13.8), (-32.4, 4, -27.2, 9.2, 13, 13.8)); [boxes(b, s, (x - .9, y - .5, x + .9, y + .5, 0, 8.6)) for x in (-12, -6, 0, 6, 12) for y in (-15.4, 15.2)]; out.append(b)
    b = lot('Highbridge Play Center, bathhouse', 1085868); boxes(b, W, (-8, 8, 7.6, 43, 0, 11.4), (-8, -43, 7.6, -8, 0, 11.4), (-9, 43, 11, 51, 0, 9.4), (-8, -51, 12, -43, 0, 9.4)); b.prism([(11, 0), (10, 9), (-14, 9), (-16, 0), (-14, -9), (10, -9)], 0, 10.7, W); boxes(b, s, (-9.4, -7.4, 8.4, 7.4, 10.7, 14.2)); boxes(b, t, (-9.7, -7.7, 8.7, 7.7, 13, 13.7)); [boxes(b, s, (x - .5, y - .8, x + .5, y + .8, 0, 12.4)) for x in (-8.2, 7.8) for y in (*np.arange(12, 43, 6), *np.arange(-41, -9, 6))]; out.append(b)
    b = lot('Highbridge Play Center, stands', 1088667); sloped(b, [(-47, -4), (42, -5), (42, 4), (-47, 4)], [4.4, 4.4, 7, 7], s); boxes(b, s, (42, -5, 47, 4, 0, 7.8)); out.append(b)
    b = lot('Thomas Jefferson Play Center, bathhouse', 1085632); b.prism(b.lot, 0, 5.2, W); b.prism([(-26, 0), (-24.6, -8), (-10.6, -8), (-10.6, 8), (-24.6, 8)], 0, 6.6, s); boxes(b, t, (-25.4, -8.4, -24.2, -7.4, 0, 8.6), (-25.4, 7.4, -24.2, 8.4, 0, 8.6)); out.append(b)
    st = look('stucco', wall=dull('c9b592'), sill=dull('b7a27e'), glass='3b3a37', bay=3.4, floor=4.6, x=(.28, .72), y=(.2, .78), gloss=.4, vary=.5, deep=.4); cs = solid(dull('c9b592')); b = lot('New York, Westchester & Boston Railway building (East 180th Street)', 2120184); boxes(b, cs, (-9, -84, 0, -65, 0, 12.3), (-14, -65, 6, 12, 0, 14.2), (-14, 12, -8, 76, 0, 12.4), (-1, 12, 6, 76, 0, 12.3)); b.prism(box(6, 13, 26, 40), 0, 15, st, False); hip(b, (5.4, 12.4, 26.6, 40.6), 15, 18.8, ti)
    for y in (16, 37): b.prism(rect(27, y, 6, 6, 0), 0, 19.4, st, False); hip(b, (23.4, y - 3.6, 30.6, y + 3.6), 19.4, 22.4, ti)
    boxes(b, cs, (26, 19, 28.6, 34, 0, 10)); out.append(b)
    b = lot('Public School 11, Highbridge', 2003519); w, t, s = of('red'); b.prism([(1, -38), (18, -40), (20.8, 4), (2, 4)], 0, 15.9, w); b.prism([(-13, 3), (20.8, 4), (21.4, 17.4), (-12, 19)], 0, 17.2, w); b.prism([(14, 4), (20.8, 4), (24, 28), (16, 28)], 0, 19.6, w); b.prism([(9.6, 18), (16, 18), (20, 31.6), (10, 32)], 0, 14.8, w); b.prism([(-28, -10), (-11, -1), (-24, 23), (-41, 14)], 0, 18.5, w); boxes(b, w, (-9, -8, 1, 2, 0, 6)); boxes(b, t, (8, -41.4, 11, -38, 0, 17.4)); out.append(b); return out


def harlem():
    out = []; w, t, s = gothic('library', *KINDS['lime'], 4.2, 6.6, (.27, .73), (.16, .84))
    for name, bin_, x, f, eave, ridge, back in (('115th Street Library', 1055236, 7.5, 12, 21.6, 23.3, 18.9), ('Harlem Library, West 124th Street', 1053460, 7, 12, 21.4, 22.6, 17.6), ('Hamilton Grange Library', 1061938, 9, 15, 22.4, 23.6, 19.3)):
        b = lot(name, bin_); m = -3 if f > 12 else 0; b.prism(box(-x, -f, x, m), 0, eave, w, False); gable(b, (-x, -f - .7, x, m), eave, ridge, s, 'x', None); boxes(b, s, (-x, m, x, 9 if m else 12, 0, back)); boxes(b, t, (-x - .2, -f - .6, x + .2, -f + .2, eave - 1.2, eave), (-x - .1, -f - .3, x + .1, -f + .1, 6.8, 7.4)); m and boxes(b, s, (-x, 9, x, f, 0, 5.5)); out.append(b)
    b = lot('Claremont Theater', 1059751); b.prism(b.lot, 0, 16.6, w); boxes(b, s, (-13.4, -12.6, -7, -7.4, 16.6, 24), (7.4, -29.6, 13, -25, 16.6, 19.6)); boxes(b, t, (-14.4, -30.4, -13.6, 25, 14.6, 16), (-9, 29.6, 13.4, 30.6, 14.6, 16)); out.append(b)
    b = lot('Hamilton Theatre', 1081831); boxes(b, w, (-12, -16, 11, 15, 0, 17.4)); boxes(b, s, (5, -13.6, 9.8, -5, 17.4, 26)); boxes(b, t, (-12.8, -16.8, 11.4, -15.4, 15.6, 17), (-12.8, -16.8, -11.4, 15.4, 15.6, 17)); out.append(b)
    b = lot('Hamilton Theatre, auditorium', 1087801); q = of('red')[2]; boxes(b, q, (-21, -14, 10, 12, 0, 16.8), (10, -14, 21, 16, 0, 20.5), (-25, 6, -21, 12, 0, 6.8)); out.append(b)
    r = look('silk mill', wall=dull(KINDS['red'][0]), sill=dull('7d5a4a'), glass='3b4446', bay=3.3, floor=3.7, x=(.13, .87), y=(.24, .86), gloss=.5, vary=.6, deep=.3); q = of('red')[2]; b = lot('Joseph Loth & Company Silk Ribbon Mill', 1062155); boxes(b, r, (8, -30, 15, 31, 0, 15.3), (-16, -15, -3, 15, 0, 17.6)); gable(b, (-11, -15, -3, 15), 17.6, 19.5, q, 'y', None); b.prism([(-16, 31), (-16, 24), (2, 5), (8, 5), (8, 13), (-9, 31)], 0, 15.3, r); b.prism([(-16, -30), (-9, -30), (8, -12), (8, -4), (2, -4), (-16, -23)], 0, 15.3, r); b.prism([(-9, 31), (8, 13), (8, 31)], 0, 7.2, q); b.prism([(-9, -30), (8, -30), (8, -12)], 0, 7.2, q); boxes(b, q, (3.4, -4, 8.4, 5, 0, 17), (11, -2.6, 15.4, 2.6, 15.3, 19)); out.append(b)
    b = lot('Jackie Robinson Youth Center (old Harlem YMCA)', 1058264); w, t, s = of('red'); boxes(b, w, (-12, -13, 11.4, -6, 0, 22.6), (-9, -6, 6, 7, 0, 22.6), (6, 1, 11, 7, 0, 22.6), (-12, 7, 11.4, 13, 0, 22.6)); boxes(b, t, (-12.3, -13.5, 11.7, -12.8, 20.6, 21.8), (-12.2, -13.4, 11.6, -12.8, 7.4, 8)); boxes(b, s, (6.4, -10, 11, -4, 22.6, 27)); out.append(b)
    b = lot('The Beaumont, 730 Riverside Drive', 1062447); w, t, s = of('buff'); b.prism(b.lot, 0, 39, w); boxes(b, s, (-2, -3, 4.4, 8, 39, 42)); b.prism(circle(9.6, 9.6, 1.9, 10), 40.4, 45, solid('7a6048'), None); b.loft([(45, circle(9.6, 9.6, 2, 10)), (46.8, circle(9.6, 9.6, .1, 10))], solid('6b5a49')); out.append(b); return out


def bronx():
    """The garden's laboratories, and the Coops: ten houses that garment workers built for themselves in 1927 and 1929."""
    out = []; w, t, s = of('lime'); m = solid('9b9d99'); b = lot('International Plant Science Center, New York Botanical Garden', 2113265); boxes(b, w, (-13, -32, -1, 27, 0, 22.7), (-1, -22, 12.6, 27, 0, 22.7)); boxes(b, m, (7, -17, 12, -9, 22.7, 26.4), (6.4, -9, 7, 7, 22.7, 24.4)); out.append(b)
    b = lot('Pfizer Plant Research Laboratory, New York Botanical Garden', 2113264); boxes(b, w, (-38, -10, -25, 8, 0, 18.3), (-25, -4, -17, 8, 0, 18.3), (-17, -10, 39, 8, 0, 18.3), (-34, 8, -19, 13, 0, 8.8)); boxes(b, m, (1.4, .8, 29, 6.8, 18.3, 22.4), (-28.4, -7, -23.6, 7.4, 18.3, 21.6), (20, -7.4, 26.4, .8, 18.3, 22.4), (-17, 1, 0, 6, 18.3, 20)); out.append(b)
    b = lot('Laboratory, New York Botanical Garden', 2113267); w, t, s = of('red'); boxes(b, w, (-11, -17, 11, 20, 0, 12.9), (-2, -26, 6, -17, 0, 12.9)); boxes(b, m, (-7.6, 4.8, 8, 12.4, 12.9, 17), (-7, 12.4, 0, 17, 12.9, 15.8), (-1.4, -25, 3.2, -11, 12.9, 15.8)); out.append(b)
    c = look('coops', wall=dull('9b5f49'), sill=dull('84503f'), glass='34393b', bay=2.9, floor=2.95, x=(.24, .76), y=(.26, .8), gloss=.5, vary=.7, deep=.25)
    for n, (bin_, h) in enumerate(((2093450, 17.9), (2093455, 17.9), (2093451, 17.9), (2093456, 17.9), (2093461, 19.4), (2093458, 19.1), (2093459, 19.1), (2093463, 19.5), (2093462, 19.4), (2093460, 19.4)), 1):
        b = lot(f'The Coops, Allerton Avenue, house {n}', bin_); b.prism(b.lot, 0, h, c); out.append(b)
    return out


def mount_saint_vincent():
    """The motherhouse above the Hudson. Not in buildings(): it stands at y = 20,393 m, and test/data.test.mjs lets drawn buildings go no further north than 20,000."""
    w, t, s = of('red'); sl = solid(SLATE); gr = solid('8fa89d')
    b = lot('Mount Saint Vincent, Administration Building', 2098638); pitch(b, (-19.6, -40.6, 2.6, 39), 20.8, 24.5, w, 'y', SLATE); pitch(b, (-17, 39, -.4, 79.6), 21, 24, w, 'y', SLATE); pitch(b, (-5.2, -65.6, 30, -46.4), 21.8, 27, of('red', True)[0], 'x', SLATE)
    for y in (12.6, -13): b.prism(box(-21.2, y - 6.4, 2.8, y + 6.4), 0, 20.8, w, False); gable(b, (-21.2, y - 6.4, 2.8, y + 6.4), 20.8, 25.2, s, 'x', None)
    for x0, y, z in [(-17.8, y, 24) for y in (48.6, 54, 71, 76)] + [(-20.4, y, 24) for y in (-35, -30.6, -25, 27.6, 33.6)]: gable(b, (x0, y - 1.2, x0 + 7, y + 1.2), 22.2, 24, s, 'x', sl); boxes(b, s, (x0 + .8, y - 1, x0 + 6, y + 1, 21, 22.2))
    pitch(b, (2, -8, 25, 7), 15.6, 18.6, w, 'x', SLATE); pitch(b, (23.4, -15.6, 33.6, 14), 16.6, 20.6, w, 'y', SLATE); b.prism(circle(28.4, -.8, 3.6, 8), 18, 22.2, s, False); b.loft([(22.2, circle(28.4, -.8, 4, 8)), (25, circle(28.4, -.8, .1, 8))], gr)
    spire(b, -18.8, -.6, 6.4, 40.2, 49.4, 'p', w, t, s, gr); boxes(b, t, (-29.6, -6.6, -21, 5.6, 0, 10)); boxes(b, w, (1, 37.4, 10.4, 49.6, 0, 7.8)); return b


def star():
    """A home for the old whose eight wings leave a domed middle like spokes."""
    b = lot("Home of the Daughters of Jacob (Triboro Center)", 2002297); w, t, s = of('red'); g = solid('6f9184')
    b.prism([(30, 30), (30, -19), (27, -28), (22, -28), (16, -32), (8, -35), (-7, -35), (-15, -33), (-21, -29), (-26, -29), (-27, -16), (-30, -13), (-31, 29), (-15, 34), (14, 34)], 0, 6.2, w)
    boxes(b, w, (-30.3, -3.3, 29.4, 3.3, 0, 24.3), (-4, 3.3, 3.6, 30, 0, 24.3), (-3.7, -30.6, 4, -3.3, 0, 24.3))
    for x, y in ((22.4, 22.8), (-22.4, 21.6), (-21.6, -21.6), (21.6, -21.6)):
        l = np.hypot(x, y); u = np.array((x, y)) / l; v = np.array((-u[1], u[0])) * 3.3; b.prism([tuple(u * 4 - v), tuple(u * l - v), tuple(u * l + v), tuple(u * 4 + v)], 0, 24.3, w)
    b.prism(circle(0, 0, 10.8, 8, 22.5), 0, 24.4, w); boxes(b, t, (-3.9, -34.6, 4.2, -30.2, 0, 26), (-4.3, -37.4, 4.6, -34.6, 0, 7)); b.prism(circle(.4, .6, 4.2, 8, 22.5), 24.4, 33, t, False); b.loft([(33, circle(.4, .6, 4.5, 12)), (36.6, circle(.4, .6, 3.8, 12)), (39.2, circle(.4, .6, 2, 12)), (40.2, circle(.4, .6, .7, 12)), (41.6, circle(.4, .6, .1, 12))], g); return b


def buildings(): return churches() + civic() + harlem() + bronx() + [star()]
