"""Newer towers of Midtown, and a few with patterns of their own."""
import numpy as np

from kit import Building, circle, drawn, modelled, plain, rect, style

GRID = -29.24


def frustum(b, base, z0, top, heights, look, roof):
    """Walls from an outline at z0 to a smaller one whose corners end at different heights."""
    p, q = np.asarray(base, float), np.asarray(top, float); n = len(p)
    for i in range(n):
        j = (i + 1) % n; b.face([(*p[i], z0), (*p[j], z0), (*q[j], heights[j])], look); b.face([(*p[i], z0), (*q[j], heights[j]), (*q[i], heights[i])], look)
    c = q.mean(0); m = float(np.mean(heights))
    for i in range(n): j = (i + 1) % n; b.face([(*q[i], heights[i]), (*q[j], heights[j]), (*c, m)], roof)


def park432():
    c = 'e4e0d6'; b = Building('432 Park Avenue', -1845.3, 3510.8, GRID); s = 14.25; floor = 4.725; wall = style('park432', c, '3f4c57', bay=4.75, floor=floor, x=(.18, .82), y=(.18, .82), gloss=.9, vary=.25, deep=.7); open_ = style('park432 open', c, '1a1d20', bay=4.75, floor=floor, x=(.18, .82), y=(.18, .82), gloss=.05, vary=.2, deep=2.5, night=.05)
    z = 0; r = rect(0, 0, 2 * s, 2 * s)
    for k in range(7):   # every twelve floors the frame is left open for the wind
        top = (14 * k + 12) * floor if k < 6 else 425.7; b.prism(r, z, top, wall, False); z = top
        if k < 6: b.prism(r, z, z + 2 * floor, open_, False); z += 2 * floor
    b.flat(r, 425.7); low = style('park432 low', c, '46545f', bay=5.2, floor=5, x=(.12, .88), y=(.14, .86), gloss=.9, vary=.3, deep=.6)
    b.prism([(-24, -14.4), (-14.3, -14.2), (-14.3, 14.3), (14.3, 14.4), (14.2, 29.4), (-24, 29.2)], 0, 30, low); b.box(49.6, -21.2, 21, 21, 0, 39, low); return b


def one57():
    b = Building('One57', -2446.8, 3938.7, -29.); glass = style('one57', '6f8aa3', '2f475f', '2a4057', bay=2.6, floor=3.6, x=(.0, .55), y=(.06, 1), shine=.75, gloss=.95, vary=.35); pale = style('one57 pale', '8fa3b3', '52687c', '4a6074', bay=1.3, floor=3.6, x=(.06, .94), y=(.08, 1), shine=.5, gloss=.95, vary=.4); base = style('one57 base', '5b7086', '2b3f52', bay=2.6, floor=4.5, x=(.05, .95), y=(.06, .95), shine=.5, gloss=.9)
    def tier(x0, x1, y0, y1, top, bend):   # each step rounds over at the top like a wave
        a = np.linspace(0, np.pi / 2, 7); d = min(bend, y1 - y0); ys, zs = y0 + d * (1 - np.cos(a)), top - 1.5 * d + 1.5 * d * np.sin(a)
        b.wall((x0, y0), (x1, y0), 0, zs[0], glass)
        for i in range(6): b.face([(x0, ys[i], zs[i]), (x1, ys[i], zs[i]), (x1, ys[i + 1], zs[i + 1]), (x0, ys[i + 1], zs[i + 1])], glass)
        for x in (x0, x1): b.face([(x, y0, 0)] + [(x, u, v) for u, v in zip(ys, zs)] + ([(x, y1, top)] if d < y1 - y0 else []) + [(x, y1, 0)], pale)
        b.wall((x1, y1), (x0, y1), 0, top, pale)
        if d < y1 - y0: b.flat([(x0, ys[-1]), (x1, ys[-1]), (x1, y1), (x0, y1)], top, base)
    tier(-22.9, 20.5, -23.3, -10.5, 152, 8); tier(4.8, 20.5, -17.7, -3.7, 225, 9); tier(-5, 8.1, -10.5, 7.2, 288, 9); tier(-22.9, -4.9, -10.5, 18, 306, 12); tier(20.4, 25.8, -23.3, -4.5, 121, 4); b.prism([(-28.3, -4), (-4.9, -4), (-4.9, 38), (-28.3, 38)], 0, 26, base); return b


def steinway():
    terra = style('steinway terra', 'd8c7aa', '5b4a36', '7a5f3f', bay=1.75, floor=4.1, x=(.34, .66), y=(.1, .95), gloss=.6, vary=.3, deep=.3); glass = style('steinway glass', '8a7048', '46535e', '3a4048', bay=2.4, floor=4.1, x=(.06, .94), y=(.08, .98), shine=.2, gloss=.95, vary=.3); base = style('steinway base', 'cfc3aa', '2c3034', bay=2.6, floor=4.2, x=(.3, .7), y=(.22, .8), deep=.35)
    return drawn('Steinway Tower', lambda z, n, c, lo, hi, a: None if abs(n[2]) > .6 else base if hi < 70 and c[1] < 40 and abs(n[0]) < .5 and c[1] > 16 else terra if abs(n[0]) > .7 else glass)


