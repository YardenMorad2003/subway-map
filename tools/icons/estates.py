"""Housing estates, hospitals, courthouses and concrete lofts of Brooklyn and Queens: the large plain buildings that make up most of what one sees of the two from the air.

Shapes are the city's (tall-models.pkl, see parts.py). An estate was built from one drawing, so its towers share one wall. Colours follow photographs and descriptions, where none was found the hint that the aerial photos
give (tools/walls/colours.py); the size of windows and the width of bays are guesses throughout. What nobody could be sure of was left as it is.
"""
import kit
from boroughs import W, bands, bare, brick, city, grid, panes, piers, tiered


def spans(*runs):
    """(3340238, 3340244) stands for all numbers from the first to the last."""
    return [n for r in runs for n in (range(r[0], r[1] + 1) if isinstance(r, tuple) else (r,))]


def estate(name, look, *runs, **k): return [city(f'{name} ({i})', n, *(look if isinstance(look, tuple) else (look,)), least=k.get('least', 1.2), **{q: v for q, v in k.items() if q != 'least'}) for i, n in enumerate(spans(*runs), 1)]


def nycha(colour, **k): return brick(colour, '3a4046', floor=2.7, bay=3.1, x=(.24, .72), y=(.3, .8), **k)   # the city's own houses of the forties and fifties: one brick from bottom to top, steel windows


def brooklyn():
    tan = grid('b0895f', '3f464c', floor=2.75, bay=3.5, x=(.2, .72), y=(.28, .84), deep=.18); out = estate('Spring Creek Towers', tan, (3340238, 3340244), (3342901, 3342908), (3343583, 3343590), (3343595, 3343607), (3391208, 3391210), 3397019, 3397020, (3336173, 3336177))   # Starrett City, 1974
    out += estate('Trump Village', grid('bd9f7c', '434b51', floor=2.7, bay=3.3, x=(.18, .8), y=(.3, .84), deep=.25), 3196576, 3196577, (3196580, 3196582), 3196585, 3196586)
    red, grey = grid('9a5b47', '3b4248', floor=2.7, bay=3.2, x=(.2, .74), y=(.3, .82), deep=.25), grid('b3ada2', '434b51', floor=2.7, bay=3.2, x=(.1, .9), y=(.34, .86), deep=.4)
    out += estate('Warbasse Houses', red, 3257103, 3257105, (3320734, 3320736), side=lambda d, z, c: grey if abs(c[0]) + abs(c[1]) < 13 else None)   # paler brick near the middle, where the wings meet
    out += estate('Luna Park Houses', grid('a5604a', '4a5055', floor=2.7, bay=3.1, x=(.22, .76), y=(.3, .8), deep=.2), (3320749, 3320753), side=lambda d, z, c, w=bands('c9bfa9', '6a6d6c', floor=2.7, y=(.6, .8)): w if abs(c[0]) + abs(c[1]) < 9 else None)
    out += estate('Farragut Houses', nycha('a3604a'), (3325904, 3325910), (3325918, 3325920)) + estate('Bushwick Houses', nycha('a0604b'), (3338432, 3338439)) + estate('Tompkins Houses', nycha('9a5c49'), 3324250, 3324252, 3324253, 3324255)
    out += estate('Lafayette Gardens', nycha('a3654f'), 3321865, 3321866, 3321868, 3321869, 3321871, 3339158, 3346319) + estate('Whitman Houses', nycha('93503f'), 3335249, 3335257, 3335261, 3335262) + estate('Albany Houses', nycha('a87460'), (3324609, 3324617))
    out += estate('Gowanus Houses', nycha('9c5d49'), 3323297, 3323299, 3323302) + estate('Wyckoff Gardens', nycha('a5684f'), (3336054, 3336056)) + estate('Tilden Houses', nycha('9d5e4a'), (3326542, 3326549))
    out += estate('Van Dyke Houses', nycha('98604e'), (3328129, 3328132), 3328126, 3328040, 3328042, 3328045, 3328046, 3328025, 3328026, 3328028, 3328030, 3328032)
    out += estate('Lindsay Park', grid('b07355', '40474d', floor=2.75, bay=3.6, x=(.16, .78), y=(.26, .84), deep=.5), 3327971, 3327972, 3338413, 3338415, 3338422, 3338423, 3071200) + estate('Concord Village', nycha('c4ad8d'), (3325911, 3325917))
    return out


