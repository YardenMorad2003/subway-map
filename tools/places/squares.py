"""The squares themselves: arches, columns, fountains, pedestals, kiosks, stalls, chairs and flags, in their real places.

Measured: where things stand (the city's list of monuments, and its photo of 2024 from above), which way arches, basins and pools lie, and the main sizes the city's list gives.
By eye, from descriptions: mouldings, reliefs, panels, water jets, stalls, chairs, and every size the list does not give. Statues come from statues.py by name.
"""
import os

import numpy as np

from clay import Clay, body, horse
from kit import PARTS, PUT, Mesh, Solid, fewer, part, put, tone

# Buildings of the city's 3-D model that these stand in for: x, y and a radius that holds the first corner of the building.
# The memorial's pools and Rockefeller Center's plaza lie below the ground, which the map draws flat behind everything: places.js must cut what is under 0 to the hole it is seen through.
GONE = [(-3979, 138, 12), (-2695, 4227, 9), (-3399.9, 581.8, 3), (-3463, 590.4, 3), (-2863.6, 2604.3, 3), (-3178.1, 2268.2, 3), (-2447.9, 6900.6, 3), (-1693.7, -6328.3, 3), (-2882, 2664, 8)]
# Records of the city's list that are drawn here, so monuments.py must leave them out.
MINE = ['Washington Square Arch', 'George Washington Accompanied by Fame and Valor', 'George Washington Accompanied by Wisdom and Justice', 'Giuseppe Garibaldi', 'Alexander Lyman Holley', 'Independence Flagstaff', 'Mohandas Gandhi', 'Marquis de Lafayette',
        'Columbus Monument', 'U.S.S. Maine National Monument', 'William Cullen Bryant', 'Josephine Shaw Lowell', 'James Gordon Bennett Memorial', 'Bowling Green Fountain', 'William Tecumseh Sherman', 'Pulitzer Fountain', 'Bailey Fountain', 'Soldiers and Sailors Memorial Arch',
        'The Navy: American Sailors At Sea Urged On By the Genius of Patriotism', 'The Army: Genius of Patriotism Urging American Soldiers On To Victory', 'Quadriga: the Triumphal Progress of Columbia', 'Four Eagles', 'City Hall Park Fountain', 'Bethesda Fountain', 'Bethesda Fountain and Terrace', 'Bethesda Terrace', 'Prison Ship Martyrs Monument', 'Ulysses Simpson Grant', 'Abraham Lincoln']
MINE_AT = [(-3438.5, 596.3), (-3389, 690), (-3240.4, 2061.9), (-2443.4, 6894.1), (-1685.4, -6331.3), (-1673.9, -6329.2)]   # and these, whose names are found elsewhere too: Washington and Lincoln in Union Square, Greeley at 32nd Street, the temple on Riverside Drive, the reliefs inside Brooklyn's arch
UP, DOWN, WEST, EAST = -29.24, 150.76, 60.76, 240.76   # where something faces that looks up or down Manhattan's avenues, or across
LIT = 128
E_ = np.array([.8726, -.4885]); N_ = np.array([.4885, .8726])   # one metre east and north on Manhattan's grid

MARBLE, LIME, GRAN, PINK, GREY, DARK, RED = tone('e4e0d6', 'stone'), tone('d3c8b2', 'stone'), tone('b9b4aa', 'stone'), tone('c3a193', 'stone'), tone('99978f', 'stone'), tone('4a4a49', 'stone'), tone('8f5a4a', 'stone')
MARB_B, LIME_B, GRAN_B, PINK_B = tone('dedacf', 'blocks'), tone('d0c5b0', 'blocks'), tone('b5b0a6', 'blocks'), tone('bf9f92', 'blocks'); SHADE = tone('6e6a62', 'stone')
BRONZE, GOLD, IRON, STEEL, GREEN, COPPER = tone('5d4d36', 'bronze'), tone('d9a63a', 'gold'), tone('1d211f', 'matt'), tone('b9bec1', 'metal'), tone('2c5a41', 'matt'), tone('7fa795', 'matt')
WATER, BLUE, SPRAY, MIST = tone('4c6a68', 'water'), tone('3d6f7d', 'water'), tone('ffffff', 'spray'), tone('a8a8a8', 'spray'); LAMP, HEDGE, PLANT = tone('ffe2ad', 'lamp'), tone('41592c', 'leaf'), tone('5b7336', 'leaf'); GLASS = tone('5f7377', 'glass'); WOOD = tone('8a6a48', 'wood')

# --- helpers ---
def ring(s, inner, outer, z, Z, t, n=48, x=0, y=0, start=0., arc=360., top=None, round_=0.):
    """A wall in a ring, or part of one, with open lower side."""
    whole = arc >= 360; a = np.radians(start + np.arange(n if whole else n + 1) / n * arc); c = np.c_[np.cos(a), np.sin(a)]; m = len(a); P = lambda r, i, h: (x + r * c[i % m, 0], y + r * c[i % m, 1], h)
    for i in range(n):
        j = i + 1; s.face([P(outer, i, z), P(outer, j, z), P(outer, j, Z - round_), P(outer, i, Z - round_)], t); s.face([P(inner, j, z), P(inner, i, z), P(inner, i, Z - round_), P(inner, j, Z - round_)], t)
        if round_: s.face([P(outer, i, Z - round_), P(outer, j, Z - round_), P(outer - round_, j, Z), P(outer - round_, i, Z)], t); s.face([P(inner, j, Z - round_), P(inner, i, Z - round_), P(inner + round_, i, Z), P(inner + round_, j, Z)], t)
        s.face([P(outer - round_, i, Z), P(outer - round_, j, Z), P(inner + round_, j, Z), P(inner + round_, i, Z)], t if top is None else top)
    if not whole: s.face([P(inner, 0, z), P(outer, 0, z), P(outer, 0, Z), P(inner, 0, Z)], t); s.face([P(outer, n, z), P(inner, n, z), P(inner, n, Z), P(outer, n, Z)], t)

def disc(s, r, z, t, n=40, x=0, y=0, inner=0.): a = np.arange(n) / n * 2 * np.pi; s.turned([(r, z), (inner, z)], n, t, x, y) if inner else s.face(np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(n, z)], t)

def jet(s, a, b, high, r=.05, t=SPRAY, n=4, steps=6):
    """Water thrown from a to b, `high` metres above a at its top."""
    a, b = np.array(a, float), np.array(b, float); u = np.linspace(0, 1, steps); drop = a[2] - b[2]; top = max(high, .01); k = np.sqrt(top) / (np.sqrt(top) + np.sqrt(top + drop)) if top + drop > 0 else .5
    z = a[2] + top - top * ((u - k) / k) ** 2 if k > .02 else a[2] + (b[2] - a[2]) * u ** 2; s.pipe(np.c_[a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, z], r * (1 + 1.6 * u), n, t)

def plume(s, h, r=.35, x=0, y=0, z=0, t=SPRAY, n=8):
    """A tall jet that falls back around itself."""
    s.turned([(r * .22, z), (r * .30, z + h * .5), (r * .5, z + h * .85), (r * .35, z + h)], n, t, x, y); s.turned([(r * 1.9, z), (r * 1.25, z + h * .5), (r * .75, z + h * .85), (r * .30, z + h * .98)], n, MIST, x, y)

def dent(s, p, edge, deep, t, back=None):
    """A flat four-cornered face (against the clock from outside) with a sunk panel in it."""
    p = np.array(p, float); n = np.cross(p[1] - p[0], p[3] - p[0]); n /= np.linalg.norm(n); u = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0]); v = np.cross(n, u); g = np.broadcast_to(edge, 2); q = np.array([p[0] + u * g[0] + v * g[1], p[1] - u * g[0] + v * g[1], p[2] - u * g[0] - v * g[1], p[3] + u * g[0] - v * g[1]]); k = q - n * deep
    for i in range(4): j = (i + 1) % 4; s.face([p[i], p[j], q[j], q[i]], t); s.face([q[i], q[j], k[j], k[i]], t)
    s.face(k, t if back is None else back)

def wall_with_arch(s, w, y, z, Z, open_, spring, n, t, front=True, x0=None, x1=None):
    """An upright wall at depth y with a round-headed opening down to z."""
    r = open_ / 2; a = np.linspace(0, np.pi, n + 1); x0 = -w / 2 if x0 is None else x0; x1 = w / 2 if x1 is None else x1
    left = [(x0, z), (-r, z), (-r, spring)]; arch = [(-r * np.cos(q), spring + r * np.sin(q)) for q in a]; m = n // 2; polys = [[(x0, z), (-r, z), *arch[:m + 1], (0, Z), (x0, Z)], [(r, z), (x1, z), (x1, Z), (0, Z), *arch[m:][::1]]]
    for p in polys:
        q = [(u, y, h) for u, h in p]; area = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))   # seen from +y the x axis runs to the left
        s.face(q if (area < 0) == front else q[::-1], t)

def vault(s, open_, spring, y0, y1, z, n, t, coffers=0, plain=None):
    """The inside of an arch: jambs and a round vault, with sunk panels."""
    r = open_ / 2; a = np.linspace(0, np.pi, n + 1)
    for e in (-1, 1): f = [(e * r, y0, z), (e * r, y1, z), (e * r, y1, spring), (e * r, y0, spring)]; s.face(f[::-1] if e > 0 else f, t) if False else s.face(f if e < 0 else f[::-1], t)
    for i in range(n):
        p = [(-r * np.cos(q), spring + r * np.sin(q)) for q in (a[i], a[i + 1])]
        for j in range(max(1, coffers)):
            u, v = (y0 + (y1 - y0) * k / max(1, coffers) for k in (j, j + 1)); f = [(p[0][0], u, p[0][1]), (p[0][0], v, p[0][1]), (p[1][0], v, p[1][1]), (p[1][0], u, p[1][1])]
            dent(s, f, (.16, .16), .16, t) if coffers else s.face(f, t)

def step_ring(s, r, n, count, rise=.15, tread=.38, t=GRAN, x=0, y=0):
    """Round steps, the highest with radius r."""
    line = [];
    for i in range(count): line += [(r + tread * (count - 1 - i), i * rise), (r + tread * (count - 1 - i), i * rise + rise)]
    s.turned(line + [(0.01, count * rise)], n, t, x, y)

def steps(s, w, d, count, rise=.15, tread=.38, t=GRAN, x=0, y=0):
    """Square steps, the highest w by d. Returns their height."""
    for i in range(count): k = (count - 1 - i) * tread; s.block(w + 2 * k, d + 2 * k, i * rise, i * rise + rise, t, x, y)
    return count * rise

def pedestal(s, w, d, h, t, z=0., x=0, y=0, panel=True, foot=.16, cap=.12, k=1.):
    """A plinth, a die with sunk panels and a moulded cap; w by d is the size of the die."""
    f = h * foot; c = h * cap; s.moulded(w, d, [(.22 * k, z), (.22 * k, z + f * .55), (.12 * k, z + f * .65), (.10 * k, z + f * .85), (0, z + f)], t, x, y, lid=False)
    q = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]; p = [(*a, z + f), (*b, z + f), (*b, z + h - c), (*a, z + h - c)]; dent(s, p, min(w, d) * .13, .035 * k, t) if panel else s.face(p, t)
    s.moulded(w, d, [(0, z + h - c), (.05 * k, z + h - c * .85), (.18 * k, z + h - c * .45), (.18 * k, z + h - c * .08), (.15 * k, z + h)], t, x, y)

def column(s, r, z, Z, t, n=16, x=0, y=0, flutes=False, cap='doric', taper=.86):
    """A round column with base and capital."""
    b, c = r * .55, r * (1.9 if cap == 'corinth' else .9); q = r * 1.32; s.block(q * 2, q * 2, z, z + b * .4, t, x, y); s.turned([(r * 1.28, z + b * .4), (r * 1.32, z + b * .6), (r * 1.12, z + b * .8), (r * 1.16, z + b * .92), (r, z + b * 1.05)], n, t, x, y)
    if flutes:
        m = n * 2; a = np.arange(m) / m * 2 * np.pi; k = np.where(np.arange(m) % 2, .93, 1.); s.loft([np.c_[x + r * f * k * np.cos(a), y + r * f * k * np.sin(a), np.full(m, h)] for f, h in ((1, z + b * 1.05), (1, z + (Z - z) * .35), (taper, Z - c))], t)
    else: s.turned([(r, z + b * 1.05), (r, z + (Z - z) * .35), (r * taper, Z - c)], n, t, x, y)
    k = r * taper; s.turned([(k * 1.08, Z - c), (k * 1.0, Z - c * .9), (k * (1.12 if cap == 'corinth' else 1.05), Z - c * .5), (k * 1.42, Z - c * .22)], n, t, x, y); s.block(k * 2.9, k * 2.9, Z - c * .22, Z, t, x, y, skip='')

