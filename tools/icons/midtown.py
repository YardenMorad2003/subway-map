"""Midtown towers that keep the city's own shape and get their own walls."""
import numpy as np

from kit import NAMES, circle, modelled, plain, rect, style
from rhythm import grouped, ruled


def metlife():
    c = '969086'; wall = style('metlife', c, '23282c', '898278', bay=1.75, floor=3.72, x=(.2, .8), y=(.26, .94), gloss=.6, vary=.8, deep=.45); belt = style('metlife belt', '8c867b', '15171a', '151518', bay=5.2, floor=9, x=(.16, .84), y=(0, 1), gloss=.1, deep=1.5); foot = style('metlife foot', c, '23282c', '827c72', bay=3.2, floor=4.6, x=(.14, .86), y=(.2, .9), deep=.5); top = style('metlife top', c, kind='solid')
    return modelled('MetLife Building', 1085630, plain((43, foot), (88, wall), (97, belt), (187, wall), (196, belt), (234, wall), (999, top)), cuts=[43, 88, 97, 187, 196, 234])


def seagram():
    """Bronze that has gone nearly black, and pinkish grey glass from floor to ceiling (landmark report LP-1664); how dark they are is by eye."""
    wall = style('seagram', '302b27', '2c2826', '37312c', bay=1.41, floor=3.66, x=(.1, .9), y=(.24, 1), shine=.3, gloss=.8, vary=.4, deep=.25); top = style('seagram top', '302b27', '241f1c', bay=1.41, floor=1.2, x=(.12, .88), y=(.1, .8), shine=.3, gloss=.1); foot = style('seagram foot', '302b27', '3a3530', bay=8.4, floor=8, x=(.1, .9), y=(0, .92), shine=.3, gloss=.6, deep=2., night=.05)
    return modelled('Seagram Building', 1036465, plain((8, foot), (147, wall), (999, top)), cuts=[8, 147])


def lever():
    wall = style('lever', '8b9696', '324b4f', '224e4a', bay=1.42, floor=3.55, x=(.05, .95), y=(.36, .98), shine=.25, gloss=.95, vary=.4); return modelled('Lever House', 1035732, plain(wall))


def cbs():
    wall = style('cbs', '34312f', '15171a', '191a1b', bay=3.05, floor=3.75, x=(.26, .74), y=(.2, .92), gloss=.7, vary=.3, deep=.9); return modelled('CBS Building', 1081406, plain(wall))


def general_motors():
    wall = style('gm', 'bfbdb7', '1c2125', '1d2226', bay=3.1, floor=3.95, x=(.27, .73), y=(.2, 1), gloss=.85, vary=.3, deep=.2); return modelled('General Motors Building', 1036082, plain(wall))


def trump():
    wall = style('trump', '1f1712', '413325', '2a2015', bay=1.55, floor=3.5, x=(.05, .95), y=(.18, 1), shine=.2, gloss=1, vary=.4); return modelled('Trump Tower', 1035794, plain(wall))


