"""Packs election results for the Elections layer into site/data/votes.json.

Usage: python3 tools/votes/export.py <data/elections> <data/census> site/data/votes.json

The Board of Elections counts by election district, and those change from year to year. So that every election can
be shown on the same areas as the census figures, each district's votes are shared out among the census tracts it
overlaps, by area, leaving out parks, cemeteries and airports where it can. Tracts add up to neighborhoods. A tract with fewer than ten votes in a contest gets no figure.
Needs shapely.
"""
import csv, gzip, json, re, sys, collections
from shapely.geometry import shape, Polygon
from shapely.strtree import STRtree
from shapely.ops import unary_union

SRC, CENSUS, OUT = sys.argv[1:4]
KX, KY, LON0, LAT0 = 84478, 111049, -73.95, 40.73      # as in tools/build_network.py
FEWEST, MOST = 10, 4                                   # votes a tract needs to get a figure; candidates named on a card

# key, group, title, election, office (plain contests) or the ranked-choice contest, what the title of the card says
RACES = [
    ('mayor25', 'Mayor', 'Mayor, November 2025', '2025-11-04-general', 'Mayor'),
    ('mayor25p', 'Mayor', 'Democratic primary for mayor, June 2025 (final round)', '2025-06-24-primary', 'rcv:DEM-Mayor-Citywide'),
    ('mayor21', 'Mayor', 'Mayor, November 2021', '2021-11-02-general', 'Mayor'),
    ('mayor21p', 'Mayor', 'Democratic primary for mayor, June 2021 (final round)', '2021-06-22-primary', 'rcv:DEM-Mayor-Citywide'),
    ('mayor17', 'Mayor', 'Mayor, November 2017', '2017-11-07-general', 'Mayor'),
    ('pres24', 'President', 'President, November 2024', '2024-11-05-general', 'President/Vice President'),
    ('pres20', 'President', 'President, November 2020', '2020-11-03-general', 'President/Vice President'),
    ('pres16', 'President', 'President, November 2016', '2016-11-08-general', 'President/Vice President'),
    ('gov26', 'Governor', 'Governor, November 2026', '2026-11-03-general', 'Governor/Lieutenant Governor'),
    ('gov22', 'Governor', 'Governor, November 2022', '2022-11-08-general', 'Governor/Lieutenant Governor'),
    ('gov18', 'Governor', 'Governor, November 2018', '2018-11-06-general', 'Governor/Lieutenant Governor'),
    ('gov14', 'Governor', 'Governor, November 2014', '2014-11-04-general', 'Governor/Lieutenant Governor'),
]
# key, title, election, its name in the turnout file
TURNOUT = [
    ('turn25', 'Turnout, mayor’s election of November 2025', '2025-11-04-general', '2025 General'),
    ('turn25p', 'Turnout, primaries of June 2025', '2025-06-24-primary', '2025 City Primary'),
    ('turn24', 'Turnout, presidential election of November 2024', '2024-11-05-general', '2024 General'),
    ('turn22', 'Turnout, governor’s election of November 2022', '2022-11-08-general', '2022 General'),
    ('turn21', 'Turnout, mayor’s election of November 2021', '2021-11-02-general', '2021 General'),
]
SHORT = {'Bill de Blasio': 'de Blasio'}


def rings(poly):
    out = []
    for r in poly:
        x = y = 0; pts = []
        for i in range(0, len(r), 2):
            x += r[i]; y += r[i + 1]; pts.append((x / 10, y / 10))
        out.append(pts)
    return out


def tracts():
    a = json.load(open(f'{CENSUS}/areas.json')); n = json.load(open(f'{CENSUS}/nta_areas.json'))
    hood = {r[0]: i for i, r in enumerate(n['rows'])}; f = a['fields']; P, NTA, BORO = f.index('polygons'), f.index('nta'), f.index('boro')
    shapes = []
    for r in a['rows']:
        parts = []
        for poly in r[P]:
            rr = rings(poly)
            if len(rr[0]) >= 3: parts.append(Polygon(rr[0], [h for h in rr[1:] if len(h) >= 3]).buffer(0))
        shapes.append(unary_union(parts) if parts else Polygon())
    return shapes, [hood[r[NTA]] for r in a['rows']], [r[BORO] for r in n['rows']], [r[f.index('kind')] == 'residential' for r in a['rows']]


def flat(g):
    """A district's shape in the map's metres."""
    def ring(r): return [((x - LON0) * KX, (y - LAT0) * KY) for x, y in r]
    polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    return unary_union([Polygon(ring(p[0]), [ring(h) for h in p[1:]]).buffer(0) for p in polys])


SHARES = {}
def shares(borders, tree, shapes, lived):
    """For each district of one set of borders: the tracts it lies in, and how much of it."""
    if borders in SHARES: return SHARES[borders]
    out = {}
    for f in json.load(open(f'{SRC}/{borders}'))['features']:
        g = flat(f['geometry']); parts = []
        for i in tree.query(g):
            a = shapes[i].intersection(g).area
            if a > 1: parts.append((int(i), a))
        if any(lived[i] for i, _ in parts): parts = [v for v in parts if lived[v[0]]]     # people don't live in parks, cemeteries and airports
        total = sum(a for _, a in parts)
        if total: out[(f['properties']['ad'], f['properties']['ed'])] = [(i, a / total) for i, a in parts]
    SHARES[borders] = out; return out


def name(full):
    return re.sub(r'\s+', ' ', full.split(' / ')[0]).strip()


