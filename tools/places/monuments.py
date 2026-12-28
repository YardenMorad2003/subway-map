"""The other monuments of the city's parks: some 500 statues, busts, flagstaffs, steles, boulders with a tablet, fountains and sundials.

From the list of monuments of NYC Parks (NYC Open Data, 6rrm-vxj9). The list has no pictures and no shapes, so:
  measured   where each stands; how high the figure, pedestal, stele, boulder or whole is, where the list says so (about half of them); what kind of thing it is and its stone, from the words of the list
  a guess    the pose and dress (one of the figures of statues.py that fits the words), the outline of the stone, all sizes the list leaves out, and which way it looks: to the nearest road within 60 m, else south
Left out: what the list puts indoors, in store, on a wall, gate or pavement, plain plaques, and whatever stands within the circles of DONE, because squares.py and rides.py draw that.
What would stand in a road or a building (site/data/g and d) is moved by up to 9 m, or left out if there is no room."""
import json
import os
import re
import subprocess
import urllib.request

import numpy as np

from clay import Clay, smooth
from kit import Solid, part, place, put, tone
from statues import cutoff

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('PLACES_WORK', '/tmp/w')
# Drawn by squares.py, rides.py and times.py: x, y and how far around, in map metres
DONE = dict(union=(-3440, 655, 130), washington=(-3995, 100, 120), columbus=(-2670, 4235, 90), bryant=(-2805, 2621, 110), herald=(-3176, 2265, 60), greeley=(-3240, 2062, 50), bowling=(-5356, -2710, 70), plaza=(-1950, 3835, 100), brooklyn_plaza=(-1690, -6270, 140), times=(-2940, 3220, 130), unisphere=(8864, 1821, 110),
            bethesda=(-1760, 4921, 50), city_hall=(-4821, -1981, 40), martyrs=(-2157, -4242, 60), rockefeller=(-2350, 3200, 110), library=(-2670, 2560, 60), lincoln=(-2870, 4720, 60), riverside=(-2190, 6880, 40), wall_street=(-5290, -2660, 40))

STONES = dict(grey='aba79e', pink='b0988c', dark='5a5856', light='d6cdba'); GREY, PINK, DARK, LIGHT = S = [tone(c, 'stone') for c in STONES.values()]
BRONZE, GREEN, IRON, GOLD, WHITE = tone('66583e', 'bronze'), tone('5d8573', 'bronze'), tone('2e3033', 'metal'), tone('d9a441', 'gold'), tone('d9dbd8', 'metal'); WATER, SPRAY, ROCK, FLAG, STEEL = tone('4c6a68', 'water'), tone('ffffff', 'spray'), tone('8b867d', 'rock'), tone('ffffff', 'flag'), tone('6b4634', 'rock')


# --- shapes: q is 0 for near and 1 for far ---
def plate(s, w, h, y, z, t=BRONZE, x=0.): s.block(w, .04, z, z + h, t, x, y + .02, 'b')
def pedestal(q, w, d, h, t, steps=2, sign=True):
    """A die between a moulded foot and cap on steps; its front carries a bronze tablet."""
    s = Solid(); z = 0.
    if q: s.block(w + .7 if steps else w + .3, d + .7 if steps else d + .3, 0, .3 if steps else .12, t); s.block(w, d, .1, h, t); return s
    for i in range(steps): s.block(w + .5 + .6 * (steps - i), d + .5 + .6 * (steps - i), z, z + .17, t); z += .17
    k = min(1., h / 2); s.moulded(w, d, [(.18, z), (.18, z + .20 * k), (.06, z + .32 * k), (0, z + .34 * k), (0, h - .30 * k), (.05, h - .24 * k), (.16, h - .15 * k), (.16, h - .03), (.13, h)], t)
    if sign: plate(s, w * .6, min(w * .45, h * .3), d / 2, z + (h - z) * .42)
    return s

def bust_stand(q, t):
    s = Solid(); s.block(1.1, 1.1, 0, .18, t)
    if q: s.block(.6, .55, .18, 1.9, t); return s
    s.moulded(.50, .46, [(.14, .18), (.14, .36), (.03, .46), (0, .48), (-.03, 1.66), (.04, 1.72), (.10, 1.80), (.10, 1.88), (.07, 1.9)], t); plate(s, .32, .22, .225, 1.12); return s

def stele(q, w, h, d, t, top=0., sign=0, ears=False):
    """An upright slab on a foot. top: how much a gable rises; sign: 0 one tablet, 1 a small one low down, with room above; ears: a lower slab on each side."""
    s = Solid(); s.block(w + .5, d + .6, 0, .22, t); e = w / 2
    s.loft([[(-e, -d / 2, .22), (e, -d / 2, .22), (e, d / 2, .22), (-e, d / 2, .22)], [(-e, -d / 2, h - top), (e, -d / 2, h - top), (e, d / 2, h - top), (-e, d / 2, h - top)]], t)
    for y, k in ((d / 2, 1), (-d / 2, -1)): s.face([(e * k, y, h - top), (e * .45 * k, y, h - top * .15), (0, y, h), (-e * .45 * k, y, h - top * .15), (-e * k, y, h - top)], t)
    p = [(e, h - top), (e * .45, h - top * .15), (0, h), (-e * .45, h - top * .15), (-e, h - top)]
    [s.face([(b[0], -d / 2, b[1]), (a[0], -d / 2, a[1]), (a[0], d / 2, a[1]), (b[0], d / 2, b[1])], t) for a, b in zip(p, p[1:])]
    if ears: [s.block(w * .7, d * .8, 0, h * .66, t, x * w * .87, -.04) for x in (-1, 1)]; q or [plate(s, w * .48, h * .3, d * .4 - .04, h * .24, x=x * w * .87) for x in (-1, 1)]
    if not q or sign: plate(s, w * .68, h * (.42 if not sign else .22), d / 2, h * (.32 if not sign else .16))
    return s

