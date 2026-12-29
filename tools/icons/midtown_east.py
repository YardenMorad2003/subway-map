"""Midtown east of Fifth Avenue, 22nd to 59th Street: Murray Hill, Turtle Bay, the United Nations, Sutton Place.

Shapes are the city's or, for new towers, the ones volunteers drew for OpenStreetMap; the curves and crowns that are missing there were added by hand from published descriptions.
Colours and the rhythm of windows are by eye and from descriptions, never surveyed. What is no more than a guess says so.
"""
import functools
import json
import os

import numpy as np
import shapely

from kit import shared, NAMES, STYLES, Building, Model, circle, modelled, plain, rect, sliced, style
from parts import parted
from rhythm import ruled

AREA, SEEN, SIDES = 'midtown-east', {}, {}
BRICK = dict(bay=2.5, floor=3.05, x=(.3, .7), y=(.27, .8), gloss=.5, vary=.7, deep=.2)   # old apartment houses and hotels
STONE = dict(bay=2.3, floor=3.6, x=(.28, .72), y=(.25, .82), gloss=.6, vary=.6, deep=.3)   # offices of the twenties
HOMES = dict(bay=3.2, floor=2.9, x=(.16, .84), y=(.26, .86), gloss=.6, vary=.8, deep=.2)   # towers with wide windows
GLASS = dict(bay=1.5, floor=3.9, x=(.04, .96), y=(.24, .98), shine=.35, gloss=1., vary=.25)
DARK = dict(bay=1.5, floor=3.85, x=(.1, .9), y=(.3, .98), shine=.15, gloss=.85, vary=.35)
LINES = dict(kind='bands', bay=1.5, floor=3.9, x=(.05, .95), y=(.42, .96), gloss=.8, vary=.4)


