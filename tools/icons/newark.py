"""Downtown Newark, New Jersey, which stood there as a dozen plain blue blocks: the two towers of 1930, the Gateway Center, Prudential's three buildings, the arena, the cathedral and City Hall.

newark.json has the outlines (OpenStreetMap by way of Overture Maps). Where the towers stand on their lots and how their roofs step was read by eye off New Jersey's own aerial photo of 2020, right to about two metres, because tall buildings lean in it.
Heights of the roofs are the published ones; no free laser scan covers Newark, so the heights of all steps below them are guesses after photographs, and so are colours and windows. GUESS marks walls for which no good photograph was found.
"""
import json
import os

import numpy as np

from boroughs import W, bands, bare, brick, grid, panes, piers
from kit import circle, rect
from newer import raised
from ornament import dome, spire

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'newark.json')))
make = lambda name, *blocks: raised(name, name, *blocks, held=LIST)


def ridge(b, x0, x1, y0, y1, eaves, top, look, roof, along=True):
    """A gabled roof over a rectangle; its ridge runs along x, or along y."""
    if along: m = (y0 + y1) / 2; b.face([(x0, y0, eaves), (x1, y0, eaves), (x1, m, top), (x0, m, top)], roof); b.face([(x1, y1, eaves), (x0, y1, eaves), (x0, m, top), (x1, m, top)], roof); b.face([(x1, y0, eaves), (x1, y1, eaves), (x1, m, top)], look); b.face([(x0, y1, eaves), (x0, y0, eaves), (x0, m, top)], look)
    else: m = (x0 + x1) / 2; b.face([(x1, y0, eaves), (x1, y1, eaves), (m, y1, top), (m, y0, top)], roof); b.face([(x0, y1, eaves), (x0, y0, eaves), (m, y0, top), (m, y1, top)], roof); b.face([(x0, y0, eaves), (x1, y0, eaves), (m, y0, top)], look); b.face([(x1, y1, eaves), (x0, y1, eaves), (m, y1, top)], look)


def old():
    stone, light, copper, gold = W('ada391', '474e54', bay=2.6, floor=3.7, x=(.28, .74), y=(.22, .8), deep=.3), W('cdc6b6', '4d545a', bay=2.6, floor=3.7, x=(.28, .74), y=(.22, .8), deep=.3), bare('7f9a86'), bare('bf9440', .5)
    b = make('National Newark Building', (29, 'lot', stone), (62, (-27, -18, 24, 14), stone), (90, (-21, -16, 21, 11), stone), (122, (-15, -12.5, 18, 8), [(110, stone), light])); b.loft([(122, rect(1.5, -2.2, 31, 19)), (142, rect(1.5, -2.2, 12, .4))], copper, copper); out = [b]
    tan, crown = W('b49f82', '474d52', bay=2.4, floor=3.6, x=(.28, .74), y=(.22, .8), deep=.3), W('d6cbb4', '51575b', bay=2.4, floor=3.6, x=(.28, .74), y=(.22, .8), deep=.3); out.append(make('Eleven80', (82, 'lot', tan), (104, (-17, -13, 21, 13), tan), (124, (-12, -10, 19, 10), tan), (137, (-8, -7, 15, 7), crown)))
    out.append(make('Firemen’s Insurance Building', (67, 'lot', [(56, light), crown]))); out.append(make('Kinney Building', (48, 'lot', tan)))
    b = make('Walker House (New Jersey Bell)', (30, (-32, -24, 42, 40), tan), (62, (-32, -24, 23, 21), tan), (69, (-22, -15, 14, 12), crown), (75, (-15, -10, 7, 8), crown)); b.prism(circle(-4, -1, 5, 8, 22.5), 75, 81, crown); dome(b, -4, -1, 5, 81, 4.5, bare('b9ad93'), 8, 3); out.append(b)
    umber = brick('7d5a43', '3f4549', floor=3.6, bay=2.6, x=(.3, .7), y=(.22, .78)); b = make('Military Park Building', (44, 'lot', umber), (62, (-33, -15, 29, 0), umber), (81, (-18, -11, -4, 4), umber)); out.append(b)
    b = make('165 Halsey Street (Bamberger’s)', (60, 'lot', W('cfc8b8', '4b5257', bay=5.4, floor=4.3, x=(.12, .88), y=(.16, .84), deep=.3)), (69, (-20, -30, 40, 34), bare('9a9b99'))); out.append(b)
    out.append(make('Hahne & Co.', (25, 'lot', W('a07d63', '474e53', bay=5.6, floor=5, x=(.14, .86), y=(.16, .84), deep=.35)))); return out


