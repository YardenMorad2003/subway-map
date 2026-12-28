"""Times Square: the red glass steps with the ticket booth under them, the two statues, stone benches, tables, people who sit and stand there, and the lit screens on the walls around it.

Real: the outline of the booth, where Father Duffy and George M. Cohan stand and how large they are (city records), and the walls the screens hang on (the city's 3-D model).
By hand, from what is commonly known of the place: which walls have screens, how large they are and how they are stacked. Invented: everything they show (site/js/screens.js), the people, benches and tables.
Places here are measured on the grid of the streets: u to the east across 7th Avenue, v uptown along it, from a point near 45th Street.
"""
import numpy as np

from clay import Clay, body, smooth, tidy
from kit import SCREENS, Mesh, Solid, part, put, tone

GONE = [(-2950, 3238, 14)]   # the plain box that stands for the booth
A = np.radians(29.24); C, S = np.cos(A), np.sin(A); DOWN, UP = 150.76, -29.24
xy = lambda u, v: (-3000 + u * C + v * S, 3075 - u * S + v * C)


def screen(a, b, low, high, kind=0, seed=None):
    """From end a to end b, the left one first for someone who looks at it."""
    screen.n += 1; (x, y), (X, Y) = xy(*a), xy(*b); SCREENS.append([round(float(v), 2) for v in (x, y, X, Y, low, high)] + [kind, screen.n if seed is None else seed])
screen.n = 0


def wall(a, b, out, *rows):
    """Screens on a wall from a to b, `out` metres in front of it, and far enough to clear fire escapes and ledges: rows of (foot, top, [share of the length of each], gap)."""
    out = max(out, 1.45); a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); d = (b - a) / L; n = np.array((d[1], -d[0])); a = a + n * out
    for low, high, shares, gap in rows:
        at = 0.; whole = sum(abs(s) for s in shares)
        for s in shares:
            w = abs(s) / whole * L
            if s > 0: screen(a + d * (at + gap / 2), a + d * (at + w - gap / 2), low, high)
            at += w


def curved(points, low, high):
    """One picture bent round a corner, in flat pieces."""
    p = [np.array(q, float) for q in points]; l = [np.hypot(*(b - a)) for a, b in zip(p, p[1:])]; screen.n += 1; at = 0.
    for a, b, w in zip(p, p[1:], l): (x, y), (X, Y) = xy(*a), xy(*b); SCREENS.append([round(float(v), 2) for v in (x, y, X, Y, low, high)] + [1, screen.n, round(at, 2), round(sum(l), 2)]); at += w