def madison550():
    """550 Madison Avenue, Philip Johnson and John Burgee, 1984. The rhythm of its fronts is that of the landmark report (LP-2600) and its photographs: on Madison Avenue a single wide window at each solid corner, three groups of four and eight in the middle; on the side
    streets four groups of three; 28 floors of them, and three-storey ones under the pediment. How wide each is, is by eye from those photographs; 647 feet, the arch of 116 by 50 by 20 feet and the openings of 60 feet are the report's."""
    c, sill, glass = 'a0958f', '91837c', '262c33'; g = dict(floor=3.95, y=(.34, .94), gloss=1, deep=.55, vary=.45, start=1.95); stone = style('madison top', c, kind='solid'); one, two = style('madison one', c, glass, sill, bay=5.5, x=(.385, .705), **g), style('madison one right', c, glass, sill, bay=5.5, x=(.295, .615), **g)
    left, right = style('madison left', c, glass, sill, bay=1.6, x=(.5, .93), **g), style('madison right', c, glass, sill, bay=1.6, x=(.07, .5), **g); pair, eight = style('madison pair', c, glass, sill, bay=1.54, x=(.07, .93), **g), style('madison eight', c, glass, sill, bay=1.475, x=(.07, .93), **g)
    h = dict(floor=3.83, y=(.3, .985), gloss=1, vary=.4, start=2.35); dark = '31343a'; tall, tall2 = style('madison tall', c, glass, dark, bay=5.5, x=(.385, .705), deep=.8, **h), style('madison tall right', c, glass, dark, bay=5.5, x=(.295, .615), deep=.8, **h)
    grand, middle, side = style('madison grand', c, glass, dark, bay=1.12, x=(.05, .95), every=5, thick=.2, deep=1.2, **h), style('madison middle', c, glass, dark, bay=1.475, x=(.09, .91), deep=.5, **h), style('madison side', c, glass, dark, bay=.92, x=(.06, .94), every=6, thick=.36, deep=.5, **h)
    hall, coffer, net = style('madison hall', '241f1b', '171b1e', bay=1.15, floor=1.55, x=(.05, .95), y=(.05, .95), gloss=1, vary=.3), style('madison coffer', '7d736e', '1d1a19', bay=1.25, floor=1.25, kind='bands', x=(.12, .88), y=(.12, .88), gloss=.1, vary=.1), style('madison net', 'a69b95', kind='solid')
    b = modelled('550 Madison Avenue', 1035769, lambda z, n, c, lo, hi, a: False if z > 176 else None if abs(n[2]) > .6 else stone if c[0] > -2 else one, cuts=[176]); x0, x1, y = -1.7, 29., 30.7   # its broken pediment, as the laser scan of 2017 shows it
    four, three = [(1.55, left), (3.08, pair), (1.55, right)], [(1.8, left), (1.93, pair), (1.8, right)]; front = [(5.5, one), *four * 3, (.96, stone), (11.8, eight), (.96, stone), *four * 3, (5.5, two)]; flank = [(5.36, one), *three * 4, (5.36, two)]
    crown, brow = [(5.5, tall), (16.8, grand), (2.5, stone), (11.8, middle), (2.5, stone), (16.8, grand), (5.5, tall2)], [(5.0, tall), (22.8, side), (5.0, tall2)]
    ruled(b, lambda way, s: s == 'madison top' and min(way % 180, 180 - way % 180) < 20, [(49.4, stone), (160, front), (163.7, stone), (175.2, crown), (999, stone)]); ruled(b, lambda way, s: s == 'madison top' and abs(way % 180 - 90) < 20, [(49.4, stone), (160, flank), (163.7, stone), (173.5, brow), (999, stone)])
    b.faces = [(s, p) for s, p in b.faces if not (p[:, 2].max() < 49.6 and s == NAMES[stone] and np.ptp((p[:, :2] @ b.R.T)[:, 0]) < .3 and (p[:, :2] @ b.R.T)[:, 0].min() > 27)]   # the foot on the avenue, drawn again with its arch
    r, high, deep = 7.62, 35.4, 6.1; bend = [(r * np.cos(a), high - r + r * np.sin(a)) for a in np.radians(np.linspace(180, 0, 13))]; bays = [9.6 + 5.65 * k for k in range(3)]; open_ = [(-u - 4.5, -u) for u in bays[::-1]], [(u, u + 4.5) for u in bays]
    notch = lambda l: [q for a, z in l for q in ((a, 0), (a, 18.3), (z, 18.3), (z, 0))]; edge = [(-y, 0), *notch(open_[0]), (-r, 0), *bend, (r, 0), *notch(open_[1]), (y, 0), (y, 49.4), (-y, 49.4)]; b.face([(x1, *q) for q in edge][::-1], stone)
    for a, z in [*open_[0], *open_[1]]:
        for q in ([(x1, a), (x1 - 1.2, a), 0, 18.3], [(x1 - 1.2, z), (x1, z), 0, 18.3]): b.wall(*q, stone)
        b.wall((x1 - 1.2, a), (x1 - 1.2, z), 0, 18.3, hall); b.face([(x1, a, 18.3), (x1 - 1.2, a, 18.3), (x1 - 1.2, z, 18.3), (x1, z, 18.3)], stone)
    way = [(-r, 0), *bend, (r, 0)]
    for k, (p, q) in enumerate(zip(way, way[1:])): b.face([(x1, *p), (x1 - deep, *p), (x1 - deep, *q), (x1, *q)], stone if k in (0, len(way) - 2) else coffer)
    s = 4.3; door = [(-s, 0), *[(s * np.cos(a), 12.4 + s * np.sin(a)) for a in np.radians(np.linspace(180, 0, 11))], (s, 0)]; b.face([(x1 - deep, *q) for q in way], net); b.face([(x1 - deep + .15, *q) for q in door], hall); b.face([(x1 - deep + .15, v, z) for v, z in circle(0, 25.6, 4.2, 20)[::-1]], hall)
    for t in (1, -1):   # on the side streets: tall slots, round windows and openings, one above the other
        out = lambda v, z: (v, t * (y + .12), z); at = [x0 + 15.35 + 5.18 * k for k in (-1.5, -.5, .5, 1.5)]
        for v in at: b.face([out(v - t * 1.1, 25), out(v - t * -1.1, 25), out(v - t * -1.1, 33), out(v - t * 1.1, 33)][::1], hall)
        for v in (at[0] + 2.6, at[1] + 2.6, at[2] + 2.6): b.face([out(v - t * q, z) for q, z in circle(0, 11.1, 1.8, 14)], hall); b.face([out(v - t * 2.4, 0), out(v + t * 2.4, 0), out(v + t * 2.4, 7.6), out(v - t * 2.4, 7.6)], hall)
    a = np.radians(np.linspace(55, -90, 9)); arc = np.c_[4.7 * np.cos(a), 190.6 + 4.7 * np.sin(a)]
    for t in (1, -1):
        side_ = [(t * u, v) for u, v in [(0, 176), (y, 176), (y, 187), (3.2, 198.6), (2.7, 197.4), *arc]]
        for x in (x0, x1): b.face([(x, *q) for q in side_], stone)
        for p, q in zip(side_[1:], side_[2:]): b.face([(x0, *p), (x1, *p), (x1, *q), (x0, *q)], stone)
    return b


