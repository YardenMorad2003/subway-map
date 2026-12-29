"""Towers of Brooklyn and Queens built since the city's 3-D model of 2014. There the map only had the outline of the whole lot, pulled up to the height of the tower, so most of them stood there as one huge block of glass.

newer.json: for each its middle, its turn, its lot and the parts that OpenStreetMap's volunteers drew, all in the lot's own axes. Where they drew no parts, the tower on its base was read by eye off the city's own aerial photo of 2024
(which shows every roof straight from above): right to about a metre. The top height is the city's or OpenStreetMap's. How high the bases and shoulders are is counted off photographs or guessed.
Colours and windows were read off photographs by eye, never measured. GUESS: no photograph was found, the wall is what is usual for such a building today.
"""
import json
import os

import shapely

from boroughs import W, bands, bare, brick, grid, panes, piers
from kit import NAMES, Building
from parts import stacked

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'newer.json')))
shape = lambda rings: shapely.make_valid(shapely.Polygon(rings[0], rings[1:]))


def raised(name, key, *blocks, held=LIST):
    """blocks: (height, where, wall). where: 'lot', a rectangle (left, low, right, high), a list of corners, or numbers of OSM's parts in a set; wall: a style, or [(up to this height, style), ..., style for the rest]."""
    x, y, turn, lot, parts = held[str(key)]; lot = shape(lot); b = Building(name, x, y, turn); out, walls = [], []
    for high, where, wall in blocks:
        g = lot if isinstance(where, str) else shapely.union_all([shape(parts[i][1]) for i in where], grid_size=.05) if isinstance(where, set) else shapely.intersection(shapely.buffer(lot, .5, join_style='mitre'), shapely.box(*where) if isinstance(where, tuple) else shapely.Polygon(where))
        low = 0
        for z, w in [*(wall[:-1] if isinstance(wall, list) else ()), (high, wall[-1] if isinstance(wall, list) else wall)]:
            z = min(z, high)
            if z > low: out += [(q, low, z, z, '', None, False, str(len(walls)), '') for q in shapely.get_parts(g) if q.geom_type == 'Polygon']; walls.append(w); low = z
    for p, tag, _ in stacked(out): b.face(p, walls[int(tag)] if tag and tag.isdigit() else None)
    return b


def parts_of(name, key, wall, shed, up=0, skip=()):
    """All of OSM's parts at their own heights; those above `up` are machine floors."""
    return raised(name, key, *((h, {i}, shed if up and h > up else wall) for i, (h, _) in reversed(list(enumerate(LIST[str(key)][4]))) if i not in skip))


