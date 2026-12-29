"""Ground floors for drawn buildings whose windows run down to the sidewalk: build.py cuts the lowest floor or two off their walls and gives them wide panes between piers.

Which way the panes are divided, and the stone of the piers are made up to fit the building; what stands there in reality is not in any list we have.
site/js/shops.js builds the same ground floor in real depth when the camera is near: entrances with a canopy, lobbies and shops. For that icons.json gets `base`:
the number of the first style made here, and for each from there on a sum of 1 home and 2 glass building.
"""
import os
import re
from collections import defaultdict

import numpy as np
import shapely

from kit import STYLES

HERE = os.path.dirname(os.path.abspath(__file__))
OTHER = re.compile(r'stadium|field\b|arena|barclays|church|cathedral|temple|synagogue|chapel|museum|library|statue|tomb\b|monument|school|hospital|station|terminal|bridge|power|armory|court|opera|theat|garden|ferry|castle|memorial|gate\b|arch\b|being built|hall\b|vent|tunnel|jail|detention|telephone|long lines|college|university|police|fire|pier\b|high line|center for|tram|depot|capitol', re.I)   # they have doors of their own kind
LOW, HIGH = 4.2, 9.2   # a ground floor is at least and at most so high, m


def famous():
    """Those that famous.js draws in detail."""
    t = open(f'{HERE}/../../site/js/famous-list.js').read(); return {a or b for a, b in re.findall(r"name: (?:'([^']+)'|\"([^\"]+)\")", t)}


def upright(p):
    """Way along a wall, its outward side, and whether it stands upright."""
    a = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; l = np.linalg.norm(a[:2]); return (np.array([-a[1], a[0]]) / l, a[:2] / l, l > 9.95 * abs(a[2])) if l > .3 else (None, None, False)


def inside(at, way, ends):
    """Does a place lie within the walls that stand on the ground? Counted along three directions, two must agree."""
    a, b = ends[:, 0], ends[:, 1]; votes = 0
    for turn in (.35, 1.9, 4.1):
        c, s = np.cos(turn), np.sin(turn); d = np.array([way[0] * c - way[1] * s, way[0] * s + way[1] * c]); e = b - a; w = a - at; det = d[0] * e[:, 1] - d[1] * e[:, 0]; ok = np.abs(det) > 1e-9; det = np.where(ok, det, 1)
        t = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / det; u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / det; votes += int((ok & (t > 0) & (u >= 0) & (u < 1)).sum()) % 2
    return votes > 1


def looks(s, high, luck):
    """The ground floor's style for a wall of style s, and whether the building is made of glass."""
    bay, floor, kind, _, x0, x1, y0, y1 = s[:8]; wall, shine, glass = np.array(s[8:11]), s[11], np.array(s[16:19]); bright = wall @ (.3, .6, .1)
    clear = (kind == 1 and y1 - y0 > .6) or (x1 - x0) * (y1 - y0) > .62 or shine > .3; want = 6 if clear or high > 60 else 4.6; bay *= max(1, round(want / bay)); bay = min(bay, 9.)
    if clear: stone = wall if shine > .2 or bright > .5 else np.array([(.030, .031, .034), (.030, .031, .034), (.36, .37, .37), wall * .8 + .01][int(luck * 4)]); x, y = (.025, .975), (.02, .88)
    else:
        brick = wall[1] < .72 * wall[0] or bright < .16
        stone = [(.47, .43, .36), (.40, .375, .33), (.20, .195, .19), wall * .95][int(luck * 3.99)] if brick else [wall * .97, wall * .92, wall * .85, (.17, .165, .165)][int(luck * 3.99)]; x, y = (.13, .87), (.05, .80)
    stone = [round(float(v) / .02) * .02 if v > .06 else round(float(v), 2) for v in np.minimum(stone, .75)]; stone = [round(v, 2) for v in stone]; bay = round(bay * 4) / 4; sill = [round(v * .75, 2) for v in stone] if not clear else stone
    return [round(bay, 2), None, 0, 0, *x, *y, *stone, round(.25 if clear else 0, 2), *sill, 0, .034, .038, .042, .75, .6, .5 if not clear else .12, 0, 0], clear


def shop(stone, high):
    """Two floors of shop windows between piers of a given stone, for buildings that say themselves what they want."""
    w = [round((int(stone[i:i + 2], 16) / 255) ** 2.2, 2) for i in (0, 2, 4)]; return [5.5, high, 0, 0, .12, .88, .05, .84, *w, 0, *(round(v * .7, 2) for v in w), 0, .034, .038, .042, .75, .6, .5, 0, 0], False


