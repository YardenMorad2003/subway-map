"""The great bridges: where each one lies and how it is built.

Places and heights were read by hand from side views of the city's laser scan (scan.py), lengths and widths from published figures; colours are by eye.
Every bridge has a middle (x, y), a direction, and the stretch from s0 to s1 along it that site/js/bridge-shapes.js draws; the decks beyond it come from the city's outlines (decks.py).
towers: places of the towers along the bridge and their height; hang: how low the main cable hangs at mid-span; ends: where the cables come down.
decks: from, to (metres across), 0 road, 1 tracks, 2 walkway, how far above the measured deck, lanes, direction of travel (0 both).
out: at which end the road comes down to the ground on its own, and over how many metres; made up, for ends outside the city's maps.
"""
import numpy as np

GREAT = [
    dict(name='Brooklyn', kind='hung', at=(-3914.7, -2700.2), way=(.6907, -.7231), s=(-525, 525), half=13, towers=[(-243.5, 84), (243.5, 84)], cables=[-12.6, -3.6, 3.6, 12.6], thick=.40, hang=47.5, ends=[-400, 400], every=2.3, stays=1, tower='stone', truss=5.2,
         decks=[(-12, -3.9, 0, 0, 3, 1), (3.9, 12, 0, 0, 3, -1), (-2.6, 2.6, 2, 4.2, 0, 0)], paint='#9a8b7c'),
    dict(name='Manhattan', kind='hung', at=(-3418.4, -2558.), way=(.3893, -.9211), s=(-445, 445), half=18.3, towers=[(-223.5, 102), (223.5, 102)], cables=[-14.6, -6.1, 6.1, 14.6], thick=.54, hang=56, ends=[-445, 445], every=5.6, tower='steel', truss=7.3,
         decks=[(-4.3, 4.3, 0, 0, 3, 1), (-18, -14.9, 2, 0, 0, 0), (14.9, 18, 2, 0, 0, 0), (-14.6, -6.1, 0, 6.3, 2, 1), (6.1, 14.6, 0, 6.3, 2, -1)], paint='#59656f', level=(-5, 5)),
    dict(name='Williamsburg', kind='hung', at=(-1870.4, -1824.), way=(.9285, -.3712), s=(-423, 423), half=18.6, towers=[(-243.8, 102), (243.8, 102)], cables=[-10.4, -8.8, 8.8, 10.4], thick=.47, hang=56, ends=[-423, 423], every=6.1, straight=1, tower='lattice', truss=12.2, trussup=.75, piers=[-365, -335, -305, 305, 335, 365],
         decks=[(-18.4, -9.4, 0, 0, 2, 1), (9.4, 18.4, 0, 0, 2, -1), (-8.2, -4.6, 2, 5.5, 0, 0), (4.6, 8.2, 2, 5.5, 0, 0)], paint='#7f888e', level=(-17, -8)),
    dict(name='George Washington', out=(-1, 1100), kind='hung', at=(-218., 13509.8), way=(.9684, -.2496), s=(-725, 727), half=18, towers=[(-539, 184), (528, 184)], cables=[-16.7, -14.5, 14.5, 16.7], thick=.91, hang=84, ends=[-725, 727], every=18.3, tower='gwb', truss=9, mirror=-5.5,
         decks=[(-13.8, -.4, 0, 0, 4, 1), (.4, 13.8, 0, 0, 4, -1), (-18, -14, 2, 0, 0, 0), (14, 18, 2, 0, 0, 0), (-13.8, 13.8, 0, -8.6, 6, 0)], paint='#969da0'),
    dict(name='Verrazzano', kind='hung', at=(-8063., -13732.9), way=(.9203, .3912), s=(-1017, 1017), half=16.5, towers=[(-649, 211), (649, 211)], cables=[-16.2, -14.4, 14.4, 16.2], thick=.91, hang=88, ends=[-1017, 1017], every=15.1, tower='steel2', truss=7.3,
         decks=[(-13.6, -.5, 0, 0, 3, 1), (.5, 13.6, 0, 0, 3, -1), (-13.6, 13.6, 0, -6.6, 6, 0)], paint='#8d989e'),
    dict(name='Robert F. Kennedy', kind='hung', at=(1968.8, 5515.8), way=(.5031, -.8642), s=(-420, 420), half=15.5, towers=[(-210.3, 98), (210.3, 98)], cables=[-14.9, 14.9], thick=.53, hang=55, ends=[-425, 425], every=8.5, tower='triborough', truss=6,
         decks=[(-13.6, -.4, 0, 0, 4, 1), (.4, 13.6, 0, 0, 4, -1)], paint='#868f93'),
    dict(name='Whitestone', kind='hung', at=(10158.5, 8001.1), way=(.4382, -.8989), s=(-577, 577), half=12.4, towers=[(-350.5, 115), (350.5, 115)], cables=[-11.3, 11.3], thick=.56, hang=52, ends=[-575, 575], every=11.6, tower='smooth', truss=0, girder=3.4, slant=1,
         decks=[(-10.4, -.3, 0, 0, 3, 1), (.3, 10.4, 0, 0, 3, -1)], paint='#9aa7a8'),
    dict(name='Throgs Neck', kind='hung', at=(13210.2, 7804.5), way=(-.0078, 1.), s=(-440, 440), half=14.5, towers=[(-274.3, 110), (274.3, 110)], cables=[-13.7, 13.7], thick=.58, hang=56, ends=[-440, 440], every=12.2, tower='smooth', truss=8.5,
         decks=[(-12.6, -.4, 0, 0, 3, 1), (.4, 12.6, 0, 0, 3, -1)], paint='#98a6ab'),
    dict(name='Queensboro', kind='lever', at=(-402.2, 2996.3), way=(.8684, -.4959), s=(-565, 565), half=14.5, towers=[(-424, 107), (-64, 107), (128, 107), (428, 107)], panels=[-9.1, 9.1], step=12,
         top=[(-565, 47), (-545, 48), (-500, 55), (-460, 67), (-424, 95), (-395, 77), (-350, 68), (-300, 62), (-244, 57), (-180, 64), (-125, 71), (-90, 83), (-64, 100), (-36, 83), (-15, 79), (80, 79), (100, 83), (128, 100), (156, 83), (200, 69), (250, 60), (279, 57), (320, 60), (370, 68), (400, 77), (428, 95), (460, 74), (500, 61), (545, 50), (565, 48)],
         decks=[(-8.4, -.3, 0, 6.6, 2, 1), (.3, 8.4, 0, 6.6, 2, -1), (-8.3, 8.3, 0, 0, 5, 0), (-13.8, -10, 0, 0, 1, 1), (10, 13.8, 2, 0, 0, 0)], paint='#6d675d', level=(-13.8, -10.5)),
    dict(name='Hell Gate', kind='arch', at=(2365.4, 5835.6), way=(.7129, -.7012), s=(-180, 180), half=15, feet=(-152, 150), low=9, crown=80, top=[(-152, 55), (-130, 60), (-100, 72), (-60, 86), (0, 93), (60, 86), (100, 72), (130, 60), (150, 55)], panels=[-14.2, 14.2], step=13, tower='hell',
         decks=[(-13.5, 13.5, 1, 0, 0, 0)], paint='#8f4c42', truss=0, level=(-8, 8)),
    dict(name='Bayonne', out=(1, 1000), kind='arch', at=(-16235., -9790.), way=(.2772, .9608), s=(-262, 254), half=14, feet=(-258, 250), low=6, crown=86, top=[(-258, 42), (-215, 50), (-176, 68), (-120, 84), (-60, 95), (-4, 99), (52, 95), (112, 84), (168, 68), (207, 50), (250, 42)], panels=[-12.8, 12.8], step=12.5, tower='',
         decks=[(-11.8, -.4, 0, 0, 2, 1), (.4, 11.8, 0, 0, 2, -1)], paint='#a9b1b5', mirror=-4),
    dict(name='Henry Hudson', kind='under', at=(2305., 16372.), way=(.7528, .6582), s=(-195, 215), half=9.5, feet=(-37, 207), low=11, crown=43, ribs=[-7, 7], step=12, posts=[-160, -125, -90, -60, -50], deep=3.6,
         decks=[(-9, 9, 0, 0, 3, 1), (-9, 9, 0, -7, 3, -1)], paint='#7f95a4'),
    dict(name='Outerbridge', out=(-1, 700), kind='lever', at=(-25145., -22792.), way=(.9974, .0727), s=(-405, 288), half=10, towers=[(-229, 82), (74, 82)], panels=[-9.4, 9.4], step=14, plain=1,
         top=[(-405, 57), (-300, 62), (-265, 66), (-229, 79), (-190, 68), (-150, 63), (-77, 62), (-5, 63), (35, 68), (74, 79), (110, 66), (150, 62), (190, 60), (288, 55)],
         decks=[(-8.6, 8.6, 0, 0, 4, 0)], paint='#8c979c', mirror=-77.5, sea=1),
    dict(name='High Bridge', kind='stone', at=(1742., 12464.), way=(.9931, -.1173), s=(-200, 190), half=3.6, feet=(-172, -28), low=11, crown=31, piers=[-22, 7, 37, 65, 82, 100, 119, 137, 155, 172], decks=[(-3, 3, 2, 0, 0, 0)], paint='#75808a'),
    dict(name='Washington', kind='under', at=(1990., 12894.), way=(.8405, -.5419), s=(-235, 120), half=12, feet=(-215, -65, 85), low=8, crown=42, ribs=[-9, -3, 3, 9], step=10, posts=[], deep=4, pier='#a69f91', skew=.115,
         decks=[(-11.5, 11.5, 0, 0, 6, 0)], paint='#7d8b86'),
    dict(name='Alexander Hamilton', kind='under', at=(1787.6, 12835.8), way=(.9532, -.3024), s=(-90, 84), half=21, feet=(-78, 72), low=8, crown=31, ribs=[-15, -5, 5, 15], step=11, posts=[], deep=2.6, pier='#a7a29a', decks=[(-20, -.5, 0, 0, 5, 1), (.5, 20, 0, 0, 5, -1)], paint='#7f8d95'),
    dict(name='Kosciuszko', kind='stayed', at=(1890., -150.), way=(.6644, .7473), s=(-290, -30), half=14.8, towers=[(-205, 87)], fan=(-285, -40), side=-3.8, legs='h', decks=[(-14, 14, 0, 0, 5, 1)], paint='#c9ced0'),
    dict(name='Kosciuszko', kind='stayed', at=(1890., -150.), way=(.6644, .7473), s=(-290, -30), half=14.4, towers=[(-205, 87)], fan=(-285, -40), side=30.6, legs='h', decks=[(-13.6, 7.6, 0, 0, 4, -1), (8.4, 13.4, 2, 0, 0, 0)], paint='#c9ced0'),
    dict(name='Goethals', out=(-1, 800), kind='stayed', at=(-21159., -10290.), way=(.821, -.571), s=(-250, 250), half=9.7, towers=[(-137, 83), (137, 83)], fan=(-250, 250), side=-37.1, legs='v', decks=[(-9, 9, 0, 0, 3, 1)], paint='#d3d3cf'),
    dict(name='Goethals', out=(-1, 800), kind='stayed', at=(-21159., -10290.), way=(.821, -.571), s=(-250, 250), half=11.6, towers=[(-137, 83), (137, 83)], fan=(-250, 250), side=-1.6, legs='v', decks=[(-10.8, 6.6, 0, 0, 3, -1), (7.4, 11, 2, 0, 0, 0)], paint='#d3d3cf'),
]


def frame(b):
    u = np.array(b['way'], float); u /= np.hypot(*u); return np.array(b['at'], float), u, np.array([-u[1], u[0]])
