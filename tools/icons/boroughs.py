"""Brooklyn, Queens, Staten Island, and the waterfront of Jersey City and Hoboken.

Outlines, steps and heights are the city's (its 3-D model of 2014, by building number) or those volunteers drew for OpenStreetMap (parts-boroughs.json, see parts.py). Colours, bays and floors are read
from photographs by eye. Where a shape was divided by hand from pictures, a comment says so.
"""
import numpy as np
import shapely

import kit
from kit import Building, circle, modelled, rect
from parts import parted, stacked

SAME = {}
LIKE = [.35, .3, 0, 0, *[.07] * 4, *[.03] * 3, .15, *[.04] * 3, .06, *[.015] * 3, .15, .5, .25, 0, .1]   # how far two styles may lie apart and still count as one, number by number (see kit.py)


def true(c, glass=False, by=.4):
    """The colours below were read off photographs taken in the sun. What a wall really gives back is less: white glazed brick .58, limestone and pale precast .33 to .45, buff brick .3, red brick .18, clear glass with a dark room behind it .05 to .11. Warm colours are also less strong than in such pictures. The map's light does the rest (above.js)."""
    if not c: return c
    v = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float); warm = np.clip((v[0] - v[2]) / 40, 0, 1) * (not glass); v += (v @ (.3, .59, .11) - v) * by * warm; v = (v / 255) ** 2.2; y = max(v @ (.21, .72, .07), 1e-3)
    v *= min(1, .19 * y ** -.45) if glass else np.interp(y, (0, .19, .3, .45, .9), (1, 1, .82, .68, .66)); return '%02x%02x%02x' % tuple(np.clip(np.round(v ** (1 / 2.2) * 255), 0, 255).astype(int))


def W(wall, glass='2b3238', sill=None, **k):
    """A style without a name of its own; towers with the same walls share one, which keeps the table short."""
    wall, sill, glass = true(wall), true(sill), true(glass, True); k = {**dict(gloss=.7, vary=.5), **k}; key = repr((wall, glass, sill, sorted(k.items())))
    if key in SAME: return SAME[key]
    n = kit.style('boroughs ' + str(len(SAME)), wall, glass, sill, **k); v = kit.STYLES[-1]
    for m in SAME.values():   # one that nobody could tell from it will do
        if all(abs(a - b) <= d for a, b, d in zip(kit.STYLES[kit.NAMES[m]], v, LIKE)): kit.STYLES.pop(); del kit.NAMES[n]; n = m; break
    SAME[key] = n; return n


def panes(wall, glass, sill=None, floor=3.15, bay=1.5, **k): return W(wall, glass, sill, **{**dict(bay=bay, floor=floor, x=(.04, .96), y=(.16, .97), shine=.35, gloss=.95, vary=.35), **k})   # a glass curtain wall
def grid(wall, glass='39434b', floor=3.1, bay=3., x=(.16, .84), y=(.18, .86), **k): return W(wall, glass, floor=floor, bay=bay, x=x, y=y, **{**dict(gloss=.8, deep=.3), **k})   # a frame with a deep window in each field
def piers(wall, glass='343d45', sill=None, floor=3.1, bay=2.4, x=(.3, .82), y=(.2, .92), **k): return W(wall, glass, sill, floor=floor, bay=bay, x=x, y=y, **{**dict(gloss=.75, deep=.25), **k})   # upright piers, windows and panels between them
def bands(wall, glass='3a4650', floor=3.1, bay=1.6, y=(.36, .96), **k): return W(wall, glass, floor=floor, bay=bay, x=(.03, .97), y=y, kind='bands', **{**dict(gloss=.85, vary=.4), **k})
def brick(wall, glass='30363b', floor=3.0, bay=3., x=(.3, .7), y=(.26, .8), **k): return W(wall, glass, floor=floor, bay=bay, x=x, y=y, **{**dict(gloss=.55, vary=.6, deep=.2), **k})
def bare(wall, shine=0., night=0.): return W(wall, kind='solid', shine=shine, night=night)


def tiered(*tiers, roof=None, slope=None, side=None, under=None):
    """look() for parted() and modelled(): a style for each tier, as (up to this height, style); side(direction, z, c) may choose another one for a wall, direction 0 is east and 90 north."""
    tiers = [t if isinstance(t, tuple) else (9999, t) for t in tiers]
    def look(z, n, c, low, high, area, tag='', sloping=False):
        if tag == 'under': return under or tiers[0][1]
        if abs(n[2]) > .93 and not sloping: return roof
        if sloping or abs(n[2]) > .12: return slope or roof
        s = side(np.degrees(np.arctan2(n[1], n[0])) % 360, z, c) if side else None; return s or next((s for top, s in tiers if z <= top), tiers[-1][1])
    return look, [t for t, _ in tiers[:-1]]


SCAN = {'Southampton': (99, 104, 6), 'East Hampton': (91, 96, 6), 'Newport Shore 1': (98.5, 103, 6), 'Newport Shore 2': (91, 96, 6), '575 Washington Boulevard': (92.5, 102, 11), '545 Washington Boulevard': (92.5, 102, 11), 'Harborside Plaza 10': (94.5, 96, 5),
        '480 Washington Boulevard': (124, 132, 12), 'Crystal Point': (124, 133, 5), 'BKLYN Air': (122, 125, 3), 'W Hoboken': (85, 93.5, 5)}   # the roof of the tallest part, the top of the machine floor on it and how far that stands back: laser scans of 2014 and 2017, where volunteers' heights were far off


def scanned(key, blocks):
    """The tallest part of a tower at the height that the laser scan shows."""
    if key not in SCAN: return blocks
    roof, top, d = SCAN[key]; *l, b = sorted(blocks, key=lambda b: b[3]); m = shapely.buffer(b[0], -d, join_style='mitre'); return [*l, block(b[0], b[1], roof), *([block(largest(m), roof, top)] if not m.is_empty else [])]


def tower(name, *tiers, change=None, title=None, key=None, **k):
    """A tower from parts-boroughs.json (under `key` if the name is another there) with a style for each tier. change(blocks) alters the blocks first."""
    look, cuts = tiered(*tiers, **k)
    def cut(blocks):
        out = []
        for b in change(blocks) if change else scanned(key or name, blocks):
            low, eaves, zs = b[1], b[2], [z for z in cuts if b[1] + .5 < z < b[2] - .5]
            for i, (p, q) in enumerate(zip([low, *zs], [*zs, eaves])): last = i == len(zs); out.append((b[0], p, q, b[3] if last else q, b[4] if last else '', b[5], b[6], str(sum(z <= p + .1 for z in cuts)), b[8]))
        return out
    return parted(key or name, look, 'boroughs', turn=0, title=title or name, change=cut)


def city(name, bin_, *tiers, least=.4, **k): look, cuts = tiered(*tiers, **k); return modelled(name, bin_, look, turn=0, least=least, cuts=cuts)


def block(g, low, high, tag=''): return (g, low, high, high, '', None, False, tag, '')
def largest(g): return max(shapely.get_parts(g), key=lambda q: q.area)


def half(g, direction, share):
    """The part of an outline that lies furthest in a direction (degrees, 0 east), `share` of its length."""
    a = np.radians(direction); d = np.array([np.cos(a), np.sin(a)]); s = shapely.get_coordinates(g) @ d; k = s.max() - share * (s.max() - s.min()); far = 999.; e = np.array([-d[1], d[0]]); return shapely.intersection(g, shapely.Polygon([d * k - e * far, d * k + e * far, d * (k + far) + e * far, d * (k + far) - e * far]))


def straight(name, bin_, slack, *tiers):
    """One of the city's shapes with a wavy outline of too many corners, built again from its roofs with a few less."""
    look, _ = tiered(*tiers); b = city(name, bin_, *tiers); f = [(p[0, 2], shapely.make_valid(shapely.Polygon(p[:, :2]))) for _, p in b.faces if np.ptp(p[:, 2]) < .1]; new = Building(name, b.x, b.y, 0); l = []
    for z in sorted({round(z) for z, _ in f}): g = shapely.union_all([shapely.buffer(q, .15, join_style='mitre') for h, q in f if round(h) == z]); l += [block(shapely.simplify(q, slack), 0, z) for q in shapely.get_parts(g) if q.area > 40]
    for p, tag, _ in stacked(l): n = p.mean(0); new.face(p, None if tag is None else look(n[2], np.array([1., 0, 0]), n, p[:, 2].min(), p[:, 2].max(), 99., '', False))
    return new


