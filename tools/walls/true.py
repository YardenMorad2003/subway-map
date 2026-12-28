"""Turns the colours of looks.json into what the walls really send back.

usage: python3 tools/walls/true.py site/data      last step after colours.py (and after tools/photo/looks.py); safe to run again

looks.py and colours.py name a colour as a camera shows it in full sun: limestone as cream, brick as orange, dark glass as the sky it mirrors. The map puts its own sun on top, so every wall came out about twice too pale.
Measured walls (published reflectance of building materials, and the soot of a century): red brick .12 to .20 of the light, brown brick .08, tan and buff brick .22 to .35, limestone .45 clean and .30 to .35 as it stands, white glazed brick .50, concrete .25,
glass between .02 (bronze, black) and .10 (coated, blue or silver), the sky in it not counted: the shader mirrors that. The curve below brings each kind of wall there and keeps their order, so that light and dark stay as the photos had them.
"""
import json
import sys

import numpy as np

WALL = np.array([(0, 0), (.05, .042), (.10, .078), (.165, .125), (.25, .175), (.38, .25), (.55, .35), (.67, .46), (.80, .59), (1, .76)])   # seen in the sun -> true
HOME = np.array([(0, 0), (.165, .135), (.38, .29), (.55, .44), (.80, .66), (1, .80)])   # siding of small houses: painted or vinyl, and clean
GLASS = np.array([(0, 0), (.0313, .0313), (.54, .118), (1, .30)])   # .026 + .17 of it: seen from the air a glass tower is mostly dark
LUM = np.array([.3, .59, .11])


def true(rgb, kind):
    """rgb 0 to 255, one row for each colour; kind as in looks.py: 3 is glass, 5 a small house."""
    c = (np.asarray(rgb, float) / 255) ** 2.2; kind = np.asarray(kind); l = c @ LUM; to = np.select([kind == 3, kind == 5], [np.interp(l, *GLASS.T), np.interp(l, *HOME.T)], np.interp(l, *WALL.T))
    sat = 1 - c.min(1) / np.maximum(c.max(1), 1e-4); red = np.clip((sat - .45) / .33, 0, 1)
    calm = np.where(kind == 3, .9, (1 - .14 * np.clip((l - .22) / .3, 0, 1)) * (1 - .45 * red * red * (3 - 2 * red)))[:, None]   # part of the cream of light stone was the evening sun; brick is seldom as red as it looks beside a blue sky: it sends back about half as much green as red
    c = c / np.maximum(l, 1e-4)[:, None] * to[:, None]; return np.clip(np.maximum(to[:, None] + (c - to[:, None]) * calm, .004), 0, 1) ** (1 / 2.2) * 255


if __name__ == '__main__':
    f = sys.argv[1] + '/looks.json'; d = json.load(open(f))
    if d.get('true'): sys.exit('already true colours')
    p = np.array(d['palette']); new = true(p[:, :3], p[:, 3]); d['palette'] = [[*(round(v) for v in c), int(k)] for c, k in zip(new.tolist(), p[:, 3])]; d['true'] = 1; json.dump(d, open(f, 'w'), separators=(',', ':')); print(len(p), 'colours')
