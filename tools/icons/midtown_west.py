"""Midtown west of Fifth Avenue, 22nd to 59th Street, with Hudson Yards, Chelsea and Hell's Kitchen.

Shapes: the city's 3-D model of 2014 (modelled), or for newer or finer ones the parts volunteers drew for OpenStreetMap (parted, in parts-midtown_west.json).
Walls are by hand, from landmark reports, architects' and owners' pages and memory. What is only a guess says so.
The tables at the top hold the towers one by one; LOFTS, further down, the many loft towers, hotels and flats between them, each with a tone and a plan of windows (TONES, PLANS) that fit its year, use and colour, not how each one really looks.
Colours are the share of light a wall really gives back, soot included. site/js/above.js and light.js do the rest.
"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(1, str(Path(__file__).parent.parent / 'walls'))
from kit import NAMES, STYLES, Building, Model, circle, dressed, modelled, plain, rect, rgb, sliced
from kit import style as strong
from parts import parted
from true import true

GRID, AREA = -29.24, 'midtown_west'
STONE, GLASS = dict(gloss=.6, vary=.5, deep=.35), dict(gloss=.95, vary=.35)


def calm(c, keep=.66):
    """A colour with less colour in it: the low sun of the map makes warm walls look stronger than on photographs."""
    v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]; m = .3 * v[0] + .59 * v[1] + .11 * v[2]; return ''.join(f'{round(m + (x - m) * keep):02x}' for x in v)


def shone(c, to):
    """The colour with another reflectance: to() gets the share of light it throws back now."""
    v = np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2; m = v @ (.3, .59, .11); return ''.join(f'{round(255 * min(x, 1.) ** (1 / 2.2)):02x}' for x in v * to(m) / max(m, 1e-4))


def soot(c): return shone(c, lambda m: m * (1 - .32 * np.interp(m, (.1, .45), (0, 1))))   # stone in a city's air: clean limestone throws back .45 of the light, an old wall about .33
def pane(c): return shone(c, lambda m: min(m, .026 + .17 * m))   # glass seen from above mirrors the street and the houses across, not the sky: .03 to .08
def post(c): return shone(c, lambda m: m * .5 if m < .4 else .2 + (m - .4) * 1.1)   # metal between the panes; white frames stay white


def real(c, kind=1): return ''.join(f'{round(v):02x}' for v in true([[int(c[i:i + 2], 16) for i in (0, 2, 4)]], [kind])[0])   # what a colour named as it looks in full sun really gives back; famous-kit.js does the same with its colours


CASTS = dict(charcoal=((1., 1., 1.06), .72, .5), bronze=((1.3, .95, .68), .66, .45), teal=((.68, 1.08, 1.02), .85, .75), grey=((.96, 1., 1.05), .92, .66), silver=((.95, 1., 1.06), 1.3, .8))   # the colour a glass has of its own: red, green and blue against each other, how light, how much it mirrors. Without it all glass takes the blue of the sky, and the towers look alike from the air
CAST = {name: c for c, names in dict(   # by what I know of each tower, not measured
    charcoal='b1633, six1155, roche, stevens, ts11, sky, macklowe, yards55, random, six1325', bronze='six1166, b888, the set, fifth650, moxy, museum tower', teal='orion, atelier, mima, b785, random high',
    grey='ts5, ts4 glass, eugene, six1285, ts11 glass, javits, eventi, cassa, aro, helena, b745', silver='penn2, gem, fifth660, bryant7, mw5, baccarat').items() for name in names.split(', ')}


def cast(name, c, much=1.):
    """The colour c with the cast of that glass; much: 0 keeps the colour, 1 replaces it, at the same lightness but for the cast's own."""
    if name not in CAST or not c: return c
    tint, light, _ = CASTS[CAST[name]]; v = np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2; m = v @ (.3, .59, .11); t = np.array(tint) / (np.array(tint) @ (.3, .59, .11)) * m
    return ''.join(f'{round(255 * min(x, 1.) ** (1 / 2.2)):02x}' for x in (v + (t - v) * much) * (1 + (light - 1) * much))


def style(name, wall, glass='20262c', sill=None, twin=False, **k):
    """Adds a wall, in the light and dark it has on a real street. twin: it also stands in detail in site/js/famous-*.js and keeps the colour it has there."""
    if twin: return strong(name, real(wall), real(glass, 3), sill and real(sill), **k)
    if k.get('kind') == 'solid': return strong(name, wall, glass, sill, **k)
    f = post if k.get('gloss', .7) >= .95 else lambda c: soot(calm(c)); k = {**k, 'gloss': k.get('gloss', .7) * (CASTS[CAST[name]][2] if name in CAST else 1)}
    return strong(name, cast(name, f(wall), .5), cast(name, pane(glass)), sill and cast(name, f(sill), .75), **k)


def look(name, *a, **k): return name if name in NAMES else style(name, *a, **k)   # walls that several buildings share


def up(n): return abs(n[2]) > .95   # a level roof


LETTERS = {'C': 'e6a6 a6a0 a0e0', 'Y': 'a6c3 e6c3 c3c0', 'N': 'a0a6 a6e0 e0e6', 'M': 'a0a6 a6c2 c2e6 e6e0', '1': 'c0c6 c6a5', '&': 'd0a4 a4b5 b5c4 c4a1 a1b0 b0d2', 'c': 'e4a4 a4a0 a0e0', 'G': 'e5e6 e6a6 a6a0 a0e0 e0e3 e3c3', 'R': 'a0a6 a6e6 e6e3 e3a3 c3e0', 'A': 'a0a5 a5c6 c6e5 e5e0 a3e3', 'W': 'a6b0 b0c4 c4d0 d0e6', '-': 'b3d3', 'H': 'a0a6 e0e6 a3e3', 'I': 'c0c6', 'L': 'a6a0 a0e0'}


def write(b, text, a, along, z, high, look, thick=.55, step=1.32, lean=0.):
    """Letters of bars on a wall, from the point a along a direction; each stroke lies between points of a grid of 5 by 7. lean: how far the top hangs over, as a share of the height."""
    along = np.array(along, float); out = np.array([along[1], -along[0]]); x = 0.
    for ch in text:
        k = .62 if ch == '&' else 1.; w = high * .72 * k; t = thick / 2 * (.7 if ch == '&' else 1)
        for s in LETTERS.get(ch, '').split():
            p, q = [np.array([(ord(s[i]) - 97) / 4 * w, int(s[i + 1]) / 6 * high * k]) for i in (0, 2)]; d = (q - p) / np.linalg.norm(q - p); n = np.array([-d[1], d[0]]) * t; p, q = p - d * t, q + d * t
            b.face([(*(np.array(a) + along * (x + u + lean * v) + out * .35), z + v) for u, v in (p - n, q - n, q + n, p + n)], look)
        x += w * step
    return x


def width(text, high, step=1.32): return len(text) * high * .72 * step


def slatted(name, tone, dark, step, open_=.6, **k):
    """Level slats with dark gaps. The gaps are the wall beside windows that have no width, so no lamp ever burns in them."""
    return strong(name, tone, '101214', shone(tone, lambda m: m * dark), bay=6, floor=step, kind='bands', x=(0, 0), y=(1 - open_, 1), gloss=.05, vary=0, **k)


def rough(wall, share=1.):
    """A colour in coarse steps, so that buildings can share it: the lightness in fortieths (black in finer ones), the hue apart from it. Each of the three colours rounded by itself turned dark bronze to olive."""
    v = np.array(wall, float) * share; m = max(v @ (.3, .59, .11), .008); step = 40 if m > .05 else 100; m2 = max(round(m * step), 1) / step
    return ''.join(f'{round(255 * min(round(x / m * 6) / 6 * m2, 1.) ** (1 / 2.2)):02x}' for x in v)


def louvres(wall):
    """The dark slats in front of machine floors and cooling towers, in the tone of the building."""
    tone = rough(wall, .55); name = f'louvres {tone}'
    return name if name in NAMES else slatted(name, tone, .42, .75, .7)


def blind(wall):
    """A wall without windows in the colour of another."""
    tone = rough(wall); return look(f'blind {tone}', shone(tone, lambda m: m), kind='solid')


def topped(b, machines=None, common=None):
    """What one sees from the air: the box on the roof has no windows, and on office towers since the war the last floor below the roof is full of machines behind slats. The boxes are measured; that a tower has its machines up there is the rule, not looked up for each."""
    top = max(p[:, 2].max() for _, p in b.faces); level = {}; walls = []
    for k, (id_, p) in enumerate(b.faces):
        a = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; l = np.linalg.norm(a)
        if l < .5: continue
        if abs(a[2]) > .95 * l: level[round(p[:, 2].mean(), 1)] = level.get(round(p[:, 2].mean(), 1), 0) + l
        elif abs(a[2]) < .05 * l and id_: walls.append((k, p[:, 2].min(), p[:, 2].max(), l))
    main = None
    for z in sorted(level, reverse=True):
        if z < top - 17 or z < 20: break
        if level[z] > 150 and level[z] > 1.5 * sum(v for q, v in level.items() if q > z + .3): main = z; break
    if main is None or not walls: return b
    by = {}
    for k, lo, hi, l in walls: by[b.faces[k][0]] = by.get(b.faces[k][0], 0) + l
    s = STYLES[max(by, key=by.get)]
    if s[2] > 1: return b
    modern = s[11] > .1 or s[19] >= .75; open_ = (s[5] - s[4]) * (s[7] - s[6]) > .45; office = s[1] > 3.45
    if machines is None: machines = modern and open_ and office and top > 85
    slats = louvres(s[8:11]); box = slats if modern and open_ else common and look('common ' + common, common, kind='solid') or blind(s[8:11]); high = round(1.4 * s[1], 1)
    for k, lo, hi, l in walls:
        id_, p = b.faces[k]
        if STYLES[id_][2] > 1: continue
        if lo > main - .4: b.faces[k] = (NAMES[box], p)
        elif machines and abs(hi - main) < .5 and hi - lo > 3 * high:
            parts = sliced(p, main - high)
            if len(parts) == 2: b.faces[k] = (id_, parts[0]); b.faces.append((NAMES[slats], parts[1]))
    return b


# ---- drawn by hand ----

def mcgraw_hill():
    """Raymond Hood, 1931: bands of machine-made blue-green terra-cotta between ribbons of windows with dark green-blue piers, seven groups of four; a ribbed crown with the name in letters 11 feet high (landmark report LP-1050)."""
    c = '7fa9a0'; wall = style('mcgraw', c, '2f3a3d', '34504f', bay=1.36, floor=4., kind='bands', x=(.08, .92), y=(.36, .94), gloss=.55, vary=.6, deep=.2); ribs = style('mcgraw crown', c, '47706a', bay=60, floor=1.25, kind='bands', x=(0, 1), y=(.0, .38), gloss=.1, night=.1); foot = style('mcgraw foot', '35565c', '2b3438', bay=5.6, floor=7, x=(.12, .88), y=(.05, .72), gloss=.6, night=.15); text = style('mcgraw letters', 'dfe6d6', kind='solid', night=.5)
    b = modelled('McGraw-Hill Building (330 West 42nd Street)', 1024926, lambda z, n, c, lo, hi, a: None if up(n) else foot if hi < 7.5 else ribs if lo > 133 and abs(n[0]) > .7 else wall, cuts=[7, 139.7]); w = width('McGRAW-HILL', 3.6)
    for s, y in ((1, -1.35), (-1, 6.95)): write(b, 'McGRAW-HILL', (-3.7 - s * w / 2, y), (s, 0), 142.4, 3.6, text)
    return b


def bush_tower():
    """Helmle & Corbett, 1918: a slab only 15 m wide, buff brick with long gothic piers; the sides have vertical stripes of dark and white brick that pretend to be deep shadows (landmark report LP-1561)."""
    c = 'c9b089'; front = style('bush', c, '2a2c2e', 'a08a68', bay=1.9, floor=3.75, x=(.24, .76), y=(.2, .9), deep=.5, gloss=.5); side = style('bush side', 'c4ab86', '6d5a45', '6d5a45', bay=3.3, floor=3.75, x=(.36, .5), y=(0, 1), gloss=.05, vary=.1); top = style('bush top', 'd8c6a4', '23262a', bay=2.3, floor=13, x=(.26, .74), y=(.08, .86), deep=.9, gloss=.4, night=.35)
    return modelled('Bush Tower', 1022577, lambda z, n, c, lo, hi, a: None if up(n) and hi < 120 else top if lo > 112 else side if abs(n[0]) > .7 and c[1] > 2 and lo > 45 else front, cuts=[45.5, 112.9])


def westin():
    """Arquitectonica, 2002: a tower split by a curved beam of light, one side in greys and blues with upright lines for the sky, the other in coppers with level lines for the earth (Engineering News-Record, 2002). How far the beam bends is read from pictures."""
    sky = style('westin sky', '7f93b4', '35466a', '51648c', bay=1.35, floor=3.05, x=(.08, .92), y=(.12, 1), shine=.4, gloss=.95, vary=.9); earth = style('westin earth', 'a8694a', '5b3f3f', '8d5a48', bay=2.7, floor=3.05, kind='bands', x=(.02, .98), y=(.3, .98), shine=.4, gloss=.9, vary=.9); beam = style('westin beam', 'f4f7fa', kind='solid', night=1.3); low = style('westin low', 'b8935f', '4a4a63', '7f6a8f', bay=3.4, floor=3.6, x=(.1, .9), y=(.12, .9), shine=.25, gloss=.8, vary=1.)
    b = Building('Westin New York at Times Square', -3302.2, 3044.1, GRID); x0, x1, y0, y1 = -23.8, 13.4, -.4, 30.7; z = np.linspace(0, 1, 9); bend = -1. - 11. * (1 - z) ** 1.8; west, east = 150.7 + 11 * z, 0
    for y, s in ((y0, 1), (y1, -1)):
        curve = [(u, y, v * 161.7) for u, v in zip(bend, z)]; b.face([(x0, y, 0), *curve, (x0, y, 150.7)], sky); k = 150 / 161.7; edge = [p for p in curve if p[2] < 150] + [(-1.05, y, 150.)]; b.face([*edge[::-1], (x1, y, 0), (x1, y, 142)], earth)
        o = y - s * .9; bar = curve + [(-.4, y, 169.)]
        for p, q in zip(bar, bar[1:]): w = .75; b.face([(p[0] - w, o, p[2]), (p[0] + w, o, p[2]), (q[0] + w * (q[2] < 168), o, q[2]), (q[0] - w * (q[2] < 168), o, q[2])], beam); b.face([(p[0] + w, o, p[2]), (p[0] + w, y, p[2]), (q[0] + w * (q[2] < 168), y, q[2]), (q[0] + w * (q[2] < 168), o, q[2])], beam); b.face([(p[0] - w, o, p[2]), (p[0] - w, y, p[2]), (q[0] - w * (q[2] < 168), y, q[2]), (q[0] - w * (q[2] < 168), o, q[2])], beam)
    b.face([(x0, y0, 0), (x0, y1, 0), (x0, y1, 150.7), (x0, y0, 150.7)], sky); b.face([(x1, y0, 0), (x1, y1, 0), (x1, y1, 142), (x1, y0, 142)], earth); b.face([(-1, y0, 150), (-1, y1, 150), (-1, y1, 161.7), (-1, y0, 161.7)], sky)
    b.face([(x0, y0, 150.7), (-1, y0, 161.7), (-1, y1, 161.7), (x0, y1, 150.7)], None); b.face([(-1, y0, 150), (x1, y0, 142), (x1, y1, 142), (-1, y1, 150)], None)
    b.prism([(-26.4, -25.2), (16.4, -25.1), (16.5, 10.3), (13.4, 10.3), (13.4, -.4), (-23.8, -.4), (-23.9, 11.3), (-26.4, 11.3)], 0, 55, low); b.prism([(-26.4, 11.3), (-23.8, 11.3), (-23.8, 30.6), (-26.4, 30.6)], 0, 25, low); b.prism([(-26.3, -30.6), (16.4, -30.6), (16.4, -25.1), (-26.3, -25.2)], 0, 20, low); return b


def seven_fifty():
    """750 Seventh Avenue, Kevin Roche, 1989: dark glass that winds upward in steps, each with a sloping silver glass roof, to a thin grey spire."""
    dark = style('roche', '1c2328', '35424c', '232c33', bay=3., floor=3.85, x=(.07, .93), y=(.1, .94), shine=.35, gloss=1, vary=.55); slope = style('roche slope', 'aebdc6', '8fa3af', bay=1.5, floor=1.7, x=(.05, .95), y=(.05, .95), shine=.45, gloss=.9, vary=.2, night=.15); spire = style('roche spire', '9aa0a2', 'b1b6b7', bay=1.2, floor=1.2, x=(.08, .92), y=(.08, .92), shine=.15, gloss=.2, vary=.1, night=.15)
    return modelled('750 Seventh Avenue', 1024795, lambda z, n, c, lo, hi, a: None if up(n) else spire if hi > 156 or lo > 153 else slope if abs(n[2]) > .12 else dark, cuts=[153.6])


def new_yorker():
    """Sugarman & Berger, 1930: brown-grey brick with dark upright bands of windows between light piers, and setbacks like steps of a pyramid. Its red sign is one of the signs."""
    wall = style('new yorker', 'b9a68c', '2a2b2d', '7f7162', bay=2.45, floor=3.15, x=(.25, .75), y=(.24, .82), every=3, thick=.22, gloss=.5, vary=.6, deep=.3); foot = style('new yorker foot', 'cdbfa4', '2a2c2e', bay=4.9, floor=7.5, x=(.18, .82), y=(.05, .85), deep=.6, gloss=.5)
    return modelled('New Yorker Hotel', 1013561, plain((15, foot), (999, wall)), cuts=[15])


def essex_house():
    """Frank Grad, 1931: tan brick with limestone below; the red sign on the roof is one of the signs."""
    wall = style('essex', 'cbb594', '2b2d2f', 'a08a6c', bay=2.7, floor=3.15, x=(.28, .72), y=(.24, .8), every=2, thick=.16, gloss=.5, vary=.6, deep=.28); base = style('essex base', 'd6ccb8', '2b2d2f', bay=2.9, floor=4.2, x=(.28, .72), y=(.18, .8), deep=.35, gloss=.5); return modelled('Essex House', 1023760, plain((14, base), (999, wall)), cuts=[14])


def hampshire_house():
    """Caughey & Evans, 1937: white brick under a very steep green copper roof with two chimneys, in volunteers' shape."""
    wall = style('hampshire', 'e6e1d6', '2b2e31', bay=2.75, floor=3.2, x=(.27, .73), y=(.24, .8), gloss=.5, vary=.6, deep=.25); roof = style('hampshire roof', '78a392', '2f3a38', bay=4.4, floor=4.2, x=(.36, .64), y=(.2, .62), gloss=.3, vary=.3, deep=.2)
    return parted('Hampshire House', lambda z, n, c, lo, hi, a, tag, slope: (roof if slope else None) if abs(n[2]) > .3 or slope else wall, AREA)


def crown():
    """The Heckscher, now Crown Building, Warren & Wetmore, 1921: pale limestone with gilded ornament, an eight-sided tower under a green copper roof with a lantern (landmark report LP-2675)."""
    c = 'e6dfcd'; wall = style('crown', c, '2b2e31', bay=2.55, floor=3.75, x=(.28, .72), y=(.22, .78), deep=.35, gloss=.55); low = style('crown low', c, '2b2e31', 'b99a55', bay=4.6, floor=6.2, x=(.16, .84), y=(.1, .84), deep=.4, gloss=.6); top = style('crown top', c, '2b2e31', 'c3a45c', bay=3.2, floor=8, x=(.3, .7), y=(.12, .82), deep=.6, gloss=.5, night=.45); copper = style('crown roof', '6f9a83', kind='solid', shine=.06, night=.3); gold = style('crown gold', 'c9a349', kind='solid', shine=.3, night=.7)
    lantern = lambda l: [q if q[3] != 126 else (shapely.Point(q[0].centroid.coords[0]).buffer(1.6, quad_segs=2), 118., 124., 129., 'cone', None, False, '', '') for q in l]
    b = parted('Crown Building', lambda z, n, c, lo, hi, a, tag, slope: copper if slope and abs(n[2]) > .1 else None if up(n) else low if hi < 21 else top if lo > 87 else wall, AREA, change=lantern)
    b.prism(circle(8, 9.1, 9.6, 8, 22.5), 103.2, 104.4, gold, False); b.prism(rect(7.8, 13.8, 29.6, 18.6), 87.8, 89, gold, False); return b


def macys():
    """Macy's: the Broadway end by De Lemos & Cordes, 1902, warm brick and limestone with columns and bay windows; toward Seventh Avenue four taller additions by Robert D. Kohn, to 1931, in plain limestone tones."""
    old = style('macys old', 'c0a383', '2f3032', 'd0c0a2', bay=2.9, floor=4.8, x=(.24, .76), y=(.2, .8), every=3, thick=.2, deep=.5, gloss=.6); new = style('macys new', 'cbbda2', '2f3235', 'b5a78c', bay=2.6, floor=4.3, x=(.2, .8), y=(.28, .8), every=3, thick=.24, deep=.4, gloss=.6); foot = style('macys foot', 'c3b498', '25282b', bay=6.4, floor=7, x=(.08, .92), y=(.04, .8), deep=.5, gloss=.7, night=.12)
    return modelled("Macy's Herald Square", 1015219, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .4 else foot if hi < 7.3 else old if c[0] > 24 else new, cuts=[7.2], least=1.5)


def fifth_660():
    """660 Fifth Avenue: built in 1957 behind embossed aluminium, reclad by Kohn Pedersen Fox in 2022 with single panes about 19 feet wide and 11 high between slim silver frames. The base steps up in terraces."""
    wall = style('fifth660', 'c6cbcd', '52656f', bay=6., floor=3.75, x=(.035, .965), y=(.1, .97), shine=.35, gloss=1, vary=.35); return modelled('660 Fifth Avenue', 1034520, plain(wall))


def two_manhattan_west():
    """SOM, 2022: 58 floors behind one smooth skin of glass with rounded corners, leaning in very slightly; dark granite columns below. The outline is the city's, the lean a guess from pictures."""
    skin = style('mw2', 'a9b6bd', '6b8799', '82969f', bay=1.52, floor=4.42, x=(.03, .97), y=(.12, 1), shine=.7, gloss=1, vary=.12); foot = style('mw2 foot', '2f3133', '4b5a62', bay=9.2, floor=14, x=(.14, .86), y=(0, .95), gloss=.8, deep=1.5, night=.12)
    b = Building('Two Manhattan West', -4062.5, 2448.1, GRID); o = lambda w, d, r: np.concatenate([circle(sx * (w - r), sy * (d - r), r, 12, a)[:4] for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))])
    b.loft([(0, o(30, 22.5, 3)), (14, o(30, 22.5, 3))], foot); b.loft([(14, o(30.6, 23, 3.5)), (120, o(30.6, 23, 3.5)), (285, o(28.6, 20.6, 4.5))], skin, None); return b


def fifth_520():
    """520 Fifth Avenue, Kohn Pedersen Fox, 2025, 1,002 ft: tall arched windows in beige terra-cotta and glazed aluminium, stepping back in a spiral all the way up; volunteers drew every step."""
    c = 'cbb898'; wall = style('fifth520', c, '3a444b', '8d7a5c', bay=3.05, floor=4.1, x=(.17, .83), y=(.12, .9), deep=.45, gloss=.85, vary=.35); low = style('fifth520 low', c, '333c42', '9b8763', bay=4.2, floor=8.6, x=(.14, .86), y=(.06, .88), deep=.7, gloss=.8, night=.15); return parted('520 Fifth Avenue', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else low if hi < 23 else wall, AREA, change=lambda l: [(*q[:7], 'a', 'a') for q in l])


def aro():
    """ARO, CetraRuddy, 2018: bands of white metal wrap a glass tower whose corners swell in and out from group to group of floors. The outline is the volunteers', the rhythm a guess from descriptions."""
    white = style('aro', 'e8eaea', '55656f', bay=1.6, floor=3.25, kind='bands', x=(.03, .97), y=(.27, .97), shine=.15, gloss=.95, vary=.5); base = style('aro base', 'd7d9d8', '4c5962', bay=3, floor=5, x=(.06, .94), y=(.1, .92), gloss=.9); b = Building('ARO', -2883.2, 3720.6, GRID); b.prism([(-25.6, -30), (-17.4, -30), (-17.5, -.4), (22.3, -.2), (22.5, -30), (34.6, -30), (34.4, 30.4), (-34.6, 30.1), (-34.5, -.4), (-25.7, -.4)], 0, 18, base)
    def shape(w0, w1, d0, d1, r): return np.concatenate([circle(cx, cy, r, 16, a)[:5] for cx, cy, a in ((w1 - r, d1 - r, 0), (w0 + r, d1 - r, 90), (w0 + r, d0 + r, 180), (w1 - r, d0 + r, 270))])
    z = 18
    for k in range(10): e = 1.9 if k % 2 else 0; top = min(z + 19.5, 206); b.prism(shape(-18.8 + e, 18.6 - 1.9 + e, -.2 + (1.9 - e), 20.9 + (1.9 - e), 4.4), z, top, white, None, floor=white); z = top
    b.prism(rect(0, 11.5, 24, 12), 206, 225.7, look('aro top', 'cfd3d4', '7a868c', bay=3, floor=4, x=(.06, .94), y=(.05, .95), shine=.2, gloss=.6)); return b


def langham():
    """400 Fifth Avenue, Gwathmey Siegel, 2010: limestone piers between steel-framed windows set at an angle, so that the wall seems to ripple; a crown that flares out and is lit; a round corner on the base."""
    wall = style('langham', 'ded7c6', '46535b', 'a9adac', bay=2.9, floor=3.35, x=(.24, .84), y=(.12, .96), deep=.5, gloss=.95, vary=1.); crown = style('langham crown', 'ded7c6', '6f7f88', 'c9c6ba', bay=2.9, floor=12, x=(.24, .84), y=(.02, .98), deep=.8, gloss=.8, night=.7); base = style('langham base', 'dcd4c2', '39434a', bay=2.9, floor=3.7, x=(.2, .8), y=(.16, .88), deep=.45, gloss=.8)
    b = modelled('400 Fifth Avenue', 1015937, plain((41, base), (182, wall), (999, crown)), cuts=[41, 182]); m = np.concatenate([p[p[:, 2] > 181] for _, p in b.faces if p[:, 2].max() > 185] or [np.zeros((1, 3))])[:, :2] @ b.R.T; mid = (m.min(0) + m.max(0)) / 2
    def lean(p): q = p[:, :2] @ b.R.T; f = 1 + .055 * np.clip((p[:, 2] - 182) / 11, 0, 1); return np.c_[((q - mid) * f[:, None] + mid) @ b.R, p[:, 2]]
    b.faces = [(s, lean(p)) for s, p in b.faces]; return b


