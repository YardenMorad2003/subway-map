"""Narrow ledges of stepped tops. The aerial photo lies on every level roof, but on a ledge two metres wide it is a smear: photo and building are never quite in the same place, so half of what it shows is the wall behind or the street below.
Such ledges get one plain colour here instead: tar, gravel, tiles or paint. build.py calls narrow() for all buildings.

usage: python3 tools/icons/ledges.py site/data      reads how light and how warm the ledges of each building are from the city's aerial photo of 2016 (ten to twenty minutes) and writes ledges.json, which narrow() uses from then on

Measured: which ledges are narrow (from the drawn shapes), and the colour of those in ledges.json, as one for each building. Made up: the colour of all others, one of five, the likelier ones for the tone of the wall; the same building always gets the same.
"""
import json
import os
import sys
import zlib

import numpy as np
import shapely

from kit import STYLES, shared

WIDE, SHARE = 3.4, .2   # metres that still look like a photo; how much of the roof has to be that wide
SEEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ledges.json'); STEPS = (.045, .07, .1, .14, .19, .25, .32); TINTS = ((1.02, 1., .96), (1.12, .99, .85), (.96, 1.01, 1.02))   # shares of light, and grey, brown, greenish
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
    seen = json.load(open(SEEN)) if os.path.exists(SEEN) else {}
    def colour(b): return tuple(STEPS[seen[b.name] // 3] * v for v in TINTS[seen[b.name] % 3]) if b.name in seen else tone(b)
    return [(b, i, colour(b)) for b in all_ if b.name not in skip and not getattr(b, 'tops', False) for i in ledges(b)]


def painted(found):
    styles = {}
    for b, i, c in found:
        c = tuple(shared(c))
        if c not in styles: styles[c] = len(STYLES); STYLES.append([1, 1, 3, 0, 0, 0, 0, 0, *c, 0., *c, 0, *c, 0, 0, 0, 0, 0])
        b.faces[i] = (styles[c], b.faces[i][1])
    print(len(found), 'ledges in a plain colour on', len({id(b) for b, *_ in found}), 'buildings,', len(styles), 'styles')


def measure(all_, year='2016', zoom=19):
    """{building: number of a tone}, from what the photo shows on its ledges, without their edges, the darkest third, which may lie in shade, and the lightest quarter, which is the coping of the walls."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'works')); from concurrent.futures import ThreadPoolExecutor; import photo
    todo, tiles = [], set()
    for b in all_:
        l = ledges(b)
        if not l: continue
        g = shapely.union_all([shapely.make_valid(shapely.Polygon(b.faces[i][1][:, :2] + (b.x, b.y))) for i in l]).difference(shapely.union_all([shapely.make_valid(shapely.Polygon(p[:, :2] + (b.x, b.y))) for s, p in b.faces if np.ptp(p[:, 2]) < .3 and p[0, 2] > max(b.faces[i][1][0, 2] for i in l) + .3] or [shapely.Point(0, 0)])).buffer(-.35)
        if g.area < 12: continue
        x0, y0, x1, y1 = g.bounds; todo.append((b.name, g)); u0, v1 = photo.pixel(x0, y0, zoom); u1, v0 = photo.pixel(x1, y1, zoom); tiles |= {(x, y) for x in range(int(u0 // 256), int(u1 // 256) + 1) for y in range(int(v0 // 256), int(v1 // 256) + 1)}
    print(len(todo), 'buildings,', len(tiles), 'tiles', flush=True)
    with ThreadPoolExecutor(24) as pool: list(pool.map(lambda t: photo.tile(year, zoom, *t), tiles))
    out = {}
    for name, g in todo:
        x0, y0, x1, y1 = g.bounds; p = photo.Photo(x0, y0, x1, y1, zoom, year); X, Y = np.meshgrid(np.arange(x0, x1, .4), np.arange(y0, y1, .4)); k = shapely.contains_xy(g, X, Y)
        if k.sum() < 40: continue
        c = p.at(X[k], Y[k]).astype(float); c = c[(np.abs(c - 90) > .1).any(1)]
        if len(c) < 40: continue
        l = c.sum(1); lo, hi = np.percentile(l, (30, 75)); c = np.median(c[(l >= lo) & (l <= hi)], 0); v = (c / 255) ** 2.2 * .58; m = float(v @ (.3, .6, .1)); t = int(np.abs(np.log(np.array(STEPS) / m)).argmin()); warm, green = v[0] / max(v[2], 1e-3), v[1] / max((v[0] + v[2]) / 2, 1e-3)
        out[name] = t * 3 + (2 if green > 1.12 else 1 if warm > 1.32 else 0)
    return out


if __name__ == '__main__':
    import importlib
    from build import PARTS, from_, single
    here = os.path.dirname(os.path.abspath(__file__)); only = sys.argv[2:]; all_ = single([from_(b, p) for p in (only or PARTS) if os.path.exists(f'{here}/{p}.py') for b in importlib.import_module(p).buildings()]); found = measure(all_)
    old = json.load(open(SEEN)) if only and os.path.exists(SEEN) else {}; json.dump({**old, **found}, open(SEEN, 'w'), separators=(',', ':')); print(len(found), 'buildings; how many of each tone:', np.bincount(list(found.values()), minlength=21).reshape(-1, 3).tolist())
