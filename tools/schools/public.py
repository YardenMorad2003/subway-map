"""Packs New York City's public schools for the page.   public.py <data/schools> site/data

One row each, largest first. `fields` names the figures in a row's last part, and `typical` holds the city's middle school for each.
A 95 in the low-income share means above 95, and a 5 below 5: the city hides the exact figure.
"""
import json
import sys
from pathlib import Path

from pack import HUNTER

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
    ('shsat', 'pct', 'Eighth graders who took the SHSAT', 'shsat_took_pct'),
    ('offers', 'pct', 'Eighth graders offered an SHSAT school', 'shsat_offered_pct'),
    ('score', 'num', 'Lowest SHSAT score that got an offer', 'shsat_lowest_score'),
]
MORE = ['ela_2025_pct', 'ela_2025_similar_schools_pct', 'math_2025_pct', 'math_2025_similar_schools_pct', 'ela_2026_pct', 'math_2026_pct', 'grad_4yr_similar_schools_pct', 'grad_6yr_pct',
        'advanced_diploma_pct', 'after_school_6mo_pct', 'sat_average', 'students_change_4_years_pct', 'disabilities_pct', 'english_learners_pct', 'class_size', 'students_per_teacher',
        'specialized_test_takers', 'specialized_offers', 'specialized_offers_2025', 'specialized_discovery_offers', 'eighth_graders_applying_to_high_school', 'shsat_offers_given', 'shsat_lowest_score_10th_grade', 'asian_pct', 'black_pct', 'hispanic_pct', 'white_pct', 'multiracial_pct', 'native_pct']
FIELDS = [field for *_, field in MEASURES] + MORE

# Schools that choose students by a test, for fall 2027: kind, short name for the map, and what the test is.
# Sources: the city's "Schools Using Assessments for Fall 2027 Admissions" and its page on the specialized high schools (schools.nyc.gov/AssessmentHS and /SHS),
# hunterschools.org/admissions and bhsec.bard.edu. Schools that only ask for an essay, a video or an interview are left out. Check the list every fall.
SHSAT = 'You need the Specialized High Schools Admissions Test, or SHSAT. Eighth graders take it in the fall, and some ninth graders do too. Eight city high schools choose students by it.'
BARD = 'Bard gives its own math and writing test, then interviews some students. One test counts for all four Bard high schools in the city.'
TESTS = {
    '02M475': ('shsat', 'Stuyvesant', SHSAT),
    '10X445': ('shsat', 'Bronx Science', SHSAT),
    '13K430': ('shsat', 'Brooklyn Tech', SHSAT),
    '31R605': ('shsat', 'Staten Island Tech', SHSAT),
    '28Q687': ('shsat', 'Queens Sciences', SHSAT),
    '14K449': ('shsat', 'Brooklyn Latin', SHSAT),
    '10X696': ('shsat', 'American Studies', SHSAT),
    '05M692': ('shsat', 'Math, Science & Engineering', SHSAT),
    '03M485': ('audition', 'LaGuardia', 'This is the one specialized high school that doesn’t use the SHSAT. Students audition or show a portfolio of their art instead.'),
    'HUNTER': ('own', 'Hunter', 'Hunter has its own entrance exam, for starting high school in 7th grade. Sixth graders can take it if their earlier test scores are high enough. The elementary school chooses its students separately, before kindergarten.'),
    '01M696': ('own', 'Bard Manhattan', BARD),
    '24Q299': ('own', 'Bard Queens', BARD),
    '12X641': ('own', 'Bard Bronx', BARD),
    '19K965': ('own', 'Bard Brooklyn', BARD),
    '17K590': ('own', 'Medgar Evers Prep', 'To start 9th grade, students take the school’s own math test, write an essay and have an interview.'),
    '17K543': ('own', 'STAR', 'To start 9th grade, students take the school’s own English and math tests and have an interview.'),
    '22K555': ('own', 'Brooklyn College Academy', 'To start 9th grade, students take an assessment at the school.'),
    '29Q427': ('own', 'HBCU Prep', 'To start 9th grade, students take a math test, do a reading and writing task, and have an interview.'),
}


def name(text):
    """'Urban Assembly Academy, The' becomes 'The Urban Assembly Academy', and 'P.S. 184m' 'P.S. 184M'."""
    text = 'The ' + text[:-5] if text.endswith(', The') else text
    return ' '.join(w[:-1] + w[-1].upper() if len(w) > 2 and w[:-1].isdigit() and w[-1].islower() else w for w in text.split())


def exam(row, high):
    """Adds the SHSAT figures worked out here: shares of the eighth graders, left blank where the city hides a small number as '0 to 5'."""
    pupils = row['eighth_graders_applying_to_high_school']
    for field, count in (('shsat_took_pct', row['specialized_test_takers']), ('shsat_offered_pct', row['specialized_offers'])):
        row[field] = round(100 * count / pupils, 1) if isinstance(count, int) and isinstance(pupils, int) else None
    row['shsat_lowest_score_10th_grade'] = high.get(row['id'], {}).get('lowest_score_10th_grade')
    return row


def hunter(source, fields):
    """Hunter College's school is public, but the city university runs it, so it comes from the state's list with little more than its size."""
    raw = json.loads((source / 'private_schools.json').read_text())
    row = next(r for r in (dict(zip(raw['fields'], r)) for r in raw['rows']) if r['id'] == HUNTER)
    return {**dict.fromkeys(fields), 'id': 'HUNTER', 'name': row['name'], 'lon': row['lon'], 'lat': row['lat'], 'building': 'M', 'run_by': 'university', 'program': 'University',
            'level': 'All grades', 'grades': 'K to 12', 'address': '71 East 94th Street', 'students': row['students']}


def main(source, target):
    raw = json.loads((source / 'public_schools.json').read_text())
    rows = sorted([*(dict(zip(raw['fields'], r)) for r in raw['rows']), hunter(source, raw['fields'])], key=lambda r: -(r['students'] or 0))
    high, city = raw['specialized_high_schools']['schools'], raw['specialized_high_schools']['citywide']
    packed = [[r['id'], name(r['name']), round((r['lon'] - LON0) * KX), round((r['lat'] - LAT0) * KY), BOROUGHS[r['building'][0]] if r['building'][0] in BOROUGHS else BOROUGHS[r['id'][2]],
               int(r['run_by'] == 'charter'), r['program'], LEVELS.get(r['level'], r['level']), r['grades'] or None, r['district'], r['address'], [exam(r, high)[f] for f in FIELDS]] for r in rows]
    out = {'measures': [dict(key=k, unit=u, title=t, group='City public schools', spot='public') for k, u, t, _ in MEASURES], 'fields': FIELDS,
           'typical': [raw['typical_school'].get(f) for f in FIELDS], 'tests': TESTS, 'shsat': [city['test_takers'], city['offers']], 'schools': packed}
    text = json.dumps(out, separators=(',', ':'), ensure_ascii=False)
    (target / 'public_schools.json').write_text(text)
    print(len(packed), 'public schools,', len(text) // 1000, 'kB')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
