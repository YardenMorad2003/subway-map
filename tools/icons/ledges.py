"""Narrow ledges of stepped tops. The aerial photo lies on every level roof, but on a ledge two metres wide it is a smear: the camera did not stand straight above it, so half of what it shows is the wall behind or the street below.
Such ledges get a plain colour here instead: tar, gravel or paving stone. build.py calls narrow() for all buildings.

Measured: which ledges are narrow (from the drawn shapes). Made up: their colour, one of five, the likelier ones for the tone of the wall; the same building always gets the same.
"""
import zlib

import numpy as np
import shapely

from kit import STYLES, shared

WIDE, SHARE = 3.4, .2   # metres that still look like a photo; how much of the roof has to be that wide
TONES = ((.048, .046, .045), (.085, .074, .062), (.125, .117, .106), (.19, .168, .14), (.26, .245, .22))   # tar, brown gravel, grey gravel, tiles, pale paint: the share of light they give back


def ledges(b):
    """Numbers of the level faces without a colour of their own that are only ledges, as one sees them from above."""
    flat = []
    for i, (s, p) in enumerate(b.faces):
        if np.ptp(p[:, 2]) > .3 or p[0, 2] < 9: continue
        g = shapely.make_valid(shapely.Polygon(p[:, :2]))
        if g.area > .5: flat.append((p[:, 2].mean(), i, s, g))
    if not flat: return []
    out, above = [], shapely.Polygon(); flat.sort(key=lambda f: -f[0]); at = 0
    while at < len(flat):
        z = flat[at][0]; end = at
        while end < len(flat) and z - flat[end][0] < .3: end += 1
        same = flat[at:end]; at = end; here = shapely.union_all([g for *_, g in same]); seen = shapely.make_valid(here - above); above = above | here.buffer(.02, join_style='mitre')
        slim = [q for q in shapely.get_parts(seen) if q.geom_type == 'Polygon' and q.area > 1 and shapely.intersection(q.buffer(-WIDE / 2).buffer(WIDE / 2 + .3), q).area < SHARE * q.area]
        if not slim: continue
        slim = shapely.union_all(slim)
        for _, i, s, g in same:
            if not s and (v := g.intersection(seen).area) > .5 and g.intersection(slim).area > .7 * v: out.append(i)
    return out


def tone(b):
    """The colour of its ledges: dark walls have mostly dark ones."""
    walls = {}
    for s, p in b.faces:
        if s and np.ptp(p[:, 2]) > 6: walls[s] = walls.get(s, 0) + np.ptp(p[:, 2]) * np.hypot(*np.ptp(p[:, :2], 0))
    light = float(np.array(STYLES[max(walls, key=walls.get)][8:11]) @ (.3, .6, .1)) if walls else .2; k = zlib.crc32(b.name.encode()) % 100
    return TONES[int(np.searchsorted((22, 50, 78, 94) if light > .17 else (38, 72, 93, 100), k, 'right'))]


def narrow(all_, skip):
    """What to paint once the parapets stand: they go by the roofs that still show the photo."""
    return [(b, i, tone(b)) for b in all_ if b.name not in skip and not getattr(b, 'tops', False) for i in ledges(b)]


def painted(found):
    styles = {}
    for b, i, c in found:
        c = tuple(shared(c))
        if c not in styles: styles[c] = len(STYLES); STYLES.append([1, 1, 3, 0, 0, 0, 0, 0, *c, 0., *c, 0, *c, 0, 0, 0, 0, 0])
        b.faces[i] = (styles[c], b.faces[i][1])
    print(len(found), 'ledges in a plain colour on', len({id(b) for b, *_ in found}), 'buildings,', len(styles), 'styles')