def central_park_tower():
    glass = style('cpt', 'b4c0c8', '557187', '5b7486', bay=1.5, floor=4.3, x=(.1, .9), y=(.1, .98), shine=.45, gloss=.95, vary=.3); base = style('cpt base', 'c2cdd3', '6d8798', bay=1.4, floor=5, x=(.12, .88), y=(.08, .95), shine=.4, gloss=.9); return drawn('Central Park Tower', plain((57, base), (999, glass)))


def cps220():
    stone = style('cps220', 'd9ccb3', '2f353a', bay=3.1, floor=3.9, x=(.24, .76), y=(.18, .82), gloss=.7, deep=.4); return drawn('220 Central Park South', plain(stone))


def vanderbilt():
    b = Building('One Vanderbilt', -2406.8, 2552.5, GRID); glass = style('vanderbilt', 'cfd3d1', '5f7c8c', '8fa3ab', bay=1.55, floor=4.6, kind='bands', x=(.05, .95), y=(.24, 1), shine=.3, gloss=.95, vary=.35); crown = style('vanderbilt crown', 'aebfc7', '7f98a5', bay=1.55, floor=4.6, x=(.1, .9), y=(.06, .96), shine=.6, gloss=.95, night=.35); lobby = style('vanderbilt lobby', 'c9cfce', '7e97a3', bay=5, floor=16, x=(.03, .97), y=(.02, .97), gloss=.8, night=.3); spire = style('vanderbilt spire', 'c3cbcf', kind='solid', shine=.5, night=.6)
    b.prism([(-33.3, -34), (29.3, -34), (29.3, 27), (-33.3, 27)], 0, 16, lobby)   # four slanted slabs that end at four heights, the way it steps up to the spire
    for base, top, hs in (([(-33, -34), (0, -34), (0, 0), (-33, 0)], [(-23, -24.5), (-2, -24.5), (-2, -2), (-23, -2)], [322, 338, 338, 322]), ([(-2, -34), (29, -34), (29, 2), (-2, 2)], [(-2, -24.5), (18.5, -24.5), (18.5, 0), (-2, 0)], [318, 303, 303, 318]), ([(0, 0), (29, 0), (29, 27), (0, 27)], [(0, 0), (18.5, 0), (18.5, 18.5), (0, 18.5)], [352, 336, 336, 352]), ([(-33, -2), (2, -2), (2, 27), (-33, 27)], [(-23, -2), (2, -2), (2, 18.5), (-23, 18.5)], [352, 370, 370, 352])): frustum(b, base, 14, top, hs, glass, crown)
    frustum(b, rect(-1, -1.5, 27, 27), 296, rect(-1, -1.5, 16, 16), [384, 397, 397, 384], crown, crown); b.loft([(385, rect(0, -1, 4, 4)), (400, rect(0, -1, 2.4, 2.4)), (427, rect(0, -1, .5, .5))], spire, spire); return b


def moma_tower():
    b = Building('53 West 53', -2379, 3542.4, GRID); net = style('nouvel', '34393d', '56676f', '46535a', bay=13.5, floor=27, kind='net', every=4.1, thick=.085, x=(0, 1), y=(.12, 1), shine=.25, gloss=.9, vary=.4); rough = style('nouvel top', '3d4347', '5b6d76', bay=1.5, floor=4, x=(.08, .92), y=(.08, .95), shine=.2, gloss=.9)
    b.loft([(0, [(-13.6, -39.4), (25.5, -39.4), (25.5, 21), (-13.6, 21)]), (62, [(-13.6, -39.4), (25.5, -39.4), (25.5, 21), (-13.6, 21)])], net)
    frustum(b, [(-13.6, -39.4), (6, -39.4), (6, 21), (-13.6, 21)], 62, [(-1.5, -17), (6, -17), (6, -5), (-1.5, -5)], [262, 320, 320, 262], net, rough); frustum(b, [(6, -39.4), (25.5, -39.4), (25.5, 21), (6, 21)], 62, [(6, -21), (15.5, -21), (15.5, -9), (6, -9)], [300, 268, 268, 300], net, rough); frustum(b, [(-13.6, -10), (25.5, -10), (25.5, 21), (-13.6, 21)], 62, [(0, -10), (12, -10), (12, 1), (0, 1)], [215, 215, 236, 236], net, rough); return b


def hearst():
    stone = style('hearst base', 'cdbf9f', '2c3033', 'b1a488', bay=3.4, floor=4.4, x=(.28, .72), y=(.2, .85), deep=.6); net = style('hearst', 'c4ccd0', '5a7382', '7c8f99', bay=12.55, floor=33., kind='net', every=4.05, thick=.075, x=(0, 1), y=(.16, 1), shine=.45, gloss=.95, vary=.4, start=23.1); roof = style('hearst roof', 'a9b3b8', kind='solid', shine=.3)
    return modelled('Hearst Tower', 1025451, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .6 else stone if hi < 40 else net if hi > 100 else roof, cuts=[])