def screens():
    # One Times Square: a stack on its narrow north face, and tall ones on both long sides
    for low, high in ((6.5, 17), (18, 31), (32, 45), (46, 56), (57, 68)): screen((5.5, -160.9), (-1.8, -160.9), low, high)
    screen((10.5, -183.2), (-1.6, -183.2), 72, 86); screen((10.5, -183.2), (-1.6, -183.2), 87, 101)
    wall((11.9, -186.6), (16.4, -203.8), .8, (25, 60, [1], 0), (72, 101, [1], 0)); wall((-2.6, -203.8), (-2.5, -186.7), .8, (25, 60, [1], 0), (72, 101, [1], 0)); wall((-2.4, -204.0), (16.3, -204.1), .8, (10, 27, [1], 0), (28, 64, [1, 1.3], .8), (72, 101, [1], 0))   # and on the sides of its taller half
    wall((5.9, -161.4), (10.9, -180.7), .8, (6.5, 24, [1], 0), (25, 60, [1, 1], .8)); wall((-1.7, -183.9), (-1.5, -161.8), .8, (6.5, 24, [1], 0), (25, 60, [1, 1], .8))
    # Two Times Square, looking down the square: the wall everybody photographs
    for low, high in ((5.5, 16), (17, 27), (28, 41), (42, 52), (53, 64), (65, 82)): screen((-47.2, 192.9), (-35.0, 192.9), low, high)
    screen((-52.4, 193.4), (-48.1, 193.4), 52, 72); screen((-34.2, 193.4), (-29.9, 193.4), 52, 72); screen((-46.2, 196), (-36.0, 196), 85.5, 94)   # wings to both sides, and one on the roof
    wall((-35.2, 194.3), (-35.2, 207), .7, (5.5, 16, [1], 0), (17, 30, [1], 0)); wall((-50.4, 208.5), (-46.9, 194.3), .7, (5.5, 16, [1], 0), (17, 41, [1], 0))
    # east side, from 48th Street down
    e = lambda v0, v1, u0, u1=None: ((u0, v0), (u0 if u1 is None else u1, v1))
    wall(*e(238, 193.6, -2.3), .8, (8, 29, [1], 0)); wall((-2.2, 193.3), (24, 193.3), .8, (8, 29, [1], 0)); wall(*e(236, 196, -2.3), .8, (4.6, 6.8, [1], 0))
    curved([(9, 177.0), (3.5, 176.2), (-1.2, 173.2), (-3.9, 168.2), (-4.3, 160), (-4.4, 145.5), (-4.5, 127), (-5.4, 120.4), (-2.2, 113.9)], 14, 47); screen((-2.0, 113.7), (21.5, 113.9), 14, 47); wall(*e(166, 128, -4.2), .5, (6, 12.6, [1, 1, 1], .5))
    wall(*e(96.4, 89.2, -3.3), .7, (5, 16.5, [1], 0), (18, 30, [1], 0))
    wall(*e(88, 34, -2.6, -1.6), .8, (5.2, 11.5, [1, 1, 1, 1], .7), (12.5, 27, [2, 1, 1.4], .8), (28, 52, [-1.2, 1, -1.2], .8)); wall((-1.6, 33.8), (22, 34.2), .8, (6, 18, [1], 0))
    wall(*e(13.3, -34.6, 1.7, 9.7), .8, (5.2, 18, [1, 1.6, 1], .5), (19.2, 34, [1, -.15, .8, -.15, 1.2], .3)); wall((9.7, -34.6), (17.8, -44.3), .8, (5.2, 34, [1], 0)); wall((4.1, 16.5), (1.9, 13.6), .8, (5.2, 18, [1], 0))
    wall(*e(-63.4, -105.8, 15.1, 22.4), .9, (6, 9.2, [1], 0), (10.4, 13.4, [1], 0), (14.8, 26.5, [1, 1.3, 1], .8), (28, 48, [-1, 1.2, -1], 0))
    curved([(42, -142.0), (37.5, -143.2), (34.4, -146.6), (33.9, -151), (34.9, -157), (36.2, -161.4), (38.4, -169)], 9, 46); wall(*e(-170, -184, 39.0, 43.0), .8, (9, 30, [1], 0)); wall((56.4, -234), (62, -254), .8, (6, 24, [1], 0))
    # west side, from 42nd Street up
    w = lambda v0, v1, u0, u1=None: ((u0, v0), (u0 if u1 is None else u1, v1))
    wall(*w(-259, -235, -33.5), .8, (7, 26, [1, 1.4], .8)); wall(*w(-183, -163, -34.8), .8, (6, 18, [1], 0), (19, 24, [1], 0)); wall(*w(-160, -146.4, -32.0), .8, (6, 58, [1], 0)); wall((-31.9, -146), (-35.4, -142.8), .8, (6, 58, [1], 0)); wall((-35.4, -142.8), (-56, -142.9), .8, (8, 24, [1], 0))
    wall(*w(-123, -64, -32.6), .9, (5.2, 8.6, [1], 0), (10, 24, [1, 1.2, 1], 1.6), (26, 46, [-1.3, 1, -1.3], 0))
    wall(*w(-38.5, 10.5, -32.6), .8, (5.4, 9, [1, 1], .6), (10, 26, [1, 1.7, 1], .7), (28, 44, [-.4, 1, 1, -.4], .8))
    wall(*w(37, 93.8, -40.2, -52.2), .8, (9.5, 34, [1], 0), (5.2, 8.2, [1, 1, 1], 1.0))
    wall(*w(113.4, 174.3, -58.4, -73.9), .9, (4.9, 8.2, [1, 1, 1, 1], .8), (9.2, 21, [1, .8, 1.3, .9], .7), (22.4, 40, [-.05, .8, -.4, 1.1, -.3, .8], .4)); wall(*w(114.5, 124.5, -58.4, -61.0), 1.0, (41.5, 74, [1], 0))
    wall(*w(204, 246, -80.6, -91), .8, (8.5, 10.6, [1], 0), (12.2, 15.2, [1], 0), (17, 27, [1, -.4, 1, -.4, 1], 0))