def mirrored(m): return Mesh(m.v * (-1, 1, 1), m.f[:, ::-1], m.t, m.o)
def solid(f, *a): s = Solid(); f(s, *a); return s
def carved(c, step, faces): return fewer(c.mesh(step), faces)
def spot(at, turn, x, y): c, d = np.cos(np.radians(turn)), np.sin(np.radians(turn)); return at[0] + x * c - y * d, at[1] + x * d + y * c
def arc(at, turn, a, b, z=.3, high=True):
    """Water that jumps from a to b, places in the measures of a part that stands at `at`."""
    a, b = spot(at, turn, *a), spot(at, turn, *b); dx, dy = b[0] - a[0], b[1] - a[1]; put('water arc high' if high else 'water arc', *np.round(a, 1), round(np.degrees(np.arctan2(-dx, dy))), z, round(np.hypot(dx, dy), 1))

def figure(name, x, y, turn, z, high, usual=2.6, lit=True, seed=0): put(name, x, y, turn, z, high / usual, seed + (LIT if lit else 0))
def on_grid(c, e, n): return c[0] + E_[0] * e + N_[0] * n, c[1] + E_[1] * e + N_[1] * n

# --- arches ---
def washington_arch(q):
    s, t = Solid(), MARB_B; W, D, H = 17.3, 5.2, 22.4; O, S = 9.1, 9.75; n = [20, 12, 8][q]; m = MARBLE
    for y, front in ((D / 2, True), (-D / 2, False)): wall_with_arch(s, W, y, 0, 15.3, O, S, n, t, front)
    for e in (-1, 1): f = [(e * W / 2, D / 2, 0), (e * W / 2, -D / 2, 0), (e * W / 2, -D / 2, 15.3), (e * W / 2, D / 2, 15.3)]; s.face(f if e < 0 else f, t) if e < 0 else s.face(f[::1], t)
    s.l[-2:] = [(p if np.cross(p[1] - p[0], p[2] - p[0])[0] * np.sign(p[0][0]) > 0 else p[::-1], u) for p, u in s.l[-2:]]
    vault(s, O, S, -D / 2, D / 2, 0, n, m, [5, 0, 0][q])
    pw = (W - O) / 2; mid = O / 2 + pw / 2
    for e in (-1, 1):   # the piers: a plinth, corner strips and panels
        s.moulded(pw - .1, D - .1, [(.42, 0), (.42, 1.15), (.30, 1.3), (.25, 1.55), (.06, 1.75)], m, e * mid, 0, lid=False)
        for f in (1, -1):
            y = f * D / 2
            for x in (mid - pw / 2 + .42, mid + pw / 2 - .42): s.box(min(e * x - .34, e * x + .34), max(e * x - .34, e * x + .34), min(y, y + f * .16), max(y, y + f * .16), 1.7, 14.6, m, 'd')
            if q < 2:
                s.box(e * mid - 1.2, e * mid + 1.2, min(y, y + f * .20), max(y, y + f * .20), 8.3, 8.55, m); s.box(e * mid - 1.15, e * mid + 1.15, min(y, y + f * .12), max(y, y + f * .12), 13.6, 13.8, m)
                for r0, r1, k in ((.95, .70, .16), (.62, .30, .10)): a = np.linspace(0, 2 * np.pi, 17)[:-1]; o = lambda r, h: np.c_[e * mid + r * np.cos(a), np.full(16, h), 11.1 + r * np.sin(a)]; g = [o(r0, y), o(r0 - .05, y + f * k), o(r1 + .05, y + f * k), o(r1, y)]; s.loft([v if f < 0 else v[::-1] for v in g], m)   # wreaths
                for v in (-1, 1): s.beam((e * mid - v * .9, y + f * .08, 9.2), (e * mid + v * .9, y + f * .08, 13.1), .16, m, .16)
            if f > 0 or q < 2: s.block(2.5, 1.0, 1.7, 3.0, m, e * mid, y + f * .45); s.moulded(2.4, .9, [(0, 2.8), (.12, 2.95), (.12, 3.15)], m, e * mid, y + f * .45)
    r = O / 2; a = np.linspace(0, np.pi, n + 1)   # moulding round the arch, and its keystone
    for f in (1, -1):
        g = lambda k, d: [(-(r + k) * np.cos(u), f * (D / 2 + d), S + (r + k) * np.sin(u)) for u in a]; L = [g(0, .0), g(.0, .16), g(.62, .16), g(.62, .0)]
        for i in range(3):
            for j in range(n): p = [L[i][j], L[i][j + 1], L[i + 1][j + 1], L[i + 1][j]]; s.face(p if f < 0 else p[::-1], m)
        s.box(-.42, .42, *sorted((f * D / 2, f * (D / 2 + .5))), S + r - .1, 15.4, m)
    s.moulded(W, D, [(.0, 15.0), (.16, 15.1), (.16, 15.45), (.22, 15.5), (.22, 15.7), (.12, 15.72), (.12, 17.0), (.3, 17.15), (.55, 17.4), (1.25, 17.55), (1.25, 17.95), (1.38, 18.15), (.35, 18.35), (.05, 18.4)], m)
    if q < 1:
        for i in range(27): x = (i - 13) * .62; [s.box(x - .15, x + .15, *sorted((f * (D / 2 + .3), f * (D / 2 + .62))), 17.1, 17.42, m, 'u') for f in (1, -1)]
        for i in range(13): x = (i - 6) * 1.28; [s.turned([(.34, 16.05), (.4, 16.35), (.34, 16.65)], 8, m, x, f * (D / 2 + .02)) for f in (1, -1)]   # wreaths of the frieze
    for f in (1, -1):   # the attic with its panels
        y = f * (D / 2 - .05)
        for x0, x1 in ((-W / 2 + .1, -4.6), (-4.6, 4.6), (4.6, W / 2 - .1)): p = [(x0, y, 18.4), (x1, y, 18.4), (x1, y, 21.6), (x0, y, 21.6)]; dent(s, p if f < 0 else p[::-1], (.5, .45), .14, m) if q < 2 else s.face(p if f < 0 else p[::-1], m)
    s.box(-W / 2 + .1, W / 2 - .1, -D / 2 + .05, D / 2 - .05, 18.4, 21.6, m, 'fbd'); s.moulded(W - .2, D - .1, [(.0, 21.5), (.25, 21.65), (.42, 21.8), (.42, 22.05), (.2, 22.4)], m)
    return s

def flying(q, e):
    """A winged figure for the corner over an arch, low in the stone."""
    c = Clay(tone('d6cebf', 'stone')); c.limb([(5.2, 0, 11.9), (4.4, .05, 13.0), (3.5, 0, 13.9)], [.46, .44, .34], .25); c.ball((2.95, .10, 14.42), (.30, .26, .34), .08); c.limb([(5.1, 0, 12.1), (5.55, 0, 11.0), (5.75, 0, 9.9)], [.46, .40, .24], .2)
    c.limb([(3.8, -.03, 13.8), (4.7, -.03, 14.5), (5.9, -.05, 14.95)], [.30, .42, .12], .12); c.limb([(4.0, -.03, 13.6), (5.0, -.03, 13.8), (6.3, -.05, 14.2)], [.25, .34, .10], .08); c.limb([(3.5, .05, 14.05), (2.4, .04, 14.8), (1.5, 0, 14.85)], [.16, .13, .16], .08); m = carved(c, .07, [480, 150][q]); m = Mesh(m.v, m.f[m.v[m.f][:, :, 1].max(1) > -.02], m.t); return m if e > 0 else mirrored(m)

def car_horse(q): c = Clay(BRONZE); horse(c, 1.35, legs='paw', saddle=False); return carved(c, [.05, .07, .11][q], [480, 240, 80][q])

def brooklyn_arch(q):
    s, t, m = Solid(), GRAN_B, GRAN; W, D = 24.4, 11.4; O, S = 10.7, 9.85; n = [20, 12, 8][q]
    for y, front in ((D / 2, True), (-D / 2, False)): wall_with_arch(s, W, y, 0, 16.3, O, S, n, t, front)
    s.box(-W / 2, W / 2, -D / 2, D / 2, 0, 16.3, t, 'fbud'); vault(s, O, S, -D / 2, D / 2, 0, n, m, [6, 0, 0][q]); pw = (W - O) / 2; mid = O / 2 + pw / 2
    for e in (-1, 1):
        s.moulded(pw, D, [(.5, 0), (.5, 1.3), (.3, 1.6), (.3, 2.1), (0, 2.3)], m, e * mid, 0, lid=False)
        for f in (1, -1):   # great pedestals before the piers, which carry the bronze groups on the south side, and pilasters beside them
            y = f * D / 2; s.block(4.3, 2.0, 0, 5.0, t, e * mid, y + f * .95); s.moulded(4.3, 2.0, [(.35, 0), (.35, 1.2), (0, 1.5)], m, e * mid, y + f * .95, lid=False); s.moulded(4.3, 2.0, [(0, 4.7), (.25, 5.0), (.3, 5.3), (.1, 5.45)], m, e * mid, y + f * .95)
            for x in (mid - pw / 2 + .55, mid + pw / 2 - .55): s.box(e * x - .45, e * x + .45, *sorted((y, y + f * .3)), 2.3, 15.8, m, 'd')
            if q < 2: a = np.linspace(0, 2 * np.pi, 17)[:-1]; o = lambda r, h: np.c_[e * mid + r * np.cos(a), np.full(16, h), 14.2 + r * np.sin(a)]; g = [o(1.05, y), o(1., y + f * .2), o(.7, y + f * .2), o(.6, y + f * .06), o(.01, y + f * .1)]; s.loft([v if f < 0 else v[::-1] for v in g], m)
    r = O / 2; a = np.linspace(0, np.pi, n + 1)
    for f in (1, -1):
        g = lambda k, d: [(-(r + k) * np.cos(u), f * (D / 2 + d), S + (r + k) * np.sin(u)) for u in a]; L = [g(0, 0), g(0, .22), g(.9, .22), g(.9, 0)]
        for i in range(3):
            for j in range(n): p = [L[i][j], L[i][j + 1], L[i + 1][j + 1], L[i + 1][j]]; s.face(p if f < 0 else p[::-1], m)
        s.box(-.6, .6, *sorted((f * D / 2, f * (D / 2 + .7))), S + r - .1, 16.4, m)
    s.moulded(W, D, [(0, 16.0), (.25, 16.2), (.25, 16.7), (.12, 16.8), (.12, 17.7), (.5, 17.95), (1.25, 18.15), (1.25, 18.55), (1.4, 18.75), (.3, 19.0), (0, 19.05)], m)
    if q < 1: [s.box(x - .2, x + .2, *sorted((f * (D / 2 + .4), f * (D / 2 + .9))), 17.6, 18.0, m, 'u') for x in np.linspace(-12.2, 12.2, 27) for f in (1, -1)]
    s.block(W - .6, D - .6, 19.05, 22.0, t); s.moulded(W - .6, D - .6, [(0, 21.6), (.3, 21.8), (.45, 22.0), (.45, 22.3), (.1, 22.5)], m); s.block(9.6, D - 1.4, 22.5, 23.6, t); s.moulded(9.6, D - 1.4, [(0, 23.4), (.25, 23.55), (.25, 23.8), (.1, 23.9)], m)
    for e in (-1, 1): s.block(3.0, 3.6, 22.5, 23.4, m, e * 9.2, 1.5)
    z = 23.9; s.block(2.2, 2.4, z + .8, z + 2.6, BRONZE, 0, -1.4, skip='')   # the car of the four-in-hand; its horses and the lady are parts of their own
    for e in (-1, 1): s.pipe([(e * 1.35, -1.4 + 1.05 * np.cos(u), z + 1.1 + 1.05 * np.sin(u)) for u in np.arange(10) / 10 * 2 * np.pi], .14, 4, BRONZE, closed=True) if q < 2 else None; [s.beam((e * 1.35, -1.4, z + 1.1), (e * 1.35, -1.4 + np.cos(u), z + 1.1 + np.sin(u)), .10, BRONZE) for u in np.arange(6) / 6 * 2 * np.pi] if q < 1 else None
    s.pipe([(-.35, -1.2, z + 3.2), (-.5, -1.2, z + 7.6)], .05, 4, BRONZE); s.sheet([(-.4, -1.2, z + 7.4), (-.4, -1.2, z + 5.7), (-.3, -2.6, z + 5.5), (-.3, -2.6, z + 7.2)], BRONZE); return s

# --- columns ---
def eagle_column(q):
    s = Solid(); n = [16, 10, 6][q]; h = steps(s, 3.6, 3.6, 2, .3, .5, GRAN); pedestal(s, 2.7, 2.7, 3.2, GRAN, h, panel=q < 2); column(s, .98, h + 3.2, 13.0, GRAN, n, flutes=q < 1, cap='corinth')
    s.turned([(1.15, 6.9), (1.3, 7.1), (1.3, 7.5), (1.1, 7.7)], n, GRAN); s.moulded(2.2, 2.2, [(0, 13), (.25, 13.2), (.25, 13.5), (-.3, 13.7), (-.3, 14.3), (-.15, 14.5)], GRAN); s.turned([(.45, 14.4), (.75, 14.8), (.86, 15.2), (.75, 15.6), (.3, 15.95)], n, BRONZE)
    for k in range(4): s.turned([(.22, 7.0), (.46, 7.25), (.5, 7.5), (.4, 7.75), (.1, 7.95)], [10, 6, 4][q], BRONZE, 1.25 * np.cos(np.pi / 4 + k * np.pi / 2), 1.25 * np.sin(np.pi / 4 + k * np.pi / 2))
    return s

