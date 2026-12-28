"""Statues of the city, shaped by hand in clay (clay.py) after what is commonly known of them: poses and outlines are meant to be recognized, faces and dress are only hinted at. None is a scan or a copy of a picture. They stand without their pedestals, feet at 0, in the size of the usual statue."""
import numpy as np

from clay import Clay, body, horse, rot, smooth, tidy
from kit import Mesh, Solid, part, shaded, tone, unit

BRONZE, DARK, GREEN, GOLD, IRON = tone('66583e', 'bronze'), tone('4a4032', 'bronze'), tone('5d8573', 'bronze'), tone('d9a441', 'gold'), tone('2e3033', 'metal'); MARBLE, PINK, GREY, RED = tone('cfc9bc', 'stone'), tone('b0988c', 'stone'), tone('9a9893', 'stone'), tone('8e2f22', 'metal')
V = lambda *v: np.array(v, float)


def cast(name, c, step=.014, faces=(1020, 280, 64), far=(45, 140, 700), more=None, reach=None, whole=False):
    """`more` adds straight things (a Solid): a sword, a cross."""
    l = smooth(c, step, *faces, reach=reach)
    if more: m = shaded(more.mesh(30)); l = [a + m if i < 2 or whole else a for i, a in enumerate(l)]
    part(name, *zip(l, far), shade=False)


def sword(s, a, b, t): a, b = V(*a), V(*b); s.beam(a, b, .035, t, .015, True); d = unit(b - a); h = a + d * .14; q = unit(np.cross(d, (0, 0, 1.))); s.beam(h - q * .09, h + q * .09, .025, t, .025, True)


def wing(c, root, tip, back, wide, melt=.03, n=7, thick=.05, t=None):
    """A wing: an arm of bone from root to tip, and long feathers that hang from it towards `back`."""
    root, tip, back = V(*root), V(*tip), V(*back); mid = root * .55 + tip * .45 - unit(back) * np.linalg.norm(tip - root) * .16; pts = lambda u: root * (1 - u) ** 2 + 2 * u * (1 - u) * mid + tip * u * u; nn = unit(np.cross(tip - root, back)); c.limb([pts(u) for u in (0, .25, .5, .75, 1)], [thick * 1.6, thick * 1.5, thick * 1.2, thick, thick * .5], melt, t)
    for i in range(n): u = (i + .5) / n; p = pts(u); w = wide * (.62 + .55 * np.sin(u * 2.4)) * (1 if u < .85 else .9); d = unit(back + (tip - root) * (u * .9 - .05) * .8); c.limb([p, p + d * w * .55 + nn * .02, p + d * w], [thick * 1.2, thick * 1.35, thick * .75], melt * .45, t, flat=(tuple(nn), .42))
    for i in range(n - 1): u = (i + 1) / n; p = pts(u); d = unit(back + (tip - root) * u * .5); c.limb([p, p + d * wide * .42 + nn * .03], [thick * 1.0, thick * .8], melt * .5, t, flat=(tuple(nn), .55))