def curved(blocks):
    """Joins the parts that reach the top and takes the small steps out of their outline: an inner corner with a short side next to it goes, the outer ones stay. The lower part beside it gives way."""
    top = max(q[2] for q in blocks); high = [q for q in blocks if q[2] == top]; g = shapely.union_all([q[0].buffer(.05, join_style='mitre') for q in high]).buffer(-.05, join_style='mitre').simplify(.1)
    p = shapely.get_coordinates(shapely.geometry.polygon.orient(g).exterior)[:-1]; e = np.roll(p, -1, 0) - p; b = np.roll(e, 1, 0); inner = b[:, 0] * e[:, 1] - b[:, 1] * e[:, 0] < 0; short = np.minimum(np.hypot(*e.T), np.hypot(*b.T)) < 2.6
    new = shapely.Polygon(p[~(inner & short)]); return [(new, *high[0][1:])] + [(q[0].difference(new), *q[1:]) for q in blocks if q[2] < top]


def hsbc():
    """452 Fifth Avenue: a tower of dark glass by Attia & Perkins, 1985, nearly black from the air, bent around the Knox Hat Building of 1902 (drawn below). The volunteers drew the curve toward the library as a staircase; curved() joins its outer corners."""
    glass = strong('hsbc', '403c3a', '1d1b1b', '4a4543', bay=1.5, floor=3.85, kind='bands', x=(.04, .96), y=(.24, .95), gloss=.3, vary=.15); return parted('HSBC Tower', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else glass, AREA, change=lambda l: same(curved(l)), title='452 Fifth Avenue (HSBC Tower)')


def hutton():
    """31 West 52nd Street, the E. F. Hutton building, Roche & Dinkeloo, 1986: huge piers of pink granite like fluted columns between bay windows of dark glass."""
    wall = style('hutton', 'c59a86', '272e33', 'a57d6c', bay=3.05, floor=3.85, x=(.3, .88), y=(.12, .94), deep=.6, gloss=.85, vary=.3); foot = style('hutton foot', 'c59a86', '1f2427', bay=6.1, floor=11, x=(.3, .82), y=(0, .92), deep=2.4, gloss=.5); top = style('hutton top', 'c59a86', '3a3a3b', bay=3.05, floor=9, x=(.32, .72), y=(.05, .8), deep=.6, gloss=.3)
    return modelled('31 West 52nd Street', 1071418, lambda z, n, c, lo, hi, a: None if up(n) and hi < 105 else foot if hi < 12.5 else top if lo > 104 or abs(n[2]) > .12 else wall, cuts=[12, 105])


def att_tenth():
    """811 Tenth Avenue, a telephone building without windows, Kahn & Jacobs, 1964: blank pale walls with fine upright joints."""
    wall = style('att tenth', 'b5ab99', 'a0967f', bay=3.4, floor=60, x=(.44, .56), y=(0, 1), gloss=.05, vary=.1); return modelled('811 Tenth Avenue (AT&T)', 1027056, plain(wall))


def carnegie_hall():
    """William Tuthill, 1891: reddish-brown Roman brick and terra-cotta with round arches; the studios above came later (landmark report LP-0278). The city's model has a tower here that belongs next door."""
    c = 'a87d62'; wall = style('carnegie hall', c, '2b2826', '93694f', twin=True, bay=3.5, floor=4.6, x=(.26, .74), y=(.14, .84), every=3, thick=.12, deep=.5, gloss=.4); foot = style('carnegie hall foot', c, '2b2624', twin=True, bay=5.6, floor=9, x=(.2, .8), y=(.06, .86), deep=.9, gloss=.4, night=.12)
    return modelled('Carnegie Hall', 1023449, lambda z, n, c, lo, hi, a: False if hi > 62 else None if up(n) else foot if hi < 9.5 else wall, cuts=[9.3])


def knox():
    """The Knox Hat Building, John Duncan, 1902: white limestone, five wide bays, under a tall copper mansard with stone dormers (landmark report LP-1091)."""
    wall = style('knox', 'dcd3c0', '2b2e30', 'cabfa8', bay=2.6, floor=4.3, x=(.24, .76), y=(.16, .82), every=3, thick=.14, deep=.5, gloss=.6); copper = style('knox roof', '6d9582', '2b3230', bay=5, floor=5.6, x=(.36, .64), y=(.14, .7), deep=.4)
    return modelled('Knox Building', 1016047, lambda z, n, c, lo, hi, a: None if up(n) else copper if lo > 35.5 else wall, cuts=[36])


def screened(b, edge, white, fold=None):
    """Everything on the walls above a slanting line becomes a screen. edge: the height of the line at a place in the building's own axes."""
    out, ends = [], []
    for id_, p in b.faces:
        u = p[:, 2] - np.array([edge(q) for q in p[:, :2] @ b.R.T])
        if not id_ or u.max() < .3 or np.ptp(p[:, 2]) < .5: out.append((id_, p)); continue
        above, below, cut = [], [], []
        for i in range(len(p)):
            j = (i + 1) % len(p); (above if u[i] >= 0 else below).append(p[i])
            if u[i] * u[j] < 0: m = p[i] + (p[j] - p[i]) * u[i] / (u[i] - u[j]); above.append(m); below.append(m); cut.append(m)
        if len(above) > 2: out.append((NAMES[white], np.array(above)))
        if len(below) > 2: out.append((id_, np.array(below)))
        if len(cut) == 2: ends.append(cut)
    b.faces = out
    for m, n in ends if fold else (): b.beam(np.r_[m[:2] @ b.R.T, m[2]], np.r_[n[:2] @ b.R.T, n[2]], .7, fold)
    return b


def times_square_tower():
    """7 Times Square, SOM, 2004: dark blue-green glass with the braces showing as many fine diagonals; a screen of white metal around the machines whose lower edge falls toward Broadway, and above it an open triangle of white trusses. Outline and heights are volunteers'; how the lines and the screen run is read from pictures from the air."""
    glass = strong('tst', '4b5c60', '15272d', '34474c', bay=1.52, floor=4.05, x=(.05, .95), y=(.24, .97), shine=.35, gloss=1, vary=1.); line = look('tst line', '46565a', kind='solid', shine=.3); white = slatted('white screen', 'cfd1d1', .72, 1.35, .45); frame = strong('white truss', 'c9cccc', '6a7073', 'b0b4b4', bay=6.5, floor=13., kind='net', every=13., thick=.07, x=(0, 1), y=(.05, 1), gloss=.1, vary=.1)
    b = parted('Times Square Tower', lambda z, n, c, lo, hi, a, tag, slope: (False if z > 220 else None) if up(n) or slope and abs(n[2]) > .5 else frame if hi > 218.5 else glass, AREA, change=same, title='Times Square Tower (7 Times Square)')
    screened(b, lambda q: 211 - 20 * (q[0] + 19) / 38.5, white, line)
    for p, q, out in (((-19, -29.1), (19.4, -28.8), (0, -1)), ((20.4, -27.3), (5.4, 27.4), (.96, .27)), ((-20.7, 27.3), (-20.4, -27.6), (-1, 0)), ((3.6, 29.1), (-19.6, 28.9), (0, 1))):
        p, q = np.array(p) + np.array(out) * .3, np.array(q) + np.array(out) * .3; fall = .24 * np.hypot(*(q - p))
        for z in np.arange(26, 184, 11.5): b.face([(*p, z + fall), (*q, z), (*q, z + .32), (*p, z + fall + .32)], line)
        for z in np.arange(32, 170, 46): b.face([(*p, z), (*q, z + 1.6 * fall), (*q, z + 1.6 * fall + .32), (*p, z + .32)], line)
    return b


def same(blocks): return [(*q[:7], 'a', 'a') for q in blocks]   # one colour for all parts, so that flush walls join


def three_times_square():
    """The Reuters building, Fox & Fowle, 2001: a curved shield of blue-grey glass toward Seventh Avenue, stone-coloured slabs behind it, a grey box for the machines and a thin fin of steel lattice at the top."""
    glass = style('reuters', 'a9b1b6', '5c6468', '8d969b', bay=1.52, floor=4.05, x=(.05, .95), y=(.18, .97), shine=.4, gloss=1, vary=.3); stone = style('reuters stone', 'b9ab98', '3c454c', bay=3.04, floor=4.05, x=(.16, .84), y=(.28, .84), deep=.3, gloss=.85); fin = style('reuters fin', '9da3a7', '5a6066', '8a9094', bay=3., floor=3., kind='net', every=3., thick=.12, x=(0, 1), y=(.06, 1), gloss=.1, vary=.1, night=.2); block_ = slatted('reuters block', '5d6164', .55, 1.3)
    return parted('3 Times Square', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) and lo < 165 else fin if tag == '#c2c4ca' or lo > 168 else block_ if tag == '#534b46' else stone if tag == '#a69885' or c[0] < -9 else glass, AREA, title='3 Times Square (Reuters Building)')


def bertelsmann():
    """1540 Broadway, SOM, 1990: two glass towers slid into each other, one dark blue, one pale green, with a pointed glass sail and mast at the corner."""
    blue = style('bertel blue', '5d6880', '3f506a', '55617a', bay=1.52, floor=3.95, x=(.06, .94), y=(.22, .96), shine=.35, gloss=1, vary=.3); green = style('bertel green', 'b3cbb9', '6f9688', '9dbaa8', bay=1.52, floor=3.95, x=(.06, .94), y=(.22, .96), shine=.35, gloss=1, vary=.3)
    b = parted('Bertelsmann Building', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else blue if tag == '#535b70' else green, AREA, title='1540 Broadway (Bertelsmann Building)', change=lambda l: [(*q[:7], q[7] or '#cee1cd', q[8]) for q in l]); b.beam((-22.2, -6.4, 172), (-22.2, -6.4, 223), .8, look('mast', 'b9bec0', kind='solid', shine=.4, night=.3)); return b


def five_times_square():
    """Ernst & Young's tower, Kohn Pedersen Fox, 2002: dark blue-grey glass cut into slanting planes like a crystal."""
    wall = style('ts5', '6f7674', '4b5352', '565d5b', bay=1.52, floor=4.05, x=(.04, .96), y=(.2, .97), shine=.45, gloss=1, vary=.7); return parted('5 Times Square', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else wall, AREA, change=same)


def four_times_square():
    """The Conde Nast Building, Fox & Fowle, 1999: dark glass rounded toward Broadway, a grid of pale stone toward Sixth Avenue and Bryant Park up to the terrace at 158 m, a drum of slats for the machines, and on top a cage of white steel that holds four signs (their word is made up) and the mast. Body and heights are the city's, the cage, the letters and the lattice of the mast by hand."""
    glass = style('ts4 glass', '7f888b', '4a555b', '5c6568', bay=1.52, floor=4., x=(.05, .95), y=(.26, .96), every=6, thick=.16, shine=.3, gloss=1, vary=.8); stone = style('ts4 stone', 'c9c8c2', '39434a', 'a5a6a2', bay=3.05, floor=4., x=(.12, .88), y=(.22, .9), every=2, thick=.14, deep=.35, gloss=.8, vary=.8); drum = slatted('ts4 drum', '84837f', .62, 1.9)
    steel = look('white steel', 'd3d6d6', kind='solid', shine=.2, night=.2); lattice = style('ts4 mast', 'c4c8c9', '6d7478', 'b4b9ba', bay=5., floor=5., kind='net', every=5., thick=.12, x=(0, 1), y=(.06, 1), gloss=.1, vary=.1, night=.12); board = slatted('ts4 board', '6f7478', .58, 1.2); sign = strong('red letters', 'd8101c', kind='solid', night=.55)
    b = modelled('4 Times Square', 1085682, lambda z, n, c, lo, hi, a: False if hi > 216 or lo > 214.5 and a < 60 else None if up(n) else drum if lo > 196 else stone if hi < 159 and c[0] > -1 else glass, least=2); x, y = 8.8, -1.2
    b.prism(rect(x, y, 19.2, 19.5), 215.2, 226, board); b.loft([(226, rect(x, y, 13, 13)), (247, rect(x, y, 9, 9)), (262, rect(x, y, 5.4, 5.4)), (292, rect(x, y, 4.4, 4.4))], lattice); b.loft([(292, circle(x, y, 1.3, 6)), (318, circle(x, y, .9, 6)), (341.7, circle(x, y, .3, 6))], steel)
    for u, v, along in ((x, -24.6, (1, 0)), (x, 21.8, (-1, 0)), (-16.9, y, (0, -1)), (34.6, y, (0, 1))):
        o = np.array([along[1], -along[0]], float); m = np.array([u, v]); along = np.array(along, float); l, r = m - along * 10.6, m + along * 10.6; w = 8.2 * .72 * (2 * 1.22 + 1)
        b.prism([l, r, r - o * 2.2, l - o * 2.2], 201, 226.5, board, board); write(b, 'NYC', m - along * (w / 2 + .6), along, 210, 8.2, sign, 1.7, 1.22, lean=.16)   # a shop's name hangs there in reality; no shop's names in big letters on this map
        for q in (l, r):
            c = q - o * 1.1; b.beam((*c, 226), (*(np.array([x, y]) + (c - (x, y)) * .32), 226), .7, steel); b.beam((*c, 204), (*c, 229), .8, steel)
        b.beam((*(l - o), 229), (*(r - o), 229), .8, steel)
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        c = np.array([x + sx * 22.5, y + sy * 19.5]); b.beam((*c, 212), (*c, 229), .8, steel); b.beam((*c, 229), (x + sx * 10.6, c[1], 229), .7, steel); b.beam((*c, 229), (c[0], y + sy * 10.6, 229), .7, steel); b.beam((*c, 215), (x + sx * 9, y + sy * 9, 226), .6, steel)
    return b


def one_penn():
    """One Penn Plaza, Kahn & Jacobs, 1972: 57 floors of solar grey glass and dark bronze aluminium, nearly black from afar, tapering in two steps, with a big light figure 1 near the top. On which sides the figure stands is a guess."""
    wall = strong('penn1', '35302d', '1b1d1f', '2b2623', bay=1.45, floor=3.72, kind='bands', x=(.08, .92), y=(.40, .97), gloss=.35, vary=.7); figure = strong('penn1 figure', 'cfe6ee', kind='solid', night=1.2)
    gravel = look('penn1 gravel', '908a80', kind='solid'); b = modelled('One Penn Plaza', 1014387, lambda z, n, c, lo, hi, a: (gravel if a > 60 and z < 215 else None) if abs(n[2]) > .6 else wall, least=1.5)   # pale gravel on the lower roofs, as on the city's aerial photo of 2024
    write(b, '1', (13.4, -16.1), (1, 0), 200.5, 7.5, figure, 1.3); write(b, '1', (-54.5, 16.5), (-1, 0), 200.5, 7.5, figure, 1.3); write(b, '1', (23.1, -3), (0, 1), 200.8, 7.5, figure, 1.3); return b


def eleven_times_square():
    """11 Times Square, FXFowle, 2010: a slab of stone-grey metal and glass, split by a leaning crystal of clear glass on the corner."""
    wall = style('ts11', '8c979a', '55676f', '75838a', bay=1.52, floor=4.2, x=(.1, .9), y=(.24, .94), shine=.35, gloss=.95, vary=.3); glass = style('ts11 glass', '9fb2bb', '6c8896', '8ea3ad', bay=1.52, floor=4.2, x=(.03, .97), y=(.1, .98), shine=.6, gloss=1, vary=.2)
    return parted('11 Times Square', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else glass if abs(n[0]) > .08 and abs(n[1]) > .08 or hi < 51 else wall, AREA)


def random_house():
    """1745 Broadway, SOM, 2003: three slabs of glass slid past one another, offices behind darker glass below, homes behind lighter glass above."""
    low = style('random', '6f7f86', '46565f', '5b6a72', bay=1.52, floor=4.1, x=(.04, .96), y=(.26, .97), shine=.4, gloss=1, vary=.3); high = style('random high', '9fb0b8', '5f7884', '87999f', bay=1.6, floor=3.35, x=(.05, .95), y=(.18, .96), shine=.4, gloss=1, vary=.45); return modelled('Random House Tower', 1086135, lambda z, n, c, lo, hi, a: None if up(n) else low if hi < 115 else high, cuts=[114.2], least=2)


def hudson_55():
    """55 Hudson Yards, Kohn Pedersen Fox with Kevin Roche, 2018: a deep grid of gunmetal around large panes, wider on the base, like the cast-iron houses of SoHo."""
    wall = style('yards55', '55585a', '3a474f', '4b4e50', bay=3.05, floor=4.3, x=(.13, .87), y=(.15, .93), shine=.2, deep=.7, gloss=.95, vary=.3); base = style('yards55 base', '55585a', '36424a', '4b4e50', bay=6.1, floor=4.6, x=(.08, .92), y=(.13, .93), shine=.2, deep=.9, gloss=.95, vary=.3)
    return parted('55 Hudson Yards', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) or slope else base if hi < 47 else wall, AREA, change=lambda l: [q for q in same(l) if q[0].area > 90])


def fifth_262():
    """262 Fifth Avenue, Meganom, 2025: a needle only 14 m wide. Its west side is a tall blank shaft of silver aluminium; the homes beside it look out through panes a whole floor high. The windows are a guess."""
    shell = style('fifth262', 'bcc2cc', 'a5abb5', bay=2.2, floor=4.1, x=(.03, .97), y=(.02, .98), shine=.45, gloss=.35, vary=.15, night=.1); glass = style('fifth262 glass', 'bcc2cc', '55666f', bay=5.7, floor=4.1, x=(.05, .95), y=(.1, .96), shine=.4, gloss=1, vary=.3, deep=.5)
    return parted('262 Fifth Avenue', lambda z, n, c, lo, hi, a, tag, slope: (shell if tag == 'under' else None) if up(n) else shell if c[0] < -2 or lo > 220 else glass, AREA, change=lambda l: [q for q in same(l) if q[0].area > 9])


def sky():
    """Sky, 605 West 42nd Street, 2015: 71 floors of dark blue-grey glass in two slabs, one shifted along the other."""
    wall = style('sky', '66757f', '43535d', '55636d', bay=1.55, floor=2.87, x=(.06, .94), y=(.24, .96), shine=.35, gloss=1, vary=.5); base = look('dark foot', '3c4246', '38444b', bay=4.5, floor=5, x=(.05, .95), y=(.08, .9), gloss=.9, night=.08)
    return parted('Sky', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else base if hi < 16 else wall, AREA, title='Sky (605 West 42nd Street)', change=lambda l: [same(l)[0], *[q for q in same(l) if q[3] < 20]])


def manhattan_west_5():
    """5 Manhattan West: a concrete warehouse of 1969 that REX wrapped in pleated glass in 2016; the glass of every floor leans out and back in, which protects it from the sun."""
    wall = style('mw5', 'b9c6cb', '7b949f', '9db0b8', bay=1.52, floor=4.6, kind='bands', x=(.03, .97), y=(.2, .9), shine=.55, gloss=1, vary=.3, deep=.6); base = look('dark foot', '3c4246', '38444b', bay=4.5, floor=5, x=(.05, .95), y=(.08, .9), gloss=.9, night=.08)
    return parted('Five Manhattan West', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else base if hi < 10.5 else wall, AREA, title='5 Manhattan West', least=8, change=lambda l: [q for q in same(l) if q[0].area > 20])


def seven_bryant():
    """7 Bryant Park, Pei Cobb Freed, 2015: bands of glass and stainless steel; on the corner toward the park two cones, one upside down on the other, are cut out of the block like an hourglass, above a round steel canopy."""
    wall = style('bryant7', 'c3c9cb', '5d7482', kind='bands', bay=1.52, floor=4.27, x=(.03, .97), y=(.3, .97), shine=.45, gloss=1, vary=.25); steel = look('steel', 'c9cdcf', kind='solid', shine=.6, night=.35); b = Building('7 Bryant Park', -3006.5, 2595.1, GRID); s = np.linspace(180, 270, 7)
    def ring(x0, x1, y0, y1, r): a = np.radians(s[::-1]); return np.array([(x0, y0), (x1, y0), *[(x1 + r * np.cos(t), y1 + r * np.sin(t)) for t in a], (x0, y1)])
    low = lambda r: ring(-14.8, 15., -29.2, 26.6, r); high = lambda r: ring(-14.8, 8.6, -21.4, 24., r)
    b.loft([(0, low(10.5)), (40, low(.4))], wall, None); b.loft([(40, high(.3)), (137, high(8.))], wall, None); b.prism(circle(12.6, 24.2, 4.6, 14), 6.2, 6.9, steel, steel, steel); return b


def starrett_lehigh():
    """Cory & Cory with Matsui, 1931: miles of ribbon windows between bands of brown brick and pale concrete, bent around the corners; a taller brick tower in the middle (landmark report LP-1295)."""
    band = strong('starrett', '715c4b', '1b2224', '5f5951', kind='bands', bay=1.5, floor=3.85, x=(.04, .96), y=(.40, .95), gloss=.7, vary=1., deep=.2); core = strong('starrett core', '7c513f', '1f2628', bay=5.2, floor=3.85, x=(.12, .88), y=(.36, .9), gloss=.6, vary=1., deep=.25)
    return parted('Starrett-Lehigh Building', lambda z, n, c, lo, hi, a, tag, slope: False if a < 3 else None if up(n) or slope else core if -13 < c[0] < 27.5 and abs(c[1]) < 23.3 else band, AREA, change=lambda l: [q for q in same(l) if q[0].area > 60])


def port_authority():
    """Port Authority Bus Terminal, 1950 and 1979: big crossed steel trusses over dark glass along Eighth Avenue and 42nd Street."""
    wall = style('pabt', '8f9a9c', '3d4549', '5f686b', bay=9.6, floor=9.4, kind='net', every=4.7, thick=.085, x=(0, 1), y=(.14, 1), shine=.15, gloss=.7, vary=.3); foot = style('pabt foot', '7c7268', '2f3538', bay=5, floor=6, x=(.08, .92), y=(.06, .72), gloss=.8, night=.12); ramp = look('concrete', 'b0aca2', kind='solid')
    return modelled('Port Authority Bus Terminal', 1083268, lambda z, n, c, lo, hi, a: False if a < 14 and lo > 30 else None if abs(n[2]) > .4 else foot if hi < 7.2 else wall if hi < 45 and a > 40 else ramp, cuts=[7], least=3)


def mony():
    """1740 Broadway, Shreve, Lamb & Harmon, 1950: pale limestone in setbacks; the mast on top told the weather with a star that changed colour."""
    b = modelled('1740 Broadway (MONY Building)', 1024877, plain(limestone())); mast = look('mast', 'b9bec0', kind='solid', shine=.4, night=.3); star = style('mony star', 'f2c14a', kind='solid', night=1.4)
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)): b.beam((sx * 1.7, sy * 1.7, 114.6), (sx * .4, sy * .4, 156), .45, mast)
    for k in range(4): z = 121 + 8.6 * k; w = 1.7 - 1.3 * (z - 114.6) / 41.4; b.box(0, 0, 2 * w + .3, 2 * w + .3, z, z + .4, mast, mast)
    for t in range(0, 180, 45): b.beam((-2.2 * np.cos(np.radians(t)), 0, 157.5 - 2.2 * np.sin(np.radians(t))), (2.2 * np.cos(np.radians(t)), 0, 157.5 + 2.2 * np.sin(np.radians(t))), .5, star, up=(0, 1, 0))
    return b


def eleventh_100():
    """100 Eleventh Avenue, Jean Nouvel, 2010: a curved skin of about 1,700 panes, each its own size and tilt, so that it glitters toward the river; a black brick back with scattered windows."""
    skin = style('nouvel100', '5d6c76', '7f9aaa', '4f5d66', bay=2.1, floor=3.6, x=(.04, .96), y=(.05, .95), shine=.45, gloss=1, vary=1.); back = style('nouvel100 back', '2f3032', '566874', bay=3.6, floor=3.6, x=(.3, .72), y=(.24, .8), gloss=.95, vary=1., deep=.2); return modelled('100 Eleventh Avenue', 1087746, lambda z, n, c, lo, hi, a: None if up(n) else skin if c[1] < -8 or c[0] < -12 and abs(n[1]) < .8 else back)


def hotel_chelsea():
    """Hubert, Pirsson & Co., 1884: red brick with rows of iron balconies, like flowers, across the whole front. Its sign is one of the signs."""
    wall = style('chelsea', '9a5647', '2a2b2c', '8a4c3f', bay=2.35, floor=3.75, x=(.28, .72), y=(.12, .76), gloss=.5, vary=.6, deep=.3); iron = style('chelsea iron', '2b2f30', '3d2b27', bay=.32, floor=1.05, x=(.16, .84), y=(.12, .88), gloss=.1, vary=.1)
    b = modelled('Hotel Chelsea', 1014130, plain(wall))
    for x0, x1 in ((-26, -14.5), (-12.5, -3.6), (2.7, 12.5), (14.5, 26)):
        for k in range(1, 8): z = 7.6 + 4.1 * (k - 1); b.wall((x1, 15.95), (x0, 15.95), z, z + 1.05, iron); b.flat([(x0, 14.9), (x1, 14.9), (x1, 15.95), (x0, 15.95)], z, iron)
    return b


def saint_thomas():
    """Saint Thomas Church, Cram, Goodhue & Ferguson, 1913: French Gothic in pale limestone with one square tower on the corner (1 West 53rd Street). Pointed windows are drawn as tall slits."""
    wall = style('st thomas', 'cfc3aa', '2c2f33', 'b9ac92', bay=4.6, floor=17, x=(.32, .68), y=(.3, .86), deep=.9, gloss=.5, night=.12); tower = style('st thomas tower', 'cfc3aa', '2b2e31', 'b9ac92', bay=3.2, floor=15, x=(.28, .72), y=(.18, .84), deep=1., gloss=.4, night=.2)
    b = modelled('Saint Thomas Church', 1034531, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .3 else tower if c[0] > 25 and c[1] < -2 else wall)
    for x, y in ((26.4, -11.1), (35, -11.1), (35, -3.1), (26.4, -3.1)): b.loft([(45.5, circle(x, y, 1., 4, 45)), (49, circle(x, y, .8, 4, 45)), (53, circle(x, y, .05, 4, 45))], look('pale stone', 'cfc3aa', kind='solid', night=.2))
    return b


