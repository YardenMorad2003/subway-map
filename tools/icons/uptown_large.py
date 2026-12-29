"""Large buildings of the Bronx and of upper Manhattan that show from the air by their plan: schools, post office, hotel, theatre, fort, beach pavilion, university halls of the sixties.

Outlines are the city's (uptown-lots.json), heights and steps come from the city's laser scan of 2017, walls and windows are by eye."""
import numpy as np

from kit import circle
from uptown_campus import box, dull, gable, gothic, hip, inset, look, lot, pinnacled, range_, solid


def boxes(b, look_, *R):
    """Plain blocks, each (x0, y0, x1, y1, foot, top)."""
    for x0, y0, x1, y1, z, h in R: b.prism(box(x0, y0, x1, y1), z, h, look_)


def columbia():
    out = []; b = lot('Uris Hall, Columbia', 1084473); w = look('uris', wall=dull('bcb3a2'), sill=dull('9d968a'), glass='33383b', bay=2.1, floor=3.9, x=(.24, .76), y=(.14, .86), gloss=.5, vary=.4, deep=.5); s = solid(dull('bcb3a2')); boxes(b, w, (-34, -30, 34, 11, 0, 15.4), (-24, -36, 24, -30, 0, 14.6), (-24.8, -21.6, 24.8, -2, 15.4, 36)); boxes(b, s, (-20.6, -17.4, 20.6, -4, 36, 39.6))
    b.prism([(-24.6, 11), (24.6, 11), (24.6, 25), (20, 35), (11.4, 42), (0, 44.6), (-11.4, 42), (-20, 35), (-24.6, 25)], 0, 8.4, w); out.append(b)
    b = lot('Mudd Building, Columbia', 1089910); w = look('mudd', wall=dull('9a5a4a'), sill=dull('c2b6a3'), glass='34393c', bay=2.6, floor=4., x=(.22, .78), y=(.24, .8), gloss=.5, vary=.5, deep=.25); s = solid(dull('9a5a4a')); boxes(b, w, (-40, -12, 40, 12, 0, 14), (-39.6, -11, 35, 9, 14, 52)); boxes(b, s, (-30, -11, 4, .6, 52, 57.4), (-19.6, -11, -7.4, -2, 57.4, 66)); out.append(b)
    b = lot('Jerome Greene Hall, Columbia', 1076680); w = look('greene', wall='cdc8bd', sill='b4afa5', glass='353a3c', kind='strips', bay=1.8, floor=3.6, x=(.3, .7), y=(.1, .92), gloss=.45, vary=.4, deep=.7); s = solid('cdc8bd'); boxes(b, s, (-30, -34, 30, -26, 0, 10), (-30, -26, 30, 33, 0, 5.4), (14, -26, 30, -11, 5.4, 15), (14, -4, 24, 28, 5.4, 9)); boxes(b, w, (-18, -26, 14, 32, 5.4, 33)); boxes(b, s, (-10, -20, 8, 26, 33, 37.8)); out.append(b)
    b = lot('Alfred Lerner Hall, Columbia', 1082166); w = look('lerner', wall=dull('a0604f'), sill=dull('c9bfac'), glass='33383b', bay=3.2, floor=4.2, x=(.28, .72), y=(.2, .78), gloss=.5, vary=.5, deep=.3); g = look('lerner glass', wall='b9c0c0', glass='6d8386', bay=1.7, floor=3., x=(.05, .95), y=(.05, .95), gloss=.85, vary=.3); boxes(b, w, (-32, -18.4, -12.4, 23, 0, 29.6), (18, -22.8, 32, 23, 0, 18.4), (-12.4, -13, 18, 8, 0, 20.6)); b.prism(box(-12.4, 8, 18, 22.6), 0, 17, g); boxes(b, w, (18, -17, 27, 13, 18.4, 21.4), (-32, -23, 18, -18.4, 0, 11)); hip(b, (-32.6, -19, -11.8, 23.6), 29.6, 34, solid('93b3a5'), 4.6); out.append(b)
    b = lot('Manhattan School of Music', 1076684); w, t, _ = gothic('music school', 'b3a58d', 'd0c6b3', 3.4, 4., (.28, .72)); boxes(b, w, (-27, 9, 25, 26, 0, 33.4), (-27, -26, -12, 9, 0, 21.4), (8, -26, 24, 9, 0, 21.4), (-12, -24, 8, -17, 0, 16), (-12, -7, 8, 9, 0, 16), (-12, -17, 8, -7, 0, 8), (24, -20, 32, -2, 0, 4.4)); boxes(b, t, (-3, 13, 2, 18.6, 33.4, 38)); out.append(b)
    b = lot('Interchurch Center, 475 Riverside Drive', 1081791); w = look('interchurch', wall=dull('cdc5b4'), sill=dull('bfb7a6'), glass='3a3f40', bay=2.9, floor=3.5, x=(.3, .7), y=(.26, .76), gloss=.45, vary=.5, deep=.25); s = solid(dull('cdc5b4')); boxes(b, w, (-21.4, -21.8, 22, 23, 0, 7.6), (-17.6, -21.6, 5.4, 22.8, 7.6, 36.6), (5.4, -21.6, 21.8, -6, 7.6, 36.6)); boxes(b, s, (-6, 15.6, 2, 22.8, 36.6, 41), (5.6, -20.6, 11.8, -14, 36.6, 41)); out.append(b); return out


