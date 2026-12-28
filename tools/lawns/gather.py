"""Works out what lies and stands in parks, playgrounds, yards and along the water, for pack.py.

usage: python3 tools/lawns/gather.py WORK site/data      (needs numpy and shapely; WORK is filled by fetch.sh; writes WORK/lawns.pkl)

Measured, by the city or OpenStreetMap: courts, fields, diamonds, tracks, pools, piers, sea walls, lawns, gardens, woods, trails, most benches and lamps in parks, mapped fences.
Worked out: where a court's hoops, nets and walls stand, where home plate is, which way a bench looks.
Made up, by rule: fences round playgrounds and small parks without a mapped one, benches and lamps along park paths that have none, and all play equipment.
"""
import json
import os
import pickle
import sys

import numpy as np
import shapely

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from read import Layer, base, benches, city, overture, streets

GRAVES, WOODS, ROUGH, GRASS, FIELD, GARDEN, EARTH, GRAVEL, SAND, TURF, CLAY, TRACK, COURT, RUBBER, ROCK, POOL, PAVED, LOT, PARKLAND = range(19)   # kinds of ground, in the order they are drawn, but for LOT, which comes after ROUGH, and PARKLAND, which comes first
BENCH, LAMP, CLIMBER, SWINGS, SPRING, SEESAW, HOOP, TENNIS_NET, VOLLEY_NET, WALL, GOAL, BACKSTOP, TABLE = range(13)                 # things
MESH, LOW_MESH, IRON, HOOPS, BOARDS, STONE, HEDGE, GUARD = range(8)                                                              # fences
FULL, HALF, TENNIS, HANDBALL, VOLLEY, SOCCER, FOOTBALL, DIAMOND = range(8)                                                       # painted lines

rng = np.random.default_rng(7); xy = lambda p: np.c_[shapely.get_x(p), shapely.get_y(p)]


def polygons(g): q = shapely.get_parts(shapely.get_parts(shapely.make_valid(np.atleast_1d(g)))); return q[shapely.get_type_id(q) == 3]

def clear(ground, road):
    """Takes roads, sidewalks and paths out of the ground on which the page scatters plants and boulders. The room beside them is half a metre, and what a plant may stand outside
    its ground: a third of the distance between plants (see plant() in lawn-shapes.js), and for woods and rough ground also the coarse steps of pack.py."""
    out = []; room = {WOODS: (4.1, .7), ROUGH: (3.4, .7), GARDEN: (1.2, .1), ROCK: (1.35, .1)}
    for k in {k for k, _ in ground}:
        g = np.array([g for q, g in ground if q == k], object)
        if k in room:
            by, coarse = room[k]; a, b = road.tree.query(g, 'dwithin', distance=by); near = np.unique(b); wide = np.empty(len(road.g), object); wide[near] = shapely.simplify(shapely.buffer(road.g[near], by, quad_segs=2), coarse); on = {}
            for i, j in zip(a, b): on.setdefault(i, []).append(j)
            for i, l in on.items(): g[i] = shapely.difference(g[i], shapely.union_all(wide[l], grid_size=.05), grid_size=.05)
            g = polygons(g); g = g[shapely.area(g) > (40 if k in (WOODS, ROUGH) else 3)]
        out += [(k, q) for q in g]
    return out


def lines(g): q = shapely.get_parts(shapely.line_merge(np.atleast_1d(g))); return q[(shapely.get_type_id(q) == 1) & (shapely.length(q) > .01)]


def box(g):
    """The middle, angle of the long side, length and width of the smallest box round a shape."""
    c = shapely.get_coordinates(shapely.oriented_envelope(g)); a, b = c[1] - c[0], c[2] - c[1]
    if np.hypot(*a) < np.hypot(*b): a, b = b, a
    return (c[0] + c[2]) / 2, np.arctan2(a[1], a[0]), np.hypot(*a), np.hypot(*b)