def columbus(q):
    s = Solid(); n = [18, 14, 8][q]; W = LIME; z = 0
    for i in range(5): a = np.radians(22.5 + np.arange(8) * 45); r = 7.6 - i * .55; s.loft([np.c_[r * np.cos(a), r * np.sin(a), np.full(8, h)] for h in (i * .24, i * .24 + .24)], GRAN, 'b')
    z = 1.2; s.moulded(4.6, 4.6, [(.7, z), (.7, z + 1.0), (.5, z + 1.25), (.35, z + 1.5), (0, z + 1.8)], GRAN, lid=False); q4 = [(-2.3, -2.3), (2.3, -2.3), (2.3, 2.3), (-2.3, 2.3)]
    for i in range(4): a, b = q4[i], q4[(i + 1) % 4]; p = [(*a, z + 1.8), (*b, z + 1.8), (*b, z + 5.6), (*a, z + 5.6)]; dent(s, p, (.45, .5), .12, W, BRONZE if i % 2 == 0 else None) if q < 2 else s.face(p, W)
    s.moulded(4.6, 4.6, [(0, z + 5.6), (.15, z + 5.75), (.45, z + 6.1), (.45, z + 6.4), (.2, z + 6.55), (-.7, z + 7.3)], W); column(s, 1.08, z + 7.2, 18.6, GRAN, n, cap='corinth', taper=.84)
    for h in (10.6, 13.0, 15.4):   # the bows of three ships on two sides, with anchors between
        for e in (-1, 1):
            r = 1.0; L = [[(e * r * .8, -.38, h - .30), (e * r * .8, .38, h - .30), (e * r * .8, .48, h + .42), (e * r * .8, -.48, h + .42)], [(e * (r + .75), -.24, h - .18), (e * (r + .75), .24, h - .18), (e * (r + .75), .34, h + .46), (e * (r + .75), -.34, h + .46)], [(e * (r + 1.55), -.03, h + .05), (e * (r + 1.55), .03, h + .05), (e * (r + 1.65), .04, h + .68), (e * (r + 1.65), -.04, h + .68)]]; s.loft([v if e < 0 else v[::-1] for v in L], BRONZE, 'b')
        s.turned([(1.1, h - .12), (1.2, h), (1.1, h + .12)], n, BRONZE)
        if q < 1: [(s.beam((0, f * 1.12, h - .8), (0, f * 1.12, h + .5), .10, BRONZE), s.pipe([(x, f * 1.14, h - .55 - .28 * (1 - (x / .42) ** 2)) for x in np.linspace(-.42, .42, 7)], .06, 4, BRONZE)) for f in (-1, 1)]
    s.moulded(1.5, 1.5, [(0, 18.6), (.1, 18.75), (.1, 19.2)], W)
    s.turned([(.05, z + 2.2), (.38, z + 2.45), (.44, z + 2.75), (.38, z + 3.05), (.05, z + 3.25)], [10, 6, 4][q], MARBLE, .5, 3.0)   # the globe of the winged youth; and an eagle on the other side
    for e in (-1, 1): [s.sheet([(e * a, 2.72, u), (e * b, 2.62, v), (e * b, 2.62, w), (e * a, 2.72, x)], MARBLE) for a, b, u, v, w, x in ((.1, .6, z + 3.0, z + 3.3, z + 4.35, z + 3.7), (.6, 1.05, z + 3.3, z + 2.7, z + 4.2, z + 4.35))]
    for e in (-1, 1): s.loft([[(e * .15, -3.1, z + 1.9), (e * .15, -2.7, z + 1.9), (e * .15, -2.7, z + 2.9), (e * .15, -3.1, z + 2.9)][::-e], [(e * .9, -3.0, z + 2.3), (e * .9, -2.8, z + 2.3), (e * .9, -2.8, z + 3.3), (e * .9, -3.0, z + 3.3)][::-e], [(e * 1.6, -2.95, z + 1.9), (e * 1.6, -2.85, z + 1.9), (e * 1.6, -2.85, z + 2.4), (e * 1.6, -2.95, z + 2.4)][::-e]], BRONZE, 'b')
    s.turned([(.12, z + 1.4), (.34, z + 1.9), (.36, z + 2.6), (.16, z + 3.1), (.17, z + 3.35), (.02, z + 3.5)], [8, 6, 4][q], BRONZE, 0, -2.95); return s

CIRCLE = [(118, 91), (225, 104), (345, 117)]   # where each part begins and how far it runs, against the clock from the east
def circle_garden(q):
    """A piece, 59 degrees wide, of the rings round the column: basin, benches and planted bed. Two of them, overlapping, make the part between two paths."""
    s = Solid(); n = [12, 6, 3][q]; a, w = 0, 59
    ring(s, 13.2, 13.6, 0, .55, GRAN, n, start=a, arc=w); ring(s, 16.6, 17.1, 0, .55, GRAN, n, start=a, arc=w); r = np.radians(np.arange(n + 1) / n * w); [s.face([(R * np.cos(r[k]), R * np.sin(r[k]), .38) for R, k in ((13.6, i), (16.6, i), (16.6, i + 1), (13.6, i + 1))], WATER) for i in range(n)]; s.box(13.3, 17.0, 0, .4, 0, .55, GRAN, 'd')
    for R, X, z in ((21.6, 22.3, .46), (24.1, 24.8, .46), (26.4, 26.8, .75), (32.6, 33.0, .75)): ring(s, R, X, 0, z, GRAN, n, start=a + 28.6 * 1.2 / R, arc=w - 28.6 * 1.2 / R)
    ring(s, 28.6, 30.6, 0, 1.15, HEDGE, n, start=a + 2.4, arc=w - 2.4, round_=.15 if q < 1 else 0); ring(s, 26.8, 32.6, .3, .6, PLANT, n, start=a + 2.4, arc=w - 2.4); return s

def maine(q):
    s, t = Solid(), GRAN_B; h = steps(s, 7.6, 8.2, 3, .2, .6, GRAN); s.moulded(5.3, 5.7, [(.55, h), (.55, h + 1.3), (.3, h + 1.6), (.05, h + 1.9)], GRAN, lid=False); z = h + 1.9
    r = lambda w, d, e: [(-w / 2, -d / 2, e), (w / 2, -d / 2, e), (w / 2, d / 2, e), (-w / 2, d / 2, e)]; s.loft([r(5.3, 5.0, z), r(4.65, 4.35, 11.4)], t); s.moulded(4.65, 4.35, [(0, 11.3), (.2, 11.5), (.2, 11.9), (.1, 12.0), (.1, 12.6), (.55, 12.9), (.55, 13.2), (.1, 13.35)], GRAN)
    if q < 2:
        for f in (1, -1): s.box(-1.7, 1.7, *sorted((f * 2.3, f * 2.52)), 5.5, 8.8, GRAN); s.box(-1.5, 1.5, *sorted((f * 2.4, f * 2.58)), 5.7, 8.6, tone('4f473b', 'matt'))
    # the bow of a ship runs out over the fountain, with the basin before it
    s.loft([[(-1.9, 2.8, .4), (-.8, 5.6, .4), (0, 7.2, .4), (.8, 5.6, .4), (1.9, 2.8, .4)][::-1], [(-2.1, 2.8, 2.3), (-1.1, 5.8, 2.4), (0, 8.0, 2.6), (1.1, 5.8, 2.4), (2.1, 2.8, 2.3)][::-1]], GRAN, 'b')
    n = [22, 16, 10][q]; ring(s, 4.4, 4.9, 0, .7, GRAN, n, y=8.8, round_=.08 if q < 1 else 0); disc(s, 4.4, .5, WATER, n, y=8.8)
    if q < 1: [jet(s, (e * 1.4, 6.2, 1.6), (e * 2.6, 8.4, .5), .3, .07) for e in (-1, 1)]; jet(s, (0, 8.0, 1.9), (0, 10.4, .5), .15, .10)
    for e in (-1, 1): s.block(1.8, 1.8, 0, 1.9, GRAN, e * 3.6, 1.6); s.block(1.8, 1.8, 0, 1.9, GRAN, e * 3.6, -1.6)
    gold = Clay(GOLD); body(gold, 4.2, at=(0, -.5, 1.5), hands=((-.65, .15, 1.7), (.55, .25, .95)), wear='robe', hair='long'); gold.limb([(-1.6, 0, 1.0), (0, .2, .7), (1.6, 0, 1.0)], [.55, .7, .55], .2); gold.ball((0, 1.0, .9), (1.3, .7, .5), .2)   # Columbia in a shell behind three sea horses
    for x in (-1.5, 0, 1.5): gold.limb([(x, .7, .9), (x * 1.15, 1.5, 1.5), (x * 1.2, 1.7, 2.3)], [.42, .30, .20], .15); gold.limb([(x * 1.2, 1.7, 2.35), (x * 1.25, 2.2, 2.05)], [.17, .09], .1); gold.limb([(x * 1.1 - .2, 1.3, 1.2), (x * 1.2 - .25, 2.1, 1.1)], [.12, .07], .1)
    gold.limb([(0, -1.0, 1.8), (0, -1.5, 3.4), (0, -1.2, 4.9)], [.9, .9, .3], .2, flat=((0, 1, 0), .25)); return s.mesh() + carved(gold, .07, [640, 460, 130][q]).moved(0, 0, 13.3)

def marble_figure(q): c = Clay(MARBLE); body(c, 2.6, hands=((-.4, .3, 1.35), (.35, .35, 1.1)), wear='robe', hair='curls'); return carved(c, .05, [520, 170, 70][q])

def marble_general(q): c = Clay(MARBLE); W = body(c, 2.6, hands=((-.30, .22, .95), (.24, .24, 1.0)), wear='coat'); c.cloth([(.12, 0, -.10, .40, .20), (.8, 0, -.10, .34, .18), (1.5, 0, -.05, .30, .16)], .05) if hasattr(c, 'cloth') else None; return carved(c, .05, [460, 90][q])

def globe(q):
    """The steel globe at Columbus Circle: rings of latitude and longitude, and the lands as sheets."""
    s = Solid(); R, z = 3.9, 4.9; n = [20, 16, 10][q]; m = 3; a = np.arange(n) / n * 2 * np.pi
    s.turned([(1.6, 0), (1.5, .4), (.5, 1.0), (.4, 1.2)], n, DARK)
    for i in range(3): u = i * 2.094; s.beam((.8 * np.cos(u), .8 * np.sin(u), .3), (1.5 * np.cos(u), 1.5 * np.sin(u), 1.6), .16, STEEL)
    for la in ([-60, -30, 0, 30, 60] if q < 2 else [-30, 0, 30]): r = R * np.cos(np.radians(la)); s.pipe(np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z + R * np.sin(np.radians(la)))], .035, m, STEEL, closed=True)
    for lo in np.arange(0, 180, 30 if q < 1 else 45): u = np.radians(lo); s.pipe(np.c_[R * np.cos(a) * np.cos(u), R * np.cos(a) * np.sin(u), z + R * np.sin(a)], .035, m, STEEL, closed=True)
    land = [[(-165, 65), (-125, 70), (-80, 68), (-60, 50), (-80, 27), (-97, 18), (-115, 30), (-125, 48)], [(-80, 8), (-50, 0), (-35, -8), (-55, -34), (-70, -52), (-73, -20)], [(-15, 28), (10, 36), (33, 30), (50, 11), (40, -15), (20, -34), (10, 3), (-10, 6)], [(-8, 38), (0, 50), (25, 70), (90, 74), (170, 68), (140, 50), (120, 25), (105, 5), (78, 9), (55, 25), (30, 38)], [(115, -20), (135, -12), (152, -27), (140, -38), (117, -34)]]
    from mapbox_earcut import triangulate_float64 as cut
    for l in land:
        l = np.array(l, float); f = cut(l, np.array([len(l)], np.uint32)).reshape(-1, 3); P = lambda p: (R * 1.01 * np.cos(np.radians(p[1])) * np.cos(np.radians(p[0])), R * 1.01 * np.cos(np.radians(p[1])) * np.sin(np.radians(p[0])), z + R * 1.01 * np.sin(np.radians(p[1])))
        T = [l[i] for i in f]
        for _ in range([1, 1, 0][q]): T = [np.array(v) for p in T for M in [[(p[0] + p[1]) / 2, (p[1] + p[2]) / 2, (p[2] + p[0]) / 2]] for v in ([p[0], M[0], M[2]], [M[0], p[1], M[1]], [M[2], M[1], p[2]], M)]
        for p in T: s.sheet([P(v) for v in p], STEEL)
    return s

def martyrs(q):
    s = Solid(); n = [16, 14, 8][q]; W, t = 15., GRAN_B; h = steps(s, W, W, 3, .2, .5, GRAN); s.moulded(8.4, 8.4, [(.5, h), (.5, h + 1.2), (.2, h + 1.6), (0, h + 1.8)], GRAN, lid=False); s.block(8.4, 8.4, h + 1.8, h + 5.6, t); s.moulded(8.4, 8.4, [(0, h + 5.4), (.4, h + 5.7), (.4, h + 6.1), (0, h + 6.3)], GRAN); z = h + 6.3
    if q < 2: [s.box(-1.0, 1.0, *sorted((f * 4.2, f * 4.32)), h + 1.8, h + 4.9, BRONZE) for f in (1, -1)]
    column(s, 2.67, z, 38.6, t if q else GRAN, n, flutes=q < 1, taper=.82); s.turned([(1.9, 38.6), (1.9, 40.0), (2.1, 40.2)], n, GRAN); s.turned([(1.0, 40.1), (.8, 40.6), (1.7, 41.4), (1.95, 42.2), (1.5, 42.6), (1.6, 42.8), (.9, 43.2), (.7, 43.5), (.25, 43.8), (.01, 44.3)], n, COPPER)
    for x in (-1, 1):
        for y in (-1, 1): pedestal(s, 1.3, 1.3, 1.6, GRAN, h, x * 6.4, y * 6.4, panel=q < 1)
    return s