# ---- walls that go with many buildings ----

def limestone(): return look('w limestone', 'd3c9b4', '2f3437', 'a79f8d', bay=2.6, floor=3.7, x=(.28, .72), y=(.24, .86), deep=.35, gloss=.6, vary=.5)
def rock(): return look('rock', 'd0c4aa', '272b2e', '8c8576', twin=True, bay=2.75, floor=3.75, x=(.3, .7), y=(.3, .95), gloss=.6, deep=.4)
def buff(): return look('w buff', 'c9b795', '2d3032', 'ab9a7b', bay=2.4, floor=3.6, x=(.26, .74), y=(.26, .82), every=3, thick=.18, deep=.32, gloss=.55, vary=.6)
def tan(): return look('w tan', 'b9a07f', '2d3032', '9c866a', bay=2.7, floor=3.15, x=(.28, .72), y=(.24, .78), deep=.28, gloss=.55, vary=.6)
def grey(): return look('w grey', 'bdb6a8', '2d3032', '9b9588', bay=2.5, floor=3.7, x=(.24, .76), y=(.28, .82), every=2, thick=.14, deep=.32, gloss=.55, vary=.6)
def red(): return look('w red', '9c6450', '2c2e30', '8d5947', bay=2.9, floor=2.85, x=(.24, .76), y=(.28, .82), deep=.25, gloss=.6, vary=.7)
def foot(): return look('w foot', 'c6bca9', '34383b', bay=4.6, floor=6.2, x=(.18, .82), y=(.05, .8), deep=.6, gloss=.7, night=.08)
def glassy(name, wall, glass, sill=None, bay=1.52, floor=4., **k): return look(name, wall, glass, sill, **{**dict(bay=bay, floor=floor, x=(.05, .95), y=(.2, .96), shine=.4, gloss=1, vary=.3), **k})


ROWS = [   # title, building number, wall, and for some: up to which height the ground floors have their own
    # Rockefeller Center: grey-buff Indiana limestone in tall stripes, dark metal between the windows (landmark report LP-1446)
    ('International Building (630 Fifth Avenue)', 1083860, rock), ('1270 Avenue of the Americas', 1083861, rock), ('One Rockefeller Plaza', 1077286, rock), ('10 Rockefeller Plaza', 1077284, rock), ('1230 Avenue of the Americas', 1077287, rock), ('75 Rockefeller Plaza', 1034512, rock), ('600 Fifth Avenue', 1034506, rock),
    ('Radio City Music Hall', 1083862, lambda: look('radio city', 'd0c4aa', '2b2e30', 'c3b69b', twin=True, bay=4.6, floor=6.4, x=(.38, .62), y=(.2, .74), deep=.35, gloss=.5, vary=.3), 9),
    # towers of the twenties and thirties, right in the city's model with all their setbacks
    ('Navarre Building (512 Seventh Avenue)', 1014460, lambda: masonry('tan loft'), 13), ('Bricken Casino Building (1410 Broadway)', 1015274, buff, 13), ('1400 Broadway', 1015266, lambda: masonry('tan loft a'), 13), ('1450 Broadway (Continental Building)', 1022568, lambda: masonry('grey loft'), 13), ('10 Times Square (Bricken Textile Building)', 1022569, lambda: masonry('greybrown loft'), 13), ('PENN 11', 1015175, lambda: masonry('tan loft b'), 13),
    ('Park Central Hotel', 1024878, tan, 13), ('New York Athletic Club', 1023750, tan, 13), ('Ritz-Carlton Central Park (St. Moritz)', 1035256, tan, 13), ('Warwick Hotel', 1034786, tan, 13), ('Trump Parc (Barbizon-Plaza)', 1069595, tan, 13), ('Row NYC (Hotel Lincoln)', 1024711, tan, 13), ('Fisk Building', 1024899, grey, 13),
    ('Peninsula New York (Gotham Hotel)', 1034801, limestone, 13), ('University Club', 1034800, lambda: look('university club', 'd6c7b4', '2b2d2f', bay=4.6, floor=13.5, x=(.3, .7), y=(.16, .62), deep=.9, gloss=.5, night=.12)),
    ('Knickerbocker Hotel', 1022579, lambda: look('knickerbocker', 'ab7a66', '2c2e30', 'c4b59c', bay=2.7, floor=3.8, x=(.27, .73), y=(.2, .8), deep=.35, gloss=.55), 12, lambda: look('green copper', '7d9a8b', '2f3836', bay=4.6, floor=5, x=(.34, .66), y=(.15, .7), deep=.3)), ('Candler Building', 1024663, lambda: look('candler', 'e4ddca', '2c2f31', 'd2cab5', bay=2.2, floor=3.8, x=(.24, .76), y=(.24, .82), deep=.35, gloss=.6), 14),
    # brick and stone after the war
    ('Manhattan Plaza, east tower', 1083745, red), ('Manhattan Plaza, west tower', 1083746, red),
    ('Park Lane Hotel', 1035251, lambda: look('park lane', 'cfc7b3', '363c40', bay=2.6, floor=3.1, x=(.24, .76), y=(.2, .84), deep=.3, gloss=.7)), ('1411 Broadway', 1015275, lambda: look('b1411', 'b7a288', '2c3033', '6f6353', bay=1.6, floor=3.8, x=(.36, .96), y=(.28, .97), deep=.4, gloss=.7)),
    ('1133 Avenue of the Americas', 1080824, lambda: look('six1133', 'c9c2b1', '2f363b', '8f897c', bay=2.9, floor=3.8, x=(.42, .98), y=(.26, .96), deep=.7, gloss=.8)),
    ('1285 Avenue of the Americas', 1023158, lambda: look('six1285', 'aeb5b2', '3b4a51', '8a9391', bay=1.5, floor=3.8, x=(.16, .92), y=(.32, .96), shine=.2, gloss=.85)), ('1325 Avenue of the Americas', 1076175, lambda: look('six1325', 'aaaaa2', '46535a', bay=1.6, floor=3.9, x=(.18, .84), y=(.26, .84), shine=.1, deep=.2, gloss=.9)),
    ('650 Fifth Avenue', 1034517, lambda: look('fifth650', 'c5a794', '30363a', bay=1.6, floor=3.8, x=(.2, .84), y=(.28, .86), shine=.1, deep=.25, gloss=.85)), ('810 Seventh Avenue', 1024828, lambda: look('b810', '8f7a63', '2b2f32', bay=1.6, floor=3.8, x=(.22, .86), y=(.3, .92), deep=.25, gloss=.8)),
    ('The Epic', 1087535, lambda: look('epic', 'dccfb4', '5b6d76', bay=3.1, floor=2.95, x=(.16, .84), y=(.22, .88), gloss=.9, vary=.7)), ('Symphony House', 1070014, lambda: look('symphony', 'c9ae90', '3a4247', bay=3, floor=2.95, x=(.2, .8), y=(.24, .84), gloss=.8, vary=.6)), ('One Columbus Place', 1085140, lambda: look('columbus place', 'a88373', '39424a', 'c0ae8a', bay=3, floor=2.85, x=(.18, .82), y=(.24, .84), gloss=.8, vary=.6)), ('The Sheffield', 1025450, lambda: look('sheffield', '9c8471', '343b40', bay=3.1, floor=2.85, kind='bands', x=(.08, .92), y=(.4, .9), gloss=.8, vary=.7)),
    ('Ritz Plaza', 1076194, lambda: look('ritz plaza', 'd6c8ae', '465058', bay=3, floor=2.85, x=(.2, .8), y=(.26, .84), gloss=.8, vary=.6)), ('The Biltmore', 1086225, lambda: look('biltmore', 'c9bea4', '4c5a62', bay=2.9, floor=2.95, x=(.14, .86), y=(.24, .88), gloss=.85, vary=.6)),
    ('Sheraton New York (Americana)', 1023159, lambda: look('americana', 'd9d1bd', '3f484d', kind='bands', bay=2, floor=2.75, x=(.05, .95), y=(.42, .92), gloss=.75, vary=.8)),
    # dark towers
    ('Paramount Plaza (1633 Broadway)', 1024812, lambda: look('b1633', '2f3133', '2b3137', '26282a', bay=1.55, floor=3.85, x=(.2, .94), y=(.28, .97), shine=.2, gloss=.9, vary=.35)), ('1155 Avenue of the Americas', 1022631, lambda: look('six1155', '252729', '38444c', bay=1.6, floor=3.85, x=(.18, .82), y=(.26, .84), shine=.4, gloss=1, vary=.35)),
    ('1166 Avenue of the Americas', 1071414, lambda: look('six1166', '45484a', '323c43', '393d40', bay=1.52, floor=3.9, x=(.06, .94), y=(.34, .97), shine=.3, gloss=1, vary=.3)), ('888 Seventh Avenue', 1024895, lambda: strong('b888', '1d2227', '2c4145', '1a1e23', bay=1.55, floor=3.8, kind='bands', x=(.04, .96), y=(.5, .92), shine=.05, gloss=.45, vary=1.)),
    ('Millennium Broadway (Hotel Macklowe)', 1085016, lambda: look('macklowe', '26282b', '2f373d', '2a2d30', bay=1.6, floor=3.1, x=(.06, .94), y=(.22, .95), shine=.5, gloss=1, vary=.25)),
    # glass towers
    ('1095 Avenue of the Americas (Salesforce Tower)', 1087119, lambda: glassy('six1095', '97b5a8', '638678', '82a294')), ('745 Seventh Avenue', 1084667, lambda: glassy('b745', 'b4bcbc', '5f7780', kind='bands', y=(.36, .97))), ('250 West 55th Street', 1089439, lambda: glassy('w250', 'b4bfc5', '6f8d9c', '93a6af', y=(.16, .98), shine=.55)),
    ('1717 Broadway', 1024849, lambda: glassy('b1717', '6f8394', '47627a', '5d7387', floor=3.05, vary=.5)), ('International Gem Tower', 1034346, lambda: glassy('gem', 'c3c8ca', '6e818b', 'a9b0b3', bay=3.05, floor=4.1, x=(.1, .9), y=(.12, .92), vary=1., shine=.6)),
    ('Orion', 1087264, lambda: glassy('orion', '9fb8b6', '64868c', '86a3a4', floor=3., vary=.5)), ('MiMA', 1088437, lambda: glassy('mima', '4f6b77', '35525f', '435d69', floor=3., vary=.5)), ('Central Park Place', 1076205, lambda: glassy('park place', 'afbbaa', '56685f', kind='bands', floor=3.1, y=(.34, .94), vary=.5)),
    ('Museum Tower', 1034537, lambda: glassy('museum tower', '8d8f86', '3e4a50', '7c7f78', floor=3.15, y=(.3, .96), vary=.6, shine=.25)), ('The Continental', 1088533, lambda: glassy('continental', '9db2bc', '5a7a8c', '7f98a5', floor=2.95, vary=.6)),
    ('Eventi and Beatrice (835 Sixth Avenue)', 1015146, lambda: glassy('eventi', 'c9ccca', '5b727e', bay=2.9, floor=3.1, x=(.1, .9), y=(.2, .92), vary=.6)), ('Atelier', 1087539, lambda: glassy('atelier', '7f929d', '4a6373', '677d8a', floor=2.95, vary=.5)), ('The Link', 1087538, lambda: glassy('link', '8fa3ac', '536d7b', floor=3., vary=.5)),
    ('Cassa', 1034238, lambda: look('cassa', 'd9dbda', '46545d', bay=2.7, floor=3.15, x=(.14, .8), y=(.22, .8), shine=.15, gloss=.95, vary=1., deep=.2)), ('1675 Broadway', 1076199, lambda: look('b1675', '96907f', '39434a', bay=1.6, floor=3.9, x=(.2, .84), y=(.26, .86), deep=.2, gloss=.85)),
    ('785 Eighth Avenue', 1087980, lambda: glassy('b785', '819a9e', '4f6b72', floor=3., vary=.5)), ('The Helena', 1081009, lambda: glassy('helena', 'a9bcc2', '5b7985', kind='bands', floor=2.9, y=(.34, .94), vary=.6)),
]


def tower(title, bin_, wall, low=0, slope=None):
    w = wall(); f = foot() if low else None; roof = slope and slope(); return modelled(title, bin_, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .95 or not roof and abs(n[2]) > .6 else roof if roof and abs(n[2]) > .12 else f if low and hi < low + .2 else w, cuts=[low] if low else [], least=1.5)


def stevens():
    """1185 Avenue of the Americas, Emery Roth & Sons, 1970: black glass behind white marble piers that stand a metre out from the wall and run from the sidewalk to the top."""
    glass = style('stevens', '2c2f31', '2a3137', '232628', bay=1.55, floor=3.85, x=(.1, .96), y=(.3, .97), shine=.25, gloss=.95, vary=.35); pier = look('white marble', 'dedacf', kind='solid', shine=.06)
    return parted('Stevens Tower', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else glass if tag == '#000000' else pier, AREA, title='1185 Avenue of the Americas (Stevens Tower)')


def baccarat():
    """Baccarat Hotel, SOM, 2014: clear glass to the north and south between two tall blades of folded black aluminium (som.com)."""
    glass = style('baccarat', 'a9b7bd', '64808e', '8fa1a9', bay=1.52, floor=3.45, x=(.03, .97), y=(.14, .98), shine=.55, gloss=1, vary=.25); black = style('baccarat black', '2a2c2e', '1d1f21', bay=1.5, floor=3.45, x=(.46, .54), y=(0, 1), shine=.45, gloss=.5); podium = style('baccarat foot', 'd9e2e6', 'a9bcc6', bay=.6, floor=17, x=(.2, .95), y=(0, 1), shine=.6, gloss=1, vary=1., night=1.)
    return modelled('Baccarat Hotel & Residences', 1089376, lambda z, n, c, lo, hi, a: None if up(n) else podium if hi < 17.3 else black if abs(n[0]) > .7 else glass, cuts=[17])


def virgin_hotel():
    """Virgin Hotel, 1225 Broadway, 2022: glass and glazed panels in light and dark blue, scattered like pixels (architect's description)."""
    wall = style('virgin', '8ba4b8', '47627c', '6b859c', bay=1.6, floor=3.35, x=(.03, .97), y=(.05, .97), shine=.4, gloss=1, vary=1.); base = look('dark foot', '3c4246', '38444b', bay=4.5, floor=5, x=(.05, .95), y=(.08, .9), gloss=.9, night=.08); return parted('Virgin Hotel', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else base if hi < 11 else wall, AREA)


def penn_2():
    """PENN 2, 1968, reclad by MdeAS in 2023: pale grey glass, and along Seventh Avenue a long glass box held up over the sidewalk."""
    wall = style('penn2', 'a9b5b9', '67777f', '8b989d', bay=1.52, floor=3.9, x=(.06, .94), y=(.2, .95), shine=.4, gloss=.94, vary=.6); under = look('pale stone', 'cfc3aa', kind='solid', night=.2)
    b = parted('PENN 2', lambda z, n, c, lo, hi, a, tag, slope: (under if tag == 'under' else None) if up(n) else wall, AREA, change=same)
    for y in range(-60, 61, 15): b.beam((37.5, y, 0), (37.5, y, 15), 1.3, under)
    # the terrace over Seventh Avenue: pale slabs, planks and beds, about where the city's aerial photo of 2024 has them
    slab, plank, green = look('penn2 slab', 'a39e94', kind='solid'), look('penn2 plank', '7d6148', kind='solid'), look('penn2 beds', '59603f', kind='solid'); b.faces = [(NAMES[slab], p) if not s and np.ptp(p[:, 2]) < .3 and abs(p[0, 2] - 28) < .5 else (s, p) for s, p in b.faces]
    for k, y in enumerate(range(-52, 56, 9)):
        b.flat(rect(30 - k % 2 * 4, y, 7, 6.5), 28.12, plank); b.box(18 + k % 3 * 5, y + 4, 6, 3.4, 28, 28.9, green, green)
    return b


def eugene():
    """The Eugene, SLCE, 2017: mirrored glass that leans in and out very slightly, on the same platform as Manhattan West."""
    return parted('The Eugene', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else glassy('eugene', 'a3b1b7', '6a808b', '8b9ba3', floor=3.3, vary=.6), AREA)


def siza():
    """611 West 56th Street, Alvaro Siza, 2022: smooth white limestone in large blank areas, windows drawn to the corners, and a stone screen 53 feet high around the roof (world-architects.com)."""
    wall = style('siza', 'e2ddd1', '3c454b', bay=3.2, floor=3.6, x=(.3, .74), y=(.2, .8), deep=.35, gloss=.8, vary=.4); blank = style('siza blank', 'e2ddd1', 'cfc9bb', bay=3.2, floor=1.8, x=(.49, .51), y=(0, 1), gloss=.1); return parted('611 West 56th Street', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else blank if n[1] > .8 and a > 300 else wall, AREA, change=same)


def silver_towers():
    """Silver Towers, Costas Kondylis, 2009: a pair of towers in silver mirrored glass, their corners cut into upright folds that end at different heights."""
    wall = style('silver', 'b0b8b1', '7d8f94', '97a29f', bay=1.55, floor=3.05, x=(.05, .95), y=(.18, .96), shine=.6, gloss=1, vary=.4); base = look('dark foot', '3c4246', '38444b', bay=4.5, floor=5, x=(.05, .95), y=(.08, .9), gloss=.9, night=.08)
    return parted('Silver Towers', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else base if hi < 26 else wall, AREA, change=lambda l: [q for q in same(l) if q[0].area < 3000], least=4)


# ---- low, but known to everybody ----

def column(b, x, y, low, high, r, look, n=8):
    """A round column with a square block above and below."""
    b.prism(circle(x, y, r, n), low + .5, high - .7, look, False); b.box(x, y, 2.5 * r, 2.5 * r, low, low + .5, look, look); b.box(x, y, 2.7 * r, 2.7 * r, high - .7, high, look, look)


def arch(b, x, y, half, low, spring, look):
    """A dark opening with a round top on a wall that faces east."""
    a = np.linspace(0, np.pi, 9); b.face([(x, y - half, low), (x, y + half, low), *[(x, y + half * np.cos(t), spring + half * np.sin(t)) for t in a]], look)


def low_roofs(b, brown):
    """The library's roofs below the reading room: sloping edges of brown metal behind the parapet, grey sheets inside them, small hipped roofs over the entrance hall and in the southeast. Plan by eye from the city's photos of 2018 and 2024, ridges from the laser scan of 2017 (within half a metre); slopes between them, hatches, green boxes and the cooler with its two fans are simplified. x and y as in site/js/famous-fifth.js, which leaves these roofs to us (`tops` in famous-list.js); what stands on them tapers a little, because upright walls would step aside there."""
    lead = style('nypl lead', '9a9487', '837e74', twin=True, bay=2.4, floor=40, x=(0, .06), y=(0, 1), shine=.31, gloss=.15, vary=.1, night=0); green = style('nypl hatch', '6f9488', twin=True, kind='solid', night=0); box_ = style('nypl hatch brown', '766350', twin=True, kind='solid', shine=.31, night=0); dark = style('nypl skylight', '33352f', twin=True, kind='solid', shine=.31, night=.1)
    keep = []; ring = lambda z: abs(z - 26.1) < .06
    for s, p in b.faces:
        lo, hi = p[:, 2].min(), p[:, 2].max(); x, y = (p[:, :2] @ b.R.T).mean(0)
        if lo > 23 and (ring(hi) or hi < 29.4 and lo > 24.1 and not (3 < x < 9 and -36 < y < -30)) and hi < 29.4: continue   # all but the little house on the southern court's roof
        if ring(lo): p = np.c_[p[:, :2], np.where(ring(p[:, 2]), 23.9, p[:, 2])]
        keep.append((s, p))
    b.faces = keep
    def up(look, *l):
        q = np.array([(x + 1.77, y - .5, z) for x, y, z in l]); n = np.cross(q - q[0], np.roll(q - q[0], -1, 0)).sum(0); b.face(q if n[2] > 0 else q[::-1], look)
    def hatch(x, y, w, d, z0, z1, look, top=None): b.loft([(z0, rect(x + 1.77, y - .5, w, d)), (z1, rect(x + 1.77, y - .5, w * .93, d * .93))], look, top or look)
    def hip(x0, y0, x1, y1, z0, z1):
        k = (x1 - x0) / 2; r, s = (x0 + k, y0 + k, z1), (x0 + k, y1 - k, z1); up(brown, (x0, y0, z0), (x1, y0, z0), r); up(brown, (x1, y1, z0), (x0, y1, z0), s); up(brown, (x1, y0, z0), (x1, y1, z0), s, r); up(brown, (x0, y1, z0), (x0, y0, z0), r, s)
    E, X, I, low, top, flat = 36.2, 28.6, 20.2, 23.1, 25.9, 24.2
    for out, r, inn, end, wall, x0, xw, xi, zi, court in ((57.3, 50.5, 45.3, 46.35, 19.1, -45.1, -38.6, -41.76, 24.54, [(-15.4, 45.3), (I, 45.3), (I, 19.1), (8.25, 19.1), (8.25, 37.55), (-15.4, 37.55)]), (-60.6, -53.3, -48.35, -50.03, -22.6, -44.66, -38.2, -40.79, 24.777, [(-15.4, -48.35), (I, -48.35), (I, -22.6), (8.45, -22.6), (8.45, -40.8), (-15.4, -40.8)])):
        up(brown, (x0, end, low), (x0, out, low), (xw, r, top), (xi, end, zi)); up(brown, (x0, out, low), (E, out, low), (X, r, top), (xw, r, top)); up(brown, (E, out, low), (E, wall, low), (X, wall, top), (X, r, top))
        up(lead, (xw, r, top), (X, r, top), (I, inn, flat), (-15.4, inn, flat), (-15.4, end, zi), (xi, end, zi)); up(lead, (X, r, top), (X, wall, top), (I, wall, flat), (I, inn, flat)); up(lead, *[(x, y, flat) for x, y in court])
    up(lead, *[(x, y, 27.4) for x, y in ((7.8, -22.6), (36.75, -22.6), (36.75, -15.75), (42.1, -15.75), (42.1, 12.95), (36.75, 12.95), (36.75, 19.1), (7.8, 19.1))])
    hip(22.8, -20.7, 34.7, 17.65, 27.42, 29.3); hip(10.6, -48.6, 25.2, -23.6, 27.1, 29.5)
    for x, y in ((38.6, 7.3), (38.6, -1.4), (38.6, -10.2)): hatch(x, y, 3, 3.8, 27.4, 28.2, box_)
    for x, y in ((-10.8, 46.5), (1.9, 46.5), (12.5, 46.5), (11.4, 36)): hatch(x, y, 2.2, 2.2, 24.2, 25.7, box_)
    hatch(4.1, 41.4, 7.4, 3.6, 24.2, 25.2, lead, dark)
    for x, y in ((23.1, 48.1), (26.2, 45), (25, 32.6), (25, 26.3), (-27.4, -52.4), (-2.5, -52.3), (22.4, -52.7)): hatch(x, y, 1.3, 1.3, 24.6, 26.4, green)
    hatch(1.3, -44.8, 15.5, 5.4, 24.2, 26.6, lead)
    for x in (-2.5, 4.8): b.flat(circle(x + 1.77, -45.3, 1.8, 10), 26.75, dark); b.flat(circle(x + 1.77, -45.3, .45, 6), 26.8, lead)


def public_library():
    """The New York Public Library, Carrere & Hastings, 1911: white marble; on Fifth Avenue a porch with three great arches between coupled Corinthian columns, five arched windows and columns on either side, and a small temple front at each end; toward Bryant Park tall narrow windows for the book stacks (landmark reports LP-0246 and LP-0880)."""
    c = 'e0dbcf'; wall = style('nypl', c, '33383b', twin=True, sill='d3cdbf', bay=5.4, floor=21, x=(.3, .7), y=(.26, .72), deep=.8, gloss=.6, vary=.3, night=.12); marble = style('nypl marble', c, twin=True, kind='solid', night=.15); dark = style('nypl arch', '4a4640', twin=True, kind='solid', night=.35); roof = style('nypl roof', '86705a', '5f4e3f', twin=True, bay=1.15, floor=40, x=(0, .16), y=(0, 1), shine=.31, gloss=.02, vary=.05); hall = style('nypl reading room', '4a4a46', twin=True, kind='solid', night=.3); stacks = style('nypl stacks', c, '33383b', twin=True, bay=3.1, floor=29, x=(.3, .7), y=(.14, .84), deep=.8, gloss=.6, vary=.2, night=.12)
    b = parted('New York Public Library', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else stacks if c[0] < -41 and a > 900 else marble if c[0] > 36 else wall, 'measured', change=lambda l: [q for q in same(l) if q[0].area > 4]); b.faces = [(s, p) for s, p in b.faces if p[:, 2].max() < 35.6 and p[:, 2].min() < 35.2]   # the city's model has the hipped roofs as steps; they are drawn as slopes below, to the same height
    f = 43.4; m = -2.3; held = len(b.faces)
    b.box(f + 1.2, m, 3.6, 34, 0, 3.6, marble, marble); b.box(f + 1.2, m, 3.4, 33, 16.6, 20, marble, marble); b.box(f - 1.2, m, 5.6, 31, 20, 24.4, marble, False); b.box(f + 4.2, m, 3, 26, 0, 1.8, marble, marble)
    for k in (-1, 0, 1): arch(b, f + .1, m + 9.6 * k, 2.9, 3.7, 11.6, dark)
    for y in (-14.4, -5.6, -4., 4., 5.6, 14.4): column(b, f + 1.6, m + y, 3.6, 16.6, .72, marble)
    for s, y0 in ((1, 21.), (-1, -25.6)):
        for k in range(5): arch(b, 37.5, y0 + s * (2.3 + 4.5 * k), 1.35, 4.6, 12.4, dark)
        for k in range(6): b.prism(circle(37.9, y0 + s * (.05 + 4.5 * k), .5, 6), 3.6, 17.6, marble, False)
    for y in (50.2, -50.8):
        b.box(37.6, y, 1.4, 12.4, 0, 17.6, marble, marble); b.prism([(36.9, y - 6.6), (39.2, y - 6.6), (39.2, y + 6.6), (36.9, y + 6.6)], 17.6, 19.4, marble, marble); b.face([(39.2, y - 6.6, 19.4), (39.2, y + 6.6, 19.4), (39.2, y, 22.6)], marble)
        for s in (-1, 1): b.face([(39.2, y + 6.6 * s, 19.4), (39.2, y, 22.6), (34, y, 22.6), (34, y + 6.6 * s, 19.4)], roof)
        for k in (-4.8, -1.6, 1.6, 4.8): column(b, 39., y + k, 2.6, 17.6, .55, marble, 6)
    b.faces[held:] = [(look, np.c_[p[:, :2], np.interp(p[:, 2], [0, 3.6, 16.6, 20, 24.4], [0, 5.6, 17.8, 21, 27.39])]) for look, p in b.faces[held:]]   # porch and columns were drawn for a lower body than the one the city measured (parts-measured.json, which site/js/famous-fifth.js stands on)
    b.loft([(35.44, [(-44.1, -50.5), (-13.8, -50.5), (-13.8, 45.9), (-44.1, 45.9)]), (39.7, [(-28.95, -35.4), (-28.95, -35.4), (-28.95, 30.8), (-28.95, 30.8)])], roof)   # over the reading room; above 35.38 m these stay when the model of famous-fifth.js stands here
    x0, x1, s, r, n = -29, 24.6, -17.5, -2.1, 13.2; b.face([(x0, s, 35.44), (x1, s, 35.44), (x1, r, 39.2), (x0, r, 39.2)], roof); b.face([(x1, n, 35.44), (x0, n, 35.44), (x0, r, 39.2), (x1, r, 39.2)], roof); b.face([(x1, s, 35.4), (x1, n, 35.4), (x1, r, 39.2)], marble); b.face([(x1, s, 27.4), (x1, n, 27.4), (x1, n, 35.4), (x1, s, 35.4)], marble)
    low_roofs(b, roof)
    for y in (31.3, 22.9, 14.6, -19.2, -27.5, -35.9): arch(b, -14.02, y, 2.05, 22.1, 26.2, hall)   # the reading room looks into the courts through the same great windows as towards the park
    for x in (-10.4, -2.7, 5): b.wall((x + 1.4, 12.72), (x - 1.4, 12.72), 26.5, 31.5, hall); b.wall((x - 1.4, -17.02), (x + 1.4, -17.02), 26.5, 31.5, hall)   # made up
    return b