def city_college():
    out = []; b = lot('Steinman Hall, City College', 1084078); w = look('steinman', wall=dull('c9c6bb'), sill=dull('aeb0ab'), glass='4a5960', kind='strips', bay=2.4, floor=4., x=(.06, .94), y=(.3, .84), gloss=.6, vary=.5); s = solid(dull('b9b6ab')); boxes(b, w, (-30, -30, 0, 24, 0, 34.6), (0, -8, 30, 17, 0, 34.6), (-30, 24, 0, 30, 0, 31.4), (0, 17, 30, 30, 0, 12)); boxes(b, s, (0, -30, 30, -8, 0, 8), (-23, -13, 7, 15, 34.6, 40.6), (18, -13, 26, 4, 34.6, 38.4)); out.append(b)
    b = lot('A. Philip Randolph High School', 1059409); w, t, s = gothic('randolph', 'b7a07c', 'd3c8b1', 3.4, 4.2, (.24, .76)); boxes(b, w, (8, -1, 30, 31, 0, 29.4), (0, 31, 34, 39, 0, 27.4), (8, 39, 27, 47, 0, 8.4), (-53, -27, -36, -3, 0, 27.6), (-36, -27, 8, -8, 0, 28.6), (8, -28, 28, -1, 0, 34.6)); pinnacled(b, 24, -5, 8, 8, 34.6, 40, w, t, 3, 1.2); [boxes(b, w, (x - 3, -29.6, x + 3, -25, 0, 30)) for x in (-33, 5.6)]; out.append(b)
    b = lot("St Luke's, 1091 Amsterdam Avenue", 1090071); w, t, s = gothic('st luke', 'c0b093', 'd6ccb8', 3.2, 4., (.27, .73)); mans = solid('6d7376')
    for r in ((-33, -31, -19, 31), (0, -31, 13, -8), (13, -31, 28, -18)): b.prism(box(*r), 0, 28, w, False); hip(b, r, 28, 34, mans, 3.4)
    boxes(b, w, (-42, -28, -33, 28, 0, 14), (-19, -31, 0, -8, 0, 14), (-19, 8, -4, 28, 0, 15), (-42, -8, 13, 8, 0, 36), (-4, 8, 28, 31, 0, 45), (13, -18, 21, 8, 0, 34), (21, -9, 57, 8, 0, 31)); b.prism(circle(38, -9.4, 7.4, 8, 22.5), 0, 34, w); b.loft([(34, circle(38, -9.4, 7.8, 8, 22.5)), (38.6, circle(38, -9.4, 3.6, 8, 22.5))], mans, None); out.append(b); return out


