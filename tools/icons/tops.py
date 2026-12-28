"""The tops of the drawn buildings: machine floors that the drawn shape lacks (rims.py makes the low walls around the roofs). In New Jersey, where tools/shapes/on_roofs.py has no scan, also stair houses, cooling towers and water tanks.

Places and sizes are measured (tops.json, from the laser scans of 2014 and 2017, see scan_tops.py). What they are made of is chosen here: the largest take the colour of the walls below, small ones are of grey metal,
round and tall ones are taken for wooden water tanks. Buildings that are younger than the scans have nothing in tops.json and stay as they were drawn.
"""
import json
import os

import numpy as np

import kit
from kit import STYLES, circle, rect

HERE = os.path.dirname(os.path.abspath(__file__)); OWN = {}


def plain(colour):
    """A style without windows; colours that look alike share one. `colour`: how much light it gives back, red, green and blue."""
    c = np.clip(colour, .01, .8) ** .45; near = min(OWN, key=lambda n: np.abs(OWN[n] - c).max(), default=None)
    if near is None or np.abs(OWN[near] - c).max() > .045: near = f'top {len(OWN)}'; kit.style(near, '808080', kind='solid'); STYLES[-1][8:11] = STYLES[-1][12:15] = [round(float(v), 3) for v in c ** (1 / .45)]; OWN[near] = c
    return near


def walls(b):
    """The colour of the walls of a building: of the largest area of wall in one style, by thirds of its height from the top."""
    top = max(p[:, 2].max() for _, p in b.faces); area = {}
    for s, p in b.faces:
        if s and STYLES[s][2] != 3 and p[:, 2].max() > .5 * top and np.ptp(p[:, 2]) > 2: area[s] = area.get(s, 0) + np.ptp(p[:, 2]) * np.hypot(*np.ptp(p[:, :2], axis=0))
    if not area: return np.array((.25, .24, .22))
    s = STYLES[max(area, key=area.get)]; return np.array(s[8:11]) if s[11] < .3 and max(s[8:11]) > .05 else np.array((.17, .17, .17))


def dress(all_):
    """Puts the tops on; build.py calls it for all drawn buildings together."""
    f = HERE + '/tops.json'; held = json.load(open(f)) if os.path.exists(f) and os.environ.get('TOPS') != '0' else {}; boxes = 0
    for b in all_:
        t = held.get(b.name)
        if not t or np.hypot(b.x - t['at'][0], b.y - t['at'][1]) > 1: continue
        colour = walls(b); a = t['turn'] - np.degrees(np.arctan2(b.R[0, 1], b.R[0, 0])); jersey = b.x < -6350 and b.y < 4200
        for k, (x, y, w, d, low, high, tank) in enumerate(t['boxes']):
            large = w * d > 60 or high - low > 6.5 and w * d > 25
            if not (large or jersey and min(w, d) > 1.8): continue   # tools/shapes/on_roofs.py puts the small things on roofs in the city
            x, y = b.R @ (x, y); boxes += 1
            if tank and not large: r = (w + d) / 4; wood = plain((.16, .11, .07)); ring = circle(x, y, r * .95, 8, a); b.prism(ring, low + 2, high - 1, wood, False); b.loft([(high - 1, ring), (high, circle(x, y, .1, 8, a))], plain((.12, .11, .10))); b.prism(rect(x, y, r, r, a), low, low + 2, plain((.05, .05, .05)), False); continue
            b.prism(rect(x, y, w, d, a), low - .3, high, plain(colour * .9) if large else plain([(.30, .30, .29), (.19, .19, .19), (.38, .38, .37), (.13, .13, .14)][(k * 7 + len(b.name)) % 4]))
    print(boxes, 'machine floors and other large boxes on the roofs')
