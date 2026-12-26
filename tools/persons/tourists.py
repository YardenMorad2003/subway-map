"""Invented tourists, and where they are likely to be on foot.

    python tourists.py <data folder> <site/data/places.json> <site/data/tourists.json>

Published: how many people visit, how many come from abroad, the top countries, how many come on business or stay the
night (2025), hotels, how many visitors some sights get from out of town, and age, income and company of overseas visitors
to the whole United States (2025). Home states and length of stay are from 2007 and 2019, the newest public figures.
Our judgment, not data: which other states and countries, how income and spending spread, how many outings a tourist makes,
the hours they keep, and out-of-town shares where a sight has none. The total is set so that Times Square in the afternoon
has about as many tourists as a 2017 street survey found.
"""
import json
import sys

import numpy as np

data, places_file, out_file = sys.argv[1:4]
rng = np.random.default_rng(65); read = lambda f: json.load(open(f'{data}/{f}'))
visitors, hotels, sights, go = read('tourists/visitors.json'), read('tourists/hotels.json'), read('trips/attractions.json'), json.load(open(places_file))
fact = lambda what: next(f['value'] for f in visitors['facts'] if f['what'] == what and f['year'] == 2025)
COUNT = 4000

# ---- who they are. Each kind of visitor counts once for every day in the city, because that is how often you would meet them.
STATES_NEAR = {'New Jersey': 20, 'Pennsylvania': 24, 'upstate New York': 26, 'Connecticut': 12, 'Massachusetts': 8, 'Maryland': 5, 'Delaware': 3, 'Rhode Island': 2}
STATES = {'upstate New York': 9, 'New Jersey': 5, 'Pennsylvania': 9, 'Connecticut': 4, 'Maryland': 6, 'Massachusetts': 7, 'California': 9, 'Florida': 7, 'Texas': 6, 'Virginia': 5, 'Illinois': 4, 'Ohio': 4, 'North Carolina': 3.5, 'Georgia': 3.5, 'Michigan': 3,
          'Washington, D.C.': 2.5, 'Washington State': 2, 'Colorado': 1.5, 'Tennessee': 1.5, 'Minnesota': 1.3, 'Arizona': 1.3, 'Indiana': 1.2, 'Wisconsin': 1, 'Missouri': 1, 'South Carolina': 1, 'Louisiana': .8, 'Oregon': .8, 'New Hampshire': .7, 'Maine': .5, 'Vermont': .5}
SAY = {'UK': 'the United Kingdom', 'Netherlands': 'the Netherlands'}; skip = {'published', 'source', 'note', 'everyone else (calculated)'}
abroad = {SAY.get(k, k): v for table in ('countries2025', 'countriesForecast2023') for k, v in visitors[table].items() if k not in skip}
others = ['Poland', 'Portugal', 'Denmark', 'Norway', 'Austria', 'Belgium', 'Chile', 'Peru', 'Ecuador', 'the Dominican Republic', 'the Philippines', 'Taiwan', 'Turkey', 'New Zealand', 'South Africa', 'Greece', 'Singapore', 'Finland', 'Czechia', 'Nigeria', 'Costa Rica', 'Panama', 'Jamaica', 'Romania', 'Hungary', 'Egypt', 'Thailand', 'Iceland']
rest = fact('foreign visitors') - sum(abroad.values()); abroad.update({c: min(rest / len(others), 135000) for c in others})
home = list(dict.fromkeys([*STATES, *STATES_NEAR])); names = home + list(abroad)
draw = lambda table: names.index(rng.choice(list(table), p=np.array(list(table.values()), float) / sum(table.values())))
survey = visitors['overseasVisitorsToAllUs2025']['tables']
ages = [(k.split(' ', 1), v) for k, v in survey['age and sex'].items() if k[:4] in ('male', 'fema')]
incomes = [(k, v) for k, v in survey['household income a year'].items() if '$' in k]; number = lambda s: [int(x.replace(',', '')) for x in s.replace('$', ' ').replace('-', ' ').split() if x.replace(',', '').isdigit()]


def band(low, high): return int(rng.integers(low, high + 1))