def slide(direction, *rows, which=0):
    """change(): the tallest block steps back in one direction only; rows are (share of its length seen from there, its height)."""
    def change(blocks): l = sorted(blocks, key=lambda b: -b[3]); b = l.pop(which); return l + [b if s >= 1 else block(half(b[0], direction, s), b[1], h) if h else b for s, h in rows]
    return change


def made(fn, which=0):
    """change(): the tallest block is replaced by fn(its outline), a list of blocks."""
    def change(blocks): l = sorted(blocks, key=lambda b: -b[3]); b = l.pop(which); return l + fn(b[0])
    return change


def back(g, d): return largest(shapely.buffer(g, -d, join_style='mitre'))
def shift(g, direction, d): a = np.radians(direction); return shapely.affinity.translate(g, d * np.cos(a), d * np.sin(a))


def ribs(b, style, gap, out=.6, wide=.7, low=0., high=9999., least=6., top=0.):
    """Upright ribs that stand out from the walls, so that the piers of a tower catch the light from afar: three narrow faces each, about `gap` metres apart. `top` lets them rise above the roof."""
    new = []
    for _, p in b.faces:
        z0, z1 = max(p[:, 2].min(), low), min(p[:, 2].max(), high)
        if len(p) != 4 or np.ptp(p[:2, 2]) > .1 or abs(p[0, 2] - p[:, 2].min()) > .1 or z1 - z0 < least: continue
        a, c = p[0, :2], p[1, :2]; L = np.hypot(*(c - a))
        if L < gap * .8 or np.hypot(*(p[2, :2] - c)) > .1: continue
        d = (c - a) / L; n = np.array([d[1], -d[0]]); m = max(1, round(L / gap)); z1 += top
        for i in range(m + 1):
            q = a + d * np.clip(L * i / m, wide / 2, L - wide / 2); u, v = q - d * wide / 2, q + d * wide / 2; o = n * out
            for s, t in ((u, u + o), (u + o, v + o), (v + o, v)): new.append((kit.NAMES[style], np.array([(*s, z0), (*t, z0), (*t, z1), (*s, z1)])))
    b.faces += new; return b


# ---------------------------------------------------------------- downtown Brooklyn

def hoyt11():
    """Studio Gang's tower: bay windows of white concrete that swell and fall back in a pattern of long diamonds. The pattern is ours, the outline is not."""
    white, glass = 'e4e3df', '56646e'; wall = grid(white, glass, bay=2.3, floor=3.3, x=(.17, .83), y=(.12, .86), deep=.5, vary=.8, gloss=.85); b = tower('11 Hoyt', wall, change=lambda l: [x if x[3] < 100 else block(shapely.simplify(x[0], 1.2), 0, x[3]) for x in l]); out = []
    for s, p in b.faces:
        if len(p) != 4 or np.ptp(p[:, 2]) < 100: out.append((s, p)); continue
        low = p[p[:, 2] < p[:, 2].min() + .1]; a, c = low[0][:2], low[1][:2]; L = np.hypot(*(c - a)); d = (c - a) / L; n = np.array([d[1], -d[0]]); out.append((s, p)); cols = max(1, int(round(L / 4.6))); rows = 14; w = L / cols; h = (p[:, 2].max() - 14) / rows
        for i in range(cols):
            for j in range(rows + 1):
                z0, z1 = 14 + (j - .5 * (i % 2)) * h, 14 + (j + 1 - .5 * (i % 2)) * h; z0, z1 = max(z0, 14), min(z1, p[:, 2].max() - 1); lift = 1.3 if (i + j) % 2 else .5
                if z1 - z0 < 2: continue
                u, v = a + d * w * i, a + d * w * (i + 1); out.append((s, np.array([(*(u + n * .1), z0), (*(v + n * lift), z0), (*(v + n * lift), z1), (*(u + n * .1), z1)])))
    b.faces = out; return b


def willoughby1():
    """The offices look out through dark bands; lifts and stairs stand behind them in a taller slab of white concrete, scored with a lattice."""
    dark = W('4a4f54', '5b7384', '3e4348', bay=1.5, floor=4.3, x=(.04, .96), y=(.3, .97), kind='bands', gloss=.95, vary=.35); white = W('e6e4de', 'b9bfc1', 'd3d2cc', kind='net', bay=8.6, every=4, thick=.07, gloss=.4, x=(0, 1), y=(.25, .6))
    def change(l): b = l[0]; stem = half(b[0], 177.6, .5); return [block(stem, 0, 168, 'x'), block(shapely.difference(b[0], stem), 0, 156)]
    return tower('One Willoughby Square', dark, change=change, side=lambda d, z, c: white if c[0] < .5 or z > 157 else None)


def dean461():
    """Three volumes of factory-built rooms: a red one, a grey one and a taller one of glass. How they divide the outline is read from pictures."""
    red, grey, blue = W('b33a33', '3c4a55', 'c9cccd', bay=3.3, floor=3.05, x=(.18, .82), y=(.08, .9), gloss=.85, vary=.8, every=2, thick=.3), grid('b9bdbe', '4c5b66', bay=3., floor=3.05, x=(.14, .86), y=(.14, .88), shine=.15), panes('8f9ca5', '587084', floor=3.05, bay=1.5)
    def change(l): g = l[0][0]; west = half(g, 164, .36); east = half(g, -16, .28); return [block(west, 0, 66), block(east, 0, 54), block(shapely.difference(shapely.difference(g, west), east), 0, 109)]
    return tower('461 Dean Street', blue, change=change, side=lambda d, z, c: red if c[0] < -11 else grey if c[0] > 19 else None)