def marble_column(q): s = Solid(); column(s, .68, 0, 10.8, MARBLE, [14, 9, 5][q], flutes=q < 1, cap='corinth'); return s

def riverside(q):
    """The round white temple on Riverside Drive: a closed drum with twelve columns round it."""
    s, t = Solid(), MARB_B; n = [24, 20, 12][q]; ring(s, .01, 15.0, 0, 1.0, MARBLE, n); ring(s, 14.5, 15.0, 1.0, 2.0, MARBLE, n); s.turned([(9.4, 1.0), (9.4, 1.4), (9.0, 1.4), (9.0, 1.8), (8.6, 1.8), (8.6, 2.2), (6, 2.2)], n, MARBLE); s.turned([(8.2, 2.2), (8.2, 6.0), (8.4, 6.3), (8.4, 6.8), (5, 6.8)], n, t)
    s.turned([(5.3, 6.8), (5.3, 19.4)], n, t)
    if q < 2:
        for f in range(12): a = np.radians(f * 30 + 15); c, d = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); p = [(*(c * 5.42 + d * e), h) for e, h in ((-.7, 8.6), (.7, 8.6), (.7, 12.6), (-.7, 12.6))]; s.face(p, SHADE)
        a = np.radians(90); s.box(-1.5, 1.5, 8.0, 8.7, 2.2, 6.3, MARBLE); s.box(-1.0, 1.0, 8.5, 8.75, 2.2, 5.5, BRONZE)
    s.turned([(6.6, 17.6), (7.9, 17.6), (7.9, 18.5), (8.0, 18.6), (8.0, 19.4), (8.7, 19.8), (8.9, 20.2), (8.6, 20.5), (7.6, 20.5), (7.6, 21.8), (7.8, 22.0)], n, MARBLE)
    for i in range(n // (1 if q < 1 else 2)): a = i / (n // (1 if q < 1 else 2)) * 2 * np.pi; s.block(.55, .55, 21.9, 22.7, MARBLE, 7.5 * np.cos(a), 7.5 * np.sin(a))
    s.turned([(7.6, 21.8), (7.2, 22.6), (5.6, 24.6), (3.6, 26.0), (1.6, 26.9), (1.4, 27.2), (1.5, 28.2), (1.0, 28.6), (.5, 29.6), (.05, 30.4)], n, MARBLE); return s

# --- fountains ---
def washington_fountain(q):
    s = Solid(); n = [36, 26, 12][q]; ring(s, 10.6, 11.4, 0, .52, GRAN, n, round_=.07 if q < 1 else 0); s.turned([(10.6, .30), (10.1, .30), (10.1, .16), (9.6, .16), (9.6, .06), (1.95, .06)][::-1][::-1], n, GREY); disc(s, 9.6, .10, WATER, n)
    ring(s, 1.55, 2.0, 0, .5, GRAN, n // 2, round_=.06 if q < 1 else 0); disc(s, 1.55, .3, WATER, n // 2); plume(s, 7.5, .5, n=8 if q < 2 else 5)
    return s

def bethesda(q):
    s = Solid(); n = [36, 26, 12][q]; ring(s, 13.9, 14.6, 0, .55, GRAN, n, round_=.08 if q < 1 else 0); disc(s, 13.9, .36, WATER, n); step_ring(s, 3.4, n // 2, 1, .5, t=GRAN)
    a = np.radians(22.5 + np.arange(8) * 45); k = n // 2; s.loft([np.c_[r * np.cos(a), r * np.sin(a), np.full(8, h)] for r, h in ((2.3, .4), (2.3, .9), (2.0, 1.1), (1.2, 1.4))], GRAN, 'b'); s.turned([(.95, 1.3), (.8, 1.7), (1.5, 2.1), (2.25, 2.3), (2.3, 2.45), (2.05, 2.45), (1.6, 2.3)], k, LIME); disc(s, 2.1, 2.36, WATER, k)
    s.turned([(.75, 2.3), (.62, 2.6), (.62, 4.0), (.8, 4.2)], k, LIME); s.turned([(.8, 4.2), (1.05, 4.35), (1.12, 4.5), (.95, 4.52), (.5, 4.5)], k, BRONZE); disc(s, 1.0, 4.47, WATER, k) if q < 2 else None
    s.turned([(2.32, .45), (2.5, 1.2), (2.42, 2.0), (2.28, 2.42)], k, MIST); s.turned([(1.3, 2.4), (1.32, 3.2), (1.26, 4.0), (1.12, 4.45)], k, MIST); return s

def lowell(q):
    """Bryant Park: a wide pink granite bowl on a foot in a round basin."""
    s = Solid(); n = [26, 20, 10][q]; ring(s, 4.35, 4.88, 0, .6, PINK, n, round_=.1 if q < 1 else 0); disc(s, 4.35, .42, WATER, n); s.turned([(1.3, .3), (1.3, .7), (.8, .9), (.62, 1.5), (.75, 1.9), (1.9, 2.35), (2.02, 2.55), (1.9, 2.62), (1.7, 2.5)], n, PINK); disc(s, 1.8, 2.54, WATER, n)
    s.turned([(.5, 2.5), (.35, 2.9), (.5, 3.2), (.95, 3.35), (.98, 3.45), (.6, 3.5), (.1, 3.5)], n // 2, BRONZE); plume(s, 1.5, .25, z=3.45); s.turned([(2.25, .42), (2.2, 1.4), (2.0, 2.55)], n, MIST); s.turned([(1.15, 2.55), (1.1, 3.0), (.97, 3.42)], n // 2, MIST); return s

def pulitzer(q):
    """Before the Plaza Hotel: a stair of half-round basins, open to the north, with the figure on the highest bowl."""
    s = Solid(); n = [20, 16, 10][q]
    for r, z, y in ((7.6, .75, 5.0), (6.4, 1.25, 3.4), (5.2, 1.8, 1.9), (3.9, 2.4, .5)): ring(s, r - .45, r, 0, z, LIME, n, y=y, round_=.08 if q < 1 else 0); disc(s, r - .45, z - .12, WATER, n, y=y); s.turned([(r + .16, .05), (r + .12, z * .6), (r + .0, z)], n // 2, MIST, y=y, start=-10, arc=200) if q < 2 else None
    s.turned([(2.4, 2.0), (2.2, 3.0), (1.1, 3.4), (.8, 3.9), (1.0, 4.2)], n // 2, LIME); s.turned([(1.0, 4.2), (1.9, 4.45), (2.1, 4.75), (1.95, 4.75), (.6, 4.6), (.45, 5.0), (.3, 5.0)], n // 2, BRONZE); s.turned([(2.35, 2.35), (2.25, 3.6), (2.05, 4.72)], n // 2, MIST); disc(s, .9, 4.72, WATER, 12)
    if q < 2:
        for e in (-1, 1): s.pipe([(e * 4.6, 5.6, 1.2), (e * 5.2, 6.4, 2.0), (e * 5.0, 7.2, 2.2), (e * 4.5, 7.3, 1.7), (e * 4.7, 6.7, 1.3)], [.36, .42, .34, .24, .14], 7, LIME, 'ab'); jet(s, (e * 4.7, 6.9, 1.6), (e * 4.0, 8.6, .7), .2, .07)   # horns of plenty
    return s

def bailey(q):
    s = Solid(); n = [28, 18, 12][q]; a = np.arange(n) / n * 2 * np.pi; egg = lambda w, l, tail, h: np.c_[w * np.cos(a) * (1 - .42 * np.clip(np.sin(a), 0, 1) ** 1.5), np.where(np.sin(a) > 0, (l + tail) * np.sin(a), l * np.sin(a)), np.full(n, h)]
    s.loft([egg(5.5, 6.6, 7.2, 0), egg(5.5, 6.6, 7.2, .7), egg(5.3, 6.4, 7.1, .78), egg(4.7, 5.9, 6.6, .78), egg(4.6, 5.8, 6.5, .3)], tone('b7a58c', 'rock')); s.face(egg(4.65, 5.85, 6.55, .5), WATER)
    s.turned([(3.1, .4), (2.9, .9), (2.0, 1.3), (1.9, 1.9), (2.4, 2.2), (1.6, 2.5), (1.4, 3.3)], 12, tone('6d5c43', 'bronze'), lids='b', start=15)
    if q == 2: s.turned([(3.4, .5), (2.2, 1.6), (1.4, 2.4)], 8, MIST)
    return s

def lincoln_fountain(q):
    s = Solid(); n = [32, 22, 12][q]; ring(s, 5.1, 6.4, .28, .62, DARK, n, round_=.05 if q < 1 else 0); ring(s, 5.4, 5.8, 0, .3, DARK, n); disc(s, 5.1, .10, WATER, n); plume(s, 5.5, .8)
    if q == 2: s.turned([(4.2, .1), (4.0, 2.0), (2.6, 3.0), (1.0, 4.6)], 10, MIST)
    return s

def lincoln_paving(s):
    """The plaza of Lincoln Center, traced from the city's aerial photo: dark stone with a wheel of travertine, twelve spokes and three rings around the fountain."""
    A, B, C, D = (np.array(p) for p in ((-14., 33.3), (35.6, 6.3), (13.1, -32.4), (-36.5, -5.4))); e = (B - A) / np.hypot(*(B - A)); flat = lambda p, z, t: s.face([(x, y, z) for x, y in p][::-1], t); dark, pale = tone('5c5d60', 'stone'), tone('cdb395', 'stone')
    flat([A - e * 23, B + e * 13, C + e * 13, D - e * 23], .06, pale); f = (D - A) / np.hypot(*(D - A)); flat([A + e + f, B - e + f, C - e - f, D + e - f], .12, dark); inside = lambda p: min((p - A) @ e, (B - p) @ e, (p - A) @ f, (D - p) @ f)
    for r in (9.3, 14.3, 20.6):
        for i in range(60):
            a, b = (np.array((np.cos(q), np.sin(q))) for q in (i / 60 * 2 * np.pi, (i + 1) / 60 * 2 * np.pi)); p = [a * (r - .65), a * (r + .65), b * (r + .65), b * (r - .65)]
            if min(inside(v) for v in p) > .5: flat(p[::-1], .18, pale)
    for i in range(12):
        d = np.array((np.cos(i * np.pi / 6), np.sin(i * np.pi / 6))); n = np.array((-d[1], d[0])); r = 9.
        while inside(d * (r + .4)) > .6: r += .25
        flat([d * 7.2 + n * .6, d * r + n * .6, d * r - n * .6, d * 7.2 - n * .6], .18, pale)


def bryant_plan():
    """Bryant Park's middle, traced from the city's aerial photo of 2018, in metres across town and up the avenue from (-2830, 2640): the lawn, 85 by 54 m with a round bite for the fountain's terrace, and the walk of gravel around it."""
    from shapely.geometry import Point, box
    f = Point(-56.8, -4.4); lawn = box(-48, -31.2, 37, 22.6).difference(f.buffer(19.1, 12)).difference(Point(37, 22.6).buffer(4, 5)); return f, lawn, box(-53.2, -36.2, 43.7, 27.7)

def bryant_ground(s):
    """What lies round the lawn: gravel, the grey stone round the fountain with a step on its east side, and the terrace behind the library with its pattern of light and pink stone."""
    from shapely.geometry import box
    f, lawn, walk = bryant_plan(); gravel, grey, pale, rose = tone('a59b8c', 'stone'), tone('878885', 'stone'), tone('a39d94', 'stone'), tone('8f7c74', 'stone')
    def up(p, z, t): s.face([(*(E_ * u + N_ * v), z) for u, v in list(p.exterior.coords if p.exterior.is_ccw else p.exterior.coords[::-1])[:-1]], t)
    [up(walk.difference(lawn).intersection(box(*side)), .04, gravel) for side in ((-99, -99, 0, 99), (0, -99, 99, 99))]; up(f.buffer(14.2, 10), .06, grey); a = np.radians(np.linspace(-62, 62, 12)); from shapely.geometry import Polygon; ring_ = lambda r: np.c_[f.x + r * np.cos(a), f.y + r * np.sin(a)]; up(Polygon(np.r_[ring_(14.8), ring_(14.1)[::-1]]), .08, pale)
    up(box(45.6, -62, 63.4, 62), .04, grey)
    for v in (-46, -28, -10, 26, 44):
        for i, (w, l, t) in enumerate(((7.6, 13, pale), (6, 11.4, grey), (4.4, 9.8, rose), (2.6, 8, grey))): up(box(55.4 - w / 2, v - l / 2, 55.4 + w / 2, v + l / 2), .055 + .012 * i, t)

def bryant_lawn(s):
    """The lawn of Bryant Park in mown stripes with its rim of stone, for the view from above."""
    from shapely import get_parts; from shapely.geometry import box
    green, rim = (tone('4f6039'), tone('576841')), tone('b7b1a4', 'stone'); lawn = bryant_plan()[1]
    def up(p, z, t): s.face([(*(E_ * u + N_ * v), z) for u, v in list(p.exterior.coords if p.exterior.is_ccw else p.exterior.coords[::-1])[:-1]], t)
    edge = lawn.buffer(.45, join_style=2).difference(lawn.buffer(-.5)); [up(q, .07, rim) for x in (-60, -10) for y in (-40, -4) for q in get_parts(edge.intersection(box(x, y, x + 50, y + 36))) if q.geom_type == 'Polygon' and q.area > .01]   # only a ring, in four pieces: a whole sheet under the lawn lies on the hills in other triangles than the stripes and came out through them as a pale wedge
    for i in range(12):
        for q in get_parts(lawn.intersection(box(-60, -31.2 + i * 4.5, 40, -26.7 + i * 4.5))):
            if q.geom_type == 'Polygon' and q.area > .5: up(q, .10, green[i % 2])


def lamp(s, x, y, z, h, t=IRON, q=0):
    """An iron post with a cluster of globes."""
    n = [8, 5, 4][q]; s.turned([(.22, z), (.2, z + .4), (.09, z + .6), (.07, z + h - .7), (.12, z + h - .6)], n, t, x, y); s.turned([(.02, z + h - .62), (.2, z + h - .5), (.25, z + h - .28), (.2, z + h - .08), (.02, z + h)], n, LAMP, x, y)
    if q < 2: [(s.pipe([(x, y, z + h - 1.0), (x + .35 * np.cos(a), y + .35 * np.sin(a), z + h - 1.1), (x + .5 * np.cos(a), y + .5 * np.sin(a), z + h - .9)], .03, 4, t), s.turned([(.02, z + h - .92), (.15, z + h - .8), (.17, z + h - .68), (.12, z + h - .54), (.02, z + h - .5)], n, LAMP, x + .5 * np.cos(a), y + .5 * np.sin(a))) for a in (0, 2.094, 4.189)]

def city_hall_fountain(q):
    s = Solid(); r = 4.57
    for x, X, y, Y in ((-r, r, -r, -r + .5), (-r, r, r - .5, r), (-r, -r + .5, -r + .5, r - .5), (r - .5, r, -r + .5, r - .5)): s.box(x, X, y, Y, 0, .65, GRAN, 'd')
    s.box(-r + .5, r - .5, -r + .5, r - .5, .3, .48, WATER, 'dlrbf'); n = [24, 14, 8][q]
    for a in range(4): u = np.radians(a * 90); disc(s, 1.9, .46, WATER, n, (r + .2) * np.cos(u), (r + .2) * np.sin(u)); ring(s, 1.9, 2.3, 0, .6, GRAN, n, (r + .2) * np.cos(u), (r + .2) * np.sin(u), start=a * 90 - 82, arc=164)
    s.turned([(1.0, .4), (.9, 1.1), (.55, 1.3), (.5, 1.7), (1.45, 2.1), (1.52, 2.25), (1.3, 2.25), (.4, 2.15), (.32, 3.0), (.4, 3.3), (.9, 3.5), (.75, 3.75), (.2, 4.0), (.12, 4.5)], n, GRAN); s.turned([(1.62, .46), (1.6, 1.4), (1.45, 2.24)], n, MIST); s.turned([(1.1, 2.2), (1.05, 3.0), (.88, 3.55)], n, MIST); 
    for x in (-1, 1):
        for y in (-1, 1): s.block(.9, .9, 0, 1.2, GRAN, x * (r - .1), y * (r - .1))
    return s

def bowling_fountain(q):
    s = Solid(); n = [28, 20, 12][q]; ring(s, 6.4, 6.9, 0, .5, GREY, n, round_=.07 if q < 1 else 0); disc(s, 6.4, .3, WATER, n); plume(s, 4.2, .6)
    return s

FENCE = [(-5367.2, -2731), (-5361.5, -2749), (-5357, -2766), (-5355.2, -2782), (-5359.5, -2796), (-5370, -2801.7), (-5383, -2801.7), (-5394.5, -2796), (-5399.6, -2783), (-5396.5, -2768), (-5386.5, -2753), (-5377.5, -2738)]
def fence(q):
    """One piece, 2.4 m long, of the iron fence of 1771 round Bowling Green."""
    s = Solid(); w = 1.2; s.box(-w, w, -.15, .15, 0, .36, GRAN, 'dlr'); s.beam((-w, 0, .55), (w, 0, .55), .04, IRON); s.beam((-w, 0, 1.35), (w, 0, 1.35), .05, IRON); s.block(.16, .16, 0, 1.65, IRON, -w); [s.beam((x, 0, .36), (x, 0, 1.55), [.028, .05, .09][q], IRON) for x in np.linspace(-w, w, [13, 6, 3][q])[1:-1]]; return s

def fenced():
    P = np.array(FENCE); n = len(P); pts = []
    for i in range(n): a, b, c, d = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]; pts += [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for u in np.arange(4) / 4]   # a smooth line through them
    pts = np.array(pts); L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[pts, pts[:1]], axis=0).T))]; at = lambda d: np.array([np.interp(d, L, np.r_[pts[:, i], pts[0, i]]) for i in (0, 1)]); m = round(L[-1] / 2.4)
    for i in range(m):
        a, b = at(i * L[-1] / m), at((i + 1) * L[-1] / m); c = (a + b) / 2
        if min(np.hypot(*c - P[0]), np.hypot(*c - (P[5] + P[6]) / 2)) < 1.8: put('gate post', *a); put('gate post', *b); continue
        put('iron fence', *c, np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])), 0, np.hypot(*(b - a)) / 2.4)