def tourist():
    day, night, foreign = fact('US day visitors') * 1, fact('US overnight visitors') * 2.8, fact('foreign visitors') * 5
    kind = rng.choice(3, p=np.array([day, night, foreign]) / (day + night + foreign)); why = rng.choice(3, p=[[.68, .1, .22], [.53, .21, .26], [.59, .18, .23]][kind])
    (sex, years), _ = ages[rng.choice(len(ages), p=np.array([a[1] for a in ages]) / sum(a[1] for a in ages))]; low, *high = [int(w) for w in years.split() if w.isdigit()]; age = band(low, high[0] if high else 79)
    if kind == 2:
        nights = int(np.clip(round(rng.lognormal(1.75, .5)), 2, 21)); party = 1 if why == 1 else int(rng.choice([1, 2, 3, 4, 5], p=[.42, .4, .08, .08, .02])); k = rng.choice(len(incomes), p=np.array([v for _, v in incomes]) / sum(v for _, v in incomes)); edge = number(incomes[k][0])
        income = band(8, 19) if 'Under' in incomes[k][0] else band(300, 420) if 'More' in incomes[k][0] else band(edge[0] // 1000, edge[1] // 1000)
    else:
        nights = 0 if kind == 0 else int(rng.choice([1, 2, 3, 4, 5, 6, 7], p=[.27, .32, .2, .1, .05, .03, .03])); party = (1 if rng.random() < .75 else 2) if why == 1 else int(rng.choice([1, 2, 3, 4, 5, 6], p=[.2, .37, .15, .17, .07, .04])); income = int(np.clip(round(rng.lognormal(np.log(105), .62)), 15, 420))
    if why == 1: age = max(age, int(rng.integers(24, 40)))
    if age < 23: income = min(income, 180)
    kids = int(party > 2 and 27 < age < 60 and rng.random() < .65); stay = 0 if why == 1 else 1 if why == 2 and rng.random() < .72 else 2 if rng.random() < .04 else 0
    spend = (110 if kind == 0 else 310 if kind == 1 else 350) * (income / 90) ** .3 * (.6 if stay == 1 else 1.1) * rng.lognormal(0, .25)
    return dict(woman=int(sex == 'female'), age=age, why=int(why), nights=nights, stay=stay, party=party, kids=kids, income=income, spend=int(round(spend, -1))), draw(STATES_NEAR if kind == 0 else STATES if kind == 1 else abroad)


people = {k: [] for k in ('from', 'woman', 'age', 'why', 'nights', 'stay', 'party', 'kids', 'income', 'spend')}
for _ in range(COUNT):
    p, where = tourist(); people['from'].append(where)
    for k, v in p.items(): people[k].append(v)

# ---- where they go: visits on an average day
KINDS = ['hotel', 'sight', 'shop', 'eat', 'show', 'host']
BUSINESS = [1, .12, .3, .7, .25, .02]   # how likely someone on business is to be there, against someone on vacation
shape = lambda *hours: [dict(hours).get(h, 0) for h in range(24)]
CLOCK = {'hotel': [[2, 1, .5, .3, .3, .7, 2, 5, 8, 9, 8, 6, 5, 4, 4, 5, 6, 7, 8, 7, 6, 6, 5, 3.5]] * 2, 'sight': [[0, 0, 0, 0, 0, 0, .3, 1, 3, 7, 11, 12, 11, 11, 12, 11, 9, 6, 4, 3, 2.5, 2, 1, .3]] * 2,
         'show': [shape((13, 1.5), (14, 1.5), (16, 1), (17, 1), (18, 5), (19, 9), (20, 2), (21, 5), (22, 7), (23, 1)), shape((13, 6), (14, 4), (16, 5), (17, 3), (18, 5), (19, 8), (20, 2), (21, 4), (22, 6), (23, 1))]}
u = {w: i for i, w in enumerate(go['why'])}
for kind, why in (('shop', 'shop'), ('eat', 'eat'), ('host', 'social')): CLOCK[kind] = [go['hours'][d][u[why]] for d in (0, 1)]
clocks = [[(np.array(c) / sum(c)).round(4).tolist() for c in CLOCK[k]] for k in KINDS]

T = np.array(go['points'][:len(go['points']) - len(go['named'])], float); all_trips = np.array(go['foot'], float)[:len(T)] + np.array(go['ride'])[:len(T)] + np.array(go['car'])[:len(T)]
per_day = (fact('US day visitors') + fact('US overnight visitors') * 2.8 + fact('foreign visitors') * 5) / 365
points, label = [], []
def add(x, y, visits, kind, name=None, foreign=.4):
    if name and name not in label: label.append(name)
    points.append([round(x), round(y), round(visits), KINDS.index(kind), label.index(name) if name else -1, foreign])


ROOMS = sum(r[6] for r in hotels['rows'] if r[6]); guests = visitors['hotels']['activeRooms2025'] * visitors['hotels']['averageOccupancy2025'] * 1.9; cells = {}
for r in hotels['rows']:
    if r[6]: c = cells.setdefault((r[2] // 2500, r[3] // 2500), [0, 0, 0]); c[0] += r[2] / 10 * r[6]; c[1] += r[3] / 10 * r[6]; c[2] += r[6]
spots = np.array([(x / n, y / n, n / ROOMS * guests) for x, y, n in cells.values()])
for x, y, n in spots: add(x, y, n * 1.6, 'hotel')

# Out-of-town share of visitors and foreign share among those; the published ones are in data/tourists/landmark_shares.json.
FROM_AWAY = {'The Met Fifth Avenue': (.38, .4), 'MoMA': (.73, .7), 'Guggenheim Museum': (.8, .71), 'Whitney Museum': (.7, .5), 'Brooklyn Museum': (.15, .4), 'Broadway theaters': (.62, .32), 'Empire State Building Observatory': (.85, .7), '9/11 Memorial': (.8, .6)}
GUESS = {'museum': .45, 'memorial': .7, 'monument': .75, 'viewpoint': .8, 'zoo': .2, 'garden': .2, 'park': .15, 'theater': .3, 'stadium': .2, 'arena': .2}
TITLE = {'The Met Fifth Avenue': 'the Met', 'The Met Cloisters': 'the Met Cloisters', 'American Museum of Natural History': 'the American Museum of Natural History', 'Whitney Museum': 'the Whitney Museum', 'Guggenheim Museum': 'the Guggenheim Museum', 'Frick Collection': 'the Frick Collection',
         'Brooklyn Museum': 'the Brooklyn Museum', '9/11 Memorial': 'the 9/11 Memorial', 'Castle Clinton (the Battery)': 'the Battery or the Statue of Liberty', 'Stonewall National Monument': 'the Stonewall National Monument', 'Empire State Building Observatory': 'the Empire State Building',
         'Bronx Zoo': 'the Bronx Zoo', 'Queens Zoo': 'the Queens Zoo', 'New York Botanical Garden': 'the New York Botanical Garden', 'Brooklyn Botanic Garden': 'the Brooklyn Botanic Garden', 'High Line': 'the High Line', 'Broadway theaters': 'a Broadway theater', 'SUMMIT One Vanderbilt': 'the Summit viewpoint'}
seen = 0
for r in sights['rows']:
    if not r['visitorsPerYear'] or r['kind'] not in GUESS or r['name'] in ('9/11 Museum', 'Statue of Liberty and Ellis Island', 'Central Park', 'Governors Island', 'Riverbank State Park', 'Radio City Christmas Spectacular'): continue
    share, foreign = FROM_AWAY.get(r['name'], (.6 if r['name'] == 'High Line' else GUESS[r['kind']], .4)); n = r['visitorsPerYear'] / 365 * share; seen += n
    add(r['x'] / 10, r['y'] / 10, n, 'show' if r['kind'] in ('theater', 'stadium', 'arena') else 'sight', TITLE.get(r['name'], r['name']), foreign)
at = lambda la, lo: ((lo + 73.95) * 84478, (la - 40.73) * 111049)
def strip(a, b, count, visits, name, foreign=.4):
    for t in np.linspace(0, 1, count): add(*(np.array(at(*a)) * (1 - t) + np.array(at(*b)) * t), visits / count, 'sight', name, foreign)
strip((40.7553, -73.9869), (40.7590, -73.9847), 3, 80000, 'Times Square', .34)   # share: 2017 street survey
for a, b in (((40.7681, -73.9819), (40.7850, -73.9697)), ((40.7644, -73.9730), (40.7800, -73.9620))): strip(a, b, 4, 42e6 * .25 / 365 / 2, 'Central Park')   # out-of-town share: 2011 survey
for spot in ((40.7127, -74.0050), (40.7003, -73.9905)): add(*at(*spot), 9000, 'sight', 'the Brooklyn Bridge')   # weekend count in 2024; the split is our guess

left = max(per_day * 4.2 - seen - 80000 - guests * 1.6, per_day); D = np.hypot(T[:, None, 0] - spots[None, :, 0], T[:, None, 1] - spots[None, :, 1]); close = np.exp(-D / 700) @ spots[:, 2]
for kind, part in (('eat', .5), ('shop', .3)):
    w = all_trips[:, u[kind]] ** .9 * close ** .8; w *= left * part / w.sum()
    for (x, y), n in zip(T, w):
        if n >= 25: add(x, y, n, kind)
w = all_trips[:, u['social']]; w = w / w.sum() * left * .2
for (x, y), n in zip(T, w): add(x, y, n, 'host')
json.dump({'about': 'Invented tourists and where they are likely to be. Estimates; see tools/persons/tourists.py.', 'places': names, 'abroad': len(home), 'people': people, 'kinds': KINDS, 'business': BUSINESS, 'clocks': clocks, 'names': label, 'points': points}, open(out_file, 'w'), separators=(',', ':'), ensure_ascii=False)
A = {k: np.array(v) for k, v in people.items()}; f = A['from'] >= len(home)
print(f'{len(open(out_file).read()) // 1024} KB, {len(points)} spots, {per_day:,.0f} tourists a day, {sum(p[2] for p in points):,.0f} visits: ' + ', '.join(f'{k} {sum(p[2] for p in points if p[3] == i):,}' for i, k in enumerate(KINDS)))
print(f'foreign {f.mean():.0%}, business {(A["why"] == 1).mean():.0%}; age {A["age"].mean():.0f}; nights US {A["nights"][~f].mean():.1f}, foreign {A["nights"][f].mean():.1f}; median income US {np.median(A["income"][~f])}k, foreign {np.median(A["income"][f])}k; spending a day US {A["spend"][~f].mean():.0f}, foreign {A["spend"][f].mean():.0f}')