def men():
    c = Clay(BRONZE); body(c, 2.6, hands=((-.25, .10, .86), (.17, .27, 1.16)), feet=((-.12, .0), (.13, .12)), beard=True, head=(0, 0, -8)); cast('man', c)
    c = Clay(BRONZE); body(c, 2.6, hands=((-.40, .34, 1.62), (.26, .16, .98)), feet=((-.12, .14), (.13, -.04)), wear='coat', hair='curls', head=(4, 0, 8)); cast('man speaking', c)
    c = Clay(BRONZE); body(c, 2.6, hands=((-.46, .30, 1.42), (.44, .22, 1.12)), feet=((-.15, .22), (.15, -.16)), wear='none', hair='curls', head=(0, 0, 14)); cast('athlete', c, faces=(900, 240, 64))
    c = Clay(BRONZE); W = body(c, 2.7, hands=((-.17, .30, 1.13), (.26, .13, .92)), feet=((-.12, .02), (.12, .13)), wear='coat', head=(0, 0, 10)); cloak(c, W, 1.5); cast('man cloak', c)
    c = Clay(BRONZE); body(c, 2.6, hands=((-.23, .52, .98), (.24, .50, 1.00)), feet=((-.13, .10), (.12, .02)), seat=.86, wear='suit', head=(3, 0, 0), beard=True); cast('seated man', c, more=chair(.86))
    c = Clay(BRONZE); body(c, 2.6, hands=((-.44, .12, 1.93), (.25, .22, 1.02)), wear='robe', hair='long', head=(-6, 0, 12), hem=.05); c.limb([(-.70, .19, 2.70), (-.68, .19, 3.0)], [.03, .05], .02); c.ball((-.68, .19, 3.12), (.10, .10, .14), .03); cast('robed woman', c)
    c = Clay(BRONZE); body(c, 1.9, at=(0, 0, -1.33)); c.l.append(cutoff(0.)); c.limb([(0, -.01, -.02), (0, -.01, .10)], [.13, .11], .05); cast('bust', c, .009, (840, 220, 48), (30, 90, 320))
    c = Clay(BRONZE); body(c, 1.35, hands=((-.21, .02, 1.02), (.21, .02, 1.02)), feet=((-.17, 0), (.17, .03)), wear='none', hair='long', head=(-12, 0, 0), elbows=((-1, -.25, 0), (1, -.25, 0)), wide=.95); c.cloth([(.52, 0, -.03, .235, .20), (.75, 0, 0, .155, .125), (.84, 0, 0, .125, .095)], .03, folds=6, deep=.12); c.limb([(0, -.095, 1.24), (.03, -.17, 1.14), (.05, -.20, 1.02)], [.035, .035, .015], .02); cast('girl', c, .009, (900, 260, 60), (40, 110, 320))


def cutoff(z):   # everything below a height goes
    f = lambda p: p[..., 2] - z; return f, V(-9, -9, -9), V(9, 9, z), .004, BRONZE, True


def cloak(c, W, k, low=.18):
    p = lambda z, x, y, a, b: (W((0, 0, z))[2], *W((x, y, 0))[:2], a * k, b * k); c.cloth([p(low, 0, -.17, .30, .16), p(.75, 0, -.13, .27, .13), p(1.25, 0, -.08, .22, .12), p(1.48, 0, -.03, .15, .10)], .03, folds=6, deep=.12, swing=.6); [c.limb([W((e * .20, -.02, 1.47)), W((e * .06, .12, 1.45))], [.07, .03], .04) for e in (-1, 1)]


def chair(seat): s = Solid(); s.box(-.42, .42, -.52, .24, 0, seat - .10, BRONZE, 'd'); s.box(-.42, .42, -.56, -.44, seat - .10, seat * 1.9, BRONZE, 'd'); [s.box(e * .40 - .05, e * .40 + .05, -.44, .26, seat - .10, seat * 1.3, BRONZE, 'd') for e in (-1, 1)]; return s