def downtown():
    white = 'dfe1e1'; point = W(white, '43566a', bay=2.55, floor=6.6, x=(.2, .8), y=(.07, .93), gloss=.9, vary=.5, deep=.35, shine=.1)
    out = [tower('Brooklyn Point', (32, panes('b9bfc2', '5e6f7b', floor=5, bay=2.4)), point), hoyt11(), willoughby1(), dean461()]
    out.append(tower('AVA DoBro', panes('b9b7a6', '6f8fa4', '8ba3b0', floor=3.1, bay=3., vary=1., y=(.1, .95)), title='AVA DoBro (100 Willoughby Street)'))
    out.append(city('388 Bridge Street', 3397720, panes('cfdade', '86a7ba', 'b5c8d1', floor=3.2, bay=1.6, y=(.2, .97))))
    out.append(tower('The Hub', (58, brick('9c5f4b', '3a444c', bay=2.6, floor=3.1, x=(.22, .78), y=(.2, .86), gloss=.8)), (168, W('b4bbc0', '4e5f6c', '8c979e', bay=2., floor=3.1, x=(.2, .92), y=(.2, .95), shine=.25, gloss=.9)), panes('eef0ef', 'c6d2d8', floor=4, bay=2.4, night=.25)))
    fins = W('c8b79d', '3c434a', bay=2., floor=30, x=(.3, .7), y=(.0, .94), gloss=.5, deep=.6); out.append(tower('The Brook', (165, grid('b9a88f', '3f4a53', bay=2.9, floor=3.2, x=(.18, .82), y=(.16, .84))), fins))
    out.append(tower('The Ashland', (161, piers('cdc1aa', '343f49', '4a525a', bay=3., floor=3.05, x=(.3, .95), y=(.14, .95))), W('d3c8b2', '3b464f', bay=3., floor=20, x=(.3, .95), y=(0, .95), deep=.5)))
    out.append(tower('Brooklyn Crossing', (50, panes('b5c3ca', '7d97a7', floor=3.1)), (54, bare('3a4147')), panes('b5c3ca', '7d97a7', floor=3.1), side=lambda d, z, c: panes('5e6b74', '43545f', floor=3.1) if (d < 100 or d > 330) and not 50 < z < 54 else None))
    out.append(tower('The Paxton', (145, W('d9d9d4', '4d6a86', '5b7689', bay=4.1, floor=9.6, x=(.07, .93), y=(.05, .95), gloss=1, vary=.3, shine=.1)), W('b8975e', '6b5a3c', bay=1.4, floor=8, x=(.3, .7), y=(.05, .9), shine=.3, night=.4)))
    out.append(tower('The Alloy Block (505 State Street)', (136, W('9fafb9', '52697a', '7a8b96', bay=1.5, floor=3.2, x=(.2, .95), y=(.1, .97), shine=.4, gloss=1)), W('a5b2ba', '6d7f8b', bay=1.5, floor=14, x=(.25, .9), y=(0, .95), shine=.35, gloss=.9), change=slide(-30, (1., 104), (.88, 115), (.76, 126), (.64, 138), (.52, 149.4))))
    out.append(city('Kings County Courts (330 Jay Street)', 3347736, (52, grid('d6cfbf', '4a565a', bay=3., floor=4.2, x=(.18, .82), y=(.25, .8))), (128, piers('d2cab6', '67877f', '86a096', bay=3.2, floor=4.1, x=(.3, .98), y=(.3, .98), gloss=.9)), panes('9fb3ab', '7d9c95', floor=5, bay=1.6)))
    tall, low = W('dfdcd4', '414d57', bay=3., floor=6.4, x=(.2, .8), y=(.1, .9), gloss=.9, vary=.7, deep=.3), W('b8c1c6', '4b5964', 'aab4ba', bay=3., floor=3.2, x=(.18, .82), y=(.2, .82), shine=.25, gloss=.85); out.append(tower('City Point', (35, panes('a9b0b2', '66757e', floor=6, bay=3)), tall, side=lambda d, z, c: low if z > 35 and c[1] < -11 else None))
    out.append(city('66 Rockwell Place', 3412935, (22, W('9fa8ac', '51606b', bay=3, floor=4.5, x=(.1, .9), y=(.1, .9))), (125, panes('86a0b2', '53809f', floor=3.05, bay=1.6, gloss=1)), W('dcdedd', '8b979e', bay=2.2, floor=3.5, x=(.1, .5), y=(.1, .9), shine=.2)))
    out.append(city('Toren', 3394020, (20, panes('8d989e', '4f6372', floor=4.5, bay=2)), W('c6cfd5', '3f5a72', '46617a', bay=2.1, floor=3.2, x=(.3, .98), y=(.12, .98), shine=.5, gloss=1, vary=.9)))
    old = lambda wall, trim, **k: brick(wall, '2f3437', bay=2.7, floor=3.7, x=(.3, .7), y=(.24, .8), **k)
    out.append(city('16 Court Street (Montague-Court Building)', 3002108, (15, W('cfc4ac', '30363a', bay=3, floor=5, x=(.2, .8), y=(.15, .85), deep=.4)), (118, old('b8a78a', None)), W('cbbd9f', '30363a', bay=2.7, floor=6, x=(.28, .72), y=(.12, .86), deep=.5)))
    out.append(city('Brooklyn Renaissance Plaza', 3000259, W('d3d6d2', '66857f', '9db0aa', bay=1.6, floor=3.9, x=(.1, .9), y=(.36, .94), gloss=.85, vary=.4)))
    out.append(city('4 MetroTech Center', 3319505, grid('c9a883', '3b4145', bay=3.1, floor=4., x=(.25, .75), y=(.25, .75)))); out.append(city('1 MetroTech Center (351 Jay Street)', 3319418, grid('dcd8ce', '3f474c', bay=3., floor=4., x=(.22, .78), y=(.24, .76))))
    out.append(city('15 MetroTech Center (115 Myrtle Avenue)', 3348771, W('bd7f66', '4a5c68', bay=3., floor=4., x=(.06, .94), y=(.3, .86), gloss=.85, deep=.25)))
    copper = bare('8ec2ad', night=.05); out.append(city('One Pierrepont Plaza', 3001937, (28, W('cdbfae', '33393c', bay=3.2, floor=5, x=(.2, .8), y=(.2, .8), deep=.3)), (91, brick('a77a60', '33393d', bay=3., floor=3.9, x=(.24, .76), y=(.28, .72))), W('c9b8a4', '3a4043', bay=3., floor=4, x=(.25, .75), y=(.3, .7)), slope=copper))
    out.append(tower('The Willoughby', (124, panes('a9bccb', '4f7ba3', '6b90ae', floor=3.2, bay=1.6)), W('b9bebf', '8b9499', bay=1.2, floor=8.6, x=(.3, .7), y=(0, 1), shine=.2)))
    out.append(tower('One Clinton', (14.5, grid('ddd9cf', '47535a', bay=4, floor=7, x=(.15, .85), y=(.1, .85))), grid('e2dfd7', '46565f', bay=2.7, floor=3.35, x=(.2, .8), y=(.2, .9), deep=.6), side=lambda d, z, c: panes('8fbab4', '4f8a88', floor=3.35, bay=1.5) if z > 14 and 60 < d < 130 else None))
    def wedge(l): l = sorted(l, key=lambda b: -b[3]); a, c = l[0], l[1]; return [block(a[0], 0, 113), block(back(a[0], 4), 113, 118), block(c[0], 0, 84), *l[2:]]
    silver = W('c3c9cd', '3d474e', bay=1.9, floor=3.1, x=(.14, .7), y=(.3, .84), shine=.3, gloss=.8, vary=1.); out.append(tower('300 Ashland', (11, panes('8f9a9f', '55656f', floor=5)), silver, change=wedge, slope=bare('a9b0b4', .2)))
    out.append(tower('The Amberly', (83, W('a98476', '4a565e', '8d6f64', bay=1.7, floor=6.2, x=(.3, .75), y=(.06, .94), gloss=.85, vary=.6)), (95, panes('8f9ca3', '5d727f', floor=3.1)), W('9d8278', '7b6a63', bay=1.7, floor=7, x=(.3, .7), y=(0, 1))))
    out.append(city('BellTel Lofts (101 Willoughby Street)', 3392184, brick('b27d55', '2f3336', bay=2.8, floor=3.9, x=(.3, .7), y=(.26, .76))))
    out.append(city('75 Livingston Street', 3002543, (14, W('d3cbba', '34393c', bay=3, floor=4.6, x=(.2, .8), y=(.15, .85), deep=.4)), (66, piers('c09a6a', '33383b', 'a88760', bay=2.6, floor=3.5, x=(.3, .74), y=(.26, .84))), W('d9cdb4', '33383b', 'bba37b', bay=2.6, floor=3.5, x=(.3, .72), y=(.22, .8), deep=.4), slope=bare('6f9484')))
    out.append(city('Court-Remsen Building (26 Court Street)', 3002094, (13, grid('ddd6c6', '363c3f', bay=3, floor=4.2)), piers('a79c86', '31363a', '8f8674', bay=2.5, floor=3.6, x=(.32, .74), y=(.26, .84)))); out.append(city('32 Court Street', 3002248, brick('aba48f', '31363a', bay=2.7, floor=3.6, x=(.28, .72), y=(.26, .78))))
    out.append(tower('The Eagle', panes('93a3ad', '5f7688', '7c8e99', floor=3.15, bay=1.5, gloss=1), title='The Eagle (86 Fleet Place)')); out.append(tower('BKLYN Air', W('d9dbd9', '52687a', bay=2.9, floor=3.1, x=(.1, .7), y=(.18, .9), gloss=.95, shine=.15), side=lambda d, z, c: panes('9fb0ba', '587a94') if z < 200 and int(d / 45) % 2 else None))
    def sail(l): return [(largest(shapely.simplify(b[0], .9)), *b[1:]) for b in l]
    out.append(tower('Olympia Dumbo', panes('c3cdd1', '738f9f', 'a5b5bd', floor=4., bay=1.7, y=(.1, .93)), change=sail)); out.append(tower('Quay Tower', W('6d665f', '4a5a64', '5c5751', bay=3.4, floor=3.3, x=(.08, .92), y=(.14, .9), gloss=.95, vary=.5)))
    out.append(tower('550 Vanderbilt Avenue', (12, grid('8d8a85', '3e474d', bay=3.4, floor=4)), grid('c3bdb1', '414b52', bay=3.6, floor=3.2, x=(.12, .88), y=(.14, .86), deep=.4))); out.append(tower('The Everly', (163, panes('d5ddd6', '8aa59d', 'b0c2ba', floor=3.15, bay=1.6)), panes('d5ddd6', '9db2ab', floor=5, bay=3)))
    out.append(city('Oro', 3392968, W('b98c53', '4c5d69', bay=3., floor=3.1, x=(.18, .82), y=(.2, .86), gloss=.85), side=lambda d, z, c: panes('8d9fab', '5a7a93') if z > 118 else None)); out.append(city('Avalon Fort Greene', 3393888, W('b0714f', '4c5a63', 'b9b7ae', bay=3.4, floor=3.05, x=(.24, .96), y=(.2, .88), gloss=.8)))
    out.append(city('DKLB BKLN (80 DeKalb Avenue)', 3391840, W('cdd3d5', '68838f', 'b4bfc4', bay=2.4, floor=3.05, x=(.16, .92), y=(.24, .9), shine=.2, gloss=.9))); out.append(city('Forte', 3393804, bands('dfe0dd', '4f606c', floor=3.2, y=(.3, .92))))
    out.append(city('180 Montague Street', 3002105, W('b0705c', '3f4a52', 'd5d2ca', bay=3.2, floor=3., x=(.25, .97), y=(.24, .84)))); out.append(city('St. George Hotel Tower', 3001726, brick('d2c4a4', '34393c', bay=2.7, floor=3.2, x=(.32, .68), y=(.26, .78)))); return out