def medallion(s, r, y, z, t):
    """A round bronze with a raised rim and a star."""
    a = np.arange(16) / 16 * 2 * np.pi; ring = lambda R, Y: [(-R * np.cos(v), Y, z + R * np.sin(v)) for v in a]; s.loft([ring(r, y), ring(r, y + .07), ring(r * .84, y + .07), ring(r * .80, y + .03)], t, 'b')
    p = [(-R * np.cos(v), z + R * np.sin(v)) for v, R in ((np.pi / 2 + k * np.pi / 5, r * (.62 if k % 2 == 0 else .26)) for k in range(10))]; [s.face([(0, y + .10, z), (*p[k][:1], y + .035, p[k][1]), (p[(k + 1) % 10][0], y + .035, p[(k + 1) % 10][1])], t) for k in range(10)]

def round_column(q, h, r, t, n=12):
    s = Solid(); n = 6 if q else n; s.block(r * 5, r * 5, 0, h * .05, t); s.block(r * 3.6, r * 3.6, h * .05, h * .16, t)
    s.turned([(r * 1.35, h * .16), (r * 1.35, h * .18), (r, h * .2), (r * .84, h * .93)] + ([] if q else [(r * .92, h * .935), (r * 1.3, h * .965)]), n, t, lids='b'); s.block(r * 2.7, r * 2.7, h * .965, h, t, skip=''); return s

def obelisk(q, t):
    s = Solid(); q or s.block(2.6, 2.6, 0, .25, t); s.block(1.9, 1.9, 0, .5, t); s.block(1.35, 1.35, .5, 1.5, t, ledge=.08); r = lambda e, z: [(-e, -e, z), (e, -e, z), (e, e, z), (-e, e, z)]; s.loft([r(.46, 1.5), r(.31, 7.4), r(.01, 8.)], t)
    if not q: plate(s, .8, .5, .675, .75)
    return s

def staff(q, base, h=12.):
    """A flagstaff. base: 0 an eight-sided stone, 1 stone steps and a bronze drum with garlands, 2 a plain foot."""
    s = Solid(); t = PINK if base == 1 else GREY; oct_ = lambda l, t: s.turned([(r / .924, z) for r, z in l], 8, t, lids='b', start=22.5)
    if base == 1:
        q or oct_([(2.6, 0), (2.6, .16)], t); oct_([(1.9, 0), (1.9, .5), (1.75, .56)] if not q else [(2, 0), (2, .55)], t); s.turned([(1.0, .56), (.95, .8), (.62, 1.0), (.62, 1.7), (.80, 1.82), (.74, 1.95), (.34, 2.15), (.26, 2.5), (.15, 2.7)] if not q else [(.95, .5), (.62, 1.), (.7, 1.9), (.15, 2.6)], 5 if q else 12, BRONZE)
        if not q: [s.turned([(.02, 1.02), (.12, 1.16), (.14, 1.45), (.03, 1.66)], 5, BRONZE, .62 * np.cos(a), .62 * np.sin(a)) for a in np.arange(5) / 5 * 6.2832]
    elif base == 0: oct_([(1.05, 0), (1.05, .25), (.62, .32), (.50, 1.15), (.40, 1.25)] if not q else [(1, 0), (.42, 1.25)], t); q or plate(s, .3, .3, .54, .55)
    else: s.turned([(.35, 0), (.30, .25), (.12, .5)], 6, t)
    n = 3 if q else 6; s.turned([(.085 if base < 2 else .07, .3), (.035, h)], n, WHITE); q or s.turned([(.01, h - .02), (.11, h + .09), (.01, h + .2)], 6, GOLD); return s

def flag(q):
    s = Solid(); n = [12, 4][q]; [s.sheet([(1.9 * i / n, 0, 0), (1.9 * (i + 1) / n, 0, 0), (1.9 * (i + 1) / n, 0, 1), (1.9 * i / n, 0, 1)], FLAG) for i in range(n)]; return s