def farley():
    """The James A. Farley Building, once the General Post Office, McKim, Mead & White, 1913, now with Moynihan Train Hall inside: a row of twenty Corinthian columns, 53 feet high, above a flight of steps on Eighth Avenue (landmark report LP-0232)."""
    c = 'd6ccb9'; wall = style('farley', c, '3a3e40', 'c9bea9', bay=5.6, floor=25, x=(.3, .7), y=(.2, .74), deep=.8, gloss=.6, vary=.3, night=.1); stone = style('farley stone', c, kind='solid', night=.12); dark = style('farley porch', '8d8473', '33363a', bay=4.55, floor=17, x=(.24, .76), y=(.04, .62), deep=.4, gloss=.5, night=.35)
    low = lambda l: [(q[0], q[1], *((18., 18., '') if q[4] == 'dome' else (q[2], q[2], '')), None, False, 'a', 'a') for q in l if q[0].area > 100 and q[4] != 'skillion']
    b = parted('Farley Building', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else wall if a > 60 and lo < 20 else stone, AREA, change=low, least=3, title='James A. Farley Building (Moynihan Train Hall)')
    x = 114.7; b.face([(x, -44, 4.4), (x, 45, 4.4), (x, 45, 21), (x, -44, 21)], dark); b.box(x + 2, .5, 4, 91, 20.6, 26.6, stone, stone)
    for k in range(4): b.box(x + 6 - 1.3 * k, .5, 12 - 2.6 * k, 90, 1.1 * k, 1.1 * k + 1.1, stone, stone)
    for k in range(20): b.prism(circle(x + 2.2, -42.3 + 4.505 * k, .78, 6), 4.4, 20.6, stone, False)
    glass = style('moynihan glass', '565b5b', kind='solid'); truss = style('moynihan truss', '8e9391', kind='solid')   # where the glass roofs lie: the city's aerial photo of 2024; their curve and height by eye (the hall is 92 feet high)
    pillow(b, 38.2, 84.6, -34, 34, 21, 7.4, 4, glass, truss); pillow(b, -7, 11.2, -13, 44.6, 20, 7, 1, glass, truss, long=False); pillow(b, -80.2, -44.8, -7.2, 7, 36.2, 1.4, 1, glass, truss)
    # the roofs as rebuilt by 2021: a white skin and machines on the western half, dark metal slopes round the hall, terraces with beds along the edge; places from the same photo, heights of the machines by eye
    skin, metal, grey, slab, bed = (look(n, c, kind='solid') for n, c in (('moynihan skin', 'b4b1a6'), ('moynihan metal', '4c4a4d'), ('moynihan machines', '8b8d8b'), ('moynihan slabs', '8e8778'), ('moynihan beds', '635844')))
    b.faces = [(NAMES[skin if z in (31., 38.5, 32., 36.5) else slab], p) if not s and np.ptp(p[:, 2]) < .3 and (z := round(float(p[0, 2]), 1)) in (27., 31., 32., 36.5, 38.5) else (s, p) for s, p in b.faces]
    b.loft([(28.2, [(18.9, -43.9), (101.6, -43.9), (101.6, 43.9), (18.9, 43.9)]), (32.05, [(23.7, -39.4), (97.4, -39.4), (97.4, 39.6), (23.7, 39.6)])], metal)
    for y0, y1 in ((-39.4, -34.9), (34.9, 39.6)): b.flat([(37.8, y0), (89.2, y0), (89.2, y1), (37.8, y1)], 32.05, metal)
    for x, y, w, d, h in ((-88, 31, 9, 7, 3.5), (-74, 31, 8, 9, 3), (-62, 28, 12, 5, 2.5), (-52, 33, 10, 8, 3.5), (-37, 27, 12, 11, 4), (-24, 28, 5, 14, 3), (-87, -32, 16, 6, 3), (-71, -25, 8, 7, 2.5), (-50, -28, 14, 6, 3.5), (-60, -33, 9, 5, 2.5), (-17, -34, 12, 8, 3)): b.box(x, y, w, d, 31, 31 + h, grey, grey)
    b.prism([(-41, -14), (-28.5, -14), (-28.5, 19), (-41, 19)], 38.4, 41.5, grey, False)
    for k in range(7):
        b.box(-88 + 13 * k, 50.2, 8, 4.5, 27, 27.7, bed, bed); b.box(-88 + 13 * k, -51, 7, 4.2, 27, 27.7, bed, bed)
        if k < 4: b.box(45 + 13.5 * k, 50.5, 8, 4.5, 27, 27.7, bed, bed); b.box(45 + 13.5 * k, -50.5, 8, 4.5, 27, 27.7, bed, bed)
        if k < 6: b.box(-107.5, -36 + 14 * k, 4.6, 9, 27, 27.7, bed, bed)
    return b


def pillow(b, x0, x1, y0, y1, z, rise, vaults, glass, truss, long=True):
    """Vaults of glass side by side, higher in the middle than at their ends, with a steel arch between two."""
    u = np.array((0, .12, .3, .5, .7, .88, 1.)); v = np.array((0, .22, .5, .78, 1.)); h = lambda s, t: z + rise * (1 - (2 * s - 1) ** 2) ** .7 * (.62 + .38 * (1 - (2 * t - 1) ** 2)); wide = ((y1 - y0) if long else (x1 - x0)) / vaults
    def at(s, t, k): a, c = (x0 + (x1 - x0) * s, y0 + (k + t) * wide) if long else (x0 + (k + t) * wide, y0 + (y1 - y0) * s); return (a, c, h(s, t))
    for k in range(vaults):
        for s0, s1 in zip(u, u[1:]):
            for t0, t1 in zip(v, v[1:]):
                q = [at(s0, t0, k), at(s1, t0, k), at(s1, t1, k), at(s0, t1, k)]; q = q if long else q[::-1]; b.face(q[:3], glass); b.face([q[0], q[2], q[3]], glass)
        if k:
            for s0, s1 in zip(u, u[1:]): p, q = at(s0, 0, k), at(s1, 0, k); b.face([(p[0], p[1] - .45, p[2] + .25), (q[0], q[1] - .45, q[2] + .25), (q[0], q[1] + .45, q[2] + .25), (p[0], p[1] + .45, p[2] + .25)], truss)


def javits():
    """The Jacob K. Javits Convention Center, James Ingo Freed of I. M. Pei & Partners, 1986, new glass in 2013: a crystal palace of steel tubes and glass in squares of ten feet, stepped and with cut-off corners. The hall added in the north in 2021 is not drawn."""
    glass = style('javits', '8d999d', '53666f', '77848a', bay=3.05, floor=3.05, x=(.05, .95), y=(.05, .95), shine=.45, gloss=1, vary=.35, night=.12); return modelled('Jacob K. Javits Convention Center', 1067973, lambda z, n, c, lo, hi, a: None if up(n) else glass, least=3)


def shed():
    """The Shed, Diller Scofidio + Renfro with Rockwell, 2019: a hall on wheels, 120 feet high, of slanting steel lattice filled with cushions of clear plastic, open toward the plaza."""
    skin = style('shed', '8e979c', 'cfd6d9', 'aab3b7', bay=11, floor=12.4, kind='net', every=40, thick=.075, x=(0, 1), y=(0, 1), shine=.15, gloss=.35, vary=.25, night=.35); b = Building('The Shed', -4453., 2577.7, GRID); e = 3.4
    ring = lambda k: [(-6.4 + k, -13.4 + k), (41.6 - k, -13.4 + k), (41.6 - k, 30.6 - k), (-6.4 + k, 30.6 - k)]; b.loft([(0, ring(0)), (37 - e, ring(0)), (37, ring(e))], skin, skin); return b


def arts_and_design():
    """The Museum of Arts and Design at 2 Columbus Circle, 1964, new skin by Allied Works, 2008: a slim white block whose front bends with the circle, in glazed tiles that shimmer, with narrow slits of glass and a long window for the restaurant near the top. Where the slits run is a guess."""
    c = 'dad9d4'; wall = style('mad', c, '4b5a63', bay=7.4, floor=5.1, x=(0, .8), y=(.44, .56), gloss=.9, vary=.6, night=.12); top = style('mad top', c, '4f626d', kind='bands', bay=2, floor=5.6, x=(.02, .98), y=(.2, .85), gloss=.95); foot = look('dark foot', '3c4246', '38444b', bay=4.5, floor=5, x=(.05, .95), y=(.08, .9), gloss=.9, night=.08)
    return modelled('Museum of Arts and Design (2 Columbus Circle)', 1024910, lambda z, n, c, lo, hi, a: None if up(n) else foot if hi < 5.7 else top if 36 < z < 43 else wall, cuts=[5.6, 36.6, 42.2])


def city_center():
    """New York City Center, built as the Mecca Temple, H. P. Knowles, 1924: a great cube of tawny sandstone with one shallow pointed arch across it and hardly a window, under a wide tiled dome (landmark report LP-1234). Its height is from the map."""
    wall = style('city center', 'c4a985', '3a3532', bay=6.4, floor=10.5, x=(.44, .56), y=(.3, .62), deep=.6, gloss=.4, night=.12); tile = style('city center dome', '9a6b50', kind='solid', shine=.05, night=.12); b = Building('New York City Center', -2484.1, 3772.2, GRID)
    b.prism([(18.4, 15.3), (22.8, 15.4), (22.8, 30.8), (-8.1, 30.7), (-8., -.3), (-22.9, -.3), (-22.8, -30.8), (22.9, -30.6), (22.9, -.8), (18.4, -.8)], 0, 21, wall); x, y = 1.5, -15.7; t = np.linspace(0, 1, 7)
    b.face([(-15.5, -31.1, 0), (18.5, -31.1, 0), *[(1.5 + 17 * np.cos(v * np.pi / 2) ** .8, -31.1, 9.5 + 8.6 * v ** .8) for v in t], *[(1.5 - 17 * np.cos(v * np.pi / 2) ** .8, -31.1, 9.5 + 8.6 * v ** .8) for v in t[-2::-1]]], style('city center arch', 'b0936c', '3a3532', bay=5.6, floor=6.2, x=(.3, .7), y=(.1, .7), deep=.6, gloss=.4, night=.35))
    b.loft([(21, circle(x, y, 14, 24)), (22.5, circle(x, y, 14, 24)), *[(22.5 + 13.5 * np.sin(t), circle(x, y, 13.6 * np.cos(t) + .1, 24)) for t in np.linspace(0, 1.45, 6)]], tile, tile); return b


def rock_twin(name):
    """In the steps and heights of the city's model (parts-measured.json), which the detail in site/js/famous-rockefeller.js is drawn on."""
    return lambda: parted(name, lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else rock(), 'measured', change=same, title=name.replace('Francaise', 'Française'))


def west_28th_520():
    """520 West 28th Street, Zaha Hadid, 2017: eleven floors wrapped in ribbons of brushed steel with round corners; the two halves lie half a floor apart and lock into one another in a zigzag."""
    steel = style('zaha', 'a8a49d', kind='solid', shine=.3); glass = style('zaha glass', '6a7378', '4a5a63', bay=2.6, floor=3.7, x=(.02, .98), y=(.02, .98), shine=.35, gloss=1, vary=.5); b = Building('520 West 28th Street', -4424.8, 2299.7, GRID)
    def plan(y0, y1, k): x0, x1, r = -3.2 - k, 14.9 + k, 4.; return np.concatenate([circle(cx, cy, r, 8, a)[:3] for cx, cy, a in ((x1 - r, y1 + k - r, 0), (x0 + r, y1 + k - r, 90), (x0 + r, y0 - k + r, 180), (x1 - r, y0 - k + r, 270))])
    b.prism(plan(-14.8, 14.8, 0), 0, 40.5, glass); b.prism([(-15, -15.3), (-3.2, -15.3), (-3.2, 15.2), (-15, 15.2)], 0, 6, glass)
    for half, (y0, y1) in enumerate(((-14.8, .2), (.2, 14.8))):
        for k in range(11): z = 3.4 + 3.7 * k + 1.85 * half; z < 41 and b.prism(plan(y0, y1, .55), z, z + 1.15, steel, steel, steel)
    return b

# ---- the next sixty: tall buildings that would otherwise be plain boxes ----

def kept(name): return lambda: name   # a wall that another building above already has
def flats(): return look('w flats', 'b5a084', '363d42', '9f8c74', bay=3., floor=2.9, x=(.2, .8), y=(.26, .82), deep=.25, gloss=.7, vary=.7)


MORE = [   # as ROWS. Outline, steps and height are the city's; colours are volunteers' notes in OpenStreetMap or the map's own reading of aerial photos, and which of the walls above comes closest is a judgement, not a measurement
    ('Hyatt Centric Times Square', 1089796, kept('link')), ('W New York Times Square', 1024742, kept('biltmore'), 15), ('1700 Broadway', 1024836, kept('b1633')), ('Tower 45', 1069581, kept('b810')),
    ('1407 Broadway', 1015265, lambda: look('b1407', '7f8f7e', '2f3b38', '9c4a37', bay=1.5, floor=3.65, kind='bands', x=(.09, .93), y=(.36, .88), deep=.15, gloss=.7, vary=.6)),   # Ely Jacques Kahn, 1950: bands of green brick, dark green windows in vermilion frames (hdc.org)
    ('The Platinum', 1024736, kept('atelier')), ('135 West 52nd Street', 1023160, kept('cassa')), ('Chelsea Stratus', 1087767, kept('orion')), ('1250 Broadway', 1015805, kept('six1166')),
    ('Atlas New York', 1085979, kept('biltmore'), 12), ('The Victory', 1087341, kept('b1675')), ('260 West 54th Street', 1024832, kept('biltmore'), 12), ('The Colonnade', 1026058, flats, 7), ('234 West 42nd Street', 1024665, kept('six1325')),
    ('505 West 37th Street', 1088724, kept('continental')), ('5 Bryant Park', 1022565, kept('b1675')), ('Ivy Tower', 1085966, kept('symphony'), 9), ('Riverbank West', 1026911, kept('columbus place'), 10), ('40 West 57th Street', 1035057, kept('six1166')),
    ('1370 Avenue of the Americas', 1034855, kept('b1633')), ('Thompson Central Park (Parker Meridien)', 1023455, kept('park lane')), ('Bryant Park Tower', 1015272, kept('epic'), 13), ('500 West 43rd Street', 1076215, kept('biltmore'), 10),
    ('The Olivia', 1013552, kept('symphony'), 12), ('420 West 42nd Street', 1087184, red, 10), ('416 West 42nd Street', 1026333, red, 10), ('Longacre House', 1085498, kept('columbus place'), 10), ('1500 Broadway', 1022610, kept('six1166')),
    ('Chelsea Landmark', 1087526, kept('ritz plaza'), 6), ('Two Worldwide Plaza', 1077841, lambda: look('worldwide', 'b58f75', '2b2f32', 'c9b9a2', bay=2.9, floor=3.95, x=(.24, .76), y=(.28, .82), deep=.3), 0, lambda: look('worldwide roof', '7da592', kind='solid', shine=.06, night=.25)),
    ('One River Place', 1085803, flats, 9), ('The Centria', 1087455, kept('w250')), ('159 West 53rd Street', 1023166, kept('park lane')), ('114 West 47th Street', 1022667, kept('b1675')), ('530 Seventh Avenue', 1014485, lambda: masonry('brown loft b'), 13), ('Lefcourt Manhattan Building', 1080611, lambda: masonry('brown loft'), 13),
    ('Ohm', 1088120, kept('atelier')), ('311 West 39th Street', 1088523, kept('b785')), ('Novotel New York Times Square', 1024817, kept('symphony')), ('35 West 33rd Street', 1084660, kept('biltmore')),
    ('800 Avenue of the Americas', 1088723, kept('epic'), 8), ('747 Tenth Avenue', 1083800, flats), ('Abington House', 1089862, red), ('58 West 58th Street', 1035078, flats), ('1754 Broadway', 1024894, kept('ritz plaza'), 10), ('Clinton Towers', 1027057, kept('sheffield')),
]


def block(title, key, wall, low=0, walls=None):
    """A building in the parts volunteers drew. walls: other walls for parts of a certain colour."""
    w = wall(); f = foot() if low else None; own = {k: v() for k, v in (walls or {}).items()}
    return parted(key, lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else f if low and hi < low + .2 else own.get(tag, w), AREA, title=title, change=None if own else same, least=1.5, cuts=[low] if low else [])


BLOCKS = [   # title, key in parts-midtown_west.json, wall, height of the ground floors, other walls: too new for the city's model, or simpler this way. The plain slabs among them are an outline and a height only
    ('555TEN', '555TEN', kept('atelier'), 10), ('Conrad New York Midtown (Rihga Royal)', 'Conrad Midtown', lambda: look('rihga', 'b7806a', '2f3234', '9f6e5b', bay=3., floor=2.95, x=(.2, .8), y=(.26, .84), deep=.3, gloss=.6, vary=.9)), ('Hotel Riu Plaza Manhattan Times Square', 'Riu Plaza', kept('gem')), ('3Eleven', '3Eleven', kept('eventi'), 10),
    ('Hard Rock Hotel New York', 'Hard Rock Hotel', kept('w250')), ('140 West 28th Street', '140 West 28th', kept('eventi')), ('Hilton Garden Inn (150 West 48th Street)', '150 West 48th', kept('orion')), ('Hyatt Place Chelsea', 'Hyatt Place', kept('link')),
    ('Aliz Hotel Times Square', 'Aliz Hotel', kept('eventi')), ('Embassy Suites Midtown', 'Embassy Suites', kept('continental')), ('Margaritaville Resort Times Square', 'Margaritaville', kept('b1717')), ('The Capitol at Chelsea', 'The Capitol', kept('symphony'), 9), ('EOS', 'EOS', kept('six1325')),
    ('The Max', 'The Max', kept('b1717'), 0, {'#e9e8f2': kept('dark foot')}),
    ('Moxy Chelsea', 'Moxy Chelsea', lambda: look('moxy', '7a5442', '56666f', '4a3a33', bay=1.6, floor=3.35, kind='bands', x=(.04, .96), y=(.17, .98), shine=.3, gloss=.94, vary=.6)),   # aluminium slab edges that look like rusted steel, glass between (metalarchitecture.com)
    ('The Set', 'The Set', lambda: look('the set', '8b6f58', '55656e', '6d5746', bay=1.55, floor=3.6, x=(.32, .97), y=(.08, .98), deep=.5, shine=.2, gloss=.9, vary=.4), 8),   # Handel Architects, 2022: upright piers of terracotta with a bronze glaze, glass between (handelarchitects.com)
]


def crowne_plaza():
    """Crowne Plaza Times Square, now Hyatt Regency, 1989: pink granite and glass, with an arch 100 feet high towards Broadway (geographicguide.com). The width of the arch is a guess."""
    wall = style('crowne', 'c09686', '3b444c', '7d6a69', bay=3.1, floor=3.05, x=(.24, .8), y=(.1, .9), shine=.15, deep=.25, gloss=.8, vary=.5); glass = style('crowne arch', '6d7f92', '4a5f74', bay=1.6, floor=3.1, x=(.06, .94), y=(.08, .96), shine=.4, gloss=1, night=.4)
    b = modelled('Crowne Plaza Times Square', 1076195, lambda z, n, c, lo, hi, a: None if up(n) else wall, least=2); x, y, r, z = 28.95, -3, 9., 21.5
    b.face([(x, y - r, 0), (x, y + r, 0), *((x, y + r * np.cos(t), z + r * np.sin(t)) for t in np.linspace(0, np.pi, 13))], glass); return b


def maybury():
    """550 Tenth Avenue, Handel Architects, 2024: rust-red panels folded outwards, framing one floor near the street and five floors at the top (handelarchitects.com). Where two, three and five floors begin is a guess; its height is the city's, 158.5 m."""
    red_ = lambda k: style(f'maybury {k}', '95503c', '4b5559', '7c4536', bay=3.3, floor=3.25 * k, x=(.2, .8), y=(.12 / k, 1 - .1 / k), deep=.5, gloss=.75, vary=.7); a, m, t = red_(1), red_(2), red_(5)
    b = parted('The Maybury', lambda z, n, c, lo, hi, ar, tag, slope: None if up(n) else a if hi < 46 else m if hi < 95 else t, AREA, title='The Maybury (550 Tenth Avenue)', cuts=[45.5, 94.3], change=lambda l: same([(q[0], q[1], min(q[2], 158.5), min(q[3], 158.5), *q[4:]) for q in l])); b.prism([(-15.6, -30.6), (15.9, -30.6), (15.9, -7.3), (5.6, -7.3), (5.6, 30), (-15.6, 30)], 0, 25, a); return b


def eleventh_450():
    """450 Eleventh Avenue, DSM Design Group, 2024: 51 floors of glass in blocks of two floors that lean to and fro in turn (fieldcondition.com). Height 642 feet; by how much they lean is a guess."""
    glass = style('eleventh 450', 'a7b6be', '64808e', '86989f', bay=1.55, floor=3.84, x=(.04, .96), y=(.1, .97), shine=.45, gloss=1, vary=.35); b = Building('450 Eleventh Avenue', -4259.6, 3038.3, GRID); base = np.array([(13.9, -13.9), (13.9, 13.6), (-13.9, 13.6), (-13.9, -4.2), (-9.4, -4.2), (-9.4, -13.9)]); n = 24; h = 195.7 / 25.5
    rings = [(0, base), (1.5 * h, base)] + [(1.5 * h + h * (k + 1), base * (1 - (.055 if k % 2 == 0 else 0))) for k in range(n)]; b.loft(rings, glass, None); return b


def lyra():
    """Lyra, Pelli Clarke Pelli, 2022: two halves of glass of different height, with thin blue panels that draw a large grid over them (rockrose.com). Its slanting edges are not drawn; how large the grid is, is a guess."""
    blue = style('lyra blue', '3f5a78', kind='solid', shine=.25, night=.1); sides = []
    def wall(z, n, c, lo, hi, a, tag, slope):
        if up(n): return None
        if a > 500: sides.append((np.array(c[:2]) + np.array(n[:2]) * .12, np.array([-n[1], n[0]]), a / (hi - lo), lo, hi))
        return 'w250'
    b = parted('Lyra', wall, AREA, change=same, least=1.5)
    for m, u, long, lo, hi in sides:
        k = max(2, round(long / 8.6)); lo = max(lo, 18)
        for z in np.arange(lo + 2, hi - 1, 10.24): b.wall(m - u * long / 2, m + u * long / 2, z, z + .5, blue)
        for i in range(k + 1): p = m + u * ((long - .5) * (i / k - .5)); b.wall(p - u * .25, p + u * .25, lo, hi, blue)
    return b


def ritz_nomad():
    """Ritz-Carlton NoMad, Rafael Vinoly, 2022: a blade of 38 floors; the south side has level bands of precast concrete between wide windows, the north side is mostly concrete panels (vinoly.com). Colour and height of the bands are guesses."""
    south = style('nomad', 'cbc5b8', '4a565d', '8f8f8a', bay=3., floor=4.25, kind='bands', x=(.03, .97), y=(.3, .95), deep=.5, gloss=.85, vary=.5); north = look('nomad north', 'c3beb2', '4a565d', bay=5.2, floor=4.25, x=(.36, .64), y=(.24, .84), deep=.2, gloss=.7, vary=.4)
    return parted('Ritz NoMad', lambda z, n, c, lo, hi, a, tag, slope: None if up(n) else north if c[1] > 6 and abs(n[1]) > .7 and lo > 10 else south, AREA, change=lambda l: same([(q[0], q[1], min(q[2], 154.8), min(q[3], 154.8), *q[4:]) for q in l]), title='The Ritz-Carlton New York, NoMad')


def one_high_line():
    """One High Line, BIG, 2023: two towers of 36 and 26 floors, travertine with punched windows in a grid, that lean away from a slanting plane between them, so that they seem to twist (architecturetoday.co.uk). The west tower's outline is OpenStreetMap's; the outlines at the top and all of the east tower are guesses."""
    stone = style('travertine', 'd3c9b7', '46545c', 'b9ad98', bay=3.7, floor=3.35, x=(.13, .87), y=(.13, .86), deep=.45, gloss=.9, vary=.5); low = look('dark foot'); b = Building('One High Line', -4886.3, 1650.1, GRID)
    west = np.array([(-10.2, -20.3), (15.3, -8.9), (1.8, 24.6), (-28.2, 24.2)]); far = np.array([(-22., -20.3), (3., -20.3), (12., 24.6), (-13., 24.6)]); steps = [(z, west + (far - west) * z / 122.5) for z in np.linspace(0, 122.5, 13)]; b.loft(steps, stone, None)
    east = np.array([(42., -22.), (72., -22.), (66., 26.), (50., 26.)]); far = np.array([(50., -22.), (70., -22.), (66., 26.), (36., 26.)]); b.loft([(z, east + (far - east) * z / 92) for z in np.linspace(0, 92, 11)], stone, None)
    b.prism([(15.5, -6), (43, -6), (47, 24), (3, 24)], 0, 6.5, low); return b