def main(work, site):
    ground, use, land, infra, ways = [], overture(work, 'use'), overture(work, 'land'), overture(work, 'infra'), overture(work, 'seg'); open_, hydro, sport, turf, kids, trails = (city(work, n) for n in ('open', 'hydro', 'sport', 'turf', 'kids', 'trails'))
    main_land, main_parks = base(site); road = streets(site); paved = road.where(lambda k: k > 0); drive = road.where(lambda k: k == 0); things, fences, marks, paths = [], [], [], []
    kind = lambda layer, *names: layer.where(lambda p: p['class'] in names)
    def lay(k, g, by, least=20): q = polygons(shapely.simplify(g, by)); ground.extend((k, x) for x in q[shapely.area(q) > least])
    def thing(k, p, turn, more=0): things.append((k, p[0], p[1], turn, more))
    parks = open_.where(lambda p: p['feat_code'] in ('4980', '4985')); pitches = kind(use, 'pitch'); courts = open_.where(lambda p: p['feat_code'] == '4910'); play = kind(use, 'playground')
    green = Layer(np.concatenate([parks.g, main_parks, kind(use, 'park', 'cemetery', 'garden', 'golf_course').g]), [None] * (len(parks.g) + len(main_parks) + len(kind(use, 'park', 'cemetery', 'garden', 'golf_course').g)))

    # --- ground
    rest = shapely.STRtree(main_parks); lay(PARKLAND, np.array([shapely.difference(g, shapely.union_all(main_parks[rest.query(g, 'intersects')])) for g in parks.g], object), 3, 300)   # the parks that the map's own list lacks
    lay(GRAVES, kind(use, 'cemetery', 'grave_yard').g, 2.5, 300); lay(WOODS, kind(land, 'wood', 'forest').g, 12, 6000); lay(ROUGH, np.concatenate([kind(land, 'scrub', 'heath', 'grassland', 'shrubbery').g, kind(use, 'meadow', 'rough').g]), 9, 1800)
    lay(GRASS, kind(use, 'grass', 'village_green', 'fairway', 'green', 'tee').g, 2., 1100); lay(GARDEN, kind(use, 'garden', 'flowerbed').g, 1., 60); lay(SAND, np.concatenate([kind(land, 'sand', 'beach').g, kind(use, 'bunker').g]), 1., 40); lay(EARTH, kind(use, 'dog_park').g, .6); lay(ROCK, kind(land, 'bare_rock', 'rock').g, .9, 8)
    soft = sport.where(lambda p: p.get('featurestatus') == 'Active'); syn = soft.where(lambda p: 'Synthetic' in (p.get('surface_type') or '')); natural = soft.where(lambda p: p.get('surface_type') == 'Natural' and p['primary_sport'] in ('SFB', 'BSB', 'SCR', 'FTB', 'CRK'))
    fields = Layer(np.concatenate([syn.g, turf.where(lambda p: p['featurestatus'] == 'Active' and p['system_type'] == 'Field Group').g, pitches.where(lambda p: p['surface'] == 'artificial_turf' or p.get('tag_surface') == 'artificial_turf').g]), []); lay(TURF, fields.g, .7, 60); lay(FIELD, natural.g, 2., 400)
    grassy = pitches.where(lambda p: p.get('tag_sport') in ('soccer', 'american_football', 'baseball', 'softball', 'cricket') and p.get('tag_surface') in (None, 'grass')); lay(FIELD, grassy.g[~natural.near(shapely.centroid(grassy.g), 1) & ~fields.near(shapely.centroid(grassy.g), 1)], 2., 400)
    hard = soft.where(lambda p: p.get('surface_type') in ('Asphalt', 'Concrete', 'Hard Top')); skin = open_.where(lambda p: p['feat_code'] == '4900'); skin = Layer(*(lambda k: (skin.g[k], skin.p[k]))(~hard.near(shapely.point_on_surface(skin.g), 0))); lay(CLAY, skin.g, .5, 60)
    lay(TRACK, np.concatenate([open_.where(lambda p: p['feat_code'] == '4960').g, kind(use, 'track').where(lambda p: p.get('tag_sport') in ('running', 'athletics')).g]), .7, 60); lay(POOL, open_.where(lambda p: p['feat_code'] == '4950').g, .4, 25)
    sandy = sport.where(lambda p: p.get('surface_type') == 'Sand'); sandy_court = sandy.near(shapely.point_on_surface(courts.g), 0); lay(SAND, courts.g[sandy_court], .3, 10); lay(COURT, courts.g[~sandy_court & ~fields.near(shapely.point_on_surface(courts.g), 0)], .25, 20)
    private = pitches.where(lambda p: p.get('tag_sport') in ('basketball', 'tennis', 'volleyball', 'pickleball')); private = Layer(*(lambda k: (private.g[k], private.p[k]))(~courts.near(shapely.centroid(private.g), 3))); lay(COURT, private.g, .3, 20)
    lay(RUBBER, play.where(lambda p: any(w in (p.get('tag_surface') or p['surface'] or '') for w in ('rubber', 'tartan'))).g, .5, 20)

    lay(LOT, parks.where(lambda p: p.get('landuse') in ('Jointly Operated Playground', 'Playground', 'School Yard to Playground')).g, 1., 60)

    # --- painted lines, hoops, nets and walls
    rect = [(g, p['sub_code']) for g, p in zip(courts.g[~sandy_court], courts.p[~sandy_court])] + [(g, {'basketball': 'b', 'tennis': '491060', 'volleyball': '491070'}.get(p['tag_sport'], '')) for g, p in zip(private.g, private.p)]
    hand = Layer(*zip(*[(g, None) for g, c in rect if c == '491030'])); walls = {}
    for g, c in rect:
        if g.is_empty or g.geom_type not in ('Polygon', 'MultiPolygon'): continue
        mid, a, long, wide = box(g); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); full = g.area / max(long * wide, .1)
        if c == 'b': c = '491010' if long > 18 else '491020'
        if c == '491010' and 16 < long < 34 and 9 < wide < 19 and full > .85: marks.append((FULL, *mid, a, long, wide)); thing(HOOP, mid - u * (long / 2), a); thing(HOOP, mid + u * (long / 2), a + np.pi)
        elif c == '491020' and long > 5:   # an apron, flat on the side of the hoop
            best, where = -1, None
            for d in (u, v, -u, -v):
                half, side = (long, wide) if abs(d @ u) > .5 else (wide, long); edge = shapely.LineString([mid + d * (half / 2 - .35) - np.array([-d[1], d[0]]) * side * .46, mid + d * (half / 2 - .35) + np.array([-d[1], d[0]]) * side * .46]); s = edge.intersection(g).length / side + .15 * (parks.g[parks.closest([g.centroid])[0]].boundary.distance(shapely.Point(mid + d * half / 2)) < 3)
                if s > best + 1e-6: best, where = s, (d, half, side)
            d, half, side = where; back = mid + d * half / 2; turn = np.arctan2(-d[1], -d[0]); marks.append((HALF, *(back - d * 6), turn, 12, max(min(side, 15.2), 9))); thing(HOOP, back, turn)
        elif c == '491060' and 21 < long < 27 and 8 < wide < 18: marks.append((TENNIS, *mid, a, 23.77, 10.97)); thing(TENNIS_NET, mid, a)
        elif c == '491070' and 15 < long < 26 and 7 < wide < 15: marks.append((VOLLEY, *mid, a, min(long, 18), 9)); thing(VOLLEY_NET, mid, a)
        elif c == '491030' and 9 < long < 18 and 6 < wide < 13:   # the wall is at the end it shares with another court; failing that, away from the nearest neighbour
            score = []
            for d in (u, -u): e = shapely.Point(mid + d * (long / 2 + 2.5)); score.append(sum(1 for q in hand.tree.query(e, 'dwithin', distance=.1) if hand.g[q] is not g))
            d = u if score[0] >= score[1] else -u; marks.append((HANDBALL, *mid, np.arctan2(d[1], d[0]), long, wide)); at = mid + d * long / 2; key = next((k for k in walls if np.hypot(k[0] - at[0], k[1] - at[1]) < 2.5), None)
            if key: walls[key] = max(walls[key], wide)
            else: walls[tuple(at)] = wide; thing(WALL, at, np.arctan2(d[1], d[0]), int(min(wide, 12) * 20))
    done = []
    for g, p in zip(np.concatenate([fields.g, natural.g, grassy.g]), [None] * len(fields.g) + list(natural.p) + list(grassy.p)):
        s = (p or {}).get('primary_sport') or (p or {}).get('tag_sport')
        if s not in ('SCR', 'FTB', 'soccer', 'american_football'): continue
        mid, a, long, wide = box(g)
        if not (45 < long < 125 and 28 < wide < 80) or any(np.hypot(*(mid - q)) < 25 for q in done): continue
        done.append(mid); u = np.array([np.cos(a), np.sin(a)]); marks.append((SOCCER if s in ('SCR', 'soccer') else FOOTBALL, *mid, a, long * .94, wide * .93)); [thing(GOAL, mid + t * u * long * .47, a + (np.pi if t > 0 else 0)) for t in (-1, 1)]
    for g in syn.where(lambda p: p['primary_sport'] == 'SCR').g:
        mid, a, long, wide = box(g)
        if not (45 < long < 125 and 28 < wide < 80) or any(np.hypot(*(mid - q)) < 25 for q in done): continue
        done.append(mid); u = np.array([np.cos(a), np.sin(a)]); marks.append((SOCCER, *mid, a, long * .94, wide * .93)); [thing(GOAL, mid + t * u * long * .47, a + (np.pi if t > 0 else 0)) for t in (-1, 1)]
    for g in skin.g:   # home plate is the corner of the infield that is closest to a right angle and sticks out most
        h = shapely.get_coordinates(shapely.simplify(shapely.convex_hull(g), 1.2))[:-1]; mid = np.array(g.centroid.coords[0]); best = None
        for k in range(len(h)):
            p, q = h[k - 1] - h[k], h[(k + 1) % len(h)] - h[k]; lp, lq = np.hypot(*p), np.hypot(*q)
            if min(lp, lq) < 8: continue
            angle = np.degrees(np.arccos(np.clip(p @ q / lp / lq, -1, 1))); s = abs(angle - 90) - np.hypot(*(h[k] - mid)) * 1.2
            if angle < 125 and (best is None or s < best[0]): best = (s, h[k], p / lp + q / lq)
        if best: _, home, way = best; way = way / np.hypot(*way); turn = np.arctan2(way[1], way[0]); big = 27.4 if g.area > 1700 else 18.3; home = home + way * 2.2; marks.append((DIAMOND, *(home + way * big * .7071), turn, big, big)); thing(BACKSTOP, home - way * 5.5, turn)

    # --- paths, and what stands along them
    foot = ways.where(lambda p: p['class'] in ('footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track', 'bridleway') and p['subclass'] is None); inside = green.near(shapely.line_interpolate_point(foot.g, .5, normalized=True), 0); walks = Layer(foot.g[inside], foot.p[inside])
    def bare(g, by):   # the part of a line that no street or path of the city covers yet
        out = []
        for l in g:
            k = np.concatenate([paved.tree.query(l, 'intersects'), len(paved.g) + drive.tree.query(l, 'intersects')]); r = shapely.difference(l, shapely.union_all(shapely.buffer(np.concatenate([paved.g, drive.g])[k], by))) if len(k) else l; out += [x for x in lines(r) if x.length > 9]
        return out
    wide = {'Less than 2 feet': .5, '2 feet to less than 4 feet': .9, '4 feet to less than 6 feet': 1.5, '6 feet to less than 8 feet': 2.1}; stuff = {'Dirt': EARTH, 'Wood Chips': EARTH, 'Gravel': GRAVEL, 'Crushed Rock': GRAVEL, 'Sand': SAND}
    for t, p in zip(trails.g, trails.p): [paths.append((stuff.get(p.get('surface'), PAVED), wide.get(p.get('width_ft'), 2.7), l)) for l in bare(lines(shapely.simplify(t, 1.8)), .5) if p.get('surface') != 'Grasses']
    fresh = ~trails.near(shapely.line_interpolate_point(walks.g, .5, normalized=True), 5)
    for t, p in zip(walks.g[fresh], walks.p[fresh]): k = PAVED if p['class'] not in ('path', 'bridleway', 'track') or p['surface'] == 'paved' else EARTH; [paths.append((k, 2.2 if k == PAVED else 1.4, l)) for l in bare([shapely.simplify(t, 1.6)], .8) if l.length > 28]
    way = lambda p: (lambda l: [(lambda s, a, b: (np.array(shapely.get_coordinates(a)[0]), np.arctan2(*(shapely.get_coordinates(b)[0] - shapely.get_coordinates(a)[0])[::-1])))(0, l.interpolate(max(d - .5, 0)), l.interpolate(d + .5)) for d in [l.project(p)]][0])
    have = benches(site); mapped = kind(infra, 'bench'); mapped = Layer(shapely.centroid(mapped.g), mapped.p); keep = ~have.near(mapped.g, 2.5) & ~drive.near(mapped.g, .3); mapped = Layer(mapped.g[keep], mapped.p[keep]); close = foot.closest(mapped.g); placed = []
    for p, q, i in zip(mapped.g, mapped.p, close):
        at = np.array(p.coords[0]); on, a = way(p)(foot.g[i]); d = q.get('tag_direction', '')
        turn = np.pi / 2 - np.radians(float(d)) if d.replace('.', '').isdigit() else np.arctan2(*(on - at)[::-1]) if .8 < np.hypot(*(on - at)) < 9 else a + np.pi / 2
        thing(BENCH, at, turn, 0 if q.get('tag_backrest') != 'no' else 1); placed.append(p)
    lit = kind(infra, 'street_lamp'); lit = Layer(shapely.centroid(lit.g), lit.p); keep = ~drive.near(lit.g, 2.5); lit = Layer(lit.g[keep], lit.p[keep]); [thing(LAMP, p.coords[0], 0) for p in lit.g]
    benchy, lamps = Layer(np.concatenate([have.g, np.array(placed, object)]), []), lit; public = parks.where(lambda p: p.get('landuse') in ('Flagship Park', 'Community Park', 'Neighborhood Park', 'Playground', 'Jointly Operated Playground', 'Triangle/Plaza', 'Garden', 'Mall', 'Waterfront Facility') or p['feat_code'] == '4980' and p.get('park_name')); newl, newb = [], []
    for t, p in zip(walks.g, walks.p):
        if p['class'] not in ('footway', 'pedestrian') or t.length < 14: continue
        for d in np.arange(9, t.length - 4, 19):
            a, b = shapely.get_coordinates(t.interpolate([d - .5, d + .5])); u = b - a; u = u / (np.hypot(*u) or 1); n = np.array([-u[1], u[0]]) * (1 if int(d / 19) % 2 else -1); (newl if int(d / 19) % 2 else newb).append((a, n))
    def side(cands, room):   # to the edge of the path: the first spot just off the pavement
        a = np.array([c[0] for c in cands]); n = np.array([c[1] for c in cands]); out = np.full(len(a), np.nan)
        for s in np.arange(1.0, 5.6, .3): p = shapely.points(a + n * s); free = ~paved.near(p, room) & ~drive.near(p, 1.); out[np.isnan(out) & free] = s
        k = ~np.isnan(out); return a[k] + n[k] * out[k][:, None], n[k]
    for cands, old, gap, what in ((newl, lamps, 32, LAMP), (newb, benchy, 75, BENCH)):
        p, n = side(cands, .15); g = shapely.points(p); k = ~old.near(g, gap) & public.near(g, 0) & ~courts.near(g, 1.5) & ~fields.near(g, 1); p, n = p[k], n[k]; taken = {}
        for q, m in zip(p, n):
            c = (int(q[0] // gap), int(q[1] // gap)); 
            if any(np.hypot(*(q - r)) < gap * .75 for i in (-1, 0, 1) for j in (-1, 0, 1) for r in taken.get((c[0] + i, c[1] + j), [])): continue
            taken.setdefault(c, []).append(q); turn = np.arctan2(-m[1], -m[0]); thing(what, q, turn if what == BENCH else 0)
            if what == BENCH: t = np.array([-m[1], m[0]]); [thing(BENCH, q + t * s, turn) for s in (2.5,) if not paved.near([shapely.Point(q + t * s)], .1)[0]]
    p = np.array([t[1:3] for t in things if t[0] == BENCH]); print('benches', len(p), 'of them mapped', len(placed), 'lamps', sum(t[0] == LAMP for t in things), 'mapped', len(lit.g))

    # --- playgrounds: equipment is made up, set on a loose grid clear of courts and paths
    spots = kids.g; extra = play.g[~kids.near(play.g, 3)]; hard_ = Layer(np.concatenate([courts.g, fields.g]), [])
    for g in np.concatenate([shapely.simplify(spots, .5), shapely.simplify(extra, .5)]):
        if g.area < 60: continue
        mid, a, long, wide_ = box(g); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); order = [CLIMBER, SWINGS, SPRING, CLIMBER, SEESAW, SPRING, SWINGS, SPRING]; q = 0; hold = shapely.buffer(g, -3.6)
        if g not in extra: lay(RUBBER, [g], 1.)
        for i in np.arange(-long / 2 + 5, long / 2 - 3, 9.5):
            for j in np.arange(-wide_ / 2 + 5, wide_ / 2 - 3, 9.5):
                at = mid + u * i + v * j; p = shapely.Point(at)
                if q < 9 and hold.contains(p) and not hard_.near([p], 5)[0]: thing(order[(q + int(abs(mid[0]))) % 8] if q else CLIMBER, at, a + (np.pi / 2 if q % 3 == 1 else 0), int(rng.integers(256))); q += 1

    # --- fences
    all_ = infra.where(lambda p: p['class'] in ('fence', 'hedge', 'wall', 'retaining_wall', 'guard_rail', 'handrail')); active = Layer(np.concatenate([courts.g, skin.g, play.g, fields.g]), [])
    ring = np.where(shapely.get_type_id(all_.g) == 3, shapely.boundary(all_.g), all_.g); sporty = active.near(ring, 4); parky = green.near(shapely.centroid(ring), 0)
    for l, p, s, k in zip(ring, all_.p, sporty, parky):
        c, t = p['class'], p.get('tag_fence_type') or ''; h = p.get('tag_height') or ''; h = float(h) if h.replace('.', '', 1).isdigit() else None
        f = STONE if c in ('wall', 'retaining_wall') else HEDGE if c == 'hedge' else GUARD if c in ('guard_rail', 'handrail') or t in ('railing', 'handrail') and not k else BOARDS if t == 'wood' or p.get('tag_material') == 'wood' else HOOPS if h and h < .7 else LOW_MESH if t == 'chain_link' and h and h < 2 else MESH if t == 'chain_link' or s or h and h > 2.4 else IRON if k or t in ('metal', 'railing', 'metal_bars', 'wrought_iron') else LOW_MESH
        fences.extend((f, x) for x in lines(shapely.simplify(l, 1.)) if x.length > (30 if f == LOW_MESH else 12 if f == STONE else 7))
    known = Layer([x for _, x in fences], []); gaps = Layer(shapely.buffer(foot.g, 2.2), []); real = Layer(kind(infra, 'gate').g, [])
    def fence(k, g, near=4):
        for r in lines(shapely.simplify(g, .4)):
            cut = [shapely.buffer(known.g[i], near) for i in known.tree.query(r, 'dwithin', distance=near)] + [gaps.g[i] for i in gaps.tree.query(r, 'intersects')] + [drive.g[i].buffer(.6) for i in drive.tree.query(r, 'intersects')] + [shapely.buffer(paved.g[i], -.35) for i in paved.tree.query(r, 'intersects')] + [real.g[i].buffer(1.6) for i in real.tree.query(r, 'dwithin', distance=1.6)] + ([coast.g[i].buffer(6) for i in coast.tree.query(r, 'dwithin', distance=6)])
            fences.extend((k, x) for x in lines(shapely.difference(r, shapely.union_all(cut)) if cut else r) if x.length > 3)

    # --- the water's edge
    piers = np.concatenate([hydro.where(lambda p: p['feat_code'] == '2800').g, kind(infra, 'pier').g[shapely.get_type_id(kind(infra, 'pier').g) != 1]]); piers = polygons(shapely.simplify(shapely.union_all(piers, grid_size=.05), .8)); solid = shapely.union_all(main_land, grid_size=.05); piers = polygons(shapely.difference(piers, solid)); piers = piers[shapely.area(piers) > 20]
    edge = shapely.boundary(shapely.union_all(np.concatenate([shapely.get_parts(solid), piers]), grid_size=.05)); edge = lines(shapely.simplify(shapely.intersection(edge, shapely.box(-27000, -26700, 21900, 21000)), .3)); coast = Layer(edge, [None] * len(edge))
    stones = polygons(hydro.where(lambda p: p['feat_code'] != '2800').g); lay(ROCK, stones[shapely.area(stones) < 6000], 1.6, 15); decks = Layer(piers, []); soft_ = Layer(np.concatenate([kind(land, 'sand', 'beach', 'wetland', 'wood', 'scrub', 'forest').g, stones]), []); quay = []
    for l in edge:   # in pieces, so that each can be a wall, or a natural bank
        for q in shapely.get_parts(shapely.GeometryCollection([shapely.LineString(c) for c in np.array_split(shapely.get_coordinates(l), max(1, len(l.coords) // 12))])) if len(l.coords) > 24 else [l]:
            quay.append(q)
    joined = []; c = [shapely.get_coordinates(q) for q in edge]
    for a in c:
        seg = shapely.linestrings(np.stack([a[:-1], a[1:]], 1)); m = shapely.line_interpolate_point(seg, .5, normalized=True); k = np.where(decks.near(m, .3), 2, np.where(soft_.near(m, 9), 1, 0)); at = 0
        for i in range(1, len(k) + 1):
            if i == len(k) or k[i] != k[at]: joined.append((int(k[at]), shapely.LineString(a[at:i + 1]))); at = i
    whole_ = Layer(np.concatenate([polygons(solid), piers]), []); left = whole_.near(shapely.points([(lambda a, b: (a + b) / 2 + .4 * np.array([a[1] - b[1], b[0] - a[0]]) / (np.hypot(*(b - a)) or 1))(*shapely.get_coordinates(l)[:2]) for _, l in joined]), 0); joined = [(k, l if q else shapely.reverse(l)) for (k, l), q in zip(joined, left)]   # land is on the left
    walkable = Layer(np.concatenate([paved.g]), [])
    for k, l in joined:
        if k == 1: continue
        d = np.arange(0, l.length, 6.); 
        if l.length < 6: continue
        out = shapely.line_interpolate_point(l, d + 3); ok = walkable.near(out, 5) | (decks.near(out, 1) & foot.near(out, 9)); at = None
        for i in range(len(d) + 1):
            on = i < len(d) and ok[i]
            if on and at is None: at = d[i]
            if not on and at is not None: fences.append((GUARD, shapely.simplify(shapely.ops.substring(l, at, min(d[i - 1] + 6, l.length)), .2))); at = None
    known = Layer([x for _, x in fences], [])
    groups = {}
    for g, p in zip(parks.g, parks.p):
        if p['feat_code'] == '4980' and p.get('parknum'): groups.setdefault(p['parknum'], []).append((g, p.get('landuse')))
    for num, l in groups.items():
        use_ = max(l, key=lambda t: t[0].area)[1]; k = MESH if use_ in ('Jointly Operated Playground', 'Playground', 'School Yard to Playground', 'Recreation Field/Courts') else IRON if use_ in ('Neighborhood Park', 'Triangle/Plaza', 'Garden', 'Community Park') else STONE if num == 'M010' else None
        if k is None: continue
        u = polygons(shapely.buffer(shapely.union_all(shapely.buffer([x for x, _ in l], 1.5)), -1.9)); fence(k, shapely.get_exterior_ring(u[shapely.area(u) > 250]))
    nets = shapely.union_all(shapely.buffer(np.array([g for g, c in rect if c == '491060'], object), 3.4, join_style='mitre')); known = Layer([x for _, x in fences], []); fence(MESH, shapely.get_exterior_ring(polygons(shapely.simplify(nets, .8))), 2.5)
    squares = Layer(shapely.points([m[1:3] for m in marks if m[0] in (FULL, TENNIS, HANDBALL, VOLLEY)]), []); known_ = squares.near(shapely.centroid([g for _, g in ground]), .4)   # the page lays these courts itself, from their painted lines
    ground = [(k, g) for (k, g), q in zip(ground, known_) if not (q and k == COURT and shapely.area(g) > .93 * shapely.area(shapely.oriented_envelope(g)))]
    gone = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../places/gone.json')   # where fountains, arches and statues stand
    if os.path.exists(gone):
        spots = json.load(open(gone))['trees']; taken = Layer(np.array([shapely.Point(x, y).buffer(max(a, b) + .8, quad_segs=3) for x, y, a, b, _ in spots], object), [None] * len(spots)); hit = taken.near(shapely.points([t[1:3] for t in things]), .5); things = [t for t, q in zip(things, hit) if not q or t[0] not in (BENCH, LAMP, TABLE)]
        fences = [(k, q) for k, g in fences for q in (lines(shapely.difference(g, shapely.union_all(taken.g[taken.tree.query(g, 'intersects')]))) if len(taken.tree.query(g, 'intersects')) else [g])]
        ground = [(k, g) for k, g in ground if k != POOL or not taken.near([shapely.centroid(g)], 0)[0]]; road = Layer(np.concatenate([road.g, taken.g]), list(road.p) + [1] * len(spots))
    ground = clear(ground, road)
    pickle.dump({'ground': [(k, g.wkb) for k, g in ground], 'things': things, 'fences': [(k, g.wkb) for k, g in fences if g.length > .4], 'marks': marks, 'paths': [(k, w, g.wkb) for k, w, g in paths], 'piers': shapely.to_wkb(piers), 'shore': [(k, g.simplify(8 if k == 1 else .9).wkb) for k, g in joined if k < 2]}, open(work + '/lawns.pkl', 'wb'))
    count = lambda l: dict(sorted({k: sum(1 for x in l if x[0] == k) for k in {x[0] for x in l}}.items())); print('ground', count(ground)); print('things', count(things)); print('fences km', {k: round(sum(g.length for q, g in fences if q == k) / 1000) for k in range(8)}); print('marks', count(marks)); print('paths', count(paths), 'piers', len(piers), 'shore', count(joined))


if __name__ == '__main__': import shapely.ops; main(*sys.argv[1:3])