def office():
    black, white = W('d3d4d0', '22272a', bay=1.6, floor=4.1, kind='bands', x=(.04, .96), y=(.2, .98), gloss=.95), W('dcdcd6', '262c30', bay=3.9, floor=4, x=(.1, .9), y=(.3, .86), deep=.5); shed, dim = bare('a9a69c'), bare('5a5d5f'); marble = W('dfe0dc', '4d5a62', bay=1.7, floor=4.4, x=(.3, .72), y=(.2, .74), deep=.3)
    out = [make('Prudential Plaza', (18, 'lot', marble), (113, (-27, -13, 40, 15), marble), (117, (-20, -9, 34, 11), shed)),
           make('80 Park Plaza', (110, [(-34, -17), (-31, -20), (31, -20), (34, -17), (34, 17), (31, 20), (-31, 20), (-34, 17)], W('33423f', '3a5a5c', bay=1.6, floor=4.1, x=(.04, .96), y=(.05, .97), gloss=1, shine=.4))),
           make('One Gateway Center', (109, 'lot', [(9, W('d2d2cc', '20262a', bay=7.4, floor=9, x=(.12, .88), y=(.02, .9), deep=1.5)), white]), (114, (-14, -13, 13, 10), shed)),
           make('Two Gateway Center', (83, 'lot', W('54483f', '262b2e', bay=1.5, floor=4.4, x=(.24, .8), y=(.26, .76), gloss=.9)), (90, (-22, -13, 9, 16), shed)),
           make('Three and Four Gateway Center', (16, 'lot', black), (69, [(-63, 17), (-55, 26), (-35, 26), (-14, 7), (-14, -17), (-24, -28), (-38, -28), (-63, -3)], black), (75, (-55, -12, -28, 13), dim), (88, [(-5, 0), (4, 4), (22, 26), (52, 26), (52, 1), (32, -20), (22, -26), (-5, -26)], black), (93, (6, -15, 30, 8), shed))]
    net, foot = W('d0d6d7', '46687f', bay=7, floor=4.2, x=(.08, .92), y=(.14, .95), gloss=1, shine=.3), W('d6d5cf', '54666f', bay=5, floor=4.6, x=(.14, .86), y=(.14, .86)); out.append(make('One Newark Center', (20, 'lot', foot), (88, [(-8, 15.5), (38, 7), (30.5, -40), (-17, -30)], net), (99, [(-4, 11), (33, 4), (27, -35), (-12.5, -26)], net)))
    out.append(make('DoubleTree Hotel at Gateway Center', (14, 'lot', foot), (39, (-34, -12, 35, 8), W('c5c1b6', '4a545a', bay=3.7, floor=2.9, x=(.2, .8), y=(.22, .82), deep=.4)))); rust = bands('9c6a50', '3f4a50', floor=4.1, bay=1.7, y=(.36, .9))
    out.append(make('Claremont Tower', (13, 'lot', bare('b3ab9a')), (48, [(-44, -6), (-43, 13), (-34, 18), (35, 19), (40, -16), (-14, -20)], rust), (52, (-29, -11, 22, 11), dim)))
    slate = W('7b736c', '2d3a42', bay=3, floor=4.1, x=(.07, .93), y=(.16, .94), gloss=1); out.append(make('Newark Legal Center', (14, 'lot', slate), (94, [(-40, -13), (42, -13), (36, 2), (20, 15), (6, 19), (-12, 19), (-34, 3)], slate), (100, [(-20, -8), (22, -8), (10, 9), (-5, 10)], shed)))
    out.append(make('Two Riverfront Plaza', (48.7, 'lot', bands('d9dad6', '5b7080', floor=4.1, bay=1.7, y=(.36, .95))), (53, (-36, -16, -20, 4), shed)))
    pru = W('566d80', '33526c', bay=1.6, floor=4.3, x=(.05, .95), y=(.06, .97), gloss=1, shine=.35); out.append(make('Prudential Tower', (14, 'lot', W('dcdddb', '4d6472', bay=4, floor=7, x=(.1, .9), y=(.12, .86))), (94, (-46, -20, 40, -3), pru), (94, (-39, -58, 36, -29), pru), (97, (-30, -52, 24, -34), bare('c9cbca'))))
    fins = piers('dad9d3', '3d464c', bay=1.8, floor=3.9, x=(.34, .92), y=(.08, .94), deep=.6); out += [make('550 Broad Street', (74, 'lot', fins)), make('Rodino Federal Building', (67, 'lot', piers('b9b4a8', '4a5358', '9c978c', bay=3.4, floor=4, x=(.2, .8), y=(.14, .86), deep=.6)))]
    out.append(make('One Washington Park', (75, 'lot', piers('8a5844', '383b3c', '7a4c3a', bay=3.3, floor=4.1, x=(.22, .8), y=(.18, .8), deep=.4)), (80, (-9, -9, 25, 9), dim)))
    solar = panes('a9b0b2', '586974', floor=4.2, bay=1.7, y=(.14, .96)); out += [make('One and Two Penn Plaza East', (74, 'lot', solar)), make('Three Penn Plaza East', (89, 'lot', solar))]; return out   # grey glass and aluminium after a description, GUESS