def rockefeller():
    """The slab has the same upright strips all round. The lower building on Sixth Avenue has them in twos and threes: three pairs, a group of three, three pairs, and groups of three on the side streets (landmark report LP-1446)."""
    c = 'a9a18f'; more = dict(floor=3.75, y=(.3, .95), gloss=.6, deep=.4); wall = style('rock', c, '272b2e', '777165', bay=2.75, x=(.3, .7), **more); b = modelled('30 Rockefeller Plaza', 1076262, plain(wall, steep=.7))
    more = dict(glass='272b2e', sill='777165', **more); west = style('rock west', c, bay=2.75, x=(.3, .7), **more); two, three, side = grouped('rock two', 7.2, 2, 1.7, .75, c, **more), grouped('rock three', 9.9, 3, 1.7, .75, c, **more), grouped('rock side', 10.6, 3, 1.7, .75, c, **more)
    for k, (s, p) in enumerate(b.faces):
        if (p[:, :2] @ b.R[0]).min() < -56 and p[:, 2].max() < 64 and s == NAMES[wall]: b.faces[k] = NAMES[west], p
    return ruled(ruled(b, lambda d, n: n == west and abs(d - 180) < 20, [(999, [(7.2, two)] * 3 + [(9.9, three)] + [(7.2, two)] * 3)], 40.), lambda d, n: n == west and abs(d % 180 - 90) < 20, [(999, lambda w: [(10.6, side)] * max(1, round(w / 10.6)) if w > 9 else west)])


def lincoln():
    """The Lincoln Building (One Grand Central Place), 1930. No landmark report: all of it by eye except the shape. Buff brick in tall bays of three windows between broad piers, stone at the foot, high Gothic windows in the top storeys."""
    c = '9b9384'; three = grouped('lincoln', 7.6, 3, 1.35, .75, c, glass='282c2f', sill='7c7362', floor=3.6, y=(.2, .82), deep=.5); foot = style('lincoln foot', 'ada491', '25292b', bay=5.1, floor=5.6, x=(.16, .84), y=(.08, .86), deep=.7, gloss=.7); high = style('lincoln top', 'ada491', '262a2d', '8b8270', bay=2.55, floor=12.4, x=(.27, .73), y=(.05, 1.), vary=.2, deep=.9, night=.05); crest = style('lincoln crest', 'ada491', '6c6557', bay=1.3, floor=30, x=(0, .4), y=(0, 1), gloss=.05)
    b = modelled('Lincoln Building', 1035335, plain(three)); ruled(b, 'lincoln', [(17., foot), (184., three), (196.4, high), (999, crest)]); return trimmed(b, 'lincoln', 'lincoln crest', 1.7, 3.)