def brooklyn():
    shed = bare('8d9092'); cream = grid('cdbfa6', '46545e', floor=3.2, bay=3.6, x=(.1, .9), y=(.14, .9), deep=.35); clear = panes('a3b1b8', '587080', floor=3.15, bay=1.7, y=(.14, .97)); dark = grid('43484c', '435561', floor=3.1, bay=2.8, x=(.05, .95), y=(.1, .95), deep=.4)
    pale = grid('c9c8c2', '47545c', floor=3.05, bay=3.4, x=(.08, .92), y=(.16, .9), deep=.4); brown = grid('86604d', '414b51', floor=3.6, bay=4.2, x=(.14, .86), y=(.14, .84), deep=.45); white = grid('dcdad4', '4f5c64', bay=3.2, x=(.14, .86), y=(.14, .88), deep=.5); base = grid('b9b4aa', '46525a', floor=4.2, bay=4.2, x=(.12, .88), y=(.12, .84), deep=.4)
    out = [raised('The Rocklyn (625 Fulton Street)', 0, (6.8, {10}, base), (13.6, {9}, base), (40.8, {8}, cream), (91.8, {7}, cream), (95.2, {6}, [(84, cream), clear]), (98.6, {5}, shed), (105.4, {4}, dark), (119, {3}, [(100, cream), clear]), (132.6, {2}, [(100, cream), clear]), (136, {1}, clear), (139.9, {0}, shed)),
           raised('The Bellslip', 3, (31, {1, 2}, grid('d3c6ac', '47585f', floor=3.1, bay=3, x=(.12, .88), y=(.12, .9), deep=.4)), (121.9, {0}, grid('3f4a4e', '3f5a63', floor=3.1, bay=2.6, x=(.06, .94), y=(.08, .94)))),
           raised('Ocean Drive', 4, (9, 'lot', base), *((67.1, w, bands('e6e8e6', '5f8692', floor=3.2, bay=3.4, y=(.34, .97), deep=.5)) for w in ([(-24.5, 30), (12, 30), (5.5, 14), (-30, 14)], [(-44, -13), (.7, -13), (-6, -27.5), (-49.5, -27.5)])))]
    kent = panes('a9b5bb', '567081', floor=3.1, bay=1.7, y=(.12, .97)); out += [parts_of('420 Kent Avenue', 6, kent, shed, up=70), raised('416 Kent Avenue', 65, (18, 'lot', kent), (62, (-20, -17, 26, -9), kent), (68.6, (-12, -9, 23, 9), kent))]
    umber = grid('8a6f5c', '47545c', floor=3.05, bay=3.4, x=(.08, .92), y=(.16, .9), deep=.4); out.append(raised('33 Bond Street', 7, (10, {11}, base), (12, {10}, base), (15, {7, 8, 9}, base), (43.9, {6}, pale), (76.2, {4, 5}, [(43.9, pale), umber]), (80, {0, 1}, shed)))
    out.append(raised('2286 Cropsey Avenue', 12, (9, 'lot', base), (22, (-24, -29.8, 35, -20), base), (22, (-5, -18.5, 35, -10), base), (22, (-5, 24, 34, 31), base), (73.2, (-23.7, -20, -5.3, 20), grid('6d7176', '46525b', floor=3.1, bay=3, x=(.08, .92), y=(.2, .95), deep=.6))))
    out.append(raised('PLG (123 Linden Boulevard)', 20, (14.6, 'lot', white), (71.5, {2}, white), (87.5, {1}, panes('cfd3d4', '5a7484', floor=3.1, bay=1.8, y=(.1, .97))), (91, {0}, shed)))
    out.append(raised('420 Carroll Street', 21, (20, (-46, -20, -8, 28), base), (20, (7, -44, 36, 28), base), (68.3, (-32, -10.7, -11.6, 18.5), piers('dedcd5', '4b555c', 'c4c2bb', floor=3.05, bay=2.6, x=(.3, .82), y=(.16, .9), deep=.4)), (62, (8.7, -30, 34, 6.8), grid('55595c', '48565f', floor=3.05, bay=2.8, x=(.12, .88), y=(.14, .9), deep=.4))))
    out.append(raised('Society Brooklyn (500 Degraw Street)', 18, (20, (-40, 7, 40, 40), brown), (20, (-40, -40, -26, 40), brown), (20, (26, -40, 40, 40), brown), (20, (-40, -40, 40, -12), brown), (6, 'lot', brown), (68.6, (-13, 7, 25.6, 26), dark)))
    red = grid('a8685a', '48545b', floor=3.1, bay=2.8, x=(.2, .8), y=(.16, .86), deep=.4); tan = grid('c3b49c', '48545b', floor=3.1, bay=2.8, x=(.2, .8), y=(.16, .86), deep=.4)   # after a drawing; which of the two is the red one and where on its lot each tower stands is a guess
    out += [raised('Nevins Landing South', 28, (22, 'lot', red), (62, (-29, -28, -4, 6), red), (68.6, (-27, -26, -6, 4), red)), raised('Nevins Landing North', 30, (22, 'lot', tan), (62, (-29, -6, -4, 28), tan), (68, (-27, -4, -6, 26), tan)), raised('Westmark (395 Carroll Street)', 33, (24, 'lot', tan), (68.6, (-10, -34, 28, -13), tan))]
    out.append(raised('The Shoreline', 34, (8, 'lot', base), (14, (9.7, -16, 24.5, 13), base), (105, (-8.5, 5, 8.5, 12.7), clear), (111.3, (-15.8, -15, 7, 5), panes('8fa3ad', '4d6a7e', floor=3.2, bay=1.6, y=(.12, .97)))))
    stone = W('c9bfae', '39444c', bay=3.2, floor=3.15, x=(.1, .9), y=(.1, .95), deep=.5, gloss=.85); out.append(raised('The Dupont', 41, (14, 'lot', stone), (60, (-21, -16, -5, -7.5), stone), (108, (-21, -7.5, 23, 9.5), stone), (121.6, (-14, -7, 17, 5.5), stone)))
    out.append(raised('Hanover House', 43, (14, 'lot', W('7a4c3c', '3c464c', bay=7, floor=14, x=(.14, .86), y=(.02, .8), deep=.8)), (94, (-21.5, -12, 20.6, 8), grid('95544a', '4c5b66', floor=3.1, bay=3.4, x=(.1, .9), y=(.12, .9), deep=.35)), (100.6, (-12, -7, 17, 6), grid('95544a', '4c5b66', floor=3.1, bay=3.4, x=(.1, .9), y=(.12, .9), deep=.35))))
    out.append(raised('Bridgeview Dumbo (69 Adams Street)', 53, (22, 'lot', W('8a5f4a', '39434a', bay=5.5, floor=7, x=(.06, .94), y=(.06, .94), deep=.6)), (92.4, (-24, -7.5, 28, 7), piers('7d5b4b', '3f484e', '6a4d40', floor=3.1, bay=2.8, x=(.26, .84), y=(.1, .92), deep=.5))))
    out.append(raised('22 Chapel Street', 54, (8, 'lot', base), (43, {1}, grid('a9a59c', '47535a', bay=3, x=(.18, .84), y=(.16, .86), deep=.35)), (74.1, {0}, grid('a9a59c', '47535a', bay=3, x=(.18, .84), y=(.16, .86), deep=.35))))   # GUESS
    light, warm = grid('c2c0b8', '45525a', bay=3, x=(.1, .9), y=(.12, .9), deep=.35), grid('a59c90', '45525a', bay=3, x=(.1, .9), y=(.12, .9), deep=.35)
    out += [raised('595 Dean Street, east tower', 56, (26, 'lot', brown), (87.5, [(-3, 18), (37.5, 7.2), (37.5, -12), (-3.5, -1.6)], [(26, brown), light])), raised('595 Dean Street, west tower', 67, (26, 'lot', brown), (70.1, [(9.5, 13.5), (40, 5.5), (40, -13), (9.5, -5.5)], [(26, brown), warm]))]
    grey = grid('8f8f8c', '39434a', bay=2.8, x=(.2, .82), y=(.14, .84), deep=.4); out.append(raised('Plank Road (662 Pacific Street)', 78, (14, 'lot', grey), (48, (7.5, -12, 34, 10.5), grey), (58, (-30, -15, -5, 14.5), grey), (72, (-19, -12, 8, 12), grey), (82.9, (-10, -7, 8, 5), grey)))
    tile = grid('8f7d6c', '414b51', bay=3, x=(.22, .8), y=(.2, .84), deep=.35); out.append(raised('The Boerum', 80, (10, 'lot', tile), (40, (23, 4, 39, 19.5), tile), (64, (-20.6, -28, -2.7, 19), tile), (64, (-2.7, 4, 6.5, 19), tile)))
    out.append(raised('321 Wythe Avenue', 86, (8, 'lot', dark), (20, (-2, -21, 21, 28), grid('55585a', '414d55', bay=3, x=(.16, .84), y=(.16, .86))), (50, (-27.7, -19.6, -17.5, 4), white), (64.6, (-27.7, -12, 11, 4), [(48, white), grid('55585a', '414d55', bay=3, x=(.16, .84), y=(.16, .86))])))
    clay = grid('7f4a3e', '3d474d', floor=3, bay=3, x=(.2, .8), y=(.18, .84), deep=.35); out.append(raised('535 Carlton Avenue', 90, (8, 'lot', dark), (34, (-32, -26, -16.4, 17), clay), (40, (-16.4, -.5, 15.5, 17), clay), (67.4, (15.5, -21, 34, 17), clay)))
    out.append(raised('The Parkline', 91, (7.3, {12, 13}, base), (37.4, {6}, white), (66.2, {3, 4, 5}, grid('d9d5ca', '4e5b63', bay=3, x=(.22, .8), y=(.22, .84), deep=.3)), (69.9, {1, 2}, grid('d9d5ca', '4e5b63', bay=3, x=(.22, .8), y=(.22, .84), deep=.3)), (73.2, {0}, shed)))
    mix, copper, silver = grid('8d5a4a', '3b444a', bay=2.6, floor=2.95, x=(.24, .8), y=(.2, .84)), grid('84705f', '404a50', bay=2.6, floor=2.95, x=(.24, .8), y=(.2, .84)), grid('c6c8c8', '4b575f', bay=2.6, floor=2.95, x=(.24, .8), y=(.2, .84)); out.append(raised('38 Sixth Avenue', 93, (26, 'lot', mix), (66.4, (-32.5, -10.5, 33, 10.3), [(26, mix), (44, silver), copper])))
    out.append(raised('Avalon Brooklyn Bay', 100, (12, 'lot', base), (60, (-29, -10, -4.5, 10), panes('c3ccd0', '5a7888', floor=3.1, bay=1.9, y=(.14, .97))), (95.7, (-4.5, -12, 28, 14), panes('c3ccd0', '5a7888', floor=3.1, bay=1.9, y=(.14, .97)))))
    lime = grid('d3cfc4', '49565f', bay=2.6, floor=3.3, x=(.2, .82), y=(.14, .86), deep=.4); out.append(raised('One Boerum Place', 118, (45, 'lot', lime), (58, (-13, -17, 32, 11), lime), (76.2, (-9, -7.4, 28, 10), lime)))
    soot = grid('a9a6a0', '3c454b', bay=2.8, x=(.24, .8), y=(.16, .86), deep=.35); out.append(parts_of('The Brooklyn Grove (10 Nevins Street)', 129, soot, shed)); steel, rust = grid('3a3d40', '4a5a64', bay=2.8, floor=3.3, x=(.08, .92), y=(.1, .92), deep=.4), grid('8b5546', '3a4247', bay=2.8, floor=3.3, x=(.18, .82), y=(.14, .86), deep=.4)
    out.append(raised('One Flatbush Avenue', 138, (10, 'lot', steel), (44.2, {3, 4}, rust), (62.7, {2}, [(44.2, rust), steel]), (67, {0, 1}, shed)))
    out.append(raised('570 Fulton Street', 172, (71.6, 'lot', [(12, bare('2e3032')), W('b5613a', '50616b', bay=3.6, floor=3.1, x=(.22, .84), y=(.08, .9), deep=.5)])))
    raven = grid('c4b8a0', '4a555c', bay=3.2, floor=3, x=(.2, .8), y=(.2, .82), deep=.3); out.append(raised('Raven Hall', 60, (22, 'lot', raven), (46, (-27, -18, 20, 17), raven), (57, (-21, -3, 20, 16), raven), (67.1, (-21, -3, -1.6, 16), raven)))
    ebbets = brick('8f5a48', '40464a', floor=2.7, bay=3.2, x=(.18, .82), y=(.3, .82)); out += [raised(f'Ebbets Field Apartments ({i})', k, (64.3, 'lot', ebbets)) for i, k in enumerate((150, 182, 183, 185, 189, 190), 1)]
    glass = panes('c5cfd3', '4f6d80', floor=4.6, bay=2.4, y=(.24, .97)); out.append(parts_of('Ruth Bader Ginsburg Hospital', 'rbg', glass, shed)); out.append(parts_of('141 Willoughby Street', 'willoughby', piers('c9c6bd', '4d5f6b', '6d7a80', floor=4, bay=1.8, x=(.26, .94), y=(.1, .94)), shed))
    out.append(raised('594 Powell Street', 210, (9, 'lot', brick('98604e'))))   # three floors; the list of heights says 129 metres, which is wrong
    # GUESS from here on: shape from the photo or OSM, wall unknown
    plain, buff, slate = grid('b7b1a6', '48545c', bay=3, x=(.16, .84), y=(.18, .86), deep=.35), grid('bda98c', '48545c', bay=3, x=(.2, .8), y=(.2, .84), deep=.3), grid('83878a', '4a5a64', bay=3, x=(.1, .9), y=(.14, .92), deep=.3)
    out += [parts_of('45 Hoyt Street', 42, slate, shed, up=80), raised('Sea Breeze Tower', 47, (8, 'lot', base), (67.1, (-27.6, -17.5, 5, 0), plain)), parts_of('436 Albee Square', 102, slate, shed, up=100), parts_of('189 Montague Street', 139, buff, shed, up=70), parts_of('31 Spencer Street', 154, white, shed), parts_of('415 Red Hook Lane', 160, plain, shed, up=70)]
    out += [raised('200 Montague Street', 161, (14, 'lot', base), (65.5, (-14.8, -6, 15.2, 10.8), buff)), raised('237 Duffield Street', 179, (12, 'lot', base), (63.7, (-8, -12, 3.5, 12.5), slate))]
    return out