def soldiers():
    c = Clay(BRONZE); s = Solid(); W = body(c, 2.3, hands=((-.22, .30, 1.22), (.17, .24, .92)), feet=((-.15, .22), (.14, -.16)), wear='suit', hat='helmet', hair='short', head=(2, 0, 0)); gear(c, W, 1.28); s.beam(W((.34, .10, .70)), W((-.33, .38, 1.52)), .055, BRONZE, .07, True); s.beam(W((-.33, .38, 1.52)), W((-.50, .45, 1.75)), .022, BRONZE, .03, True); cast('doughboy', c, more=s)
    c = Clay(BRONZE); s = Solid(); W = body(c, 2.4, hands=((-.05, .25, 1.12), (.07, .26, 1.00)), feet=((-.13, .02), (.13, .10)), wear='coat', hat='cap', beard=True); s.beam(W((.0, .31, .03)), W((.0, .26, 1.22)), .05, BRONZE, .055, True); c.limb([W((-.18, -.13, 1.42)), W((.18, -.13, 1.42))], [.09, .09], .02); cast('soldier', c, more=s)
    c = Clay(DARK); W = body(c, 2.4, hands=((-.24, .12, .86), (.24, .16, .96)), feet=((-.14, .0), (.14, .14)), wear='coat', hat='fedora', head=(0, 0, 10)); s = Solid(); s.beam(W((.26, .18, .02)), W((.25, .17, .96)), .035, DARK, .035, True); cast('cohan', c, more=s)   # hat and cane
    c = Clay(BRONZE); W = body(c, 2.45, hands=((-.13, .22, .98), (.13, .22, .98)), feet=((-.13, .02), (.13, .04)), wear='long', hair='short'); s = Solid(); x = tone('6f7a70', 'stone'); s.block(1.0, .34, 0, .5, x, 0, -.62); s.moulded(.62, .22, [(0, .5), (-.05, 3.55), (-.05, 3.6)], x, 0, -.62); [s.box(*q, x) for q in ((-1.02, 1.02, -.72, -.52, 3.55, 3.95), (-.22, .22, -.73, -.51, 3.6, 5.05))]
    ring = [[(r * np.cos(a), y, 3.75 + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 15)[:-1]] for r, y in ((.80, -.54), (.62, -.54), (.62, -.70), (.80, -.70), (.80, -.54))]; [s.face([p[i], q[i], q[(i + 1) % 14], p[(i + 1) % 14]], x) for p, q in zip(ring, ring[1:]) for i in range(14)]; cast('duffy', c, more=s, far=(45, 160, 700))
    c = Clay(DARK); W = body(c, 2.1, hands=((-.22, .02, .84), (.19, .42, 1.13)), feet=((-.10, .24), (.10, -.18)), wear='none', hair=None, head=(6, 0, 0), wide=.88, lean=9); c.cloth([(.62, 0, .02, .20, .20), (.90, 0, .0, .20, .17), (1.16, 0, .0, .19, .14)], .03, folds=5, deep=.12); c.limb([W((-.18, .02, 1.46)), W((.0, .16, 1.30)), W((.17, .10, 1.05))], [.05, .045, .05], .02); c.limb([W((-.20, -.10, 1.44)), W((-.18, -.18, 1.05)), W((-.10, -.20, .72))], [.06, .09, .05], .03); s = Solid(); s.pipe([W((.26, .56, .0)), W((.21, .46, 1.18)), W((.19, .43, 1.50))], [.028, .025, .022], 6, DARK); cast('gandhi', c, more=s)


def gear(c, W, k):   # belt, pack, puttees
    c.limb([W((-.17, .02, 1.02)), W((0, .13, 1.02)), W((.17, .02, 1.02)), W((0, -.13, 1.02)), W((-.17, .02, 1.02))], .034 * k, .01); [c.slab(W((x, .12, 1.02)), (.04 * k, .035 * k, .045 * k), .01, .01) for x in (-.10, .10)]; c.slab(W((0, -.19, 1.28)), (.14 * k, .075 * k, .17 * k), .03, .02)