def general_electric():
    """The General Electric (first RCA Victor) Building, 1931. Known (landmark report LP-1412): a tall eight-sided tower of reddish brick, all piers with recessed spandrels between them, stepped buttresses with ornament at every setback, a crown of flamboyant tracery at the top of the piers. By eye: colours, widths, and the shape of the crown, simplified to points and pierced walls."""
    c = '86685a'; wall = style('ge', c, '272a2c', '594339', bay=2.35, floor=3.6, x=(.24, .76), y=(.2, .84), deep=.6, every=2, thick=.4); foot = style('ge foot', '7d6155', '24272a', '4f3c33', bay=4.7, floor=6., x=(.16, .84), y=(.08, .88), deep=.7); trim = style('ge trim', 'a3897a', '65503f', bay=1.18, floor=30, x=(0, .42), y=(0, 1), gloss=.05); lace = style('ge tracery', 'a88f7b', '33241d', bay=1.5, floor=5.6, x=(.3, .7), y=(.1, .82), deep=.9, gloss=.1, night=.5); point = style('ge points', 'ad9679', kind='solid', night=.5)
    b = modelled('570 Lexington Avenue (General Electric Building)', 1036459, lambda z, n, q, lo, hi, a: None if abs(n[2]) > .6 else lace if lo > 181 else wall); ruled(b, 'ge', [(12., foot), (174.5, wall), (999, lace)]); trimmed(b, 'ge', 'ge trim', 2.2, 3.)
    ring = np.array([(9.6, 4.2), (6., 7.6), (-5., 7.6), (-8.8, 4.2), (-8.8, -6.8), (-5., -10.8), (6., -10.8), (9.6, -6.8)]); peak = lambda x, y, w, lo, hi: b.loft([(lo, rect(x, y, w, w)), ((lo + hi) / 2, rect(x, y, w * .6, w * .6)), (hi, rect(x, y, .12, .12))], point)
    for q, r in zip(ring, np.roll(ring, -1, 0)):
        peak(*q, 1.7, 180, 193.5); n = max(2, round(np.hypot(*(r - q)) / 2.6)); [peak(*(q + (r - q) * k / n), .9, 181, 188.5 if k % 2 else 190.5) for k in range(1, n)]
    return b


def one_wall_street():
    """One Wall Street (Irving Trust), 1931. Known (landmark report LP-2029): limestone walls that swing in and out like cloth, with regular square windows in faceted frames, pointed tops on every bay, setbacks above the 20th storey, a crown of many facets with one great window in each main side. By eye: colours, widths, how deep the folds look; they are painted, not modelled."""
    c = 'b0a899'; wall = grouped('one wall', 6.2, 3, 1.15, .7, c, glass='2b2f32', sill='9a9284', floor=3.75, y=(.27, .74), deep=.35); foot = style('one wall foot', c, '26292b', '6a6458', bay=5.85, floor=12.4, x=(.24, .76), y=(.06, .86), deep=.9); tips = style('one wall tips', 'b8b0a1', '857e71', bay=1.95, floor=30, x=(0, .3), y=(0, 1), gloss=.05); crown = style('one wall crown', 'b8b0a1', '2a2f34', '8f8779', bay=4.6, floor=15.2, x=(.18, .82), y=(.05, .88), deep=1.1, gloss=.9, night=.3)
    b = modelled('One Wall Street', 1000815, lambda z, n, q, lo, hi, a: None if abs(n[2]) > .6 else crown if lo > 186 else wall); ruled(b, 'one wall', [(12.4, foot), (999, wall)]); return trimmed(b, 'one wall', 'one wall tips', 2.6, 2.)
def trimmed(b, *more): from midtown_east import trimmed as it; return it(b, *more)   # loaded only when needed