def calm(colour):
    """The low sun of the map is warm already: yellow and tan walls keep half of their colour, or they turn to butter, and brick is no redder than real brick, which sends back about twice as much red as green (from 1.82 times on, icons.js lays bricks on it). Blue glass keeps two thirds of its blue: the sky that it mirrors adds the rest. As bright as before."""
    red, green, blue = v = np.array([int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2
    if red > .05 and 1.82 < red / max(green, .001) < 5: new = np.array([red, red / (1.9 + (red / green - 1.82) * .3), red / min(red / blue, 2.3 + max(red / blue - 2.3, 0) * .35)]); new *= v @ (.3, .59, .11) / (new @ (.3, .59, .11)); return ''.join(f'{int(round(k * 255)):02x}' for k in np.clip(new, 0, 1) ** (1 / 2.2))
    c = np.array([int(colour[i:i + 2], 16) for i in (0, 2, 4)], float); grey = c @ (.3, .59, .11); return ''.join(f'{int(round(v)):02x}' for v in np.clip(grey + (c - grey) * (.5 if c[0] >= c[1] > c[2] and c[1] - c[2] > .8 * (c[0] - c[1]) else .65 if c[2] > c[0] and c[2] >= c[1] else .85 if c[1] > c[0] else 1.), 0, 255))


def wall(name, colour, glass='2c3034', sill=None, *more, **own):
    """A style, or the one that looks the same already."""
    colour, sill, glass, k = calm(colour), sill and calm(sill), calm(glass) if glass[4:] > glass[:2] else glass, {}
    for m in more: k.update(m)
    k.update(own); key = (colour, glass, sill, *sorted(k.items()))
    if key not in SEEN: SEEN[key] = style('east ' + name, colour, glass, sill, **k)
    return SEEN[key]


def solid(name, colour, **own): return wall(name, colour, '2c3034', None, kind='solid', **own)


def tower(name, bin_, main, foot=None, top=None, crown=None, roof=None, cuts=()):
    """The city's shape with `main` walls, others below foot = (height, style) and above top = (height, style), and `crown` on slopes."""
    tiers = ([foot] if foot else []) + ([(top[0], main), (999, top[1])] if top else [(999, main)]); return modelled(name, bin_, plain(*tiers, slope=crown, roof=roof), cuts=[*([foot[0]] if foot else []), *([top[0]] if top else []), *cuts])


def hatted(b):
    """461 Fifth Avenue ends in a pyramid of green copper with a lantern on it; the city's model has two boxes there, and the pyramid stands between them."""
    b.faces = [(s, p) for s, p in b.faces if p[:, 2].min() < 105.3]; green = solid('461 copper', '54827a'); rib = solid('461 lantern', '3f5552'); ring = lambda h: np.array([(-1.95 - h, 2.8 - h), (-1.95 + h, 2.8 - h), (-1.95 + h, 2.8 + h), (-1.95 - h, 2.8 + h)]) @ np.array([[np.cos(np.radians(GRID)), np.sin(np.radians(GRID))], [-np.sin(np.radians(GRID)), np.cos(np.radians(GRID))]]) @ b.R.T
    b.loft([(105.4, ring(6.7)), (112.4, ring(2.7))], green); b.prism(ring(2.6), 112.4, 114.6, rib, None, rib)
    # The steel trusses that hold it against the wind are to be seen in the middle bays: painted beams before glass. That they are there is known, how many storeys each spans is by eye.
    pane = wall('461 bay', '9d978b', '1d2a32', '6f6d66', bay=1.33, floor=3.8, x=(.03, .97), y=(.12, 1.), gloss=.9, vary=.35); white = solid('461 truss', 'b9b6ae'); turn = np.array([[np.cos(np.radians(GRID)), np.sin(np.radians(GRID))], [-np.sin(np.radians(GRID)), np.cos(np.radians(GRID))]]) @ b.R.T
    for a, c, out, tops in (((-12.25, 8.5), (-12.25, -2.3), (-1, 0), 88.9), ((-7., -7.55), (3.4, -7.55), (0, -1), 88.9), ((3.4, 13.9), (-2.5, 13.9), (0, 1), 88.9)):
        a, c, out = np.array(a), np.array(c), np.array(out); at = lambda s, z, d: (*((a + (c - a) * s + out * d) @ turn), z); low = tops - 34.2
        b.wall(at(0, 0, .08)[:2], at(1, 0, .08)[:2], low, tops, pane)
        for k in range(3):
            z0, z1 = low + 11.4 * k, low + 11.4 * (k + 1); b.beam(at(.02, z0, .3), at(.98, z1, .3), .5, white); b.beam(at(.98, z0, .3), at(.02, z1, .3), .5, white); b.beam(at(0, z1 - .3, .3), at(1, z1 - .3, .3), .55, white)
    return b


def offices():
    """Glass, steel and stone after 1945. Closest to a guess: the colours of 600, 605, 777 and 800 Third Avenue, 330 Madison, 505 Fifth and the Alexandria towers."""
    w = wall; white = w('280 park', 'a39f95', '1f262b', None, bay=1.75, floor=3.7, x=(.2, .8), y=(.22, .86), gloss=.7, vary=.4, deep=.55); granite = w('450 lex', '857870', '2a3a42', '6e635c', bay=1.6, floor=3.9, x=(.18, .82), y=(.26, .92), gloss=.85, vary=.4, deep=.2)
    return [
        tower('919 Third Avenue', 1038577, w('919 third', '2b2c2f', '1c2125', '262729', DARK, bay=1.45)),
        tower('One Dag Hammarskjold Plaza', 1037988, w('dag', '453b31', '1f1d1b', '3a3129', DARK, x=(.2, .85))),
        tower('Tower 49', 1035434, w('tower 49', '4b6560', '2c4a45', '3a5650', GLASS)),
        tower('600 Third Avenue', 1019483, w('600 third', '4a4a4c', '1e2327', '3c3c3f', DARK, x=(.16, .86))),
        tower('520 Madison Avenue', 1035727, w('520 madison', '6f4c45', '1d2124', None, bay=1.55, floor=3.85, x=(.2, .8), y=(.26, .84), shine=.12, gloss=.8, vary=.4, deep=.15)),
        tower('41 Madison Avenue', 1016749, w('41 madison', '2b2826', '20262a', '262422', DARK, x=(.05, .95))),
        tower('450 Lexington Avenue', 1085671, granite, (23, w('450 lex foot', 'aca390', '1d2226', None, bay=5.6, floor=17, x=(.26, .74), y=(.16, .86), gloss=.4, deep=.8)), (143, w('450 lex top', '857870', '3f5560', None, bay=1.6, floor=5, x=(.1, .9), y=(.1, .95), gloss=.9, night=.16))),
        tower('Swiss Bank Tower', 1082746, w('swiss', 'aea690', '262f36', '8d8570', STONE, floor=3.9, bay=2.9)),
        tower('300 Madison Avenue', 1085972, w('300 madison', '8a9090', '2c3a42', None, LINES, floor=4.1, y=(.38, .95), shine=.2)),
        tower('280 Park Avenue West', 1035440, white), tower('280 Park Avenue', 1035441, white),
        tower('3 Park Avenue', 1087537, w('3 park', '6b4035', '1b1b1c', '55352c', bay=1.7, floor=3.75, x=(.32, .8), y=(.24, .94), gloss=.7, vary=.4, deep=.5), top=(153, w('3 park top', '6b4035', '2e2724', None, bay=1.7, floor=16, x=(.3, .7), y=(.06, .92), gloss=.2, deep=.5, night=.27))),
        tower('800 Third Avenue', 1036446, w('800 third', '45464a', '1c2024', '38393c', DARK)),
        tower('605 Third Avenue', 1082153, w('605 third', '34383c', '181c20', '2b2f33', DARK, x=(.08, .92), y=(.34, .97))),
        tower('330 Madison Avenue', 1035348, w('330 madison', '6d8490', '2d4653', '4f6773', GLASS)),
        tower('399 Park Avenue', 1071457, w('399 park', '8a8f8a', '2a3a3b', '525c59', GLASS, x=(.07, .93), y=(.36, .98), shine=.25)),
        tower('633 Third Avenue', 1037174, w('633 third', '6a5f52', '232423', '56493f', GLASS, x=(.12, .88), y=(.4, .97), shine=.25, gloss=.85)),
        tower('Architects & Designers Building', 1036915, w('a&d', '857b69', '1e2326', None, bay=1.6, floor=3.7, x=(.24, .8), y=(.26, .84), gloss=.7, vary=.4, deep=.3)),
        tower('Two Grand Central Tower', 1036176, w('2 gct', '4f4d4b', '262d32', '3f3e3c', GLASS, y=(.34, .98), shine=.4)),
        tower('437 Madison Avenue', 1035455, w('437 madison', '97907c', '1e2224', '6c6654', bay=1.55, floor=3.8, x=(.26, .8), y=(.27, .96), gloss=.75, vary=.4, deep=.4)),
        tower('10 East 53rd Street', 1035709, w('10e53', '1d1f22', '191f24', '1b1d1f', DARK, x=(.04, .96), shine=.35)),
        tower('90 Park Avenue', 1017595, w('90 park', '7c8685', '2b383d', '5a6461', GLASS, x=(.08, .92), y=(.36, .97), shine=.3)),
        tower('900 Third Avenue', 1081162, w('900 third', 'a3a7a8', '2c373d', None, LINES, shine=.3, gloss=.95)),
        tower('540 Madison Avenue', 1035759, w('540 madison', '40352b', '251f1a', '382e25', DARK, shine=.3)),
        tower('100 Park Avenue', 1035319, w('100 park', 'b0aca3', '2d383f', None, LINES, floor=3.6, y=(.4, .9), gloss=.7)),
        tower('777 Third Avenue', 1038000, w('777 third', '8b9395', '283238', '5f686a', GLASS, x=(.1, .9), y=(.34, .97), shine=.25)),
        tower('320 Park Avenue', 1035464, w('320 park', 'a39c8c', '2c444a', '45565a', bay=1.6, floor=3.8, x=(.14, .86), y=(.2, .96), gloss=.9, vary=.3), top=(127, w('320 park top', '607b74', '3d5750', None, bay=1.6, floor=3, x=(.06, .94), y=(.08, .92), shine=.3, gloss=.9, night=.23))),
        tower('535 Madison Avenue', 1035747, w('535 madison', '6d7775', '2d3d3a', None, LINES, y=(.36, .97), shine=.25, gloss=.95)),
        tower('767 Third Avenue', 1037996, w('767 third', '5f4038', '1b1a1a', None, LINES, y=(.4, .94))),
        tower('510 Madison Avenue', 1088582, w('510 madison', '63767f', '2f434e', '45575f', GLASS, floor=4.)),
        tower('909 Third Avenue', 1038570, w('909 third', 'a09b8f', '161b1f', None, bay=2.45, floor=3.9, x=(.17, .83), y=(.17, .83), gloss=.7, vary=.3, deep=1.1), (31, w('909 third foot', '98938a', '1c2023', None, bay=9.8, floor=10.3, x=(.12, .88), y=(.62, .9), gloss=.5, deep=1.))),
        tower('450 Park Avenue', 1035780, w('450 park', '26272a', '1d2226', '222325', DARK, x=(.12, .92), shine=.3)),
        tower('641 Lexington Avenue', 1036482, w('641 lex', 'a6a094', '232b31', None, LINES, y=(.42, .88), floor=3.6, gloss=.7)),
        tower('860 & 866 United Nations Plaza', 1040072, w('860 un', '5b6666', '232d32', '2f3a3e', GLASS, bay=1.85, floor=3.2, y=(.18, .98), shine=.25)),
        tower('499 Park Avenue', 1037164, w('499 park', '26292d', '1e2429', '22262a', GLASS, y=(.3, .98), shine=.5)),
        tower('805 Third Avenue (Crystal Pavilion)', 1038243, w('805 third', '50585c', '252e34', '3c4347', GLASS, shine=.45)),
        tower('685 Third Avenue', 1037555, w('685 third', '6f848d', '324751', '4c6068', GLASS)),
        tower('717 Fifth Avenue (Corning Glass Building)', 1035776, w('corning', '4f6b62', '284540', '3c5750', GLASS, y=(.3, .98), shine=.45)),
        tower('Heron Tower', 1035753, w('heron', '8a857e', '232b31', '6c6760', STONE, bay=2.4, floor=3.8, every=3, thick=.2), (26, w('heron foot', '67635e', '1d2226', None, bay=4.8, floor=8, x=(.16, .84), y=(.1, .9), gloss=.6, deep=.5))),
        tower('871 United Nations Plaza (German House)', 1038921, w('german house', '9a9084', '3e5662', '7d756a', bay=1.7, floor=3.8, x=(.14, .86), y=(.2, .94), gloss=.95, vary=.3, shine=.1)),
        tower('Grand Hyatt New York', 1035383, w('hyatt', '64737a', '4a5a62', '505e65', GLASS, floor=3., x=(.05, .95), y=(.1, .96), shine=.6, gloss=1., vary=.12)),
        tower('Colgate-Palmolive Building', 1081146, w('colgate', '727e79', '293b39', '44524e', GLASS, y=(.4, .97), shine=.25)),
        tower('99 Park Avenue', 1019460, w('99 park', '7f8888', '232f34', None, bay=1.75, floor=3.7, x=(.2, .8), y=(.34, .84), shine=.3, gloss=.7, vary=.5)),
        tower('505 Fifth Avenue', 1035344, w('505 fifth', '4c5a56', '27413d', '3c4b47', GLASS, floor=4.1, y=(.16, .98))),
        hatted(tower('461 Fifth Avenue', 1071438, w('461 fifth', 'a8a193', '25313a', '8d8677', bay=1.6, floor=3.8, x=(.16, .84), y=(.26, .84), gloss=.85, vary=.4, deep=.15))),
        tower('Alexandria Center East Tower', 1091695, w('alexandria', 'a1aaac', '2f4655', '8b979b', GLASS, floor=4.3, y=(.33, .96), shine=.25)), tower('Alexandria Center West Tower', 1091697, 'east alexandria'),
        tower('Newman Vertical Campus', 1086514, w('baruch', '744c3b', '222b31', None, bay=3., floor=4.2, x=(.18, .82), y=(.3, .8), gloss=.7, vary=.5, deep=.15), crown=solid('baruch roof', '8d9396', shine=.35)),
    ]


def old():
    """Brick and stone before 1945. Closest to a guess: where the stone foot of each one ends, and the browns of 521 and 535 Fifth, 200 Madison and 125 Park."""
    w = wall; tudor = w('tudor', '6e4636', '1f2326', None, BRICK, bay=2.35, floor=2.85); base = w('tudor foot', 'a89b7c', '1f2326', None, BRICK, floor=4.2, y=(.2, .78)); crown = w('tudor top', '8b7358', '1f2326', '7a6049', BRICK, floor=3.4, y=(.2, .8), night=.05); slate = solid('slate', '4a4c4f'); lime = w('lime foot', 'aca28d', '1c2023', None, STONE, bay=3.2, floor=5., y=(.18, .8))
    return [
        tower('295 Madison Avenue (Lefcourt Colonial)', 1035321, w('lefcourt', '8a775f', '1b1d1f', '756249', STONE, bay=2.1), crown=solid('lefcourt top', 'a89a7b', night=.07)),
        tower('515 Madison Avenue (DuMont Building)', 1035728, w('dumont', '988871', '1d2124', '7a6a54', STONE, bay=2.2, every=3, thick=.2), (15, lime)),
        tower('444 Madison Avenue (Newsweek Building)', 1035454, w('newsweek', 'a0937b', '1d2124', '7c6e58', STONE, bay=2., every=3, thick=.18)),
        tower('275 Madison Avenue (Johns-Manville Building)', 1017597, w('manville', 'aba698', '1b1f23', '3a3632', STONE, bay=2.2, x=(.27, .73), y=(.3, .88)), (14, w('black foot', '1f1f21', '1c2024', None, STONE, bay=4.4, floor=7, x=(.16, .84), y=(.06, .9), shine=.35))),
        tower('Daily News Building', 1037546, w('daily news', 'bab5a8', '1a1d21', '5a3a30', bay=1.95, floor=3.65, x=(.27, .73), y=(.32, .9), gloss=.6, vary=.6, deep=.35)),
        tower('Ritz Tower', 1036903, w('ritz', '9e8f79', '1d2125', None, BRICK, bay=2.6, floor=3.3), (30, lime)),
        tower('708 Third Avenue (Daily Commerce Building)', 1036177, w('708 third', '9d907a', '1c1f22', '6a5f4b', STONE, bay=2.)),
        tower('Metropolitan Life North Building', 1088910, w('metlife north', 'b2a997', '1e2328', '8f8672', STONE, bay=2.5, floor=4.05, x=(.3, .7)), (17, w('metlife north foot', 'b2a997', '1a1f23', None, STONE, bay=6.4, floor=17, x=(.28, .72), y=(.1, .82), deep=1.1, night=.09))),
        tower('Shelton Hotel', 1036232, w('shelton', '8a7b64', '1b1e21', None, BRICK, bay=2.3, floor=3.2), (14, lime), crown=solid('shelton roof', '6a5242')),
        tower('Graybar Building', 1035385, w('graybar', '958871', '1c2023', '7b6d58', STONE), (20, lime)),
        tower('River House', 1040155, w('river house', '988870', '1c2024', None, BRICK, bay=2.8, floor=3.2), (12, lime)),
        tower('200 Madison Avenue', 1017122, w('200 madison', 'a1937b', '1d2125', None, STONE, bay=2.5), (24, lime)),
        tower('125 Park Avenue (Pershing Square Building)', 1036151, w('125 park', '77664f', '1c1f22', None, STONE, bay=2.7), (22, lime)),
        tower('Woodstock Tower', 1038656, tudor, (9, base), (88, crown), slate), tower('Windsor Tower', 1038647, tudor, (9, base), (74, crown), slate), tower('Tudor Tower', 1038655, tudor, (9, base), (71, crown), slate), tower('Prospect Tower', 1038660, tudor, (9, base), (69, crown), slate), tower('Hotel Tudor', 1038651, tudor, (9, base), crown=slate),
        tower('Lexington Hotel', 1036219, w('lexington', '80694f', '1d2023', None, BRICK), (12, lime), crown=solid('lexington roof', '5a7266')),
        tower('Beekman Tower', 1040076, w('beekman', '7d5f47', '1a1c1f', '664a39', BRICK, bay=2.1, x=(.32, .68), y=(.22, .86), deep=.4), top=(76, w('beekman top', '84694f', '1a1c1f', '6a513d', bay=2.1, floor=8, x=(.3, .7), y=(.08, .86), gloss=.4, deep=.6, night=.16))),
        tower('1 Park Avenue', 1018472, w('1 park', 'b0a388', '1e2328', None, STONE, bay=2.6)),
        tower('The Benjamin', 1036452, w('benjamin', '8a7860', '1d2023', None, BRICK), (13, lime)),
        tower('St. Regis', 1035762, w('st regis', 'b1a892', '1e2328', None, STONE, bay=2.7, floor=3.7, x=(.3, .7)), crown=w('st regis roof', '5d6961', '1c2024', None, bay=3.4, floor=4., x=(.34, .66), y=(.2, .75), gloss=.3)),
        tower('521 Fifth Avenue', 1035355, w('521 fifth', '9c8c72', '1c2023', '7f6f56', STONE)), tower('535 Fifth Avenue', 1035366, w('535 fifth', '9a8d77', '1c2023', None, STONE, bay=2.5)),
        tower('745 Fifth Avenue (Squibb Building)', 1036079, w('squibb', 'b8b3a5', '1e2327', '9a9587', STONE, bay=2.2), (11, w('black foot', '1f1f21', '1c2024', None, STONE, bay=4.4, floor=7, x=(.16, .84), y=(.06, .9), shine=.35))),
    ]


def homes():
    """Apartment towers after 1945. The window sizes are a guess for all of them, and the colours for the Galleria, the Sovereign, the Excelsior, Plaza 400 and the Horizon."""
    w = wall; waterside = w('waterside', '75543f', '20262b', None, HOMES, floor=2.8, x=(.2, .8)); kips = w('kips bay', '9f9379', '1c2227', None, bay=1.75, floor=2.85, x=(.13, .87), y=(.14, .9), gloss=.7, vary=.9, deep=.7)
    return [
        tower('Sky House', 1087726, w('sky house', '5a382f', '262f35', None, HOMES, bay=2.9, floor=3.1, x=(.18, .82), y=(.2, .88))),
        tower('100 United Nations Plaza', 1039205, w('100 un', '7b7267', '242d33', '6c645b', HOMES, bay=3.4)),
        tower('The Galleria', 1036926, w('galleria', '857b69', '232324', '6c6353', bay=3.2, floor=3.05, x=(.12, .88), y=(.2, .9), gloss=.8, vary=.5, deep=.35)),
        tower('The Sovereign', 1040637, w('sovereign', 'a59c8a', '232a2f', None, HOMES)),
        tower('The Excelsior', 1039997, w('excelsior', 'bfb9aa', '232b31', None, HOMES)),
        tower('Dag Hammarskjold Tower', 1037607, w('dag tower', '6a4f43', '202528', None, HOMES, bay=2.9)),
        tower('Plaza 400', 1040460, w('plaza 400', 'b5ad9d', '232b31', None, HOMES)),
        tower('The Horizon', 1076168, w('horizon', '947c63', '232b31', None, HOMES, bay=2.8)),
        tower('10 Waterside Plaza', 1083706, waterside), tower('20 Waterside Plaza', 1083709, waterside), tower('30 Waterside Plaza', 1083710, waterside), tower('40 Waterside Plaza', 1083712, waterside),
        tower('325 Fifth Avenue', 1087309, w('325 fifth', '6f7f87', '34474f', '596a72', GLASS, floor=3.15, shine=.3)),
        tower('425 Fifth Avenue', 1085975, w('425 fifth', 'c2baa4', '2b373f', '9c8850', bay=2.7, floor=3.15, x=(.22, .78), y=(.26, .9), gloss=.75, vary=.5, deep=.2)),
        tower('400 Park Avenue South', 1089699, w('400 pas', '687c86', '324853', '51656f', GLASS, bay=1.4, floor=3.3, y=(.1, .98), shine=.5)),
        tower('50 United Nations Plaza', 1089803, w('50 un', '838f93', '334a54', None, LINES, floor=3.6, y=(.24, .98), shine=.45, gloss=1.)),
        tower('Kips Bay Towers South', 1083120, kips), tower('Kips Bay Towers North', 1083119, kips),
    ]


# ---------------------------------------------------------------- shapes that need more than the city's model

GRID = -29.24   # own axes: x along the cross streets toward the river, y uptown. The faces of the city's model point inward, so in a look() for modelled() n[0] < 0 is an east wall and n[1] < 0 a north one
def block(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def moved(outline, dx, dy): return [(x + dx, y + dy) for x, y in outline]
def grown(outline, k, x=0., y=0.): return [(x + (a - x) * k, y + (b - y) * k) for a, b in outline]


def trimmed(b, of, band, high, least=2.5):
    """Gives the upright walls in style `of` a strip of another style along their top, `high` metres tall."""
    out = []
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); z = p[:, 2]
        if s == NAMES[of] and abs(n[2]) < .05 * np.linalg.norm(n) and np.ptp(z) > 1.8 * high and np.ptp(p[:, 0]) + np.ptp(p[:, 1]) > least and (np.abs(z - z.max()) < .1).sum() > 1: low, up = sliced(p, z.max() - high); out += [(s, low), (NAMES[band], up)]
        else: out.append((s, p))
    b.faces = out; return b


def tiers(name, bin_, steps, look, eps=.45):
    """The city's shape made simpler: for each (low, high) one outline round everything that reaches `high`."""
    faces, _, c = Model.read(bin_); b = Building(name, *c, GRID); flat = [(p[:, 2].mean(), shapely.make_valid(shapely.Polygon((p[:, :2] - c) @ b.R.T))) for p in faces if np.ptp(p[:, 2]) < .3 and p[:, 2].mean() > 3]
    for i, (low, high) in enumerate(steps):
        g = shapely.simplify(shapely.buffer(shapely.buffer(shapely.union_all([q for z, q in flat if z > high - 1]), .3), -.3), eps)
        for q in shapely.get_parts(g):
            if q.geom_type == 'Polygon' and q.area > 30: b.prism(np.array(q.exterior.coords)[:-1], low, high, look if isinstance(look, str) else look[i])
    return b


def park_425():
    """Foster's tower of 2022: three glass blocks, each narrower, on slanted columns, and a core whose three fins stand above the roof. Heights and widths from OpenStreetMap."""
    b = Building('425 Park Avenue', -1775.6, 3379.4, GRID); glass = wall('425 park', '5f6e74', '2c3c44', '4a585e', GLASS, floor=4.1); gap = wall('425 park gap', '2e393f', '1f2a30', None, GLASS, floor=5., shine=.3, night=.23); core = solid('425 park core', 'b0b2b2', night=.05); roof = None
    for x0, y, low, high, look in ((-19, 28, 0, 45, glass), (-15.5, 18.5, 45, 55, gap), (-15.5, 23.5, 55, 110, glass), (-11.5, 13.5, 110, 120, gap), (-11.5, 19, 120, 219, glass)): b.prism(block(x0, 7, -y, y), low, high, look, roof)
    for y, low, high in ((26, 0, 45), (21, 45, 110), (17, 110, 219)): b.prism(block(7, 17.6, -y, y), low, high, lambda a: core, roof)
    for y in (-9, 0, 9): b.prism(block(7, 17.6, y - 3.4, y + 3.4), 219, 242, core, roof); b.prism(block(7.4, 17.2, y - 1, y + 1), 242, 262.2, core, roof)
    for y in (-4.5, 4.5): b.prism(block(17.6, 17.9, y - 1.1, y + 1.1), 12, 219, glass, roof)
    for (x0, y0), (x1, y1), low, high in (((-19, 28), (-15.5, 23.5), 45, 55), ((-15.5, 23.5), (-11.5, 19), 110, 120)):   # slanted columns
        n = 6; at = np.linspace(-1, 1, n + 1)
        for i in range(n):
            up = i % 2 == 0; b.beam((x0 + .6, at[i] * (y0 - 1) if up else at[i] * (y1 - .5), low if up else high), (x1 + .3 if up else x0 + .6, at[i + 1] * (y1 - .5) if up else at[i + 1] * (y0 - 1), high if up else low), .7, core) if up else b.beam((x1 + .3, at[i] * (y1 - .5), high), (x0 + .6, at[i + 1] * (y0 - 1), low), .7, core)
        for s in (-1, 1): m = (x0 + 6) / 2 - 2; b.beam((x0 + .8, s * (y0 - .6), low), (m, s * (y1 - .5), high), .7, core); b.beam((m, s * (y1 - .5), high), (5, s * (y0 - .6), low), .7, core)
    return b


def ibm():
    """590 Madison Avenue: five sides of grey-green granite with level bands of glass, the corner at 57th Street cut away over the entrance, and the glass garden with its saw-tooth roof."""
    b = Building('590 Madison Avenue (IBM Building)', -1948.5, 3566.1, GRID); stone = wall('ibm', '4b5656', '181f1f', None, LINES, floor=4.15, y=(.46, .84), shine=.12, gloss=.9, vary=.25); plain_ = solid('ibm stone', '4b5656', shine=.1); lobby = wall('ibm lobby', '3f4846', '37454a', None, GLASS, bay=3, floor=6.5, night=.23); green = wall('ibm garden', 'a7adab', '526663', None, bay=2.2, floor=2.2, x=(.06, .94), y=(.06, .94), shine=.2, gloss=1., vary=.15, night=.16)
    full = [(-20, 16), (15, -19), (29, -19), (28, 31), (-21, 30)]; cut = [(-20, 16), (15, -19), (29, -19), (28.4, 15), (12, 30.7), (-21, 30)]
    b.prism(cut, 0, 13, [stone, stone, stone, lobby, stone, stone], False); b.face([(28, 31, 13), (28.4, 15, 13), (12, 30.7, 13)], plain_); b.prism(full, 13, 177, stone, False); b.prism(full, 177, 184, plain_)
    edge = lambda y: min(15, -4 - y); ys = np.linspace(-30.5, 16, 7)
    for y0, y1 in zip(ys, ys[1:]):
        q = [(-21, y0, 0), (edge(y0), y0, 0), (edge(y1), y1, 0), (-21, y1, 0)]; up = lambda k, z: (*q[k][:2], z)
        b.face([up(0, 14), up(1, 14), up(2, 21), up(3, 21)], green); b.face([up(2, 14), up(3, 14), up(3, 21), up(2, 21)], green); b.face([up(3, 0), up(0, 0), up(0, 14), up(3, 21)], green)
        if y0 < -19: b.face([up(1, 0), up(2, 0), up(2, 21), up(1, 14)], green)
    b.wall((-21, -30.5), (15, -30.5), 0, 14, green); return b


def un_plaza():
    """Roche's two hotels: one skin of blue-green mirror panels, four to a floor, folded at 45 degrees where the towers step back."""
    skin = wall('un plaza', '5d787b', '33565d', None, bay=1.45, floor=.95, x=(.045, .955), y=(.07, .93), shine=.5, gloss=1., vary=.14); dark = wall('un plaza foot', '4f696c', '253a3f', None, bay=2.9, floor=4.4, x=(.04, .96), y=(.05, .92), shine=.4, gloss=.95, vary=.3, night=.18)
    a = Building('One United Nations Plaza', -1619, 2280.3, GRID); ring = lambda y, c: [(-26.5, -19), (26.5 - c, -19), (26.5, -19 + c), (26.5, y), (1.4 - y, y), (-8.4, 9.8), (-26.5, 9.8)]
    a.prism([(-26.5, -19), (17.5, -19), (26.5, -10), (26.5, 11.7), (-3.9, 11.7), (-3.9, 19), (-12, 19), (-12, 15), (-26.5, 15)], 0, 7, dark, skin); a.loft([(7, ring(7, 9)), (40, ring(7, 9)), (45.2, ring(7, 4.5)), (49.8, ring(2.4, .01)), (105.8, ring(2.4, .01)), (108.9, ring(-.7, .01)), (154.3, ring(-.7, .01))], skin, None)
    c = Building('Two United Nations Plaza', -1657.4, 2313.6, GRID); ring = lambda x, y: [(x, -29.5), (-4.8, -29.5), (13.2, -10.8), (13.2, y), (x, y)]
    c.prism([(-23, -29.5), (14, -29.5), (23.2, -20), (23.2, 29.5), (-23.2, 29.5)], 0, 9, dark, skin); c.loft([(9, ring(-14.5, 29.5)), (33.5, ring(-14.5, 29.5)), (42, ring(-14.5, 21)), (105.6, ring(-14.5, 21)), (115.1, ring(-5, 21)), (151.1, ring(-5, 21))], skin, None); return [a, c]


def lexington_425():
    """Jahn's eight-sided shaft of 1987 that opens at the top like a capital. How far the crown leans out is an estimate."""
    b = Building('425 Lexington Avenue', -2109.3, 2474., GRID); foot = [(-17.9, -28.8), (18.9, -28.6), (18.9, -20.3), (23.4, -15.3), (23.3, 28.8), (-18.1, 28.7), (-20.5, 26), (-20.5, 17.1), (-23.4, 17.1), (-23.3, -17.3), (-20.3, -17.3), (-20.3, -26.5)]; eight = [(-4.2, -25.7), (13, -25.7), (23.4, -15.3), (23.4, 15.3), (13.5, 25.2), (-4, 25.2), (-17.4, 11.6), (-17.4, -11.8)]
    glass = wall('425 lex', '947b73', '36565a', '556763', bay=3.1, floor=3.9, x=(.13, .87), y=(.16, .97), shine=.2, gloss=1., vary=.2); base = wall('425 lex foot', '9b857c', '2a4144', None, bay=3.1, floor=4.2, x=(.2, .8), y=(.2, .88), gloss=.9, vary=.3); top = wall('425 lex top', '947b73', '446468', None, bay=3.1, floor=5., x=(.1, .9), y=(.05, .95), shine=.25, gloss=1., vary=.15, night=.16)
    at = lambda k: grown(eight, k, 3, 0); b.prism(foot, 0, 29.5, base); b.loft([(29.5, at(.88)), (110, at(.88))], glass); b.loft([(110, at(.88)), (125, at(1.07)), (127.5, at(1.07))], top, None); b.prism(at(.62), 127.5, 134.2, top); return b


def copper():
    """The two American Copper towers bend toward each other at the bridge (floors 27 to 29). Copper on the north and south sides, glass on the east and west ones; four metres of bend is an estimate."""
    metal = wall('copper', '4b3c33', '232a2e', '3e342d', bay=3.1, floor=3.1, x=(.2, .78), y=(.14, .93), shine=.18, gloss=.9, vary=.7, deep=.12); glass = wall('copper glass', '6a757a', '33464f', '4b555a', GLASS, floor=3.1, y=(.14, .98), shine=.4); pool = wall('copper bridge', '6a757a', '466068', None, GLASS, floor=3.7, night=.23); out = []
    for name, x, y, (x0, x1, y0, y1), high, dx, dy, (r0, r1, r2, r3), top in (('American Copper Building West', -1872.9, 1621.7, (-36, 18, -4, 14), 154, 3.4, -2.4, (-16, 4, -3, 10), 164.7), ('American Copper Building East', -1849.2, 1579.9, (-23, 23, -10, 10), 132.5, -3.4, 2.4, (-12, 5, -2, 9), 143.1)):
        b = Building(name, x, y, GRID); o = block(x0, x1, y0, y1); b.loft([(0, o), (88, moved(o, dx, dy)), (high, o)], [metal, glass, metal, glass], None); b.prism(block(r0, r1, r2, r3), high, top, metal)
        if high == 154: b.prism([(20, -5), (24, -15), (36, -15), (29, 1), (21.4, 11)], 82, 93.6, pool, metal, metal)
        out.append(b)
    return out


def turkish_house():
    """Crescent and tulip: the glass sides sweep in and out again and open toward the top. The size of the curve is an estimate."""
    b = Building('Turkish House', -1563.8, 2374., GRID); glass = wall('turkish', '8b979a', '345058', '67767b', GLASS, bay=1.6, floor=4., shine=.4); foot = wall('turkish foot', 'a39d90', '2c3c45', None, bay=3.2, floor=4.5, x=(.12, .88), y=(.2, .9), shine=.1, gloss=.9, vary=.3); rings = []
    for z in np.linspace(0, 171, 10): t = z / 171; s = -3.2 * np.sin(np.pi * min(t / .8, 1)) + (2.6 * ((t - .8) / .2) ** 1.4 if t > .8 else 0); w = 1.8 * max(0, (t - .72) / .28) ** 1.5; rings.append((z, [(-8, -6 - w), (19 + s, -6 - w), (20.2 + s, -.5), (18.4 + s, 5 + w), (-4, 5 + w), (-8, 3)]))
    b.loft(rings, glass, None); b.prism(block(-24, -7.5, -12, -3), 0, 80, foot); b.prism(block(-24, -5, -3, 5), 0, 48, foot); b.prism(block(-24, 23.5, 5, 12), 0, 30, foot); return b


def madison_house():
    """Many-cornered tower of white ribs; the crown breaks up into slanting planes. The crown's slopes are estimates."""
    b = Building('Madison House', -2953.5, 1745.6, GRID); ribs = wall('madison house', 'b5b5b1', '33434c', '8e908e', bay=3.3, floor=3.45, x=(.14, .86), y=(.1, .95), shine=.05, gloss=1., vary=.4, deep=.35); o = [(-2, -26), (-2, 4), (-10, 12), (-18, 12), (-18, 3), (-26, -3), (-26, -23), (-13, -23), (-13, -26)]
    top = [245, 236, 243, 234, 241, 233, 243, 235, 241]; b.prism(o, 0, 226, ribs)
    for (p, h), (q, k) in zip(zip(o, top), zip(o[1:] + o[:1], top[1:] + top[:1])): b.face([(*p, 226), (*q, 226), (*q, k), (*p, h)], ribs)
    return b


def centrale():
    """138 East 50th Street: cream and chocolate ribs in chevrons that fold back in steps near the top."""
    b = Building('The Centrale', -1844., 2893.5, GRID); ribs = wall('centrale', 'a2977f', '2b363c', '44342b', bay=1.6, floor=3.7, x=(.22, .78), y=(.3, .97), gloss=.95, vary=.4, deep=.35); foot = wall('centrale foot', '6c6355', '2a2520', None, bay=.8, floor=7.5, x=(.35, .65), y=(.04, .96), gloss=.3, vary=.1, deep=.4)
    o = lambda x, y, k=0.: [(-x, -y), (0, -y - k), (x, -y), (x + k, 0), (x, y), (0, y + k), (-x, y), (-x - k, 0)]
    b.prism(o(15, 11), 0, 30, foot); b.loft([(30, o(14.4, 10.4, .8)), (100, o(14.4, 10.4, 0)), (170, o(14.4, 10.4, .8)), (190, o(13.2, 9.6, .2)), (214, o(12.6, 9., .8)), (222, o(11., 7.6, .2)), (245, o(10.4, 7., .6))], ribs, None); return b


def sutton():
    """Sutton Tower, 430 East 58th Street: a slim square frame of pale stone, open at the top."""
    b = Building('Sutton Tower', -953.1, 3140.7, GRID); frame = wall('sutton', 'a8a08f', '2d3840', '7c6d54', bay=3., floor=3.5, x=(.15, .85), y=(.1, .93), gloss=1., vary=.4, deep=.4); top = wall('sutton top', 'a8a08f', '23292f', None, bay=6., floor=9., x=(.12, .88), y=(.04, .86), gloss=.6, vary=.2, deep=1.2, night=.23); o = block(-12, 12, -12, 12); b.prism(o, 0, 240, frame, False); b.prism(o, 240, 258, top); return b


def square_park():
    """Madison Square Park Tower (45 East 22nd Street) widens upward on a small granite base."""
    b = Building('Madison Square Park Tower', -3155.1, 1109.3, GRID); glass = wall('45 e 22', '7f8d94', '395058', '64767e', GLASS, floor=3.6, y=(.13, .98), shine=.45); granite = wall('45 e 22 foot', '86817a', '232b30', None, STONE, bay=2.6, floor=4.6)
    b.prism([(-6, -14), (17, -14), (16, 14), (0, 14), (0, 11), (-7, 11)], 0, 15, granite); b.loft([(15, block(-7, 14, -11, 5)), (40, block(-8, 14, -11, 5)), (62, block(-14.5, 14, -11.3, 4.5)), (237, block(-17, 15.5, -13, 6.5))], glass, None); return b


def selene():
    """100 East 53rd Street: the long sides ripple in shallow upright waves."""
    b = Building('Selene (100 East 53rd Street)', -1810.3, 3142.5, GRID); glass = wall('selene', '767069', '434f55', '5f5b56', GLASS, bay=1.7, floor=3.7, y=(.16, .98), shine=.45); y = np.linspace(-15, 15, 13); w = lambda x, s: [(x + s * (.75 if i % 2 else -.15), v) for i, v in enumerate(y)]
    b.prism(np.array([*w(2, 1), *w(-16, -1)[::-1]]), 0, 217, glass); b.prism(block(2.8, 16, -15, 15), 0, 45, glass); return b


def east_57th_252():
    """Curved like a glass vase: the long sides draw in at the waist, the corners swell. How much is an estimate."""
    b = Building('252 East 57th Street', -1342., 3229.8, GRID); glass = wall('252 e 57', '93a0a4', '385058', '6a7b82', LINES, bay=1.6, floor=3.6, y=(.2, .97), shine=.4, gloss=1.); t = np.arange(36) / 36 * 2 * np.pi; p = np.c_[np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .42 * 13.5, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .42 * 24]
    def at(k): q = p.copy(); q[:, 0] *= 1 - k * np.exp(-(p[:, 1] / 9) ** 2); q[:, 1] *= 1 - .45 * k * np.exp(-(p[:, 0] / 5) ** 2); return q + (-.5, 4)
    b.prism(block(-16.5, 16.5, -30.5, 30.5), 0, 20, glass); b.loft([(20, at(.22)), (120, at(.1)), (218, at(.26))], glass, None); return b


def rose_hill():
    """30 East 29th Street: a bronze-coloured net of ribs, shoulders at 155 m and a crown that glows at night. Heights from OpenStreetMap."""
    b = Building('Rose Hill', -2933.8, 1572.3, GRID); ribs = wall('rose hill', '524539', '232a2f', '433830', bay=3., floor=3.3, x=(.16, .84), y=(.12, .94), shine=.1, gloss=.9, vary=.6, deep=.3); peak = wall('rose hill top', '5c5041', '4c4436', None, bay=3., floor=12, x=(.18, .82), y=(.05, .92), shine=.1, gloss=.5, vary=.2, deep=.4, night=.41)
    b.prism(block(-14, 16, -15, 15), 0, 13, ribs); b.prism(block(-14, 16, -5, 9), 13, 146, ribs); b.prism(block(-14, 16, -5, 9), 146, 155, peak); b.prism(block(-11, 12, -4.8, 8.8), 155, 183, ribs); b.prism(block(-11, 12, -4.8, 8.8), 183, 195, peak); return b


def one_madison():
    """23 East 22nd Street: a slim dark shaft with six glass boxes hung on its corner."""
    b = Building('One Madison', -3222.5, 1163.7, GRID); shaft = wall('one madison', '3c3b3c', '222b30', '333233', GLASS, bay=1.7, floor=3.5, shine=.25); pod = wall('one madison box', '7f8e94', '3e535f', '64757c', GLASS, bay=1.7, floor=3.5, y=(.12, .98), shine=.35); b.prism(block(-13, 2, 9, 25), 0, 188, shaft); b.prism(block(-13, 11, -1, 29), 0, 20, shaft); b.prism(block(3, 13, -29, -1), 0, 26, shaft)
    for low in (21.5, 46, 70.5, 95, 119.5, 144): b.prism([(2, 11), (5, 11), (4.6, 27.4), (-10, 27.4), (-10, 25), (2, 25)], low, low + 21, pod, pod, pod)
    return b


def first_685():
    """Meier's black glass slab with a gap cut through it two thirds of the way up."""
    b = Building('685 First Avenue', -1804.1, 1930.6, GRID); glass = wall('685 first', '24272b', '1b242a', '1f2226', GLASS, bay=1.8, floor=3.2, y=(.1, .98), shine=.4); gap = wall('685 first gap', '14161a', '181d22', None, DARK, floor=3.2, night=.09); o = block(-16.5, 12, -30, 26); b.prism(block(-16.5, 17, -30, 30), 0, 7.2, glass); b.prism(o, 7.2, 88, glass); b.prism(block(-13, 9, -26, 22), 88, 95, gap, False); b.prism(o, 95, 140, glass, None, glass); return b


def east_31st_30():
    """Slim white piers that cross at the top like pointed arches."""
    b = Building('30 East 31st Street', -2869.6, 1716., GRID); piers = wall('30 e 31', 'b8b3a5', '2b343b', '565049', bay=1.85, floor=3.4, x=(.2, .8), y=(.12, .95), gloss=.95, vary=.4, deep=.4); arches = wall('30 e 31 top', 'b8b3a5', '2b343b', None, bay=3.7, floor=8., kind='net', every=3.4, thick=.13, x=(0, 1), y=(.1, .96), gloss=.9, vary=.3, night=.16); o = block(-4, 7.5, -6, 11); b.prism(o, 0, 122, piers, False); b.prism(o, 122, 146, arches); b.prism(block(-4, 7.5, -15, 15), 0, 9, piers); return b


def park_500():
    """The Pepsi-Cola Building of 1960, aluminium and clear glass on set-back columns, and the granite and glass tower behind it (1984)."""
    b = Building('500 Park Avenue (Pepsi-Cola Building)', -1730.3, 3658.2, GRID); pepsi = wall('pepsi', '989ea0', '37464a', None, LINES, bay=3.95, floor=3.42, x=(.03, .97), y=(.2, .96), shine=.3, gloss=1., vary=.5); under = wall('pepsi foot', '2f3639', '232d32', None, GLASS, bay=3.9, floor=6, night=.23); granite = wall('500 tower', '857062', '1f262a', None, bay=2.9, floor=3.3, x=(.2, .8), y=(.2, .84), gloss=.8, vary=.4, deep=.35); glass = wall('500 tower glass', '7a736b', '2f3d42', None, LINES, bay=1.5, floor=3.3, y=(.2, .95), shine=.2, gloss=1.)
    b.prism(block(-10, 27, -8, 6), 0, 6, under, False); b.prism(block(-10, 31, -11, 9), 6, 40, pepsi, None, pepsi); b.prism(block(-11, 24, -15, -11), 0, 40, granite); b.prism(block(-11, 19, -15, -6), 40, 52, granite)
    b.prism(block(-31, -9, -6, 14), 0, 135, lambda a: granite if a < 45 or 45 < a < 135 or a > 315 else glass); b.prism(block(-29, -12, -4, 12), 135, 142, granite); return b


def fuller():
    """The Fuller Building, 1929. Known (landmark report LP-1460): black granite below, pale limestone above; wide groups of windows with sill and lintel courses that run right round; the tower six bays wide, the two in the middle deeper, between broad piers with a slender one between them; black and white triangles along the top steps. By eye: colours, widths, how high the bands of triangles are."""
    c = '9d9685'; stone = wall('fuller', c, '262a2d', '8d887c', bay=2.05, floor=3.7, x=(.13, .87), y=(.26, .76), every=-4, thick=.32, gloss=.6, vary=.6, deep=.3); one = wall('fuller single', c, '262a2d', '8d887c', bay=2.75, floor=3.7, x=(.25, .75), y=(.26, .76), gloss=.6, vary=.6, deep=.3); middle = wall('fuller middle', 'a69f8e', '222629', '5a574f', bay=2.8, floor=3.7, x=(.17, .83), y=(.2, .84), gloss=.6, vary=.5, deep=.8)
    black = wall('fuller foot', '1d1d1f', '24231f', None, bay=4.6, floor=7.6, x=(.16, .84), y=(.05, .92), shine=.3, gloss=.7, deep=.4); art = wall('fuller art', '24231f', 'b9b4a8', None, bay=1.5, floor=3.0, kind='net', every=3., thick=.16, x=(0, 1), y=(0, 1), gloss=.1, vary=0., night=.05)
    b = modelled('Fuller Building', 1036061, plain((23, black), (999, stone)), cuts=[23]); ruled(b, 'east fuller', [(66., lambda w: stone if w > 5.5 else one), (999, lambda w: [(5.4, one), (5.6, middle), (5.4, one)] if w > 13 else one)]); [trimmed(b, k, 'east fuller art', 1.8, 6) for k in (stone, one, middle)]
    upright = lambda p: abs(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0)[2]) < .5; b.faces = [(NAMES['east fuller art'] if s in (NAMES[stone], NAMES[one], NAMES[middle]) and p[:, 2].min() > 143 and upright(p) else s, p) for s, p in b.faces]; return b


def french():
    """Russet brick, bands of coloured tile along every step, and the rising sun on the north and south of the water tower."""
    brick, trim = wall('french', '74574a', '1d1f22', '573c31', STONE, bay=2.2, floor=3.55), wall('french trim', '93795a', '1f1b18', '6b4236', bay=1.1, floor=1.5, x=(.24, .76), y=(.3, .75), gloss=.2, vary=0., night=.05); green, gold, red = solid('french green', '3f6a4b', night=.11), solid('french gold', 'b88d3c', night=.16), solid('french red', '8f3a26', night=.14)
    b = modelled('Fred F. French Building', 1035389, plain((14, wall('french foot', 'a79678', '1d1f22', None, STONE, bay=3.4, floor=7., x=(.2, .8), y=(.1, .85))), (116, brick), (999, solid('french slab', '96725a'))), cuts=[14, 116]); trimmed(b, 'east french', 'east french trim', 1.5, 3)
    for s, y in ((1, 2.95), (-1, -5.35)):
        m, low, w, h = -5.1, 117.6, 8.4, 9.8; at = lambda u, z, out: (m - s * u, y + s * out, z); b.face([at(-w, low, 0), at(w, low, 0), at(w, low + h, 0), at(-w, low + h, 0)], green); ray = np.radians(np.linspace(0, 180, 15)); far = [min(w * .97 / max(abs(np.cos(r)), 1e-6), h * .95 / max(np.sin(r), 1e-6)) for r in ray]
        for i in range(0, 14, 2): b.face([at(0, low, .12), at(far[i] * np.cos(ray[i]), low + far[i] * np.sin(ray[i]), .12), at(far[i + 1] * np.cos(ray[i + 1]), low + far[i + 1] * np.sin(ray[i + 1]), .12)], red if i % 4 else gold)
        b.face([at(3.1 * np.cos(r), low + 3.1 * np.sin(r), .24) for r in np.linspace(0, np.pi, 9)], gold)
    return b


def sherry():
    """The Sherry-Netherland's steep roof with its lantern and spire, 171 m in all; the city's model ends in a flat top. The roof's slopes are estimates."""
    brick, slate, lime = wall('sherry', 'a18e73', '1e2225', None, BRICK, bay=2.6, floor=3.2), wall('sherry roof', '4f5f55', '1e2225', None, bay=3.4, floor=7., x=(.36, .64), y=(.12, .5), gloss=.3, night=.05), wall('lime foot', 'aca28d', '1c2023', None, STONE, bay=3.2, floor=5., y=(.18, .8))
    b = modelled('The Sherry-Netherland', 1040751, lambda z, n, c, lo, hi, a: False if lo > 127 else None if abs(n[2]) > .5 else lime if hi < 16 else brick, cuts=[15, 128]); o = [(-14.3, -5.2), (-10.5, -8.7), (1, -8.7), (7, -2.6), (7, 2.6), (1, 8.7), (-10.5, 8.7), (-14.3, 5.2)]; at = lambda k: grown(o, k, -3.7, 0)
    b.flat(at(1), 128); b.prism(at(.93), 128, 133, brick, False); b.loft([(133, at(.98)), (150, at(.42)), (154, at(.34))], slate, None); b.prism(at(.2), 154, 159, slate); b.loft([(159, at(.24)), (171, at(.01))], slate); return b


def lvmh():
    """Portzamparc's folded glass on 57th Street: green on the left, milky white on the right, bent along a slanting line. The fold's corners are estimates."""
    b = Building('LVMH Tower', -1906.8, 3630.3, GRID); green = wall('lvmh green', '5d7c72', '3f5f57', '4c665d', GLASS, bay=1.55, floor=4., shine=.35); milk = wall('lvmh milk', 'b0b9b7', '7c9091', 'b9c1bf', GLASS, bay=1.55, floor=4., x=(.05, .95), y=(.3, .97), shine=.3, night=.11)
    b.prism([(-9.2, -13.9), (-4.4, -13.1), (-3.5, -10.2), (-3.5, 14.3), (-9.2, 14.3)], 0, 44, green); b.prism([(-3.5, -10.2), (4.4, -14.3), (9.2, -14.3), (9.2, 9.8), (-3.5, 9.8)], 0, 47, milk); knee = (.6, -11.8, 71); a, c, d, e, f = (-9.2, -9.4, 44), (-3.5, -9.4, 44), (9.2, -12.6, 47), (9.2, -6.6, 99), (5.2, -6.6, 99); g = (-9.2, -6.6, 99)
    for p, s in (((a, c, knee), green), ((a, knee, g), green), ((knee, f, g), green), ((c, d, knee), milk), ((d, e, knee), milk), ((knee, e, f), milk)): b.face(p, s)
    b.face([d, (9.2, 9.8, 47), (9.2, 9.8, 99), e], milk); b.wall((9.2, 9.8), (-9.2, 9.8), 40, 99, green); b.face([(-9.2, 9.8, 44), a, g, (-9.2, 9.8, 99)], green); b.flat([(-9.2, -6.6), (9.2, -6.6), (9.2, 9.8), (-9.2, 9.8)], 99); return b


def east_57th_135():
    """Its corner is one great hollow quarter circle, with a little round temple of columns standing in it. Colours are a guess."""
    skin = wall('135 e 57', '9a9084', '2a373e', None, LINES, bay=1.6, floor=3.9, y=(.4, .92), shine=.1, gloss=.95, vary=.3); marble = solid('135 e 57 temple', '4f6354', shine=.15); b = modelled('135 East 57th Street', 1036904, plain(skin)); x, y = 25.6, -12.8
    for i in range(8): b.prism(circle(x + 4.4 * np.cos(i * np.pi / 4), y + 4.4 * np.sin(i * np.pi / 4), .55, 6), 0, 8, marble, False)
    b.prism(circle(x, y, 5.2, 16), 8, 9.6, marble, marble, marble); return b


def corinthian():
    """330 East 38th Street: a bundle of half-round bays. The city's outline with its small steps left out."""
    skin = wall('corinthian', '94866c', '232c32', None, LINES, bay=1.5, floor=2.95, y=(.36, .92), gloss=.9, vary=.5); return tiers('The Corinthian', 1076166, [(0, 9.5), (9.5, 139), (139, 154.7), (154.7, 162.3)], skin, .55)


def us_mission():
    """799 United Nations Plaza: pale concrete, almost shut below, with windows that grow toward the top."""
    c = 'a09a8d'; low = solid('us mission', c); looks = [(26, low), (60, wall('us mission 1', c, '1c2328', None, bay=3., floor=4.1, x=(.4, .6), y=(.35, .65), gloss=.7, deep=.6)), (90, wall('us mission 2', c, '1c2328', None, bay=3., floor=4.1, x=(.3, .7), y=(.28, .74), gloss=.8, deep=.6)), (999, wall('us mission 3', c, '1c2328', None, bay=3., floor=4.1, x=(.2, .8), y=(.2, .82), gloss=.8, deep=.6))]
    look = plain(*looks); return modelled('United States Mission to the United Nations', 1087640, lambda z, n, p, lo, hi, a: low if abs(n[2]) < .5 and hi > 112 else look(z, n, p, lo, hi, a), cuts=[26, 60, 90])


def two_park():
    """Kahn's loft building of 1927: buff brick that ends in bands of ochre, red, green and blue tile."""
    brick, tile = wall('2 park', '9b8b70', '1d2124', '74624b', STONE, bay=2.6, floor=3.7, x=(.2, .8)), wall('2 park tile', 'a27a52', '3a6160', '7a4333', bay=1.3, floor=1.9, x=(.24, .76), y=(.28, .74), gloss=.2, vary=0., night=.05)
    return trimmed(modelled('2 Park Avenue', 1017019, plain((12, wall('2 park foot', 'aca089', '1d2124', None, STONE, bay=5.2, floor=11, x=(.16, .84), y=(.08, .86))), (999, brick)), cuts=[12]), 'east 2 park', 'east 2 park tile', 3.8, 6)


def ford():
    """The garden behind glass opens to 42nd Street and to the east; offices wrap the other two sides."""
    garden = wall('ford garden', '4d382f', '334042', None, bay=2.75, floor=3.6, x=(.05, .95), y=(.06, .96), gloss=1., vary=.25, shine=.05, night=.14); office = wall('ford', '867668', '26343b', '4d382f', bay=9., floor=3.6, x=(.14, .86), y=(.08, .94), gloss=.95, vary=.3, deep=.8); rust = wall('ford top', '4d382f', '222c31', None, LINES, bay=2.75, floor=4.4, y=(.3, .84))
    return modelled('Ford Foundation Building', 1038659, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else rust if lo > 40 else garden if (n[1] > .7 or n[0] < -.7) and a > 20 else office, cuts=[41])


def palace():
    """The Villard Houses in brownstone, and the hotel's bronze slab behind them."""
    brown = wall('villard', '5f473c', '1b1c1e', '523a30', bay=3.1, floor=5.2, x=(.32, .68), y=(.22, .74), gloss=.6, vary=.6, deep=.35); slab = wall('palace', '4c4037', '1d1f21', '3f362e', DARK, bay=1.55, floor=3.05, x=(.2, .84), y=(.18, .96)); return modelled('New York Palace (Villard Houses)', 1035462, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else brown if hi < 28 and c[0] < 1 else slab)


def bowery():
    """The Bowery Savings Bank, 110 East 42nd Street, with its great arch (8 m wide, 14 m high) in the middle of the front."""
    b = tower('110 East 42nd Street (Bowery Savings Bank)', 1083181, wall('bowery', '9e927a', '1c2024', None, STONE, bay=2.9), (17.5, solid('bowery foot', 'a89d82'))); ring, dark = solid('bowery arch', '857e66'), wall('bowery door', '54432f', '232324', None, bay=1.6, floor=2.2, x=(.1, .9), y=(.08, .92), gloss=.9, night=.12)
    for x, w, h in ((-.5, 4.1, 14), (-11.4, 1.7, 7.5), (10.4, 1.7, 7.5)):
        for k, out, look in ((1.25, .1, ring), (1, .2, dark)): b.face([(x + w * k, 29.9 + out, 0), *[(x + w * k * np.cos(t), 29.9 + out, h - w + w * k * np.sin(t)) for t in np.linspace(0, np.pi, 11)], (x - w * k, 29.9 + out, 0)], look)
    return b


def synagogue():
    """Central Synagogue: banded sandstone, a gable with a rose window toward Lexington Avenue between two eight-sided towers with green copper globes. The outline is OpenStreetMap's, the heights of the parts are estimates below the known 37 m of the towers."""
    b = Building('Central Synagogue', -1737.4, 3285.1, GRID); stone = wall('synagogue', '7c6654', '221e1d', '57463b', bay=4.3, floor=9.5, x=(.34, .66), y=(.2, .78), gloss=.5, deep=.5, every=1, thick=0.); plain_ = solid('synagogue stone', '7c6654'); copper = solid('synagogue copper', '5a8a76', shine=.05); slate = solid('slate', '4a4c4f'); rose = solid('synagogue rose', '26344a', shine=.3, night=.2)
    def gable(x0, x1, w, low, eaves, top, look): b.wall((x0, -w), (x1, -w), low, eaves, look); b.wall((x1, w), (x0, w), low, eaves, look); [b.face([(x, s * w, low), (x, -s * w, low), (x, -s * w, eaves), (x, 0, top), (x, s * w, eaves)], look) for x, s in ((x1, -1), (x0, 1))]; b.face([(x0, -w, eaves), (x1, -w, eaves), (x1, 0, top), (x0, 0, top)], slate); b.face([(x1, w, eaves), (x0, w, eaves), (x0, 0, top), (x1, 0, top)], slate)
    b.prism(block(-20, 14, -13, 13), 0, 11.5, stone); gable(-20, 15, 8, 11.5, 18, 22.5, stone); gable(15, 20.6, 8.2, 0, 18.5, 25, stone); b.prism(block(14, 20, -14.5, 14.5), 0, 14, stone)
    b.face([(20.75, 2.9 * np.cos(t), 14.5 + 2.9 * np.sin(t)) for t in np.arange(12) * np.pi / 6], rose)
    for s in (-1, 1): y = 11.2 * s; b.prism(circle(18, y, 3.3, 8, 22.5), 0, 27, stone, plain_); b.prism(circle(18, y, 2.5, 8, 22.5), 27, 30, plain_); b.loft([(30 + h, circle(18, y, r, 10)) for h, r in ((0, 1.7), (.8, 2.9), (2., 3.1), (3.4, 2.2), (4.6, .8), (7, .05))], copper, copper)
    return b


def chrysler_east():
    """666 Third Avenue in Johnson's dark-blue glass, and his three slanting glass trylons (17, 21 and 22 m) beside it on 42nd Street. How the trylons lean is an estimate."""
    blue = wall('chrysler east', '2f3d4d', '1c2a39', '27343f', GLASS, bay=1.55, floor=3.9, shine=.4); a = tower('666 Third Avenue (Chrysler East)', 1036161, blue)
    b = Building('Chrysler Trylons', -2103.6, 2362.2, GRID); pane = wall('trylons', '6a7479', '3b4a53', None, bay=1.3, floor=1.3, x=(.07, .93), y=(.07, .93), shine=.4, gloss=1., vary=.2, night=.14); shop = wall('trylon shops', '555b5f', '2b383f', None, GLASS, bay=2.6, floor=5, night=.2); b.prism([(-15, -2), (9, -2), (9, 15), (-15, 15)], 0, 11, shop); b.prism([(-8, -13), (14.8, -13), (14.8, -2), (-8, -2)], 0, 7.5, shop)
    for foot, tip in (([(-14.8, -14.8), (-3, -14.8), (-9, 2)], (-12.5, -9.5, 21)), ([(-4.5, -14.8), (7.5, -14.8), (1.5, 4)], (2.5, -4, 22.3)), ([(5.5, -14.8), (15, -14.8), (14, 0)], (13.2, -11, 17.4))):
        for i in range(3): b.face([(*foot[i], 0), (*foot[(i + 1) % 3], 0), tip], pane)
    return [a, b]


def armory():
    """69th Regiment Armory: the brick headquarters on Lexington Avenue and the great vault of the drill hall behind it, its ribs showing outside. Sizes from OpenStreetMap."""
    b = Building('69th Regiment Armory', -2892.4, 1262.7, GRID); brick = wall('armory', '6c4a3c', '1e2227', '5a3d31', bay=4.2, floor=6.2, x=(.3, .7), y=(.2, .76), gloss=.6, vary=.5, deep=.6); rib = solid('armory rib', '6c4a3c'); vault = solid('armory vault', '565b5e', shine=.12); sky = wall('armory light', '565b5e', '3a494f', None, bay=1.6, floor=3.4, x=(.08, .92), y=(.1, .9), shine=.1)
    arc = lambda r: [(r * np.cos(t), 5 + r * np.sin(t)) for t in np.linspace(0, np.pi, 13)]
    def shell(x0, x1, r, look):
        for (y, z), (v, w) in zip(arc(r), arc(r)[1:]): b.face([(x1, y, z), (x1, v, w), (x0, v, w), (x0, y, z)], look)
    shell(-41.5, 21, 28.3, vault); b.face([(-41.5, y, z) for y, z in [(28.3, 0), *arc(28.3), (-28.3, 0)]], brick); b.prism(block(-41.5, 21, -29.4, 29.4), 0, 6, brick)
    for x in (-41.6, -30, -18, -6, 6, 17.5):
        shell(x, x + 3, 29.4, rib)
        for e, turned in ((x, 1), (x + 3, -1)):
            for (p, q), (g, h) in zip(zip(arc(28.2), arc(29.4)), zip(arc(28.2)[1:], arc(29.4)[1:])): b.face([(e, *p), (e, *q), (e, *h), (e, *g)][::turned], rib)
    b.prism(block(-40, 20, -9, 9), 31, 35, sky, vault); b.prism(block(21, 51, -29.5, 29.5), 0, 30, brick); return b


def park_120():
    """The former Philip Morris headquarters: grey granite over an open arcade. That the upright piers face 42nd Street and the level bands Park Avenue is from memory, not checked."""
    b = Building('120 Park Avenue', -2388.4, 2435.5, GRID); c = '7c7a70'; tall_ = wall('120 park', c, '263235', None, bay=2.6, floor=3.75, x=(.26, .74), y=(.12, .97), gloss=.9, vary=.3, deep=.6); level = wall('120 park side', c, '263235', None, LINES, bay=1.6, floor=3.75, y=(.42, .9)); stone = solid('120 park stone', c); lobby = wall('120 park lobby', '343d3b', '344143', None, GLASS, bay=3, floor=15, night=.2); side = lambda a: tall_ if 45 < a < 135 or 225 < a < 315 else level
    b.prism(block(-16, 11, -24, 24.5), 0, 15, lobby, False); b.prism(block(-16, 16, -31, 31), 15, 110, side, None, stone); b.prism(block(-16, 1, -15, 15), 110, 124, stone)
    for x in (-15.2, -7.8, -.4, 7, 15.2): [b.box(x, y, 1.5, 1.5, 0, 15, stone, False) for y in (-30.2, 30.2)]
    for y in (-23.6, -14, -4.6, 4.8, 14.2, 23.8): b.box(15.1, y, 1.6, 1.2, 0, 15, stone, False)
    return b


def kimmel():
    """NYU Langone's Kimmel Pavilion on First Avenue, in glass. Blocks from OpenStreetMap."""
    glass = wall('kimmel', '8fa0a5', '3a5563', '77898f', GLASS, bay=1.5, floor=4.6, y=(.3, .97)); return parted('Kimmel Pavilion', lambda z, n, c, lo, hi, a, tag, roof: glass if roof or abs(n[2]) < .5 else None, AREA)


def rest():
    """The city's shape with walls that change from bottom to top."""
    w = wall; lime = w('lime foot', 'aca28d', '1c2023', None, STONE, bay=3.2, floor=5., y=(.18, .8)); w('roosevelt trim', 'a89d84', '1c2023', None, BRICK, bay=1.2, floor=2.2, x=(.3, .7), y=(.3, .7))
    return [
        tower('Park Avenue Tower', 1035771, w('park ave tower', '8b847f', '2b3b43', '515e62', bay=1.6, floor=3.95, x=(.16, .84), y=(.2, .94), gloss=1., vary=.3, shine=.1), top=(154.7, w('park ave tower top', '8b847f', '43575f', None, bay=1.6, floor=4., x=(.08, .92), y=(.06, .94), gloss=1., night=.2))),
        trimmed(tower('The Roosevelt Hotel', 1035393, w('roosevelt', '8f7860', '1c2023', None, BRICK, bay=2.4, floor=3.4), (14, lime)), 'east roosevelt', 'east roosevelt trim', 2.2, 6),
        tower('Saks Fifth Avenue', 1081145, w('saks', 'a9a18b', '1e2328', None, STONE, bay=3.2, floor=4.6, x=(.24, .76), y=(.18, .78)), (17, w('saks foot', 'a9a18b', '23272a', None, bay=6.4, floor=17, x=(.14, .86), y=(.03, .8), gloss=.7, deep=.7, night=.16))),
        tower('Tiffany & Co.', 1035792, w('tiffany', 'a19988', '1e2328', None, STONE, bay=4.2, floor=4.6, x=(.36, .64), y=(.24, .78)), top=(39.3, w('tiffany top', '869196', '526b74', None, GLASS, bay=1.5, floor=8., shine=.35, night=.2))),
    ]


def un_assembly():
    """The General Assembly: long hollow sides of blank Portland stone, a sagging roof with its dome, and panes of milky glass between piers at the north end. The city's shape."""
    stone = solid('assembly', 'ada797'); panes = wall('assembly north', 'b1ac9f', '5a6f72', None, bay=2.6, floor=24, x=(.2, .8), y=(.06, .94), gloss=.8, vary=.2, deep=.7, night=.25); hall = wall('assembly hall', '6c7e7b', '2f4a48', None, GLASS, bay=1.7, floor=4.6); metal = solid('assembly roof', '667168', shine=.1)
    return modelled('United Nations General Assembly', 1083872, lambda z, n, c, lo, hi, a: (metal if np.hypot(c[0] + 38, c[1] - 22) < 20 and abs(n[2]) < .995 else None) if abs(n[2]) > .3 else metal if np.hypot(c[0] + 38, c[1] - 22) < 20 else hall if c[0] > -10 else panes if n[1] < -.8 and 60 < c[1] < 95 else hall if n[1] > .8 else stone)


def st_bartholomew():
    """Salmon brick with bands of limestone, the stone porch on Park Avenue, and the tiled dome over the crossing that the city's model leaves out."""
    brick = wall('st barts', '90705a', '222224', '9c8f79', bay=5.2, floor=11, x=(.38, .62), y=(.24, .78), gloss=.5, deep=.5, every=3, thick=.1, night=.05); lime = wall('st barts porch', 'a79b85', '222221', None, bay=7.5, floor=11.5, x=(.2, .8), y=(0, .66), gloss=.2, deep=1.5, night=.11); drum = wall('st barts drum', '94806a', '222224', None, bay=3.2, floor=9, x=(.3, .7), y=(.2, .74), gloss=.4, deep=.6, night=.14); tile = wall('st barts dome', '84603f', '51685c', None, bay=1.6, floor=1.5, x=(.28, .72), y=(.28, .72), gloss=.1, vary=0.); roof = solid('st barts roof', '5f554b')
    b = modelled("St. Bartholomew's Church", 1036450, lambda z, n, c, lo, hi, a: (False if hi > 42 else roof if abs(n[2]) < .98 else None) if abs(n[2]) > .3 else False if hi > 42 and lo > 36.5 else drum if hi > 31 and lo > 26 else lime if hi < 12 and c[0] < -24 and n[0] > .5 else brick, cuts=[37]); x, y, r = 6.55, 12, 8.2
    b.loft([(37 + 6.2 * np.sin(t), circle(x, y, r * np.cos(t) + .02, 16)) for t in np.linspace(0, 1.4, 5)], tile, tile); b.prism(circle(x, y, 1.1, 8), 43, 45.2, drum, tile); return b


def special(): return [park_425(), ibm(), *un_plaza(), lexington_425(), *copper(), turkish_house(), madison_house(), centrale(), sutton(), square_park(), selene(), east_57th_252(), rose_hill(), one_madison(), first_685(), east_31st_30(), park_500(), fuller(), french(), sherry(), lvmh(), east_57th_135(), corinthian(), us_mission(), two_park(), ford(), palace(), un_assembly(), st_bartholomew(), bowery(), synagogue(), *chrysler_east(), armory(), park_120(), kimmel(), *rest()]


# ---------------------------------------------------------------- the second batch: towers from 520 Park Avenue down to about 120 m

def park_520():
    """Stern's limestone tower of 2018: a three-storey base on 60th Street, the shaft set back from it with a bay window up three of its sides, a copper-roofed pavilion on the terrace of the 48th floor and four chimneys round the top. Outline and full height from OpenStreetMap; the heights of the steps, the bays and the crown are estimates."""
    b = Building('520 Park Avenue', -1689., 3782.5, GRID); lime = wall('520 park', 'aba28e', '232b31', None, HOMES, bay=2.9, floor=3.7, x=(.27, .73), y=(.2, .84), deep=.35); bay = wall('520 park bays', 'a79d89', '2a353c', '9b907b', HOMES, bay=1.55, floor=3.7, x=(.1, .9), y=(.16, .88)); stone = solid('520 park stone', 'aba28e'); copper = solid('520 park copper', '6b9482'); foot = 'east lime foot'; crown = wall('520 park crown', 'aba28e', '232b31', None, bay=2.6, floor=11, x=(.24, .76), y=(.1, .86), gloss=.6, deep=.7, night=.14)
    notched = lambda x, y0, y1, c: [(-x + c, y0), (x - c, y0), (x - c, y0 + c), (x, y0 + c), (x, y1 - c), (x - c, y1 - c), (x - c, y1), (-x + c, y1), (-x + c, y1 - c), (-x, y1 - c), (-x, y0 + c), (-x + c, y0 + c)]
    b.prism(block(-9, 9, -16, 16), 0, 15.5, foot); b.prism(notched(9, -11.4, 11.4, 1.2), 15.5, 166, lime); b.prism(notched(8.2, -10.4, 10.4, 1.4), 166, 200, lime); b.prism(notched(6.6, -6, 8.6, 1.), 200, 224, crown)
    b.prism(block(-3.4, 3.4, -12.7, -11.4), 22, 158, bay); b.prism(block(-3.4, 3.4, 11.4, 12.7), 22, 158, bay); b.prism(block(9, 10.2, -4, 4), 22, 158, bay)
    b.prism(block(-3.2, 3.2, -10.2, -6), 200, 206.5, crown); b.loft([(206.5, block(-3.6, 3.6, -10.5, -6)), (211, block(-1.4, 1.4, -8.6, -6))], copper, copper)
    for x, y, top in ((-5.6, -5, 233), (5.6, -5, 237.7), (-5.6, 7.6, 235), (5.6, 7.6, 233)): b.box(x, y, 2.3, 2.6, 200, top, stone)
    b.prism(block(-4.6, 4.6, -4, 6.6), 224, 229.5, stone, copper); [b.face([(-3.4 * k, y, 224), (3.4 * k, y, 224), (3.4 * k, y, 229), (0, y, 232.5), (-3.4 * k, y, 229)], stone) for y, k in ((-6.05, 1), (8.65, -1))]; return b


def park_515():
    """Beige brick with limestone below each step."""
    lime = wall('515 park lime', 'aba28e', '20262b', None, bay=2.5, floor=7.4, x=(.26, .74), y=(.08, .9), gloss=.6, deep=.5, night=.09); return trimmed(tower('515 Park Avenue', 1041908, 'east 535 fifth', (14, 'east lime foot'), (147, lime)), 'east 535 fifth', 'east 515 park lime', 7.4, 6)


def trump_palace():
    """200 East 69th Street: amber brick that steps in on all sides, with corner windows and a pale top. The city's shape, a little simpler."""
    amber = wall('trump palace', '8f7650', '222a2f', '9b8a66', HOMES, bay=2.9, floor=3.05, x=(.14, .86), y=(.24, .88)); pale = wall('trump palace top', 'a69b7e', '222a2f', None, bay=2.9, floor=5, x=(.24, .76), y=(.12, .86), gloss=.6, deep=.4, night=.12)
    return tiers('Trump Palace', 1043902, [(0, 8.8), (8.8, 24.7), (24.7, 110), (110, 148), (148, 174.5), (174.5, 179), (179, 186.8), (186.8, 190.7)], [amber] * 4 + [amber, pale, pale, pale], .5)


def fifth_277():
    """277 Fifth Avenue: indigo concrete piers and glass in upright stripes, open loggias cut into the corners, and no crown. Outline and height from OpenStreetMap; which floors have the loggias is a guess."""
    b = Building('277 Fifth Avenue', -3058.6, 1733.9, GRID); skin = wall('277 fifth', '39424f', '3b4c58', None, bay=2.9, floor=3.5, x=(.24, .86), y=(.05, .97), gloss=1., vary=.4, deep=.35); foot = solid('277 fifth foot', '3a3a3c'); o = block(-12, 11, -12, 8); void = wall('277 fifth loggia', '23282f', '323e46', None, GLASS, bay=2.9, floor=3.5, night=.1)
    b.prism(block(-15, 15, -10, 12), 0, 16, foot); low = 16
    for z, (x, y) in ((58, (-12, -12)), (94, (11, -12)), (130, (-12, 8)), (166, (11, 8))):
        cut = shapely.Polygon(o) - shapely.box(x - 5, y - 4, x + 5, y + 4); b.prism(o, low, z, skin, void); b.prism(np.array(cut.exterior.coords)[:-1], z, z + 10.5, skin, False); low = z + 10.5
    b.prism(o, low, 201, skin); return b


def lexington_750():
    """International Plaza by Jahn: a drum of cobalt glass between slanting wings, stepping up to a small round top, on a blue-green base. Shape simplified from the city's."""
    b = Building('750 Lexington Avenue (International Plaza)', -1544.3, 3629.8, GRID); blue = wall('750 lex', '31506f', '1c3c5c', '44607c', GLASS, bay=1.55, floor=3.9, y=(.3, .98), shine=.45); wing = wall('750 lex wing', '556a76', '2a424f', None, LINES, floor=3.9, y=(.36, .94), shine=.2, gloss=1.); foot = wall('750 lex foot', '42555f', '233640', '354751', GLASS, bay=3, floor=4.2, x=(.1, .9), y=(.16, .92), shine=.2)
    b.prism(block(-16.1, 16.1, -21, 20.5), 0, 38.7, foot); b.prism(block(.7, 7.2, 20.5, 28.5), 0, 15, foot); b.prism(block(-16, -6.8, -28.6, -21), 0, 11, foot); b.prism([(-16.2, 20.4), (-16.1, -7.5), (-12.4, -11.3), (-12.2, -21), (11.3, -21), (11.2, 20.5)], 38.7, 50.5, foot)
    b.prism([(-16.1, 6.6), (-2.9, 20.4), (1.8, 20.4), (11.2, 11.5), (11.3, -12.1), (2.3, -21), (-2.8, -21), (-16.1, -7.5)], 50.5, 105, wing); b.prism(circle(-.8, -.2, 13.6, 24), 50.5, 117.9, blue)
    b.prism(circle(-.8, -.2, 10.8, 20), 117.9, 124, blue); b.loft([(124, circle(-.8, -.3, 9.4, 20)), (127, circle(-.8, -.3, 7.9, 20)), (140.6, circle(-.8, -.3, 7.9, 20))], blue); return b


def east_59th_200():
    """35 floors of glass, each with a terrace running all the way round. Outline from OpenStreetMap; how deep the terraces are is an estimate."""
    b = Building('200 East 59th Street', -1382.8, 3472.1, GRID); skin = wall('200 e 59', 'afb0ad', '2d3a42', None, LINES, bay=1.6, floor=4.1, y=(.12, .9), gloss=1., vary=.4, deep=1.4); col = solid('200 e 59 columns', 'afb0ad'); b.prism(block(-15.4, 15.4, -9.4, 9.4), 0, 143.5, skin); b.prism(block(-9, 9, -5, 5), 143.5, 149, skin)
    for x in (-15.4, -5.2, 5.2, 15.4): [b.wall((x - .5 * s, y * 1.045), (x + .5 * s, y * 1.045), 0, 143.5, col) for y, s in ((-9.4, 1), (9.4, -1))]
    return b


def summit():
    """222 East 44th Street: a glass tower turned away from the street grid. Blocks from OpenStreetMap."""
    b = Building('Summit (222 East 44th Street)', -1917.3, 2365., GRID); glass = 'east 325 fifth'; foot = 'east kimmel'; b.prism(block(-23, 23, -26, 7), 0, 6, foot); b.prism([(-23, -28), (6, -28), (3, -23), (-14, 5), (-14, 7), (-23, 7)], 6, 18, foot); b.prism(block(14, 23, -24, -1), 0, 12, foot)
    b.prism([(-14, 28), (-14, 5), (3, -23), (4.5, -24), (14, -24), (14, -1), (-3, 26), (-5, 28)], 0, 161, glass, False); b.prism([(-14, 28), (-14, 5), (4.5, -24), (14, -24), (14, -1), (-5, 28)], 161, 167, glass); b.prism([(-8, 10), (-5, 3), (5, -5), (8, -3), (-2, 13)], 167, 169.5, solid('slate', '4a4c4f')); return b


def plain_shapes():
    """Towers newer than the city's model, as plain prisms in OpenStreetMap's outlines. The walls are the closest style already here; of 172 Madison (dark frames round mirror glass) and the Dylan (glass on all sides) there are descriptions, of the others none."""
    w = wall; onyx = w('onyx', '26282a', '33444e', '212325', GLASS, bay=3.3, floor=3.5, x=(.07, .93), y=(.1, .93), shine=.35); grey = 'east grey homes'; slate = 'east slate glass'; out = []
    for name, x, y, blocks in (
        ('172 Madison Avenue', -2834.9, 1929.3, [(block(-11, 11, -13, 12.5), 0, 127.7, onyx)]),
        ('The Dylan (309 Fifth Avenue)', -2981.9, 1856.8, [([(-17, 8), (-15.8, 1), (-17.6, -8), (12, -8), (10.5, 8)], 0, 137.5, 'east 400 pas'), (block(-23, -16, -8, 8), 0, 6, slate)]),
        ('219 East 44th Street (EVEN Hotel)', -1888.7, 2425., [(block(-11, 11, -15, 15), 0, 126.2, slate)]),
        ('VU New York (368 Third Avenue)', -2688.1, 1248.1, [([(-16, -7.5), (16, -7.5), (16.5, 8), (-16.5, 8)], 0, 126.7, grey)]),
        ('The Murray (509 Third Avenue)', -2327.7, 1754., [(block(-23, 23, -15, 0), 0, 26, grey), (block(4, 23, 0, 15), 0, 5, grey), (block(8, 21, -12, 0), 26, 71.4, grey), ([(-20, -3), (-15, -3), (-15, -6), (-5, -6), (-5, -9), (8, -9), (8, 0), (5, 0), (5, 8), (-20, 8)], 0, 114, grey), (block(-14, -2, 0, 8), 114, 121, grey)])):
        b = Building(name, x, y, GRID); [b.prism(o, low, high, look) for o, low, high, look in blocks]; out.append(b)
    return out


def second():
    """The city's shape. The walls come from descriptions for the Grolier Building (bronze glass in a wide aluminium grid) and 825 Third (renewed about 2021 with clear glass and metal panels), and from the colours volunteers noted for most of the others.
    No more than the closest style already here: Tower 31, Metropolis, 418 East 59th, 580 Fifth, 501 Madison, 485 Lexington, 875 Third, and 750 Third, which is being turned into homes like the Pfizer Building.
    14 East 47th is a low house of 1913 that the city's list of heights gives the 140 m of its neighbour, 575 Fifth; the city's model has it at 20 m."""
    w = wall; slate = w('slate glass', '515f65', '2b3c45', '434f54', GLASS, bay=1.55, floor=3.9, y=(.3, .97), shine=.3); buff = w('buff homes', '9f8a6e', '222a2f', None, HOMES, bay=2.7); rose = w('rose homes', '80604f', '20272b', None, HOMES, bay=2.8, x=(.18, .82)); grey = w('grey homes', '918e86', '222b30', None, HOMES, bay=3., floor=3.1); cream = 'east excelsior'; black = 'east 919 third'; stone = 'east 521 fifth'
    return [
        tower('Paramount Tower', 1087340, rose), tower('Anagram NoMad (10 East 29th Street)', 1087326, buff), tower('622 Third Avenue (Grand Central Plaza)', 1089024, slate), tower('Metropolis (150 East 44th Street)', 1087190, buff),
        modelled('825 Third Avenue', 1081185, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 125 park' if c[1] > .5 and -6 < c[0] < 18 else slate),
        modelled('Highpoint (250 East 40th Street)', 1076162, plain((131, rose), (143.5, cream), (999, rose)), cuts=[131]), tower('575 Fifth Avenue', 1035407, 'east 437 madison'), tower('The Capri', 1038578, buff),
        modelled('The Mondrian', 1038562, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 520 madison' if lo > 123 else slate if c[1] > 1 and hi > 60 else grey, cuts=[124]),
        modelled('150 East 52nd Street', 1036463, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 767 third' if c[1] < -4.5 else black),
        tower('Tower 31', 1087290, buff), tower('The Savoy', 1043547, slate, top=(118, grey)), tower('580 Fifth Avenue', 1034484, stone), tower('747 Third Avenue', 1081179, 'east 641 lex'), tower('750 Third Avenue', 1036207, 'east 99 park'),
        tower('Tower 56', 1081163, 'east park ave tower'), tower('The Vanderbilt (235 East 40th Street)', 1037178, 'east horizon'),
        tower('575 Lexington Avenue (Grolier Building)', 1036461, w('grolier', '5b5348', '2a221a', None, GLASS, bay=3.1, floor=3.75, x=(.05, .95), y=(.07, .95), shine=.3)), tower('One Sutton Place North', 1087436, 'east 805 third'),
        modelled('950 Third Avenue', 1036882, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 437 madison' if hi > 119 and c[0] < -4 else black),
        tower('The Westin New York Grand Central', 1037547, 'east 605 third'), tower('420 Fifth Avenue', 1081017, 'east 450 lex'), tower('Pfizer Building', 1037552, 'east 600 third'), tower('49 East 34th Street', 1017101, rose), tower('The Future', 1077352, cream),
        tower('475 Park Avenue South', 1018471, 'east 535 madison'), tower('The Aurora', 1018967, 'east plaza 400'), tower('866 Third Avenue', 1036469, black), tower('418 East 59th Street', 1072003, buff),
        tower('875 Third Avenue', 1038517, 'east 805 third'), tower('501 Madison Avenue', 1035711, stone), tower('485 Lexington Avenue', 1036206, 'east 99 park'), tower('14 East 47th Street', 1035406, stone),
        park_520(), park_515(), trump_palace(), fifth_277(), lexington_750(), east_59th_200(), summit(), *plain_shapes()]


@functools.cache
def streets():
    """The middle lines of the streets, on the map."""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../site/data/streets.json'); return shapely.STRtree([shapely.LineString(np.cumsum(np.array(r[2:], float).reshape(-1, 2), 0) / 10) for v in json.load(open(f)).values() for r in v if -45000 < r[2] < -8000 and 0 < r[3] < 45000 and len(r) > 5])


def sided(b):
    """Old houses put their stone and good brick on the street. Walls over the neighbour's roof and round the yard are common brick, with few windows: brown, grey with soot, or painted.
    Which walls those are is measured; the colour of the brick and the number of windows are made up."""
    under = [(p[:, 2].max(), shapely.make_valid(shapely.Polygon(p[:, :2] + (b.x, b.y)))) for _, p in b.faces if np.ptp(p[:, 2]) < 1 and p[:, 2].min() > 3]; hold = {}; ground = shapely.buffer(shapely.union_all([g for _, g in under], grid_size=.01), .3); luck = sum(map(ord, b.name)) % 5; brick = np.array([(.17, .125, .09), (.22, .185, .15), (.15, .10, .08), (.27, .235, .19), (.19, .165, .14)][luck])
    if ground.is_empty: return b
    for k, (s, p) in enumerate(b.faces):
        if not s or STYLES[s][2] > 2: continue
        z = p[:, 2]; a, c = p[p[:, :2] @ (1, .013) == (p[:, :2] @ (1, .013)).min()][0, :2], p[p[:, :2] @ (1, .013) == (p[:, :2] @ (1, .013)).max()][0, :2]; t = c - a; l = np.hypot(*t)
        if l < .5 or np.ptp(z) < 2: continue
        level = round(float(z.mean()) / 3)
        if level not in hold: hold[level] = shapely.union_all([g for h, g in under if h > level * 3], grid_size=.01)
        n = np.array([t[1], -t[0]]) / l; mid = (a + c) / 2 + (b.x, b.y); out = [not hold[level].contains(shapely.Point(mid + n * o)) for o in (.7, -.7)]
        if out[0] == out[1]: continue
        n = n if out[0] else -n; ray = shapely.LineString([mid + n * .4, mid + n * 95]); beyond = ray.difference(ground); beyond = max(shapely.get_parts(beyond), key=lambda g: g.distance(shapely.Point(mid + n * 95)) * -1) if not beyond.is_empty else ray; first = np.array(beyond.coords[0]); near = shapely.LineString([first, first + n * 27])
        if len(streets().query(near, predicate='intersects')) or z.max() > 75 and np.hypot(*(first - mid)) > 3: continue
        r = STYLES[s]; w = shared(np.array(r[8:11]) * .25 + brick * .75, 24); bay = round(max(r[0], 2.) * (thin := (2., 3.3, 2.6, 4.4, 2.2)[luck]) * 2) / 2; key = (luck, bay, r[1], r[22], *w)
        if key not in SIDES: SIDES[key] = len(STYLES); STYLES.append([bay, r[1], 0, 0, .5 - .32 / thin, .5 + .32 / thin, .3, .72, *key[4:], 0, *key[4:], 0, .008, .011, .014, .6, .6, .3, r[22], 0])
        b.faces[k] = (SIDES[key], p)
    return b


def rolex():
    """665 Fifth Avenue, David Chipperfield, 2025: glass boxes one on the other, each smaller. The outline and the height are from OpenStreetMap; where the steps are is a guess."""
    b = Building('665 Fifth Avenue (Rolex Building)', -2163., 3341., GRID); low = 0
    for high, east, north in ((32, 19, 13.4), (56, 19, 9), (80, 15, 9), (104, 15, 5), (128, 11, 5)): b.prism(block(-19, east, -12.3, north), low, high, 'east blue glass'); low = high
    return b


def ledged(b):
    """What breaks up a tall wall from the air. Offices after 1945: a dark band of louvres where the machines stand, below the roof and, above 150 m, halfway up. Before that: a light course of stone above the foot and under the top floor.
    That there are such floors is usual; at which height they lie here is made up."""
    top = max(p[:, 2].max() for _, p in b.faces); by = {}
    for s, p in b.faces:
        z = p[:, 2]
        if s and np.ptp(z) > 8: by[s] = by.get(s, 0) + np.ptp(z) * np.hypot(*np.ptp(p[:, :2], 0))
    if top < 55 or not by or b.name in PLAIN: return b
    main = max(by, key=by.get); row = STYLES[main]; floor, start = row[1], row[22]; at = lambda z: start + round((z - start) / floor) * floor; wall_ = np.array(row[8:11]); old_ = main in OLD
    if row[2] == 3 or floor > 8: return b
    if old_:
        c = np.round(np.minimum(wall_ * 1.12 + .05, .46), 3).tolist(); look = band_('course', c); cuts = [(at(18) - .2, at(18) + .7), (at(top - floor * 1.3) - .3, at(top - floor * 1.3) + .6)]
    elif floor >= 3.5 and top > 85:
        c = np.round(wall_ * .5 + .012, 3).tolist(); look = band_('louvres', c); cuts = [(at(top - 2 * floor), at(top - .25 * floor) - .4)] + ([(at(top * .5), at(top * .5) + 2 * floor)] if top > 150 else [])
    else: return b
    out = []
    for s, p in b.faces:
        z = p[:, 2]
        if s != main or np.ptp(z) < 8: out.append((s, p)); continue
        parts = [p]
        for h in (h for c in cuts for h in c): parts = [q for r in parts for q in (sliced(r, h) if r[:, 2].min() < h - .1 and r[:, 2].max() > h + .1 else [r])]
        out += [(look if any(lo - .15 < q[:, 2].mean() < hi + .15 and q[:, 2].min() > lo - .2 and q[:, 2].max() < hi + .2 for lo, hi in cuts) else s, q) for q in parts]
    b.faces = out; return b


def band_(kind, c):
    """The number of a plain course, or of louvres with fine upright lines, in a colour."""
    if (kind, *c) not in SIDES:
        SIDES[kind, *c] = len(STYLES); STYLES.append([1, 1, 3, 0, 0, 0, 0, 0, *c, 0, *c, 0, *c, 0, 0, 0, 0, 0] if kind == 'course' else [1.4, .6, 1, 0, .04, .96, .3, .8, *c, .1, *c, 0, *np.round(np.array(c) * .45, 3).tolist(), .1, .1, 0, 0, 0])
    return SIDES[kind, *c]


def raised(name, bin_, look, *tiers):
    """A house younger than the city's model: its outline on the ground, drawn up. tiers are (height, metres in from the edge); the steps are by eye."""
    look = glazed(name, look[5:]); _, g, c = Model.read(bin_); b = Building(name, *c, turn=-29.24); g = shapely.make_valid(g); g = shapely.transform(g, lambda p: p - np.array(c)) if np.hypot(*(np.array(g.centroid.coords[0]) - c)) < 200 else g; low = 0.
    for high, in_ in tiers:
        q = max(shapely.get_parts(shapely.simplify(shapely.buffer(g, -in_, join_style='mitre'), .3)), key=shapely.area); p = np.array(q.exterior.coords)[:-1] @ b.R.T; b.prism(p, low, high, look); low = high
    return b


def third():
    """The next ones by size, seen from the air. The city's shape; walls from memory of the place, the city's list of landmarks and, where those say nothing, the colour that the aerial photo gives for them.
    No more than the nearest of the walls here: most apartment houses after 1960, the hospitals, and the lofts south of 34th Street. One Madison Avenue is only its stone foot: no free source has the shape of the glass tower that has stood on it since 2024."""
    w = wall; LOFT = dict(bay=1.6, floor=3.9, x=(.1, .9), y=(.2, .8), every=3, thick=.3, gloss=.6, vary=.6, deep=.35); lime = w('lime foot', 'aaa391', '1c2024', None, STONE, bay=4.2, floor=4.6, x=(.2, .8), y=(.14, .84)); w('white bands', 'a9a69c', '2a3338', None, LINES, floor=3.6, y=(.42, .86), gloss=.75); w('grey bands', '85837c', '262d32', None, LINES, floor=3.6, y=(.42, .88))
    for name, colour in dict(white1='b3afa5', white2='a6a298', white3='aea691', tan='9a866b', sand='a4967c', red='74463a', rust='80513d', brown='5e473a', dark='463931').items(): w(f'{name} homes', colour, '232a2f', None, HOMES, bay=2.7 + len(name) * .1)
    for name, colour in dict(buff='917e64', straw='a08d70', grey='8d8371', rose='7b5a47', red='6d4437', brown='65503f').items(): w(f'{name} brick', colour, '1d2124', None, BRICK, bay=2.35 + len(name) * .06)
    for name, colour in dict(white='aca693', lime='a39a85', buff='94836a', rose='85684f').items(): w(f'{name} loft', colour, '1d2225', None, LOFT)
    w('ward', '9d937f', '232a2f', None, BRICK, floor=3.9, bay=2.9, x=(.22, .78)); w('ward red', '74493b', '1f2529', None, BRICK, floor=3.9, bay=2.7); w('store', '9b8f79', '1c2023', None, BRICK, bay=4.6, floor=5.1, x=(.3, .7), y=(.34, .74)); w('altman', 'a89f8c', '1e2327', None, STONE, bay=4.6, floor=5.2, x=(.26, .74), y=(.2, .78)); w('steel', '7f8789', '27333a', '596366', GLASS, bay=1.5, y=(.36, .97), shine=.3)
    w('blue glass', '62767f', '2f4856', '4d626d', GLASS, shine=.4); w('green glass', '52675f', '2d4640', '3f554d', GLASS, shine=.35); w('ink', '27282b', '1b2024', '222326', DARK, x=(.06, .94)); w('bronze', '3f342b', '221d19', '372d25', DARK); w('pink granite', '80695f', '23292d', None, LINES, y=(.4, .9), shine=.12); w('grey granite', '77746e', '252d32', None, bay=1.6, floor=3.8, x=(.18, .82), y=(.24, .86), gloss=.8, vary=.4, deep=.2, shine=.1); w('terra', '64503f', '243038', '4b3d32', GLASS, bay=2.8, floor=3.2, y=(.1, .95))
    w('silver glass', '9aa0a0', '2c414f', '868e90', GLASS, bay=1.55, x=(.1, .9), y=(.3, .97), shine=.25); w('pale glass', '7e9096', '40596a', '6d8087', GLASS, bay=1.5, floor=3.7, y=(.2, .98), shine=.45); w('sea glass', '5f7673', '2b4a4e', '8a9592', GLASS, bay=1.4, floor=3.8, y=(.3, .97), shine=.35)
    w('bright steel', 'a3a5a1', '28343b', '8b8f8e', GLASS, bay=1.5, x=(.14, .86), y=(.34, .95), shine=.25); w('steel bands', '8b9192', '2a3a43', None, LINES, floor=3.75, y=(.36, .94), shine=.25)
    w('ink piers', '5b5a57', '1b2024', '2a2b2d', DARK, bay=1.6, x=(.2, .8), y=(.26, .98)); w('ink bands', '3c3d3f', '1a2025', None, LINES, y=(.38, .94), shine=.15); w('smoke', '45413c', '29292a', '36322e', DARK, x=(.08, .92))
    w('slate brick', '514d4c', '39434a', None, HOMES, bay=3.4, floor=3.5, x=(.22, .78), y=(.34, .8))
    new = """slate brick: 1035347 5 East 42nd Street (Emigrant Savings Bank)
steel: 1035473 350 Park Avenue; 1036195 730 Third Avenue; 1037986 757 Third Avenue (Harcourt Brace Building); 1037596 733 Third Avenue; 1036149 630 Third Avenue; 1037568 711 Third Avenue; 1035775 555 Madison Avenue; 1088713 325 Lexington Avenue; 1040115 404 East 51st Street; 1040116 400 East 51st Street (Grand Beekman); 1076275 Nigeria House (828 Second Avenue); 1035731 45 East 53rd Street; 1035710 Austrian Cultural Forum
blue glass: 1035403 380 Madison Avenue; 1040753 650 Madison Avenue; 1037549 675 Third Avenue; 1087267 130 East 59th Street; 1087939 421 East 26th Street; 1038658 800 Second Avenue; 1087297 522 First Avenue; 1087747 The Veneto (250 East 53rd Street); 1087513 310 East 53rd Street; 1087902 161 East 23rd Street; 1088542 414 Park Avenue South; 1038040 The Alexander (250 East 49th Street); 1087632 222 East 41st Street; 1087770 39 East 29th Street; 1087269 Place 57 (207 East 57th Street); 1081175 205 East 45th Street; 1087103 205 East 59th Street; 1091658 447 Lexington Avenue; 1080795 49 East 33rd Street; 1080794 45 East 33rd Street; 1090523 517 Lexington Avenue; 1045285 1133 York Avenue
green glass: 1035751 400 Park Avenue; 1035752 410 Park Avenue; 1036145 360 Lexington Avenue; 1086068 360 Madison Avenue; 1035357 340 Madison Avenue
ink: 1036186 237 Park Avenue; 1037165 110 East 59th Street; 1038464 845 Third Avenue; 1036462 850 Third Avenue; 1035365 529 Fifth Avenue; 1038650 300 East 42nd Street; 1036067 460 Park Avenue; 1036076 600 Madison Avenue; 1040762 645 Madison Avenue; 1088581 16 East 46th Street; 1035758 545 Madison Avenue
bronze: 1035772 430 Park Avenue; 1035401 555 Fifth Avenue; 1038623 979 Third Avenue (D&D Building); 1087101 Park Avenue Place (60 East 55th Street); 1038917 309 East 48th Street
pink granite: 1035360 335 Madison Avenue; 1036466 600 Lexington Avenue; 1035734 527 Madison Avenue; 1036451 560 Lexington Avenue; 1035742 693 Fifth Avenue; 1084824 235 East 43rd Street (Mission of India)
grey granite: 1035402 565 Fifth Avenue; 1076267 40 East 52nd Street; 1040766 55 East 59th Street; 1038670 Three United Nations Plaza (UNICEF House); 1040808 660 Madison Avenue; 1016884 241 Fifth Avenue
white bands: 1035470 488 Madison Avenue (Look Building); 1017230 260 Madison Avenue; 1017231 261 Madison Avenue; 1037545 200 East 42nd Street; 1035789 575 Madison Avenue; 1035471 477 Madison Avenue; 1016889 63 Madison Avenue; 1081164 445 Park Avenue; 1041900 505 Park Avenue; 1036147 355 Lexington Avenue; 1081154 3 East 54th Street; 1040754 635 Madison Avenue; 1041920 770 Lexington Avenue; 1035408 579 Fifth Avenue
white1 homes: 1041902 Plaza Tower (118 East 60th Street); 1018513 120 East 34th Street; 1038590 200 East 57th Street; 1038905 Embassy House (301 East 47th Street); 1040765 785 Fifth Avenue; 1020569 Gramercy East (301 East 22nd Street); 1018474 140 East 33rd Street
white2 homes: 1038645 The Hamilton (305 East 40th Street); 1020599 New York Towers (305 East 24th Street); 1038916 301 East 48th Street; 1076272 220 East 58th Street; 1019633 Quaker Ridge (201 East 21st Street); 1078315 800 Fifth Avenue; 1040162 411 East 53rd Street; 1038778 The Belmont (320 East 46th Street); 1040554 417 East 57th Street; 1076276 333 East 45th Street; 1089027 206 East 52nd Street; 1018204 The Ascot (407 Park Avenue South); 1036193 153 East 45th Street; 1018953 Carlton Regency (137 East 36th Street)
white3 homes: 1040160 60 Sutton Place South; 1040721 45 Sutton Place South (Cannon Point); 1040722 25 Sutton Place South (Cannon Point); 1040353 50 Sutton Place South; 1040747 35 Sutton Place; 1071989 345 East 56th Street; 1017127 The Monterey (30 Park Avenue); 1078258 Sutton House (415 East 52nd Street)
tan homes: 1039975 The Bristol (300 East 56th Street); 1022051 The Churchill (300 East 40th Street); 1078833 Phipps Plaza (444 Second Avenue); 1019864 Victoria House (200 East 27th Street); 1039660 351 East 51st Street; 1039846 Connaught Tower (300 East 54th Street); 1016304 Madison Green (5 East 22nd Street); 1044249 The Palladin (300 East 62nd Street); 1037573 245 East 44th Street; 1040561 420 East 58th Street; 1082731 480 Second Avenue; 1082735 510 Second Avenue; 1020607 334 East 26th Street; 1020611 340 East 28th Street; 1018071 50 Lexington Avenue; 1020361 222 East 39th Street; 1083072 The Bentley (159 East 30th Street)
sand homes: 1019855 Parc East (240 East 27th Street); 1068310 Gramercy Place (280 Park Avenue South); 1089507 The Milan (300 East 55th Street); 1087675 225 East 34th Street; 1088117 The Anthem (222 East 34th Street); 1043780 200 East 62nd Street; 1016750 The Stanford (45 East 25th Street); 1037599 211 East 46th Street; 1038254 Sterling Plaza (255 East 49th Street); 1069254 157 East 32nd Street; 1088559 300 East 23rd Street
red homes: 1078756 Windsor Court (150 East 32nd Street); 1022057 Rivergate (401 East 34th Street); 1020078 200 East 33rd Street; 1084709 301 East 23rd Street; 1038646 2 Tudor City Place; 1019888 Chesapeake House (201 East 28th Street); 1037840 Octavia (216 East 47th Street); 1085779 150 East 57th Street; 1018022 290 Third Avenue; 1038674 International Plaza (303 East 43rd Street); 1078763 107 East 34th Street
rust homes: 1021923 New York Tower (330 East 39th Street); 1018263 Biltmore Plaza (155 East 29th Street); 1037574 279 East 44th Street; 1087933 220 East 38th Street; 1039984 333 East 56th Street; 1020613 485 First Avenue; 1040356 Saint James Tower (415 East 54th Street); 1017120 1 East 35th Street; 1017135 Morgan Court (211 Madison Avenue); 1021933 The Whitney (311 East 38th Street); 1038595 212 East 57th Street; 1087734 360 East 57th Street; 1039489 309 East 49th Street; 1046251 500 East 62nd Street
brown homes: 1078843 300 East 34th Street; 1019099 Murray Hill Mews (160 East 38th Street); 1022060 Manhattan Place (630 First Avenue); 1038634 1105 Second Avenue; 1037175 The Marlborough House (245 East 40th Street); 1040031 The Landmark (300 East 59th Street); 1038575 The Brevard (245 East 54th Street); 1036233 The Cosmopolitan (141 East 48th Street); 1040156 River Court (429 East 52nd Street); 1037604 236 East 47th Street; 1018507 Murray Hill Marquis (150 East 34th Street); 1036454 The Kimberly (145 East 50th Street); 1076281 The Revere (400 East 54th Street); 1018978 285 Lexington Avenue; 1078830 319 East 24th Street; 1018110 Manhattan Promenade (344 Third Avenue)
dark homes: 1040158 River Tower (420 East 54th Street); 1039972 New York Catholic Center (1011 First Avenue); 1081685 300 East 39th Street; 1036510 127 East 55th Street; 1036493 Park 55 (110 East 55th Street)
ward: 1081691 Veterans Affairs Hospital (423 East 23rd Street); 1085588 Tisch Hospital (401 East 30th Street); 1085695 560 First Avenue; 1085694 Rusk Institute (550 First Avenue); 1081694 530 First Avenue; 1020610 455 First Avenue; 1020338 240 East 38th Street
ward red: 1069579 Hunter College Brookdale Campus (425 East 25th Street); 1086515 Bellevue Hospital, the old wards (462 First Avenue); 1087298 Bellevue Psychiatric Hospital (400 East 30th Street); 1021925 333 East 38th Street"""
    old = """buff brick: 1036224 Hotel InterContinental Barclay (111 East 48th Street), 13; 1035405 250 Park Avenue (Postum Building), 16; 1036217 The Buchanan (155 East 47th Street), 11; 1040079 One Beekman Place, 9; 1036083 480 Park Avenue, 12; 1036150 370 Lexington Avenue, 12; 1016896 245 Fifth Avenue, 15; 1016287 304 Park Avenue South, 10; 1018131 88 Lexington Avenue, 11; 1017105 10 Park Avenue, 9; 1017012 152 Madison Avenue, 12; 1017589 271 Madison Avenue, 12; 1037553 Crystal Building (250 East 43rd Street), 9; 1039990 322 East 57th Street, 9; 1035369 7 East 44th Street, 11; 1036174 441 Lexington Avenue, 10; 1040470 2 Sutton Place South, 8; 1040140 The Campanile (450 East 52nd Street), 7
straw brick: 1035318 285 Madison Avenue, 14; 1035474 485 Madison Avenue, 12; 1040756 502 Park Avenue (Delmonico's), 12; 1016921 261 Fifth Avenue, 14; 1017092 180 Madison Avenue, 12; 1078260 405 East 54th Street, 6; 1017220 Madison Towers (22 East 38th Street), 9; 1040723 1 Sutton Place South, 9; 1037556 210 East 44th Street, 9; 1035714 509 Madison Avenue, 11; 1035788 32 East 57th Street, 11
grey brick: 1038770 Turtle Bay Towers (310 East 46th Street), 9; 1038761 Allied Arts Building (304 East 45th Street), 9; 1035374 Yale Club (50 Vanderbilt Avenue), 17; 1017084 Vanderbilt Hotel (4 Park Avenue), 14; 1036867 Lombardy Hotel (111 East 56th Street), 11; 1018015 17 Lexington Avenue (Baruch College), 10; 1017588 270 Madison Avenue, 13; 1035757 543 Madison Avenue, 8; 1040801 654 Madison Avenue, 12; 1035375 52 Vanderbilt Avenue, 14; 1018238 425 Park Avenue South, 10; 1036052 5 East 57th Street, 11; 1036888 136 East 57th Street, 11; 1017126 20 Park Avenue, 7
rose brick: 1038579 228 East 56th Street, 8; 1019731 235 East 22nd Street, 5; 1017989 60 Gramercy Park North, 6; 1037589 235 East 45th Street, 6; 1037578 228 East 45th Street, 8; 1037579 222 East 45th Street, 8; 1040466 1026 First Avenue, 5; 1035422 18 East 48th Street, 11; 1081151 500 Madison Avenue, 12; 1017598 274 Madison Avenue, 11; 1035379 6 East 45th Street, 10
red brick: 1036146 Lexington Tower (369 Lexington Avenue), 9; 1018107 151 East 25th Street (Baruch College), 9; 1019118 108 East 38th Street, 8; 1018236 419 Park Avenue South, 10; 1019481 Allerton House (145 East 39th Street), 8
brown brick: 1036441 541 Lexington Avenue, 13; 1037550 Bartholomew Building (205 East 42nd Street), 10; 1016890 386 Park Avenue South, 11; 1035443 425 Madison Avenue, 11; 1018470 114 East 32nd Street, 10
white loft: 1018063 315 Park Avenue South, 12; 1017224 417 Fifth Avenue, 12; 1016748 360 Park Avenue South, 12; 1016939 105 Madison Avenue, 12; 1018159 381 Park Avenue South, 9; 1035420 400 Madison Avenue, 13
lime loft: 1016951 295 Fifth Avenue (Textile Building), 13; 1035377 350 Madison Avenue, 14; 1035768 711 Fifth Avenue, 16; 1035336 315 Madison Avenue, 12; 1035448 609 Fifth Avenue, 10; 1088749 One Madison Avenue, 12; 1016981 303 Fifth Avenue, 12; 1035737 685 Fifth Avenue, 13; 1080789 Schwarzenbach Building (470 Park Avenue South), 11; 1036049 1 East 57th Street, 13
buff loft: 1018473 New York Design Center (200 Lexington Avenue), 9; 1017077 16 East 34th Street, 12; 1016877 15 East 26th Street (Madison Square Building), 14; 1016876 11 East 26th Street, 12; 1016894 The Prince George (14 East 28th Street), 10; 1017089 Madison Belmont Building (181 Madison Avenue), 13; 1080785 136 Madison Avenue, 11; 1018102 345 Park Avenue South, 9; 1016900 79 Madison Avenue, 11
rose loft: 1087263 The Brunswick Building (225 Fifth Avenue), 10; 1018203 401 Park Avenue South, 9; 1018162 387 Park Avenue South, 9; 1018032 120 East 23rd Street, 9; 1019951 224 East 31st Street, 5; 1017114 193 Madison Avenue, 9; 1016934 432 Park Avenue South, 11
store: 1041904 Bloomingdale's, 7
altman: 1017097 B. Altman Building (365 Fifth Avenue), 11"""
    out = listed(new, old)
    out += [raised('160 Madison Avenue', 1017014, 'east blue glass', (8, 0), (126, 9), (137, 13)), raised('435 East 30th Street', 1090955, 'east blue glass', (95, 0)), raised('The Halcyon (305 East 51st Street)', 1089775, 'east blue glass', (32, 0), (110, 2.5)), raised('433 First Avenue', 1090494, 'east blue glass', (51, 0)),
            raised('12 East 48th Street', 1090691, 'east ink', (22, 0), (115, 2)), raised('121 East 22nd Street', 1018013, 'east ink', (44, 0), (62, 9)), raised('126 East 57th Street', 1091817, 'east terra', (20, 0), (105, 2)), raised('Monogram New York (135 East 47th Street)', 1090706, 'east terra', (20, 0), (133, 2.5)),
            raised('232 East 54th Street', 1038564, 'east tan homes', (14, 0), (118, 2.5)), raised('209 East 49th Street', 1088785, 'east ink', (116, 0)), raised('200 East 34th Street', 1091631, 'east sand homes', (22, 0), (107, 2)), raised('The Sutton (959 First Avenue)', 1090147, 'east sand homes', (18, 0), (102, 2)), raised('Arlo NoMad (11 East 31st Street)', 1088871, 'east blue glass', (92, 0)),
            raised('23 East 39th Street', 1017592, 'east steel', (76, 0)), raised('1022 Third Avenue', 1091872, 'east sand homes', (12, 0), (109, 2)), raised('145 East 47th Street', 1089688, 'east ink', (73, 0)), raised('16 East 39th Street', 1089811, 'east steel', (15, 0), (73, 2)), raised('591 Third Avenue', 1090414, 'east rust homes', (15, 0), (73, 2))]
    return out


def fourth():
    """Big ordinary houses between 40 and 72 m, 40th to 59th Street and east of Third Avenue below that. The city's shape; the wall is the nearest one here to the colour the aerial photo gives and to the year, so no more than a guess for most of them.
    Known: Lapidus's Summit Hotel in green glazed brick, the Beaux-Arts Apartments' bands of dark and light brick, Peter Cooper Village's red brick."""
    w = wall; w('summit green', '6b8076', '222b2c', '56695f', bay=1.9, floor=2.75, x=(.16, .84), y=(.3, .84), gloss=.6, vary=.7, deep=.15); w('beaux arts', '9b927f', '1d2226', '4d4238', kind='bands', bay=2.2, floor=2.9, x=(.2, .8), y=(.3, .8), gloss=.6, vary=.7, deep=.15)
    new = """summit green: 1036458 Summit Hotel (569 Lexington Avenue)
beaux arts: 1038671 Beaux-Arts Apartments (310 East 44th Street); 1038755 Beaux-Arts Apartments (307 East 44th Street)
white1 homes: 1036911 153 East 57th Street; 1038044 249 East 48th Street; 1076271 The Blair House (200 East 58th Street); 1020204 The Parker Crescent (225 East 36th Street); 1020092 251 East 32nd Street; 1038777 330 East 46th Street; 1019877 225 East 27th Street; 1038613 210 East 58th Street; 1038591 209 East 56th Street; 1086869 420 East 55th Street
white2 homes: 1036528 134 East 56th Street; 1020214 201 East 36th Street; 1082730 470 Second Avenue; 1038594 220 East 57th Street; 1039661 350 East 52nd Street; 1039970 333 East 55th Street; 1040536 411 East 57th Street; 1037565 230 East 44th Street; 1020345 200 East 38th Street; 1040468 433 East 56th Street; 1036912 157 East 57th Street; 1078270 425 East 54th Street
white3 homes: 1021903 333 East 34th Street; 1036487 140 East 55th Street; 1040114 420 East 51st Street; 1019821 201 East 25th Street; 1038779 300 East 46th Street; 1040355 400 East 55th Street; 1040084 422 East 50th Street; 1020194 236 East 36th Street; 1020201 200 East 36th Street; 1040014 357 East 57th Street; 1039794 345 East 52nd Street
tan homes: 1036897 110 East 57th Street; 1038550 The Hawthorne (211 East 53rd Street); 1087841 305 East 33rd Street; 1078835 Phipps Plaza South (330 East 26th Street); 1038901 333 East 46th Street; 1021916 308 East 38th Street; 1040471 440 East 57th Street; 1071719 225 East 46th Street
red homes: 1036456 155 East 50th Street; 1039992 300 East 57th Street; 1082736 520 Second Avenue; 1038567 220 East 54th Street; 1019831 245 East 25th Street; 1040463 20 Sutton Place South; 1020359 250 East 39th Street; 1040544 16 Sutton Place
rust homes: 1020580 320 East 23rd Street; 1040467 405 East 56th Street; 1038472 251 East 51st Street; 1086501 377 East 33rd Street; 1019782 Chrystal House (200 East 24th Street); 1039628 300 East 51st Street; 1082732 484 Second Avenue; 1019791 Tracy Towers (245 East 24th Street); 1019898 247 East 28th Street; 1038598 235 East 57th Street; 1040012 320 East 58th Street; 1020333 201 East 37th Street
brown homes: 1020616 331 East 29th Street; 1020612 Renwick Gardens (332 East 29th Street); 1040462 36 Sutton Place South; 1084710 311 East 23rd Street; 1078824 377 East 23rd Street; 1071461 133 East 54th Street; 1036625 140 East 56th Street
dark homes: 1022053 Office of Chief Medical Examiner (520 First Avenue); 1021891 340 East 34th Street
steel: 1088892 High School of Art and Design (233 East 56th Street); 1020579 338 East 23rd Street; 1086124 352 East 23rd Street; 1036457 830 Third Avenue
ink: 1035427 589 Fifth Avenue; 1038775 809 United Nations Plaza; 1038896 Two Dag Hammarskjold Plaza; 1020600 Schwartz Hall of Dental Science (345 East 24th Street)
white bands: 1036473 880 Third Avenue; 1038673 820 Second Avenue; 1036515 155 East 55th Street
grey granite: 1037561 The Episcopal Church Center (815 Second Avenue); 1088172 335 East 45th Street"""
    old = """buff brick: 1038906 305 East 47th Street, 9; 1040537 419 East 57th Street, 8; 1040474 410 East 57th Street, 8; 1040638 30 Sutton Place, 8; 1036068 470 Park Avenue, 10; 1038652 Essex House (325 East 41st Street), 6; 1038665 The Cloister (321 East 43rd Street), 6; 1040475 444 East 57th Street, 8; 1040472 430 East 57th Street, 8; 1036208 501 Lexington Avenue, 9
straw brick: 1036447 San Carlos Hotel (150 East 50th Street), 9; 1037166 133 East 58th Street, 9; 1038597 227 East 57th Street, 7; 1040001 333 East 57th Street, 8; 1039974 330 East 56th Street, 6; 1035475 16 East 52nd Street, 9
grey brick: 1037605 224 East 47th Street (YMCA), 7; 1040555 1060 First Avenue, 7; 1039641 319 East 50th Street, 6; 1037551 219 East 42nd Street, 8
rose brick: 1035380 545 Fifth Avenue, 11; 1040469 14 Sutton Place South, 8; 1036200 The Guilford (140 East 46th Street), 8; 1040640 400 East 59th Street, 8; 1021921 The Mango (301 East 38th Street), 6
red brick: 1040145 400 East 52nd Street, 8; 1039951 360 East 55th Street, 8; 1037588 227 East 45th Street, 8; 1036218 148 East 48th Street, 9; 1038666 The Manor (333 East 43rd Street), 6; 1036890 130 East 57th Street, 10; 1020543 301 East 21st Street, 6; 1040078 2 Beekman Place, 7; 1078261 404 East 55th Street, 7; 1036921 475 Park Avenue, 9; 1039991 320 East 57th Street, 8; 1040137 433 East 51st Street, 7; 1040143 424 East 52nd Street, 7; 1040144 414 East 52nd Street, 7
brown brick: 1035370 346 Madison Avenue (Brooks Brothers), 10; 1036182 132 East 45th Street, 8; 1036060 598 Madison Avenue, 9; 1020567 Gramercy Medical Arts Building (310 East 22nd Street), 7
white loft: 1038897 Albano Building (305 East 46th Street), 8; 1035770 551 Madison Avenue, 11; 1035394 366 Madison Avenue, 11
lime loft: 1035741 Aeolian Building (689 Fifth Avenue), 14; 1040763 14 East 60th Street, 10; 1035320 Dylan Hotel (52 East 41st Street), 10; 1040759 30 East 60th Street, 9; 1081683 351 East 34th Street, 7; 1021900 321 East 34th Street, 7"""
    from lower import S; brick = S('9d6650', '474f53', floor=2.8, bay=3.1, x=(.26, .74), y=(.34, .8), gloss=.55, vary=.75, deep=.12)   # the wall that midrise.py gives the other sixteen
    village = [tower(f'Peter Cooper Village ({where})', bin_, brick) for bin_, where in ((1083690, '440 East 23rd Street'), (1083692, '510 East 23rd Street'), (1083686, '420 East 23rd Street'), (1083682, '390 First Avenue'), (1083695, '530 East 23rd Street'))]
    return listed(new, old) + village + [raised('Cooper Gramercy (225 East 23rd Street)', 1087220, 'east grey granite', (70, 0)), raised('315 East 46th Street', 1090641, 'east steel', (45, 0)), raised('685 Lexington Avenue', 1036876, 'east silver glass', (65, 0)), raised('200 East 39th Street', 1090415, 'east ink piers', (49, 0), (65, 3))]


def racquet_club():
    """The Racquet and Tennis Club, McKim, Mead & White, 1918: a Florentine palace; stone below, light brick above, a loggia of three arches, a frieze of blind arches and a wide cornice. The outline is from OpenStreetMap, the height 38 m; the levels are by eye."""
    b = Building('Racquet and Tennis Club', -1961.1, 3209.5, GRID); stone = wall('racquet stone', 'a49c8a', '1e2225', None, STONE, bay=5.6, floor=9.4, x=(.27, .73), y=(.06, .78), deep=.5); brick = wall('racquet brick', '9a8d78', '1c2023', 'a49c8a', STONE, bay=5.6, floor=6.6, x=(.33, .67), y=(.18, .72), deep=.4); blind = wall('racquet frieze', '9a8d78', '7d715f', None, STONE, bay=2.8, floor=6.2, x=(.18, .82), y=(.12, .86), gloss=.1, deep=.4); lime = solid('racquet cornice', 'aaa391'); shade = wall('racquet loggia', '37322b', '191a1b', None, STONE, bay=5.6, floor=9, x=(.25, .75), y=(.05, .7), deep=.2)
    p = block(-15.4, 15.4, -31.1, 31.1); b.prism(p, 0, 9.4, stone, False); b.prism(grown(p, 1.012), 9.4, 10.2, lime, lime); b.prism(p, 10.2, 16.8, brick, False); b.prism(p, 16.8, 23.4, brick, False); b.prism(p, 23.4, 29.6, blind, False); b.prism(p, 29.6, 36, brick, None); b.prism(grown(p, 1.05), 36, 37.6, lime, None, lime)
    b.wall((15.45, -8.6), (15.45, 8.6), 10.4, 20.6, shade)
    for y in (-8.6, -2.9, 2.9, 8.6): b.box(15.5, y, .9, .9, 10.2, 18, lime, False)
    for y0, y1 in ((-29, 4.4), (11.6, 28.5)): b.box(-7, (y0 + y1) / 2, 11.5, y1 - y0, 37.6, 39.6, lime); b.box(7.5, (y0 + y1) / 2, 11.5, y1 - y0, 37.6, 39.6, lime)
    return b


def vartan():
    """St. Vartan, the Armenian cathedral on Second Avenue, 1968, with its hall and offices: a cross with gables, a round drum with slits and a golden cone. Every height and place is read from the laser scan of 2017 (two metres apart); the walls and the slits are by eye."""
    b = Building('St. Vartan Armenian Cathedral', -2130.8, 1665, GRID); c = 'ada693'; plain_ = wall('vartan', c, '26282a', None, bay=6.2, floor=20, x=(.45, .55), y=(.3, .8), gloss=.4, deep=.6); lime = solid('vartan stone', c); drum = wall('vartan drum', c, '1f2224', None, bay=1.55, floor=9.5, x=(.34, .66), y=(.1, .84), gloss=.4, deep=.5); gold = solid('vartan gold', 'a67a28', shine=.3, night=.12); roof = solid('vartan roof', '9a9382'); low = wall('vartan hall', '9d9683', '20262a', None, STONE, bay=3.4, floor=4.6)
    b.prism(block(-22.5, 3, -1, 28.5), 0, 16.5, plain_, None)
    for along, mid, half, ends in ((0, 15.6, 6.4, (-23.2, 3.6)), (1, -10, 6.6, (-1.6, 29.2))):
        f = (lambda u, v: (v, u)) if along else (lambda u, v: (u, v)); lo, hi = ends; q = block(lo, hi, mid - half, mid + half) if not along else block(mid - half, mid + half, lo, hi); b.prism(q, 0, 20.2, plain_, False)
        for e in ends: b.face([(*f(e, mid - half), 20.2), (*f(e, mid + half), 20.2), (*f(e, mid), 23.4)], lime)
        for s in (-1, 1): b.face([(*f(lo, mid + s * half), 20.2), (*f(hi, mid + s * half), 20.2), (*f(hi, mid), 23.4), (*f(lo, mid), 23.4)], roof)
    b.prism(circle(-9.4, 15.6, 7, 16), 20, 30.2, drum, False); wide = circle(-9.4, 15.6, 7.5, 16); b.prism(wide, 30.2, 30.8, lime, False, lime)
    for i in range(16): b.face([(*wide[i], 30.8), (*wide[(i + 1) % 16], 30.8), (-9.4, 15.6, 40)], gold)
    b.prism(block(3, 20, 4, 28.5), 0, 10.4, low, None); b.prism(block(4, 11, 13, 21), 10.4, 18.6, low, None); b.prism(block(-.5, 20, -32, 3), 0, 14.4, low, None); b.prism(block(8, 13.5, -9, -3.5), 14.4, 18.3, lime, None); b.prism(block(-23, -.5, -31.5, -1), 0, 3.1, low, None)
    return b


def glazed(name, look):
    """No two glass towers next to each other wear the same glass: four kinds of blue, three of steel and four of black, by the letters of the name. Made up."""
    if name == '522 First Avenue': return 'east pale glass'
    kinds = {'blue glass': ('blue glass', 'silver glass', 'pale glass', 'sea glass'), 'steel': ('steel', 'bright steel', 'steel bands'), 'ink': ('ink', 'ink piers', 'ink bands', 'smoke'), 'green glass': ('green glass', 'sea glass')}.get(look, (look,)); return 'east ' + kinds[sum(k * ord(v) for k, v in enumerate(name, 1)) % len(kinds)]


def listed(new, old):
    """Buildings from lines of a wall and what wears it. `old` gives the height of the stone foot too, and gets side walls of its own."""
    out = []; lime = 'east lime foot'
    for line in new.split('\n'):
        look, rest = line.split(': ', 1); out += [tower(name, int(bin_), glazed(name, look)) for bin_, name in (v.split(' ', 1) for v in rest.split('; '))]
    for line in old.split('\n'):
        look, rest = line.split(': ', 1); out += [sided(tower(name, int(bin_), 'east ' + look, (int(foot), lime))) for v in rest.split('; ') for bin_, name, foot in [(*v.rsplit(', ', 1)[0].split(' ', 1), v.rsplit(', ', 1)[1])]]
    return out


PLAIN, OLD = {'Racquet and Tennis Club', 'St. Vartan Armenian Cathedral', 'Citigroup Center', 'Summit (222 East 44th Street)', '665 Fifth Avenue (Rolex Building)'}, set()


def buildings():
    before = old(); many = third() + fourth(); late = offices() + homes() + special() + second() + many + [rolex(), racquet_club(), vartan()]
    OLD.update(s for b in before for s, p in b.faces if s and np.ptp(p[:, 2]) > 8); OLD.update(NAMES[f'east {k}'] for k in ('buff brick', 'straw brick', 'grey brick', 'rose brick', 'red brick', 'brown brick', 'white loft', 'lime loft', 'buff loft', 'rose loft'))
    for b in many: b.thrifty = True   # they may share walls with others that look alike: the table of walls is nearly full
    return [ledged(b) for b in [sided(b) for b in before] + late]
