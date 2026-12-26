"""Packs census figures and shapes for the People layer into site/data/people.json.

Usage: python3 tools/census/export.py <folder with the census files> site/data/people.json
"""
import json, math, sys

SRC, OUT = sys.argv[1], sys.argv[2]
load = lambda name: json.load(open(f'{SRC}/{name}.json'))
table = lambda d: [dict(zip(d['fields'], r)) for r in d['rows']]
SQ_MILE = 2589988.11

# key, group, title, unit, numerator fields, base field, what the share is of
SHARES = [
    ('kids', 'People', 'Under 18', ['age0_4', 'age5_9', 'age10_14', 'age15_17'], 'pop', 'of people'),
    ('old', 'People', '65 and over', ['age65_74', 'age75_84', 'age85up'], 'pop', 'of people'),
    ('alone', 'People', 'Living alone', ['hh_alone'], 'hh', 'of households'),
    ('families', 'People', 'Homes with children', ['hh_with_under18'], 'hh', 'of households'),
    ('hispanic', 'Background', 'Hispanic or Latino', ['hispanic'], 'pop', 'of people'),
    ('white', 'Background', 'White', ['white_nh'], 'pop', 'of people, not Hispanic'),
    ('black', 'Background', 'Black', ['black_nh'], 'pop', 'of people, not Hispanic'),
    ('asian', 'Background', 'Asian', ['asian_nh'], 'pop', 'of people, not Hispanic'),
    ('abroad', 'Background', 'Born abroad', ['foreign_born'], 'pop', 'of people'),
    ('nonenglish', 'Background', 'Speak another language at home', None, 'pop5up', 'of people 5 and over'),
    ('limited', 'Background', 'Speak English less than very well', ['english_less_than_very_well'], 'pop5up', 'of people 5 and over'),
    ('poor', 'Money and work', 'In poverty', ['poor'], 'pov_base', 'of people'),
    ('degree', 'Money and work', 'With a bachelor’s degree', ['edu_bachelor', 'edu_graduate'], 'pop25up', 'of people 25 and over'),
    ('jobless', 'Money and work', 'Unemployed', ['unemployed'], 'labor_force', 'of people working or looking for work'),
    ('own', 'Homes', 'Owned by who lives there', ['own'], 'homes_occupied', 'of lived-in homes'),
    ('burden', 'Homes', 'Rent takes 30% of income or more', ['burden_30_49pct', 'burden_50pct_up'], None, 'of renting households'),
    ('old_homes', 'Homes', 'Built before 1940', ['built_before_1940'], 'homes', 'of homes'),
    ('transit', 'Getting around', 'Take transit to work', ['go_bus', 'go_subway', 'go_commuter_rail', 'go_light_rail', 'go_ferry'], 'workers', 'of workers'),
    ('drive', 'Getting around', 'Drive to work', ['go_drive_alone', 'go_carpool'], 'workers', 'of workers'),
    ('walkbike', 'Getting around', 'Walk or bike to work', ['go_walk', 'go_bicycle'], 'workers', 'of workers'),
    ('wfh', 'Getting around', 'Work from home', ['work_from_home'], 'workers', 'of workers'),
    ('nocar', 'Getting around', 'No car', ['hh_no_car'], 'hh', 'of households'),
]
FIRST = [('density', 'People', 'People per square mile', 'num'), ('growth', 'People', 'Population change, 2010 to 2020', 'change'), ('age', 'People', 'Median age', 'years')]
MONEY = [('income', 'Money and work', 'Median household income', 'usd')]
RENT = [('rent', 'Homes', 'Median rent', 'usd')]
TIME = [('trip', 'Getting around', 'Average trip to work', 'min')]


def measures():
    share = {}
    for key, group, title, *_, of in SHARES:
        share.setdefault(group, []).append({'key': key, 'group': group, 'title': title, 'unit': 'pct', 'of': of})
    plain = lambda rows: [{'key': k, 'group': g, 'title': t, 'unit': u} for k, g, t, u in rows]
    return plain(FIRST) + share['People'] + share['Background'] + plain(MONEY) + share['Money and work'] + plain(RENT) + share['Homes'] + share['Getting around'] + plain(TIME)