def homes():
    icon = W('d6d9d8', '587083', bay=3.4, floor=3.1, x=(.14, .92), y=(.1, .9), gloss=.95); clay = grid('b0705a', '4c5a62', bay=3.2, x=(.18, .84), y=(.16, .88)); out = [make('Iconiq 777', (20, 'lot', W('d9d9d5', 'a9714d', bay=9, floor=20, x=(.06, .94), y=(.3, .92), gloss=.1)), (112, (0, -8, 34, 13), icon), (112, (-27, -8, 0, 13), clay), (116, (-12, -4, 18, 9), bare('8f9294')))]
    out.append(make('One Theater Square', (86, 'lot', [(17, W('b9b6ae', '4d5b64', bay=4, floor=4.6)), grid('9aa0a2', '4c5e6a', bay=3.1, x=(.1, .9), y=(.14, .92))])))   # GUESS
    mies = W('8f9598', '4b5a63', bay=2.9, floor=2.85, x=(.07, .93), y=(.2, .95), gloss=.95); out += [make(n, (64, 'lot', mies), (67, w, bare('84888a'))) for n, w in (('Pavilion Apartments South', (-24, -4, 22, 5)), ('Pavilion Apartments North', (-24, -4, 22, 5)), ('Colonnade Apartments', (-60, -4, 58, 5)))]; return out   # Mies van der Rohe, 1960