def paramount():
    """The Paramount Building, 1927. Known (landmark report LP-1566): five storeys of rusticated limestone with large windows in threes, brick above with one window after the other between plain and rusticated piers in pairs, stone parapets and tapering stone points on every setback, on all four sides a clock, those to the sides a little smaller and a storey lower, and a glass globe 19 feet wide on a copper foot. By eye: colours, widths, how many points, the height of each clock."""
    c = '978b7a'; wall = style('paramount', c, '26292c', '6f6455', bay=2.55, floor=3.6, x=(.2, .8), y=(.2, .8), deep=.4, every=2, thick=.52); pale = style('paramount stone', 'b3a897', kind='solid', night=.06); base = grouped('paramount base', 7.6, 3, 1.75, .3, 'aea391', glass='23272a', sill='34322d', floor=4.6, y=(.12, .86), deep=.7, gloss=.7)
    b = modelled('Paramount Building', 1024706, lambda z, n, q, lo, hi, a: False if z > 129.2 else None if abs(n[2]) > .6 else wall); edges = [(p[:, :2] @ b.R.T, p[:, 2]) for s, p in b.faces if s == NAMES['paramount']]
    ruled(b, 'paramount', [(5.5, wall), (21., lambda w: [(w, 'paramount base')] if w > 7 else 'paramount stone'), (999, wall)]); trimmed(b, 'paramount', 'paramount stone', 1.3, 4.)
    seen = []   # the points stand on the outer walls, where these end and an open roof lies behind
    for p, z in edges:
        top = z.max(); q = p[z > top - .1]
        if len(q) < 2 or top < 48 or top > 118 or np.ptp(z) < 6: continue
        i = int(np.ptp(q[:, 1]) > np.ptp(q[:, 0])); u0, u1, w = q[:, i].min(), q[:, i].max(), q[:, 1 - i].mean(); inside = np.sign(w - (17 if i else 0)); w -= inside * .55
        for u in np.linspace(u0 + 1, u1 - 1, max(1, round((u1 - u0) / 7.6)) + 1) if u1 - u0 > 6 else [(u0 + u1) / 2] if u1 - u0 > 2.5 else []:
            at = (w, u) if i else (u, w)
            if all(np.hypot(at[0] - x, at[1] - y) > 3.4 or abs(top - h) > 1 for x, y, h in seen): seen.append((*at, top)); b.loft([(top - 1.4, rect(*at, 1.5, 1.5)), (top + 1.6, rect(*at, 1.1, 1.1)), (top + 2.7, rect(*at, .5, .5))], pale)
    x, dial, rim, hand = 18.1, style('paramount dial', 'cfcabb', kind='solid', night=.9), style('paramount rim', '5d5445', kind='solid'), style('paramount hand', '1c1c1e', kind='solid'); glass, copper = style('paramount globe', 'a9b4b2', '66756b', bay=1.8, floor=1.6, x=(0, .12), y=(0, 1), shine=.35, night=.75), style('paramount copper', '66756b', kind='solid', shine=.31)
    for way, out, z, r in ((0, 4.15, 122.4, 3.7), (180, 4.15, 122.4, 3.7), (90, 7.15, 120.6, 3.2), (270, 7.15, 120.6, 3.2)): clock(b, out, way, z, r, dial, rim, hand, (x, 0))
    b.prism(rect(x, 0, 6.6, 8.6), 129, 131.6, pale, pale); [b.loft([(129, rect(x + s * 3.4, 0 + e * 6, 1.4, 1.4)), (133, rect(x + s * 3.4, 0 + e * 6, .4, .4))], pale) for s in (1, -1) for e in (1, -1)]
    ball = lambda k: (136.1 + 2.9 * np.sin(k), circle(x, 0, max(2.9 * np.cos(k), .05), 12)); b.loft([(131.6, circle(x, 0, 2.6, 12)), (133.5, circle(x, 0, 1.6, 12))], copper); b.loft([ball(k) for k in np.radians([-64, -35, -8, 20, 48, 74, 89])], glass)
    return b


def helmsley():
    """The Helmsley (New York Central) Building, 1929. Known (landmark report LP-1297): all windows in pairs with metal spandrels between the storeys, a tower alike on all four sides, three storeys of engaged columns below the 32nd floor, a balustrade above the 33rd, three pairs of windows between two dormers on each side of the roof, a tall chimney at each corner, three rows of framed oval windows in the roof, smaller and smaller, and a lantern under a copper dome. By eye: colours, widths, the exact heights of those parts, the size of dormers and ovals."""
    c = 'a39680'; pair = grouped('helmsley', 4.95, 2, 1.15, .45, c, glass='2c3032', sill='837a68', floor=3.62, y=(.2, .84), deep=.5); order = style('helmsley columns', 'b3a792', '2b2e2e', '5b574c', bay=2.47, floor=3.62, x=(.24, .76), y=(.06, .97), deep=1.1, night=.12); lime = style('helmsley limestone', 'b3a792', kind='solid', night=.06); copper = style('helmsley roof', '607864', '4c604f', bay=1.5, floor=30, x=(0, .14), y=(0, 1), shine=.31, gloss=.05); gold = style('helmsley gold', 'b08f45', kind='solid', shine=.31, night=.6); dark = style('helmsley oval', '26282a', kind='solid', shine=.31); stone = style('helmsley top', 'aa9e88', '2a2e30', bay=2.4, floor=8, x=(.28, .72), y=(.1, .8), deep=.5, night=.4)
    b = modelled('Helmsley Building', 1036185, lambda z, n, q, lo, hi, a: False if z > 125.5 else None if abs(n[2]) > .6 else pair, cuts=[125.2]); x, y = 6.4, 2.25; r = lambda w, d: rect(x, y, w, d)
    ruled(b, 'helmsley', [(106.2, pair), (107.6, lime), (118.5, order), (120.4, lime), (999, pair)], 1.)
    b.prism(r(40.4, 45.4), 124.6, 126.5, lime, copper); b.loft([(126.5, r(37.5, 42.5)), (133, r(34, 38)), (141.5, r(12, 12))], copper); b.prism(r(11, 11), 139, 150, stone, copper); b.prism(circle(x, y, 4, 8), 150, 158, stone); b.loft([(158, circle(x, y, 4.4, 8)), (162, circle(x, y, 3, 8)), (165, circle(x, y, 1.2, 8)), (172, circle(x, y, .15, 8))], gold)
    for s in (1, -1):
        for e in (1, -1): b.prism(rect(x + s * 16.6, y + e * 18.9, 2., 2.4), 126, 137.5, lime, lime)
    slope = lambda z: (17 - (z - 133) / 8.5 * 11, 19 - (z - 133) / 8.5 * 13)
    for way in range(4):   # each side of the roof: a house of windows with two dormers, then ovals that lie on the slope
        side = way % 2; s = 1 if way < 2 else -1; at = lambda u, out, z: (x + s * out, y + u, z) if not side else (x + u, y + s * out, z); far = (18.75, 21.25)[side]
        if side: b.prism(rect(x, y + s * (far - 1.9), 13., 2.6), 126.4, 131.6, pair, copper); [b.prism(rect(x + u, y + s * (far - 1.9), 2.6, 3.), 126.4, 131., lime, copper) for u in (-10.4, 10.4)]
        else: b.prism(rect(x + s * (far - 1.9), y, 2.6, 15.), 126.4, 131.6, pair, copper); [b.prism(rect(x + s * (far - 1.9), y + u, 3., 2.6), 126.4, 131., lime, copper) for u in (-12., 12.)]
        for z, half, us in ((134.3, 1.05, (-9.6, -4.8, 0, 4.8, 9.6)), (136.8, .8, (-5.2, 0, 5.2)), (138.9, .55, (0,))):
            for u in us:
                for k, look, off in ((1.4, gold, .12), (1., dark, .2)): b.face([at(u + np.cos(g) * half * .8 * k, slope(z + np.sin(g) * half * k)[side] + off, z + np.sin(g) * half * k + off) for g in np.radians(np.arange(0, 360, 45))], look)
    return b