# ---- the lofts, hotels, housing and warehouses between the towers ----

TONES = dict(sand='b1a694', buff='a39783', tan='948675', brown='766353', greybrown='837a6d', grey='a19d94', red='775b50', rust='82695a', orange='a08168', pink='a48f82', white='c9c6be', lime='b2ada1', dark='524b46', terrace='85625a', steel='8d979b')   # brick and stone as they are on a street, .07 (dark) to .56 (white glazed brick) of the light, with a little less colour than in the hand, because the map's low sun adds some
PLANS = dict(   # how the windows sit in the wall. sill: how light the wall between two floors is against the piers
    loft=dict(bay=1.75, floor=3.7, x=(.13, .87), y=(.32, .80), every=3, thick=.34, deep=.3, gloss=.55, vary=.9, sill=.95),   # Garment District, 1920s: three windows between piers
    store=dict(bay=1.9, floor=4.15, x=(.07, .93), y=(.25, .83), every=3, thick=.3, deep=.45, gloss=.6, vary=.8, sill=.95),   # stores and lofts before 1915: wide panes
    pier=dict(bay=2.3, floor=3.6, x=(.24, .76), y=(.26, .84), every=3, thick=.22, deep=.4, gloss=.55, vary=.8, sill=.55),   # art deco: dark metal under the windows makes upright stripes
    flat=dict(bay=2.75, floor=3.05, x=(.31, .69), y=(.24, .76), deep=.28, gloss=.55, vary=1., sill=1.),   # hotels and flats before the war: single windows
    house=dict(bay=3.3, floor=2.8, x=(.15, .85), y=(.34, .84), deep=.2, gloss=.65, vary=1., sill=1.),   # flats since the war: wide low windows
    tower=dict(bay=2.6, floor=2.68, x=(.27, .73), y=(.32, .80), deep=.2, gloss=.6, vary=1., sill=1.),   # public housing
    works=dict(bay=4.4, floor=4.2, x=(.12, .88), y=(.28, .82), deep=.35, gloss=.45, vary=.8, sill=.95),   # warehouses and factories
    punched=dict(bay=2.5, floor=3.6, x=(.27, .73), y=(.22, .82), deep=.35, gloss=.6, vary=.8, sill=.9),
    grid=dict(bay=3.2, floor=3.1, x=(.12, .88), y=(.12, .86), deep=.4, gloss=.9, vary=.9, sill=.8),   # hotels and flats since 2000: panes from pier to pier
    ribbon=dict(bay=1.55, floor=3.7, kind='bands', x=(.05, .95), y=(.40, .90), deep=.12, gloss=.8, vary=.9, sill=.35),   # offices of the fifties and sixties
)
SOOT = dict(loft=.64, pier=.68, store=.74, works=.78, flat=.76, punched=.8, house=.9)   # a hundred years of city air: from above the Garment District is brown and grey rather than cream
SHADES = dict(a=(.79, .77, .74), b=(1.13, 1.14, 1.16), g=(1.07, 1., .90))   # the same brick, but dirtier and warmer, or cleaned; g: golden, for buff and sand-coloured brick
COMMON = ('a07a5a', '8f6d54')   # the cheap brick of roof houses, for lifts, tanks and stairs: often more orange than the fronts below
PANES = dict(loft='262b2f', store='262b2f')   # steel windows with many bars, which from the air make the dark of the glass a little lighter
SIDES = ('6f6252', '685446', '7d7363', '61564a', '877b68')   # common brick on walls that stand against a neighbour


def masonry(what):
    """A wall from the two tables above, as 'tone plan'."""
    if what in NAMES: return what
    tone, plan, *own = what.split(); k = dict(PLANS[plan]); s = k.pop('sill'); c = shone(TONES[tone], lambda m: m * SOOT.get(plan, 1) * np.array(SHADES.get(''.join(own), (1, 1, 1)))); return strong(what, c, PANES.get(plan, '1b2024'), shone(c, lambda m: m * s) if s < 1 else None, **k)


OWN_WALLS = {
    'penn south': lambda: look('penn south', 'a89482', '262b2f', '8f7d6d', bay=3.1, floor=2.72, x=(.2, .8), y=(.34, .80), deep=.2, gloss=.6, vary=1.),   # ten towers of the garment workers' housing, 1962
    'mercedes': lambda: strong('mercedes', 'a3aaad', '22292e', '7d8588', bay=3.2, floor=3.05, x=(.07, .93), y=(.09, .91), shine=.15, deep=.3, gloss=.95, vary=1.),   # TEN Arquitectos, 2011: a snake of steps in a grid of metal frames
    'powerhouse': lambda: strong('powerhouse', 'a68f73', '232629', '8a745c', bay=6.2, floor=24., x=(.27, .73), y=(.2, .74), deep=.8, gloss=.4, vary=.5),   # McKim, Mead & White, 1904: tall round-arched windows in buff brick and terracotta
    'john jay': lambda: strong('john jay', '806861', '2f3a42', '59646a', bay=1.5, floor=4.3, x=(.2, 1.), y=(.12, .97), shine=.2, gloss=.95, vary=.9),   # SOM, 2011: glass behind upright fins with dark red dots
    'stores': lambda: strong('stores', '7c5b4e', '1f2123', '664b41', bay=6.4, floor=4.2, x=(.42, .58), y=(.3, .7), deep=.5, gloss=.3, vary=.6),   # the Terminal Warehouse, 1891: thick brick walls with hardly a window (landmark report LP-2230: West Chelsea)
    'fins': lambda: strong('six1350', 'c9cac6', '14171b', '1d2023', bay=3.05, floor=3.8, x=(.13, .87), y=(.1, 1), gloss=.6, vary=.7, deep=.4),   # Emery Roth & Sons, 1966: black glass between white upright ribs
    'springs': lambda: strong('springs', '6f8f86', '1f3a36', '35554f', bay=1.5, floor=3.7, x=(.05, .95), y=(.3, .97), shine=.3, gloss=1., vary=.8),   # Harrison & Abramovitz, 1963: green glass folded back above the third floor
}


AGAINST = {'Navarre Building': 'ws', 'Bricken Casino Building': 'e', '1400 Broadway': 'e', '1450 Broadway': 'e', '10 Times Square': 'n', 'Row NYC': 'e', 'Warwick Hotel': 'en', '530 Seventh Avenue': 'w', 'Lefcourt Manhattan Building': 'en', 'Park Central Hotel': 'w'}   # buildings of the first tables with a neighbour close by on these sides


def party(b):
    """Gives a building of the first tables common brick on the sides where it stands against a neighbour, as loft() does."""
    sides = next((v for k, v in AGAINST.items() if b.name.startswith(k)), '')
    if not sides: return b
    k = SIDES[len(b.name) % 5]; name = f'side {k}'
    if name not in NAMES: strong(name, k, '1f2326', bay=6.8, floor=3.7, x=(.40, .57), y=(.3, .72), deep=.2, gloss=.45, vary=1.)
    every = np.concatenate([p[:, :2] @ b.R.T for _, p in b.faces]); lo, hi = every.min(0), every.max(0)
    for i, (id_, p) in enumerate(b.faces):
        if not id_: continue
        q = p[:, :2] @ b.R.T; near = dict(w=q[:, 0].max() < lo[0] + 1.6, e=q[:, 0].min() > hi[0] - 1.6, s=q[:, 1].max() < lo[1] + 1.6, n=q[:, 1].min() > hi[1] - 1.6)
        if any(near[w] for w in sides): b.faces[i] = (NAMES[name], p)
    return b


def cornice(b, level, sides):
    """A ledge of stone around the roof on the street sides; it catches the light and throws a line of shade. How far it stands out is a guess."""
    roof = [shapely.make_valid(shapely.Polygon(p[:, :2])) for id_, p in b.faces if not id_ and abs(p[:, 2].mean() - level) < .3 and np.ptp(p[:, 2]) < .3]
    if not roof: return b
    roof = shapely.union_all(roof); ledge = NAMES[look('cornice', 'b9b2a3', kind='solid')]; more = []
    for id_, p in b.faces:
        if not id_ or id_ in sides or abs(p[:, 2].max() - level) > .3 or np.ptp(p[:, 2]) < 6: continue
        top = p[p[:, 2] > level - .3][:, :2]
        if len(top) != 2 or np.hypot(*(top[1] - top[0])) < 5: continue
        u = (top[1] - top[0]) / np.hypot(*(top[1] - top[0])); n = np.array([u[1], -u[0]])
        if roof.contains(shapely.Point(top.mean(0) + n * .5)): n = -n
        a, c = top[0] - u * .5, top[1] + u * .5; e, f = a + n * .8, c + n * .8; z0, z1 = level - 1., level + .35
        more += [(ledge, np.array([(*e, z0), (*f, z0), (*f, z1), (*e, z1)])), (ledge, np.array([(*e, z1), (*f, z1), (*c, z1), (*a, z1)])), (ledge, np.array([(*a, z0), (*c, z0), (*f, z0), (*e, z0)]))]
    b.faces += more; return b


def ringed(faces):
    """Thin round walls on a roof come from the city's model in a hundred narrow pieces, too small to be drawn, and only their tops were left, hovering over the roof. Here they stand on the roof below them, with fewer corners."""
    level = [(p, shapely.make_valid(shapely.Polygon(p[:, :2]))) for p in faces if np.ptp(p[:, 2]) < .05]; rings = [(p, g) for p, g in level if len(p) > 60 and p[0, 2] > 3 and g.area < .45 * g.length]
    if not rings: return faces
    gone = {id(p) for p, _ in rings}; out = [p for p in faces if id(p) not in gone]
    for p, g in rings:
        h = p[0, 2]; low = max((q[0, 2] for q, o in level if q[0, 2] < h - .5 and g.boundary.intersection(o.buffer(.3)).length > .25 * g.length), default=h - 3); low = max(low, h - 14)
        for part in shapely.get_parts(shapely.simplify(g, .3)):
            if part.geom_type != 'Polygon' or part.area < .5: continue
            part = shapely.geometry.polygon.orient(part)
            for ring in (part.exterior, *part.interiors): r = np.array(ring.coords)[:-1, :2]; out += [np.array([(*a, low), (*d, low), (*d, h), (*a, h)]) for a, d in zip(r, np.roll(r, -1, 0))]
            out.append(p if part.interiors else np.c_[np.array(part.exterior.coords)[:-1, :2], np.full(len(part.exterior.coords) - 1, h)])
    return out


ARCADES = (1014402, 1015174)   # on record or on photos of the state's report: tall arched windows over two floors near the top


def stage(b, wall, what, bin_):
    """The top of an old loft house, and of each of its steps: one floor with taller windows and more stone in the wall, or an arcade over two floors. That the houses of the twenties end like this is on record for many (state and city reports); which one has what is made up."""
    k = 9 if bin_ in ARCADES else bin_ * 13 % 10
    if k < 3: return
    tone, plan, *_ = what.split(); own = PLANS[plan]; high = own['floor'] * (2 if k > 7 else 1); name = f'{tone} {plan} ' + ('arcade' if k > 7 else f'top {int(k > 5)}')
    if name not in NAMES:
        c = np.array(rgb(shone(TONES[tone], lambda m: m * SOOT[plan]))); stone = np.array(rgb('b7ab97')) * .8; mix = lambda t: ''.join(f'{round(255 * v ** (1 / 2.2)):02x}' for v in c + (stone - c) * t); t = .3 if 5 >= k else .55
        strong(name, mix(t), '1b2024', mix(min(t + .2, .9)), **{**{q: v for q, v in own.items() if q != 'sill'}, **(dict(bay=2.6, floor=high, x=(.2, .8), y=(.14, .84), every=0, thick=0., deep=.5) if k > 7 else dict(y=(.12, .82)))})
    id_, faces = NAMES[wall], []
    for s, p in b.faces:
        top = p[:, 2].max()
        if s == id_ and np.ptp(p[:, 2]) > high + 9 and top > 24 and np.hypot(*np.ptp(p[:, :2], 0)) > 4:
            for q in sliced(p, top - high): faces.append((NAMES[name] if q[:, 2].min() > top - high - .01 else s, q))
        else: faces.append((s, p))
    b.faces = faces


def loft(title, bin_, what, low=0, against=''):
    """One of the many: outline, steps and height are the city's (3-D model of 2014), tone and plan by hand after the colour the map read from the air, the year and what I know of it. against: the sides (n, e, s, w in the building's own axes) that stand against a neighbour, worked out from the outlines next door; there the wall is common brick with a few odd windows."""
    plan = what.split()[-1]
    if what[0] != '=' and what not in OWN_WALLS and plan in SOOT and len(what.split()) == 2: what += ' g' if what.split()[0] in ('buff', 'sand') and plan in ('loft', 'pier', 'flat') and bin_ * 11 % 7 < 2 else ('', '', ' a', ' a', ' b')[bin_ * 7 % 5]   # made up: no two bricks from the same kiln
    wall = kept(what[1:])() if what[0] == '=' else OWN_WALLS[what]() if what in OWN_WALLS else masonry(what); s = STYLES[NAMES[wall]]; base = masonry('lime store') if low else None; faces, g, c = Model.read(bin_); faces = ringed(faces)
    if bin_ in HIGH:
        faces, z = [], 0
        for k, h in HIGH[bin_]:
            for q in shapely.get_parts(shapely.simplify(shapely.buffer(g, -k, join_style='mitre'), .4)): r = np.array(q.exterior.coords)[:-1, :2]; faces += [np.array([(*a, z), (*d, z), (*d, h), (*a, h)]) for a, d in zip(r, np.roll(r, -1, 0))] + [np.c_[r, np.full(len(r), h)]]
            z = h
    t = np.radians(GRID); R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); q = np.concatenate([(np.array(k.exterior.coords)[:, :2] - c) @ R.T for k in shapely.get_parts(g)]); lo_, hi_ = q.min(0), q.max(0); blank = None
    if against and s[11] < .1 and plan not in ('house', 'grid', 'ribbon', 'tower', 'south'):
        k = SIDES[bin_ % 5]; blank = f'side {k}'
        if blank not in NAMES: strong(blank, k, '1f2326', bay=6.8, floor=3.7, x=(.40, .57), y=(.3, .72), deep=.2, gloss=.45, vary=1.)
    def side(n, m): return any(w in against and v for w, v in (('e', n[0] ** 2 > .9 and m[0] > hi_[0] - 1.6), ('w', n[0] ** 2 > .9 and m[0] < lo_[0] + 1.6), ('n', n[1] ** 2 > .9 and m[1] > hi_[1] - 1.6), ('s', n[1] ** 2 > .9 and m[1] < lo_[1] + 1.6)))
    b = dressed(title, faces, c, lambda z, n, m, lo, hi, a: None if abs(n[2]) > .6 else blank if blank and side(n, m) else base if low and hi < low + .2 else wall, GRID, 5 if bin_ == 1085873 else 1.5, [low] if low else [])   # the Sofitel's round front comes in 1,900 triangles, too many
    if (plan in ('loft', 'store', 'pier') or bin_ in ARCADES) and what[0] != '=' and what not in OWN_WALLS: stage(b, wall, what, bin_)
    b = topped(b, common=COMMON[bin_ % 2] if plan in SOOT and what[0] != '=' and bin_ * 13 % 9 < 5 else None)   # made up: which ones
    if plan in ('loft', 'store', 'flat', 'pier', 'works'):
        level = max(((abs(np.cross(p[1] - p[0], p[2] - p[0])[2]) and shapely.Polygon(p[:, :2]).area, p[:, 2].mean()) for id_, p in b.faces if not id_), default=(0, 0))[1]
        if level > 12: cornice(b, level, {NAMES[f'side {k}'] for k in SIDES if f'side {k}' in NAMES})
    b.thrifty = max(p[:, 2].max() for _, p in b.faces) < 60; return b   # thrifty() in build.py: lower ones share walls, ground floors and parapets with others that look the same


HIGH = {   # new since the city's model of 2014: height by building number, on the outline of today; with a step where I know of one, how far it stands back is a guess
    1089474: [(0, 24), (9, 53)], 1024945: [(0, 27), (3, 117)], 1091067: [(0, 40), (5, 128)], 1090786: [(0, 106)], 1089736: [(0, 18), (3, 111)], 1091728: [(0, 30), (3, 88)], 1090378: [(0, 73)],
    1014254: [(0, 83.5)], 1091569: [(0, 25), (2.5, 83.5)], 1012856: [(0, 95)], 1090202: [(0, 14), (2, 117.3)], 1090150: [(0, 68.6)], 1090461: [(0, 41)],
    1089717: [(0, 18), (2, 98)], 1091781: [(0, 26), (2, 127)], 1089969: [(0, 90.5)], 1090332: [(0, 75)], 1091090: [(0, 91)], 1023395: [(0, 122.8)], 1090669: [(0, 98.8)], 1090721: [(0, 93.3)], 1091895: [(0, 83.5)], 1015090: [(0, 94.5)], 1023460: [(0, 91.4)], 1088896: [(0, 90.2)],
    1090597: [(0, 78)], 1089716: [(0, 102)], 1090451: [(0, 75)], 1090836: [(0, 76)], 1013572: [(0, 76)], 1090631: [(0, 78)], 1090636: [(0, 81)], 1014411: [(0, 92)], 1090648: [(0, 75)],
    1012275: [(0, 57)], 1090149: [(0, 55.2)], 1090450: [(0, 70.1)], 1089889: [(0, 53)], 1090814: [(0, 64)], 1090815: [(0, 64)], 1014262: [(0, 57.3)], 1013652: [(0, 71.9)], 1013491: [(0, 51.8)], 1090490: [(0, 51.8)], 1090379: [(0, 61.9)], 1090399: [(0, 58.8)],
    1090331: [(0, 50.7), (3, 70.4)], 1090716: [(0, 50.5), (3, 70.1)], 1089779: [(0, 50.3), (3, 69.9)], 1089382: [(0, 45.4), (3, 63.1)], 1090261: [(0, 43.0), (3, 59.7)], 1090329: [(0, 42.1), (3, 58.5)], 1090203: [(0, 37.3), (3, 51.8)], 1014279: [(0, 45.4)], 1090200: [(0, 44.8)], 1090201: [(0, 44.8)], 1090389: [(0, 44.2)], 1090460: [(0, 43.9)], 1090447: [(0, 43.6)], 1090139: [(0, 43.6)], 1090571: [(0, 42.1)], 1089836: [(0, 41.1)], 1091842: [(0, 40.8)], 1091896: [(0, 36.6)], 1089379: [(0, 36.6)], 1090717: [(0, 35.7)], 1090088: [(0, 35.3)], 1090766: [(0, 34.7)],
}


def the_bryant():
    """The Bryant, 16 West 40th Street, David Chipperfield, 2018: a slim grid of pale precast stone with tall dark windows, and a dark ribbed box for the machines on the roof. Tower, base and height are volunteers'; the grid is by eye."""
    grid = strong('the bryant', 'bdbab2', '1a1e21', bay=3.65, floor=3.28, x=(.17, .83), y=(.12, .87), deep=.5, gloss=.85, vary=.9); box = strong('the bryant box', '3c3a37', '1d1c1b', bay=1.1, floor=12, x=(.3, 1), y=(0, 1), gloss=.1, vary=.1); b = Building('The Bryant', *Model.read(1090404)[2], GRID)
    b.prism([(-15, -19), (17, -19), (17, 12), (-15, 12)], 0, 20, grid); b.prism(rect(5, -2, 22, 28), 20, 101, grid); b.prism(rect(5, -2, 15.5, 20.5), 101, 110, box); return b


def west_52nd_525():
    """525 West 52nd Street, Handel Architects, 2017: two houses of grey-brown brick on one low base, 22 and 14 floors. The outline is the city's; where one house ends and the other begins is a guess."""
    wall = masonry('greybrown grid'); b = Building('525 West 52nd Street', *Model.read(1090143)[2], GRID)
    for x0, x1, y0, y1, low, high in ((-34, 34, -1.2, 30.5, 0, 12), (-10.4, 34.2, -30.6, -1.2, 0, 12), (-32, 32, 10, 29, 12, 70.1), (-8.5, 32, -29, -8, 12, 47)): b.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], low, high, wall)
    return b


PITCHED = {   # sloping roofs, whose colour is on the city's aerial photo of 2016: green copper, slate, tiles
    '260 West 37th Street': '7f9c94', 'Warwick Hotel': '7c988f', 'Candler Building': '67807a', 'Fisk Building': '7b8c86', 'Park Central Hotel': '7d8985', '875 Avenue of the Americas': '484b50', 'Ritz-Carlton Central Park (St. Moritz)': '8a6a5c'}


def pitched(b):
    if b.name in PITCHED:
        id_ = NAMES[look('pitched ' + PITCHED[b.name], PITCHED[b.name], kind='solid')]
        for i, (s, p) in enumerate(b.faces):
            n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; l = np.linalg.norm(n)
            if not s and l > 1 and .3 * l < abs(n[2]) < .985 * l and p[:, 2].min() > 12: b.faces[i] = (id_, p)
    return b


def mcalpin(b):
    """Red tiles along the light courts and 33rd Street on the roof of the Hotel McAlpin; their places are on the city's aerial photo of 2016, their slope is a guess."""
    if not b.name.startswith('Herald Towers'): return b
    tile = look('mcalpin tiles', '7a4439', kind='solid'); z = max(p[:, 2].max() for _, p in b.faces if np.ptp(p[:, 2]) < .2 and shapely.Polygon(p[:, :2]).area > 300)
    for (x0, y0), (x1, y1), side in (((-3187., 2165.3), (-3161.1, 2150.8), 1), ((-3192.6, 2154.1), (-3164.6, 2138.4), -1), ((-3198.9, 2117.7), (-3175.1, 2104.4), 1)):
        a, c = ((np.array(v) - (b.x, b.y)) @ b.R.T for v in ((x0, y0), (x1, y1))); u = (c - a) / np.hypot(*(c - a)); n = np.array([-u[1], u[0]]) * side; e, f = a + n * 2.6, c + n * 2.6
        b.face([(*a, z + .3), (*c, z + .3), (*f, z + 2.2), (*e, z + 2.2)][::side], tile); b.face([(*e, z + 2.2), (*f, z + 2.2), (*f, z), (*e, z)][::side], tile)
    return b


def martinique(b):
    """The steep green copper roof of the Hotel Martinique (Henry Hardenbergh, 1900 and 1910) along Broadway and 32nd Street: where it lies is on the city's aerial photo of 2016, foot and top are the city's model's flat steps joined; windows in two rows, by eye."""
    if not b.name.startswith('Martinique'): return b
    copper, stone, glass = (NAMES[look(*k, kind='solid')] for k in (('pitched 5c7d76', '5c7d76'), ('martinique stone', 'a89d8a'), ('martinique glass', '23282b'))); low, high = 51., 65.7; m = np.array([b.x, b.y])
    O = np.array([(-3209.5, 2063), (-3212.6, 2037.6), (-3211.5, 2034.2), (-3180.3, 2016.9)]) - m; I = np.array([(-3205.8, 2062), (-3208.8, 2038.3), (-3208.1, 2036.7), (-3178.4, 2020.3)]) - m; back = np.array([(-3201.9, 2061), (-3203.3, 2050.2), (-3207.2, 2050.5)]) - m; keep = []; wall = None
    def on(q, a, c): return abs((c[0] - a[0]) * (q[1] - a[1]) - (c[1] - a[1]) * (q[0] - a[0])) / np.hypot(*(c - a)) < .6
    def add(id_, p, out):
        p = np.array(p, float); n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); b.faces.append((id_, p if n @ np.array(out, float) > 0 else p[::-1]))
    for id_, p in b.faces:
        z = p[:, 2]; mid = p[:, :2].mean(0)
        if np.ptp(z) < .2 and abs(z[0] - 60.8) < .3 and len(p) > 9: continue
        if abs(z.max() - 60.8) < .3 and z.min() < 40 and (any(on(mid, a, c) and np.ptp(z) for a, c in zip(O, O[1:])) or np.hypot(*(mid - O[0])) < 5 or np.hypot(*(mid - O[-1])) < 3): p = np.c_[p[:, :2], np.where(z > 60, low, z)]; wall = id_
        keep.append((id_, p))
    b.faces[:] = keep
    for a, c, e, f in zip(O, O[1:], I, I[1:]):
        n = np.array([-(c - a)[1], (c - a)[0]]); n = n / np.hypot(*n); n = n if n @ (a - e) > 0 else -n; add(copper, [(*a, low), (*c, low), (*f, high), (*e, high)], (*n, .3)); g, h = a + n * .7, c + n * .7
        add(stone, [(*a, low), (*c, low), (*h, low), (*g, low)], (0, 0, 1)); add(stone, [(*g, low - 1.1), (*h, low - 1.1), (*h, low), (*g, low)], (*n, 0)); l = np.hypot(*(c - a)); u = (c - a) / l; k = 3.7 / (high - low)
        if l < 9: continue
        for z, tall, wide, front in ((low + .3, 4., 1.9, stone), (low + 5.8, 3.2, 1.5, copper)):
            for s in np.arange(2.4 + (z > low + 1) * 1.2, l - 2, 3.4):
                q = a + u * s - n * ((z - low) * k - .1); r = q - n * (tall * k + .2); v = u * wide / 2; w = v * .62
                add(front, [(*(q - v), z), (*(q + v), z), (*(q + v), z + tall), (*(q - v), z + tall)], (*n, 0)); add(copper, [(*(q - v), z + tall), (*(q + v), z + tall), (*(r + v), z + tall), (*(r - v), z + tall)], (0, 0, 1)); x = q + n * .04; add(glass, [(*(x - w), z + .7), (*(x + w), z + .7), (*(x + w), z + tall - .6), (*(x - w), z + tall - .6)], (*n, 0))
                for o in (-1, 1): add(copper, [(*(q + o * v), z), (*(q + o * v), z + tall), (*(r + o * v), z + tall)], (*(o * u), 0))
    add(0, [(*p, high) for p in (I[0], *back)], (0, 0, 1)); add(wall, [(*O[0], low), (*I[0], high), (*back[0], high), (*back[0], low)], (0, 1, 0)); add(wall, [(*O[-1], low), (*I[-1], low), (*I[-1], high)], (*(O[-1] - O[-2]), 0)); return b