def bank_of_america():
    glass = style('bofa', 'a9bac3', '6f8b9a', '94a9b3', bay=1.52, floor=4.3, x=(.05, .95), y=(.14, .98), shine=.5, gloss=1, vary=.3); mast = style('bofa mast', 'd3dade', kind='solid', shine=.4, night=.8); return modelled('Bank of America Tower', 1087268, lambda z, n, c, lo, hi, a: mast if z > 290 and a < 120 else glass if z > 60 or abs(n[2]) < .6 else None)


def new_york_times():
    rods = style('nyt', 'cfd0cb', '7d8b93', 'b9bbb7', bay=9, floor=4.2, kind='bands', x=(.02, .98), y=(.34, .62), shine=.1, gloss=.6, vary=.3); mast = style('nyt mast', 'd5d8d8', kind='solid', shine=.2, night=.3); b = modelled('New York Times Building', 1087186, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .6 else rods); x, y = np.mean([p[:, :2].mean(0) @ b.R.T for _, p in b.faces if p[:, 2].min() > 228], 0); b.loft([(228, circle(x, y, 1.3, 8)), (290, circle(x, y, .7, 8)), (319, circle(x, y, .2, 8))], mast); return b


def chase():
    bronze = style('chase', 'a07b55', '564c42', '7d6146', bay=1.6, floor=4.9, x=(.12, .88), y=(.16, .98), shine=.45, gloss=.9, vary=.3); fan = style('chase fan', 'a87f55', kind='solid', shine=.3); crown = style('chase crown', 'a07b55', '6e6458', bay=1.6, floor=4.9, x=(.2, .8), y=(.1, .9), shine=.45, gloss=.9, night=.5)
    b = drawn('270 Park Avenue', lambda z, n, c, lo, hi, a: (None if abs(n[2]) > .6 else bronze) if z > 26 or abs(n[2]) > .6 else False, cuts=[26, 382]); core = style('chase core', '4b443c', '3a3f43', bay=6, floor=24, x=(.03, .97), y=(.03, .97), gloss=.7, night=.3)
    b.prism(rect(0, 0, 76, 34), 0, 26, core, False)   # it stands on fans of columns
    for s in (1, -1):
        for x in np.linspace(-42, 42, 4):
            for d in (-12, -4, 4, 12): b.beam((x, s * 13, 0), (x + d, s * 21, 26), 1.5, fan)
        for y in (-12, 12):
            for d in (-8, 0, 8): b.beam((s * 36, y, 0), (s * 54, y + d, 26), 1.6, fan)
    return b


def bloomberg(): return modelled('Bloomberg Tower', 1086160, plain(style('bloomberg', 'c7cfcf', '6e8a97', 'a9b9bd', bay=1.5, floor=3.9, x=(.05, .95), y=(.22, .98), shine=.3, gloss=.95, vary=.35)))
def city_spire():
    wall = style('cityspire', 'c0b19a', '333b40', '7d8a90', bay=2.4, floor=3.2, x=(.25, .75), y=(.15, .85), gloss=.7, deep=.25); dome = style('cityspire dome', '7f9f94', kind='solid', shine=.1); return modelled('CitySpire', 1076177, plain((228, wall), (999, dome), slope=dome))
def carnegie(): return modelled('Carnegie Hall Tower', 1084455, plain(style('carnegie', 'b98a5e', '2d3235', 'a3784f', bay=2.2, floor=3.8, x=(.28, .72), y=(.25, .8), gloss=.6, deep=.3)))
def metropolitan(): return modelled('Metropolitan Tower', 1085969, plain(style('metropolitan', '15181b', '22282e', '1a1e22', bay=1.5, floor=3.6, x=(.03, .97), y=(.04, .96), shine=.6, gloss=1, vary=.25)))
def trump_world(): return modelled('Trump World Tower', 1038909, plain(style('trump world', '2c2721', '433a2f', '352e26', bay=1.5, floor=3.45, x=(.04, .96), y=(.06, .96), shine=.5, gloss=1, vary=.3)))
def columbus(): return modelled('Deutsche Bank Center', 1026318, plain(style('columbus', '6f7d86', '3f4f5b', '56646e', bay=1.5, floor=3.8, x=(.08, .92), y=(.18, .98), shine=.4, gloss=.95, vary=.35)))


def united_nations():
    marble = style('un marble', 'e8e5dc', kind='solid'); glass = style('un glass', 'b3c0bc', '5c8480', '4f7772', bay=1.22, floor=3.66, x=(.08, .92), y=(.34, .98), shine=.2, gloss=.95, vary=.45); return modelled('United Nations Secretariat', 1083875, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .6 else glass if abs(n[0]) > .7 else marble, turn=-29.24)


def buildings(): return [f() for f in (park432, one57, steinway, central_park_tower, cps220, vanderbilt, moma_tower, hearst, bank_of_america, new_york_times, chase, bloomberg, city_spire, carnegie, metropolitan, trump_world, columbus, united_nations)]