def fountain(q, t):
    s = Solid(); n = 8 if q else 18; s.turned([(3.0, 0), (3.0, .42), (3.1, .45), (3.1, .55), (2.75, .55), (2.75, .3)], n, t); s.turned([(2.75, .40), (.3, .40)], n, WATER)
    s.turned([(.55, .3), (.40, .6), (.22, .9), (.26, 1.35), (.5, 1.5), (1.15, 1.8), (1.2, 1.88), (1.1, 1.88), (.9, 1.8)] if not q else [(.45, .3), (.25, 1.3), (1.2, 1.85)], n * 2 // 3, t); s.turned([(1.12, 1.84), (.05, 1.84)], n * 2 // 3, WATER)
    if not q: s.turned([(.22, 1.8), (.12, 2.2), (.2, 2.4), (.05, 2.6)], 8, t)
    s.turned([(.05, 2.4), (.10, 2.9), (.03, 3.2)], 4, SPRAY); [s.pipe([(1.15 * np.cos(a), 1.15 * np.sin(a), 1.86), (1.45 * np.cos(a), 1.45 * np.sin(a), 1.4), (1.6 * np.cos(a), 1.6 * np.sin(a), .42)], .03, 3, SPRAY) for a in np.arange(3 if q else 8) * 6.2832 / (3 if q else 8)]; return s

def basin(q): s = Solid(); s.turned([(.30, 0), (.30, .08), (.13, .16), (.12, .72), (.30, .86), (.34, .95), (.28, .95), (.1, .88)], 5 if q else 12, GREY); return s
def trough(q): s = Solid(); s.block(1.5, .9, 0, .12, GREY); s.moulded(1.2, .65, [(0, .12), (.06, .55), (.06, .62), (-.06, .62), (-.08, .5)], GREY, lid=False); s.face([(-.52, -.25, .52), (.52, -.25, .52), (.52, .25, .52), (-.52, .25, .52)], WATER); return s

def exedra(q, t):
    """A bench in a wide arc with a high back, open to the front, and a taller stone in its middle."""
    s = Solid(); n = 5 if q else 14; a = np.radians(np.linspace(205, 335, n + 1)); P = lambda r, i, z: (r * np.cos(a[i]), 1.6 + r * np.sin(a[i]), z)
    for i in range(n):
        for r0, z0, r1, z1 in ((3.25, 0, 3.25, 1.25), (3.25, 1.25, 2.95, 1.25), (2.95, 1.25, 2.9, .45), (2.9, .45, 2.35, .45), (2.35, .45, 2.4, 0)): s.face([P(r0, i, z0), P(r0, i + 1, z0), P(r1, i + 1, z1), P(r1, i, z1)], t)
    for i, k in ((0, 1), (n, -1)): p = [P(3.3, i, 0), P(3.3, i, 1.4), P(2.3, i, .95), P(2.3, i, 0)]; w = np.array((np.sin(a[i]), -np.cos(a[i]), 0)) * .3 * k; q or (s.sheet(p, t), s.sheet([np.add(v, w) for v in p], t), [s.sheet([p[j], p[j + 1], np.add(p[j + 1], w), np.add(p[j], w)], t) for j in range(3)])
    s.block(1.5, .5, 0, 2.1, t, 0, -1.55, ledge=.08); q or plate(s, .8, .8, -1.30, 1.0); return s

def bench(q): s = Solid(); s.block(2.6, .6, .42, .55, GREY, skip=''); [s.block(.28, .5, 0, .42, GREY, x) for x in (-.9, .9)]; s.block(2.6, .12, .55, 1.05, GREY, 0, -.24, ledge=.04); return s
def sundial(q):
    s = Solid(); n = 5 if q else 10; s.block(.8, .8, 0, .12, LIGHT); s.turned([(.24, .12), (.15, .24), (.13, .6), (.19, .8), (.13, .9), (.26, 1.0), (.26, 1.06)], n, LIGHT, lids='b')
    for t in ((1, 0, 0), (0, 1, 0), (.2, .6, .77)): t = np.array(t); u = np.cross(t, (.3, .5, .81)); u /= np.linalg.norm(u); v = np.cross(t, u) / np.linalg.norm(t); q or s.pipe([(0, 0, 1.42) + .30 * (u * np.cos(b) + v * np.sin(b)) for b in np.arange(10) / 10 * 6.2832], .018, 3, GREEN, closed=True)
    s.beam((0, .24, 1.12), (0, -.24, 1.74), .02, GREEN); return s
def urn(q): s = Solid(); s.moulded(.8, .8, [(.15, 0), (.15, .25), (0, .35), (0, 1.0), (.1, 1.1), (.1, 1.2)], LIGHT); s.turned([(.22, 1.2), (.12, 1.35), (.36, 1.7), (.40, 1.95), (.26, 2.1), (.33, 2.2), (.2, 2.3), (.03, 2.45)], 5 if q else 12, LIGHT); return s
def cross(q): s = Solid(); s.block(1.5, 1.0, 0, .3, GREY); s.block(1.0, .65, .3, .75, GREY); s.block(.40, .30, .75, 3.2, GREY); s.block(1.5, .28, 2.2, 2.6, GREY, skip=''); return s
def marker(q): s = Solid(); s.loft([[(-.45, -.3, 0), (.45, -.3, 0), (.45, .3, 0), (-.45, .3, 0)], [(-.42, -.27, .72), (.42, -.27, .72), (.42, .22, .42), (-.42, .22, .42)]], GREY, 'b'); n = np.array((0, .52, .85)) * .015; q or s.face([np.add(p, n) for p in ((-.32, -.18, .665), (.32, -.18, .665), (.32, .14, .469), (-.32, .14, .469))][::-1], BRONZE); q or s.face([np.add(p, n) for p in ((-.32, -.18, .665), (.32, -.18, .665), (.32, .14, .469), (-.32, .14, .469))], BRONZE); return s
def arch(q): s = Solid(); [(s.block(1.3, 1.0, 0, .3, LIGHT, x), s.block(.95, .7, .3, 4.0, LIGHT, x), q or plate(s, .6, 1.2, .35, 1.4, x=x)) for x in (-1.85, 1.85)]; s.block(5.0, .9, 4.0, 4.7, LIGHT, skip='', ledge=.0); s.loft([[(-2.9, -.55, 4.7), (2.9, -.55, 4.7), (2.9, .55, 4.7), (-2.9, .55, 4.7)], [(-2.2, -.4, 5.3), (2.2, -.4, 5.3), (2.2, .4, 5.3), (-2.2, .4, 5.3)], [(-1., -.3, 5.7), (1., -.3, 5.7), (1., .3, 5.7), (-1., .3, 5.7)]], LIGHT, 'b'); return s
def slabs(q): s = Solid(); [s.loft([[(x + c * a - d * b, y + d * a + c * b, z) for a, b in ((-w, -.06), (w, -.06), (w, .06), (-w, .06))] for z, w, x in ((0, w, x), (h, w * .7, x + l))], STEEL, 'b') for x, y, w, h, l, c, d in ((-.7, 0, .75, 3.2, .5, .94, .34), (.6, .2, .6, 2.4, -.5, .77, -.64), (.1, -.6, .9, 1.3, .1, .99, -.1))]; return s
def fish(q): s = Solid(); s.turned([(.5, 0), (.4, .3), (.09, .3), (.05, 5.)], 5, WHITE); s.pipe([(0, 0, 5), (.3, 0, 7.), (1.2, 0, 8.4), (2.4, 0, 8.6), (3.0, 0, 7.6), (2.4, 0, 6.6), (1.3, 0, 6.8)], .045, 3, WHITE); return s


def stone_with_tablet():
    c = Clay(ROCK); c.ball((0, -.05, .30), (.74, .46, .72), .12, turn=(0, 0, 12)); c.ball((.36, .02, .34), (.42, .38, .42), .15); c.ball((-.38, -.02, .28), (.42, .40, .50), .12); c.l.append(cutoff(0.)); c.l = [(*q[:4], ROCK, q[5]) for q in c.l]
    l = smooth(c, .035, 260, 70, bumps=lambda p: .035 * np.sin(p[..., 0] * 7 + 3 * np.sin(p[..., 2] * 5)) * np.sin(p[..., 1] * 8 + p[..., 2] * 6)); s = Solid(); r = lambda e, k: [(x * .27 * e, .44 - z * .06 + k, .55 + z * .19 * e) for x, z in ((1, -1), (-1, -1), (-1, 1), (1, 1))]; s.loft([r(1, -.16), r(1, .05)], BRONZE); s.face(r(1, .05), BRONZE); m = s.mesh(20)
    return l[0] + m, l[1] + m


def parts():
    P = lambda name, f, *a, far=(45, 420), reach=None, **k: part(name, *[(f(q, *a, **k), d) for q, d in enumerate(far)], step=(.01, .02), reach=reach)
    for n, t in zip(STONES, S):
        P(f'base {n}', pedestal, 1.15, 1.15, 2.4, t); P(f'bust stand {n}', bust_stand, t, far=(35, 260)); P(f'stele {n}', stele, 1.35, 2.3, .42, t, .0 if n in ('dark', 'pink') else .22, far=(40, 320))
    for n, t in zip(('grey', 'pink'), S): P(f'base high {n}', pedestal, 1.45, 1.45, 4.4, t, far=(60, 700))
    P('base long', pedestal, 1.75, 3.5, 3.4, GREY, 3, far=(70, 800)); P('base long high', pedestal, 1.75, 3.5, 5.4, GREY, 3, far=(70, 800))
    P('base low', pedestal, 1.3, 1.3, .7, GREY, 0, False, far=(35, 300)); P('stele wide', stele, 1.7, 2.8, .5, GREY, .2, 0, True, far=(45, 400)); P('column', round_column, 8., .42, GREY, far=(60, 800)); P('obelisk', obelisk, GREY, far=(60, 900))
    def relief(q): s = stele(q, 1.9, 3.0, .5, LIGHT, .25, 1); medallion(s, .52, .25, 2.05, BRONZE) if not q else plate(s, .4, 1.2, .25, 1.4); return s
    P('stele relief', relief, far=(45, 400)); P('ball', lambda q: (lambda s: (s.turned([(.5 * np.sin(a), .5 - .5 * np.cos(a)) for a in np.linspace(.05, 3.09, 4 if q else 8)], 5 if q else 12, BRONZE), s)[1])(Solid()), far=(45, 400))
    [P(f'flagstaff{n}', staff, k, far=(70, 900), reach=1.5) for k, n in enumerate(('', ' bronze', ' plain'))]; part('flag', (flag(0), 70), (flag(1), 700), shade=False)
    P('fountain', fountain, GREY, far=(60, 500)); P('drinking fountain', basin, far=(30, 150)); P('trough', trough, far=(40, 200)); P('exedra', exedra, LIGHT, far=(50, 400)); P('stone bench', bench, far=(40, 220)); P('sundial', sundial, far=(35, 200)); P('urn', urn, far=(40, 260)); P('cross', cross, far=(60, 350)); P('marker', marker, far=(35, 160)); P('memorial arch', arch, far=(60, 700)); P('slabs', slabs, far=(60, 400)); P('fishing pole', fish, far=(60, 500))
    a, b = stone_with_tablet(); part('boulder', (a, 45), (b, 260), shade=False)


# --- the list ---
def length(text):
    """Metres from 9'10", 8' 9 1/2", 25" and the like; None if there is none."""
    text = text.replace('’', "'").replace('”', '"').replace("''", '"'); m = re.match(r"""\s*(?:(\d+(?:\.\d+)?)?\s*([½¼¾])?\s*')?\s*(?:(\d+(?:\.\d+)?)?\s*(?:([½¼¾])|(\d)/(\d+))?\s*")?""", text); f = {'½': .5, '¼': .25, '¾': .75}
    if not m or not m[0].strip(): return None
    foot = float(m[1] or 0) + f.get(m[2], 0); inch = float(m[3] or 0) + f.get(m[4], 0) + (int(m[5]) / int(m[6]) if m[5] else 0)
    return (foot * .3048 + inch * .0254) or None


def sizes(text):
    """[(what, height, width)] of the parts a line of sizes speaks of; `what` is in small letters and may be empty."""
    out = []
    for bit in re.split(r';|\n|\.\s+(?=[A-Z])', text or ''):
        L = r"""(\d[\d\s.½¼¾/]*(?:'|"|’|”)(?:'|)?(?:\s*\d[\d\s.½¼¾/]*(?:"|”|''))?)"""
        h = re.search(r'\bh\.?\s*[:"]?\s*' + L, bit, re.I) or re.search(L + r'\s*h\b', bit, re.I); w = re.search(r'\b(?:w|diameter|dia|l)\.?\s*[:"]?\s*' + L, bit, re.I) or re.search(L + r'\s*(?:w|diam)', bit, re.I); what = re.match(r'[^:\d]*', bit)[0].lower(); a, b = h and length(h[1]), w and length(w[1])
        if a or b: out.append((re.sub(r'\b[hwdl]\s*$', '', what.strip()).strip(' ,'), a, b))
    return out


OUT = r"arsenal|lobby|gallery|indoor|inside|3rd floor|visitor cent|in storage|not available|removed|museum of|vestibule|conference room|main hall|roof of|south roof|golf course|poe cottage|recreation center|pool building|warehouse|auditorium"
FLAT = r"\bgates?\b|gate ?posts?|gatehouse|mural|mosaic|pavement|paver|walkway|medallions? embedded|set (in|into) (the )?(walk|ground|floor|wall|exterior|landing)|on (exterior |field house |building |brick |right |left |stone |concrete )*(wall|gate|building|fence)|(in|into) (the )?(concrete |brick )?wall|tapestry|cabinet|triumphal arch|temple|belfrey|building adorned|seawall|railing|floor piece|high relief on platform|^atop|paving|portrait of|clock|pylons surm|terrace$|handball|plaza with|house$|^medium relief|planter|trompe"
WOMEN = r"\b(eleanor roosevelt|harriet tubman|golda meir|gertrude stein|joan of arc|athena|jane|mary|lady|women|mother|elizabeth|virgin)\b"
FIGURE = r"figures?\b|figue|statues?\b|statuary|portrait sculpt|sculpture of|life-?size|group"


def what(r):
    """The kind of thing, from the words of the list; None for what is not drawn."""
    d = (r.get('descrip') or '').lower(); n = r['name'].lower(); a = n + ' ' + d; w = lambda p, t=d: re.search(p, t)
    if w(OUT, (r.get('location') or '').lower() + ' ' + d) or 'east flatbush people' in n: return None
    big = w(FIGURE) and not w(r'relief|plaque with|cut-?out|silhouette')
    if w(FLAT) and not (big and w(r'pedestal|plinth')) and not w('flagstaff|obelisk|stele|boulder|exedra|columns?'): return None
    if n.startswith('frederick douglass'): return 'man'
    if not d: return 'flagstaff' if 'flagst' in n else None
    if n.startswith('balto'): return 'balto'
    if w('^a hand'): return 'abstract'
    if n == 'group of bears': return 'beast'
    if n.startswith('alice in wonder'): return 'alice'
    if w('equestrian|mounted male|horse and rider'): return 'rider'
    if w('flagsta|flagpole|flag ?post|standard oc'): return 'flagstaff'
    if 'coqui' in d: return None
    if w('memorial arch'): return 'arch'
    if w('sarcophagus'): return 'relief'
    if w('cut-out|cutout in'): return 'stele'
    if w('shaft with bench'): return 'bench'
    if w('fishing pole'): return 'pole'
    if w('obelisk') and not w('cutout'): return 'obelisk'
    if w(r'\bcolumns?\b|^shaft|triangular shaft|granite shaft') and not w('stele|fountain|^standing'): return 'column'
    if w('exedra|round bench'): return 'exedra'
    if w('bust') and not w('relief|plaque|recessed') or w('^portrait bust|^bust'): return 'bust'
    if w('drinking fountain|bird bath'): return 'drinking'
    if w('trough|horse fountain'): return 'trough'
    if w('sundial|armillary'): return 'sundial'
    if w(r'\burns?\b'): return 'urn'
    if w(r'\bcannon|\bgun\b|howitzer|\bmortar'): return 'cannon'
    if w(r'\banchor\b') and not w('stele|incised|relief|boulder|plinth'): return 'anchor'
    if w('^carved cross|celtic cross$|cross on'): return 'cross'
    if w('eagles?') and not w(r'stele|column|figure|relief|incised|plaque') or w('^eagle|birds attacking'): return 'eagle'
    if w(r'\blions?\b', a) and not w('fountain|stele|plaque|relief'): return 'lion'
    if w(r'canine|\bpanthers?\b|tigress|lioness|\bdog\b|\bwolf\b|\bgoat\b|\bboar\b|\bbears?\b', a) and not w('drinking|figure \\(|attacking|plaque|tablet|stele'): return 'beast'
    if big or w('^standing|^seated|^portrait|soldier|doughboy') and not w('stele|plaque|tablet|cutout|relief'):
        if w('doughboy', a) or w('soldier|infantry|marine', a) and (r.get('dedicated') or '1920') > '1917': return 'doughboy'
        if w('winged|angel|victory'): return 'angel'
        if w('fountain'): return 'fountain figure'
        if w('elevated male'): return 'man'
        if w('two figures|group of|two upright|figures|^(bronze )?group|& group|two baseball'): return 'group'
        if w('seated') and not w(WOMEN, a) and not w('woman|female|girl'): return 'seated'
        if w(r'\b(girls?|child|children)\b') and not w('woman|mother|man '): return 'girl'
        if w(r'female|woman|goddess|mother', a) or w(WOMEN, a): return 'woman'
        if w('soldier|union army|volunteer|bugler|sentinel', a): return 'soldier'
        return 'man'
    if w('girls in circular pool'): return 'fountain figure'
    if w('fountain') and not w('stele'): return 'fountain' if not w('plaque|tablet') else None
    if w(r'steles?\b|slab|shaft|monolith|upright stone|honor roll|granite (marker|monument)|two-part|pylon'): return 'relief' if w('relief|figure') else 'wide' if w('tripart|three|flank|two (smaller|horiz)|side') else 'stele'
    if w('boulder|rock|cairn|natural stone|inscribed stone'): return 'boulder'
    if w('bench|seat'): return 'bench'
    if w('steel|composition|forms?\\b|abstract|openwork|construction|assemblage|sculptur|cylind|pieces|beams|lengths|tree trunk|vertical structure') and not w('plaque|tablet|relief'): return 'abstract'
    if w('plinth|pedestal|on base|marker on|set on|tablet on (stone|granite|concrete)'): return 'marker'
    return None


TALL = {'man': 2.6, 'man speaking': 2.6, 'man cloak': 2.7, 'athlete': 2.6, 'soldier': 2.4, 'doughboy': 2.3, 'robed woman': 2.6, 'seated man': 2.35, 'girl': 1.35, 'angel': 2.5, 'bust': .57, 'rider': 4.7, 'rider arm out': 4.7, 'eagle': 1.3, 'lion': 1.75, 'balto': 1.15, 'boulder': .95}   # metres at scale 1
STONE = [('dark', 'dark|black|quincy|polished gr|diabase|charcoal'), ('pink', 'pink|milford|stony creek|red gr|missouri|minnesota|swenson|rose'), ('light', 'limestone|marble|white|concrete|cast stone|sandstone|barre')]


def stand(r, kind, x, y, turn, seed):
    """Draws one monument at a place."""
    d = (r.get('descrip') or '').lower(); n = r['name'].lower(); m = (r.get('materials') or '').lower(); S_ = sizes(r.get('dimen')); rnd = np.random.default_rng(seed); lit = 128 + seed % 100 if kind in ('rider', 'column', 'obelisk') else seed % 100
    stone = next((k for k, p in STONE if re.search(p, m)), 'grey'); two = 'pink' if stone == 'pink' else 'grey'
    size = lambda p, i=1: next((s[i] for s in S_ if re.search(p, s[0]) and s[i]), None)
    total = size('total|overall|^$|^h$'); own = lambda usual, lo, hi, v=None: float(np.clip(v or usual, lo, hi))
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); at = lambda a, b: (x + a * c - b * s, y + a * s + b * c); P = lambda name, z=0., k=1., a=0., b=0., t=0.: put(name, *np.round(at(a, b), 1), round(turn + t), round(z, 2), round(k, 2), lit)
    def base(h, wide=False, f=2.4):
        """A pedestal about h metres high, wide enough for a figure of f metres; gives back the height of its top."""
        if h < .9 or not wide and h * 1.35 / 2.4 * 1.15 < f * .28: k = own(max(h / .7, f * .3), .7, 2.4); P('base low', 0, k); return .7 * k
        name, usual = ('base long high', 5.4) if wide and h > 4.3 else ('base long', 3.4) if wide else ('base ' + stone, 2.4) if h < 3.3 else ('base high ' + two, 4.4); k = own(max(h / usual, 0 if wide else f * .28 / 1.15), .62, 1.5); P(name, 0, k); return usual * k
    def figure(name, h, z, **k): P(name, z, h / TALL[name], **k)
    high = size('figure|statue|group|horse|sculpture'); foot = size('pedestal') or size(r'plinth|base|\bdie\b'); high = high * 12 if high and high < .3 else high   # 7" stands for 7'
    if kind in ('man', 'woman', 'seated', 'soldier', 'doughboy', 'angel', 'girl', 'group'):
        who = dict(woman='robed woman', seated='seated man', soldier='soldier', doughboy='doughboy', angel='angel', girl='girl').get(kind) or ['man', 'man speaking', 'man cloak'][rnd.integers(3)]
        if kind == 'man' and re.search('columbus', n): who = 'man cloak'
        if kind == 'man' and re.search('athlet|american boy|discus|nude|male figure|rocket', n + d): who = 'athlete'
        usual = 1.35 if kind == 'girl' else 2.9 if 'heroic' in d else 1.85 if re.search('(^|[^r]) life-?size', d) and 'over' not in d else 2.4; f = own(usual, .9, 5.5, high)
        on = foot or re.search('pedestal|plinth|base|boulder|rock', d)
        if total and not high: f = own(min(usual * 1.25, total * .55) if on else total, 1., 13.)
        p = foot or (total - f if total and total > f + .3 else None) or (f * .75 if on else 0.); z = base(own(p, .4, 6.6), f=f * (1.3 if kind == 'group' else 1)) if p > .25 else 0.
        if kind == 'group': k = own(z, 0, 1) and .45; k = max(k, .32 * f / 2.4); figure('man' if not re.search('wom|girl', d) else 'robed woman', f, z, a=k, t=-14); figure('athlete' if 'infantry' not in n else 'doughboy', f * .97, z, a=-k, t=16)
        else: figure(who, f, z)
    elif kind == 'rider':
        f = own(4.5, 3.4, 5.8, high); p = foot or (total and total - f) or 3.; z = base(own(p, 1.6, 6.), True); lit_ = re.search('washington|joan|bolivar|mart|jagiel', n); figure('rider arm out' if lit_ else 'rider', f, z)
    elif kind == 'bust': f = own(.8, .5, 1.3, size('bust')); p = own(foot or (total and total - f) or 1.7, .9, 3.2); k = max(p / 1.9, f * .8); p = k * 1.9; P('bust stand ' + stone, 0, k); figure('bust', f, p)
    elif kind == 'eagle': f = own(1.3, .6, 5.7, high or size('eagle') or (total if not foot else None)); z = base(own(1.3, .5, 4., size('stele') or foot), f=f); figure('eagle', f, z)
    elif kind == 'lion':
        f = own(1.3, .9, 2.6, high); rock = re.search('boulder|rock', d)
        if rock: P('boulder', 0, 2.4)
        z = 1.95 if rock else base(own(1.3, .5, 4., foot), True) if foot and foot > 1.5 else base(.6); figure('lion', f, z)
    elif kind == 'beast':
        if re.search('boulder|rock', d): P('boulder', 0, 2.1); z = 1.67
        else: z = base(own(1., .4, 2.5, foot), f=own(1.2, .9, 2., high) * 2.6)
        figure('balto', own(1.2, .9, 2., high), z, b=-.25 if z == 1.67 else 0.)
    elif kind == 'balto': P('boulder', 0, 1.7); P('balto', 1.35, 1., 0., -.28)
    elif kind == 'alice': P('alice')
    elif kind == 'flagstaff':
        grand = re.search('bronze (base|pedestal|figures|relief)|sculpt|ornament|figures|animal|garland|bas-relief', d) or (foot or 0) > 2; plain = re.search('attached to|on flag|standard', d); k = own(1.25 if grand else 1., .8, 1.9, (size('staff|pole|mast') or 0) / 12); name = 'flagstaff bronze' if grand else 'flagstaff plain' if plain else 'flagstaff'; P(name, 0, k)
        if re.search('stele|slab', d): P('stele ' + stone, 0, own(2., 1.2, 3.4, size('stele')) / 2.3, 0, -1.9 * k)
        w = 1.05 * k; put('flag', round(x, 1), round(y, 1), round(40 + rnd.uniform(-14, 14)), round(12 * k - w * 1.12, 2), round(w, 2), seed % 100)
    elif kind == 'column':
        h = own(8., 3., 31., size('column') or size('shaft') or total); k = h / 8.
        if h < 4.4 and 'column' not in d: return stand(dict(r, descrip=d.replace('shaft', 'stele')), 'stele', x, y, turn, seed)
        P('column', 0, k); top = 'eagle' if 'eagle' in d else 'ball' if re.search('globe|ball|sphere|orb', d) else 'robed woman' if 'figure' in d else None
        if top: P(top, h, own(k * 1.1, .7, 2.) / (1.4 if top == 'robed woman' else 1))
    elif kind == 'obelisk': P('obelisk', 0, own(5.5, 2.5, 22.8, size('obelisk') or total) / 8.)
    elif kind == 'exedra':
        P('exedra', 0, own(1.2, .8, 1.7, (size('exedra|^$|total', 2) or 0) / 6.2))
        if re.search('bust', d): figure('bust', .8, 2.1 * own(1.2, .8, 1.7, (size('exedra|^$|total', 2) or 0) / 6.2), b=-1.8)
        elif re.search('figure|statue', d): P('base grey', 0, .8, 0, -.2); figure('man', high and own(high, 1.8, 3.2) or 2.4, 1.92, b=-.2)
    elif kind in ('stele', 'wide', 'relief'):
        name, usual = dict(stele=('stele ' + stone, 2.3), wide=('stele wide', 2.8), relief=('stele relief', 3.))[kind]; h = own(usual * .85, .9, 6., size('stele|slab|shaft|marker|stone') or total); P(name, 0, h / usual)
        if re.search('eagle', d) and not re.search('relief|incised', d): figure('eagle', .8, h)
    elif kind == 'boulder': figure('boulder', own(1.15, .6, 2.6, size('boulder|stone|stele') or (total if total and total > .75 else None)), 0)
    elif kind == 'marker': P('marker', 0, own(.95, .7, 1.5))
    elif kind == 'cannon': z = base(.6); P('cannon', z)
    elif kind == 'abstract':
        name, usual = [('beams', 3.3), ('loops', 2.4), ('slabs', 3.2)][1 if re.search('flow|circular|form|globular|curv|knot', d) else 2 if re.search('plate|weather|cor-?ten|pieces|sheet', d + m) else rnd.integers(3)]; P(name, 0, own(2.6, 1., 7., total or high) / usual)
    elif kind == 'fountain figure': P('fountain', 0, own(1., .7, 1.6, (size('basin|pool|^$', 2) or 0) / 6.2)); figure('robed woman', own(1.7, 1.2, 2.6, high), 1.8 * own(1., .7, 1.6, (size('basin|pool|^$', 2) or 0) / 6.2))
    else: name, usual = dict(anchor=('anchor', 2.5), arch=('memorial arch', 5.7), pole=('fishing pole', 8.6), drinking=('drinking fountain', .95), trough=('trough', .62), sundial=('sundial', 1.75), urn=('urn', 2.45), cross=('cross', 3.2), bench=('stone bench', 1.05), fountain=('fountain', 3.2))[kind]; P(name, 0, own(1., .75, 1.5, (total or 0) / usual))