# --- pedestals with a name of their own ---
def drum(q):
    """Independence Flagstaff: a wide granite drum with a long bronze relief round it."""
    s = Solid(); n = [20, 18, 10][q]; step_ring(s, 5.5, n, 3, .18, .5, GRAN); s.turned([(3.6, .54), (3.6, .8), (3.3, 1.0), (3.2, 1.2)], n, GRAN); b = BRONZE
    a = np.arange(n * 3 if q < 1 else n) / (n * 3 if q < 1 else n) * 2 * np.pi; m = len(a); k = (.10 * np.abs(np.sin(a * 13)) ** .6 + .05 * np.sin(a * 31)) if q < 1 else 0 * a
    s.loft([np.c_[(3.12 + k * f) * np.cos(a), (3.12 + k * f) * np.sin(a), np.full(m, h)] for f, h in ((0, 1.2), (.8, 1.4), (1.0, 1.9), (1.2, 2.3), (.5, 2.75), (.3, 2.95), (0, 3.05))], b); s.turned([(3.2, 3.05), (3.4, 3.2), (3.4, 3.45), (2.2, 3.6), (1.2, 3.7), (.8, 4.4), (.5, 4.8)], n, GRAN)
    s.turned([(.42, 4.7), (.36, 6), (.26, 18), (.13, 33.0), (.2, 33.2), (.28, 33.6), (.05, 34.2)], [10, 7, 4][q], COPPER); return s

def bennett(q):
    """Herald Square: Minerva and her owls over the great bell, two bell ringers, and a clock behind."""
    s = Solid(); h = steps(s, 6.4, 3.8, 2, .2, .45, PINK); s.block(5.6, 3.0, h, h + 2.6, PINK_B); s.moulded(5.6, 3.0, [(.2, h), (.2, h + .5), (0, h + .7)], PINK, lid=False); s.moulded(5.6, 3.0, [(0, h + 2.4), (.2, h + 2.6), (.2, h + 2.85), (0, h + 3.0)], PINK); z = h + 3.0
    for e in (-1, 1): s.block(.9, 1.4, z, z + 6.6, PINK, e * 2.3, -.7); column(s, .28, z, z + 6.0, PINK, [12, 8, 5][q], e * 2.3, .3, cap='corinth'); s.block(1.1, 1.1, z + 6.0, z + 6.6, PINK, e * 2.3, .15)
    s.box(-1.9, 1.9, -1.3, -.9, z, z + 6.6, PINK_B); s.moulded(5.6, 2.2, [(0, z + 6.6), (.15, z + 6.75), (.15, z + 7.3), (.45, z + 7.5), (.45, z + 7.8), (0, z + 7.95)], PINK, 0, -.35); s.turned([(1.6, z + 7.9), (1.6, z + 8.6), (1.2, z + 8.9)], [16, 10, 6][q], PINK, 0, -.35, 'b')
    s.turned([(1.0, z + .55), (.98, z + .75), (.72, z + 1.3), (.55, z + 1.9), (.32, z + 2.25), (.01, z + 2.3)], [20, 12, 7][q], BRONZE, 0, .5); s.turned([(.01, z + .55), (.93, z + .56)][::-1], 12, SHADE, 0, .5)
    a = np.linspace(0, 2 * np.pi, 21)[:-1]
    for y, f in ((-1.32, -1), (-.86, 1)): o = lambda r, d: np.c_[r * np.cos(a), np.full(20, y + d * f), z + 5.2 + r * np.sin(a)]; g = [o(1.05, 0), o(1.0, .1), o(.85, .1), o(.84, .05), o(.01, .05)]; c = [BRONZE, BRONZE, BRONZE, tone('f3ead2', 'lamp')]; s.loft([v if f < 0 else v[::-1] for v in g], lambda i, j: c[min(i - 1, 3)])
    s.beam((-.85, .7, z + 2.3), (-.85, .7, z + 6.2), .06, BRONZE); return s

def bryant(q):
    """The poet seated under a high canopy behind the Library, between stone railings and urns."""
    s = Solid(); h = steps(s, 7.4, 5.4, 3, .16, .4, MARBLE); pedestal(s, 1.9, 2.0, 2.2, MARBLE, h, panel=q < 2); z = 9.1; W, D = 5.4, 3.4
    s.moulded(4.9, 3.0, [(0, 5.6), (.1, 5.7), (.1, 6.1), (.35, 6.3), (.35, 6.5), (0, 6.6)], MARBLE); s.box(-2.55, 2.55, -1.6, -1.35, h, 5.7, MARB_B)
    for y, front in ((1.45, True), (-1.45, False)): wall_with_arch(s, 4.8, y, 6.5, 8.6, 2.0, 6.7, 10, MARB_B, front)
    s.box(-2.4, 2.4, -1.45, 1.45, 6.5, 8.6, MARB_B, 'fbd'); s.moulded(4.8, 2.9, [(0, 8.5), (.2, 8.65), (.4, 8.8), (.4, 9.0), (-.3, 9.3)], MARBLE)
    for e in (-1, 1):
        s.block(.9, .9, 0, 1.6, MARBLE, e * 5.6, 0); s.moulded(.9, .9, [(0, 1.5), (.1, 1.65), (.1, 1.8)], MARBLE, e * 5.6, 0); s.turned([(.25, 1.8), (.15, 2.1), (.6, 2.6), (.75, 3.0), (.8, 3.4), (.6, 3.5), (.7, 3.7), (.55, 3.72)], [18, 12, 7][q], BRONZE, e * 5.6, 0)
    return s

def railing(s, a, b, q, high=1.1, t=LIME):
    """A stone railing with turned posts."""
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); s.beam((*a, .14), (*b, .14), .36, t, .28, True); s.beam((*a, high - .08), (*b, high - .08), .40, t, .16, True); m = max(1, int(L / (.34 if q < 1 else .8)))
    if q < 2: [s.turned([(.09, .28), (.06, .36), (.11, .52), (.06, .78), (.09, high - .16)], [6, 4][min(q, 1)], t, *(a + (b - a) * (i + .5) / m)) for i in range(m)]
    else: s.beam((*a, .6), (*b, .6), .1, t, .7)

def sherman_base(q):
    s = Solid(); L, W = 4.8, 2.0; h = 0
    for i in range(3): s.block(9.4 - i * .8, 12.6 - i * .8, i * .16, i * .16 + .16, PINK)
    pedestal(s, W + .6, L + .6, 2.3, PINK, .48, panel=q < 2, k=1.4); return s

def cube(q):
    s = Solid(); a = 2.44; u = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) - .5; k = 1 / np.sqrt(3); from_ = np.array([k, k, k]); v = np.cross(from_, (0, 0, 1)); c = from_[2]; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); R = np.eye(3) + K + K @ K / (1 + c); t = tone('1b1c1d', 'metal'); z0 = a * np.sqrt(3) / 2 + .12
    for ax in range(3):
        for e in (-.5, .5):
            o = [(ax + 1) % 3, (ax + 2) % 3]; p = np.zeros((4, 3)); p[:, ax] = e; p[:, o[0]] = [-.5, .5, .5, -.5]; p[:, o[1]] = [-.5, -.5, .5, .5]; p = p if e > 0 else p[::-1]; P = p @ R.T * a + (0, 0, z0); n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n); i, j = (P[1] - P[0]) / a, (P[3] - P[0]) / a
            if q > 1: s.face(P, t); continue
            m = P.mean(0) - n * .22; w = a / 2 - .10; P = P - (P - P.mean(0)) * .02; dent(s, P, .16, .10, t); r = .62; g = np.arange(12) / 12 * 2 * np.pi; o1 = [P.mean(0) - n * .10 + (i * np.cos(b) + j * np.sin(b)) * rr + n * d for rr, d in ((r, 0), (r * .92, .16), (r * .3, .16)) for b in g]; o1 = np.array(o1).reshape(3, 12, 3); s.loft(list(o1), t, 'b')   # a different disc sinks into each side
            for f in ((-.8, .0, .5, .16), (.8, .1, .16, .6), (.1, .85, .7, .12), (-.2, -.85, .5, .14)): q0 = P.mean(0) - n * .05 + i * f[0] + j * f[1]; s.beam(q0 - i * f[2] / 2, q0 + i * f[2] / 2, f[3], t, .12, True, up=n)
    s.turned([(.3, 0), (.12, .25)], 8, t); return s