# ---------------------------------------------------------------- the Brooklyn shore north of the bridges

def vale():
    """The William Vale: a hotel in white balconies, up on huge white V legs above its terrace. The legs' spacing is by eye."""
    g = shapely.Polygon([(-25.6, 7.1), (-12.2, 23.5), (25.6, -6.9), (12.2, -23.4)]); b = tower('The William Vale', panes('9b9f9f', '56646c', floor=4, bay=2.4), change=lambda l: [b for b in l if b[3] < 20]); c = np.array(g.exterior.coords)[:-1]; white, dark = bare('e9eae7'), panes('767f84', '3f4b53', floor=4, bay=2.4)
    b.prism(c, 25, 73, bands('eef0ee', '39444c', floor=3.35, bay=3.2, y=(.32, .98)), white, white); inner = np.array(back(g, 4).exterior.coords)[:-1]; b.prism(inner, 73, 77.5, dark); b.prism(np.array(back(g, 3.4).exterior.coords)[:-1], 8, 25, dark, False)
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]; L = np.hypot(*(q - p)); n = 2 if L > 30 else 1; m = (c.mean(0) - (p + q) / 2); m = m / np.hypot(*m) * .9
        for k in range(n):
            foot = p + (q - p) * (k + .5) / n + m
            for t in (k / n, (k + 1) / n): head = p + (q - p) * np.clip(t, .02, .98) + m; b.beam((*foot, 7), (*head, 25.4), 1.6, white)
    return b


def eagle_west():
    """OMA's pair in Greenpoint: the taller tower leans out over the park in steps as it rises, the lower one gives way to it. Outlines are measured; where the steps start is read from pictures."""
    g = lambda d: grid('c9cac6', '3d4a55', bay=3.1, floor=3.1, x=(.2, .8), y=(.2, .8), deep=.55, gloss=.9)
    def change(l):
        l = sorted(l, key=lambda b: -b[3]); a, c = l[0][0], l[1][0]
        return l[2:] + [block(half(a, 188, .74), 0, 50), block(half(a, 188, .82), 50, 78), block(half(a, 188, .91), 78, 104), block(a, 104, 137.2), block(c, 0, 52), block(half(c, 8, .86), 52, 76), block(half(c, 8, .72), 76, 98), block(back(half(c, 8, .72), 1.2), 98, 107)]
    low = panes('a9b1b4', '5a6a74', floor=4, bay=2.); return tower('Eagle + West', (98, g(0)), W('dcdeda', '596772', bay=3.1, floor=3.1, x=(.2, .8), y=(.2, .8), deep=.4), change=change, side=lambda d, z, c: low if z < 14 else g(0) if c[0] < -5 else None)


def kent():
    """325 Kent Avenue: a square ring with a gate, stepping down to its neighbours; copper below, zinc above. Its 29 small parts are joined to twelve."""
    copper, zinc = W('a9705a', '39444b', bay=2.4, floor=3.2, x=(.24, .76), y=(.2, .86), gloss=.8, deep=.35, shine=.1), W('a3abae', '46535c', bay=2.4, floor=3.2, x=(.24, .76), y=(.2, .86), gloss=.85, deep=.35, shine=.25)
    return tower('325 Kent Avenue', (26, copper), zinc, change=lambda l: [(shapely.simplify(shapely.buffer(shapely.buffer(b[0], .8, join_style='mitre'), -.8, join_style='mitre'), .7), *b[1:]) for b in l if b[3] - b[1] > .5])


def shore():
    pearl = W('e8e6e0', '465560', bay=3.6, floor=3.3, x=(.16, .84), y=(.16, .84), deep=.5, gloss=.95, shine=.2, vary=.4); out = [tower('One Domino Square', pearl)]
    out.append(tower('One South First', (10.8, panes('9aa1a4', '55656f', floor=5)), W('eeede8', '3f4c56', bay=3.4, floor=3.4, x=(.17, .83), y=(.17, .83), deep=.75, gloss=.9), title='One South First (Ten Grand)')); out += [kent(), vale(), eagle_west()]
    silver = W('c5d0d5', '7890a0', '9fb0ba', bay=1.6, floor=3.1, x=(.05, .95), y=(.24, .96), gloss=1, shine=.35, vary=.4)
    out.append(tower('The Greenpoint', (14, panes('8b8f90', '4a565e', floor=4.5)), silver, change=made(lambda g: [block(shapely.simplify(g, .5), 0, 93), block(back(g, 2.6), 93, 117), block(back(g, 5.2), 117, 127)])))
    navy = W('7f8f9b', '4d6b80', '5e7688', bay=2.9, floor=3.1, x=(.06, .94), y=(.18, .96), gloss=1, shine=.4, vary=.5); out.append(tower('Two Blue Slip', (14.4, panes('8b8f90', '4a565e', floor=4.5)), navy, change=lambda l: [(b[0], b[1], *([129.6] * 2 if b[0].area > 600 else [113] * 2), *b[4:]) if b[3] > 100 else b for b in l]))   # volunteers gave all parts one height; in pictures the round one rises five floors above the rest
    out.append(tower('One Bell Slip', (20, grid('9aa5a8', '4a5e68', bay=3.1, floor=3.1)), W('5f7277', '3f5c68', '50666e', bay=1.6, floor=3.1, x=(.05, .95), y=(.2, .96), gloss=1, shine=.35), side=lambda d, z, c: grid('9aa5a8', '4a5e68', bay=3.1, floor=3.1) if c[0] < -8 and z > 20 else None))
    out.append(tower('One Blue Slip', W('55646c', '40596a', '4d606b', bay=1.6, floor=3.1, x=(.05, .95), y=(.2, .96), gloss=1, shine=.35), side=lambda d, z, c: W('b49a90', '3d4951', bay=2.8, floor=3.1, x=(.24, .8), y=(.2, .86), gloss=.8) if 45 < d < 80 or 225 < d < 260 else None, change=lambda l: [(shapely.simplify(b[0], 1.3), *b[1:]) for b in l]))
    out.append(city('One Northside Piers', 3391008, (89, bands('d5dadb', '5f7f99', floor=3.1, bay=1.6, y=(.26, .96), shine=.2)), bare('e6e8e7'))); out.append(city('Two Northside Piers', 3397447, (90, W('5b666e', '42576a', '4d5c68', bay=1.6, floor=3.1, x=(.05, .95), y=(.22, .96), gloss=1, shine=.3)), bare('c5c9ca')))
    out.append(city('1N4th', 3398150, (20, grid('77706b', '3b464e', bay=3.2, floor=3.6)), W('e1e4e4', '5c7f9b', '7f99ab', bay=3.2, floor=3.1, x=(.2, .98), y=(.12, .96), gloss=1, shine=.15))); out.append(city('The Edge', 3397446, (27, W('c9cbc8', '587b96', bay=3.2, floor=3.1, x=(.12, .88), y=(.2, .9))), W('e4e6e4', '557a98', '6f8da3', bay=3., floor=3.1, x=(.3, .98), y=(.16, .94), gloss=1), side=lambda d, z, c: panes('9fb4c4', '4d7496') if z > 27 and int(d / 90 + .2) % 2 else None))
    return out


