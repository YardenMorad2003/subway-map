"""Packs New York City's public schools for the page.   public.py <data/schools> site/data

One row each, largest first. `fields` names the figures in a row's last part, and `typical` holds the city's middle school for each.
A 95 in the low-income share means above 95, and a 5 below 5: the city hides the exact figure.
"""
import json
import sys
from pathlib import Path

LAT0, LON0, KX, KY = 40.73, -73.95, 84478, 111049   # the map's middle, and metres in a degree there
BOROUGHS = dict(M='Manhattan', X='The Bronx', K='Brooklyn', Q='Queens', R='Staten Island')
LEVELS = {'Junior High-Intermediate-Middle': 'Middle school', 'Secondary School': 'Middle and high school', 'K-12 all grades': 'All grades', 'District Pre-K Center': 'Pre-K center',
          'Elementary': 'Elementary school', 'Early Childhood': 'Early childhood school', 'K-8': 'Elementary and middle school', 'Ungraded': None}

# Figures the page can colour the schools by: key, unit, title, field.
MEASURES = [
    ('beats', 'pct', 'City schools it beats on tests', 'tests_beats_pct_of_schools'),
    ('finish', 'pct', 'Finish high school in 4 years', 'grad_4yr_2025_pct'),
    ('low', 'pct', 'Students from low-income homes', 'poverty_pct'),
    ('absent', 'pct', 'Students who are often absent', 'often_absent_pct'),
    ('full', 'pct', 'How full the school is', 'full_pct'),
    ('size', 'num', 'Students', 'students'),
]
MORE = ['ela_2025_pct', 'ela_2025_similar_schools_pct', 'math_2025_pct', 'math_2025_similar_schools_pct', 'ela_2026_pct', 'math_2026_pct', 'grad_4yr_similar_schools_pct', 'grad_6yr_pct',
        'advanced_diploma_pct', 'after_school_6mo_pct', 'sat_average', 'students_change_4_years_pct', 'disabilities_pct', 'english_learners_pct', 'class_size', 'students_per_teacher',
        'specialized_test_takers', 'specialized_offers', 'asian_pct', 'black_pct', 'hispanic_pct', 'white_pct', 'multiracial_pct', 'native_pct']
FIELDS = [field for *_, field in MEASURES] + MORE


def name(text):
    """'Urban Assembly Academy, The' becomes 'The Urban Assembly Academy', and 'P.S. 184m' 'P.S. 184M'."""
    text = 'The ' + text[:-5] if text.endswith(', The') else text
    return ' '.join(w[:-1] + w[-1].upper() if len(w) > 2 and w[:-1].isdigit() and w[-1].islower() else w for w in text.split())


def values(row):
    """A school that uses 0% of its space has no space of its own on record."""
    return [None if field == 'full_pct' and row[field] == 0 else row[field] for field in FIELDS]


def main(source, target):
    raw = json.loads((source / 'public_schools.json').read_text())
    rows = sorted((dict(zip(raw['fields'], r)) for r in raw['rows']), key=lambda r: -(r['students'] or 0))
    packed = [[r['id'], name(r['name']), round((r['lon'] - LON0) * KX), round((r['lat'] - LAT0) * KY), BOROUGHS[r['building'][0]] if r['building'][0] in BOROUGHS else BOROUGHS[r['id'][2]],
               int(r['run_by'] == 'charter'), r['program'], LEVELS.get(r['level'], r['level']), r['grades'] or None, r['district'], r['address'], values(r)] for r in rows]
    out = {'measures': [dict(key=k, unit=u, title=t, group='City public schools', spot='public') for k, u, t, _ in MEASURES], 'fields': FIELDS,
           'typical': [raw['typical_school'].get(f) for f in FIELDS], 'schools': packed}
    text = json.dumps(out, separators=(',', ':'), ensure_ascii=False)
    (target / 'public_schools.json').write_text(text)
    print(len(packed), 'public schools,', len(text) // 1000, 'kB')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