# --- people's furniture ---
def cafe(q, frame=GREEN, sets=3, seed=1):
    """Folding tables and chairs, standing about as people left them."""
    s = Solid(); g = np.random.default_rng(seed)
    for k in range(sets):
        a = k * 1.9 + .4; x, y = (2.7 * np.cos(a), 2.7 * np.sin(a)) if k else (0, 0); s.turned([(.36, .70), (.37, .725), (.0001, .725)], [12, 8, 5][q], frame, x, y); 
        if q < 2: s.turned([(.04, .05), (.03, .70)], 5, frame, x, y); [s.beam((x, y, .10), (x + .27 * np.cos(b), y + .27 * np.sin(b), .02), .03, frame) for b in (.4, 1.97, 3.54, 5.11)]
        for c in range(3):
            b = c * 6.283 / 3 + g.uniform(-.4, .4); r = g.uniform(.62, .95); face = b + np.pi + g.uniform(-.5, .5); C = Solid(); w = .20
            if q < 1:
                for i in range(4): C.sheet([(-w, -.19 + i * .10, .44), (w, -.19 + i * .10, .44), (w, -.12 + i * .10, .44), (-w, -.12 + i * .10, .44)], frame)
                for e in (-w, w): C.beam((e, .20, .0), (e, -.22, .86), .022, frame); C.beam((e, -.24, .0), (e, .19, .44), .022, frame)
                [C.sheet([(-w, -.2 - (z - .66) * .13, z), (w, -.2 - (z - .66) * .13, z), (w, -.21 - (z - .66) * .13, z + .06), (-w, -.21 - (z - .66) * .13, z + .06)], frame) for z in (.67, .80)]
            elif q < 2: C.box(-w, w, -.19, .2, .43, .45, frame); C.sheet([(-w, -.2, .66), (w, -.2, .66), (w, -.23, .86), (-w, -.23, .86)], frame); [C.beam((e, .2, 0), (e, -.23, .86), .03, frame) for e in (-w, w)]; [C.beam((e, -.24, 0), (e, .19, .44), .03, frame) for e in (-w, w)]
            else: [C.sheet([(e, y0, 0), (e, y0 + .05, 0), (e, y1, h), (e, y1 - .05, h)], frame) for e in (-w, w) for y0, y1, h in ((.18, -.2, .86), (-.24, .19, .44))]; C.sheet([(-w, -.19, .44), (w, -.19, .44), (w, .2, .44), (-w, .2, .44)], frame); C.sheet([(-w, -.2, .66), (w, -.2, .66), (w, -.23, .86), (-w, -.23, .86)], frame)
            s.put(C, x + r * np.cos(b), y + r * np.sin(b), 0, np.degrees(face) - 90)
    return s

def umbrella(q, t): s = Solid(); n = 8; s.turned([(1.35, 2.12), (1.38, 2.28), (.75, 2.55), (.05, 2.72)], n, t); s.turned([(1.33, 2.13), (.04, 2.62)][::-1], n, t); s.turned([(.025, .1), (.02, 2.75)], [5, 3][q], STEEL); return s
def tent(q, t): s = Solid(); h = 2.15; r = lambda k, z: [(-k, -k, z), (k, -k, z), (k, k, z), (-k, k, z)]; s.loft([r(1.55, h - .08), r(1.55, h + .22), r(.75, h + .62), r(.02, h + 1.05)], t); s.loft([r(1.53, h - .08), r(.02, h + 1.0)][::-1], t); return s

def stall(q):
    """A stall of the farmers' market: a tent, tables, crates of fruit and vegetables."""
    s = Solid(); w, h = 1.5, 2.15; white = tone('e9e7e0', 'matt')
    for x in (-w, w):
        for y in (-w, w): s.beam((x, y, 0), (x, y, h), .04, STEEL)
    if q > 1: s.box(-1.4, 1.4, .8, 1.5, 0, .9, white, 'd'); return s
    g = np.random.default_rng(5); fruit = [tone(c, 'matt') for c in ('b8322a', 'd98b2b', '5f8a35', 'e0c23c', '7a2f4a', '8fae4a')]
    for y0, z in ((.75, .72), (-1.1, .72)): s.box(-1.42, 1.42, y0, y0 + .72, .18, z, tone('5a7d5a', 'matt'), 'd')
    for i in range(6):
        for y0, z in ((.80, .72), (1.12, .72)):
            x = -1.38 + i * .465; t = fruit[g.integers(6)]; s.box(x, x + .44, y0, y0 + .3, z, z + .16, WOOD, 'du')
            if q < 1:
                for a in range(3): cx, cy, zz = x + .09 + a * .13, y0 + (.09, .20, .10)[a], z + .13 + g.uniform(0, .04); s.turned([(.085, zz), (.065, zz + .06), (.0001, zz + .085)], 6, t, cx, cy)
            else: s.box(x + .02, x + .42, y0 + .02, y0 + .28, z, z + .19, t, 'd')
    for i in range(4): s.box(-1.7 + i * .5, -1.3 + i * .5, 1.65, 1.95, 0, .28 + (i % 2) * .28, WOOD, 'd')
    return s

def kiosk(q):
    """The round glass and steel subway entrance at 14th Street: a ribbed dome on a ring of posts."""
    s = Solid(); n = [24, 16, 10][q]; f = tone('2f4b46', 'metal'); r = 4.75; s.turned([(r, 0), (r, .5)], n, GRAN); s.turned([(r - .02, .5), (r - .02, 3.0)], n, GLASS)
    for i in range([12, 12, 6][q]): a = i / [12, 12, 6][q] * 2 * np.pi; c = np.array([np.cos(a), np.sin(a)]); s.beam((*(c * r), 0), (*(c * r), 3.1), .14, f)
    s.turned([(r + .1, 2.2), (r + .1, 2.35)], n, f); s.turned([(r + .1, 3.0), (r + .35, 3.05), (r + .4, 3.35), (r + .1, 3.4), (3.8, 4.1), (2.3, 4.65), (1.2, 4.9)], n, tone('d9dcda', 'metal')); s.turned([(1.2, 4.85), (1.2, 5.4), (1.4, 5.45), (.7, 5.85), (.12, 6.0), (.05, 6.7)], n // 2, f)
    if q < 1: [s.pipe([((r + .12) * np.cos(a), (r + .12) * np.sin(a), 3.42), (3.8 * np.cos(a), 3.8 * np.sin(a), 4.14), (2.3 * np.cos(a), 2.3 * np.sin(a), 4.7), (1.2 * np.cos(a), 1.2 * np.sin(a), 4.94)], .04, 4, f) for a in np.arange(12) / 12 * 2 * np.pi]
    s.box(-1.5, 1.5, 4.2, 4.95, 0, 2.3, tone('14181a', 'matt'), 'd'); s.box(-1.7, 1.7, 4.4, 5.15, 2.25, 2.75, tone('111111', 'matt')); s.box(-1.5, 1.5, 5.14, 5.18, 2.35, 2.65, tone('e6e6e2', 'lamp')); return s

def carousel(q):
    """Bryant Park's little merry-go-round."""
    s = Solid(); n = [24, 16, 10][q]; cream, green, red, gold = tone('ece2c6', 'matt'), tone('2f6b52', 'matt'), tone('a8342e', 'matt'), tone('c99c3c', 'gold'); s.turned([(3.7, 0), (3.7, .28), (.01, .28)], n, WOOD); s.turned([(.75, .28), (.75, 3.0)], 8, cream)
    s.loft([np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)] for a in [np.arange(n) / n * 2 * np.pi] for r, z in ((3.75, 2.65), (3.8, 3.15), (1.9, 3.95), (.1, 4.4))], lambda i, j: cream if i == 1 else (green if j % 2 else cream)); s.turned([(3.72, 2.66), (.5, 3.2)][::-1], n, cream); s.turned([(.25, 4.35), (.3, 4.6), (.05, 5.0)], 8, gold)
    if q < 2: [s.turned([(.02, 2.5), (.05, 2.56), (.02, 2.62)], 4, LAMP, 3.72 * np.cos(a), 3.72 * np.sin(a)) for a in np.arange(n) / n * 2 * np.pi]
    return s

def carousel_horse(q): c = Clay(tone('ece2c6', 'matt')); horse(c, 1., legs='trot', saddle=False); m = carved(c, .06, [300, 80][q]); s = Solid(); s.pipe([(0, 0, -.9), (0, 0, 4.4)], .05, 4, tone('c99c3c', 'gold')); s.block(.62, .8, 1.35, 1.64, tone('a8342e', 'matt'), skip=''); return m + s.mesh()

def planter(q):
    s = Solid(); n = [16, 10, 6][q]; s.turned([(.55, 0), (.75, .55), (.8, .6), (.72, .62), (.68, .52)], n, GREY); s.turned([(.7, .5), (.85, .75), (.75, 1.05), (.4, 1.3), (.05, 1.4)], n, HEDGE)
    if q < 1: g = np.random.default_rng(2); [s.turned([(.07, z), (.09, z + .05), (.01, z + .1)], 5, tone(['c94f5e', 'e4c04a', 'dcd6e6'][i % 3], 'matt'), r * np.cos(a), r * np.sin(a)) for i in range(16) for a, r in [(g.uniform(0, 6.28), g.uniform(.2, .75))] for z in [1.38 - .75 * r]]
    return s

def urn(q): s = Solid(); n = [18, 12, 6][q]; pedestal(s, .8, .8, 1.1, LIME, panel=q < 1, k=.6); s.turned([(.25, 1.1), (.13, 1.3), (.45, 1.65), (.62, 2.0), (.68, 2.1), (.6, 2.12), (.5, 2.0)], n, LIME); s.turned([(.55, 2.05), (.7, 2.3), (.5, 2.65), (.1, 2.8)], n, PLANT); return s

def bed(q):
    """The round garden in which Gandhi walks."""
    s = Solid(); n = [28, 16, 9][q]; ring(s, 3.4, 3.7, 0, .35, GREY, n); s.turned([(3.4, .3), (3.0, .75), (2.0, .7), (1.2, .55), (.9, .3)], n, PLANT); pedestal(s, .66, .78, 1.14, GREY, panel=False, k=.5); return s

def flagpole(q, k):
    """One of the ring of flags at Rockefeller Center; plain made-up colours."""
    s = Solid(); s.turned([(.05, 0), (.03, 7.5)], [6, 4, 3][q], STEEL); s.turned([(.02, 7.5), (.09, 7.58), (.02, 7.68)], 6, GOLD) if q < 2 else None; c = [tone(v, 'matt') for v in (('b3262c', 'e8e6df', '23407c'), ('2f7a43', 'e6c53a', 'b3262c'), ('3d7fb8', 'e8e6df', '3d7fb8'), ('d9a22a', 'b3262c', '2b2b2b'))[k]]; n = [6, 3, 1][q]; w, h, z = 1.5, .95, 6.45
    wave = lambda i: (.05 + i / n * w, .16 * np.sin(i / n * 6 + k) * (i / n), -.22 * (i / n) ** 2)
    for i in range(n):
        for j in range(3): a, b = wave(i), wave(i + 1); s.sheet([(a[0], a[1], z + a[2] + j * h / 3), (b[0], b[1], z + b[2] + j * h / 3), (b[0], b[1], z + b[2] + (j + 1) * h / 3), (a[0], a[1], z + a[2] + (j + 1) * h / 3)], c[2 - j])
    return s

def rink(q):
    """Rockefeller Center's plaza, 4.5 m below the street, and the red stone that carries the gilded figure on its west side."""
    s = Solid(); a, b, z = 9.6, 18.4, -4.5; wall = tone('8d7a6c', 'blocks'); s.face([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)], tone('dfe6e8', 'water'))
    for x, X, y, Y, f in ((-a - 1, -a, -b - 1, b + 1, [(-a, b), (-a, -b)]), (a, a + 1, -b - 1, b + 1, [(a, -b), (a, b)]), (-a, a, -b - 1, -b, [(-a, -b), (a, -b)]), (-a, a, b, b + 1, [(a, b), (-a, b)])): s.box(x, X, y, Y, 0, .95, tone('6b5a50', 'stone'), 'd'); s.box(x + .1, X - .1, y + .1, Y - .1, .95, 1.15, HEDGE, 'd'); (p, P), (r, R) = f; s.face([(p, P, 0), (r, R, 0), (r, R, z), (p, P, z)], wall)
    s.box(-a, -a + 1.7, -5.5, 5.5, z, .0, RED, 'dl'); s.box(-a, -a + 3.6, -6.2, 6.2, z, z + .5, RED, 'dl'); s.box(-a + .3, -a + 3.3, -5.9, 5.9, z, z + .53, WATER, 'dlrfb'); s.box(-a - .3, -a + 1.7, -2, 2, 0, .3, RED, 'd')
    [jet(s, (-a + 1.6, y, -1.6), (-a + 3.0, y, z + .5), .15, .07) for y in np.linspace(-5, 5, 9)] if q < 1 else None; return s