def queens():
    shed = bare('8d9092'); clear = panes('8ea0a8', '526a7b', floor=3.15, bay=1.7, y=(.12, .97)); base = grid('a89f92', '46525a', floor=4.4, bay=4.4, x=(.12, .88), y=(.12, .84), deep=.4); bronze = grid('a8906f', '3f4e56', floor=3.1, bay=4.5, x=(.08, .92), y=(.1, .92), deep=.5); red = brick('8a5a49', '3f484d', floor=4, bay=3.6, x=(.16, .84), y=(.2, .8))
    out = [raised('20 and 30 Halletts Point', 2, (14, 'lot', base), (84.4, [(-43, 21), (-27, 20), (-37.5, -9), (-57, -12)], clear), (76, [(27.8, 16.7), (47, 9.7), (30.5, -11), (11, -11)], clear)),
           raised('10 Halletts Point', 11, (6, 'lot', base), (14, (-42, -29, 40, -21), base), (40, [(-30, 27), (-11, 27), (-11, -19), (-41.5, -19), (-41.5, 17), (-30, 17)], bronze), (56, (-25, -5, -11, 18), bronze), (71, [(11, 17), (23, 27.6), (27, 24), (34, 30), (37.6, 16), (29, 9), (29, -21), (11, -21)], bronze)),
           raised('92-23 168th Street', 5, (9, 'lot', red), (76.2, {1}, grid('d4d6d4', '50697c', floor=3, bay=3.2, x=(.14, .86), y=(.18, .88))), (64, {0}, grid('8c8f92', '4a5963', floor=3, bay=3.2, x=(.14, .86), y=(.18, .88))))]
    dusk = grid('6b584a', '4a5358', floor=3.05, bay=3, x=(.08, .92), y=(.12, .9), deep=.4); out.append(raised('The Monarch (163-05 Archer Avenue)', 22, (14, 'lot', dusk), (50, [(23.5, 29.6), (38.8, 31.6), (34.7, 9), (20.4, 9)], dusk), (50, [(-44, 0), (-23.5, 8), (-18, 0), (-31.6, -11)], dusk), (76.2, [(-13, 12), (15, 6), (15, -7), (13, -2), (-18, 4)], dusk), (76.2, [(15, 6), (31.6, 9), (30.6, -7), (15, -7)], dusk)))
    coal = grid('4a4644', '3e474d', floor=3.1, bay=3, x=(.24, .8), y=(.16, .84), deep=.4); out.append(raised('The Ridgewood (350 St Nicholas Avenue)', 26, (14, 'lot', bands('a0785c', '454e54', floor=4.6, bay=3, y=(.62, .92))), (57, [(-19.6, 8), (-7, 16), (-4, 15), (7, 4), (13, -3), (17.6, -13), (15, -16), (-3, -17), (-7, -13), (-18, 2)], coal), (63.1, [(-4, 4), (6, 3), (10, -9), (-4, -10)], coal)))
    ribs = W('d6d8d6', '3f4a52', '6b747a', bay=2.2, floor=3.05, x=(.34, .92), y=(.1, .94), gloss=.85); out.append(raised('The Crossing at Jamaica, south side', 27, (12, 'lot', W('c9c9c5', '4b565d', bay=3, floor=5, x=(.12, .88), y=(.14, .86))), (46, (-43, -14.6, -10, 4.4), ribs), (76.5, (-10, -14.6, 47.5, 4.4), ribs)))
    beige = grid('b9a58b', '55646d', floor=3.05, bay=2.6, x=(.16, .84), y=(.12, .9), deep=.35); out.append(raised('One Archer', 50, (22, 'lot', red), (75.3, [(-17, 14), (-5, 14), (-4, -9), (20, -13), (19.5, -21), (-16, -16)], beige)))
    lime = piers('cdbfa5', '56636b', 'b3a68e', floor=3.2, bay=3.4, x=(.22, .82), y=(.1, .92), deep=.4); out.append(raised('Trylon Tower', 59, (26, 'lot', lime), (46, (-34, -15, 34, 2), lime), (66.1, (-22.5, -15, 23.5, 9), lime)))
    out.append(raised('Aurora (29-11 Queens Plaza North)', 69, (14, 'lot', base), (100, {0}, piers('b3a48d', '454f56', '4c4e50', floor=2.95, bay=3, x=(.2, .8), y=(.16, .86), deep=.3))))
    frame = W('cfcabd', '566a76', bay=5.5, floor=6.4, x=(.08, .92), y=(.08, .93), gloss=.95, deep=.4); out.append(raised('Aura (23-10 42nd Road)', 82, (14, 'lot', frame), (123.4, (-15.6, -15.2, 12, 7.5), frame)))
    out.append(raised('Alvista Towers', 83, (10, 'lot', base), (60, (-38, -9, -30, 7), piers('b39c7c', '4a5459', '55504a', floor=3, bay=3, x=(.24, .8), y=(.18, .86), deep=.3)), (75.3, (-30, -9, 32, 7), piers('b39c7c', '4a5459', '55504a', floor=3, bay=3, x=(.24, .8), y=(.18, .86), deep=.3))))
    pearl = bands('c7cdd0', '6c8590', floor=3.2, bay=1.8, y=(.22, .97)); out += [raised(f'131-02 40th Road ({i})', k, (68.6, 'lot', pearl)) for i, k in enumerate((96, 156, 157), 1)]
    out.append(raised('46-15 Center Boulevard', 79, (129.8, 'lot', [(16, panes('a3abad', '5a6a73', floor=4., bay=2.)), W('a9b8b5', '5d7d80', '8ba09f', bay=1.6, floor=3.05, x=(.06, .94), y=(.24, .95), gloss=1, shine=.2)])))
    # GUESS from here on: shape from the photo or OSM, wall unknown
    plain, buff, slate = grid('b7b1a6', '48545c', bay=3, x=(.16, .84), y=(.18, .86), deep=.35), grid('bda98c', '48545c', bay=3, x=(.2, .8), y=(.2, .84), deep=.3), grid('83878a', '4a5a64', bay=3, x=(.1, .9), y=(.14, .92), deep=.3)
    out += [raised('98-08 Queens Boulevard', 14, (8, 'lot', base), (22, (4, -14, 50, 8), plain), (83.2, (-50, -14, 4, 8), plain)), raised('38-59 11th Street', 23, (7, 'lot', base), (59, (-6, -4, 37, 14), slate)), raised('34-46 Vernon Boulevard', 37, (20, 'lot', plain), (53, {0, 1}, plain)), raised('147-35 95th Avenue', 52, (77.4, 'lot', plain))]
    out += [raised('26-36 Jackson Avenue', 58, (14, 'lot', base), (150, (-12.3, -15.7, 6.5, -3.5), clear), (155.4, (-12.3, -3.5, 15.7, 14.5), clear)), raised('26-25 4th Street', 61, (10, 'lot', base), (68.6, (-45.6, -11, -5.4, 9), buff)), raised('63rd Road tower', 89, (12, 'lot', base), (63.7, (-25, 0, 23.5, 14.5), plain))]
    out += [raised('27-21 44th Drive', 92, (8, 'lot', base), (84, {0}, slate)), raised('27-19 44th Drive', 148, (8, 'lot', base), (87, {0}, slate)), raised('52-09 31st Place', 103, (8, 'lot', base), (63.1, (-25.3, -19.8, -8.6, 15.8), slate)), raised('27-17 42nd Road', 107, (8, 'lot', base), (78.6, (-23.5, -14.2, 23.5, -1), slate), (78.6, (12.5, -14, 23.5, 14.2), slate))]
    out += [raised('90-75 Sutphin Boulevard', 113, (14, 'lot', base), (67.7, (0, -12.6, 17.6, 24), plain)), raised('45-30 Pearson Street', 120, (12, 'lot', base), (90.2, (-10.5, -15.2, 5.7, 15.3), clear)), raised('136-18 Maple Avenue', 127, (24, 'lot', plain), (60, (-10, -5, 17, 14), plain), (73.2, (-4.5, -5, 13.3, 11), plain))]
    out += [raised('25-30 Jackson Avenue', 141, (14, 'lot', base), (83.2, [(5.7, 10.8), (17.7, 7), (13.3, -12), (0, -8.2)], clear)), raised('42-10 27th Street', 143, (10, 'lot', base), (64.6, (-11, -14.6, 15.5, -7.5), slate), (64.6, (-1, -7.5, 9, 15), slate)), raised('149-3 Archer Avenue', 158, (22, 'lot', base), (63.4, (-21, -24, 2.2, 10), slate))]
    return out