def floors(all_):
    """Cuts the ground floors off. Returns `base` for icons.json."""
    skip = famous(); first = len(STYLES); known, alike, base, count, long_ = {}, {}, [], 0, 0.
    def style(row, what):
        k = (*row, what)
        if k not in known:   # a stone that can't be told from one there is already takes its place: the table of styles is short
            same = [j for j in alike.get((*row[:8], what), ()) if max(abs(a - c) for a, c in zip(row[8:11], STYLES[j][8:11])) < max(.021, .06 * row[9])]
            if same: known[k] = min(same, key=lambda j: sum(abs(a - c) for a, c in zip(row[8:11], STYLES[j][8:11])))
            else: known[k] = len(STYLES); alike.setdefault((*row[:8], what), []).append(len(STYLES)); STYLES.append(row); base.append(what)
        return known[k]
    for b in all_:
        top = max(p[:, 2].max() for _, p in b.faces)
        if top < 25 or b.name in skip or OTHER.search(b.name) or getattr(b, 'foot', None) is False: continue
        ends, tall = [], []
        for k, (id_, p) in enumerate(b.faces):
            if p[:, 2].min() > .6: continue
            t, n, up = upright(p)
            if not up: continue
            low = p[p[:, 2] < 1.]; u = low[:, :2] @ t
            if len(low) < 2 or np.ptp(u) < .05: continue
            ends.append(low[[u.argmin(), u.argmax()], :2]); s = STYLES[id_]; d = np.ptp(u)
            if p[:, 2].max() >= 12 and id_ and (s[2] < 2 or s[2] == 3 and d < 4.5): tall.append((k, t, n, d))
        by = defaultdict(float)
        for k, *_, d in tall:
            if STYLES[b.faces[k][0]][2] < 2: by[b.faces[k][0]] += d
        if not by or sum(by.values()) < 8: continue
        main = getattr(b, 'ground', None) or STYLES[max(by, key=by.get)]; own = getattr(b, 'foot', None)   # (stone, height): the row of lofts in flatiron.py share a few
        want = 7.2 if top > 110 else 5.2; lines = [main[22] + i * main[1] for i in range(12)]; lines = [h for h in lines if LOW <= h <= HIGH]; H = round(min(lines, key=lambda h: abs(h - want)) if lines else want, 2); ends = np.array(ends)
        if own: H = round(own[1], 2)
        luck = getattr(b, 'luck', (abs(hash_(b.name)) % 997) / 997); row, clear = shop(*own) if own else looks(main, top, luck); row = [*row]; row[1] = H; home = getattr(b, 'home', main[1] <= 3.25) and not clear; solid = [1, 1, 3, 0, 0, 0, 0, 0, *row[8:12], *row[8:11], 0, *row[8:11], 0, 0, 0, 0, 0]; made = []
        for k, t, n, d in tall:
            id_, p = b.faces[k]; mid = p[:, :2] @ t; at = (mid.min() + mid.max()) / 2 * t + (p[0, :2] @ n) * n; out, in_ = (inside(at + n * o, n, ends) for o in (.25, -.25))
            if out == in_: continue
            if out: p, t, n = p[::-1], -t, -n   # faces of the city's model may be turned over
            u, o = p[:, :2] @ t, p[0, :2] @ n; shape = shapely.make_valid(shapely.Polygon(np.c_[u, p[:, 2]])); parts = [shapely.intersection(shape, shapely.box(u.min() - 1, a, u.max() + 1, c)) for a, c in ((-9, H), (H, 999))]
            back = lambda g: [np.c_[np.outer(q[:, 0], t) + o * n, q[:, 1]] for q in (np.array(shapely.get_exterior_ring(shapely.force_2d(r)).coords)[:-1] if shapely.is_ccw(shapely.get_exterior_ring(r)) else np.array(shapely.get_exterior_ring(r).coords)[:-1][::-1] for r in shapely.get_parts(g) if shapely.get_type_id(r) == 3 and r.area > .05 and not len(r.interiors))]
            low, rest = back(parts[0]), back(parts[1])
            if not low or not rest or abs(sum(shapely.area(q) for q in parts) - shape.area) > .01 or any(shapely.get_num_interior_rings(r) for q in parts for r in shapely.get_parts(q)): continue
            made.append((k, low, rest, d, id_))
        if sum(m[3] for m in made) < 8: continue
        for k, low, rest, d, id_ in made:
            what = home + 2 * clear; new = style(row, what) if d > 2.2 else style(solid, 0); b.faces[k] = (id_, rest[0]); b.faces += [(id_, q) for q in rest[1:]] + [(new, q) for q in low]; long_ += d
        count += 1
    print(count, 'buildings got a ground floor,', round(long_ / 1000), 'km,', len(base), 'styles'); return dict(first=first, kinds=''.join(map(str, base)))


def hash_(name):
    n = 7
    for c in name: n = (n * 31 + ord(c)) % 1000003
    return n