def booth():
    red, glass, white, steel, dark = tone('d8101c', 'redglass'), tone('9fb4ba', 'glass'), tone('f2efe8', 'matt'), tone('b9bec1', 'metal'), tone('22262a', 'matt'); lit = tone('fff0d0', 'lamp')
    west = lambda v: np.interp(v, [157.1, 174.3], [-40.9, -45.2]); east = -30.45; u0, v0 = -37., 167.; q = lambda u, v, z: (u - u0, v - v0, z)
    def make(n, fine):
        s = Solid(); a, b, top = 161., 172.4, 4.9; r = (b - a) / n; h = top / n
        for i in range(n):
            y, Y, z = a + i * r, a + (i + 1) * r, (i + 1) * h; w, W = west(y), west(Y); s.face([q(w, y, z - h), q(east, y, z - h), q(east, y, z), q(w, y, z)], red); s.face([q(w, y, z), q(east, y, z), q(east, Y, z), q(W, Y, z)], red)
            if fine: s.face([q(w + .05, y - .003, z - .028), q(east - .05, y - .003, z - .028), q(east - .05, y - .003, z - .004), q(w + .05, y - .003, z - .004)], white)
        for u, f in ((west, 1), (lambda v: east, -1)):   # glass sides that stand above the steps
            p = [q(u(a) , a, 0), q(u(b), b, 0), q(u(b), b, top + 1.1), q(u(a), a, 1.1)]; s.sheet(p if f > 0 else p[::-1], glass)
            if fine: s.beam(p[3], p[2], .07, steel); [s.beam(q(u(v) , v, 0), q(u(v), v, 1.1 + (v - a) / (b - a) * top), .06, steel) for v in np.linspace(a, b, 7)]
        s.face([q(west(b), b, 0), q(west(b), b, top), q(east, b, top), q(east, b, 0)], glass); s.sheet([q(west(b), b, top), q(east, b, top), q(east, b, top + 1.1), q(west(b), b, top + 1.1)], glass)
        m = b - .35; S_ = lambda x0, x1, y0, y1, z0, z1, t: s.box(x0 - u0, x1 - u0, y0 - v0, y1 - v0, z0, z1, t); S_(-43.6, -31.4, b, 174.0, 0, 3.0, white); S_(-44.4, -30.6, b, 175.4, 3.0, 3.35, red)
        if fine:
            for i in range(9): x = -43.1 + i * 1.32; S_(x, x + 1.0, 174.0, 174.03, 1.05, 2.3, lit); S_(x - .08, x + 1.08, 174.0, 174.35, .92, 1.0, steel)
            for f in (.34, .67):   # rails that divide the flight
                pts = [(west(v) * (1 - f) + east * f - u0, v - v0, (v - a) / (b - a) * top + .95) for v in (a + .1, b - .3)]; s.beam(*pts, .05, steel); [s.beam((pts[0][0] * (1 - k) + pts[1][0] * k, pts[0][1] * (1 - k) + pts[1][1] * k, (pts[0][2] * (1 - k) + pts[1][2] * k) - .95), (pts[0][0] * (1 - k) + pts[1][0] * k, pts[0][1] * (1 - k) + pts[1][1] * k, pts[0][2] * (1 - k) + pts[1][2] * k), .045, steel) for k in np.linspace(0, 1, 7)]
        return s
    part('red steps', (make(27, True), 130), (make(9, False), 600), (make(3, False), 1600)); x, y = xy(u0, v0); put('red steps', x, y, UP, seed=130); return a_row


def a_row(i): return 161 + 11.4 / 27 * (i + .5), 4.9 / 27 * (i + 1)