def halls():
    red, pale, glass = W('96594a', '4a5459', bay=6, floor=8, x=(.2, .8), y=(.2, .8), deep=.3), bare('e4e4e0'), W('9fb0b6', '4b6674', bay=2.6, floor=5, x=(.05, .95), y=(.06, .95), gloss=1)
    b = make('Prudential Center', (17, 'lot', red), (24, (-60, -52, 84, 62), glass), (33, [(-38, -22), (-34, -42), (-25, -52), (40, -66), (52, -60), (58, -50), (72, 35), (66, 45), (55, 50), (-12, 66), (-22, 62), (-26, 50)], bare('8d959a'))); out = [b]
    for x, y in ((-52, -65), (78, -65)): b.prism(circle(x, y, 11, 20), 0, 29, glass, pale)
    wall, copper, zinc = brick('a5634b', '49535a', floor=5.4, bay=5, x=(.3, .7), y=(.2, .75)), bare('6f9486'), bare('a8a294'); b = make('New Jersey Performing Arts Center', (15, 'lot', wall), (20, (34, -42, 58, -18), wall), (28, (-17, -26, 24, 40), wall), (34, (-12, 18, 20, 40), zinc)); b.prism(circle(-26, -28, 11.5, 20), 14.9, 18, zinc, False); dome(b, -26, -28, 11.5, 18, 6, copper, 20, 3); out.append(b)
    # City Hall, 1906
    stone, gold = W('cdc8ba', '4b5358', bay=3.2, floor=5, x=(.26, .74), y=(.18, .8), deep=.4), bare('c39a45', .5); b = make('Newark City Hall', (20, 'lot', stone)); slate = bare('6d8276')
    for x, y, w, d in ((-31, 17, 11, 15), (31, 17, 11, 15), (-31, -13, 11, 13), (31, -13, 11, 13), (2, 18, 20, 12)): b.loft([(20, rect(x, y, w, d)), (26, rect(x, y, w * .5, d * .5))], slate, slate)
    b.prism(rect(0, 0, 24, 24), 20, 24, stone); b.prism(circle(0, 0, 9.8, 20), 24, 33, W('d6d1c3', '4b5358', bay=3, floor=9, x=(.2, .8), y=(.12, .84), deep=.6), None); dome(b, 0, 0, 9.4, 33, 10, gold, 20, 5); b.prism(circle(0, 0, 1.8, 8), 42.6, 46, stone, False); dome(b, 0, 0, 1.9, 46, 2.6, gold, 8, 2); out.append(b)
    # The cathedral, begun in 1899. Its towers stand turned by an eighth; 71 metres are published, all other heights follow photographs
    granite, plain, roof = W('b1ab9e', '454d53', '8f897d', bay=5.2, floor=16, x=(.24, .76), y=(.2, .84), deep=.7), bare('b1ab9e'), bare('6c7477'); b = make('Cathedral Basilica of the Sacred Heart', (9, 'lot', plain))
    b.prism([(-55, -15), (28, -15), (38, -9), (42, -1), (38, 7), (28, 13), (-55, 13)], 9, 16, granite); b.prism([(-55, -8), (27, -8), (33, -5), (35, -1), (33, 3), (27, 6), (-55, 6)], 16, 29, granite); ridge(b, -55, 27, -8, 6, 29, 39, plain, roof); b.loft([(29, [(27, -8), (33, -5), (35, -1), (33, 3), (27, 6)]), (39, [(27, -1), (27.1, -1), (27.2, -1), (27.1, -1), (27, -1)])], roof)
    b.prism([(-7, -24), (7, -24), (7, 22), (-7, 22)], 9, 29, granite); ridge(b, -7, 7, -24, 22, 29, 39, plain, roof, along=False); b.prism(rect(-58, -1, 9, 16), 9, 31, granite); ridge(b, -62.5, -53, -9, 7, 31, 41, granite, roof)
    for y in (-18, 16):
        b.prism(rect(-58, y, 13, 13, 45), 0, 36, granite); b.prism(rect(-58, y, 11.6, 11.6, 45), 36, 56, W('b6b0a3', '3a4146', '9a9488', bay=3.9, floor=20, x=(.24, .76), y=(.1, .86), deep=1)); spire(b, rect(-58, y, 7.4, 7.4, 45), 56, 71, plain)
        for a in range(0, 360, 90): spire(b, rect(-58 + 7.4 * np.cos(np.radians(a)), y + 7.4 * np.sin(np.radians(a)), 2.2, 2.2, 45), 56, 64, plain)
    b.prism(circle(0, -1, 2.3, 8), 36, 48, copper, False); spire(b, circle(0, -1, 2.6, 8), 48, 79, copper); out.append(b); return out


def buildings(): return old() + office() + homes() + halls()