ROOM = dict(rider=2.8, group=1.4, fountain=3.2, exedra=3.2, alice=2.6, column=1.8, obelisk=1.6, flagstaff=1.6, arch=2.8, abstract=1.6, relief=1.2, wide=1.6, marker=.6, sundial=.6, drinking=.6)   # metres around it that have to be free
ROOM['fountain figure'] = 3.2
FACING = {'Admiral David Glasgow Farragut': 151}   # where the way is known: turn in degrees against the clock from north
CHECK = """import fs from 'fs'; import zlib from 'zlib'; const root = process.argv[1], { ROAD, streets } = await import(root + 'js/street-shapes.js'), { city, read } = await import(root + 'js/shapes.js');
const C = 2000, PX = .4, HALF = 64, N = HALF * 2 / PX, raw = s => new Uint8Array(zlib.inflateRawSync(Buffer.from(s, 'base64'))), files = {}, pack = (d, i, j) => { const f = `${root}data/${d}/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`; return (files[f] ||= fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {})[i + '_' + j]; };
const cells = new Map(), cell = (i, j) => { const k = i + '_' + j; if (cells.has(k)) return cells.get(k); const out = [], g = pack('g', i, j), d = pack('d', i, j), add = (v, ax, ay, bx, by, cx, cy) => out.push([v, ax + i * C, ay + j * C, bx + i * C, by + j * C, cx + i * C, cy + j * C]);
  if (g) { const { position: P, about: A, index: I } = streets(raw(g)); for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t], I[t + 1], I[t + 2]]; if (A[a * 4] === ROAD) add(1, P[a * 3], -P[a * 3 + 2], P[b * 3], -P[b * 3 + 2], P[c * 3], -P[c * 3 + 2]); } }
  if (d) for (const { position: p, index: q } of Object.values(city(read(raw(d)), [[196, 188, 176, 0]], C))) if (p && q) for (let t = 0; t < q.length; t += 3) { const [a, b, c] = [q[t] * 3, q[t + 1] * 3, q[t + 2] * 3]; if (Math.max(p[a + 1], p[b + 1], p[c + 1]) > 2.5) add(2, p[a], -p[a + 2], p[b], -p[b + 2], p[c], -p[c + 2]); }
  if (cells.size > 5) cells.delete(cells.keys().next().value); cells.set(k, out); return out; };
const list = JSON.parse(fs.readFileSync(0)), order = list.map((p, i) => i).sort((a, b) => Math.floor(list[a][0] / C) - Math.floor(list[b][0] / C) || Math.floor(list[a][1] / C) - Math.floor(list[b][1] / C)), out = [], taken = [];
for (const q of order) { const [X, Y, room] = list[q], map = new Uint8Array(N * N), x0 = X - HALF, y0 = Y - HALF;
  for (let i = Math.floor(x0 / C); i <= Math.floor((X + HALF) / C); i++) for (let j = Math.floor(y0 / C); j <= Math.floor((Y + HALF) / C); j++) for (const [v, ax, ay, bx, by, cx, cy] of cell(i, j)) { if (Math.max(ax, bx, cx) < x0 || Math.min(ax, bx, cx) > X + HALF || Math.max(ay, by, cy) < y0 || Math.min(ay, by, cy) > Y + HALF) continue;
    for (let y = Math.max(0, Math.ceil((Math.min(ay, by, cy) - y0) / PX - .5)); y <= Math.min(N - 1, (Math.max(ay, by, cy) - y0) / PX - .5); y++) { const h = y0 + (y + .5) * PX; let lo = 1e9, hi = -1e9; for (const [px, py, qx, qy] of [[ax, ay, bx, by], [bx, by, cx, cy], [cx, cy, ax, ay]]) if (py > h !== qy > h) { const x = px + (qx - px) * (h - py) / (qy - py); lo = Math.min(lo, x); hi = Math.max(hi, x); } for (let x = Math.max(0, Math.ceil((lo - x0) / PX - .5)); x <= Math.min(N - 1, (hi - x0) / PX - .5); x++) map[y * N + x] |= v; } }
  const at = (x, y) => map[Math.floor((y - y0) / PX) * N + Math.floor((x - x0) / PX)], free = (x, y) => { if (at(x, y) || taken.some(t => Math.hypot(t[0] - x, t[1] - y) < t[2] + room)) return false; for (const r of [room, room * .5]) for (let a = 0; a < 12; a++) if (at(x + r * Math.cos(a * Math.PI / 6), y + r * Math.sin(a * Math.PI / 6))) return false; return true; };
  let to = null; for (let r = 0; r <= 9 && !to; r += .5) for (let a = 0, n = Math.max(1, Math.ceil(r * 5)); a < n && !to; a++) { const x = X + r * Math.cos(a / n * 6.2832), y = Y + r * Math.sin(a / n * 6.2832); if (free(x, y)) to = [x, y]; }
  if (!to) { out[q] = [null, at(X, Y)]; continue; } taken.push([...to, room]); let best = 1e9; for (let y = 0; y < N; y += 2) for (let x = 0; x < N; x += 2) if (map[y * N + x] & 1) best = Math.min(best, Math.hypot(x0 + x * PX - to[0], y0 + y * PX - to[1]));
  let u = 0, v = 0; if (best < 60) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) if (map[y * N + x] & 1) { const a = x0 + x * PX - to[0], b = y0 + y * PX - to[1], l = Math.hypot(a, b); if (l < best + 2.5) { u += a / l; v += b / l; } }
  out[q] = [to[0], to[1], Math.hypot(u, v) > 1 ? Math.atan2(-u, v) * 180 / Math.PI : 180, best]; }
console.log(JSON.stringify(out));"""