# ---------------------------------------------------------------- Long Island City

def queens():
    sky = W('b4c2cb', '7892a5', '9cb0bd', bay=1.5, floor=3.15, x=(.04, .96), y=(.17, .97), gloss=1, shine=.45, vary=.45); out = []
    out.append(tower('Skyline Tower', (26, panes('8fa5b5', '5c7e98', floor=4.4, bay=1.6)), sky, change=made(lambda g: [block(g, 0, 218), block(half(g, -104, .66), 218, 226), block(back(half(g, -104, .66), 1.5), 226, 232)])))
    coal, coal2 = W('3b3d40', '4b5a66', '34373a', bay=3.2, floor=3.25, x=(.14, .86), y=(.14, .9), gloss=.95, deep=.4, shine=.1), W('2b2d30', '39444c', bay=3.2, floor=6, x=(.2, .8), y=(.05, .9), gloss=.8); out.append(tower('The Orchard', (31, W('d0d1ce', '43505a', bay=4, floor=4.2, x=(.12, .88), y=(.16, .86), deep=.4)), (236, coal), coal2, change=made(lambda g: [block(g, 0, 31), block(back(g, 4.5), 31, 143), block(back(g, 6.), 143, 236), block(back(g, 9.), 236, 250)])))
    out.append(tower('Lumen', (214, W('9db3c6', '7f9fbd', '8ba7c0', bay=1.5, floor=3.1, x=(.03, .97), y=(.12, .97), gloss=1, shine=.5, vary=.3)), W('c0b5a2', '8b8579', bay=2.4, floor=5, x=(.3, .7), y=(.1, .9)), side=lambda d, z, c: W('555d64', '6d8294', bay=3.4, floor=3.1, x=(.3, .7), y=(.15, .9), shine=.2) if z < 214 and min(abs(d - 58), abs(d - 238)) < 25 else None, change=made(lambda g: [block(g, 0, 214), block(back(half(g, 238, .8), 4), 214, 225)])))
    out.append(tower('Sven', (7.2, panes('8d979a', '57676f', floor=5)), (218, W('98b3ba', '5d8797', '7b9da8', bay=1.5, floor=3.15, x=(.04, .96), y=(.18, .97), gloss=1, shine=.4, vary=.4)), W('b9c8cb', '8aa0a6', bay=1.5, floor=12, x=(.25, .75), y=(0, 1), shine=.3)))
    out.append(tower('Eagle Lofts', W('d3d3ce', '7090a4', '9aabb3', bay=1.5, floor=3.1, x=(.18, .98), y=(.2, .96), gloss=1, shine=.2)))
    pale = W('d4dcde', '6286a3', '9db2c0', bay=2.9, floor=3.1, x=(.1, .92), y=(.22, .95), gloss=1, shine=.25); out.append(tower('Tower 28', (183, pale), W('4a5157', '3b4852', bay=2.9, floor=6, x=(.1, .9), y=(.1, .9), shine=.2), change=made(lambda g: [block(g, 0, 131), block(half(g, -34, .6), 131, 183), block(back(half(g, -34, .6), 1.5), 183, 197)])))
    water = W('b9c5cb', '6a8598', '93a6b2', bay=2.9, floor=3.1, x=(.14, .92), y=(.2, .94), gloss=1, shine=.25); crown = W('4b555c', '566a78', bay=2.9, floor=5, x=(.1, .9), y=(.05, .9), shine=.2)
    out.append(tower('52-03 Center Boulevard', (171, water), crown, change=made(lambda g: [block(g, 0, 44), block(half(half(g, -14, .87), 166, .87), 44, 104), block(half(half(g, -14, .74), 166, .7), 104, 171), block(back(half(half(g, -14, .74), 166, .7), 2), 171, 178.9)]))); out.append(tower('52-41 Center Boulevard', (136, water), crown))
    chess = W('b7c8d4', '3c5c7d', '93adc1', bay=1.5, floor=3.1, x=(.04, .7), y=(.1, .94), gloss=1, shine=.5, vary=1.6)
    for n in '312': out.append(tower(f'{n} Jackson Park', chess))
    out.append(tower('5Pointz', (20, W('8b8781', '4a565e', bay=4, floor=4.5, x=(.1, .9), y=(.12, .9))), W('d9cfb9', '50636f', 'bfb7a5', bay=3.2, floor=3.1, x=(.3, .84), y=(.18, .92), gloss=.9, deep=.4), change=lambda l: [q for b in l for q in ((block(b[0], 0, b[3] - 9), block(back(b[0], 2.2), b[3] - 9, b[3])) if b[3] > 50 else (b,))]))
    tan, slate = brick('c7b18f', '3a4349', bay=2.9, floor=3.05, x=(.28, .74), y=(.24, .82)), W('4f565c', '4a5b68', '444b51', bay=1.5, floor=3.05, x=(.06, .94), y=(.24, .96), gloss=1, shine=.25); out.append(tower('ALTA LIC', (7, W('8b8781', '4a565e', bay=4, floor=4.5, x=(.1, .9), y=(.12, .9))), (92, tan), slate, change=made(lambda g: [block(g, 0, 132), block(largest(shapely.intersection(back(g, 3), circle_of(g, 11))), 132, 146)]), side=lambda d, z, c: tan if z > 133 else None))
    out.append(tower('Hayden', (45, panes('bcc8cc', '6e8c9d', floor=3.1)), bands('d6dbdc', '6d8696', floor=3.1, bay=1.6, y=(.34, .97), shine=.35)))
    out.append(tower('QPS', W('aeb6ba', '6f8390', '7f8a91', bay=1.6, floor=3.1, x=(.04, .96), y=(.12, .97), gloss=1, shine=.3, vary=1.4), change=made(lambda g: [block(g, 0, 130), block(back(half(g, 145, .52), 1.2), 130, 147)]), title='QPS Tower'))
    out.append(tower('Linc LIC', (8, W('8b8781', '4a565e', bay=4, floor=4.5, x=(.1, .9), y=(.12, .9))), W('c8b89a', '4a5962', bay=3., floor=3.05, x=(.24, .76), y=(.2, .84)), side=lambda d, z, c: W('dbe1e1', '6d90a4', '9fb6c0', bay=1.5, floor=3.05, x=(.05, .95), y=(.2, .95), gloss=1, shine=.2) if c[0] < 14 and z > 8 else None))
    out.append(tower('Gotham Center', (114.2, W('a87a68', '55666f', bay=6., floor=4.2, x=(.06, .94), y=(.16, .86), gloss=.95, deep=.7, vary=.4)), W('a7adb3', '8b9399', bay=3, floor=4.2, x=(.4, .6), y=(.3, .7)))); out.append(tower('Two Gotham Center', (88, W('b3cbdb', '7fa9c6', 'dbe4e8', bay=1.5, floor=4.1, x=(.03, .97), y=(.3, .97), gloss=1, shine=.45, vary=.6)), bare('dfe4e5', .2), change=lambda l: [(shapely.simplify(b[0], .5), *b[1:]) for b in l]))
    low = panes('a3abad', '5a6a73', floor=4., bay=2.); rust = W('8d6257', '46555f', '6f5f59', bay=2.6, floor=3.1, x=(.3, .82), y=(.12, .92), gloss=.9, deep=.3); glass = panes('8da5b0', '64879b', floor=3.1); out.append(tower('Gotham Point North', (154, rust), glass, slope=panes('8da5b0', '64879b', floor=3.1))); out.append(tower('Gotham Point South', W('5f5653', '4b5d69', '5a5350', bay=2.6, floor=3.1, x=(.26, .86), y=(.12, .94), gloss=.95, deep=.25)))
    umber = W('6a5550', '46545e', '5d4d49', bay=3., floor=3.2, x=(.2, .88), y=(.12, .92), gloss=.95, deep=.3)
    def malt(l): l = sorted(l, key=lambda b: -b[3]); a, c = l[0][0], l[1][0]; return l[2:] + [block(a, 0, 114), block(back(a, 2.6), 114, 129.2), block(c, 0, 82), block(half(back(c, 2), 166, .66), 82, 94)]
    out.append(tower('2-21 Malt Drive', umber, change=malt)); terra = W('a9573f', '3c4247', 'a9573f', bay=6, floor=3.1, x=(.42, .58), y=(.2, .8), gloss=.6); out.append(tower('The Forge', (11, brick('9b6a58', bay=3, floor=4)), bands('5d625f', '4c5e68', floor=3.1, bay=1.5, y=(.24, .96)), side=lambda d, z, c: terra if z > 11 and (min(abs(d - 65), abs(d - 245)) > 45) else None))
    checks = W('e8eaea', '55748d', 'a9bac6', bay=1.6, floor=3.05, x=(.04, .54), y=(.1, .94), gloss=1, vary=1.1); out.append(tower("Hunter's Point South Commons", (22, W('8d9396', '4a5861', bay=3, floor=4)), checks, change=made(lambda g: [block(g, 0, 104), block(half(half(g, -14, .86), 166, .8), 104, 113), block(half(half(g, -14, .6), 166, .3), 113, 123)])))
    night = W('3d454c', '41505d', '363d44', bay=1.5, floor=3.05, x=(.05, .95), y=(.2, .96), gloss=1, shine=.2); out.append(tower("Hunter's Point South Crossing", night, change=made(lambda g: [block(g, 0, 98), block(back(half(g, 76, .5), 2), 98, 104)])))
    # towers of 1997 to 2013 between the park and the old piers of Queens West, in the city's own shape
    red = W('a4614c', '3b444a', 'b39a86', bay=3.4, floor=3., x=(.2, .8), y=(.34, .82), gloss=.7); c = city('Citylights', 4000019, (17, brick('9d6552')), red); orange = bare('d98a5a'); c.prism([(-49.8, 19), (-53.3, 9), (-53.3, 5), (-40.4, 2.5), (-36.8, 15.1)], 123, 125.6, orange, orange); c.prism(circle(-35, 7.6, 2.7, 12), 119, 124.5, bare('cdb699'), bare('cdb699'))   # the orange lid and the round tank are on the city's photos
    out.append(c)
    wave = bands('eceeed', '5f7f94', floor=3.05, bay=1.5, y=(.3, .95)); out.append(straight('4545 Center Boulevard', 4541713, .45, (21.5, panes('8c9aa1', '587183', floor=3.6)), wave)); cool = bands('d9dfe0', '5d7f8f', floor=3.05, bay=1.5, y=(.28, .96), shine=.2)
    out.append(city('4540 Center Boulevard', 4541712, cool)); out.append(city('4610 Center Boulevard', 4541714, cool)); out.append(city('4720 Center Boulevard', 4538318, W('a9b8b5', '5d7d80', '8ba09f', bay=1.6, floor=3.05, x=(.06, .94), y=(.24, .95), gloss=1, shine=.2)))
    gold, green = W('c8a878', '43575a', bay=2.8, floor=3., x=(.32, .72), y=(.2, .9), gloss=.8), W('5f7a77', '43626a', '577271', bay=1.5, floor=3., x=(.05, .95), y=(.2, .96), gloss=1, shine=.25); out.append(city('Avalon Riverview North', 4439033, (26, brick('c4a67c')), (112, gold), green)); out.append(city('Avalon Riverview', 4533416, brick('b98a6a', '43525a', bay=2.9, floor=3., x=(.24, .78), y=(.24, .86))))
    out.append(city('Two Court Square', 4539429, W('9dbab6', '5f9396', '7fa9a7', bay=1.6, floor=4.1, x=(.04, .96), y=(.3, .97), gloss=1, shine=.3))); return out


