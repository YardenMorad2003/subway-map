"""Pack school districts and the city's elementary zones for the page.

Run from the app folder, after tools/metro (the map's own land says where water and lakes are left out):
    python3 tools/schools/pack.py <data/schools> site/data
Shapes come in decimetres and leave in metres, both as a first point and then steps.
"""
import json
import re
import sys
from pathlib import Path

from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

STATES = ['NY', 'NJ', 'CT']
FULL = {'NY': 'New York', 'NJ': 'New Jersey', 'CT': 'Connecticut'}
CITIES = ('Jersey City', 'Union City')   # 'City' belongs to these names
ENDINGS = r' (Union Free|Central|Common|City|Town|Township|Borough|Village|Regional|Public)$'

MEASURES = [
    ('better', 'pct', 'Share of the state it beats on tests', 'Tests', 'better_than_pct_of_state'),
    ('graduate', 'pct', 'Finish high school in 4 years', 'Tests', 'graduation_pct'),
    ('spend', 'usd', 'Spending per student in a year', 'Money', 'spending_per_student'),
    ('poor', 'pct', 'Students from low-income homes', 'Students', 'low_income_pct'),
    ('pupils', 'num', 'Students', 'Students', 'students'),
]


def ring(steps, scale):
    """Decode a ring of steps into points in metres."""
    x = y = 0
    out = []
    for dx, dy in zip(steps[::2], steps[1::2]):
        x += dx
        y += dy
        out.append((x * scale, y * scale))
    return out


def shape(polygons, scale):
    """One valid shape from a list of polygons, each a list of rings."""
    made = []
    for rings in polygons:
        rings = [r for r in (ring(r, scale) for r in rings) if len(r) > 3]
        if rings:
            made.append(Polygon(rings[0], rings[1:]).buffer(0))
    return unary_union(made)


def steps(points):
    """The steps between points rounded to whole metres, without repeats or the closing point."""
    out, px, py = [], 0, 0
    for i, (x, y) in enumerate(points[:-1]):
        x, y = round(x), round(y)
        if i and (x, y) == (px, py):
            continue
        out += [x - px, y - py]
        px, py = x, y
    return out


def pack(geometry, least):
    """Polygons of at least `least` square metres, largest first, as steps."""
    parts = geometry.geoms if isinstance(geometry, MultiPolygon) else [geometry] if isinstance(geometry, Polygon) else []
    parts = sorted((p for p in parts if p.area > least), key=lambda p: -p.area)
    packed = [[r for r in (steps(list(q.coords)) for q in [p.exterior, *(h for h in p.interiors if Polygon(h).area > 2500)]) if len(r) > 5] for p in parts]
    return [p for p in packed if p]


def label(name):
    """The name to write on the map: 'Montclair Town School District' becomes 'Montclair'."""
    city = re.match(r'NYC Community School District (\d+)', name)
    if city:
        return f'District {city[1]}'
    name = re.sub(r' \(.*\)$', '', name)
    name = re.sub(r' School District$', '', name)
    return name if name in CITIES else re.sub(ENDINGS, '', name)


def title(name):
    """The name in full, without the 'Union Free' kind of words that only mean something to the state."""
    city = re.match(r'NYC Community School District (\d+)', name)
    return f'School District {city[1]}' if city else name


def school(name):
    """'PS 503 SCHOOL OF DISCOVERY' becomes 'PS 503 School of Discovery'."""
    if not name:
        return None
    small = {'of', 'the', 'and', 'for', 'at', 'in', 'on', 'de', 'la'}
    words = name.split()
    plain = [w.lower() if i and w.lower() in small and not words[i - 1].isdigit() else w if re.match(r'(PS|IS|MS|JHS|HS|PK|II|III|IV|STEM|STEAM|[A-Z]\.)', w) or not w.isupper() else w.capitalize() for i, w in enumerate(words)]
    text = re.sub(r"([-/(.'’])([a-z])(?=[a-z])", lambda m: m[1] + m[2].upper(), ' '.join(plain))
    return re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m[1].upper(), text)


def main(source, target):
    raw = json.loads((source / 'districts.json').read_text())
    zones = json.loads((source / 'nyc_elementary_zones.json').read_text())
    land = unary_union([shape(json.loads((target / f).read_text())['land'], .1) for f in ('base.json', 'wide.json')])

    rows = [dict(zip(raw['fields'], r)) for r in raw['rows']]
    # The page paints later rows over earlier ones: upper grades first, so lower grades cover them where they overlap.
    rows.sort(key=lambda r: (not r['id'].startswith('NYC'), {1: 0, 0: 1, 2: 2}[r['layer']], r['id']))
    districts = []
    for r in rows:
        whole = shape(r['polygons'], .1)
        shapes = pack(whole.intersection(land).simplify(6), 20000)
        if not shapes:
            print('no land:', r['name'])
            continue
        values = [r[field] for *_, field in MEASURES]
        values[2] = values[2] and round(values[2] / 10) * 10
        tests = None if r['reading'] is None and r['math'] is None else [r['reading'], r['math'], r['tested_pct']]
        districts.append([label(r['name']), title(r['name']), STATES.index(r['state']), r['county'], r['layer'], r['grades'], r['year'],
                          round(r['label_x'] / 10), round(r['label_y'] / 10), values, tests, shapes])

    where = dict(zip(zones['fields'], range(len(zones['fields']))))
    packed = [[[[code, school(name) or f'School {code}', *rest] for code, name, *rest in r[where['schools']]], r[where['remarks']], pack(shape(r[where['polygons']], .1).simplify(3), 500)] for r in zones['rows']]
    packed = [z for z in packed if z[2]]
    out = {
        'measures': [dict(key=k, unit=u, title=t, group=g) for k, u, t, g, _ in MEASURES],
        'states': [[FULL[s], raw['state_average'][s]['ela'], raw['state_average'][s]['math'], raw['state_average'][s]['grad']] for s in STATES],
        'city': sum(r['id'].startswith('NYC') for r in rows),
        'districts': districts,
        'zones': packed,
    }
    text = json.dumps(out, separators=(',', ':'), ensure_ascii=False)
    (target / 'schools.json').write_text(text)
    print(len(districts), 'districts,', len(packed), 'zones,', len(text) // 1000, 'kB')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