def waldorf():
    """The Waldorf-Astoria, 1931. Known (landmark report LP-1812): grey limestone below, grey brick made to match it above, upright bays of recessed windows with ornamented spandrels between plain piers, twin towers with simple pinnacles. By eye: colours, widths, where the stone ends, the plain corners with their single windows."""
    c = '9b958b'; bays = style('waldorf', c, '24282c', '5f5b55', bay=2.9, floor=3.35, x=(.27, .73), y=(.2, .8), deep=.6); corner = style('waldorf corner', c, '272b2f', bay=3.8, floor=3.35, x=(.36, .64), y=(.28, .74), deep=.35); foot = style('waldorf foot', 'ada699', '24282b', '6b665e', bay=4.4, floor=4.9, x=(.24, .76), y=(.12, .84), deep=.7); crest = style('waldorf crest', 'b0a99d', '7d776d', bay=1.45, floor=30, x=(.0, .4), y=(0, 1), gloss=.05); dome = style('waldorf dome', '6a786f', '55645b', bay=1.6, floor=30, x=(0, .2), y=(0, 1), shine=.31, gloss=.05)
    b = modelled('Waldorf Astoria', 1084771, plain((176, bays), (999, dome), slope=dome), cuts=[176]); wide = lambda w: [(3.8, corner), (w - 7.6, bays), (3.8, corner)] if w > 13 else bays
    ruled(b, 'waldorf', [(20.5, foot), (999, wide)]); return trimmed(trimmed(b, 'waldorf', 'waldorf crest', 1.7, 3.), 'waldorf corner', 'waldorf crest', 1.7, 3.)


def chanin():
    """The Chanin Building, 1929. Known (landmark report LP-0993): a buff brick tower whose corners are buttresses from the 30th to the 49th floor, and a crown of buttresses from the 52nd on. By eye: colours, window widths, how thick a buttress is."""
    c = 'a39781'; wall = style('chanin', c, '24272a', '756b5b', bay=2.5, floor=3.5, x=(.24, .76), y=(.22, .82), deep=.4, every=3, thick=.3); buttress = style('chanin buttress', c, '6b6253', bay=1.25, floor=40, x=(0, .3), y=(0, 1), gloss=.05); top = style('chanin top', 'aa9f8a', '232527', '5c5144', bay=3.4, floor=16, x=(.25, .75), y=(0, .9), deep=1.4, night=.3); band = style('chanin band', 'b3a893', '7d7261', bay=1.1, floor=30, x=(0, .4), y=(0, 1), gloss=.05)
    b = modelled('Chanin Building', 1036152, plain((165, wall), (999, top))); ruled(b, 'chanin', [(100, wall), (999, lambda w: [(3.75, buttress), (w - 7.5, wall), (3.75, buttress)] if w > 14 else buttress if w < 5 else wall)]); return trimmed(b, 'chanin', 'chanin band', 1.6, 3.)