def riders():
    for name, arm, hat, cl in (('rider arm out', (-.18, .62, 1.52), None, True), ('rider', (-.13, .34, 1.12), 'slouch', False)):
        k = 1.62; c = Clay(BRONZE); H = horse(c, k, legs='walk' if cl else 'paw', head=(10, .05)); up = 1.60 * k - .90 * 1.72; b = 3.1 / 1.8
        W = body(c, 3.1, at=(0, -.06 * k, up), hands=(arm if name == 'rider' else (.12, .34, 1.10), (.13, .34, 1.12) if name == 'rider' else (.42, .50, 1.36)), legs=(((-.30, .30, .70), (-.33, .20, .30)), ((.30, .30, .70), (.33, .20, .30))), wear='suit', hat=hat, beard=name == 'rider', head=(0, 0, -14 if cl else 6))
        [c.limb([W((e * .11, -.05, .93)), W((e * .28, .10, .72)), W((e * .30, .14, .52))], [.17, .15, .09], .05) for e in (-1, 1)]; [c.limb([W((e * .10, .34, 1.10)), H((e * .12, .80, 1.78)), H((e * .09, 1.28, 1.72))], .016 * k, .01) for e in (-1, 1)]
        if cl: c.cloth([(W((0, 0, .86))[2], 0, -.52, .52, .34), (W((0, 0, 1.2))[2], 0, -.28, .38, .22), (W((0, 0, 1.47))[2], 0, -.12, .27, .17)], .05, folds=6, deep=.12)
        s = Solid(); sword(s, W((-.20, .10, 1.0)), W((-.36, -.42, .40)), BRONZE); cast(name, c, .024, (1640, 500, 130), (60, 190, 900), s)
    # Sherman: gilded, a cloak behind him, Victory walking ahead with a palm branch
    k = 1.55; c = Clay(GOLD); H = horse(c, k, at=(.0, -.9, 0), legs='walk', head=(-6, .03), tail=.2); up = 1.60 * k - .90 * 1.72; W = body(c, 3.05, at=(0, -1.0, up), hands=((-.14, .34, 1.12), (.33, .12, .86)), legs=(((-.30, .30, .70), (-.33, .20, .30)), ((.30, .30, .70), (.33, .20, .30))), wear='suit', beard=True, head=(0, 0, 0))
    [c.limb([W((e * .11, -.05, .93)), W((e * .28, .10, .72)), W((e * .30, .14, .52))], [.17, .15, .09], .05) for e in (-1, 1)]; c.cloth([(W((0, 0, .72))[2], .05, -2.05, .55, .42), (W((0, 0, 1.15))[2], .02, -1.50, .40, .30), (W((0, 0, 1.47))[2], 0, -1.08, .27, .18)], .06, folds=6, deep=.14)
    N = body(c, 2.95, at=(.75, 1.75, 0), hands=((-.16, .50, 1.52), (.24, .20, 1.05)), feet=((-.10, .26), (.10, -.16)), wear='robe', hair='long', hem=.18, head=(-4, 0, 0)); [wing(c, N((e * .07, -.13, 1.40)), N((e * .42, -.42, 2.12)), (e * .10, -.45, -1.0), 1.0, .04, 6, .075) for e in (-1, 1)]; c.limb([N((.24, .22, 1.02)), N((.30, .16, 1.5)), N((.40, .05, 1.95))], [.02, .09, .03], .02, flat=((0, 1, 0), .3)); cast('sherman', c, .025, (1850, 600, 160), (70, 220, 1200))