def queens():
    out = estate('Rochdale Village', grid('9c6650', '40474d', floor=2.75, bay=3.4, x=(.18, .76), y=(.28, .84), deep=.3), (4436332, 4436346), (4436350, 4436353), 4436357)
    out += estate('LeFrak City', grid('8f5744', '41494f', floor=2.75, bay=3.3, x=(.16, .8), y=(.26, .84), deep=.35), (4047313, 4047324), 4047328, (4047330, 4047335), 4464076) + [city('1 LeFrak City Plaza', 4047310, bands('5d6468', '4a5c68', floor=3.6, y=(.3, .98)))]
    dark = piers('8a7a68', '33383c', '4a3d35', floor=2.75, bay=4.2, x=(.18, .9), y=(.3, .92), deep=.4); out += estate('North Shore Towers', dark, 4453535, 4456885, 4456886, least=3) + estate('Ravenswood Houses', nycha('a3654f'), 4430794, 4430810, 4430818, (4430861, 4430871))
    return out


def halls():
    """One by one: courts, offices, hospitals."""
    lime = 'd2cabb'; court = piers(lime, '3f474c', 'a9a69c', floor=4.2, bay=3.4, x=(.3, .72), y=(.1, .86), deep=.4)
    return [city('Brooklyn Municipal Building', 3002558, (11, piers(lime, '30373b', floor=11, bay=5.2, x=(.24, .8), y=(.05, .8), deep=.8)), grid(lime, '363e43', floor=3.9, bay=2.9, x=(.3, .7), y=(.22, .8), deep=.35), slope=bare('8b5a48')),
            city('Kings County Supreme Court', 3000257, court), city('Theodore Roosevelt Federal Courthouse', 3335883, grid('d8cbb4', '4b5a63', floor=4.6, bay=3.2, x=(.18, .82), y=(.16, .84), deep=.5), least=14), city('370 Jay Street', 3000262, grid('cbc8be', '4b5b61', floor=3.8, bay=2.6, x=(.14, .86), y=(.22, .82), deep=.15)),
            city('Conrad B. Duberstein Courthouse and Post Office', 3000242, brick('b09c87', '353c40', floor=5.2, bay=4.2, x=(.28, .72), y=(.18, .82), deep=.5), slope=bare('4c5156')), city('110 Livingston Street', 3002642, (9, piers('e0dace', '3a4146', floor=9, bay=5, x=(.2, .8), y=(.08, .8), deep=.6)), (45, grid('e0dace', '3a4146', floor=4.1, bay=3, x=(.28, .72), y=(.2, .78), deep=.3)), panes('9fb0ba', '5d727f')),
            city('Marriott at the Brooklyn Bridge, south tower', 3391417, grid('c9ab86', '46525a', floor=2.9, bay=3.8, x=(.24, .76), y=(.26, .8))), city('The Wheeler', 3335899, (27, grid('dcd8cc', '3d454a', floor=4.6, bay=4.4, x=(.16, .84), y=(.18, .8), deep=.4)), panes('8d9ba2', '5b7384', floor=4.2, bay=1.6)),
            city('Atlantic Terminal', 3348849, (24, grid('ad7258', '46525a', floor=6, bay=6, x=(.14, .86), y=(.2, .8))), grid('c2a98a', '4a5a64', floor=4, bay=3, x=(.12, .88), y=(.26, .88))), city('Newswalk (535 Dean Street)', 3027610, grid('d8ccb4', '46525a', floor=4.1, bay=5.6, x=(.08, .92), y=(.24, .9), deep=.35)),
            city('The Brooklyner', 3397012, panes('9aa3a8', '526878', '6d7a82', floor=3, bay=1.7, y=(.24, .97))), city('141 Willoughby Street', 3058246, piers('c9c6bd', '4d5f6b', '6d7a80', floor=4, bay=1.8, x=(.26, .94), y=(.1, .94))),
            city('30 Columbia Heights', 3335922, grid('d9cfb8', '46525a', floor=3.9, bay=5.4, x=(.1, .9), y=(.24, .88), deep=.3), least=4), city('One Brooklyn Bridge Park', 3393008, grid('d8cfba', '4a565e', floor=3.9, bay=5.6, x=(.1, .9), y=(.24, .9), deep=.35), least=4), city('J Condominium', 3391186, bands('dbe0e2', '56758a', floor=3.1, y=(.26, .98)), least=2),
            city('90 Sands Street', 3000179, grid('c2a27e', '3f484e', floor=2.9, bay=3, x=(.24, .76), y=(.28, .82))), *estate('Gair Building', grid('cdc3ae', '414b51', floor=4, bay=5, x=(.1, .9), y=(.24, .88), deep=.35), (3329423, 3329425), 3335867), city('Brooklyn Hospital Center', 3058410, brick('9d5c48'), least=6),
            city('420 Kent Avenue', 3425676, panes('b3bfc5', '587183', floor=3.1, bay=1.7, y=(.12, .97))), *estate('Schaefer Landing', grid('ccb48b', '55697a', floor=3, bay=3.4, x=(.14, .86), y=(.2, .88)), 3387990, 3387991, 3387992),
            city('NewYork-Presbyterian Brooklyn Methodist Hospital', 3337808, brick('a8694f'), least=6), city('On Prospect Park', 3395389, panes('eceeee', '8aa3b3', floor=3.3, bay=3.2, x=(.03, .97), y=(.12, .98)), least=4), city('Turner Towers', 3029628, brick('cbb48e', floor=3.1), least=2), city('35 Prospect Park West', 3025018, brick('d0bf9f', floor=3.2), least=1.5),
            *estate('Kings County Hospital', brick('99503c', '343b40', floor=3.9, bay=3.2, x=(.28, .7), y=(.24, .8), deep=.3), 3327711, 3327714, 3327725, least=8, slope=bare('8f4632')), city('SUNY Downstate Medical Center', 3336186, grid('c9c0ae', '434c52', floor=3.7, bay=3.2, x=(.12, .88), y=(.36, .82)), least=9),
            city('VA Brooklyn hospital', 3345707, brick('c4a682', '3d454a', floor=3.6, bay=3.2, x=(.22, .76), y=(.28, .8)), least=5), city('Ruth Bader Ginsburg Hospital', 3425771, panes('d9dcdc', '56758a', 'c3c9cc', floor=4.6, bay=3, y=(.3, .96))), city('Brooklyn College library', 3327319, brick('a35f4a', floor=4.4), least=4), city('Woodhull Hospital', 3048341, bands('3a302b', '39444b', floor=5.2, y=(.34, .9), deep=.6), least=12),
            city('Hotel St. George tower', 3335928, brick('c2a07b', floor=3), least=2), city('Creedmoor Building 40', 4438348, brick('c8a878', '3d454a', floor=3.6, bay=3, x=(.3, .7), y=(.28, .78)), least=9), city('Queens Criminal Courts', 4206522, court, least=4), city('Queens Supreme Court', 4207071, court, least=2)]