def riverside():
    """On the slope above the Hudson."""
    out = []; b = lot('New York State Psychiatric Institute', 1085495); w = look('psychiatric', wall='c9cdcb', sill='b3b9b8', glass='5d747b', kind='strips', bay=2.2, floor=4.2, x=(.03, .97), y=(.24, .84), gloss=.7, vary=.4); s = solid('d3d5d1'); b.prism(b.lot, 0, 29.6, w); b.prism([(-19, 0), (-14, 0), (-12, -46), (-17, -46)], 29.6, 35.6, s); boxes(b, s, (-10, 56, -1, 74, 29.6, 33))
    for p, q in (((4, 49), (70, 71)), ((13, -33), (79, -44))): n = np.array([-(q[1] - p[1]), q[0] - p[0]], float); n *= 1.9 / np.hypot(*n); p, q = np.array(p, float), np.array(q, float); b.prism([tuple(p - n), tuple(q - n), tuple(q + n), tuple(p + n)], 20.4, 25.4, w)
    out.append(b); b = lot('Bard Hall, Columbia medical campus', 1063423); w, t, s = gothic('bard', 'b3977a', 'cabda4', 2.9, 3.4, (.3, .7)); boxes(b, w, (-26.6, 2, 24, 13.6, 0, 48), (.4, -33, 11.6, 2, 0, 50.4), (-14, -30, .4, 2, 0, 24), (-12, 13.6, -5, 29, 0, 20), (-2, -1, 10, 12.4, 48, 57.6)); hip(b, (-2, -1, 10, 12.4), 57.6, 61.6, solid('87a79a'), 4.4); out.append(b); return out