def middle():
    """Newer houses of ten to twenty floors."""
    shed = bare('8d9092'); g = lambda wall, glass='46525a', **k: grid(wall, glass, floor=3.1, bay=3, x=(.16, .84), y=(.16, .88), deep=.35, **k); tan, red, grey, coal, white, dun = g('b39a76'), g('8c5746'), g('8f8f8c'), g('4f5356', '414e56'), g('d2d1cb', '4c5a63'), g('a08a72')
    base = grid('a9a59c', '46525a', floor=4.4, bay=4.4, x=(.12, .88), y=(.12, .84), deep=.4); glass = panes('b4c0c5', '587283', floor=3.4, bay=1.8, y=(.12, .97)); night = panes('5d6b75', '3f5361', floor=3.4, bay=1.8, y=(.1, .97))
    kent = W('a5614a', '4a5f6e', bay=6, floor=4.2, x=(.14, .92), y=(.1, .9), deep=.7); out = [raised('25 Kent Avenue', 3425961, (8.4, 'lot', kent), (16.8, (-40, 8, 57, 31), kent), (16.8, (-57, -31, 40, -5), kent), (29.4, (-36, 8, 52, 31), kent), (29.4, (-52, -31, 36, -5), kent), (42, (-31, 8, 47, 31), kent), (47, (-47, -31, 31, -5), kent), (44, (-32, -5, 36, 8), night))]
    out.append(raised('365 Bond Street', 3425036, *((h, {i}, red if h < 26 else shed if h > 45 else white) for i, (h, _) in reversed(list(enumerate(LIST['3425036'][4]))))))
    out.append(raised('363 Bond Street', 3421398, *((h, {i}, dun if h < 25 else coal) for i, (h, _) in reversed(list(enumerate(LIST['3421398'][4]))))))
    ship = W('6d625a', '4a575f', bay=3.4, floor=3.4, x=(.1, .9), y=(.12, .9), deep=.4); out.append(raised('The Huron', 3428521, (13.6, 'lot', ship), (46, (-74, -10, -29, 7), ship), (46, (4, -10, 48, 7), ship), (51, (-60, -5, -44, 4), shed), (51, (18, -5, 34, 4), shed)))
    out.append(raised('60 Water Street', 3398406, (10, 'lot', white), (28, (-36, 14, 17, 32), glass), (52, (16.8, -40, 40, 40), glass)))
    out.append(raised('1901 Surf Avenue', 3426189, (28, 'lot', tan), (53, (-58, 3, -4, 27), tan), (45, (-6, -41, 36, -20), tan)))
    out.append(raised('Academic Complex, City Tech', 3414138, (20, 'lot', white), (45.6, (-60, -5.5, 39, 40), bands('c9cccc', '5d7480', floor=4.6, bay=1.8, y=(.34, .94)))))
    out.append(raised('1045 Atlantic Avenue', 3430033, (5, 'lot', base), (53, (-57, -18, 57, 5), [(42, red), coal])))
    out.append(raised('Building 303, Brooklyn Navy Yard', 3425612, (18, {2, 3}, white), (39.2, {1}, bands('d0cec7', '4a5a64', floor=4.8, bay=2.4, y=(.36, .86), deep=.4)), (44.2, {0}, coal)))
    park = piers('a8957c', '3f4a51', '6b6258', floor=3.1, bay=3, x=(.24, .84), y=(.1, .92), deep=.45); out.append(raised('One Park Circle (11 Ocean Parkway)', 3429422, (5, 'lot', base), (48.6, [(-34, 8), (-34, 31), (10, 31), (43, 5), (34, -28), (-34, -28), (-34, -8), (20, -8), (20, 8)], park), (55, (-28, -20, 29, -9), park)))
    out.append(raised('Hotel Indigo (500 Metropolitan Avenue)', 3413996, (6, 'lot', base), (45.6, [(-32, 20), (-25, 25), (0, 2), (35, 0), (78, 10), (52, -8), (28, -7), (-8, -3)], W('4d5a66', '3a4c5b', bay=1.7, floor=3.2, x=(.08, .92), y=(.1, .95), gloss=1))))
    out.append(raised('475 Clermont Avenue', 3426518, (8, 'lot', base), (43, [(-26, 4), (-10, 34), (0, 34), (0, 16), (-14, -8)], dun), (49, (8, 14, 40, 36), dun), (49, (-10, -25, 40, -6), dun)))
    out.append(raised('1911 Atlantic Avenue', 3042334, (5, 'lot', base), (30, (-30, -6, -10, 30), tan), (30, (9, -6, 30, 30), tan), (44, (-30, -30, 30, -5), tan)))   # GUESS from here down to 'end of the guesses': plan from the photo, wall unknown
    out.append(raised('The Margo (180 Myrtle Avenue)', 3398227, (8, 'lot', base), (49, (-26, -24, -8, 23), dun), (44, (-8.5, 5, 22, 23), dun), (30, (12, -25, 23, -14), dun)))
    out.append(raised('166 Myrtle Avenue', 3420464, (8, 'lot', base), (48, (-22, -19, -4, 22), red), (44, (-4.5, 3, 27, 22), red), (24, (16, -20, 28, -10), red)))
    out.append(raised('The Williams', 3335970, (4, 'lot', base), (45, (-4, -13.5, 20, 11.5), coal)))
    out.append(raised('Chestnut Commons', 3426244, (31.8, {4}, tan), (44, {3}, tan), (47, {1, 2}, shed)))
    out.append(raised('67 Duffield Street', 3426082, (5, 'lot', base), (41, (-27, -21, -18, 31), coal), (41, (-27, -21, 40, 0), coal)))
    out.append(raised('35 Fourth Avenue', 3429236, (6, 'lot', base), (59, (-28, -16, -5, 16), grey), (45, (-5.5, -12, 30, 6), grey)))
    out.append(raised('3111 Ocean Parkway', 3254894, (5, 'lot', base), (48.2, (-23, 5, 23, 22), red)))
    out.append(raised('2119 Caton Avenue', 3397264, (44, 'lot', [(5, base), dun])))   # end of the guesses
    out.append(raised('Brooklyn Health Center (620 Fulton Street)', 3424471, (18, 'lot', glass), (49, [(-21, -10.5), (20, -10.5), (20, 21), (1, 20), (-7, 14)], glass), (54, [(-11, -8), (18, -8), (18, 18), (2, 18), (-6, 9), (-13, -2)], bare('7f878a'))))
    out.append(raised('One Nine Rockwell', 3430082, (12, 'lot', coal), (78, (-15, -13.5, 14, 11), g('a5a9ab', '55656f')), (85, (-13, -12, 12, 9), glass)))
    out.append(raised('The Guild', 3429273, (12, 'lot', coal), (62, (-22, -9.6, 22, 9), coal), (81, (-22, -3, 22, 9), coal)))
    out.append(raised('Ace Hotel Brooklyn', 3426306, (43, 'lot', W('8b8a86', '3b4449', bay=3.4, floor=3.3, x=(.16, .84), y=(.18, .84), deep=.4))))
    out.append(raised('249 Willoughby Avenue', 3424857, (12, 'lot', base), (30, (-28, -13, 24, -1), white), (54, (-17, -1.5, 25, 14), white)))   # GUESS
    out.append(raised('544 Carroll Street', 3429409, (6, 'lot', tan), (30, (-24, 0, 20, 18), tan), (30, (-2, -20, 20, 2), tan), (50, (-10, -2, 17, 14), tan)))
    axel = W('c9c5bc', '586872', bay=2.4, floor=3.2, x=(.18, .84), y=(.14, .88), deep=.4); out.append(raised('The Axel (545 Vanderbilt Avenue)', 3057522, (18, 'lot', piers('bfae97', '4a565d', 'a99a85', floor=4.2, bay=2.4, x=(.24, .8), y=(.12, .86), deep=.5)), (95.1, {0}, axel), (104.2, (-27, -1, -12, 20), shed)))
    out.append(raised('1 Hotel Brooklyn Bridge', 3401675, (20, 'lot', night), (39, [(-1, -16), (24, -17), (16, 18), (3, 18), (-4, -2)], night)))

    # Queens
    film = W('45494d', '525c62', bay=3.2, floor=9, x=(.3, .62), y=(.55, .8), deep=.2); pearl = W('d5d9da', '5a7a8e', bay=3.6, floor=3.3, x=(.2, .92), y=(.12, .92), gloss=.95); out.append(raised('Wildflower Studios', 4623202, (45.7, 'lot', film)))
    out.append(raised('Tangram House West', 4597144, (10, 'lot', white), (24, (-22, -2, 40, 42), bare('c9cccc')), (53, (-64, -36, -42, 39), pearl))); out.append(raised('Tangram House South', 4618349, (12, 'lot', white), (51, (-38, -20, 37, 2), pearl), (56, (-33, -14, 32, -2), pearl)))
    slate = g('5a5e62', '46545d'); out.append(raised('Woodside Central, west house', 4623448, (8, [(-76, 6), (-10, 38), (30, 10), (52, 36), (80, 10), (20, -36), (6, -26), (-54, -30)], base), (58, [(-76, 6), (-18, 32), (-8, 14), (-36, 2), (-52, -5), (-38, -26), (-54, -30)], [(48, slate), white]))); out.append(raised('Woodside Central, east house', 4623447, (51, [(50, 36), (80, 10), (20, -36), (6, -22), (47, 14), (38, 24)], [(41, slate), white])))
    brass = g('b5885f', '4f5f69'); out.append(raised('Flushing Commons', 4607310, (9, 'lot', base), (40, (-48, -20, 43, -13), brass), (52, (-48, -13.5, 43, 4), brass), (59, (14, -10, 43, 23), brass)))
    out.append(raised('Hearthstone', 4620991, (6, 'lot', white), (34, (-40, 10, 40, 30), white), (34, (-40, -30, 40, -11), white), (34, (35, -30, 44, 30), white), (43, [(-44, 22), (-22, 26), (-6, 8), (-20, -14)], glass)))
    out.append(raised('Roosevelt Parc', 4618758, (6, 'lot', base), (49, (-31, -9, 10, 13), tan), (30, (-56, -13, -30, 6), tan), (20, (10, -13, 62, 12), white)))
    out.append(raised('The Westin Flushing', 4618910, (8, 'lot', glass), (40, (-35, -8, 21, 10), red), (47, (-30, -8, 13, 8), glass)))
    wave = W('eceeed', '5f7888', bay=1.6, floor=3.3, x=(.04, .96), y=(.36, .96), kind='bands', deep=.6, gloss=.9); out.append(raised('HERO (24-16 Queens Plaza South)', 4005063, (20, 'lot', [(5, base), wave]), (88, [(-10.5, -10.6), (14.6, -10.6), (14.6, 9), (12.5, 11.4), (9, 12), (4, 10.5), (-3, 7.6), (-10, 8), (-12.6, 6.4), (-11.6, 2), (-10.3, -3)], wave)))
    out.append(raised('2222 Jackson Avenue', 4596261, (24, 'lot', g('b9babb', '4b5860')), (38, (-39, -2, 37, 15), g('b9babb', '4b5860'))))
    out.append(raised('Sola Woodside', 4620900, (12, 'lot', white), (37.5, [(-37, -18), (46, -18), (40, -4), (22, -3), (22, 18), (7, 23), (7, -3), (-6, -3), (-6, 42), (-24, 42), (-24, -8), (-40, -8)], white)))
    # GUESS from here on: plan from the photo or OSM, wall unknown
    out.append(raised('Hotel Indigo Flushing', 4541700, (12, 'lot', base), (57.6, (-18, -24, -1, 21), grey))); out.append(raised('42-20 27th Street', 4617821, (6, 'lot', base), (57.8, (-23, -24, -6, 36), grey), (44, (-6.5, -24, 35, -5), grey)))
    out.append(raised('New York Marriott JFK', 4607474, (5, 'lot', base), (41.6, (-25, -26, -4, 21), white), (41.6, (-4.5, 6, 26, 21), white))); out.append(raised('108-11 Queens Boulevard', 4594908, (12, 'lot', base), (58, [(-9, 5), (-1, 12), (23, 11), (26, -1), (5, -13), (-3, -11)], glass)))
    out.append(raised('148-18 Archer Avenue', 4619928, (51.8, 'lot', [(6, base), dun]))); out.append(raised('Beach 32nd Street house, Arverne', 4623356, (12, 'lot', base), (33, {5}, white), (42.6, {4}, white), (54.8, {2}, white)))
    out.append(raised('1701 Village Lane', 4620781, (44, (-32, -30, -9, 17), grey), (24, 'lot', grey))); out.append(raised('Hunters Landing', 4607276, (8, 'lot', base), (38, (-39, -8, 46, 8), coal))); out.append(raised('97-29 64th Road', 4622920, (8, 'lot', base), (53, (-17, -8, 14, 7), dun)))
    out.append(raised('Epic Tower', 4618566, (12, 'lot', base), (30, (-14, -16, -4, 16), glass), (44, (-4.5, -16, 13, 16), glass))); out.append(raised('Garden City (70-26 Queens Boulevard)', 4541428, (44, 'lot', [(6, base), dun]))); out.append(raised('Prince Plaza', 4618203, (12, 'lot', base), (58, (-15, -10, 14, 11), glass)))
    out.append(raised('141-26 Northern Boulevard', 4113393, (6, 'lot', base), (49, (-9.5, -15, 6.5, 16), dun))); out.append(raised('Macedonia Plaza', 4595429, (5, 'lot', base), (46, (-24, -10, 17, 10), tan), (40, (1, -23, 18, -9.5), tan))); return out


