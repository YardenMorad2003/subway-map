"""Towers whose shape in the city's model is right already and that only need their own walls. Colours and rhythm are from photographs, by eye."""
from kit import modelled, plain, style

DARK, STONE = dict(gloss=.8, vary=.4), dict(gloss=.6, vary=.5, deep=.3)
# name, building number, wall, glass, what is between floors, and the rest of the style
ROWS = [
    ('4 Times Square', 1085682, '808789', '47565e', '727c81', dict(bay=1.6, floor=4, x=(.08, .92), y=(.22, .96), shine=.25, gloss=.95)),
    ('One Penn Plaza', 1014387, '2c2926', '1e2124', '24211f', dict(kind='bands', bay=1.5, floor=3.7, x=(.06, .94), y=(.42, .96), gloss=.8)),
    ('383 Madison Avenue', 1035404, '978f85', '323a40', None, dict(bay=1.6, floor=4, x=(.2, .8), y=(.3, .85), **STONE)),
    ('200 West Street', 1087239, '6d797e', '576770', '616e74', dict(bay=1.5, floor=4.2, x=(.03, .97), y=(.14, 1), shine=.6, gloss=1, vary=.2)),
    ('1251 Avenue of the Americas (Exxon Building)', 1022706, 'b2ada2', '272a2e', '69635d', dict(bay=1.55, floor=3.8, x=(.36, .98), y=(.3, 1), **STONE)),
    ('1221 Avenue of the Americas (McGraw-Hill Building)', 1022693, '8e6959', '252629', '634d44', dict(bay=1.55, floor=3.8, x=(.36, .98), y=(.3, 1), **STONE)),
    ('1211 Avenue of the Americas (Celanese Building)', 1022678, 'ada79b', '272a2e', '625e57', dict(bay=1.55, floor=3.8, x=(.36, .98), y=(.3, 1), **STONE)),
    ('1271 Avenue of the Americas (Time & Life Building)', 1022709, 'aba69e', '44545d', '767f82', dict(bay=1.5, floor=3.8, x=(.08, .92), y=(.2, .98), every=6, thick=.34, gloss=.9)),
    ('1290 Avenue of the Americas (Sperry Rand Building)', 1034510, 'aba69c', '2d3237', None, dict(bay=1.6, floor=3.8, x=(.3, .8), y=(.25, .95), **STONE)),
    ('1301 Avenue of the Americas', 1023161, '505456', '31393f', '43474a', dict(bay=1.5, floor=3.8, x=(.06, .94), y=(.3, .96), **DARK)),
    ('1345 Avenue of the Americas', 1083719, '312d2a', '252a2e', '282522', dict(bay=1.5, floor=3.8, x=(.14, .92), y=(.3, .98), **DARK)),
    ('One New York Plaza', 1000005, '8c8881', '252a2e', None, dict(bay=1.75, floor=3.9, x=(.24, .76), y=(.3, .82), gloss=.6, vary=.3, deep=.9)),
    ('55 Water Street', 1083346, 'a39d91', '32383d', None, dict(bay=1.6, floor=3.9, x=(.24, .8), y=(.3, .86), **STONE)),
    ('140 Broadway', 1001027, '1e1d1c', '262a2d', '1b1918', dict(bay=1.5, floor=3.9, x=(.05, .95), y=(.36, .97), gloss=.9, vary=.35)),
    ('Olympic Tower', 1035481, '362c27', '292b2f', '2e2722', dict(bay=1.5, floor=3.6, x=(.04, .96), y=(.25, .98), shine=.35, gloss=1, vary=.25)),
    ('101 Park Avenue', 1036144, '1f2124', '252a2e', '1f2225', dict(bay=1.5, floor=3.9, x=(.03, .97), y=(.2, .98), shine=.5, gloss=1, vary=.2)),
    ('599 Lexington Avenue', 1036467, 'a1a7a5', '475a59', None, dict(kind='bands', bay=1.5, floor=3.9, x=(.05, .95), y=(.42, .97), shine=.1, gloss=.95)),
    ('345 Park Avenue', 1036460, 'a9a294', '2d3135', '787268', dict(bay=1.5, floor=3.8, x=(.34, .92), y=(.28, .98), **STONE)),
    ('277 Park Avenue', 1076268, '787b7c', '31383d', '6a6e71', dict(bay=1.5, floor=3.8, x=(.16, .9), y=(.32, .96), shine=.15, **DARK)),
    ('299 Park Avenue', 1036223, '444546', '2a2f33', '383a3c', dict(bay=1.5, floor=3.8, x=(.16, .9), y=(.32, .96), **DARK)),
    ('245 Park Avenue', 1036205, '8b8174', '2e3134', '615951', dict(bay=1.5, floor=3.8, x=(.3, .94), y=(.3, .97), **STONE)),
    ('500 Fifth Avenue', 1034199, 'a4957c', '2d3135', '8c7e67', dict(bay=2.1, floor=3.6, x=(.28, .74), y=(.26, .84), every=3, thick=.2, **STONE)),
    ('1585 Broadway (Morgan Stanley)', 1076193, '768188', '3b4d5b', '5e727f', dict(bay=1.5, floor=4, x=(.06, .94), y=(.24, .96), every=6, thick=.2, shine=.25, gloss=.95)),
    ('New York Marriott Marquis', 1024727, '958c7f', '394248', None, dict(kind='bands', bay=3.6, floor=3.1, x=(.05, .95), y=(.36, .92), gloss=.8)),
    ('One Astor Plaza', 1024714, '6f6458', '292d30', None, dict(bay=1.6, floor=3.9, x=(.2, .92), y=(.32, .94), every=6, thick=.25, **STONE)),
    ('787 Seventh Avenue (AXA Center)', 1023157, '9f8f7f', '363d43', None, dict(bay=1.6, floor=3.9, x=(.22, .8), y=(.26, .82), **STONE)),
    ('Americas Tower', 1076173, '8d6c5b', '3b4449', '795d4f', dict(bay=1.6, floor=3.9, x=(.24, .82), y=(.24, .9), **STONE)),
    ('780 Third Avenue', 1036228, '7e4f40', '31373a', None, dict(bay=2.1, floor=3.7, x=(.22, .78), y=(.26, .8), **STONE)),
    ('Park Avenue Plaza', 1083869, '51645e', '3d5550', '485d57', dict(bay=1.5, floor=3.9, x=(.04, .96), y=(.26, .97), shine=.4, gloss=1, vary=.25)),
    ('One Wall Street', 1000815, 'b4aea1', '3c4144', '9a9487', dict(bay=1.9, floor=3.8, x=(.3, .7), y=(.24, .84), every=3, thick=.14, **STONE)),
    ('Continental Bank Building (30 Broad Street)', 1000819, 'a49c8b', '35393d', None, dict(bay=2.6, floor=3.9, x=(.28, .72), y=(.22, .78), **STONE)),
    ('570 Lexington Avenue (General Electric Building)', 1036459, '8f634d', '2e3134', '7b5747', dict(bay=1.7, floor=3.6, x=(.26, .74), y=(.26, .82), every=4, thick=.24, **STONE)),
    ('150 East 42nd Street (Socony-Mobil Building)', 1036153, '7d7f7f', '333b40', None, dict(bay=1.6, floor=3.8, x=(.26, .74), y=(.28, .8), shine=.4, gloss=.7)),
    ('Trump International Hotel & Tower', 1027191, '504636', '3f382e', '483f32', dict(bay=1.5, floor=3.4, x=(.05, .95), y=(.2, .97), shine=.5, gloss=1, vary=.25)),
    ('375 Pearl Street', 1001389, 'a7a296', '505c63', None, dict(bay=3.2, floor=60, x=(.4, .6), y=(0, 1), gloss=.6, deep=.6)),
    ('388 Greenwich Street', 1082816, '938576', '394248', None, dict(bay=1.6, floor=3.9, x=(.2, .8), y=(.24, .84), **STONE)),
    ('Four Seasons Hotel', 1077862, 'b7ad9a', '464c4f', None, dict(bay=2.5, floor=3.6, x=(.28, .72), y=(.2, .82), **STONE)),
    ('712 Fifth Avenue', 1077363, 'afaba2', '33393d', None, dict(bay=2.3, floor=3.8, x=(.26, .74), y=(.24, .78), **STONE)),
    ('Nelson Tower', 1014408, 'a4967e', '2e3235', None, dict(bay=2.3, floor=3.5, x=(.27, .73), y=(.25, .8), **STONE)),
    ('Jacob K. Javits Federal Building', 1001674, '828582', '373f44', None, dict(bay=1.6, floor=3.9, x=(.16, .84), y=(.18, .84), gloss=.7, vary=.9)),
    ('10 East 40th Street', 1017601, '988269', '2e3133', None, dict(bay=2.2, floor=3.5, x=(.27, .73), y=(.25, .8), **STONE)),
]