POOL = 29.75
def pool(q):
    """One of the two pools of the World Trade Center memorial, sunk into the ground: water runs down the four walls into a basin, and from there into a square hole."""
    s = Solid(); H, I, z = POOL, 27.6, -9.1; b = tone('3d3830', 'metal'); w, falls = tone('39393a', 'stone'), tone('59646a', 'stone'); dark = tone('0b0c0d', 'matt'); sheet = tone('9fb3b8', 'water'); n = [12, 6, 2][q]
    for k in range(4):
        r = Solid(); r.face([(-H, H, 0), (H, H, 0), (H, H, .62), (-H, H, .62)][::-1], w); r.face([(-H, H, .62), (H, H, .62), (H - 1.25, H - 1.25, .98), (-H + 1.25, H - 1.25, .98)][::-1], b); r.face([(-H + 1.25, H - 1.25, .98), (H - 1.25, H - 1.25, .98), (H - 1.25, H - 1.25, -.35), (-H + 1.25, H - 1.25, -.35)][::-1], b)   # the wall with the names, leaning towards you
        r.face([(-H + 1.25, H - 1.25, -.35), (H - 1.25, H - 1.25, -.35), (I, I, -.4), (-I, I, -.4)][::-1], sheet); c = np.linspace(-I, I, n + 1)
        for i in range(n): r.face([(c[i], I, -.4), (c[i + 1], I, -.4), (c[i + 1], I, z), (c[i], I, z)][::-1], falls); q or r.face([(c[i], I - .12, -.42), (c[i + 1], I - .12, -.42), (c[i + 1], I - .55, z), (c[i], I - .55, z)][::-1], MIST)
        r.face([(-I, I, z), (I, I, z), (4.6, 4.6, z), (-4.6, 4.6, z)][::-1], tone('26353a', 'water')); r.face([(-4.6, 4.6, z), (4.6, 4.6, z), (4.6, 4.6, z - 6), (-4.6, 4.6, z - 6)][::-1], tone('3a4143', 'stone')); q or r.face([(-4.55, 4.5, z + .02), (4.55, 4.5, z + .02), (4.4, 4.3, z - 6), (-4.4, 4.3, z - 6)][::-1], MIST); s.put(r, turn=k * 90)
    s.face([(-4.6, -4.6, z - 6), (4.6, -4.6, z - 6), (4.6, 4.6, z - 6), (-4.6, 4.6, z - 6)], dark); return s

def tiled(s, size=7.):
    """The same flat faces cut into squares of so many metres. With hills each corner is lifted to the ground below it and nothing in between: in the middle of a floor 80 m long the ground came through as a dark patch."""
    import shapely
    out = Solid()
    for p, t in s.l:
        whole = shapely.Polygon(p[:, :2]); x, y, X, Y = whole.bounds
        for i in range(int(np.floor(x / size)), int(np.ceil(X / size))):
            for j in range(int(np.floor(y / size)), int(np.ceil(Y / size))):
                for piece in shapely.get_parts(whole.intersection(shapely.box(i * size, j * size, (i + 1) * size, (j + 1) * size))):
                    if piece.geom_type == 'Polygon' and piece.area > .01: out.face([(u, v, p[0, 2]) for u, v in np.array(shapely.geometry.polygon.orient(piece).exterior.coords)[:-1]], t)
    s.l = out.l

def memorial_paving(s):
    """The stone floor of the memorial's plaza and of the square around the Oculus: pale grey granite, with holes for the two pools. The outlines are read off our own map from above; real are only the pools' places."""
    import shapely
    t = np.radians(-28); e, f = np.array((np.cos(t), np.sin(t))), np.array((-np.sin(t), np.cos(t))); o = np.array((-5336.7, -1985.)); stone = tone('8b8b86', 'blocks'); H = POOL + .35
    plaza = shapely.Polygon([(-5402.6, -1914.3), (-5253.3, -1988.2), (-5293.2, -2190.6), (-5428.9, -2117.1)]).buffer(-1.5); pools = [np.array(c) for c in ((-5336.7, -1985.), (-5329., -2106.))]
    local = lambda g: shapely.transform(g, lambda p: np.c_[(p - o) @ e, (p - o) @ f]); cuts = sorted(u for c in pools for u in ((c - o) @ e - H, (c - o) @ e + H)); g = local(plaza)
    for c in pools: u, v = (c - o) @ e, (c - o) @ f; g = g.difference(shapely.box(u - H, v - H, u + H, v + H))
    for a, b in zip([-999] + cuts, cuts + [999]):
        for piece in shapely.get_parts(g.intersection(shapely.box(a, -999, b, 999))):
            if piece.geom_type == 'Polygon' and piece.area > 1: s.face([(*(e * x + f * y), .12) for x, y in np.array(shapely.geometry.polygon.orient(piece).exterior.coords)[:-1]], stone)
    oculus = np.array([(-5229.5, -2006.6), (-5218.4, -1994.1), (-5115.3, -2037.3), (-5125.1, -2061.0), (-5150.1, -2098.6), (-5249.0, -2069.3)]) - o
    s.face([(*p, .12) for p in oculus][::-1], stone)
    tiled(s)

def atlas_base(q): s = Solid(); s.block(4.2, 4.2, 0, .3, DARK); s.loft([[(-1.5, -1.5, .3), (1.5, -1.5, .3), (1.5, 1.5, .3), (-1.5, 1.5, .3)], [(-1.0, -1.0, 4.2), (1.0, -1.0, 4.2), (1.0, 1.0, 4.2), (-1.0, 1.0, 4.2)]], GREY, 'b'); return s
def holley(q): s = Solid(); s.block(4.6, 3.2, 0, .2, LIME); s.block(3.2, 1.2, .2, .9, LIME); pedestal(s, .8, .75, 2.1, LIME, .7, panel=q < 1, k=.6); [(s.block(.4, .5, .9, 1.9, LIME, e * 1.3, 0), s.block(.6, .25, .9, 1.6, LIME, e * .8, 0), s.moulded(.4, .5, [(0, 1.85), (.08, 1.95), (.08, 2.05)], LIME, e * 1.3, 0)) for e in (-1, 1)]; return s
def bull_stones(q): return solid(lambda s: s.block(3.0, 5.6, 0, .02, GREY))