def latest():
    """The youngest of Queens, and two with a wrong height: the map had taken 79 feet for metres in Astoria, and pulled up a row house in Rockaway to 88 m. Lots are the city's, the towers on them read off its photo of 2024. All walls here are GUESS, but for the tower on Queens Boulevard and Sky View Parc."""
    base = grid('b9b4aa', '46525a', floor=4.2, bay=4.2, x=(.12, .88), y=(.12, .84), deep=.4); steel = panes('9aa3a7', '55707e', floor=3.05, bay=1.7, y=(.14, .95)); pale = grid('c6c4bd', '48555c', floor=3.05, bay=3.2, x=(.12, .88), y=(.16, .9), deep=.4); grey = grid('83868a', '47545c', floor=3.05, bay=3., x=(.12, .88), y=(.16, .9), deep=.4)
    buff = grid('b3a28c', '48535a', floor=3.05, bay=3.2, x=(.18, .82), y=(.18, .86), deep=.35); red = brick('9c5b46', '3a4246', floor=3., bay=3., x=(.22, .78), y=(.26, .82)); shed = bare('97999a')
    round_ = [(-29.5, -5), (-24, -11), (24, -11), (29.5, -5), (29.5, 5), (24, 11), (-24, 11), (-29.5, 5)]
    out = [raised('44-41 Purves Street', '44-41 Purves Street', (85, round_, [(6, base), steel]), (88.4, (-14, -5, 10, 6), shed)), raised('153-19 Jamaica Avenue', '153-19 Jamaica Avenue', (72.5, 'lot', [(7, base), pale]), (76.2, (-9, -7, 8, 5), shed)),
           raised('Parkhill City', 'Parkhill City', (65, 'lot', [(5, base), pale]), (68.5, (-8, 2, 6, 10), shed)), raised('25-34 Jackson Avenue', '25-34 Jackson Avenue', (72, 'lot', [(7, base), grey]), (75.6, (-7, -6, 6, 5), shed)),
           raised('25-17 Queens Plaza North', '25-17 Queens Plaza North', (14, 'lot', base), (91, [(-23.8, -3.2), (-21.9, -19), (26.4, -13.8), (25.5, 1.4)], [(14, base), steel]), (94.5, (-8, -14, 10, -5), shed)), raised('45-19 Davis Street', '45-19 Davis Street', (56.5, 'lot', [(5, base), grey]), (60, (-8, -6, 6, 5), shed)),
           raised('43-12 Hunter Street', '43-12 Hunter Street', (11, 'lot', base), (28, [(9, -2.6), (20.5, -1.9), (20.5, -12.9), (7.5, -12)], pale), (62, [(-15.5, 1.3), (-11.5, 5.7), (1.4, 14.4), (4.8, 7.9), (7.7, -2.6), (5.2, -7.1), (-8.2, -6.1)], [(11, base), pale]), (65.2, (-7, -3, 2, 6), shed)),
           raised('24-01 Queens Plaza North', '24-01 Queens Plaza North', (15, 'lot', base), (65.5, (-22.5, -10.5, 27.3, 6.5), [(15, base), buff]), (69, (-12, -5, 6, 3), shed)),
           raised('3-24 27th Avenue', '3-24 27th Avenue', (5, 'lot', base), (24, (-19.5, -16.5, 19.5, 0), pale), (24, (-19.5, 0, -3, 16.5), pale), (27, (-6, -11, 10, -4), shed)), raised('Row house on Beach Channel Drive', 'Row house on Beach Channel Drive', (9.5, 'lot', red))]
    # still being built in December 2026, drawn as it will be: glass with upright copper strips, after the pictures of its design; how wide the lower half is, is a guess
    copper = W('a07a66', '56748c', '93a3ae', bay=3.6, floor=3.4, x=(.12, .98), y=(.07, .98), gloss=.95, shine=.35, vary=.3); wing = grid('93a2ac', '56748c', floor=3.4, bay=3.6, x=(.04, .9), y=(.1, .96), gloss=.95)
    out.append(raised('30-25 Queens Boulevard', '30-25 Queens Boulevard', (156, [(-29.5, -22.5), (12, -22.5), (12, 26.5), (-22, 19)], copper), (78, [(12, -22.5), (25, -22.5), (23, 28.5), (12, 26)], wing), (160, (-16, -14, 4, 8), shed)))
    # Flushing: a mall with gardens and lawns on its roof and five slabs on top of it. The plans are from the city's photo of 2024; the height of the mall is a guess (from OpenStreetMap for its north side), that of the three glass slabs too
    mall = W('b9aa9a', '56666e', 'a08d7d', bay=8.4, floor=5.8, x=(.24, .76), y=(.12, .7), deep=.3); drum = panes('b4c0c0', '5d8a8c', floor=4.6, bay=1.8, y=(.08, .97)); beige = W('cfc9bb', '4e5b64', 'aea392', bay=3.5, floor=3.05, x=(.18, .8), y=(.2, .84), deep=.25); shade = W('a3988a', '46525b', '8d8376', bay=3.5, floor=3.05, x=(.12, .88), y=(.16, .88), deep=.3)
    slab = lambda g, h: (h, g, beige)
    out.append(raised('Sky View Parc', 'Sky View Parc', (18, 'lot', mall), (18.6, (56, -27, 80, 4), drum), slab((-70.7, 5.4, -48, 25.6), 54), slab((-48, 6.6, -44, 24.4), 56.6), slab((-44, 5, -3, 26), 56.6), (56.6, (-3, 6.6, 1, 24.4), shade), slab((1, 5, 40, 26), 56.6), (53.6, (40, 6.6, 44, 24.4), shade), slab((44, 5, 60, 26), 53.6), (41.5, (60, 5, 69.3, 26), shade), (60, (-4, 9, 30, 20), shed),
                      (61.7, [(2.1, -63), (10.5, -80.8), (75, -50.2), (66, -32.2)], beige), (47, [(-5.6, -66.7), (2.9, -84.5), (10.5, -80.8), (2.1, -63)], shade), (64.7, [(22, -59), (25, -66), (55, -51.7), (52, -44.7)], shed)))
    ends = panes('7f98ab', '4a6f90', floor=3.05, bay=1.5, y=(.1, .97)); rails = W('d5d9da', '3f4d57', 'b9bfc1', bay=3.6, floor=3.05, x=(.05, .95), y=(.3, .97), deep=1.1, gloss=.7); truss = grid('868d91', '2f373c', floor=5, bay=5, x=(.12, .88), y=(.08, .92), deep=.6)
    grand = [w for l, r in ((-70, -49.4), (-21, -.6), (24.2, 45)) for w in ((60, (l, -79.6, l + 8.4, -73), [(22, truss), ends]), (59.4, (l + 8.4, -78.4, r - 8.4, -73), [(22, truss), ends]), (60, (r - 8.4, -79.6, r, -73), [(22, truss), ends]), (60, (l, -73, r, -4.6), [(22, truss), rails]), (60, (l, -4.6, l + 8.4, 2.4), [(22, truss), ends]), (59.4, (l + 8.4, -4.6, r - 8.4, 1.2), [(22, truss), ends]), (60, (r - 8.4, -4.6, r, 2.4), [(22, truss), ends]), (63, (l + 5, -48, r - 5, -26), shed))]
    out.append(raised('The Grand at Sky View Parc', 'The Grand at Sky View Parc', (17, 'lot', mall), (20.5, (-41, 16.5, 73, 71.4), mall), *grand)); lawn = bare('5f6b45')
    out[-1].faces = [(NAMES[lawn] if not s and abs(p[:, 2] - 20.5).max() < .01 else s, p) for s, p in out[-1].faces]   # grass on the roof of the mall
    for b in out: b.thrifty = True
    return out


def buildings(): return brooklyn() + queens() + middle() + latest()