def radiator():
    """The American Radiator Building, Raymond Hood, 1924: black brick all the way up; gold are the cornices and stepped blocks at the edge of every setback, and the pinnacled crown (landmark report LP-0878). How high each gold edge is, is by eye."""
    black, gold, trim = style('radiator', '282321', '3d362e', '1e1b18', bay=2.1, floor=3.4, x=(.28, .72), y=(.25, .85), deep=.4), style('radiator gold', '9c7d45', '2b2217', '7c6234', bay=1.5, floor=5.5, x=(.3, .7), y=(.08, .72), shine=.2, night=.6, deep=.5), style('radiator trim', '94773f', kind='solid', shine=.15, night=.35)
    steps = (29., 35.2, 43.5, 62.3, 66., 78.2, 83.5, 92.5); return modelled('American Radiator Building', 1080745, lambda z, n, c, lo, hi, a: gold if lo > 92 else None if abs(n[2]) > .9 else trim if hi - lo < 2.4 and min(abs(hi - v) for v in steps) < .4 else black, cuts=[v - 2.1 for v in steps] + [92.6])


def plaza():
    wall = style('plaza', 'c6c1b7', '2c3033', bay=2.6, floor=3.7, x=(.3, .7), y=(.22, .78), deep=.35); roof = style('plaza roof', '6b8276', '2c3033', bay=4.2, floor=4.2, x=(.34, .66), y=(.2, .75), gloss=.3); return modelled('Plaza Hotel', 1035253, plain(wall, slope=roof, steep=.9))


def new_york_life():
    """The New York Life Building, 1928. Known (landmark report LP-2067): Indiana limestone over granite; above the arcade seven bays towards Madison Avenue, the middle five with paired windows and the two at the ends with single ones, tall piers between them and a wide band under the twelfth storey; wings with paired windows; parapets of solid and pierced pieces in turn; an eight-sided roof of six storeys, since 1994 of gold-coloured tiles, with corner turrets and a bronze lantern. By eye: colours, widths, the dormers and ribs of the roof."""
    c = 'aaa294'; pair = grouped('nylife', 6.3, 2, 1.6, .5, c, glass='272b2e', sill='837b6c', floor=3.75, y=(.2, .84), deep=.55); one = style('nylife single', c, '272b2e', '978f80', bay=4.6, floor=3.75, x=(.34, .66), y=(.22, .8), deep=.45); band = style('nylife band', 'b4ac9e', kind='solid', night=.05); crest = style('nylife crest', 'b4ac9e', '6d675b', bay=2.1, floor=30, x=(.0, .42), y=(0, 1), gloss=.05); arcade = style('nylife arcade', 'b0a89a', '25282a', bay=6.6, floor=9., x=(.17, .83), y=(.06, .8), deep=1., night=.14)
    gold = style('nylife roof', '9d7d4c', '765e39', bay=1.35, floor=30, x=(0, .16), y=(0, 1), shine=.34, gloss=.05, night=.6); bronze = style('nylife bronze', '8a713f', kind='solid', shine=.31, night=.6); stone = style('nylife top', 'b0a89a', '2a2d30', bay=2.4, floor=5, x=(.3, .7), y=(.1, .8), deep=.6, night=.35)
    b = modelled('New York Life Building', 1016880, lambda z, n, q, lo, hi, a: False if z > 141.8 else None if abs(n[2]) > .6 else pair); o = lambda r: circle(-.4, 0, r * 1.05, 8, 22.5); ends = lambda w: [(4.6, one), (w - 9.2, pair), (4.6, one)] if w > 26 else pair if w > 5.5 else one
    ruled(b, 'nylife', [(8.8, arcade), (22.2, pair), (52., ends), (53.1, band), (999, ends)]); [trimmed(b, k, 'nylife crest', 2., 3.) for k in ('nylife', 'nylife single')]
    b.prism(o(12.5), 141, 146, stone, gold); b.loft([(146, o(12.3)), (156, o(9.2)), (167, o(5.4)), (174, o(3.4))], gold); b.prism(o(2.6), 174, 181, stone); b.loft([(181, o(3)), (184, o(1.3)), (190, o(.1))], bronze)
    for k in range(4):   # one dormer above the other on the four main slopes
        g = np.radians(90 * k); n = np.array([np.cos(g), np.sin(g)])
        for z, d in ((147.6, 11.2), (157.4, 7.9)): b.prism(rect(-.4 + n[0] * d, n[1] * d, 2. if k % 2 == 0 else 1.8, 1.8 if k % 2 == 0 else 2.), z, z + 3.2, stone, gold)
    for x, y in ((-14, -14), (13.4, -14), (13.4, 14), (-14, 14)): b.prism(rect(x, y, 3, 3), 141, 146, stone, False); b.loft([(146, rect(x, y, 3, 3)), (152, rect(x, y, .2, .2))], band)
    return b