def schools():
    out = []; brick, t, s = gothic('clinton', '96584a', 'd0c5af', 3.5, 4.4, (.18, .82), (.2, .82)); cu = solid('93b3a5')
    b = lot('DeWitt Clinton High School', 2095215); boxes(b, brick, (-64, 30, 63, 50, 0, 20.4), (-64, -25.4, 63, -6, 0, 20.4), (-64, -6, -44, 30, 0, 20.4), (44, -6, 63, 30, 0, 20.4), (-17, -6, 17, 30, 0, 24), (-20, -52, -13, -25.4, 0, 20), (13, -52, 20, -25.4, 0, 20), (-13, -52, 13, -45, 0, 16), (-11, 50, -6, 57, 0, 20.4), (6, 50, 11, 57, 0, 20.4), (-8, 34, 9, 52, 0, 31)); boxes(b, t, (-8.6, 33.4, 9.6, 52.6, 30.2, 31.2)); hip(b, (-8, 34, 9, 52), 31.2, 37, cu, 5.6); b.prism(circle(.5, 43, 2, 8), 37, 40, t, False); b.loft([(40, circle(.5, 43, 2.2, 8)), (43, circle(.5, 43, .1, 8))], cu); b.prism(box(-25, -77, 25, -52), 0, 21.6, brick, False); hip(b, (-25.6, -77, 25.6, -51.4), 21.6, 29.4, None); out.append(b)
    b = lot('Walton High School', 2015241); w, t, s = gothic('walton', 'a5684f', 'd0c5af', 3.5, 4.4, (.18, .82), (.2, .82)); boxes(b, w, (-64, 23, -45, 53, 0, 19.4), (-68, 8, 58, 30, 0, 19.4), (39, 30, 58, 53, 0, 19.4), (39, -22, 60, 8, 0, 19.4), (-12, -16, 8, 8, 0, 19.4), (-27, -43, 11, -16, 0, 14.4), (25, -43, 63, -22, 0, 14.4), (11, -43, 25, -28, 0, 8), (-67, -29, -42, 8, 0, 17)); boxes(b, s, (-10, 24, 4, 32, 19.4, 24)); boxes(b, t, (-27.4, -43.4, 11.4, -15.6, 12.8, 13.6), (24.6, -43.4, 63.4, -21.6, 12.8, 13.6)); out.append(b)
    b = lot('Evander Childs High School', 2057045); w, t, s = gothic('evander', 'b39a78', 'd3c9b4', 3.5, 4.4, (.18, .82), (.2, .82)); slate = None; b.prism(box(-55, 27, 56, 43), 0, 21.4, w, False); hip(b, (-55.6, 26.4, 56.6, 43.6), 21.4, 27, None); boxes(b, w, (-9, 40, 10, 46, 0, 22), (-55, -43, -35, 27, 0, 21.6), (35, -43, 55, 27, 0, 21.6), (-13, -10, 14, 27, 0, 15), (-35, -17, 35, -10, 0, 15), (-35, -40, -20.6, -17, 0, 14.4), (23, -40, 35, -17, 0, 14.4), (-20.6, -40, 23, -17, 0, 19)); out.append(b)
    b = lot('Bronx High School of Science', 2094706); w = look('bronx science', wall=dull('b9a68a'), sill=dull('9c988c'), glass='4a5a60', kind='strips', bay=3., floor=4., x=(.05, .95), y=(.3, .86), gloss=.55, vary=.5); s = solid(dull('b9a68a')); boxes(b, s, (-32, 34, 16, 65, 0, 11)); boxes(b, w, (-43, -19, 22, 34, 0, 15), (-43, -57, -22, -19, 0, 15), (22, -19, 91, 2, 0, 15)); boxes(b, s, (-22, -63, 9, -19, 0, 4)); [boxes(b, s, (-27, y, 5, y + 4.4, 15, 18)) for y in (3, 11, 19, 27)]; out.append(b)
    b = lot('APEX, Lehman College', 2097309); c = look('apex', wall='b9bdbd', sill='a9aeae', glass='6c7f85', bay=3.6, floor=11., x=(.08, .92), y=(.3, .8), gloss=.6, vary=.3); metal = solid('c4c8c8', .1); Q = [(-25.8, 0, 11.4), (-18, 0, 14.4), (-9, 0, 16.5), (2, 0, 17.8), (13.8, 0, 18.3), (17, 0, 17.6)]
    for x0, x1, low in ((-92, -51, 0), (-51, -28, 1), (-28, 86, 0)):
        R = [(-5., 0, 17.)] + Q[3:] if low else Q
        for (a, _, p), (d, _, q) in zip(R[:-1], R[1:]): b.face([(x0, a, p), (x1, a, p), (x1, d, q), (x0, d, q)], None)
        side = [(y, z) for y, _, z in R]; b.face([(x1, side[0][0], 0), (x1, side[-1][0], 0)] + [(x1, y, z) for y, z in side[::-1]], metal); b.face([(x0, side[-1][0], 0), (x0, side[0][0], 0)] + [(x0, y, z) for y, z in side], metal)
        b.face([(x0, side[0][0], 0), (x1, side[0][0], 0), (x1, side[0][0], side[0][1]), (x0, side[0][0], side[0][1])], c); b.face([(x1, 17, 0), (x0, 17, 0), (x0, 17, 17.6), (x1, 17, 17.6)], c)
    boxes(b, c, (-96, 17, 91, 24, 0, 11)); out.append(b)
    b = lot('Lehman Center for the Performing Arts', 2097317); w = look('lehman center', wall=dull('a59b8b'), sill=dull('8e8679'), glass='4a4c4b', bay=7., floor=17., x=(.4, .6), y=(.1, .9), gloss=.3, deep=.6); b.prism(b.lot, 0, 17.4, w); out.append(b); return out