def drum(b, r, high, style, n=20):
    """A round tank house on the middle of the highest roof."""
    p = max((p for _, p in b.faces if np.ptp(p[:, 2]) < .1), key=lambda p: (round(p[0, 2] / 4), shapely.Polygon(p[:, :2]).area)); z = p[0, 2]; m = p[:, :2].mean(0); b.prism(circle(*m, r, n), z, z + high, style, style)


def circle_of(g, r): c = g.representative_point(); return shapely.buffer(c, r, quad_segs=1)


# ---------------------------------------------------------------- Jersey City and Hoboken, along the Hudson

def exchange_place():
    """Dark glass stepping up toward the river, a round corner in white bands and a tall blade on top. The steps are read from pictures."""
    dark = W('46586a', '35506a', '3d5367', bay=1.6, floor=4.1, x=(.04, .96), y=(.2, .97), gloss=1, shine=.35, vary=.4); white = bands('e6e8e6', '5b7f95', floor=4.1, bay=1.6, y=(.42, .96)); foot = W('dddcd5', '3c464d', bay=5, floor=13, x=(.25, .75), y=(0, .9), deep=.8)
    def change(l):
        g = max(l, key=lambda b: b[3])[0]; e = half(g, -9, .2); m = np.array(e.centroid.coords[0]); drum = shapely.Polygon(circle(m[0] + 1, m[1] + 1.5, 14.5, 20)); w = half(g, 171, .86)
        return [block(g, 0, 14, 'x'), block(w, 14, 101), block(half(w, -9, .84), 101, 110), block(half(w, -9, .68), 110, 119), block(half(w, -9, .5), 119, 128), block(half(w, -9, .32), 128, 134), block(shapely.intersection(shapely.union(e, drum), shapely.buffer(g, .5)), 14, 96), block(drum, 96, 139)]
    b = tower('Exchange Place Center', (14, foot), dark, change=change, side=lambda d, z, c: white if z > 14 and c[0] > 27 else None); b.loft([(139, np.array([(27, -5), (37, -5), (37, 7), (27, 7)])), (157, np.array([(35.6, .2), (36.2, .2), (36.2, 1.8), (35.6, 1.8)]))], bare('dfe3e4', .3)); return b


def urby():
    """Three blocks of flats slid a few metres past each other, like stacked bricks. How far they slide is by eye."""
    dark, light = W('59656d', '4b6272', '55636c', bay=1.5, floor=3.05, x=(.04, .96), y=(.2, .97), gloss=1, shine=.3), bands('b9c1c5', '5c7382', floor=3.05, bay=3.2, y=(.3, .97), shine=.15); top = W('a9afb1', '868e92', bay=1.4, floor=9, x=(.3, .7), y=(0, 1))
    def f(g): return [block(shift(g, 81, -3), 0, 84), block(shift(g, 171, -4), 84, 146), block(shift(shift(g, 81, 3), 171, 1), 146, 208), block(back(shift(g, 81, 2), 4), 208, 217)]
    return tower('Jersey City Urby', (25, W('6d6a67', '4b5a64', bay=3, floor=4)), (208, dark), top, change=made(f), side=lambda d, z, c: light if 25 < z < 208 and (d < 40 or 150 < d < 220) else None)


