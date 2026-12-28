"""The big letters on the city's roofs: Pepsi-Cola, Silvercup, Hotel Empire, Tudor City, Welcome; and the New Year's ball on One Times Square.

  measured   where each stands, how long it is and which way it looks: read off the city's aerial photo of 2024 (the frames, and the shadow of the letters), the roofs' heights from the city's 3-D model;
             Pepsi-Cola: about 60 feet high, P and C 44 feet, a bottle of 50 feet (landmark report of the city, 2016); Welcome: letters 80 feet long and 15 high; the ball: 12.5 feet wide
  a guess    the letters themselves (free fonts, not the real drawing), the other heights, how the words share the lines, the bracing, and that all of them shine red at night
New Yorker, Essex House and Domino are not here: tools/signs draws those as flat letters.
The script is Lobster (SIL Open Font License), from https://cdn.jsdelivr.net/fontsource/fonts/lobster@latest/latin-400-normal.woff, saved as fonts/lobster.woff in PLACES_WORK (/tmp/w)."""
import os

import mapbox_earcut as earcut
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage import measure

from kit import Solid, part, put, tone

FONTS = dict(plain='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', script=os.path.join(os.environ.get('PLACES_WORK', '/tmp/w'), 'fonts/lobster.woff'))
RED, YELLOW, WHITE = tone('d5281f', 'sign'), tone('f0b91f', 'sign'), tone('f1efe6', 'sign'); STEEL, DARK = tone('3a3c3e', 'metal'), tone('23262a', 'metal'); GLASS = tone('5a3322', 'metal'); CRYSTAL = tone('e9f2ff', 'sign'), tone('9fc4ff', 'sign'), tone('c9b4ff', 'sign')


def outlines(text, font, high, fine, wide=None, thick=0):
    """The outlines of a word whose capitals are `high` metres high, around x = 0, from its foot up: [(corners, whether it is a hole)]. `fine`: how far a corner may be off; `thick`: made fatter by so many metres."""
    f = ImageFont.truetype(FONTS[font], 400); l, t, r, b = f.getbbox(text); cap = f.getbbox('H'); k = high / (cap[3] - cap[1]); im = Image.new('L', (r - l + 80, b - t + 80)); ImageDraw.Draw(im).text((40 - l, 40 - t), text, 255, f, stroke_width=round(thick / k), stroke_fill=255)
    out = []
    for c in measure.find_contours(np.asarray(im, float), 127.5):
        c = measure.approximate_polygon(c, fine / k)[:-1]
        if len(c) < 3: continue
        x, y = (c[:, 1] - im.width / 2) * k * (1 if wide is None else wide / ((r - l) * k)), (cap[3] - t + 40 - c[:, 0]) * k; area = (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2; out.append((np.c_[x, y], area))
    big = max(out, key=lambda v: abs(v[1]))[1]; return [(p if (a > 0) == (big > 0) else p, (a > 0) != (big > 0)) for p, a in out]


def within(p, q):
    """Whether p's first corner lies in the outline q."""
    x, y = p[0]; a, b = q, np.roll(q, -1, 0); c = (a[:, 1] > y) != (b[:, 1] > y); return bool((c & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(c, b[:, 1] - a[:, 1], 1) + a[:, 0])).sum() % 2)