def rounded(ring, r):
    """An outline with round corners."""
    g = shapely.Polygon(ring); g = g.buffer(-r, join_style='mitre').buffer(r, quad_segs=3); return np.array(shapely.simplify(g, .05).exterior.coords)[:-1]


def newest():
    """Towers since 2013 that the city's model lacks; they stood there as plain blocks in invented brick. Outline and height are volunteers' and the city's, year, use and architect from the city's tax lots and the news; walls after the kind of house, and where I know nothing more, by guess."""
    casoni = strong('casoni', 'a89b84', '474f53', '8d816d', bay=1.5, floor=3.4, x=(.05, .95), y=(.16, .96), shine=.25, gloss=.9, vary=.6); blue = strong('casoni base', '55656e', '34434b', '46555e', bay=1.5, floor=4.6, x=(.04, .96), y=(.1, .97), shine=.35, gloss=.95, vary=.4)
    pendry = strong('pendry', '4b3d33', '2b2f33', '3c3129', bay=1.5, floor=3.5, x=(.12, .88), y=(.1, .95), shine=.3, gloss=.95, vary=.5); store = strong('west 29th 155', '9f9d97', '2b3034', bay=5.5, floor=4., x=(.36, .64), y=(.3, .7), deep=.2, gloss=.6, vary=.8)
    plank = look('penn2 plank', '7d6148', kind='solid'); grid = {k: masonry(k) for k in ('tan grid', 'grey grid', 'greybrown grid', 'grey ribbon', 'dark ribbon', 'steel ribbon')}; gravel, metal = look('new roof', '96928a', kind='solid'), look('new roof metal', '7f8283', kind='solid'); out = []
    def tower(name, x, y, *tiers):
        b = Building(name, x, y, GRID); out.append(b)
        for ring, low, high, wall, *r in tiers: ring = rounded(ring, r[0]) if r else ring; b.prism(ring, low, high + .9, wall, False); b.flat(ring, high, gravel)   # the aerial photo still shows what stood there before
        c = shapely.Polygon(ring).representative_point(); b.box(c.x, c.y, 5.5, 4.5, high, high + 3.4, metal, gravel); b.box(c.x + 5, c.y + 1, 2.6, 2.6, high, high + 1.8, metal, gravel); return b
    a = [(-2.3, 15.1), (-2.1, .3), (-14.2, .1), (-14, -15.6), (16.4, -15.2), (16.1, 15.3)]   # C3D Architecture, topped out in 2025: four curving volumes in champagne-coloured metal and glass over a blue glass base; where one ends and the next begins is a guess
    tower('Casoni (989 Sixth Avenue)', -3114.1, 2404.1, (a, 0, 22, blue), ([(-1.5, 14.3), (-1.5, -.6), (-13.4, -.6), (-13.4, -14.9), (15.7, -14.5), (15.4, 14.5)], 22, 128, casoni, 3.), ([(0, 13), (0, -2), (-12, -2), (-12, -13.6), (15, -13.6), (15, 13)], 128, 186, casoni, 3.), ([(1, 11), (1, -3), (-8, -3), (-8, -12.4), (14, -12.4), (14, 11)], 186, 226, casoni, 3.), ([(3, 8), (3, -10), (12.5, -10), (12.5, 8)], 226, 239.3, casoni, 3.))
    tower('Holiday Inn (585 Eighth Avenue)', -3529.5, 2808.1, ([(0, -10.7), (14.4, -10.6), (14.4, 5), (-3.2, 4.9), (-3.2, 19.6), (-11.2, 19.5), (-11, -13.9), (.1, -13.8)], 0, 112, grid['greybrown grid']), ([(-10, -9), (4, -9), (4, 4), (-10, 4)], 112, 118.2, grid['greybrown grid']))   # Gene Kaufman, 2015
    tower('711 Seventh Avenue', -2868.2, 3274.5, ([(-19.9, -14.8), (16.2, -14.6), (16.2, 14.3), (3.8, 15.2), (3.8, .2), (-20, .1)], 0, 113.6, grid['steel ribbon']))
    tower('220 West 41st Street', -3261.6, 2844.1, ([(-12.7, -15.1), (12.9, -14.9), (12.7, 15.2), (-13, 15)], 0, 86, grid['grey grid']), ([(-6, -9), (7, -9), (7, 9), (-6, 9)], 86, 90, grid['grey grid']))
    tower('221 West 29th Street', -3686.5, 2044.6, ([(-10.9, 15), (-10.8, -15), (11, -14.9), (10.7, 15.1)], 0, 60, grid['tan grid']))
    t = np.radians(GRID); grown = lambda x, y, *p: (np.array(p) - (x, y)) @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]); back = (-3534.5, 1974.5), (-3568.8, 1989.8); at = -3556.5, 1974
    b = tower('155 West 29th Street', *at, *((grown(*at, p, *back, q), low, high, store) for low, high, p, q in ((0, 26, (-3545.1, 1948.9), (-3580.5, 1968.4)), (26, 42, (-3542.5, 1954.6), (-3577.4, 1973.9)), (42, 51, (-3541.2, 1957.7), (-3575.9, 1976.8)), (51, 60, (-3539.7, 1960.5), (-3574.4, 1979.6)), (60, 67.9, (-3538.5, 1963.6), (-3572.8, 1982.5)))), ([(-12, 5.4), (10, 5.4), (10, 9.3), (-12, 9.3)], 67.9, 71, store))   # every step of it is on volunteers' maps
    for y in (-2.6, 1.4, 3.6): b.flat(rect(0, y, 33, 1.5), 60.1 if y < 0 else 68, plank)   # white roofs with strips of planks, as on the city's photo
    tower('112 West 25th Street', -3610.3, 1589.1, ([(-13.2, 10.5), (-13.1, -10.8), (13.2, -10.5), (13.1, 10.6)], 0, 137.2, grid['dark ribbon']))
    tower('113 West 24th Street', -3628, 1564, ([(-9, 6), (-9, -9.8), (13, -9.6), (13, 5.5)], 0, 128, grid['grey ribbon']), ([(-4, 4), (-4, -7), (9, -7), (9, 4)], 128, 133, grid['grey ribbon']))
    tower('509 West 38th Street', -4054.7, 3070., ([(19.2, -14.9), (18.9, 15.3), (-19.3, 15), (-19, -15.2)], 0, 106, grid['grey grid']), ([(10, -8), (10, 8), (-12, 8), (-12, -8)], 106, 111.9, grid['grey grid']))
    tower('577 Ninth Avenue', -3652.5, 3143.3, ([(22.7, 21.9), (-15.3, 21.7), (-15.2, 3.2), (-7.6, 3.2), (-7.5, -25.4), (22.7, -24.9)], 0, 105, grid['greybrown grid']), ([(12, 14), (-4, 14), (-4, -8), (12, -8)], 105, 110.6, grid['greybrown grid']))
    at = -3010.5, 2797   # the city's model has only the thin eastern part of this one; the L of its roof is on the photos of 2016 and 2024
    top = grown(*at, (-3025.5, 2797), (-3010.8, 2789.2), (-3013.4, 2787.4), (-3007, 2783.7), (-3000.5, 2796.6), (-3019.4, 2807.1)); tower('136 West 42nd Street', *at, (grown(*at, (-3025.5, 2797), (-3007, 2783.7), (-2995, 2805.2), (-3014.8, 2816.2)), 0, 27.1, kept('orion')()), (top, 27.1, 117, kept('orion')()), (np.array(top) * .93, 117, 123.4, metal))
    t = np.linspace(0, 2 * np.pi, 28, False); c = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .45, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .45; k = 1 + .03 * np.cos(t * 7)   # SOM, 2021: a tower with waving walls of glass and dark stone; the waves are by eye
    tower('Pendry Manhattan West (438 West 33rd Street)', -4096.8, 2571.6, (np.c_[c[0] * 11.7 * k, c[1] * 13.4 * k], 0, 85.6, pendry))
    for b in out: b.thrifty = b.name[:6] not in ('Casoni', 'Pendry')   # the plainer ones share walls and ground floors with others like them, see thrifty() in build.py
    return out


def west_34th_255():
    """The hotel at 255 West 34th Street, Stonehill Taylor, topped out in 2023: a slim slab whose upper part reaches out over its neighbour, with windows in frames that stand out from the wall. Outline and height are the city's and volunteers'; the grey of the frames, the pale blank side in the west and where the overhang begins are guesses."""
    wall = strong('west 34th 255', '6e6c69', '1d2327', '5a5855', bay=3.4, floor=3.3, x=(.12, .88), y=(.1, .88), deep=.45, gloss=.8, vary=.9); blank = strong('west 34th 255 side', '8f8b84', kind='solid'); b = Building('255 West 34th Street', -3580., 2450., GRID)
    b.prism([(8.3, 13.4), (-9.5, 13.4), (-9.5, -9.3), (-.3, -9.3), (-.3, -16.4), (8.3, -16.4)], 0, 30, wall); b.prism([(8.3, 13.4), (-16.6, 13.4), (-16.6, -9.3), (-.3, -9.3), (-.3, -16.4), (8.3, -16.4)], 30, 122, lambda a: blank if 170 < a < 190 else wall, False, floor=blank); b.flat([(8.3, 13.4), (-16.6, 13.4), (-16.6, -9.3), (-.3, -9.3), (-.3, -16.4), (8.3, -16.4)], 121, look('new roof', '96928a', kind='solid'))
    b.box(-6, 4, 9, 9, 121, 125.5, blank, blank); panel, metal = look('west 34th 255 panel', '827e77', kind='solid'), look('new roof metal', '7f8283', kind='solid')
    for i in range(9):   # the blank side in large plates of two greys, and machines on the roof: made up
        for j in range(3):
            if (i * 5 + j * 7) % 4 < 2: y, z = -9.3 + j * 7.57, 30.2 + i * 10.2; b.face([(-16.64, y + 7.5, z), (-16.64, y, z), (-16.64, y, z + 10), (-16.64, y + 7.5, z + 10)], panel)
    for x, y, w, d, h in ((3.4, 6.5, 5, 8, 2.8), (4, -11, 4.5, 6, 2.2), (-12.5, -5, 3, 4, 1.6), (-13, 10, 4, 2.4, 1.8)): b.box(x, y, w, d, 121, 121 + h, metal, metal)
    return b


def the_cortland():
    """The Cortland, 555 West 22nd Street, Robert A. M. Stern, 2022: orange-red brick with wide dark windows, a tower toward the river and a lower house on 23rd Street, both with steps at the top. Outline and height are the city's; where the steps are is read from pictures."""
    wall = strong('cortland', '98604a', '1d2225', '8a7a6c', bay=3.3, floor=3.45, x=(.13, .87), y=(.13, .86), deep=.4, gloss=.7, vary=1.); b = Building('The Cortland', *Model.read(1012322)[2], GRID)
    for x0, x1, y0, y1, low, high in ((-34.7, -9, -22.4, 30.5, 0, 28), (-10.4, 4.2, -30.5, 1.7, 0, 24), (-33, -10.5, -12, 28, 28, 66), (-31, -12.5, -8, 24, 66, 76.2), (-9, 34.6, 1.7, 30.5, 0, 43), (-6, 31, 4.5, 27.5, 43, 50)): b.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], low, high, wall)
    return b