def ratio(r, fields, base):
    """A share in percent and its margin of error, using the Census Bureau's rule for proportions."""
    if any(r.get(f) is None for f in fields) or not base or base < 30:
        return None, None
    p, m = sum(r[f] for f in fields) / base, [r.get('moe_' + f) for f in fields]
    return p, None if any(v is None for v in m) else math.sqrt(sum(v * v for v in m)) / base


def figures(r, area, before=None, after=None, open_ended=()):
    out, moe = {}, {}
    out['density'] = round(r['pop'] / area * SQ_MILE) if area else None
    out['growth'] = round((after / before - 1) * 100, 1) if before and before >= 200 else None
    out['age'] = r['median_age']; moe['age'] = r.get('moe_median_age')
    for key, field, step in (('income', 'median_household_income', 100), ('rent', 'median_rent', 10)):
        v = r[field]; over = field in open_ended or v in (250001, 3501)     # ends in 1: "or more"
        out[key] = None if v is None else (v // 10 * 10 + 1 if over else round(v / step) * step)
        moe[key] = None if over else r.get('moe_' + field)
    t = r.get('mean_travel_minutes') or (r['total_travel_minutes'] / r['workers_traveling'] if r.get('total_travel_minutes') and r['workers_traveling'] else None)
    out['trip'] = t and round(t, 1)
    for key, _, _, fields, base, _ in SHARES:
        total = r['burden_base_raw'] - r['burden_not_computed'] if key == 'burden' else r[base]
        if key == 'nonenglish':
            p = 1 - r['lang_english_only'] / total if total and total >= 30 else None; m = None
        else:
            p, m = ratio(r, fields, total)
        out[key] = p if p is None else round(p * 100, 1); moe[key] = m if m is None else round(m * 100, 1)
    return out, moe


AGES = [('Under 18', SHARES[0][3]), ('18 to 24', ['age18_24']), ('25 to 34', ['age25_34']), ('35 to 44', ['age35_44']), ('45 to 54', ['age45_54']), ('55 to 64', ['age55_64']), ('65 to 74', ['age65_74']), ('75 and over', ['age75_84', 'age85up'])]
RACES = [('Hispanic or Latino', ['hispanic']), ('White', ['white_nh']), ('Black', ['black_nh']), ('Asian', ['asian_nh']), ('Two or more', ['multi_nh']), ('Another group', ['native_nh', 'pacific_nh', 'other_nh'])]
TONGUES = [('English only', ['lang_english_only']), ('Spanish', ['lang_spanish']), ('Chinese', ['lang_chinese']), ('Russian, Polish and other Slavic', ['lang_russian_polish_slavic']), ('Yiddish, German and related', ['lang_german_yiddish_westgermanic']), ('French, Haitian and Cajun', ['lang_french_haitian']), ('Other Indo-European, such as Bengali or Italian', ['lang_other_indo_european']), ('Korean', ['lang_korean']), ('Arabic', ['lang_arabic']), ('Tagalog', ['lang_tagalog']), ('Vietnamese', ['lang_vietnamese']), ('Other Asian and Pacific', ['lang_other_asian_pacific']), ('Other languages', ['lang_other'])]
RIDES = [('Subway', ['go_subway']), ('Bus', ['go_bus']), ('Train or ferry', ['go_commuter_rail', 'go_light_rail', 'go_ferry']), ('Car', ['go_drive_alone', 'go_carpool']), ('Walk', ['go_walk']), ('Bike', ['go_bicycle']), ('Work from home', ['work_from_home']), ('Other', ['go_taxi', 'go_motorcycle', 'go_other'])]
MIXES = [('Age', AGES, 'pop'), ('Race and origin', RACES, 'pop'), ('Language at home', TONGUES, 'pop5up'), ('Getting to work', RIDES, 'workers')]
mix = lambda r: [[round(1000 * sum(r[f] for f in fields) / (r[base] or 1)) for _, fields in parts] for _, parts, base in MIXES]


def metres(ring):
    """Deltas in decimetres to deltas in metres, rounding positions so shared edges stay shared."""
    x = y = 0; pts = []
    for i in range(0, len(ring), 2):
        x += ring[i]; y += ring[i + 1]; q = (round(x / 10), round(y / 10))
        if not pts or q != pts[-1]: pts.append(q)
    if len(pts) > 1 and pts[0] == pts[-1]: pts.pop()
    if len(pts) < 3: return None
    out = [*pts[0]]
    for a, b in zip(pts, pts[1:]): out += [b[0] - a[0], b[1] - a[1]]
    return out


def shapes(polygons):
    out = []
    for poly in polygons:
        rings = [metres(r) for r in poly]
        if rings[0]: out.append([r for r in rings if r])
    return out


def main():
    keys = [m['key'] for m in measures()]; row = lambda d: [d.get(k) for k in keys]
    areas, hoods, change, city, ntas = table(load('areas')), table(load('nta_areas')), load('change'), load('city'), load('ntas')
    tracts = {r['geoid']: r for r in table(load('tracts'))}
    was = {r[0]: dict(zip(change['ntaFields'], r)) for r in change['ntas']}; was_t = {r[0]: dict(zip(change['tractFields'], r)) for r in change['tracts']}
    data = {r['nta']: r for r in table(ntas)}; born = ntas['names']['born']; place = {h['nta']: i for i, h in enumerate(hoods)}
    out = {'measures': measures(), 'mixes': [[title, [n for n, _ in parts]] for title, parts, _ in MIXES], 'born': born, 'hoods': [], 'tracts': [], 'places': []}
    for h in hoods:
        r, live = data[h['nta']], h['kind'] == 'residential'
        f, _ = figures(r, h['land_m2'], was[h['nta']]['pop_2010'], was[h['nta']]['pop_2020'], r['open_ended_medians']) if live else ({}, {})
        out['hoods'].append([h['name'], h['boro'], h['kind'] if not live else 0, r['pop'], round(h['label_x'] / 10), round(h['label_y'] / 10), row(f) if live else None, mix(r) if live else None, r['born_top15'][:6] if live else None, shapes(h['polygons'])])
    for a in areas:
        r, w = tracts[a['geoid']], was_t[a['geoid']]; live = a['kind'] == 'residential' and r['pop'] >= 50
        f, m = figures(r, a['land_m2'], w['pop_2010'], w['pop_2020']) if live else ({}, {})
        out['tracts'].append([place[a['nta']], r['pop'], r.get('moe_pop'), row(f) if live else None, row(m) if live else None, shapes(a['polygons'])])
    land = {b: sum(a['land_m2'] for a in areas if a['boro'] == b) for b in range(1, 6)}; land[0] = sum(land.values())
    for r in table(city):
        b = r['boro']; pick = [w for h in hoods for w in [was[h['nta']]] if not b or h['boro'] == b]
        f, _ = figures(r, land[b], sum(w['pop_2010'] for w in pick), sum(w['pop_2020'] for w in pick))
        out['places'].append([r['name'], r['pop'], row(f), mix(r)])
    json.dump(out, open(OUT, 'w'), separators=(',', ':'), ensure_ascii=False)
    # Checks: parts must add up to the published whole.
    total = sum(r[1] for r in out['tracts']); assert total == out['places'][0][1] == sum(h[3] for h in out['hoods']), total
    for name, pop, f, mixes in out['places']: print(name, pop, dict(zip(keys, f)), [sum(m) for m in mixes])
    live = [h for h in out['hoods'] if h[6]]; print(len(live), 'neighborhoods with figures')
    for i, k in enumerate(keys):
        v = sorted((h[6][i], h[0]) for h in live if h[6][i] is not None); print(f'{k:11} {len(v)}', v[:2], v[len(v) // 2][0], v[-2:])


main()