def buildings():
    out = []
    for name, bin_, wall, glass, sill, rest in ROWS: style(name, wall, glass, sill, **rest); out.append(modelled(name, bin_, plain(name)))
    by = {b.name: b for b in out}; b = by['383 Madison Avenue']; crown = style('383 crown', '6f797e', '758288', bay=1.6, floor=4, x=(.05, .95), y=(.05, .95), shine=.4, gloss=1, night=.9); top = max(p[:, 2].max() for _, p in b.faces)
    from kit import NAMES
    b.faces = [(NAMES[crown] if s and p[:, 2].min() > top - 30 else s, p) for s, p in b.faces]
    b = by['140 Broadway']; red = style('red cube', 'be2a1c', kind='solid'); x, y = b.R @ ((-74.01041 + 73.95) * 84478 - b.x, (40.70857 - 40.73) * 111049 - b.y)   # Noguchi's cube, standing on one corner
    import numpy as np
    import shapely
    s = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)], float) - .5; a, c = np.radians(42), np.radians(20); r = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]]) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]) @ np.array([[1, 0, 0], [0, np.cos(.5), -np.sin(.5)], [0, np.sin(.5), np.cos(.5)]]); q = s * (3.6, 3.6, 5.6) @ r.T; q = q + (x, y, -q[:, 2].min())
    for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)): b.face(q[list(f)], red)
    return out