def animals():
    c = Clay(BRONZE); b, l = c.ball, c.limb   # the eagle's wings are half spread; it looks to one side
    b((0, 0, .62), (.15, .17, .27), .05, turn=(-18, 0, 0)); b((0, .08, .80), (.105, .11, .14), .06); b((.01, .13, .99), (.066, .085, .072), .04); l([(.02, .20, .99), (.03, .262, .975), (.03, .272, .935)], [.030, .020, .008], .012); [wing(c, (e * .10, -.02, .84), (e * .62, -.12, 1.32), (e * .12, -.05, -1.), .72, .03, 7, .048) for e in (-1, 1)]; l([(0, -.12, .42), (0, -.24, .14)], [.10, .12], .05, flat=((0, 1, .4), .35)); [l([(e * .08, .02, .44), (e * .09, .06, .20), (e * .09, .06, .06)], [.080, .055, .028], .03) for e in (-1, 1)]
    [l([(e * .09, .05, .05), (e * .09 + d, .14, .02)], [.022, .014], .01) for e in (-1, 1) for d in (-.04, 0, .04)]; b((0, .02, -.06), (.26, .24, .10), .02); c.l.append(cutoff(0.)); cast('eagle', c, .010, (800, 280, 64), (50, 150, 600))
    # one of the Library's lions, lying, in pink marble; 3.4 m long
    c = Clay(PINK); b, l = c.ball, c.limb; b((0, -.30, .62), (.46, .95, .50), .12); b((0, .45, .74), (.45, .55, .56), .15); [b((e * .32, -.88, .50), (.24, .52, .47), .10) for e in (-1, 1)]; [l([(e * .36, .55, .50), (e * .38, .95, .22), (e * .37, 1.52, .17)], [.23, .185, .165], .08) for e in (-1, 1)]; [b((e * .37, 1.60, .15), (.18, .21, .15), .05) for e in (-1, 1)]; [l([(e * (.37 + d), 1.80, .16), (e * (.37 + d), 1.80, .02)], .016, .02, cut=True) for e in (-1, 1) for d in (-.07, .0, .07)]; [l([(e * .50, -.62, .16), (e * .54, -.20, .13), (e * .52, .10, .12)], [.17, .13, .12], .06) for e in (-1, 1)]
    l([(0, -1.18, .45), (.30, -1.36, .16), (.62, -1.05, .11), (.72, -.60, .11)], [.10, .075, .07, .10], .05); b((0, .92, 1.42), (.27, .30, .30), .06); b((0, 1.17, 1.32), (.165, .20, .155), .06); b((0, 1.30, 1.38), (.085, .085, .05), .03); [b((e * .115, 1.13, 1.49), (.048, .05, .036), .03, cut=True) for e in (-1, 1)]; [b((e * .115, 1.105, 1.49), .036, .01) for e in (-1, 1)]; l([(-.12, 1.31, 1.255), (0, 1.36, 1.27), (.12, 1.31, 1.255)], .014, .02, cut=True); b((0, 1.18, 1.17), (.10, .13, .05), .04); [b((e * .22, .92, 1.68), (.075, .05, .085), .03) for e in (-1, 1)]
    rng = np.random.default_rng(3); [l([p := V(.33 * np.sin(a) * r, .80 - .10 * r + (.12 if abs(np.sin(a)) < .5 else 0), 1.42 + .36 * np.cos(a) * r), p + V(.16 * np.sin(a), -.16 - .10 * rng.random(), -.14 * rng.random() - .06 + .12 * np.cos(a))], [.10, .055], .06) for r in (.75, 1.12) for a in np.linspace(-2.7, 2.7, 13)]; [l([(x, .90 + y, 1.16 - z * .2), (x * 1.1, .95 + y * .7, .96 - z * .2)], [.12, .06], .05) for z in (0, 1, 2) for x, y in ((-.27, 0), (-.09, .12), (.09, .12), (.27, 0))]; b((0, .62, 1.20), (.40, .36, .46), .10); c.l.append(cutoff(0.)); cast('lion', c, .026, (1400, 400, 100), (60, 170, 800))
    # Balto on his rock, in harness
    c = Clay(DARK); b, l = c.ball, c.limb; b((0, 0, .79), (.185, .38, .195), .06); b((0, .26, .79), (.190, .22, .25), .07); b((0, -.30, .79), (.165, .20, .20), .06); l([(0, .32, .90), (0, .49, 1.12)], [.20, .145], .06); b((0, .54, 1.18), (.118, .13, .108), .04); l([(0, .64, 1.15), (0, .765, 1.115)], [.066, .044], .03); [l([(e * .062, .51, 1.24), (e * .072, .50, 1.34)], [.034, .010], .02) for e in (-1, 1)]; b((0, .81, 1.13), .022, .01); [b((e * .048, .645, 1.19), .016, .01, cut=True) for e in (-1, 1)]
    [l([(e * .10, .30, .70), (e * .10, .29, .38), (e * .10, .32, .08), (e * .10, .37, .05)], [.095, .056, .042, .048], .03) for e in (-1, 1)]; [l([(e * .10, -.32, .74), (e * .105, -.24, .52), (e * .105, -.44, .32), (e * .105, -.38, .07), (e * .105, -.32, .05)], [.125, .080, .044, .040, .048], .03) for e in (-1, 1)]; l([(0, -.44, .90), (0, -.62, 1.05), (.03, -.58, 1.22), (.05, -.42, 1.24)], [.06, .095, .10, .045], .04); [l([(e * .15, .10, .72), (e * .165, .10, .84), (0, .10, .975)], .016, .008) for e in (-1, 1)]; l([(-.14, .36, .74), (0, .44, .72), (.14, .36, .74)], .018, .008); c.slab((0, .02, .0), (.30, .60, .05), .03, .02)
    bumps = lambda p: .006 * np.sin(p[..., 0] * 60 + 5 * np.sin(p[..., 1] * 11)) * np.sin(p[..., 2] * 34 + p[..., 1] * 22) * (p[..., 2] > .5); cast('balto', c, .011, (1000, 300, 80), (40, 120, 400))
    # The Charging Bull: 4.9 m long, head low and turned to its left, haunches gathered, tail like a whip
    c = Clay(tone('604a2c', 'bronze')); b, l = c.ball, c.limb; b((0, -.25, 1.66), (.60, 1.18, .60), .20); b((0, .66, 1.72), (.66, .70, .76), .22, turn=(-16, 0, 0)); b((0, .60, 2.30), (.36, .56, .32), .18); b((0, -1.22, 1.72), (.58, .62, .58), .20); [b((e * .36, -1.28, 1.52), (.30, .54, .56), .12) for e in (-1, 1)]; [b((e * .46, .74, 1.55), (.28, .42, .58), .12, turn=(12, 0, 0)) for e in (-1, 1)]; b((0, -.35, 1.24), (.42, .90, .30), .14); b((0, 1.02, 1.12), (.22, .40, .38), .15)
    l([(0, .95, 1.78), (-.14, 1.42, 1.46), (-.24, 1.68, 1.28)], [.62, .50, .36], .16); h = V(-.30, 1.86, 1.20); Q = rot(-52, 0, 24); P = lambda x, y, z: tuple(h + Q @ V(x, y, z)); c.limb([P(0, -.12, .08), P(0, .30, .0), P(0, .58, -.02)], [.38, .27, .205], .08); c.ball(P(0, .62, -.04), (.205, .15, .165), .05, turn=(-52, 0, 24)); c.limb([P(-.20, .02, .16), P(.20, .02, .16)], [.13, .13], .06)
    [c.limb([P(e * .22, .02, .20), P(e * .50, .06, .22), P(e * .64, .16, .42), P(e * .62, .26, .66)], [.105, .092, .062, .014], .04) for e in (-1, 1)]; [c.limb([P(e * .27, -.06, .06), P(e * .52, -.10, -.04), P(e * .62, -.06, -.12)], [.05, .085, .03], .03) for e in (-1, 1)]; [c.ball(P(e * .10, .74, .03), (.040, .045, .045), .03, cut=True) for e in (-1, 1)]; [c.ball(P(e * .215, .22, .12), .045, .02) for e in (-1, 1)]; c.limb([P(-.14, .72, -.13), P(0, .77, -.14), P(.14, .72, -.13)], .014, .02, cut=True)
    legs = [((-.46, .82, 1.30), (-.62, 1.10, .82), (-.60, 1.00, .28), (-.62, 1.06, .10)), ((.46, .80, 1.30), (.60, .72, .74), (.62, .92, .28), (.64, 1.00, .10)), ((-.36, -1.36, 1.30), (-.48, -1.02, .92), (-.50, -1.62, .58), (-.52, -1.44, .10)), ((.36, -1.40, 1.30), (.50, -1.30, .92), (.52, -2.02, .62), (.54, -1.98, .10))]
    for i, p in enumerate(legs): l(p, [.30, .19, .115, .115] if i < 2 else [.36, .24, .125, .115], .08); x, y, z = p[-1]; l([(x, y, .13), (x, y + .07, .05)], [.125, .15], .02)
    l([(0, -1.76, 2.02), (0, -2.02, 2.32), (.10, -2.10, 2.78), (.34, -1.86, 3.04), (.52, -1.60, 2.92), (.62, -1.46, 3.08)], [.10, .075, .060, .055, .060, .03], .06); [l([(.56, -1.54, 2.96), (.62 + d, -1.36 + d * .5, 3.18 - abs(d))], [.05, .02], .02) for d in (-.10, 0, .10)]; [b((e * .50, .22 - i * .22, 1.62), (.12, .07, .36), .05) for e in (-1, 1) for i in range(4)]; c.l.append(cutoff(0.)); cast('bull', c, .030, (1600, 480, 140), (60, 170, 800))