LOFTS = [
    ('Morgan General Mail Facility', 1012831, 'sand works', 0, 's'), ('Mercedes House', 1088726, 'mercedes', 0, 'e'), ('IRT Powerhouse', 1027178, 'powerhouse', 0), ('Javits Center North', 1089474, '=javits', 0),
    ('John Jay College', 1027084, 'john jay', 0, 'e'), ('Avalon West Chelsea', 1089395, 'greybrown grid', 0, 'e'), ('601 West 43rd Street', 1027095, 'brown ribbon', 0), ('Mount Sinai West', 1082718, 'sand house', 0, 'e'),
    ('Terminal Warehouse', 1079184, 'stores', 0), ('CBS Broadcast Center (524 West 57th Street)', 1076216, 'brown works', 0, 'e'), ('Manhattan Mall (Gimbels)', 1015190, '=hsbc', 0, 'e'),
    ('229 West 43rd Street', 1088760, 'lime pier', 14, 'e'), ('1120 Avenue of the Americas (Hippodrome)', 1034202, 'grey ribbon', 0, 'e'), ('Emerald Green', 1087840, 'sand grid', 8, 'e'),
    ('555 West 57th Street', 1027072, 'greybrown ribbon', 0), ('312 West 43rd Street', 1024945, 'grey grid', 0, 'e'), ('Chelsea Mercantile', 1014176, 'lime store', 0),
    ('Herald Towers (Hotel McAlpin)', 1015859, 'orange flat', 14, 'w'), ('498 Seventh Avenue (Garment Center Capitol)', 1014445, 'buff loft', 14), ('135 West 50th Street', 1022708, 'steel ribbon', 0, 'ew'),
    ('112 West 34th Street', 1015201, 'steel ribbon', 0, 'ew'), ('200 Fifth Avenue', 1015583, 'lime store', 0), ('424 Fifth Avenue (Lord & Taylor)', 1016004, 'grey store', 0), ('1440 Broadway', 1022563, 'sand pier', 14, 'e'),
    ('Gotham West', 1083785, 'white grid', 0, 'e'), ('3 Columbus Circle', 1024900, '=w250', 0), ('260 West 37th Street', 1083624, 'sand loft', 14, 'e'), ('330 West 34th Street', 1013553, 'tan store', 12, 'e'),
    ('InterContinental Times Square', 1088460, '=b785', 0, 'ew'), ('The Caroline', 1086050, 'sand house', 9, 'e'), ('200 Central Park South', 1024918, 'sand house', 0),
    ('530 Fifth Avenue', 1034227, 'grey ribbon', 0), ('515 West 52nd Street (Clinton Park)', 1087777, 'greybrown grid', 0, 'w'), ('500 Seventh Avenue', 1014459, 'brown loft', 14),
    ('50 Rockefeller Plaza (Associated Press Building)', 1083859, '=rock', 0, 'w'), ('1350 Avenue of the Americas', 1034815, 'fins', 0), ('410 Tenth Avenue', 1012843, 'greybrown store', 0),
    ('444 West 56th Street', 1026841, 'grey works', 0), ('455 West 37th Street', 1088764, '=link', 0, 'e'), ('125 West 55th Street', 1076176, '=six1325', 0, 'w'), ('Hudson Hotel (353 West 57th Street)', 1026317, 'red flat', 14),
    ('5 Penn Plaza', 1013547, 'buff loft', 14, 'w'), ('736 Avenue of the Americas', 1085951, '=columbus place', 9, 'e'), ('275 Seventh Avenue', 1015000, 'buff pier', 14),
    ('Fashion Institute of Technology, west', 1014250, 'greybrown works', 0, 'e'), ('500 West 56th Street', 1087635, 'greybrown house', 0), ('240 Central Park South', 1024922, 'orange house', 9),
    ('Hotel Edison', 1076192, 'sand flat', 12, 'e'), ('High School of Fashion Industries', 1014174, 'buff works', 0), ('230 West 41st Street', 1080830, 'sand loft', 14, 'ew'),
    ('1330 Avenue of the Americas', 1034522, '=six1166', 0, 'e'), ('The Watson Hotel', 1026863, 'white house', 0), ('125 West 57th Street', 1091067, '=w250', 0, 'ew'), ('14 Penn Plaza', 1014402, 'tan loft', 14),
    ('Stewart Hotel', 1015174, 'tan flat', 14), ('Stella Tower', 1026676, 'brown pier', 10), ('534 West 24th Street', 1012345, 'sand grid', 0, 'e'), ('148 West 51st Street', 1022710, 'tan flat', 14, 'e'),
    ('520 West 24th Street', 1012347, 'red house', 0, 'ew'), ('7 West 34th Street', 1082920, 'grey store', 0, 'e'), ('1350 Broadway (Herald Square Building)', 1080606, 'buff pier', 14),
    ('301 West 50th Street', 1085727, 'tan house', 9), ('149 West 37th Street', 1015253, 'greybrown loft', 14, 'e'), ('10 Madison Square West', 1015602, 'lime store', 0, 'n'), ('301 West 53rd Street', 1025400, 'grey house', 9),
    ('525 Seventh Avenue', 1015264, 'buff loft', 14, 'en'), ('520 Twelfth Avenue', 1027087, 'greybrown ribbon', 0, 'e'), ('Masonic Hall (71 West 23rd Street)', 1015575, 'lime store', 0, 'e'),
    ('1385 Broadway', 1015262, 'buff loft', 14, 's'), ('406 West 31st Street', 1012834, 'brown works', 0, 'e'), ('Fashion Institute of Technology, east', 1014251, 'dark ribbon', 0, 'ew'),
    ('70 West 37th Street', 1015919, 'sand house', 9, 'e'), ('1375 Broadway', 1015254, 'tan loft', 14, 'nw'), ('636 Eleventh Avenue', 1083796, 'sand works', 0), ('The Strand (500 West 43rd Street)', 1085659, 'sand house', 9, 'w'),
    ('Carnegie House (100 West 57th Street)', 1023456, 'sand house', 7, 'w'), ('319 Seventh Avenue', 1015097, 'tan loft', 14), ('463 Seventh Avenue', 1015222, 'tan loft', 14, 'n'),
    ('1359 Broadway', 1015240, 'greybrown loft', 14, 'w'), ('1180 Avenue of the Americas', 1034313, '=six1166', 0, 'en'), ('Marbridge Building', 1015867, 'sand store', 0, 'ew'), ('132 West 31st Street', 1015171, 'buff loft', 14),
    ('122 West 36th Street', 1015226, 'greybrown loft', 8, 'w'), ('360 West 31st Street', 1013540, 'tan loft', 14), ('333 West 34th Street', 1013558, 'tan ribbon', 0, 'w'), ('Parc Vendome, south', 1083734, 'sand flat', 14, 's'),
    ('Parc Vendome, north', 1087148, 'sand flat', 10), ('25 West 43rd Street', 1034206, 'white store', 14, 'ew'), ('640 Fifth Avenue', 1034516, 'lime ribbon', 0, 'nw'), ('1430 Broadway', 1015281, 'tan ribbon', 0, 's'),
    ('440 Ninth Avenue', 1013562, 'brown loft', 14, 'e'), ('424 West 33rd Street', 1012841, 'sand works', 0), ('521 West 57th Street', 1027074, 'dark works', 0, 'w'), ('362 Seventh Avenue', 1014343, 'brown loft', 14),
    ('539 West 46th Street', 1083798, 'buff works', 0), ('Martinique New York on Broadway', 1083630, 'sand flat', 16, 'e'), ('100 West 26th Street', 1085978, 'sand house', 0),
    ('475 Tenth Avenue', 1012493, 'white works', 0, 'w'), ('1245 Broadway', 1090786, '=b1633', 0), ('Sofitel New York', 1085873, 'lime punched', 14, 'w'),
    ('519 Eighth Avenue', 1013576, 'tan loft', 14, 's'), ('315 West 38th Street', 1013643, 'greybrown loft', 14, 'e'), ('777 Avenue of the Americas', 1015043, 'greybrown house', 9),
    ("World's Tower Building", 1022564, 'sand pier', 16, 'ew'), ('330 West 39th Street', 1088826, 'brown grid', 0, 'ew'), ('1380 Avenue of the Americas', 1035037, 'brown house', 0), ('2 Bryant Park', 1034195, '=w250', 0),
    ('14 West 33rd Street', 1083631, 'red loft', 8, 'e'), ('680 Fifth Avenue', 1034532, 'white ribbon', 0, 'ws'), ('Herald Center', 1015199, '=hsbc', 0, 'w'), ('Hotel Carter (250 West 43rd Street)', 1085096, 'tan flat', 12, 'ew'),
    ('870 Eighth Avenue', 1024825, 'brown house', 0), ('1560 Broadway', 1022661, 'lime loft', 14, 'en'), ('316 West 49th Street', 1025137, 'tan house', 0), ('Penn South 1', 1082793, 'penn south', 0),
    ('Penn South 2', 1082794, 'penn south', 0), ('Penn South 3', 1082795, 'penn south', 0, 'n'), ('Penn South 4', 1082796, 'penn south', 0, 's'), ('Penn South 5', 1083596, 'penn south', 0),
    ('Penn South 6', 1083598, 'penn south', 0), ('Penn South 7', 1083599, 'penn south', 0), ('Penn South 8', 1083604, 'penn south', 0), ('Penn South 9', 1083605, 'penn south', 0), ('Penn South 10', 1078541, 'penn south', 0),
    ('28 West 23rd Street', 1080672, 'lime store', 0, 'e'), ('451 Twelfth Avenue', 1012262, 'tan works', 0), ('400 West 55th Street', 1026797, 'sand house', 7), ('1600 Broadway', 1087187, '=b1717', 0),
    ('423 West 55th Street', 1026842, 'red works', 0), ('230 West 36th Street', 1083622, 'tan pier', 10, 'ews'), ('510 West 52nd Street', 1087481, 'red house', 7),
    ('360 West 34th Street (Sloane House)', 1013554, 'red flat', 10), ('247 West 37th Street', 1014454, 'buff loft', 14, 'enw'), ('315 West 36th Street', 1013595, 'greybrown loft', 14, 'enw'),
    ('330 West 56th Street', 1025442, 'brown house', 0), ('619 West 54th Street', 1027155, 'sand works', 0), ('530 West 45th Street', 1088825, '=link', 0), ('Manhattan Center', 1013560, 'sand store', 0, 'e'),
    ('515 West 36th Street', 1089736, '=link', 0), ('350 West 37th Street', 1013606, '=orion', 0, 'es'), ('875 Avenue of the Americas', 1015182, 'brown loft', 14, 'enw'), ('554 Eighth Avenue', 1014469, 'rust loft', 14, 'es'),
    ('306 West 37th Street', 1013596, 'rust loft', 14, 'ew'), ('541 West 29th Street', 1080331, 'grey works', 0, 'en'), ('101 West 55th Street', 1023394, 'brown flat', 10), ('Film Center Building', 1024982, 'orange loft', 10),
    ('104 West 40th Street (Springs Mills Building)', 1015277, 'springs', 0, 'ew'), ('300 West 55th Street', 1025416, 'white house', 0), ('1790 Broadway', 1024909, 'white flat', 14, 'es'),
    ('Bergdorf Goodman', 1081142, 'white flat', 12, 'nw'), ('119 West 31st Street', 1015181, 'rust loft', 14, 'w'), ('1115 Broadway', 1015604, 'lime store', 0, 'w'), ('505 Eighth Avenue', 1013575, 'rust loft', 14, 'n'),
    ('33 West 34th Street', 1083639, 'white store', 0), ('1212 Avenue of the Americas', 1034502, '=six1285', 0, 'e'), ('144 West 30th Street', 1015152, 'orange loft', 14, 'ews'),
    ('112 West 38th Street', 1080610, 'tan loft', 14, 'ews'), ('19 West 44th Street', 1034224, 'white store', 14, 'ew'), ('1723 Broadway', 1078860, '=link', 0, 's'), ('201 West 39th Street', 1014501, 'greybrown loft', 14, 'w'),
    ('Times Square Hotel', 1024703, 'sand flat', 12, 'nw'), ('546 Fifth Avenue', 1082895, '=b888', 0, 'nw'), ('259 Tenth Avenue', 1012384, 'grey works', 0), ('7 West 55th Street', 1034827, 'red flat', 10, 'n'),
    ('500 Eighth Avenue', 1014421, 'brown loft', 14, 'e'), ('330 West 38th Street', 1013627, 'sand loft', 14, 'ews'), ('1040 Avenue of the Americas', 1016034, 'tan loft', 14, 'en'),
    ('Paramount Hotel', 1024737, 'tan flat', 14, 'ew'), ('10 West 55th Street', 1091728, '=w250', 0, 'ew'), ('250 West 39th Street', 1014489, 'greybrown loft', 14, 'ews'), ('559 West 26th Street', 1012389, 'sand works', 0, 'e'),
    ('1001 Avenue of the Americas', 1015255, 'greybrown loft', 14, 'nw'), ('The Osborne', 1024903, 'dark flat', 12, 'w'),
    ('239 West 39th Street', 1014499, 'rust works', 0, 'enw'), ('160 West 36th Street', 1015234, 'dark grid', 0, 's'), ('550 Eighth Avenue', 1014453, 'greybrown loft', 14, 'en'), ('1697 Broadway', 1024838, 'brown loft', 14, 'nw'),
    ('526 West 26th Street', 1012386, 'buff works', 0, 'e'), ('338 West 36th Street', 1090378, 'brown grid', 0, 's'), ('204 West 36th Street', 1083621, 'tan pier', 10, 'ews'), ('237 West 54th Street', 1089437, '=link', 0, 'ew'),
    ('575 Eighth Avenue', 1013644, 'red loft', 14, 'w'), ('330 Seventh Avenue', 1014264, 'greybrown loft', 14), ('19 West 34th Street', 1015873, 'buff store', 0), ('40 Central Park South', 1080443, 'white house', 7, 'ew'),
    ('1370 Broadway', 1015244, 'grey loft', 14, 'es'), ('205 West 39th Street', 1080570, 'tan loft', 14, 'ew'), ('318 West 39th Street', 1013650, 'sand loft', 14, 'ws'), ('330 West 30th Street', 1013499, 'brown flat', 10),
    ('840 Eighth Avenue', 1024813, 'red flat', 10, 'e'), ('590 Ninth Avenue', 1024935, 'tan house', 0, 'e'), ('1384 Broadway', 1015261, 'buff loft', 14, 'es'), ('1140 Avenue of the Americas', 1034217, '=w250', 0, 'e'),
    ('729 Seventh Avenue', 1022699, 'buff loft', 14), ('212 Fifth Avenue', 1015624, 'white pier', 14, 's'), ('436 West 27th Drive', 1012827, 'brown tower', 0), ('249 Ninth Avenue', 1089398, 'white grid', 0, 'n'),
    ('25 West 39th Street', 1016041, 'lime store', 14), ('608 Fifth Avenue', 1034508, 'white pier', 8, 's'), ('653 Eleventh Avenue', 1027122, 'tan works', 0, 's'), ('322 Eighth Avenue', 1014225, 'buff loft', 14),
    ('110 West 56th Street', 1023398, 'brown house', 0, 'ws'), ('57 West 57th Street', 1035062, 'sand loft', 14, 'en'), ('545 Eighth Avenue', 1013622, 'rust loft', 14, 'n'), ('15 West 47th Street', 1034483, 'tan loft', 14, 'en'),
    ('358 Fifth Avenue', 1015877, 'sand loft', 14, 'nw'), ('237 West 35th Street', 1014425, 'rust loft', 14, 'enw'), ('1133 Broadway (St. James Building)', 1015625, 'pink flat', 14, 's'),
    ('260 West 52nd Street', 1076198, 'red house', 7), ('62 West 47th Street', 1034356, 'tan loft', 14, 'ws'), ('42 West 39th Street', 1016014, 'buff loft', 14), ('224 West 57th Street', 1024898, 'white pier', 0, 'es'),
    ('102 West 57th Street', 1089420, '=b1633', 0, 'ews'), ('345 Seventh Avenue', 1015137, 'tan loft', 14, 'ns'), ('462 Seventh Avenue', 1014429, 'tan loft', 14, 'nw'), ('305 Seventh Avenue', 1015060, 'tan loft', 14, 'en'),
    ('307 Seventh Avenue', 1015061, 'buff loft', 14, 'es'), ('218 West 35th Street', 1014413, '=eventi', 0, 'ew'), ('Brill Building', 1024793, 'white pier', 10, 'w'), ('70 West 36th Street', 1015916, 'brown loft', 14, 'es'),
    ('231 West 29th Street', 1014283, 'tan loft', 14, 'enw'), ('London Terrace, Tenth Avenue tower', 1067979, 'terrace flat', 8), ('London Terrace, Ninth Avenue tower', 1077236, 'terrace flat', 8),
    ('London Terrace 425', 1082708, 'terrace flat', 8, 'ew'), ('London Terrace 435', 1082709, 'terrace flat', 8, 'ew'), ('London Terrace 445', 1082710, 'terrace flat', 8, 'ew'),
    ('London Terrace 455', 1082711, 'terrace flat', 8, 'ew'), ('London Terrace 420', 1082712, 'terrace flat', 8, 'ew'), ('London Terrace 430', 1082713, 'terrace flat', 8, 'ew'),
    ('London Terrace 440', 1082714, 'terrace flat', 8, 'ews'), ('London Terrace 450', 1082715, 'terrace flat', 8, 'ew'), ('London Terrace 460', 1082716, 'terrace flat', 8, 'ew'),
    ('London Terrace 415', 1082717, 'terrace flat', 8, 'ew'), ('Chelsea Houses, north', 1083581, 'brown tower', 0), ('Chelsea Houses, south', 1083580, 'brown tower', 0), ('570 Seventh Avenue', 1024649, 'buff loft', 14, 'enw'),
    ('315 Seventh Avenue', 1015096, 'tan loft', 14, 'es'), ('130 West 30th Street', 1015150, 'tan pier', 14), ('475 West 57th Street', 1026878, 'red house', 0),
    ('368 Tenth Avenue', 1089695, '=orion', 0), ('145 West 57th Street', 1023723, 'grey ribbon', 0, 'ew'), ('25 West 51st Street', 1034511, 'lime ribbon', 0, 'w'), ('448 West 37th Street', 1012896, 'brown works', 0, 'w'),
    ('207 West 25th Street', 1014211, 'tan store', 0, 'e'), ('36 West 44th Street', 1034205, 'buff loft', 10, 'e'), ('Windsor Park (100 West 58th Street)', 1023732, 'sand flat', 10, 'w'),
    ('Quin Hotel (101 West 57th Street)', 1023730, 'sand flat', 10, 'w'), ('1366 Avenue of the Americas', 1034856, 'white house', 0, 'n'), ('350 West 51st Street', 1025183, 'red house', 0),
    ('11 West 30th Street', 1015781, 'buff loft', 8, 'e'), ('241 West 28th Street', 1014254, 'sand grid', 0, 'e'), ('39 West 23rd Street', 1091569, 'white grid', 0, 'w'), ('461 West 34th Street', 1012856, '=eventi', 0),
    ('319 Tenth Avenue', 1090202, '=link', 0), ('350 West 39th Street', 1090150, 'grey grid', 0, 'e'), ('535 West 43rd Street', 1090461, 'brown grid', 0, 'ew'), ('1150 Broadway (Victoria Building)', 1015654, 'sand loft', 12, 's'),
    ('305 West 46th Street', 1089717, '=orion', 0, 'n'), ('32 West 48th Street', 1091781, 'sand grid', 0, 'w'), ('154 West 37th Street', 1015236, 'buff loft', 10, 'e'), ('340 West 40th Street', 1013693, 'dark grid', 0, 'ew'),
    ('555 Eighth Avenue', 1013623, 'rust loft', 10, 'w'), ('50 West 30th Street', 1089969, '=six1166', 0, 'e'), ('109 West 24th Street', 1014982, 'brown grid', 0, 'ew'), ('535 Eighth Avenue', 1013599, 'rust loft', 10, 'ws'),
    ('320 West 36th Street', 1090332, '=w250', 0, 'w'), ('63 West 35th Street', 1015885, 'rust house', 0, 'e'), ('350 Seventh Avenue', 1014290, 'brown loft', 10, 'nw'), ('250 West 49th Street', 1091090, 'dark grid', 0, 'ew'),
    ('545 West 25th Street', 1087496, 'grey ribbon', 0, 'w'), ('220 Fifth Avenue', 1015650, 'lime store', 0, 'w'), ('509 West 55th Street', 1077358, 'red house', 0), ('135 West 36th Street', 1015239, 'terrace loft', 10, 'enw'),
    ('590 Fifth Avenue', 1034485, '=link', 0, 'nws'), ('37 West 47th Street', 1034477, 'lime loft', 0, 'n'), ('106 West 56th Street', 1023395, 'tan grid', 0, 'w'),
    ('30 West 39th Street', 1090669, '=continental', 0, 'w'), ('1776 Broadway', 1024901, 'red loft', 10, 'en'), ('141 West 36th Street', 1015238, 'sand store', 0, 'e'), ('264 West 40th Street', 1014511, 'lime loft', 10, 'e'),
    ('World Tower (110 West 40th Street)', 1080614, 'buff store', 0), ('494 Eighth Avenue', 1014419, 'buff loft', 10, 'es'), ('305 West 48th Street', 1090721, 'grey grid', 0, 'e'),
    ('594 Eighth Avenue', 1014491, 'buff loft', 10, 'e'), ('114 West 40th Street', 1087857, 'red house', 0, 'ew'), ('589 Eighth Avenue', 1013646, 'lime loft', 10, 'ws'), ('Wellington Hotel', 1083722, 'terrace flat', 8, 'e'),
    ('133 West 44th Street', 1022628, 'dark ribbon', 0, 'ew'), ('325 West 33rd Street', 1080469, '=six1166', 0, 'w'), ('523 Eighth Avenue', 1091895, 'tan grid', 0, 'nws'), ('307 West 37th Street', 1090456, 'red house', 0, 'w'),
    ('52 West 36th Street', 1015913, '=orion', 0, 'e'), ('132 West 28th Street', 1015090, '=link', 0), ('8 Herald Square', 1083641, 'buff flat', 8, 'e'), ('10 West 46th Street', 1076258, '=six1166', 0, 'ew'),
    ('200 Eleventh Avenue', 1087613, 'steel ribbon', 0), ('12 West 27th Street', 1015658, 'white store', 0, 'ews'), ('342 West 40th Street', 1088524, 'sand house', 0, 'ew'), ('120 West 57th Street', 1023460, 'brown grid', 0, 'e'),
    ('341 West 36th Street', 1013592, 'buff grid', 0, 'ew'), ('815 Avenue of the Americas', 1088896, '=orion', 0, 'w'), ('339 West 39th Street', 1087500, 'red house', 0, 'ew'), ('45 West 38th Street', 1090630, 'brown grid', 0, 'enw'),
    ('120 West 41st Street', 1090597, '=continental', 0, 'ew'), ('218 West 50th Street', 1024805, '=orion', 0), ('337 West 39th Street', 1087499, 'sand house', 0, 'w'), ('303 West 46th Street', 1089716, '=link', 0),
    ('363 Seventh Avenue', 1015154, 'buff loft', 0, 'e'), ('3 West 36th Street', 1080727, '=six1166', 0, 'ew'), ('343 West 39th Street', 1087498, 'terrace house', 0, 'ew'), ('128 West 29th Street', 1015127, 'tan house', 0, 'w'),
    ('561 Seventh Avenue', 1022558, 'buff loft', 10), ('326 West 40th Street', 1087259, 'tan grid', 0, 'w'), ('1050 Avenue of the Americas', 1090451, '=link', 0, 'ns'), ('330 West 40th Street', 1087265, 'buff grid', 0, 'ew'),
    ('580 Eighth Avenue', 1014471, 'tan loft', 10, 'en'), ('321 West 35th Street', 1090836, 'grey grid', 0, 'w'), ('317 West 35th Street', 1013572, 'sand grid', 0, 'ew'), ('25 West 38th Street', 1090631, '=continental', 0, 'ew'),
    ('4 West 37th Street', 1090636, '=link', 0, 'ew'), ('210 West 35th Street', 1014411, 'steel ribbon', 0, 'ews'), ('333 West 38th Street', 1090648, 'grey grid', 0, 'w'), ('1656 Broadway', 1024818, 'red house', 0),
    ('233 West 42nd Street', 1087142, 'greybrown grid', 0, 'enw'), ('440 Twelfth Avenue', 1083197, 'brown ribbon', 0, 'ens'), ('200 West 26th Street', 1082532, 'buff grid', 0, 'w'),
    ('258 West 26th Street', 1088709, 'steel ribbon', 0), ('343 West 58th Street', 1082934, 'terrace house', 0), ('606 West 30th Street', 1012275, 'greybrown grid', 0, 'es'), ('330 West 58th Street', 1082494, 'red house', 0),
    ('510 West 45th Street', 1088816, 'sand grid', 0), ('513 West 56th Street', 1027065, 'lime ribbon', 0, 'w'), ('251 West 48th Street', 1024771, 'steel ribbon', 0), ('116 Central Park South', 1076843, 'sand house', 0, 'ew'),
    ('249 Eighth Avenue', 1013429, 'buff pier', 0), ('524 West 23rd Street', 1012336, 'greybrown works', 10, 'ew'), ('315 West 57th Street', 1082493, 'sand house', 0, 'n'), ('520 West 56th Street', 1027061, 'greybrown house', 0),
    ('240 West 40th Street', 1014508, 'tan loft', 10, 'ws'), ('218 West 40th Street', 1014506, 'tan loft', 10, 's'), ('213 West 35th Street', 1014428, 'buff loft', 10, 'enw'),
    ('225 West 37th Street', 1014457, 'buff loft', 10, 'nw'), ('256 West 39th Street', 1014490, 'buff loft', 10, 'ews'), ('229 West 36th Street', 1014441, 'tan loft', 0, 'nw'),
    ('351 West 38th Street', 1090149, '=continental', 0, 'en'), ('257 West 39th Street', 1014497, 'greybrown loft', 10, 'e'), ('158 West 55th Street', 1023388, 'grey flat', 0, 's'),
    ('252 West 40th Street', 1090450, '=continental', 0, 'ew'), ('1460 Broadway', 1022573, 'buff loft', 0, 'en'), ('229 West 28th Street', 1014255, 'red loft', 0, 'w'), ('500 West 23rd Street', 1087591, '=orion', 0, 's'),
    ('208 West 23rd Street', 1014129, 'grey flat', 0, 'w'), ('240 West 37th Street', 1014451, 'lime store', 0, 'ews'), ('214 West 29th Street', 1014267, 'greybrown loft', 0, 'w'),
    ('533 West 57th Street', 1027073, 'red loft', 0, 'enw'), ('1071 Avenue of the Americas', 1022566, 'greybrown loft', 10, 'ws'), ('240 West 35th Street', 1014415, 'buff loft', 10, 'ew'),
    ('224 West 35th Street', 1014414, 'buff loft', 0, 'ew'), ('450 West 31st Street', 1012836, 'red loft', 0), ('33 West 56th Street', 1035044, 'greybrown grid', 0, 'enw'), ('529 West 29th Street', 1089360, 'grey grid', 0, 'n'),
    ('435 West 57th Street', 1026883, 'tan house', 0), ('263 West 38th Street', 1014474, 'buff loft', 0, 'enw'), ('242 West 36th Street', 1014434, 'buff loft', 10, 'es'), ('508 West 26th Street', 1012385, 'red loft', 0, 'ws'),
    ('25 West 45th Street', 1034245, 'lime store', 10, 'w'), ('311 West 43rd Street', 1024965, 'tan loft', 0, 'e'), ('244 West 54th Street', 1024842, 'red store', 0, 'w'), ('419 West 34th Street', 1012859, 'tan loft', 0),
    ('224 West 30th Street', 1014300, 'grey loft', 0, 's'), ('2 West 46th Street', 1034254, 'greybrown loft', 10, 'ew'), ('230 West 38th Street', 1014462, 'buff loft', 0),
    ('253 West 35th Street', 1014423, 'terrace loft', 0, 'enw'), ('420 West 25th Street', 1087713, 'lime store', 0), ('315 West 39th Street', 1013683, 'lime loft', 10, 'ew'),
    ('200 West 57th Street', 1024896, 'terrace loft', 0, 's'), ('431 West 37th Street', 1088593, 'steel store', 0), ('214 West 39th Street', 1080568, 'terrace store', 0, 'e'), ('404 West 39th Street', 1089889, '=six1166', 0),
    ('365 West 25th Street', 1013458, 'greybrown house', 0), ('20 West 47th Street', 1034341, 'buff loft', 10, 'w'), ('127 West 43rd Street', 1022613, 'sand flat', 0, 'n'), ('48 West 48th Street', 1034498, 'sand loft', 10, 'e'),
    ('301 West 45th Street', 1025011, 'tan house', 0, 'n'), ('180 West 58th Street', 1023740, 'lime flat', 0, 'e'), ('225 West 35th Street', 1014427, 'grey loft', 10, 'enw'), ('42 West 58th Street', 1035075, 'buff flat', 0),
    ('433 West 34th Street', 1012858, 'terrace flat', 0), ('336 West 37th Street', 1013604, 'red loft', 0, 'ew'), ('247 West 38th Street', 1014476, 'greybrown loft', 10, 'nw'), ('200 West 54th Street', 1076200, 'steel store', 0),
    ('252 West 37th Street', 1014452, 'buff loft', 10, 'ews'), ('64 West 48th Street', 1034501, 'buff loft', 10, 'ws'), ('209 West 38th Street', 1014480, 'buff store', 0), ('245 West 29th Street', 1014282, 'buff loft', 0, 'en'),
    ('333 West 52nd Street', 1025240, 'terrace pier', 10, 'w'), ('130 West 46th Street', 1022645, 'buff flat', 0, 'ws'), ('255 West 36th Street', 1014438, 'rust loft', 0, 'nw'),
    ('351 West 42nd Street', 1024937, 'tan pier', 10, 'ew'), ('327 West 36th Street', 1013594, 'terrace loft', 10, 'enw'), ('45 West 45th Street', 1034243, 'lime loft', 10, 'ew'),
    ('325 West 38th Street', 1013642, 'red pier', 10, 'n'), ('119 West 57th Street', 1023725, 'buff loft', 10, 'e'), ('2 West 45th Street', 1034228, 'lime store', 0, 'es'), ('36 West 47th Street', 1034345, 'red loft', 10, 'ews'),
    ('345 West 50th Street', 1082646, 'grey flat', 0, 'n'), ('550 West 43rd Street', 1026920, 'tan grid', 0, 'e'), ('530 West 55th Street', 1027059, 'grey house', 0), ('234 West 48th Street', 1024764, 'buff flat', 0),
    ('545 West 45th Street', 1026952, 'buff pier', 0), ('248 West 35th Street', 1014416, 'buff loft', 10, 'ews'), ('347 West 36th Street', 1013590, 'grey pier', 10, 'n'), ('432 West 58th Street', 1026893, 'grey ribbon', 0, 'e'),
    ('263 Ninth Avenue', 1012826, 'lime store', 0, 's'), ('210 Eleventh Avenue', 1012378, 'red store', 0, 'e'), ('242 West 30th Street', 1014303, 'sand loft', 0, 's'), ('204 West 30th Street', 1014291, 'terrace loft', 0, 'ws'),
    ('320 West 37th Street', 1013601, 'buff loft', 0, 'ews'), ('202 West 58th Street', 1024905, 'terrace ribbon', 0, 'w'), ('1650 Broadway', 1024811, 'sand loft', 10, 's'), ('347 West 39th Street', 1013679, 'brown loft', 0, 'en'),
    ('15 West 43rd Street', 1034207, 'greybrown ribbon', 0, 'ew'), ('1412 Avenue of the Americas', 1035077, 'buff flat', 0, 's'), ('254 West 35th Street', 1014417, 'buff loft', 0, 'ews'),
    ('344 West 38th Street', 1013628, 'tan flat', 0, 'e'), ('345 West 35th Street', 1013565, 'sand flat', 0, 'e'), ('24 West 55th Street', 1080441, 'red flat', 0, 'e'), ('315 West 23rd Street', 1013456, 'red flat', 0),
    ('55 West 47th Street', 1034472, 'terrace ribbon', 0, 'w'), ('440 West 34th Street', 1012854, 'buff flat', 0, 'e'), ('247 West 35th Street', 1014424, 'sand loft', 10, 'enw'),
    ('520 West 27th Street', 1012397, '=orion', 0, 'ew'), ('215 West 28th Street', 1090814, 'greybrown grid', 0), ('112 West 44th Street', 1080823, 'grey ribbon', 0, 'ews'), ('251 West 39th Street', 1014498, 'buff loft', 0, 'ew'),
    ('123 West 44th Street', 1022629, 'brown flat', 0, 'enw'), ('145 West 58th Street', 1023751, 'buff flat', 0, 'ew'), ('1701 Broadway', 1024839, 'brown flat', 0), ('256 West 38th Street', 1014467, 'grey loft', 10, 'ews'),
    ('67 West 47th Street', 1034471, 'sand pier', 10, 'en'), ('4 West 58th Street', 1035074, 'lime ribbon', 0, 'ew'), ('162 West 54th Street', 1023165, 'lime flat', 0, 's'), ('22 West 48th Street', 1034491, 'buff loft', 10, 'e'),
    ('333 West 39th Street', 1013681, 'grey pier', 10, 'e'), ('251 West 30th Street', 1014338, 'buff loft', 10, 'ew'), ('236 West 27th Street', 1014239, 'tan pier', 10, 'w'), ('520 West 23rd Street', 1012335, 'tan grid', 0, 'w'),
    ('171 West 57th Street', 1023717, 'lime loft', 0), ('58 West 47th Street', 1081126, 'steel store', 0, 'ew'), ('250 West 42nd Street', 1024669, 'tan grid', 0, 'ews'),
    ('262 West 38th Street', 1014468, 'greybrown loft', 0, 'ews'), ('246 West 38th Street', 1014465, 'terrace loft', 0, 'ews'), ('210 West 27th Street', 1088614, 'terrace house', 0, 'ew'),
    ('25 West 52nd Street', 1076265, '=orion', 0, 'nw'), ('225 West 28th Street', 1090815, 'dark grid', 0, 'w'), ('340 West 55th Street', 1025419, 'tan flat', 0), ('205 West 28th Street', 1014262, '=continental', 0, 'n'),
    ('225 West 42nd Street', 1024683, '=link', 0, 'en'), ('50 West 57th Street', 1035058, 'terrace loft', 10, 'ews'), ('236 West 26th Street', 1014205, 'greybrown flat', 0), ('120 West 44th Street', 1022616, 'buff flat', 0, 'ew'),
    ('261 West 35th Street', 1014422, 'red loft', 10, 'ew'), ('260 West 36th Street', 1014436, 'buff store', 0, 'w'), ('259 West 30th Street', 1014336, 'brown loft', 0), ('241 West 37th Street', 1014455, 'greybrown store', 10, 'enw'),
    ('457 West 57th Street', 1026882, 'buff flat', 0, 'e'), ('44 West 44th Street', 1034203, 'buff flat', 0, 'w'), ('145 West 55th Street', 1023389, 'red flat', 0, 'ew'), ('323 West 39th Street', 1013682, 'buff loft', 0, 'ew'),
    ('17 West 54th Street', 1080440, 'red flat', 0, 'w'), ('162 West 56th Street', 1076178, 'red loft', 0), ('213 West 23rd Street', 1014149, 'buff store', 0, 'en'), ('724 Fifth Avenue', 1035052, 'grey loft', 0, 'nws'),
    ('21 West 46th Street', 1034326, 'dark pier', 10, 'enw'), ('538 West 28th Street', 1088126, 'dark grid', 0, 'ew'), ('241 West 36th Street', 1014440, 'buff flat', 0, 'en'),
    ('335 West 35th Street', 1013566, 'rust flat', 0, 'ew'), ('352 Ninth Avenue', 1013511, 'tan grid', 0), ('142 West 49th Street', 1022694, 'greybrown flat', 0, 's'), ('360 West 36th Street', 1013585, 'greybrown flat', 0),
    ('430 West 34th Street', 1012853, 'greybrown house', 0, 'w'), ('210 West 55th Street', 1024858, 'greybrown flat', 0, 'e'), ('151 West 55th Street', 1083723, 'greybrown flat', 0, 'en'),
    ('200 West 58th Street', 1024904, 'tan flat', 0), ('257 West 38th Street', 1014475, 'buff loft', 10, 'enw'), ('338 West 39th Street', 1013652, 'sand flat', 0, 'ews'), ('426 West 58th Street', 1026892, 'grey store', 0, 'w'),
    ('212 West 35th Street', 1014412, 'sand loft', 10, 'ews'), ('450 West 37th Street', 1087066, 'lime grid', 0, 'e'), ('303 West 42nd Street', 1024947, 'grey ribbon', 0, 'e'),
    ('29 West 47th Street', 1034479, 'grey pier', 0, 'n'), ('20 West 55th Street', 1034807, '=continental', 0, 'w'), ('305 West 57th Street', 1026051, 'greybrown flat', 0, 'e'),
    ('208 West 30th Street', 1014295, 'tan loft', 10, 'ews'), ('145 West 45th Street', 1022634, 'grey store', 0, 'ew'), ('720 Fifth Avenue', 1035051, 'white ribbon', 0, 'nw'),
    ('226 West 37th Street', 1014449, 'tan loft', 10, 'ews'), ('521 West 42nd Street', 1087676, 'tan grid', 0, 'w'), ('49 West 44th Street', 1034220, 'buff flat', 0, 'ew'), ('37 West 57th Street', 1035066, 'terrace loft', 0, 'n'),
    ('306 West 38th Street', 1013625, 'tan loft', 0, 'ew'), ('233 West 49th Street', 1088603, 'grey ribbon', 0, 'n'), ('455 West 34th Street', 1012857, 'red flat', 0, 'w'), ('225 West 39th Street', 1014500, 'rust store', 0, 'enw'),
    ('254 West 54th Street', 1024843, 'buff loft', 0, 'ew'), ('150 West 47th Street', 1022671, 'lime house', 0, 'e'), ('202 West 36th Street', 1014430, 'buff loft', 10, 'ws'), ('230 West 27th Street', 1014237, '=w250', 0, 'e'),
    ('236 West 30th Street', 1014302, 'buff loft', 10, 's'), ('249 West 29th Street', 1014280, 'brown flat', 0), ('254 West 31st Street', 1014347, 'tan loft', 10, 'e'), ('592 Fifth Avenue', 1034486, 'red store', 0, 'ws'),
    ('300 West 30th Street', 1013491, 'buff store', 0), ('201 West 36th Street', 1014444, 'buff flat', 0, 'nw'), ('252 West 30th Street', 1014307, 'brown loft', 0, 'ws'), ('341 West 50th Street', 1082647, 'red flat', 0, 'e'),
    ('224 West 49th Street', 1024782, 'lime flat', 0, 'w'), ('25 West 54th Street', 1034794, 'buff flat', 0, 'e'), ('56 West 45th Street', 1034235, 'lime store', 0, 'es'),
    ('30 West 47th Street', 1034344, 'greybrown ribbon', 0, 'ew'), ('159 West 54th Street', 1023382, 'greybrown flat', 0, 'n'), ('15 West 56th Street', 1084673, 'lime house', 0, 'enw'),
    ('42 West 48th Street', 1034497, 'lime pier', 0, 'ews'), ('35 West 45th Street', 1034244, 'buff loft', 0, 'ew'), ('49 West 45th Street', 1034242, 'red loft', 10, 'en'),
    ('237 West 37th Street', 1014456, 'greybrown loft', 0, 'enw'), ('252 West 38th Street', 1014466, 'tan loft', 10, 'ews'), ('140 West 57th Street', 1023462, 'terrace store', 0, 'ew'),
    ('315 West 44th Street', 1080877, 'greybrown pier', 10, 'w'), ('310 West 56th Street', 1025439, 'red house', 0, 'e'), ('134 West 58th Street', 1023735, 'buff flat', 0, 's'), ('136 West 55th Street', 1023383, 'red flat', 0),
    ('25 West 56th Street', 1081136, 'greybrown pier', 10, 'enw'), ('151 West 46th Street', 1022663, 'red pier', 10), ('261 West 36th Street', 1083626, 'sand loft', 10, 'enw'),
    ('361 West 36th Street', 1013588, 'greybrown flat', 0, 'n'), ('7 West 45th Street', 1034250, 'tan store', 0, 'ew'), ('260 West 35th Street', 1014418, 'red loft', 0, 'ews'),
    ('117 West 58th Street', 1023753, 'grey flat', 0, 'ew'), ('247 West 30th Street', 1014339, 'terrace loft', 0, 'ew'), ('215 West 40th Street', 1024644, 'red loft', 0, 'nw'),
    ('6 West 48th Street', 1034487, 'buff loft', 0, 'es'), ('40 West 45th Street', 1034234, 'red flat', 0, 'ews'), ('325 West 37th Street', 1013617, 'buff flat', 0, 'enw'), ('245 West 55th Street', 1024873, 'red store', 10),
    ('315 West 35th Street', 1013574, 'tan loft', 0), ('245 Tenth Avenue', 1088748, 'steel grid', 0), ('224 West 29th Street', 1014268, 'tan loft', 0, 'e'), ('7 West 51st Street', 1034514, 'buff loft', 0, 'enw'),
    ('30 West 44th Street', 1034215, 'buff flat', 0, 'ew'), ('231 Tenth Avenue', 1083568, '=six1166', 0), ('128 West 57th Street', 1023461, 'tan store', 0, 'ew'), ('519 West 49th Street', 1027031, 'red ribbon', 0, 'e'),
    ('850 Seventh Avenue', 1024854, 'buff store', 0), ('227 West 29th Street', 1014284, 'buff loft', 0, 'nw'), ('230 West 39th Street', 1014486, 'brown loft', 0, 'w'), ('3 West 51st Street', 1034515, 'terrace flat', 0, 'enw'),
    ('125 West 45th Street', 1022637, 'buff flat', 0, 'enw'), ('335 West 38th Street', 1013639, 'tan flat', 0, 'en'), ('250 West 40th Street', 1014509, 'rust loft', 0, 'ews'),
    ('339 West 38th Street', 1013637, 'buff flat', 0, 'nw'), ('232 West 29th Street', 1080553, 'terrace grid', 0, 'w'), ('15 West 44th Street', 1034225, 'lime store', 0, 'w'),
    ('23 West 55th Street', 1034824, 'lime works', 0, 'n'), ('21 West 58th Street', 1035252, 'greybrown flat', 0, 'ew'), ('308 West 58th Street', 1026055, 'grey flat', 0, 's'),
    ('3 West 57th Street', 1035073, 'terrace ribbon', 0, 'e'), ('24 West 57th Street', 1081135, 'terrace pier', 0, 'ws'), ('109 West 45th Street', 1022641, 'tan flat', 0, 'ew'),
    ('12 West 44th Street', 1034213, 'terrace flat', 0, 'e'), ('115 West 45th Street', 1022640, 'buff loft', 0, 'ew'), ('620 West 47th Street', 1080991, 'red store', 0, 'e'),
    ('244 West 39th Street', 1014488, 'greybrown loft', 0, 'ew'), ('444 West 35th Street', 1077350, 'red house', 0), ('200 West 24th Street', 1087068, 'red grid', 0, 'ws'), ('222 West 37th Street', 1014448, 'tan works', 0, 'ew'),
    ('242 West 38th Street', 1014464, 'buff loft', 0, 'ws'), ('256 West 36th Street', 1014435, 'grey loft', 0, 'ews'), ('149 West 55th Street', 1083724, 'grey flat', 0, 'enw'), ('235 West 35th Street', 1014426, 'brown grid', 0, 'enw'),
    ('440 West 41st Street', 1070031, 'tan ribbon', 0, 'w'), ('15 West 45th Street', 1034249, 'dark grid', 0, 'ew'), ('16 West 46th Street', 1034256, 'steel store', 0, 'es'), ('169 West 48th Street', 1022688, 'red loft', 0),
    ('342 Ninth Avenue', 1068013, 'terrace flat', 0), ('62 West 45th Street', 1034237, 'steel store', 0, 'w'), ('406 Eighth Avenue', 1014351, 'dark ribbon', 0), ('232 Seventh Avenue', 1090490, 'grey grid', 0, 'n'),
    ('337 West 36th Street', 1090379, 'greybrown grid', 0, 'e'), ('202 West 40th Street', 1014505, 'greybrown pier', 0), ('150 West 58th Street', 1023736, 'tan flat', 0), ('38 West 48th Street', 1034496, 'red loft', 0, 'ew'),
    ('243 West 30th Street', 1014340, 'grey loft', 0, 'w'), ('275 West 39th Street', 1014493, 'rust loft', 0), ('515 West 23rd Street', 1088639, 'steel ribbon', 0, 'w'), ('137 West 40th Street', 1022561, 'buff loft', 0),
    ('160 West 56th Street', 1090399, 'steel store', 0, 'ew'), ('214 West 30th Street', 1014296, 'tan flat', 0, 'es'), ('348 West 36th Street', 1013584, 'buff flat', 0),
    ('214 West 39th Street, rear house', 1080567, 'red store', 0, 'ew'), ('305 West 39th Street', 1088180, 'buff grid', 0), ('519 West 23rd Street', 1087672, 'dark ribbon', 0, 'enw'),
    ('59 West 44th Street', 1081059, 'brown store', 0, 'ew'),
    # Central Park South, and lower ones between 34 and 70 m that the first list of tall buildings had missed; half of the newer flats are given brick rather than glass, a guess
    ('110 Central Park South', 1023756, 'sand flat', 0, 'ew'), ('210 Central Park South', 1024919, 'white house', 0, 'w'), ('326 West 37th Street', 1090331, 'tan grid', 0, 'ew'),
    ('211 West 29th Street', 1090716, 'tan grid', 0, 'e'), ('312 West 37th Street', 1089779, 'greybrown grid', 0, 'ew'), ('24 Central Park South', 1035255, 'white house', 0, 'w'),
    ('120 Central Park South', 1023757, 'buff flat', 0, 'ew'), ('681 Fifth Avenue', 1035738, 'lime store', 0, 'ns'), ('444 Tenth Avenue', 1089382, 'grey grid', 0), ('18 West 56th Street', 1090261, 'grey grid', 0, 's'),
    ('538 West 58th Street', 1090329, 'sand grid', 0, 'e'), ('128 Central Park South', 1023758, 'sand flat', 0, 'e'), ('230 Central Park South', 1024921, 'red flat', 0, 'e'), ('360 West 22nd Street', 1013332, 'sand house', 0),
    ('222 Central Park South', 1024920, 'brown store', 0, 'e'), ('512 West 29th Street', 1090203, 'greybrown grid', 0, 'w'), ('30 Central Park South', 1035257, 'lime flat', 0, 'ew'),
    ('100 Central Park South', 1023755, 'sand flat', 0, 'ws'), ('188 Seventh Avenue', 1014075, 'red house', 0), ('597 Fifth Avenue', 1035430, 'lime store', 0, 'ns'), ('433 West 21st Street', 1012626, 'red flat', 0),
    ('257 West 29th Street', 1014279, 'grey grid', 0, 'w'), ('221 Eighth Avenue', 1087948, 'red grid', 0, 'n'), ('512 West 22nd Street', 1090200, 'brown grid', 0, 'w'), ('507 West 28th Street', 1090201, 'grey grid', 0, 'w'),
    ('442 West 36th Street', 1088183, 'brown house', 0, 'ew'), ('261 West 28th Street', 1087714, 'dark ribbon', 0), ('521 West 23rd Street', 1012349, 'tan store', 0, 'enw'), ('330 West 45th Street', 1024995, 'greybrown house', 0),
    ('559 West 23rd Street', 1090389, 'steel ribbon', 0, 'e'), ('545 West 52nd Street', 1083290, 'buff grid', 0, 'w'), ('556 Fifth Avenue', 1034252, 'tan loft', 0, 'nws'), ('555 West 43rd Street', 1090460, '=w250', 0, 'e'),
    ('400 West 37th Street', 1087624, 'brown grid', 0), ('439 West 56th Street', 1026872, 'red house', 0, 'e'), ('234 West 44th Street', 1024707, 'buff loft', 0, 'ews'), ('534 West 29th Street', 1090447, '=orion', 0),
    ('536 West 53rd Street', 1090139, 'dark grid', 0, 's'), ('65 West 55th Street', 1034818, 'terrace house', 0), ('584 Eighth Avenue', 1014472, 'red loft', 0, 'es'), ('549 West 52nd Street', 1081734, 'red grid', 0, 'e'),
    ('205 West 54th Street', 1024851, 'buff flat', 0, 'n'), ('505 West 54th Street', 1087122, 'red grid', 0), ('511 West 25th Street', 1012382, 'red loft', 0, 'nw'), ('226 West 26th Street', 1080535, 'red pier', 10, 'e'),
    ('325 West 44th Street', 1080879, 'buff loft', 0, 'e'), ('462 West 58th Street', 1088175, 'grey grid', 0), ('45 West 54th Street', 1034787, 'terrace house', 0, 'w'), ('321 West 44th Street', 1080878, 'buff pier', 10, 'ew'),
    ('291 Seventh Avenue', 1015032, 'lime store', 0), ('2 West 58th Street', 1081141, 'white pier', 0, 'ws'), ('500 West 25th Street', 1090571, 'steel ribbon', 0), ('202 West 24th Street', 1087205, 'terrace flat', 0, 'e'),
    ('150 West 45th Street', 1085017, 'brown house', 0, 'es'), ('156 West 44th Street', 1022622, 'terrace flat', 0, 's'), ('234 West 39th Street', 1014487, 'grey loft', 10, 'ew'),
    ('220 West 26th Street', 1087325, 'red grid', 0, 'ew'), ('128 West 44th Street', 1022617, 'grey flat', 0, 'es'), ('512 West 30th Street', 1089836, 'greybrown grid', 0),
    ('41 West 58th Street', 1080444, 'greybrown house', 0, 'ew'), ('522 West 38th Street', 1012515, 'buff grid', 0, 'e'), ('615 West 46th Street', 1091842, 'grey works', 0, 'n'),
    ('538 West 48th Street', 1090197, 'brown grid', 0, 'w'), ('408 West 57th Street', 1026870, 'sand house', 0, 'ew'), ('224 West 47th Street', 1024743, 'tan loft', 0, 'ews'), ('404 West 54th Street', 1026769, 'sand house', 0),
    ('The Whitby', 1025009, 'terrace flat', 0, 'w'), ('157 West 47th Street', 1022676, 'red flat', 0, 'enw'), ('17 West 45th Street', 1034248, 'brown store', 0, 'enw'), ('165 West 47th Street', 1083718, 'grey flat', 0, 'n'),
    ('201 West 38th Street', 1014484, 'buff loft', 0, 'n'), ('550 Fifth Avenue', 1083858, 'buff loft', 0, 'nws'), ('309 West 30th Street', 1013529, 'brown house', 0), ('288 Tenth Avenue', 1083582, 'greybrown house', 0),
    ('33 West 55th Street', 1034822, 'terrace flat', 0, 'w'), ('142 West 44th Street', 1022620, 'sand flat', 0, 's'), ('220 West 27th Street', 1083088, 'sand house', 0, 'ew'), ('39 West 55th Street', 1034821, 'buff flat', 0, 'w'),
    ('426 West 27th Street', 1012828, 'red house', 0), ('33 West 46th Street', 1034324, 'tan store', 0, 'ew'), ('337 West 30th Street', 1013521, 'terrace house', 0), ('280 Eighth Avenue', 1091896, 'tan grid', 0),
    ('411 West 35th Street', 1089379, '=w250', 0), ('555 West 52nd Street', 1088745, 'terrace grid', 0, 'e'), ('443 West 25th Street', 1083579, 'dark flat', 0), ('830 Eighth Avenue', 1024808, '=orion', 0),
    ('345 West 30th Street', 1013519, 'terrace house', 0), ('264 Tenth Avenue', 1083578, 'red flat', 0), ('445 West 35th Street', 1090717, 'terrace grid', 0), ('535 West 52nd Street', 1090088, 'buff grid', 0, 'e'),
    ('360 West 43rd Street', 1086106, 'terrace grid', 0, 'e'), ('600 West 58th Street', 1090766, 'dark ribbon', 0, 's'), ('449 West 36th Street', 1012885, 'tan grid', 0, 'ew'),
    ('346 West 40th Street', 1013695, 'red flat', 0, 'es'),
    # Job 174: two apartment houses of 1928 east of First Avenue that still stood as plain blocks (tall.json). Shape and height are the city's; the brick tone is a guess
    ('25 Sutton Place', 1040744, 'brown flat', 0), ('447 East 57th Street', 1040541, 'red flat', 0),
]