def word(s, text, high, z, t, y=0., x=0., font='plain', wide=None, deep=.35, q=0, thick=0, side=DARK, back=True):
    """Letters cut from sheet metal with their foot at height z and their front at y; x is the middle, seen from the front to the right."""
    all_ = outlines(text, font, high, high * (.008, .03)[q], wide, thick)
    for p, hole in all_:
        if hole: continue
        rings = [p] + [h for h, k in all_ if k and within(h, p)]; v = np.concatenate(rings); f = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3); at = lambda c, o: (-(x + c[0]), y + o, z + c[1])
        for a, b, c in f:
            a, b, c = v[a], v[b], v[c]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0: b, c = c, b
            s.face([at(a, 0), at(b, 0), at(c, 0)], t)
            if back: s.face([at(a, -deep), at(c, -deep), at(b, -deep)], side)
        if q: continue
        for k, r in enumerate(rings):
            turn = (r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0
            if turn != (k == 0): r = r[::-1]
            for a, b in zip(r, np.roll(r, -1, 0)): s.face([at(a, -deep), at(b, -deep), at(b, 0), at(a, 0)], side)


def frame(s, w, z, Z, y, q, step=3., row=2.2, legs=None, prop=2.5, bar=.14, t=STEEL):
    """A steel grid behind letters, w wide from z to Z, on legs down to `legs` with slanting props behind."""
    legs = z if legs is None else legs; n = max(1, round(w / step)); m = max(1, round((Z - z) / row)); bar *= (1, 1.5)[q]
    for i in range(n + 1): x = -w / 2 + w * i / n; s.box(x - bar / 2, x + bar / 2, y - bar, y, legs, Z, t, 'd'); s.beam((x, y - bar, legs + (Z - legs) * .7), (x, y - bar - prop, legs), bar, t) if i % (1, 2)[q] == 0 else None
    for i in range(m + 1): h = z + (Z - z) * i / m; s.box(-w / 2, w / 2, y - bar * .8, y - bar * .1, h - bar / 2, h + bar / 2, t)


def both(name, draw, far=9000, near=700, **k):
    l = []
    for q in (0, 1): s = Solid(); draw(s, q); l.append((s, (near, far)[q]))
    return part(name, *l, shade=False, **k)


# --- the signs ---
def empire(s, q): word(s, 'HOTEL', 2.7, 9.4, RED, q=q, wide=9.6); word(s, 'EMPIRE', 3.4, 5.4, RED, q=q, wide=11.4); frame(s, 11.8, 5.2, 12.4, -.36, q, 2.9, 2.4, legs=0, prop=7.)
def tudor(s, q): word(s, 'TUDOR', 3.4, 6.2, RED, q=q, wide=12.4); word(s, 'CITY', 3.4, 2.0, RED, q=q, wide=9.4); frame(s, 12.8, 1.8, 9.8, -.36, q, 2.5, 2.6, legs=0, prop=4.)
def welcome(s, q): word(s, 'WELCOME', 4.6, 3.2, RED, q=q, wide=24.4); frame(s, 28, 2.9, 8.1, -.36, q, 3., 2.5, legs=0, prop=3.4)
def silvercup(s, q): word(s, 'SILVERCUP', 6.6, 7.6, RED, q=q, wide=41, thick=.1); word(s, 'STUDIOS', 2.6, 3.9, RED, q=q, wide=15.); frame(s, 41.4, 3.6, 14.4, -.36, q, 3.4, 3.6, legs=0, prop=9.)
def pepsi(s, q):
    c = 1.9   # the letters stand left of the middle, the bottle right of them
    for text, high, z, x, w in (('P', 13.4, 6.1, -17.6, 10.6), ('epsi', 9.4, 9.0, -6.9, 14.6), ('C', 13.4, 6.1, 9.0, 10.0), ('ola', 9.4, 9.0, 16.9, 9.6)): word(s, text, high, z, RED, x=x - c, font='script', wide=w, thick=.22, q=q)
    for z in (11.2, 14.6): s.face([(c - 2.4 - .8 * np.cos(a), 0, z + .8 * np.sin(a)) for a in np.arange(10) / 10 * 2 * np.pi], RED)
    if not q: word(s, 'TRADE MARK REG. U.S. PAT. OFF.', .8, 6.9, WHITE, x=-c, wide=20, q=1)
    frame(s, 45, 6.1, 20.2, -.5, q, 2.6, 2.4, legs=0, prop=.01); [s.box(x - .3, x + .3, -1.6, -.7, 0, 20.2, STEEL, 'd') for x in np.linspace(-21, 21, 8)]; [s.box(-22, 22, -1.6, -1.1, z - .2, z + .2, STEEL) for z in (6.6, 19.2)]
    n, x = (14, 7)[q], -24.3; s.turned([(1.35, 5.2), (1.8, 5.5), (1.8, 11.3), (1.6, 13.2), (.75, 16.2), (.55, 18.8)], n, GLASS, x, -.3, 'a'); s.turned([(1.84, 7.2), (1.84, 11.0)], n, WHITE, x, -.3); s.turned([(.72, 18.7), (.72, 19.6), (.6, 20.4), (0, 20.45)], n, RED, x, -.3); s.box(x - .8, x + .8, -1.4, -1.0, 0, 7, STEEL, 'd')

def ball(s, q):
    """The New Year's ball on its pole."""
    s.pipe([(0, 0, 0), (0, 0, 23.5)], .32, (10, 5)[q], STEEL); s.pipe([(0, 0, 23.5), (0, 0, 33)], .16, (8, 4)[q], WHITE); n = (20, 10)[q]; a = np.linspace(-np.pi / 2, np.pi / 2, (13, 7)[q])
    s.loft([[(1.9 * np.cos(e) * np.cos(b), 1.9 * np.cos(e) * np.sin(b), 24.5 + 1.9 * np.sin(e)) for b in np.arange(n) / n * 2 * np.pi] for e in a[1:-1]], lambda i, j: CRYSTAL[(i * 7 + j * 5 + i * j) % 3], 'ab')


def build():
    both('sign pepsi', pepsi); put('sign pepsi', -648.8, 1946.2, 69.7, z=.9)
    both('sign silvercup', silvercup); put('sign silvercup', 530.4, 2372.6, 55.5, z=23.2)
    both('sign empire', empire); put('sign empire', -2745.6, 4572, 180, z=46.2); put('sign empire', -2745.6, 4597.8, -25, z=46.2)
    both('sign tudor', tudor); put('sign tudor', -1705.9, 2133.2, 58.5, z=69.4)
    both('sign welcome', welcome); put('sign welcome', -3785.6, -3093, 75.3, z=37.8)
    both('new year ball', ball, near=300, far=3000); put('new year ball', -3090.7, 2901.2, 0, z=103.6)