def famous():
    c = Clay(GREEN); W = body(c, 2.5, hands=((-.36, .34, 1.04), (.20, .30, .98)), feet=((-.10, .24), (.10, -.14)), wear='robe', hair='long', head=(10, 0, 0), hem=.10); [wing(c, W((e * .08, -.12, 1.40)), W((e * .85, -.34, 1.78)), (e * .10, -.25, -1.), 1.35, .04, 8, .062) for e in (-1, 1)]; cast('angel', c, .017, (1300, 400, 110), (60, 180, 800))
    c = Clay(MARBLE); W = body(c, 4.0, hands=((-.24, .20, .92), (.24, .08, .82)), feet=((-.12, .02), (.13, .13)), wear='coat', hair='short', head=(0, 0, 16)); cloak(c, W, 2.2, .10); cast('columbus', c, .025, (840, 260, 80), (90, 250, 1100))
    # Prometheus falls through a ring with the fire he stole; gilded, 5.5 m long
    c = Clay(GOLD); R = rot(62, 0, 0); m = Clay(GOLD); body(m, 5.0, hands=((-.42, .28, 1.86), (.60, .10, 1.10)), feet=((-.22, .30), (.16, -.28)), wear='none', hair='curls', head=(-25, 0, 10)); o = V(0, 0, 2.6); T = V(0, 0, 3.0); Q = rot(0, 0, 90) @ rot(-68, 0, 0)
    for f, lo, hi, k, t, cut in m.l: c.l.append(((lambda f: lambda p: f(((p - T) @ Q + o).astype(np.float32)))(f), V(-4, -3, .2), V(4, 3, 6), k, t, cut))
    q = lambda x, y, z: tuple(Q @ (V(x, y, z) * 5 / 1.8 - o) + T); c.limb([q(-.55, .35, 2.02), q(-.62, .42, 2.14)], [.14, .05], .05); c.limb([q(-.17, -.02, .98), q(0, .14, .94), q(.18, -.02, .92), q(.42, -.30, .72)], [.16, .16, .20, .12], .06); s = Solid(); ring = [(3.1 * np.cos(a), .15, 2.9 + 2.9 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 29)[:-1]]
    for i in range(28): s.beam(ring[i], ring[(i + 1) % 28], .30, GOLD, .10, up=(0, 1, 0))
    c.slab((0, 0, .25), (1.2, .8, .3), .1, .05); cast('prometheus', c, .036, (1300, 330, 110), (90, 260, 900), s)
    # Atlas: 4.6 m, on one knee's bend, the heavens as open rings on his shoulders
    c = Clay(BRONZE); W = body(c, 4.7, hands=((-.52, .02, 1.60), (.52, .02, 1.60)), feet=((-.20, .30), (.22, -.24)), wear='none', hair='curls', head=(14, 0, -10), wide=1.12, elbows=((-1, .1, -.6), (1, .1, -.6)), lift=-.10); c.cloth([(W((0, 0, .72))[2], *W((0, 0, 0))[:2], .55, .46), (W((0, 0, 1.0))[2], *W((0, 0, 0))[:2], .46, .36)], .06, folds=6, deep=.12); s = Solid(); o = V(*W((0, -.02, 2.42))); r = 2.05
    for n, w in ((V(0, 0, 1), .16), (V(1, 0, 0), .16), (V(0, 1, 0), .16), (unit(V(.25, .1, .9)), .34)):
        u = unit(np.cross(n, (.3, .8, .1))); v = np.cross(n, u); p = [o + r * (u * np.cos(a) + v * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 19)[:-1]]; [s.sheet([p[i] - n * w / 2, p[(i + 1) % 18] - n * w / 2, p[(i + 1) % 18] + n * w / 2, p[i] + n * w / 2], BRONZE) for i in range(18)]
    s.beam(W((-.80, 0, 1.52)), W((.80, 0, 1.52)), .16, BRONZE, .16, True); cast('atlas', c, .034, (1000, 300, 70), (90, 260, 900), s, whole=True)
    # Alice on her mushroom, with the Hatter and the White Rabbit
    c = Clay(DARK); c.cloth([(0, 0, 0, .55, .50), (.7, 0, 0, .30, .28), (1.05, 0, 0, .34, .32)], .1); c.ball((0, 0, 1.18), (1.30, 1.15, .26), .10); body(c, 2.35, at=(0, -.42, 1.28), hands=((-.46, .16, 1.10), (.46, .22, 1.04)), feet=((-.10, .10), (.12, .02)), seat=.34, wear='coat', hair='loose', head=(0, 0, 6)); [(c.cloth([(0, x, y, .24, .22), (z, x, y, .18, .17)], .05), c.ball((x, y, z + .04), (.50, .46, .13), .05)) for x, y, z in ((-1.25, .75, .50), (1.30, .80, .42), (.1, 1.15, .32))]
    body(c, 1.75, at=(-1.55, -.15, 0), turn=-50, hands=((-.15, .34, 1.12), (.2, .30, 1.10)), wear='coat', hat='top', wide=1.15); B = body(c, 1.30, at=(1.60, -.05, 0), turn=48, hands=((-.12, .30, 1.10), (.25, .1, .9)), wear='coat', hair=None, wide=1.2); [c.limb([B((e * .05, -.02, 1.75)), B((e * .08, -.05, 2.02)), B((e * .07, -.04, 2.22))], [.035, .055, .02], .02) for e in (-1, 1)]; cast('alice', c, .021, (1300, 400, 120), (50, 150, 500))