def hudson():
    ice = W('b8c6cf', '7893a7', '9fb2bf', bay=1.5, floor=4.2, x=(.05, .95), y=(.24, .97), gloss=1, shine=.45, vary=.35); out = [tower('Goldman Sachs Tower (30 Hudson Street)', (15, panes('c5cccf', '6a7e8b', floor=5, bay=3)), (211, ice), W('5a6b78', '465c6c', bay=1.5, floor=9, x=(.2, .8), y=(.02, .98), gloss=.9, shine=.35), change=lambda l: [(shapely.simplify(b[0], .35), b[1], min(b[2], 222), min(b[3], 222), *b[4:]) for b in l], key='Goldman Sachs Tower')]; vault(out[0], 222, 238, 14, W('4f5f6b', '3d5261', bay=1.5, floor=16, x=(.16, .84), y=(.0, 1.), gloss=.95, shine=.4))
    lime, blue = 'ddd8cc', W('ddd8cc', '58789a', '8fa0ac', bay=2.6, floor=3.3, x=(.16, .84), y=(.1, .97), gloss=1, vary=.4, shine=.1); t = tower('99 Hudson Street', (27, W('d9d2c2', '4a555d', bay=4.4, floor=5, x=(.2, .8), y=(.14, .86), deep=.4)), blue, change=made(lambda g: [block(g, 0, 244), block(back(g, 1.6), 244, 262), block(back(g, 3.4), 262, 270)])); out.append(ribs(t, bare(lime), 5.2, .8, .9, low=27, top=3.))
    sand, crown = W('cfc4ad', '4a5a5e', 'bdb39f', bay=2.9, floor=4., x=(.2, .8), y=(.26, .84), gloss=.8, deep=.3), bare('d9cfba'); t = tower('101 Hudson Street', sand, change=made(lambda g: [block(g, 0, 146), block(back(g, 2.6), 146, 153), block(back(g, 5.2), 153, 161), block(back(g, 9), 161, 169.5)])); out.append(ribs(t, crown, 6.4, .7, 1.1, low=138, top=2.6))
    teal = W('8db0bd', '4d8299', '6f9cad', bay=1.5, floor=3.05, x=(.04, .96), y=(.2, .97), gloss=1, shine=.4, vary=.6); out.append(tower('77 Hudson', teal, key='77 Hudson Street')); out.append(tower('70 Greene', teal, key='70 Greene Street')); out += [urby(), exchange_place()]
    lattice = W('b4ccc2', '6f938f', 'b4ccc2', bay=3.1, floor=5, x=(.2, .8), y=(.2, .8), shine=.15, deep=.6); out.append(tower('Harborside Plaza 5', (46, W('a4877a', '495a66', bay=3, floor=4.2, x=(.1, .9), y=(.34, .86))), (135.5, W('48657f', '36597d', '3f5f7c', bay=1.5, floor=4.1, x=(.04, .96), y=(.14, .97), gloss=1, shine=.4, vary=.6)), lattice, change=lambda l: [b if b[3] > 100 else block(b[0], 0, 46) for b in l]))
    mint = bands('dbe3d9', '5f8580', floor=4., bay=1.6, y=(.42, .95)); out.append(tower('Newport Tower (525 Washington Boulevard)', (150, mint), bare('cfd0ca'), change=made(lambda g: [block(g, 0, 40), block(half(half(g, -7, .9), 83, .94), 40, 74), block(half(half(g, -7, .8), 83, .88), 74, 104), block(half(half(g, -7, .7), 83, .82), 104, 150), block(half(half(g, -7, .42), 83, .5), 150, 162)]), key='Newport Tower'))
    cream = W('dccfb4', '4d565b', 'cfc3ab', bay=2.8, floor=3.05, x=(.24, .76), y=(.22, .82), gloss=.7); cap = W('e6dcc6', '596167', bay=3., floor=5, x=(.3, .7), y=(.1, .85))
    for n, t in (('88 Morgan Street', '88 Morgan Street (Trump Plaza)'), ('65 Bay Street', '65 Bay Street (Trump Bay Street)')): out.append(tower(t, (161, cream), cap, key=n, change=made(lambda g: [block(shapely.simplify(g, .6), 0, 161), block(shapely.simplify(back(g, 3.4), 1), 161, 167), block(shapely.Polygon(circle(*g.centroid.coords[0], 9.5, 8, 14)), 167, 175)])))
    azure = W('9fb9cb', '5b88ab', '7fa2bb', bay=1.5, floor=4.1, x=(.04, .96), y=(.2, .97), gloss=1, shine=.45); t = tower('480 Washington Boulevard', (18, W('8a959b', '53646f', bay=2, floor=5)), azure); out.append(t)
    walls = [p for _, p in t.faces if len(p) == 4 and np.ptp(p[:, 2]) > 80 and np.hypot(*(p[1] - p[0])[:2]) > 60]   # a white line runs down each long side aslant
    for p in walls: q = lambda s, z: (*(p[0, :2] + (p[1, :2] - p[0, :2]) * s), z); t_ = np.cross(p[1] - p[0], p[2] - p[1]); t_ = t_ / np.linalg.norm(t_) * .3; t.beam(np.array(q(.62, 18)) + t_, np.array(q(.47, 104.6)) + t_, (2., .5), bare('e8ebec', .2), up=t_)
    wall = W('f0f3f3', '4f8896', bay=3.3, floor=3.3, x=(.2, .8), y=(.2, .8), gloss=.95, deep=.5, shine=.12)   # white frames, teal glass (photo of 2021)
    for n, low in (('1', None), ('2', 64), ('3', None)): out.append(tower(f'Journal Squared {n}', wall, change=made(lambda g, low=low: [block(shapely.buffer(g, 5, join_style='mitre'), 0, 38), block(shapely.intersection(shapely.buffer(g, 5, join_style='mitre'), half(shapely.buffer(g, 5, join_style='mitre'), 171, .86)), 38, 66), block(g, 0, 230)] if low else [block(g, 0, dict([('1', 175), ('3', 195)])[n])])))
    out.append(tower('Ellipse', bands('dfe5e6', '4f7ca0', floor=3.1, bay=1.5, y=(.13, .97), shine=.45, gloss=1))); out.append(tower('W Hoboken', (10.8, panes('b5b0a6', '55636c', floor=4)), bands('dddcd6', '586a76', floor=3.2, bay=1.6, y=(.34, .96)))); out.append(tower('Harborside Plaza 10', W('8fa7b8', '4d7596', '6d8fa8', bay=1.5, floor=4.1, x=(.04, .96), y=(.22, .97), gloss=1, shine=.4), side=lambda d, z, c: W('c3ad8e', '4a5862', bay=3, floor=4.1, x=(.2, .8), y=(.3, .8)) if 130 < d < 220 else None))
    monaco = W('cdc2aa', '4b5a66', 'b9ae98', bay=2.8, floor=3.05, x=(.2, .86), y=(.22, .86), gloss=.85); up = lambda h, d: made(lambda g: [block(g, 0, h - 9), block(back(g, d), h - 9, h)])
    out.append(tower('Monaco North Tower', monaco, change=up(161, 4), key='Monaco North')); out.append(tower('Monaco South Tower', monaco, change=up(161, 4), key='Monaco South')); out.append(tower('235 Grand Street', W('cbbb9d', '50636f', bay=3, floor=3.05, x=(.22, .8), y=(.2, .84), gloss=.85), change=up(165, 3)))
    fins = W('d6d7d1', '6a9a9b', 'a9c0bd', bay=2.6, floor=3.1, x=(.2, .88), y=(.2, .92), gloss=.9, deep=.3); out.append(tower('70 Columbus', (12, W('b9b6ac', '56636b', bay=3, floor=4)), fins)); out.append(tower('90 Columbus', fins)); out.append(tower('50 Columbus', (54, W('d8c8a4', '4a545b', bay=3., floor=3., x=(.16, .84), y=(.24, .84), gloss=.8)), (69, W('6b675c', '4a5a5e', bay=1.6, floor=3., x=(.05, .95), y=(.2, .95), gloss=.9)), W('d8c8a4', '4a545b', bay=3., floor=3., x=(.16, .84), y=(.24, .84), gloss=.8), change=up(118, 5)))
    out.append(tower('Crystal Point', W('b3c5bf', '5e8788', '8fb0ac', bay=1.6, floor=3.05, x=(.06, .94), y=(.22, .96), gloss=1, shine=.3))); out.append(tower('Marbella', brick('a0604c', '414b51', bay=2.9, floor=3., x=(.24, .78), y=(.22, .86)), change=made(lambda g: [block(g, 0, 118), (back(half(g, 80, .72), 2), 118, 124, 130, 'gabled', None, True, '', '')]), slope=bare('9c9689')))
    out.append(tower('M2 at Marbella', W('9f5f4c', '4e6d7c', bay=3.2, floor=3., x=(.22, .92), y=(.18, .9), gloss=.95), change=up(137, 4), key='M2')); out.append(tower('Vantage', W('7f929d', '56758a', '6a8293', bay=1.5, floor=3.05, x=(.04, .96), y=(.2, .96), gloss=1, shine=.3), change=up(134, 5)))
    out.append(tower('Park and Shore (75 Park Lane)', W('9aa3a8', '5d6f7b', '848e94', bay=1.6, floor=3.1, x=(.1, .9), y=(.22, .95), gloss=1, shine=.2), key='Park and Shore', change=made(lambda g: [block(shift(g, -9, -3), 0, 62), block(shift(g, 81, 2), 62, 128), block(back(shift(g, 81, 2), 3), 128, 136)])))
    stripe, slot = bands('e4e7e6', '4f7fa8', floor=3.9, bay=1.6, y=(.4, .97)), W('4d6072', '34506e', '46596b', bay=2.2, floor=8, x=(.12, .88), y=(.02, .98), gloss=1, shine=.3)
    def banks(roof):   # white and blue bands, a shaft of dark glass in the middle of both long sides, and on 545 a small pyramid
        def f(g): m = np.array(g.centroid.coords[0]); return [block(g, 0, 72), block(shapely.Polygon(rect(*m, 42.5, 15, -6)), 0, 75), *([(shapely.Polygon(circle(*m, 14, 4, 39)), 75, 75.3, 85, 'pyramidal', None, False, '', '')] if roof else [])]
        return made(f)
    for n, roof in (('545', True), ('575', False)): out.append(tower(f'{n} Washington Boulevard', stripe, slope=bare('8fb0b5', .3), change=banks(roof), side=lambda d, z, c: slot if abs(c @ np.array((np.cos(np.radians(84)), np.sin(np.radians(84)), 0))) < 7.6 and z < 76 else None))
    out.append(tower('James Monroe', brick('b8b2a4', '3d4549', bay=3., floor=2.9, x=(.2, .8), y=(.26, .84)))); sage = W('b0b8ab', '4f6a68', 'a0aba0', bay=2.9, floor=2.95, x=(.22, .82), y=(.22, .86), gloss=.85)
    for n in ('Southampton', 'East Hampton'): out.append(tower(n, sage))
    out.append(tower('Newport shore towers', sage, key='Newport Shore 1')); out.append(tower('Newport shore towers (south)', brick('a86c58', bay=3, floor=2.95), key='Newport Shore 2'))
    for n in ('West', 'East'): out.append(tower(f'Liberty View Towers {n}', W('c2ab8c', '5a7f7e', 'b19c80', bay=2.9, floor=3.05, x=(.16, .84), y=(.24, .88), gloss=.9), key=f'Liberty View {n}', change=made(lambda g: [block(g, 0, 104.5), block(back(g, 5), 104.5, 110.5)])))
    return out