def bronx():
    out = []; b = lot('Bronx General Post Office', 2002459); w = look('bronx post office', wall=dull('aeaaa0'), sill=dull('8f8c85'), glass='3b4144', bay=5.6, floor=15., x=(.24, .76), y=(.12, .84), gloss=.4, vary=.3, deep=.6); t = solid(dull('c3bfb4')); s = solid(dull('aeaaa0')); boxes(b, t, (-30, -42, 28.3, 42.4, 0, 5)); boxes(b, w, (-24, -37, 28.2, 36.4, 5, 17.4), (-20, -33, 25, 32.4, 17.4, 20.8)); boxes(b, s, (-4.4, -17.4, 25, 16.4, 20.8, 25.8)); boxes(b, t, (-24.5, -37.5, 28.7, 36.9, 16.2, 17.2)); out.append(b)
    b = lot("Loew's Paradise Theater", 2013802); s = solid(dull('96664f')); terra = look('paradise', wall=dull('cdb995'), sill=dull('b09a75'), glass='4a4239', bay=4.2, floor=9., x=(.3, .7), y=(.2, .85), gloss=.35, vary=.3, deep=.5); b.prism(box(-26.7, -20, 9, 32), 0, 21.6, s, False); gable(b, (-26.7, -20, 9, 32), 21.6, 25, s, 'y'); boxes(b, s, (-26.7, -33.2, 9, -20, 0, 23.4)); boxes(b, terra, (9, -33.2, 26, 10, 0, 10), (9, 10, 26, 34.8, 0, 16.4)); boxes(b, solid(dull('cdb995')), (22.6, 14, 26, 31, 16.4, 21)); out.append(b)
    b = lot('Concourse Plaza Hotel', 2002802); w, t, s = gothic('concourse plaza', '9b5a47', 'd0c6b1', 2.9, 3.4, (.3, .7)); boxes(b, w, (-1, -35, 15.6, 36, 0, 41), (-20, 20, -1, 37, 0, 41), (-20, -22, -1, -4, 0, 41)); b.prism([(-1, -34.6), (-11, -34), (-16, -30), (-19.4, -25), (-19.6, -22), (-1, -22)][::-1], 0, 5, t); boxes(b, t, (-20, -4, -15, 20, 0, 5)); boxes(b, s, (2, 24, 13, 34, 41, 47.6), (3, -14, 10, -4, 41, 45)); [boxes(b, t, (r[0] - .5, r[1] - .5, r[2] + .5, r[3] + .5, 39, 39.9)) for r in ((-1, -35, 15.6, 36), (-20, 20, -1, 37), (-20, -22, -1, -4))]; out.append(b)
    b = lot('Fort Schuyler', 2100433); w = look('schuyler', wall=dull('8f8a80'), glass='3a3a38', bay=5., floor=5.4, x=(.38, .62), y=(.36, .7), gloss=.25, vary=.5, deep=.8); t = solid(dull('9b968b')); O, I = [(-49, -69), (-49, 63), (32, 52.4), (60.4, -3), (33, -56)], [(-31, -54), (-31, 45), (25, 39), (41.4, -2), (21, -46)]
    for i in range(5): j = (i + 1) % 5; b.prism([O[j], O[i], I[i], I[j]], 0, 11.4, w)
    for q in ([(29, 53), (36, 62), (42, 62), (43, 57), (36, 47)], [(60, 1), (72, 2), (75, -3), (72, -8), (59, -8)], [(36, -54), (43, -63), (41, -69), (36, -69), (29, -58)]): b.prism(q[::-1], 0, 11.4, w)
    boxes(b, t, (-46, 53, -36, 59, 11.4, 15), (-42, -66, -34, -58, 11.4, 15.4), (25, -52, 33, -46, 11.4, 14)); out.append(b)
    b = lot('Orchard Beach Pavilion', 2130734); c = solid(dull('cfc8b8')); w = look('orchard beach', wall=dull('cfc8b8'), glass='5a6468', bay=5.2, floor=8., x=(.12, .88), y=(.06, .86), gloss=.2, vary=.3, deep=.9); b.prism([(-22, -26), (5, -27), (5, -20), (8, -20), (11, -11), (13, 1), (10, 13), (7, 20), (5, 20), (5, 26), (-21, 26)], 0, 4.4, c)
    for f in (1, -1):
        A = np.array([(-2, 26), (-3, 43), (0, 56), (9, 67), (22, 73), (36, 74.4)]); B = np.array([(-10.6, 26), (-11.4, 45), (-7.4, 60), (4, 73), (20, 81), (35.6, 82.6)])
        for i in range(5): q = [tuple(A[i]), tuple(A[i + 1]), tuple(B[i + 1]), tuple(B[i])]; q = [(x, y * f) for x, y in q]; q = q if f > 0 else q[::-1]; b.prism(q, 0, 4.4, c); b.prism(q, 4.4, 12, w, False); b.prism(q, 12, 13.2, c)
        boxes(b, w, (-28, min(26 * f, 38 * f), -1, max(26 * f, 38 * f), 0, 13.6)); boxes(b, c, (-24, min(38 * f, 64 * f), -16.6, max(38 * f, 64 * f), 0, 7)); b.prism([(26, 82 * f), (35, 82 * f), (37, 106 * f), (28, 107 * f)][::f], 0, 4.4, c)
    out.append(b); return out


def buildings(): return columbia() + city_college() + riverside() + schools() + bronx()