def monuments():
    path = os.path.join(WORK, 'mon.json')
    if not os.path.exists(path): os.makedirs(WORK, exist_ok=True); urllib.request.urlretrieve('https://data.cityofnewyork.us/resource/6rrm-vxj9.json?$limit=5000', path)
    out = []
    for r in sorted(json.load(open(path)), key=lambda r: (r['name'], r.get('system', ''))):
        if r.get('extant') != 'Y' or not r.get('shape'): continue
        lon, lat = r['shape']['coordinates'][:2]; x, y = place(lat, lon)
        if any(np.hypot(x - a, y - b) < c for a, b, c in DONE.values()): continue
        kind = what(r)
        if kind: out.append((r, kind, x, y))
    return out


def build():
    parts(); l = monuments(); done = subprocess.run(['node', '--input-type=module', '-e', CHECK, os.path.join(HERE, '../../site/')], input=json.dumps([(x, y, ROOM.get(k, .9)) for _, k, x, y in l]), capture_output=True, text=True, check=True); places = json.loads(done.stdout); count, moved = {}, 0
    for i, ((r, kind, x, y), p) in enumerate(zip(l, places)):
        if p[0] is None: count['no room'] = count.get('no room', 0) + 1; print('  no room for', r['name'], kind, round(x), round(y)); continue
        moved += np.hypot(p[0] - x, p[1] - y) > .4; count[kind] = count.get(kind, 0) + 1; stand(r, kind, p[0], p[1], FACING.get(r['name'], p[2]), i * 7 + 3)
    print(len(l), 'monuments,', moved, 'moved;', ', '.join(f'{v} {k}' for k, v in sorted(count.items(), key=lambda q: -q[1])))