# ---------------------------------------------------------------- lots that stood as high as their towers

def vault(b, low, high, r, look):
    """The top of a tower bends inward like a quarter of a circle, all round."""
    g = largest(shapely.union_all([shapely.Polygon(p[:, :2]).buffer(.05) for _, p in b.faces if np.ptp(p[:, 2]) < .1 and abs(p[0, 2] - low) < .2])); g = shapely.simplify(g, .5); c = np.array(g.centroid.coords[0]); p = np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]; half_ = np.array(g.bounds).reshape(2, 2); half_ = (half_[1] - half_[0]) / 2; rings = []
    for k in range(5): t = np.radians(k * 16); rings.append((low + (high - low) * np.sin(t) / np.sin(np.radians(64)), c + (p - c) * (1 - r * (1 - np.cos(t)) / half_)))
    b.loft(rings, look, None)


def lots():
    """New buildings the city has only an outline of the whole lot for: they stood there as one huge block. Volunteers drew the towers of most; those marked `by eye` were placed on the lot from the aerial photo of 2024, news and pictures."""
    level = bands('9aa2a6', '566673', floor=3.05, bay=1.6, y=(.3, .97), shine=.25); base = W('cfc6b4', '4a565e', bay=3.4, floor=3.3, x=(.2, .8), y=(.2, .84), gloss=.8, deep=.3)
    out = [tower('Level BK', (19.8, base), level), tower('Cadman Towers', (9, brick('a08c7e', bay=3, floor=3)), W('c4b9ab', '464d50', 'b0a598', bay=3.6, floor=2.9, x=(.38, .72), y=(.24, .84), gloss=.6, deep=.6))]
    red = W('a3604c', '3f464a', bay=3.3, floor=2.8, x=(.24, .8), y=(.26, .82), gloss=.6, deep=.4)
    for n in ('East', 'West'): out.append(tower(f'Towers of Bay Ridge {n}', (9, brick('9c8f82', bay=4, floor=4.5)), red, change=lambda l: l + [block(shapely.buffer(max(l, key=lambda b: b[3])[0].centroid, 5, quad_segs=1), 0, max(b[3] for b in l) + 8)]))
    out.append(tower('Front and York (Magnolia Dumbo)', (6, W('6f6a66', '3f474c', bay=5, floor=6, x=(.14, .86), y=(0, .84), deep=.8)), W('a9a197', '3d464c', bay=5.2, floor=3.55, x=(.1, .9), y=(.12, .86), gloss=.85, deep=.5), key='Front and York', change=lambda l: [b for b in l if not 20 < b[3] < 22]))
    umber = W('6a5550', '46545e', '5d4d49', bay=3., floor=3.2, x=(.2, .88), y=(.12, .92), gloss=.95, deep=.3); out.append(tower('2-20 Malt Drive', (23, W('b7aa9a', '46525a', bay=3, floor=3.3, x=(.2, .8), y=(.2, .86), deep=.3)), (90, umber), W('6a5550', '44566a', bay=3., floor=9, x=(.2, .88), y=(.03, .97), gloss=1), change=made(lambda g: [block(g, 0, 90), block(back(g, 2.4), 90, 108.9)])))
    steel = W('8b7a72', '6a86a3', '7d8590', bay=3.1, floor=3.1, x=(.12, .9), y=(.12, .9), gloss=1, shine=.2)
    def pair(l): l = sorted(l, key=lambda b: -b[3]); return l[2:] + [q for b in l[:2] for q in (block(b[0], 0, b[3] - 13), block(back(b[0], 1.6), b[3] - 13, b[3] - 5), block(back(b[0], 6), b[3] - 5, b[3]))]
    out.append(tower('Tower 77', (20, W('8d6658', '55646d', bay=3.1, floor=3.3, x=(.14, .86), y=(.14, .86), deep=.4)), steel, change=pair)); out.append(tower('41 Blue Slip', (19, base), W('9b8478', '424e56', bay=2.8, floor=3.1, x=(.24, .8), y=(.2, .86), gloss=.8)))
    out.append(tower('47-05 Center Boulevard', (16, panes('a3abad', '5a6a73', floor=4., bay=2.)), W('a9b8b5', '5d7d80', '8ba09f', bay=1.6, floor=3.05, x=(.06, .94), y=(.24, .95), gloss=1, shine=.2)))
    out.append(tower('The Dime', (18, bands('e4e4e0', '54646e', floor=4.4, bay=2.2, y=(.34, .97))), W('e4e2dc', '52616b', bay=3.6, floor=6.6, x=(.16, .84), y=(.08, .92), gloss=.95, deep=.4), change=made(lambda g: [block(shapely.buffer(back(g, 3), 3, quad_segs=2), 18.5, 74), block(shapely.buffer(back(g, 5), 2, quad_segs=2), 74, 80.5)])))   # by eye
    clay = W('b9a491', '4d5a62', bay=3., floor=3.2, x=(.2, .82), y=(.16, .88), gloss=.9, deep=.35); out.append(tower('The Riverie (1 Java Street)', clay, key='The Riverie'))   # towers by eye
    frame = W('b5b1a9', '6d6a65', bay=6, floor=3.3, x=(.04, .96), y=(.1, .93), gloss=.1, vary=.6, deep=1.2); out.append(tower('280 Kent Avenue (being built)', (14, panes('b9c0c2', '60717b', floor=4.6, bay=2.4)), frame, key='280 Kent Avenue')); out.append(tower('6208 Eighth Avenue (being built)', (16, panes('b3b7b8', '60707a', floor=5, bay=3)), frame, key='6208 Eighth Avenue'))   # how far they have come is a guess too
    out.append(tower('The Crossing at Jamaica', (15, W('c9c9c5', '4b565d', bay=3, floor=5, x=(.12, .88), y=(.14, .86))), W('d6d8d6', '3f4a52', '6b747a', bay=2.2, floor=3.05, x=(.34, .92), y=(.1, .94), gloss=.85)))
    return out


def buildings(): return downtown() + shore() + queens() + hudson() + lots()