def lofts():
    """Storehouses and factories of poured concrete, 1905 to 1930: posts and beams on the outside, glass between them."""
    old = grid('c9bfa8', '3f484c', floor=4.2, bay=6.2, x=(.08, .92), y=(.26, .86), deep=.4); army = piers('d6c49c', '3d4549', 'b9aa88', floor=4.3, bay=6.4, x=(.3, .78), y=(.14, .86), deep=.6)
    return [*estate('Brooklyn Army Terminal', army, 3413923, 3347532, least=10), *estate('Industry City', old, 3010557, 3332011, 3336893, least=2), city('14 53rd Street', 3013802, old, least=2), city('The Factory (30-30 47th Avenue)', 4003540, grid('d3c6aa', '434c50', floor=4.4, bay=6.2, x=(.08, .92), y=(.28, .86), deep=.4), least=2),
            city('30-30 Thomson Avenue', 4003533, grid('d6cfbd', '434c50', floor=4.6, bay=6.2, x=(.08, .92), y=(.26, .86), deep=.4), least=2), city('29-10 Thomson Avenue', 4003516, grid('cdbfa3', '434c50', floor=4.6, bay=6, x=(.1, .9), y=(.26, .86), deep=.4), least=2), city('Arris Lofts (27-28 Thomson Avenue)', 4000697, grid('d0c3a8', '434c50', floor=4.4, bay=5.8, x=(.1, .9), y=(.26, .86), deep=.4), least=4),
            *estate('Brooklyn Navy Yard storehouse', grid('b9b2a2', '41494d', floor=4.4, bay=6.2, x=(.08, .92), y=(.3, .86), deep=.4), 3335150, 3335129, 3335168, 3335140)]


def buildings(): return [b for b in (*brooklyn(), *queens(), *halls(), *lofts()) if b]