def people():
    """Six who sit and four who stand, in clothes of different colours."""
    skins = [tone(c, 'matt') for c in ('e3b595', 'c58c66', '8a5a3c', 'f0c8ab', '5e3b28')]; tops = [tone(c, 'matt') for c in ('b5262c', '23406e', 'e6e2d8', '1c1d20', '4a7a56', 'd9a12b', '6a4a8a', '7c8a94')]; legs = [tone(c, 'matt') for c in ('26344f', '1b1c1f', '8d7f69', '4a5568')]; hairs = [tone(c, 'matt') for c in ('1a1411', '4a2f1c', 'a8793d', '77726c')]; shoe = tone('ece9e2', 'matt'); names = []
    def dressed(name, k, sit, hands, **o):
        """Shaped in one colour first; then the head, hands, hair, trousers and shoes get theirs by where they are, so that sleeves and trousers cover the limbs."""
        top, leg, bare, hair = tops[k % 8], legs[k % 4], skins[k % 5], hairs[k % 4]; c = Clay(top); H = (1.76, 1.64, 1.82, 1.58, 1.70)[k % 5]; body(c, H, skin=top, cloth=top, hair='long' if k % 2 else 'short', seat=.36 if sit else None, wear='none', hands=hands, **o); l = smooth(c, .011, 640, 190, 50)
        for m in l:
            z, y = m.v[:, 2], m.v[:, 1]; peak = z.max() if hands[0][2] < H * .9 and hands[1][2] < H * .9 or sit else z[np.abs(m.v[:, 0]) < .12].max(); face = y[(z > peak - .05) & (np.abs(m.v[:, 0]) < .14)].mean(); m.t[:] = top
            m.t[(z < .46) | (y > .13) & (z < .56) if sit else z < H * .52] = leg; m.t[z < .085] = shoe
            for h in hands: m.t[np.linalg.norm(m.v - (np.array(h) * H / 1.8 - ((0, 0, .86 * H / 1.8 - .36) if sit else (0, 0, 0))), axis=1) < .105] = bare
            head = (z > peak - .245) & (np.abs(m.v[:, 0]) < .13); m.t[head] = bare; m.t[head & ((z > peak - .07) & (y < face + .06) | (z > peak - (.24 if k % 2 else .17)) & (y < face - .035))] = hair
        part(name, *zip(l, (28, 80, 260)), shade=False); names.append(name)
    dressed('sitter 0', 0, True, hands=((-.20, .42, .98), (.20, .42, .98)), feet=((-.12, .02), (.12, .06)), head=(4, 0, 12)); dressed('sitter 1', 1, True, hands=((-.09, .40, 1.22), (.07, .40, 1.22)), feet=((-.09, .05), (.09, .04)), head=(-14, 0, 0)); dressed('sitter 2', 2, True, hands=((-.34, -.24, .88), (.34, -.24, .88)), feet=((-.16, .16), (.13, .0)), head=(14, 0, -20)); dressed('sitter 3', 3, True, hands=((-.18, .38, 1.02), (.30, .16, .95)), feet=((-.08, .08), (.14, .1)), head=(0, 0, -35))
    dressed('stander 0', 4, False, hands=((-.10, .38, 1.52), (.10, .38, 1.52)), feet=((-.11, .02), (.12, .06)), head=(10, 0, 0)); dressed('stander 1', 5, False, hands=((-.27, .06, .84), (.27, .10, .86)), feet=((-.10, .04), (.13, .0)), head=(12, 0, 25)); dressed('stander 2', 6, False, hands=((-.16, .22, 1.10), (.25, .14, .90)), feet=((-.13, .0), (.11, .08)), head=(0, 0, -30)); dressed('stander 3', 7, False, hands=((-.42, .30, 1.62), (.24, .10, .90)), feet=((-.12, .02), (.13, .10)), head=(6, 0, 10)); return names