def things():
    s = Solid(); s.turned([(0, 2.55), (.17, 2.55), (.18, 2.45), (.145, 2.3), (.16, 1.2), (.20, .7), (.235, .1), (.24, -.35), (.20, -.45), (.08, -.50), (.07, -.58), (.10, -.66), (.05, -.74), (0, -.75)][::-1], 14, IRON); m = s.mesh(40); v = m.v; m = Mesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], m.f, m.t).moved(z=.95); m.f = m.f if m.v[m.f[0]].size else m.f; a = Solid(); [a.box(*(sorted((e * .24, e * .34))), -.85, .75, .0, .62, IRON) for e in (-1, 1)]; [a.box(*(sorted((e * .24, e * .34))), -.45, .45, .62, .90, IRON) for e in (-1, 1)]; [a.box(-.24, .24, y, y + .18, .15, .40, IRON) for y in (-.7, .45)]; [a.beam((-.44, y, .22), (.44, y, .22), .12, IRON, .12, True) for y in (-.55, .52)]; part('cannon', (m + a.mesh(), 200), shade=True)
    s = Solid(); s.pipe([(0, 0, .15), (0, 0, 2.5)], [.11, .08], 8, IRON, 'ab'); s.beam((-.75, 0, 2.2), (.75, 0, 2.2), .13, IRON, .13, True); s.pipe([(.95 * np.sin(a), 0, .95 - .85 * np.cos(a) + .02) for a in np.radians(np.linspace(-78, 78, 13))], [.03, .07, .08, .09, .1, .11, .12, .11, .1, .09, .08, .07, .03], 7, IRON); [s.sheet([(e * .74, .2, .70), (e * .74, -.2, .70), (e * .98, 0, 1.10)], IRON) for e in (-1, 1)]; s.pipe([(.17 * np.cos(a), 0, 2.66 + .17 * np.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .035, 5, IRON, closed=True); part('anchor', (s, 200))
    # Modern sculpture has no usual shape: three simple ones
    s = Solid(); r = lambda x, z, a, w: [(x + w * np.cos(a) * i, j * .10, z + w * np.sin(a) * i) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; s.beam((-1.1, 0, 0), (.3, .1, 3.2), .34, RED, .34, True); s.beam((1.2, .3, 0), (-.2, 0, 2.7), .34, RED, .34, True); s.beam((-1.2, -.2, 1.5), (1.5, .2, 2.5), .30, RED, .30, True); part('beams', (s, 260))
    c = Clay(BRONZE); c.limb([(-.5, 0, .3), (-.6, .1, 1.3), (0, .15, 2.1), (.55, 0, 1.6), (.35, -.1, .9), (.5, .1, .25)], [.34, .30, .36, .28, .22, .34], .15); c.ball((.05, .1, 1.3), .16, .10, cut=True); c.l.append(cutoff(0.)); cast('loops', c, .025, (420, 140), (60, 260))


def build():
    for f in (men, soldiers, riders, animals, famous, things): f()
