"""The tops of the drawn buildings: machine floors that the drawn shape lacks (rims.py makes the low walls around the roofs). In New Jersey, where tools/shapes/on_roofs.py has no scan, also stair houses, cooling towers and water tanks.

Places and sizes are measured (tops.json, from the laser scans of 2014 and 2017, see scan_tops.py). What they are made of is chosen here: the largest take the colour of the walls below (more than three floors high, their windows too), small ones are of grey metal,
round and tall ones are taken for wooden water tanks. Buildings that are younger than the scans have nothing in tops.json and stay as they were drawn.
"""
import json
import os

import numpy as np

import kit
from kit import NAMES, STYLES, circle, rect

HERE = os.path.dirname(os.path.abspath(__file__)); OWN = {}
BY_HAND = ('New York Public Library', '500 Fifth Avenue', '10 East 40th Street', '455 Fifth Avenue (Library branch)', '8 West 40th Street', 'Times Square Tower (7 Times Square)', '4 Times Square', 'Bank of America Tower')   # an open crown of trusses and a steel cage are drawn there, which the scan takes for boxes; tools/shapes/on_roofs.py leaves them out too
ROUND = {'Madison Square Garden'}   # a round roof: the box around it stuck out at four corners


def plain(colour):
    """A style without windows; colours that look alike share one. `colour`: how much light it gives back, red, green and blue."""
    c = tuple(kit.shared(np.clip(colour, .01, .8), 24))
    if c not in OWN: OWN[c] = f'top {len(OWN)}'; kit.style(OWN[c], '808080', kind='solid'); STYLES[-1][8:11] = STYLES[-1][12:15] = list(c)
    near = OWN[c]
    return near


def walls(b):
    """The colour of the walls of a building, and the name of that wall if it has windows: of the largest area of wall in one style, in the upper half of its height."""
    top = max(p[:, 2].max() for _, p in b.faces); area = {}
    for s, p in b.faces:
        if s and STYLES[s][2] != 3 and p[:, 2].max() > .5 * top and np.ptp(p[:, 2]) > 2: area[s] = area.get(s, 0) + np.ptp(p[:, 2]) * np.hypot(*np.ptp(p[:, :2], axis=0))
    if not area: return np.array((.25, .24, .22)), None
    k = max(area, key=area.get); s = STYLES[k]; return np.array(s[8:11]) if s[11] < .3 and max(s[8:11]) > .05 else np.array((.17, .17, .17)), NAMES.setdefault(f'wall {k}', k) and f'wall {k}'


def dress(all_):
    """Puts the tops on; build.py calls it for all drawn buildings together."""
    f = HERE + '/tops.json'; g = HERE + '/machines-lower.json'; j = HERE + '/machines-jersey.json'; h = HERE + '/machines-uptown.json'; held = {k: v for q in (f, g, j, h) if os.path.exists(q) and os.environ.get('TOPS') != '0' for k, v in json.load(open(q)).items()}; boxes = 0   # the others from heights.py, jersey_scan.py and uptown_tops.py
    for b in all_:
        t = held.get(b.name)
        if not t or b.name in BY_HAND or np.hypot(b.x - t['at'][0], b.y - t['at'][1]) > 1: continue
        colour, wall = walls(b); a = t['turn'] - np.degrees(np.arctan2(b.R[0, 1], b.R[0, 0])); jersey = b.x < -6350 and b.y < 4200
        for k, (x, y, w, d, low, high, tank) in enumerate(t['boxes']):
            large = w * d > 60 or high - low > 6.5 and w * d > 25
            if high - low > 16 and min(w, d) < 8 and not tank: continue   # a strip of a taller wall that stands a little beside the drawn one, not something on the roof
            if not (large or jersey and min(w, d) > 1.8): continue   # tools/shapes/on_roofs.py puts the small things on roofs in the city
            if high - low > 11 and min(w, d) < 5.6 and not tank or b.name in ROUND and w * d > 5000: continue   # a thin and tall one is only the edge of a wall that is drawn a little beside its place in the scan
            x, y = b.R @ (x, y); boxes += 1
            if tank and not large: r = (w + d) / 4; wood = plain((.16, .11, .07)); ring = circle(x, y, r * .95, 8, a); b.prism(ring, low + 2, high - 1, wood, False); b.loft([(high - 1, ring), (high, circle(x, y, .1, 8, a))], plain((.12, .11, .10))); b.prism(rect(x, y, r, r, a), low, low + 2, plain((.05, .05, .05)), False); continue
            b.prism(rect(x, y, w, d, a), low - .3, high, (wall if high - low > 14 and wall else plain(colour * .9)) if large else plain([(.30, .30, .29), (.19, .19, .19), (.38, .38, .37), (.13, .13, .14)][(k * 7 + len(b.name)) % 4]))
    print(boxes, 'machine floors and other large boxes on the roofs')