SPECIAL = (mcgraw_hill, bush_tower, westin, seven_fifty, new_yorker, essex_house, hampshire_house, crown, macys, fifth_660, two_manhattan_west, fifth_520, aro, langham, hsbc, knox, hutton, att_tenth, carnegie_hall, times_square_tower, three_times_square, bertelsmann, five_times_square, eleven_times_square, random_house, hudson_55, fifth_262, sky, manhattan_west_5,
           seven_bryant, four_times_square, one_penn, starrett_lehigh, port_authority, mony, eleventh_100, hotel_chelsea, saint_thomas, baccarat, virgin_hotel, penn_2, eugene, siza, silver_towers, stevens,
           public_library, farley, javits, shed, arts_and_design, city_center, rock_twin('British Empire Building'), rock_twin('La Maison Francaise'), west_28th_520)
LATER = (crowne_plaza, maybury, eleventh_450, lyra, ritz_nomad, one_high_line)


# ---- Sixth Avenue's tops ----

def moma_tower():
    """53 West 53, Jean Nouvel, 2019: three shards of nearly black glass that lean together, held by a web of slanted beams one sees through the glass. Shape as before (Building of needles.py, from the published drawings); where each beam runs is made up, only that they cross irregularly is real."""
    glass = strong('nouvel dark', '323433', '161817', '1f2120', bay=1.52, floor=4.1, kind='bands', x=(.05, .95), y=(.13, 1), shine=.02, gloss=.35, vary=.4); beam = strong('nouvel beam', '474b49', kind='solid'); b = Building('53 West 53', -2379, 3542.4, GRID)
    def leaning(base, z0, top, hs):
        p, q = np.asarray(base, float), np.asarray(top, float); mid = p.mean(0)
        for i in range(4):
            j = (i + 1) % 4; u = (p[j] - p[i]) / np.linalg.norm(p[j] - p[i]); n = np.array([u[1], -u[0]]); n = n if n @ (p[i] - mid) > 0 else -n
            for t in ([(*p[i], z0), (*p[j], z0), (*q[j], hs[j])], [(*p[i], z0), (*q[j], hs[j]), (*q[i], hs[i])]):
                b.face(t, glass); t = np.array(t); flat = np.c_[t[:, :2] @ u, t[:, 2]]; area = shapely.Polygon(flat); a = np.linalg.solve(np.c_[flat, np.ones(3)], t[:, :2] @ n) if area.area > 1 else None
                if a is None: continue
                for l in web(i % 2, flat[:, 0].min() - 8, flat[:, 0].max() + 8, z0, max(hs)):
                    for r in shapely.get_parts(shapely.intersection(l, area)):
                        if r.geom_type == 'Polygon' and r.area > 4: c = np.array(r.exterior.coords)[:-1]; b.face(np.c_[c[:, :1] * u + ((c @ a[:2] + a[2]) + .25)[:, None] * n, c[:, 1]], beam)
        c = q.mean(0)
        for i in range(4): j = (i + 1) % 4; b.face([(*q[i], hs[i]), (*q[j], hs[j]), (*c, np.mean(hs))], glass)
    def web(side, u0, u1, z0, z1):
        def node(i, k): return (13.2 * (i + .5 * (k % 2)) + 3.4 * np.sin(5.1 * i + 2.3 * k + side), 29. * k + 6.5 * np.sin(3.7 * i + 4.9 * k + 2 * side))
        for k in range(int(z0 // 29) - 1, int(z1 // 29) + 2):
            for i in range(int(u0 // 13.2) - 1, int(u1 // 13.2) + 2):
                for to in ((i, k + 1), (i - 1 + 2 * (k % 2), k + 1)):
                    e = shapely.LineString([node(i, k), node(*to)])
                    if e.bounds[2] > u0 and e.bounds[0] < u1: yield shapely.buffer(e, .55, cap_style='flat')
    low = [(-13.6, -39.4), (25.5, -39.4), (25.5, 21), (-13.6, 21)]; leaning(low, 0, low, [62] * 4)
    leaning([(-13.6, -39.4), (6, -39.4), (6, 21), (-13.6, 21)], 62, [(-1.5, -17), (6, -17), (6, -5), (-1.5, -5)], [262, 320, 320, 262]); leaning([(6, -39.4), (25.5, -39.4), (25.5, 21), (6, 21)], 62, [(6, -21), (15.5, -21), (15.5, -9), (6, -9)], [300, 268, 268, 300]); leaning([(-13.6, -10), (25.5, -10), (25.5, 21), (-13.6, 21)], 62, [(0, -10), (12, -10), (12, 1), (0, 1)], [215, 215, 236, 236]); return b


def six_1345():
    """1345 Avenue of the Americas, Emery Roth & Sons, 1969: 50 floors of black glass and thin dark frames, with a grey box in the middle of a gravel roof."""
    wall = strong('six1345', '3a3331', '15161a', '1a1819', bay=1.5, floor=3.8, kind='bands', x=(.06, .94), y=(.10, .82), gloss=.3, vary=.7); box = strong('six1345 box', '6f6a62', kind='solid')
    return modelled('1345 Avenue of the Americas', 1083719, lambda z, n, c, lo, hi, a: None if up(n) else box if lo > 184 else wall)


def six_1301():
    """1301 Avenue of the Americas, Shreve, Lamb & Harmon, 1964: light grey metal piers, close together on the long sides, wide ones with three windows between them towards the avenue, and a tall open floor for the machines on top. Outline, wings and the pit in the roof are the city's; the walls are by eye."""
    long_ = strong('six1301', '9a9d9f', '1c232c', '30363c', bay=1.75, floor=3.8, x=(.24, .9), y=(.16, 1), gloss=.6, vary=.8, deep=.3); short = strong('six1301 front', '9a9d9f', '1c232c', bay=1.75, floor=3.8, x=(.12, .9), y=(.34, .95), gloss=.6, vary=.8, deep=.3); crown = strong('six1301 crown', '9a9d9f', '3c4043', bay=5.2, floor=9.2, x=(.14, .86), y=(.1, .86), gloss=.05, vary=.1, deep=1.2, night=.05)
    return modelled('1301 Avenue of the Americas', 1023161, lambda z, n, c, lo, hi, a: None if up(n) else crown if lo > 174 else long_ if abs(n[1]) > .7 else short, cuts=[174.8])


def nelson():
    """Nelson Tower, 450 Seventh Avenue, H. Craig Severance, 1931: brown-grey brick piers with the windows in dark upright stripes between them, and white terracotta at the top. Where the white begins is by eye."""
    wall = strong('nelson', '857660', '1c1f22', '2c2825', bay=2.3, floor=3.5, x=(.30, .74), y=(.2, .84), deep=.4, gloss=.45, vary=.8); crown = strong('nelson crown', 'bfbab0', '24282b', '8f8b84', bay=2.3, floor=4.4, x=(.30, .72), y=(.16, .86), deep=.4, gloss=.4, vary=.6); foot = masonry('lime store')
    return modelled('Nelson Tower', 1014408, lambda z, n, c, lo, hi, a: None if up(n) else foot if hi < 13 else crown if lo > 149 else wall, cuts=[12.5, 149.5], least=2)


def hilton():
    """New York Hilton, William B. Tabler, 1963: a thin slab with small folded windows of blue-grey glass on the long sides, blank ends of pale stone, and one tall floor with dark openings under the roof; below it a low block. Walls by eye."""
    side = strong('hilton', '4f5257', '1d2126', '34383d', bay=2.75, floor=2.75, x=(.08, .92), y=(.14, .84), gloss=.3, vary=.2, deep=.3); end = strong('hilton end', 'bdb7aa', kind='solid'); top = strong('hilton top', 'b4b2ab', '2b3638', bay=9.2, floor=8.8, x=(.05, .95), y=(.12, .84), gloss=.4, vary=.6, night=.2); foot = masonry('lime store')
    return modelled('New York Hilton Midtown', 1023163, lambda z, n, c, lo, hi, a: None if up(n) else foot if hi < 27 else end if abs(n[0]) > .7 else top if lo > 138 else side, cuts=[21, 140.6])


def fifteen_penn():
    """The Hotel Pennsylvania, 1919, was torn down in 2023, and nothing has been built in its place yet (November 2026). The city's list still has it. Here: its lot with what is left of the cellars, behind a fence of boards; the lot is as large as the hotel was, colour and height of the fence are guesses."""
    lot = strong('empty lot', '8b857a', kind='solid'); fence = strong('site fence', '3f5a49', kind='solid'); b = Building('15 Penn Plaza (empty lot)', *Model.read(1015191)[2], GRID); p = np.array(shapely.simplify(max(shapely.get_parts(Model.read(1015191)[1]), key=shapely.area).minimum_rotated_rectangle, .5).exterior.coords)[:-1, :2]
    q = (p - (b.x, b.y)) @ b.R.T; x0, y0 = q.min(0); x1, y1 = q.max(0); ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    b.flat(ring, .12, lot); slab, pit, brick = (look(*k, kind='solid') for k in (('new roof', '96928a'), ('empty lot pit', '57514a'), ('empty lot brick', '736e69'))); there = lambda *q: (np.array([(-3499 + u / 8.83, 2246 - v / 8.83) for u, v in q]) - (b.x, b.y)) @ b.R.T   # what is left of the cellar floors, from the city's photo of 2024 (u, v: its pixels), roughly
    for q, z, tone in ((((455, 115), (655, 215), (700, 300), (610, 390), (440, 310), (270, 175), (330, 40)), .2, slab), (((300, 300), (440, 318), (600, 398), (850, 520), (860, 690), (830, 740), (700, 690), (560, 730), (350, 620), (290, 470)), .2, slab), (((530, 205), (595, 240), (550, 350), (500, 320)), .28, pit), (((625, 250), (700, 290), (650, 350), (620, 385), (565, 355)), .28, pit),
        (((250, 215), (400, 312), (296, 302), (235, 350), (290, 400), (285, 560), (250, 560), (120, 500), (130, 390)), .2, pit), (((930, 405), (1090, 475), (1010, 650), (872, 570)), .2, pit), (((690, 385), (850, 460), (830, 520), (690, 450)), .28, pit), (((330, 50), (430, 95), (425, 180), (310, 130)), .28, brick), (((880, 640), (960, 700), (930, 780), (860, 720)), .2, brick)): b.flat(there(*q), z, tone)
    for i in range(9):
        for j in range(8):   # the holes of the hotel's columns; their raster is by eye
            u, v = 330 + i * 62 + j * 4, 330 + i * 31 + j * 44 - i * 2
            if (i * 7 + j * 5) % 9 > 1 and shapely.Polygon([(300, 300), (440, 318), (600, 398), (850, 520), (860, 690), (830, 740), (700, 690), (560, 730), (350, 620), (290, 470)]).contains(shapely.Point(u, v)): m = there((u, v))[0]; b.flat(rect(*m, 1.5, 1.5), .28, pit)
    for u, v, w, d, h, tone in ((302, 272, 6, 2.5, 2.7, slab), (330, 208, 6, 2.5, 2.7, brick), (650, 360, 5, 3.2, 3, pit)): m = there((u, v))[0]; b.box(*m, w, d, .1, h, tone, tone)
    for i in range(4): u, v = ring[i], ring[(i + 1) % 4]; b.face([(*u, 0), (*v, 0), (*v, 2.6), (*u, 2.6)], fence); m = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); k = lambda w: np.array(w) + np.sign(m - w) * .12; b.face([(*k(v), .12), (*k(u), .12), (*k(u), 2.6), (*k(v), 2.6)], fence)
    return b


def corner_lot():
    """Eighth Avenue and 34th Street, north-east corner: the small old houses are gone, on the city's photo of 2024 there is a bare paved lot. Outline from that photo; the fence is a guess."""
    c = np.array([-3629.6, 2476.7]); b = Building('Empty lot, Eighth Avenue and 34th Street', *c, GRID); ring = (np.array([(-3636.4, 2497.9), (-3649.4, 2469.6), (-3622.8, 2456), (-3609.6, 2483.2)]) - c) @ b.R.T; fence = look('site fence', '3f5a49', kind='solid')
    b.flat(ring, .12, look('empty lot pit', '57514a', kind='solid'))
    for u, v in zip(ring, np.roll(ring, -1, 0)): k = lambda w: w * .995; b.face([(*u, 0), (*v, 0), (*v, 2.4), (*u, 2.4)], fence); b.face([(*k(v), .12), (*k(u), .12), (*k(u), 2.4), (*k(v), 2.4)], fence)
    return b


def astor_plaza():
    """One Astor Plaza, 1515 Broadway, Der Scutt for Kahn & Jacobs, 1972: dark glass between thin upright lines of bare aluminium, and on each front one three-cornered shaft clad in pale stone (buildingsdb.com), which stands out of the wall and ends in a point high above the roof. Where each shaft stands is from the city's model; the shape of the points is a guess, their height (227 m) is known."""
    dark = strong('astor', '868b8d', '14181c', '1a1d20', bay=1.5, floor=3.7, x=(.08, .92), y=(.12, .97), gloss=.9, vary=.3); stone = strong('astor stone', 'b9b3a6', kind='solid'); foot = strong('astor foot', '8c8f8e', '1c2125', '55595a', bay=6, floor=8.5, x=(.06, .94), y=(.12, .9), gloss=.7, vary=.6, night=.4)
    b = modelled('One Astor Plaza', 1024714, lambda z, n, c, lo, hi, a: None if up(n) else foot if hi < 40.2 else dark, cuts=[30.4], least=1); shift = np.array([-19.0, 0.3])
    for inner, tip, back in (((-11.6, -24.5), (-14.4, -29.2), (-14.6, -23)), ((-22.1, 11.5), (-28.4, 15), (-21, 15)), ((12.4, 22.7), (15.8, 28.6), (16.1, 21)), ((23.5, -10.8), (29.7, -15.3), (22, -15.3))):   # counted around the tower, one on each front
        p = [np.array(q) + shift for q in (inner, tip, back)]; high = (211, 227, 217)
        (e, f), (g, h) = p[1] - p[0], p[2] - p[0]
        if e * h < f * g: p, high = p[::-1], high[::-1]
        for i in range(3): j = (i + 1) % 3; b.face([(*p[i], 27), (*p[j], 27), (*p[j], high[j]), (*p[i], high[i])], stone)
        b.face([(*q, z) for q, z in zip(p, high)], stone)
    return b


ASIS = ('New York Public Library', 'Radio City Music Hall', 'International Building', 'British Empire Building', 'La Maison', 'Carnegie Hall', '4 Times Square', 'Times Square Tower', 'Javits', 'Hampshire House', 'Crown Building', 'McGraw-Hill', 'New York City Center', 'Bush Tower', '53 West 53', '1301 Avenue', 'New York Hilton', '1345 Avenue', 'Nelson Tower')   # tops drawn by hand, or a twin in site/js/famous-*.js


def buildings():
    all_ = [f() for f in SPECIAL] + [tower(*r) for r in ROWS] + [tower(*r) for r in MORE] + [block(*r) for r in BLOCKS] + [f() for f in LATER]
    return [martinique(mcalpin(pitched(b))) for b in [b if b.name.startswith(ASIS) else party(topped(b)) for b in all_] + [corner_lot(), the_bryant(), the_cortland(), west_34th_255(), *newest(), west_52nd_525(), moma_tower(), six_1345(), six_1301(), hilton(), nelson(), fifteen_penn(), astor_plaza()] + [loft(*r) for r in LOFTS]]