def metropolitan_life():
    """Every side of the shaft has three bays of three windows, as the landmark report says (LP-1530); their width is by eye."""
    c = 'b6b1a6'; wall = style('metlife tower', c, '2c3033', bay=2.7, floor=3.8, x=(.24, .76), y=(.24, .78), deep=.4, every=-4, thick=.55); arches = style('metlife arches', c, '23282c', bay=4.4, floor=15, x=(.2, .8), y=(.1, .85), deep=1.4, night=.35); stone = style('metlife tower stone', c, '33383c', bay=3., floor=6., x=(.4, .6), y=(.35, .7), gloss=.3, night=.4); gold = style('metlife tower gold', 'bb9943', kind='solid', shine=.3, night=1.); plain_ = style('metlife band', c, kind='solid', night=.1)
    b = modelled('Metropolitan Life Tower', 1016741, lambda z, n, c, lo, hi, a: False if z > 98 else None if abs(n[2]) > .6 else wall, cuts=[98]); b.x, b.y = b.x, b.y; r = lambda w, d: rect(0, 0, w, d)
    b.prism(r(26.4, 21.9), 98, 113, wall, False); b.prism(r(27.4, 22.9), 113, 115, plain_, plain_, floor=plain_); b.prism(r(25.4, 20.9), 115, 130, arches, False); b.prism(r(28, 23.5), 130, 132, plain_, plain_, floor=plain_); b.prism(r(24.6, 20.2), 132, 139, wall, plain_)
    b.loft([(139, r(24, 19.6)), (170, r(9.6, 8.4))], stone); b.prism(r(10.6, 9.4), 170, 171.2, plain_, plain_); o = lambda q: circle(0, 0, q, 8, 22.5); b.prism(o(4.4), 171, 183, arches, plain_); b.prism(o(3.2), 183, 192, stone, plain_); b.loft([(192, o(3.6)), (196, o(2.7)), (199, o(1.4)), (205, o(1.)), (213, o(.1))], gold)
    face, rim, hand = style('clock face', 'd5d3cb', kind='solid', night=.9), style('clock rim', '746a58', kind='solid'), style('clock hand', '1c1c1e', kind='solid')
    for k, (d, w) in enumerate(((13.2, 0), (10.95, 90), (13.2, 180), (10.95, 270))): clock(b, d, w, 105.6, 4.05, face, rim, hand)
    return b


def clock(b, out, way, z, r, face, rim, hand, at=(0, 0)):
    """A round clock on a wall `out` metres from the middle, facing `way` degrees. It shows ten past ten."""
    a = np.radians(way); n, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); p = lambda u, v, e: (*(np.array(at) + n * (out + e) + t * u), z + v)
    for q, look, e in ((r * 1.12, rim, .12), (r, face, .2)): c = circle(0, 0, q, 28); b.face([p(u, v, e) for u, v in c], look)
    for turn, long_ in ((60, .55), (-60 + 360, .8)):   # degrees clockwise from twelve, as seen from outside
        g = np.radians(90 - turn); d, s = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]) * .07 * r; b.face([p(*(v), .3) for v in (s, -s, d * r * long_ - s * .5, d * r * long_ + s * .5)], hand)
    for h in range(12): g = h * np.pi / 6; d, s = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]) * .035 * r; b.face([p(*v, .3) for v in (d * r * .8 + s, d * r * .8 - s, d * r * .95 - s, d * r * .95 + s)], hand)


def flatiron(): return modelled('Flatiron Building', 1016278, plain(style('flatiron', '968d7e', '2b2d2e', '857b6c', bay=2.25, floor=4.05, x=(.24, .76), y=(.22, .82), deep=.4)))


def worldwide():
    wall = style('worldwide', '907a6d', '2b2f32', 'a29788', bay=2.9, floor=3.95, x=(.24, .76), y=(.28, .82), deep=.3); copper = style('worldwide roof', '6d887b', kind='solid', shine=.06, night=.25); return modelled('One Worldwide Plaza', 1076203, plain((197, wall), (999, copper), slope=copper), cuts=[197])


def buildings():
    out = []
    for f in (metlife, seagram, lever, cbs, general_motors, trump, madison550, rockefeller, lincoln, paramount, helmsley, waldorf, chanin, radiator, plaza, new_york_life, metropolitan_life, flatiron, worldwide, general_electric, one_wall_street): b = f(); out.append(b[0] if isinstance(b, tuple) else b)
    return out