def build():
    # the chairs and umbrellas are shaped in squares.py, the two bronze figures in statues.py; a seed from 128 on: lit by the screens at night
    booth(); names = people(); g = np.random.default_rng(47); west = lambda v: np.interp(v, [157.1, 174.3], [-40.9, -45.2])
    for i in range(1, 27, 2):   # rows on the steps, fuller in the middle and higher up
        v, z = a_row(i); u = west(v) + .6
        while u < -31.2:
            u += g.choice([.62, .66, .72, 1.3, 2.2, 3.1], p=[.24, .2, .16, .16, .14, .10])
            if u > -31.2 or abs((u - west(v)) / (-30.45 - west(v)) - .34) < .05 or abs((u - west(v)) / (-30.45 - west(v)) - .67) < .05: continue
            x, y = xy(u, v + .10); put(names[g.integers(4)], x, y, DOWN + g.uniform(-14, 14), z=z, seed=128 + int(g.integers(120)))
    dark, pale, bronze = tone('4d4a49', 'stone'), tone('a39d95', 'stone'), tone('b9a99a', 'stone')
    s = Solid(); s.moulded(2.6, 2.6, [(0, 0), (0, .16)], pale); s.moulded(1.62, 1.62, [(0, .16), (0, .75), (-.06, .82)], pale); s.moulded(1.28, 1.28, [(0, .8), (0, 1.75), (.09, 1.86), (.09, 1.95)], pale); part('duffy base', (s, 400)); put('duffy base', -2953.5, 3230.9, DOWN, seed=129); put('duffy', -2953.5, 3230.9, DOWN, z=1.95, seed=140)
    s = Solid(); s.moulded(2.2, 2.2, [(0, 0), (0, .15)], dark); s.moulded(1.08, 1.4, [(0, .15), (0, 2.0), (.1, 2.1), (.1, 2.24)], dark); part('cohan base', (s, 400)); put('cohan base', -2964.9, 3201.9, DOWN, seed=129); put('cohan', -2964.9, 3201.9, DOWN, z=2.24, seed=141)
    s = Solid(); s.moulded(9.0, 1.5, [(-.06, 0), (0, .06), (0, .42), (-.04, .46)], dark); s.moulded(5.2, .55, [(0, .46), (0, .84), (-.05, .88)], dark, y=-.35); part('long bench', (s, 250))
    benches = [(-36.5, 146, 0), (-35.0, 137, 0), (-33.5, 121, 0), (-30.6, 84, 0), (-28.4, 70, 0), (-26.5, 54, 0), (7.2, -74, 0), (10.0, -90, 0), (11.8, -101, 0), (22, -131, 0)]
    for u, v, t in benches:
        x, y = xy(u, v); put('long bench', x, y, 60.76 + 9.5, seed=129)
        for k in range(int(g.integers(3, 8))): d = g.uniform(-4, 4); side = g.choice([-1, 1]); a = np.radians(60.76 + 9.5); q = (np.cos(a), np.sin(a)); f = (-np.sin(a), np.cos(a)); put(names[g.integers(4)], x + q[0] * d + f[0] * side * .5, y + q[1] * d + f[1] * side * .5, 60.76 + 9.5 + (0 if side > 0 else 180) + g.uniform(-20, 20), z=.10, seed=128 + int(g.integers(120)))
    for u, v in [(-40, 141), (-38.5, 131), (-36, 116), (-33.5, 92), (-32.5, 77), (-30, 62), (-27.5, 46), (5.5, -68), (8.5, -82), (13.8, -96), (20.5, -126), (24.6, -138)]:
        x, y = xy(u + g.uniform(-.6, .6), v); put('chairs red', x, y, g.uniform(0, 360), seed=129); put('umbrella teal', x, y, seed=129) if g.random() < .5 else None
        for k in range(int(g.integers(1, 5))): put(names[4 + g.integers(4)], x + g.uniform(-4, 4), y + g.uniform(-4, 4), g.uniform(0, 360), seed=128 + int(g.integers(120)))
    for k in range(34): u, v = g.uniform(-43, -31), g.uniform(143, 157); x, y = xy(u, v); put(names[4 + g.integers(4)], x, y, (UP if g.random() < .45 else DOWN) + g.uniform(-40, 40), seed=128 + int(g.integers(120)))
    screens()