def short(full):
    n = name(full); return SHORT.get(n) or re.sub(r',? (Jr\.?|Sr\.?|II|III)$', '', n).split(' ')[-1]


def main():
    shapes, hood_of, boro_of, lived = tracts(); tree = STRtree(shapes); T, H = len(shapes), len(boro_of)
    elections = {e['id']: e for e in json.load(open(f'{SRC}/elections.json'))}
    contests = list(csv.DictReader(open(f'{SRC}/contests.csv', encoding='utf8')))
    out = {'measures': [], 'hoods': [[] for _ in range(H)], 'tracts': [[] for _ in range(T)], 'places': [[] for _ in range(6)], 'counts': []}

    def spread(eid, rows):
        """rows: (ad, ed, column, votes) -> votes per tract and column."""
        w = shares(elections[eid]['borders'], tree, shapes, lived); by = collections.defaultdict(lambda: collections.Counter()); lost = 0
        for ad, ed, k, v in rows:
            parts = w.get((ad, ed))
            if not parts: lost += v; continue
            for i, s in parts: by[i][k] += v * s
        return by, lost

    def add(m, by, cols, value):
        """One measure: a figure and the counts behind it for every tract, neighborhood, borough and the city."""
        t = [[by[i][k] for k in cols] if i in by else None for i in range(T)]
        h = [None] * H; p = [None] * 6
        def plus(a, b): return b[:] if a is None else [x + y for x, y in zip(a, b)]
        for i, c in enumerate(t):
            if c is None: continue
            h[hood_of[i]] = plus(h[hood_of[i]], c)
        for i, c in enumerate(h):
            if c is None: continue
            p[boro_of[i]] = plus(p[boro_of[i]], c); p[0] = plus(p[0], c)
        ok = lambda c: c is not None and sum(c[:m['base']]) >= FEWEST
        whole = lambda c: [round(x) for x in c] if ok(c) else None
        for rows, cs in ((out['tracts'], t), (out['hoods'], h), (out['places'], p)):
            for r, c in zip(rows, cs): r.append(value(c) if ok(c) else None)
        out['counts'].append([[whole(c) for c in h], [whole(c) for c in t], [whole(c) for c in p]])
        out['measures'].append({k: v for k, v in m.items() if k != 'base'})
        return p[0]

    for key, group, title, eid, what in RACES:
        rows = []; total = collections.Counter()
        if what.startswith('rcv:'):
            for r in csv.DictReader(gzip.open(f'{SRC}/ranked_choice/{eid}.csv.gz', 'rt', encoding='utf8')):
                if r['contest'] == what[4:] and r['round'] == 'final' and r['ed'] != 'small':
                    rows.append((int(r['ad']), int(r['ed']), r['choice'], int(r['votes'])))
                    if r['choice'] != '_exhausted': total[r['choice']] += int(r['votes'])
        else:
            cid = next(c['contest'] for c in contests if c['election'] == eid and c['office'] == what and c['boroughs'].count('|') == 4)
            for r in csv.DictReader(gzip.open(f'{SRC}/results/{eid}.csv.gz', 'rt', encoding='utf8')):
                if r['contest'] == cid and r['choice'] != '_ballots' and r['ed'] != 'small':
                    c = 'Write-ins' if r['choice'] == 'Scattered' else r['choice']
                    rows.append((int(r['ad']), int(r['ed']), c, int(r['votes']))); total[c] += int(r['votes'])
        order = [c for c, _ in total.most_common() if c != 'Write-ins'][:MOST]; ranked = what.startswith('rcv:')
        cols = order + ['others'] + (['_exhausted'] if ranked else [])
        rows = [(ad, ed, k if k in cols else 'others', v) for ad, ed, k, v in rows]
        by, lost = spread(eid, rows); n = len(order) + 1
        lead = lambda c: round((c[0] - c[1]) / sum(c[:n]) * 100, 1)
        m = {'key': 'v_' + key, 'group': group, 'title': title, 'unit': 'lead', 'pair': [short(order[1]), short(order[0])], 'names': [name(c) for c in order], 'ranked': ranked, 'base': n}
        city = add(m, by, cols, lead)
        print(key, [(short(c), round(v)) for c, v in zip(order, city)], 'official', [total[c] for c in order], 'not placed', lost)

    turn = collections.defaultdict(list)
    for r in csv.DictReader(gzip.open(f'{SRC}/turnout/turnout_by_election_district_2017_2025.csv.gz', 'rt')):
        turn[r['election']].append(r)
    for key, title, eid, label in TURNOUT:
        rows = []
        for r in turn[label]:
            num = lambda x: int(x) if x.isdigit() else 0; v, d = num(r['voted']), num(r['registered_did_not_vote'])
            rows += [(int(r['ad']), int(r['ed']), 'voted', v), (int(r['ad']), int(r['ed']), 'all', v + d)]
        by, lost = spread(eid, rows)
        m = {'key': 'v_' + key, 'group': 'Turnout', 'title': title, 'unit': 'pct', 'turnout': True, 'base': 2}
        # the base that decides whether an area gets a figure is the number of registered voters
        city = add({**m, 'base': 2}, {i: collections.Counter({'all': c['all'], 'voted': c['voted']}) for i, c in by.items()}, ['all', 'voted'], lambda c: round(c[1] / c[0] * 100, 1) if c[0] else None)
        print(key, round(city[1]), 'of', round(city[0]), 'not placed', lost)
    json.dump(out, open(OUT, 'w'), separators=(',', ':'), ensure_ascii=False)


main()