def build():
    def P(name, f, *far, soft=40., step=(.02, .03, .05), use=None, **o): return part(name, *[(f(q), d) for q, d in zip(use or ((0, 2) if len(far) == 2 and far[1] > 599 else range(3)), far)], soft=soft, step=step, **o)   # `use`: which of the three grades of detail
    def plinth(name, w, d, h, t, count=2, k=1., far=(45, 700)): P(name, lambda q: solid(lambda s: pedestal(s, w, d, h - count * .18, t, steps(s, w + .9 * k, d + .9 * k, count, .18, .35, t) if count else 0., panel=q < 1, k=k)), *far)
    circle = lambda n, start=0.: np.arange(n) / n * 2 * np.pi + start
    mine = len(PARTS)   # things that many of the places share
    for name, h, r in (('water arc', .34, .009), ('water arc high', .85, .019)): P(name, lambda q: solid(lambda s: jet(s, (0, 0, 0), (0, 1, 0), h, r)), 60, shade=False, step=.001)
    P('stars and stripes', lambda q: solid(lambda s: [s.sheet([(x * .19, 0, z / 3), (x * .19 + .19, 0, z / 3), (x * .19 + .19, 0, z / 3 + 1 / 3), (x * .19, 0, z / 3 + 1 / 3)], tone('ffffff', 'flag')) for x in range(10) for z in range(3)]), 250, shade=False)
    P('water jet', lambda q: solid(lambda s: s.turned([(.012, 0), (.018, .6), (.032, .92), (.01, 1)], 4, SPRAY)), 60, shade=False, step=.001)
    P('marble column', marble_column, 84, 1500); P('marble figure', marble_figure, 56, 500, step=(.005, .01, .02)); P('marble general', marble_general, 50, 250, step=(.005, .01)); [P(f'flying figure {k}', lambda q: flying(q, e), 60, 250, step=(.01, .02)) for k, e in (('right', 1), ('left', -1))]; P('old lamp', lambda q: solid(lambda s: lamp(s, 0, 0, 0, 3, BRONZE, q)), 40, 250, step=(.008, .02), use=(0, 2))
    plinth('pedestal', 1.9, 1.9, 3.4, GRAN); P('stone railing', lambda q: solid(lambda s: railing(s, (-.85, 0), (.85, 0), q)), 35, 250, step=(.005, .01)); P('chairs green', cafe, 30, 170, reach=.6, step=(.008, .015), use=(0, 2)); P('chairs red', lambda q: cafe(q, tone('b9302c', 'matt'), 3, 7), 30, 170, reach=.6, step=(.008, .015), use=(0, 2))
    for k, c in (('sand', 'e3dcc6'), ('teal', '2e8f94')): P(f'umbrella {k}', lambda q: umbrella(q, tone(c, 'matt')), 200, step=.01)
    def statue(name, x, y, turn, high, figure_, tall, usual=2.6): put('pedestal', x, y, turn, 0, high / 3.4); figure(figure_, x, y, turn, high, tall, usual)
    def corners(at, turn, k, y, z=0.):   # the winged figures over an arch, on both sides
        for a, f in ((0, 1), (180, 1)): p = spot(at, turn + a, 0, y); [put(f'flying figure {n}', *p, turn + a, z, k, LIT) for n in ('left', 'right')]
    # Washington Square
    w = (-3979.5, 137.3); P('washington arch', washington_arch, 120, 2200, reach=3., step=(.015, .04)); put('washington arch', *w, UP, seed=LIT); corners(w, UP, 1., 2.6); [figure('marble general', *on_grid(w, e * 6.6, 3.05), UP, 3.15, 3.9) for e in (-1, 1)]
    f = (-4009, 91.6); P('washington fountain', washington_fountain, 84, 800); put('washington fountain', *f, seed=LIT); [arc(f, 0, (9.8 * np.cos(a), 9.8 * np.sin(a)), (2.6 * np.cos(a), 2.6 * np.sin(a)), .3, False) for a in circle(16)]
    statue('garibaldi', -3958.7, 63.5, 180, 3.4, 'man', 2.9); P('holley pedestal', holley, 50, 300); put('holley pedestal', -4062, 125.8, 200); figure('bust', -4062, 125.8, 200, 2.8, 1.07, .9)
    # Union Square
    plinth('washington pedestal', 2.3, 4.5, 4.0, GRAN, 1, 1.2, (60, 900)); put('washington pedestal', -3438.5, 596.5, 180, seed=LIT); figure('rider arm out', -3438.5, 596.5, 180, 4., 4.1, 4.1); statue('lincoln', -3389, 690, 180, 3.5, 'man cloak', 2.45); statue('lafayette', -3377.9, 631.1, 100, 2.2, 'man speaking', 2.4)
    P('gandhi bed', bed, 45, 250, use=(1, 2)); put('gandhi bed', -3490.8, 615.8, 200); figure('gandhi', -3490.8, 615.8, 200, 1.14, 1.98, 1.98); P('independence flagstaff', drum, 84, 1300); put('independence flagstaff', -3404.2, 658.5); put('stars and stripes', -3404.2, 658.5, 60, 29.6, 3.4, 5)
    P('subway kiosk', kiosk, 70, 1500); put('subway kiosk', -3470, 587, 200); put('subway kiosk', -3403.8, 587.5, 160); g = np.random.default_rng(4); P('market stall', stall, 30, 90, 350, step=(.005, .01, .02)); [P(f'tent {n}', lambda q: tent(q, tone(c, 'matt')), 500, step=.01) for n, c in (('white', 'e8e6df'), ('green', '3f7a4d'), ('sand', 'c9b98d'))]
    for i in range(18): x, y, t = (-3479.6 + i * .33, 601 + i * 4.6, 90) if i < 10 else (*on_grid((-3452.5, 695), 0, (i - 10) * 4.7), EAST); t += g.uniform(-3, 3); put('market stall', x, y, t, seed=i); put('tent ' + ('white', 'white', 'green', 'white', 'sand')[i % 5], x, y, t)
    # Columbus Circle and the corner of Central Park
    c = (-2694.8, 4227.8); P('columbus column', columbus, 84, 2600, step=(.015, .04)); put('columbus column', *c, DOWN, seed=LIT); put('columbus', *c, DOWN, 19.2, 1., LIT); figure('marble figure', *spot(c, DOWN, 0, 2.95), DOWN, 2.5, 2.6); P('circle garden', circle_garden, 84, 900, step=(.02, .03, .05))
    for a, w in CIRCLE: [put('circle garden', *c, t) for t in (a + 4, a + w - 63)]; [arc(c, 0, (16.4 * np.cos(b), 16.4 * np.sin(b)), (14.1 * np.cos(b), 14.1 * np.sin(b)), .4) for b in np.radians(np.arange(a + 9, a + w - 7, 10.))]
    P('maine monument', maine, 84, 1400); m = (-2616.9, 4247.4); put('maine monument', *m, 105, seed=LIT); [figure('marble figure', *spot(m, 105, x, y), 105 + t, z, h) for x, y, z, h, t in ((2.6, 4.0, 1.9, 3.0, -20), (-2.7, 4.0, 1.9, 3.0, 20), (0, 5.3, 2.35, 2.3, 0))]; P('steel globe', globe, 84, 1000, soft=60); put('steel globe', -2679.8, 4306.4, 200, seed=LIT)
    # Bryant Park and the Library
    P('lowell fountain', lowell, 62, 700); put('lowell fountain', -2882, 2664.4, WEST, seed=LIT); b = (-2769.7, 2601.9); P('bryant memorial', bryant, 62, 700); put('bryant memorial', *b, WEST, seed=LIT); [put('marble column', *spot(b, WEST, x * 2.2, y * 1.25), WEST, .48, 5.12 / 10.8, LIT) for x in (-1, 1) for y in (-1, 1)]; figure('seated man', *spot(b, WEST, 0, .1), WEST, 2.68, 2.35)
    [put('stone railing', *spot(b, WEST, e * x, 0), WEST) for e in (-1, 1) for x in (4.25, *(6.95 + 1.7 * i for i in range(5)))]
    k = (-2862, 2601); P('carousel', carousel, 62, 1500); put('carousel', *k, seed=LIT); P('carousel horse', carousel_horse, 60, 200, step=(.01, .02)); [put('carousel horse', k[0] + r * np.cos(a), k[1] + r * np.sin(a), np.degrees(a), .5 + .12 * (i % 3), .48, i) for i, a in enumerate(circle(10)) for r in [(2.0, 3.0)[i % 2]]]
    park, h = (-2830, 2640), np.random.default_rng(86); g.random(69)   # so that chance deals the same to the squares after this one
    def seat(u, v, shade=False): x, y = on_grid(park, u + h.uniform(-.6, .6), v + h.uniform(-.6, .6)); put('chairs green', x, y, h.uniform(0, 360)); put('umbrella sand', x, y) if shade else None
    for u in range(-44, 38, 7): seat(u, 25.6); seat(u, -34.2)
    for v in (-26, -18, -10, -2, 6, 14): seat(40.6, v)
    for a in np.radians([-50, -25, 0, 25, 50]): seat(-56.8 + 17 * np.cos(a), -4.4 + 17 * np.sin(a))
    for u in (48.4, 53.8): [seat(u, v, True) for v in (9, 4.2, -.6, -5.4, -10.2)]   # the umbrellas behind the library and west of the fountain stand where the photos of 2016 and 2018 show them; chairs are set by chance
    for u, v in ((-80, -1), (-73.6, 6), (-73.6, -1.4), (-73.6, -8), (-80, -8), (-73.6, -14.6)): seat(u, v, True)
    for v in (42.7, 31.3, 26.4, -28.3, -35.1, -42.6):   # on the terrace before the library's wings, which lies 1.25 m high (site/js/famous-fifth.js)
        x, y = on_grid((-2720, 2576), 44.6, v); put('umbrella sand', x, y, 0, 1.25, 1.3); [put('chairs green', *on_grid((-2720, 2576), 44.6 + e, v + h.uniform(-.8, .8)), h.uniform(0, 360), 1.25) for e in (-1.6, 1.6)]
    P('stone urn', urn, 49, 400, use=(1, 2)); [put('stone urn', *on_grid(park, u, v), UP, seed=i) for i, (u, v) in enumerate(((-51.6, 26.4), (42.2, 26.4), (42.2, -35), (-51.6, -35)))]
    # The Library's lions belong to the building: site/js/famous-fifth.js.
    # Herald and Greeley Squares
    n = (-3176.3, 2265.2); P('bennett memorial', bennett, 70, 1500); put('bennett memorial', *n, DOWN, seed=LIT); figure('robed woman', *spot(n, DOWN, 0, .3), DOWN, 5.75, 3.2); [figure('athlete', *spot(n, DOWN, e * 1.55, .75), DOWN + e * 75, 3.4, 2.2) for e in (-1, 1)]; statue('greeley', -3240.4, 2061.9, UP, 2.2, 'seated man', 2.2, 2.3); P('planter', planter, 35, 300, use=(0, 2))
    for i in range(7): x, y = -3196.5 - i * 1.55, 2271 - i * 5.8; put('chairs red', x, y, g.uniform(0, 360)); put('umbrella teal', x, y); put('planter', x - 3.4, y + 2.0, 0, seed=i)
    for i in range(6): x, y = on_grid((-3238, 2079), g.uniform(-3, 5), i * 3.6 - 4); put('chairs red', x, y, g.uniform(0, 360)); put('umbrella teal', x, y) if i % 2 else None
    # Bowling Green, the bull and the girl
    P('iron fence', fence, 35, 500, reach=.8, step=(.005, .01, .02)); P('gate post', lambda q: solid(lambda s: (s.block(.32, .32, 0, 1.7, IRON), s.turned([(.05, 1.7), (.2, 1.9), (.05, 2.1)], 6, IRON))), 400); fenced(); f = (-5377.5, -2778); P('bowling green fountain', bowling_fountain, 70, 700); put('bowling green fountain', *f, seed=LIT); [arc(f, 0, (np.cos(a), np.sin(a)), (3.6 * np.cos(a), 3.6 * np.sin(a))) for a in circle(12)]
    put('bull', -5360.3, -2712, -22, 0, 1., LIT); put('girl', -5143, -2568, WEST)
    # Grand Army Plazas
    P('sherman pedestal', sherman_base, 50, 800); put('sherman pedestal', -1948.4, 3866.5, DOWN + 6, seed=LIT); put('sherman', -1948.4, 3866.5, DOWN + 6, 2.78, 1., LIT); P('pulitzer fountain', pulitzer, 84, 800); put('pulitzer fountain', -1995.6, 3781, -20, seed=LIT); figure('robed woman', -1995.6, 3781, -20, 5.0, 2.36)
    B, a = (-1680.5, -6330.5), 190.5; R = lambda x, y: spot(B, a, x, y); P('soldiers and sailors arch', brooklyn_arch, 130, 2600, reach=3., step=(.015, .04)); put('soldiers and sailors arch', *B, a, seed=LIT); corners(B, a, 1.176, 5.7, -1.61); P('quadriga horse', car_horse, 125, 1500, step=(.01, .02, .03)); [put('quadriga horse', *R(x, 1.9 - abs(x) * .25), a - x * 4, 23.9, 1.28, LIT) for x in (-2.7, -.95, .95, 2.7)]; figure('robed woman', *R(0, -1.5), a, 25.6, 4.4)
    for e, who in ((-1, 'soldier'), (1, 'man')):   # each bronze group: men pressing forward, and a winged figure above them
        for x, y, z, H, t in ((-1.2, .7, 5.45, 2.9, 14), (.1, 1.0, 5.45, 3.0, 0), (1.3, .7, 5.45, 2.9, -14), (-.6, .15, 6.3, 3.0, 8), (.75, .15, 6.3, 3.0, -8)): figure(who, *R(e * 8.775 + x, 5.9 + y), a + t, z, H)
        put('angel', *R(e * 8.775, 5.7), a, 8.4, 3.2 / 2.6, LIT); put('angel', *R(e * 9.2, 1.5), a, 23.4, 3.3 / 2.6, LIT)
    f = (-1697, -6232.5); P('bailey fountain', bailey, 77, 700); put('bailey fountain', *f, seed=LIT); [figure('athlete', f[0] + x, f[1] + y, t, z, h) for x, y, z, t, h in ((0, 2.7, -.5, 0, 3.0), (-2.7, -.7, -.45, 95, 2.6), (2.7, -.7, -.45, -95, 2.6), (.4, -3.0, -.5, 170, 2.6))]   # up to their hips in the water
    figure('athlete', f[0] - .62, f[1] + .1, 10, 3.3, 3.3); figure('robed woman', f[0] + .62, f[1] + .05, -10, 3.3, 3.2); [arc(f, 0, (2.2 * np.cos(u), 2.2 * np.sin(u)), (4.3 * np.cos(u), 5.2 * np.sin(u)), .6) for u in circle(10, .2)]; P('eagle column', eagle_column, 84, 1100)
    for x, y, t in ((-1710.5, -6404.6, -8), (-1680.6, -6412.7, 0), (-1656.7, -6405.7, 8), (-1628.6, -6392.8, 20)):
        put('eagle column', x, y, t); put('eagle', x, y, t, 15.9, 2.0 / 1.2, LIT); [put('eagle', *spot((x, y), t + 45 + k * 90, 0, 1.25), t + 45 + k * 90, 7.9, 1.3 / 1.2) for k in range(4)]
    # the World Trade Center memorial
    P('memorial pool', pool, 90, 1400, shade=False, step=(.02, .02)); put('memorial pool', -5336.7, -1985, -28, seed=LIT); put('memorial pool', -5329, -2106, -28, seed=LIT)
    # and around
    f = (-1760.2, 4921); P('bethesda fountain', bethesda, 84, 800); put('bethesda fountain', *f, 174, seed=LIT); figure('angel', *f, 174, 4.5, 2.9); [figure('athlete', *spot(f, 174 + k * 90, 0, .95), 174 + k * 90, 2.42, 1.25) for k in range(4)]
    flat = lambda name, make, far, near=0: part(name, *([(solid(lambda s: s.face([(0, 0, -2), (.1, 0, -2), (0, .1, -2)], GREY)), near)] if near else []), (solid(make), far), shade=False); flat('lincoln center paving', lincoln_paving, 3500); put('lincoln center paving', -2821.2, 4699.3); flat('memorial paving', memorial_paving, 3500); put('memorial paving', -5336.7, -1985.); flat('bryant lawn', bryant_lawn, 4000, 170); put('bryant lawn', *park); flat('bryant lawn ground', bryant_ground, 2500); put('bryant lawn ground', *park)   # the lawn close by is lawns.js's
    f = (-2821.2, 4699.3); P('lincoln center fountain', lincoln_fountain, 84, 700); put('lincoln center fountain', *f, seed=LIT); [put('water jet', round(f[0] + r * np.cos(a), 1), round(f[1] + r * np.sin(a), 1), 0, 0, h) for r, m, h in ((1.6, 9, 4.2), (2.9, 14, 3.2), (4.2, 20, 2.2)) for a in circle(m)]
    f = (-4828, -1980.3); P('city hall fountain', city_hall_fountain, 70, 600); put('city hall fountain', *f, 34, seed=LIT); put('old lamp', *f, 34, 4.0, .5, LIT); [put('old lamp', *spot(f, 34, x * 4.47, y * 4.47), 34, 1.2, 1., LIT) for x in (-1, 1) for y in (-1, 1)]
    rk = (-2400.3, 3181.5); P('sunk plaza', rink, 60, 700); put('sunk plaza', *rk, UP, seed=LIT); put('prometheus', *on_grid(rk, -8.9, 0), EAST, .3, 1., LIT); [P(f'flagpole {i}', lambda q: flagpole(q, i), 40, 500, shade=False, step=(.01, .02)) for i in range(4)]
    for i, (x, n) in enumerate([(e * (13.0 if abs(n) < 19 else 16.8), n) for e in (-1, 1) for n in np.linspace(-29, 29, 19) if not (e < 0 and abs(n) < 6)] + [(x, e * 31.6) for e in (-1, 1) for x in np.linspace(-10, 10, 8)]): put(f'flagpole {i * 7 % 4}', *on_grid(rk, x, n), UP + 8 * np.sin(i), seed=i)
    P('atlas pedestal', atlas_base, 700); put('atlas pedestal', -2289, 3217, EAST, seed=LIT); put('atlas', -2289, 3217, EAST, 4.2, 1., LIT); P('black cube', cube, 50, 600, soft=20); put('black cube', -3465.3, -10.6, 20)
    t = (-2443.4, 6895.6); P('riverside monument', riverside, 112, 2600, reach=3., step=(.01, .02, .04)); put('riverside monument', *t, 150, seed=LIT); [put('marble column', t[0] + 7.2 * np.cos(a), t[1] + 7.2 * np.sin(a), 0, 6.8, 1., LIT) for a in circle(12)]
    t = (-2157.5, -4242.3); P('martyrs column', martyrs, 112, 3000, reach=3., step=(.01, .02, .04)); put('martyrs column', *t, 45, seed=LIT); [put('eagle', *spot(t, k * 90, 0, 9.05), k * 90, 2.2, 1.6 / 1.2) for k in range(4)]
    for _, l in PARTS[mine:]:
        for m, _ in l: m.o = np.round(m.o * 7) / 7   # coarser shade packs better
    if os.environ.get('STANDINS'):   # to try this file alone
        have = {n for n, _ in PARTS}; s = Solid(); s.block(.7, .5, 0, 2.6, BRONZE, skip='')
        for n in sorted({p[0] for p in PUT} - have): part(n, (s, 60), shade=False)
