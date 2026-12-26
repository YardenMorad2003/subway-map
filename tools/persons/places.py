"""Where people go besides work, and where visitors to each part of the city come from.

    python places.py <data folder> <persons.json> <site/data/places.json>

Attractions come from the tax lots (shops, restaurants, museums, theaters, parks and so on) and published attendance.
Visitors' home areas come from the MTA's estimated trips between stations on weekend mornings, when most riders are
setting out from home. Homes near a station are found from the census tracts around it.
"""
import json
import sys

import numpy as np
import pandas as pd

data, persons_file, out_file = sys.argv[1:4]
persons = json.load(open(persons_file)); homes = persons['homes']; areas = sum(1 for h in homes if h[1])
T = np.array([t[:4] for t in persons['tracts']], float); jobs = np.array([sum(t[4:]) for t in persons['tracts']], float)
stations = json.load(open(f'{data}/stats/stations.json'))['stations']
S = np.array([[(s['lon'] + 73.95) * 84478, (s['lat'] - 40.73) * 111049] for s in stations]); place = {s['id']: i for i, s in enumerate(stations)}

# ---- each station's riders by home area: people living within a walk of it
near = np.exp(-((np.hypot(S[:, None, 0] - T[None, :, 0], S[:, None, 1] - T[None, :, 1]) / 700) ** 2))
near[near < 1e-3] = 0
lives, works = near * T[:, 3], near @ jobs
living = np.zeros((len(S), areas))
for a in range(areas):
    living[:, a] = lives[:, T[:, 2] == a].sum(1)
people = living.sum(1); fromhome = people / (people + works + 1); living /= np.maximum(people[:, None], 1)

od = pd.read_csv(f'{data}/stats/od.csv.gz', dtype={'origin': str, 'destination': str})
od = od[(od.dow > 4) & od.hour.between(9, 13)]
od = od[od.origin.isin(place) & od.destination.isin(place)]
o, d, n = od.origin.map(place).to_numpy(), od.destination.map(place).to_numpy(), od.riders.to_numpy(float)
arrive = np.zeros((len(S), len(S))); np.add.at(arrive, (d, o), n * fromhome[o])
source = arrive @ living

# ---- how often people go out (city travel survey, 2024), for seven reasons
WHY = ['shop', 'eat', 'outdoors', 'social', 'culture', 'community', 'errand']
ROWS = {'shop': ['shopping'], 'eat': ['eating out'], 'outdoors': ['> exercise or outdoors'], 'social': ['> social visit'], 'culture': ['> leisure or culture'], 'community': ['> religious, civic or volunteer'], 'errand': ['errands', 'other']}
HOURS = {'shop': 'shopping', 'eat': 'eating out', 'outdoors': 'exercise or outdoors', 'social': 'social visit', 'culture': 'leisure or culture', 'community': 'religious, civic or volunteer', 'errand': 'errands or appointments'}
survey = {tuple(r[:5]): (r[5], r[6]) for r in json.load(open(f'{data}/trips/rates.json'))['rows']}


def rate(group, value, days, mode, why):
    cells = [survey[group, value, days, mode, p] for p in ROWS[why]]; return sum(c[0] for c in cells), sum(c[1] ** 2 for c in cells) ** .5


def ratios(group, values):
    """How much more or less often each group goes out than average. Differences the survey can't tell from chance are shrunk."""
    table = []
    for why in WHY:
        mean = rate('all', 'all adults', 'all days', 'all trips', why)[0]; got = [rate(group, v, 'all days', 'all trips', why) for v in values]
        spread = max(np.mean([(r - mean) ** 2 - e ** 2 for r, e in got]), 0); table.append([1 + (r / mean - 1) * spread / (spread + e ** 2 + 1e-9) for r, e in got])
    return np.round(np.array(table).T, 3)


INCOME = ['under $25,000', '$25,000-$49,999', '$50,000-$74,999', '$75,000-$99,999', '$100,000-$199,999', '$200,000 or more']
AGE = ['18-24', '25-34', '35-44', '45-54', '55-64', '65-74', '75+']
by_income, by_age = ratios('income', INCOME), ratios('age', AGE)
daily = np.array([rate('all', 'all adults', 'all days', 'all trips', w)[0] for w in WHY]); walked = np.array([rate('all', 'all adults', 'all days', 'walk', w)[0] for w in WHY]) / daily
days = [[round(rate('all', 'all adults', d, 'all trips', w)[0] / m, 3) for w, m in zip(WHY, daily)] for d in ('weekday', 'weekend')]
clock = {(r[0], r[1], r[2]): r[5] for r in json.load(open(f'{data}/trips/when_and_how_far.json'))['hours']['rows']}
hours = [[clock[d, 'all trips', HOURS[w]] for w in WHY] + [clock[d, 'all trips', 'went home']] for d in ('weekday', 'weekend')]
ADULTS = sum(persons['homes'][h][4] for h in persons['people']['home'] if persons['homes'][h][1])

# ---- what draws people to each tract
blocks = pd.read_csv(f'{data}/walk/blocks.csv', dtype={'geoid': str}); known = json.load(open(f'{data}/persons/areas.json'))['tracts']
blocks = blocks[blocks.geoid.str[:11].isin(known)].reset_index(drop=True); tract = blocks.geoid.str[:11]; ids = sorted(tract.unique()); assert len(ids) == len(T)
at = {t: i for i, t in enumerate(ids)}; row = tract.map(at).to_numpy()
total = lambda v: np.bincount(row, np.asarray(v, float), len(T))
nearest = lambda x, y: np.argmin(np.hypot(T[None, :, 0] - np.asarray(x)[:, None], T[None, :, 1] - np.asarray(y)[:, None]), 1)
lots = pd.read_csv(f'{data}/walk/lots.csv.gz', dtype={'bldgclass': str}); lots['bldgclass'] = lots.bldgclass.fillna('')
lots = lots[(lots.retail_m2 > 0) | lots.bldgclass.str[:1].isin(['J', 'P', 'M', 'I', 'Q'])]
from_lot = np.concatenate([nearest(c.x / 10, c.y / 10) for c in (lots.iloc[i:i + 4000] for i in range(0, len(lots), 4000))])
floor = lambda test, most=1e9: np.bincount(from_lot[test], np.minimum(lots.bldg_m2[test], most), len(T)); kind = lots.bldgclass.str[:1]
shops = np.bincount(from_lot, np.minimum(lots.retail_m2, 40000), len(T)); one = lambda v: v / v.sum()
retail, food = total(np.minimum(blocks.jobs_retail, 1500)), total(blocks.jobs_food_hotel); lived = T[:, 3]
small = floor(kind.isin(['J', 'P']).to_numpy(), 4000)
draw = {'shop': one(shops) + one(retail), 'eat': one(food) * 1.4 + one(shops) * .6, 'outdoors': one(lived) + .5 * one(floor((kind == 'Q').to_numpy(), 2000) + 20), 'social': one(lived), 'culture': one(small) + .5 * one(food) + .5 * one(shops),
        'community': one(floor((kind == 'M').to_numpy(), 3000)) + .3 * one(small), 'errand': one(total(blocks.jobs_health)) + one(total(blocks.jobs_education)) + one(shops) + one(lived)}
A = np.array([draw[w] / draw[w].sum() for w in WHY])

# Named places. The share of visitors who live in the city is published only for Broadway and Central Park; the rest is our guess.
GUESS = {'museum': .4, 'memorial': .15, 'monument': .15, 'viewpoint': .15, 'zoo': .6, 'garden': .6, 'park': .6, 'theater': .4, 'stadium': .5, 'arena': .5}
SKIP = {'Statue of Liberty and Ellis Island', '9/11 Museum', 'US Open tennis', 'Radio City Christmas Spectacular', 'Governors Island', 'Central Park'}
OPEN = {'museum': (10, 18), 'memorial': (9, 20), 'monument': (9, 18), 'viewpoint': (9, 24), 'zoo': (10, 18), 'garden': (10, 18), 'park': (6, 23), 'theater': (13, 24), 'stadium': (12, 23), 'arena': (12, 24)}  # usual hours, roughly
SAY = {'The Met Fifth Avenue': 'the Met', 'The Met Cloisters': 'the Met Cloisters', 'American Museum of Natural History': 'the American Museum of Natural History', 'Whitney Museum': 'the Whitney Museum', 'Guggenheim Museum': 'the Guggenheim Museum',
       'Frick Collection': 'the Frick Collection', 'Brooklyn Museum': 'the Brooklyn Museum', '9/11 Memorial': 'the 9/11 Memorial', 'Castle Clinton (the Battery)': 'the Battery', 'Stonewall National Monument': 'the Stonewall National Monument',
       'Empire State Building Observatory': 'the Empire State Building', 'Bronx Zoo': 'the Bronx Zoo', 'Queens Zoo': 'the Queens Zoo', 'New York Botanical Garden': 'the New York Botanical Garden', 'Brooklyn Botanic Garden': 'the Brooklyn Botanic Garden',
       'High Line': 'the High Line', 'Broadway theaters': 'a Broadway theater', 'Barclays Center': 'Barclays Center', 'SUMMIT One Vanderbilt': 'the Summit viewpoint'}
named = []
for r in json.load(open(f'{data}/trips/attractions.json'))['rows']:
    if r['visitorsPerYear'] and r['kind'] in GUESS and r['name'] not in SKIP:
        share = .25 if r['name'] == 'Broadway theaters' else .3 if r['name'] == 'High Line' else GUESS[r['kind']]
        named.append([r['name'], r['x'] / 10, r['y'] / 10, 'outdoors' if r['kind'] == 'park' else 'culture', r['visitorsPerYear'] * share / 365, OPEN[r['kind']]])
for (la, lo), (la2, lo2) in (((40.7681, -73.9819), (40.8005, -73.9580)), ((40.7644, -73.9730), (40.7968, -73.9493))):  # Central Park's two long edges
    for u in np.linspace(0, 1, 7):
        named.append(['Central Park', (lo + (lo2 - lo) * u + 73.95) * 84478, (la + (la2 - la) * u - 40.73) * 111049, 'outdoors', 42e6 * .7 / 365 / 14, OPEN['park']])

# ---- who goes where: on foot to somewhere close, or riding to somewhere further
D = np.hypot(T[:, None, 0] - T[None, :, 0], T[:, None, 1] - T[None, :, 1]) + 120
adults = lived / lived.sum() * ADULTS
zones = json.load(open(f'{data}/trips/zones.json')); nta = {r[0]: r for r in json.load(open(f'{data}/census/areas.json'))['rows']}
fields = json.load(open(f'{data}/census/areas.json'))['fields']; column = next(i for i, f in enumerate(fields) if 'nta' in f.lower())
zone = np.array([zones['zones'].index(zones['ntaToZone'].get(nta[t][column], 'Outside the region')) if t in nta else 12 for t in ids])
WALK = 420
afoot = np.exp(-D / WALK)


def split(reach, core):
    """Trips from every tract to every tract, all reasons together, riding; `core` makes Manhattan's center draw more or less."""
    g = np.exp(-D / reach) * np.where(zone == 7, core, 1); return g


def zone_error(reach, core, show=False):
    w = daily * (1 - walked); g = split(reach, core); go = sum(w[k] * (A[k] * g) / (A[k] * g).sum(1, keepdims=True) for k in range(7)) + sum(daily[k] * walked[k] * (A[k] * afoot) / (A[k] * afoot).sum(1, keepdims=True) for k in range(7))
    out, wrong = [], 0
    for r in zones['rows']:
        if r[0] == 'not home, work or school, all modes' and r[1] == 'all days':
            h = zones['zones'].index(r[2]); mine = np.bincount(zone, adults[zone == h] @ go[zone == h], 13)[:10]; mine /= mine.sum(); real = np.array(r[5][:10]); real /= real.sum(); wrong += np.abs(mine - real).sum() / 2; out.append((r[2], mine[h], real[h], mine[7], real[7]))
    if show:
        print('trips that stay in the home zone, and that end in the Manhattan core: ours against the survey')
        for n, a, b, c, d in out:
            print(f'  {n:18s} {a:5.0%} {b:5.0%}   {c:5.0%} {d:5.0%}')
    return wrong / len(out)


best = min(((zone_error(r, c), r, c) for r in (1500, 2000, 2500, 3000, 4000, 5000) for c in (.6, 1, 1.5, 2)))
print('typical share sent to the wrong zone %.3f with reach %d m and core x%.1f' % best); zone_error(*best[1:], show=True)
G = split(*best[1:])
home = T[:, 2].astype(int); member = np.zeros((len(T), areas)); member[np.arange(len(T)), home] = 1
# Share of riders who come by transit: by home zone from the survey, with better odds when the trip ends in the core.
def by_transit(z):
    cells = [survey.get(('home zone', zones['zones'][z], 'all days', m, 'not home, work or school'), (0,))[0] for m in ('transit', 'car', 'bike')]; return cells[0] / sum(cells) if sum(cells) else .2
odds = np.array([by_transit(z) / (1 - by_transit(z)) for z in range(13)])[zone]

points = [[t[0], t[1]] for t in T[:, :2]] + [[n[1], n[2]] for n in named]; count = len(points)
foot, ride, car, origin = np.zeros((count, 7)), np.zeros((count, 7)), np.zeros((count, 7)), np.zeros((count, areas))
taken = np.array([sum(n[4] for n in named if n[3] == w) for w in WHY])
transit = odds[:, None] * np.where(zone == 7, 2.5, .7)[None, :]; transit = transit / (1 + transit)
for k in range(7):
    trips = max(daily[k] * ADULTS - taken[k], 0) / ADULTS * adults
    foot[:len(T), k] = (trips * walked[k]) @ ((A[k] * afoot) / (A[k] * afoot).sum(1, keepdims=True))
    go = (trips * (1 - walked[k]))[:, None] * (A[k] * G) / (A[k] * G).sum(1, keepdims=True)
    ride[:len(T), k] = (go * transit).sum(0); car[:len(T), k] = (go * (1 - transit)).sum(0); origin[:len(T)] += go.T @ member
for j, (_, x, y, why, n, _) in enumerate(named):
    p, k = len(T) + j, WHY.index(why); d = np.hypot(T[:, 0] - x, T[:, 1] - y) + 120; near_ = nearest([x], [y])[0]; reach = best[1] * (1 if why == 'outdoors' else 2.5)  # people travel further for a museum or a game than for groceries
    foot[p, k] = n * (.55 if why == 'outdoors' else .15); rest = n - foot[p, k]; q = adults * np.exp(-d / reach); origin[p] = q @ member; share = (q * transit[:, near_]).sum() / q.sum(); ride[p, k], car[p, k] = rest * share, rest * (1 - share)
# Where subway stations are close, half of the picture comes from the MTA's real trip estimates.
XY = np.array(points); pull = np.exp(-((np.hypot(XY[:, None, 0] - S[None, :, 0], XY[:, None, 1] - S[None, :, 1]) / 600) ** 2)); seen = pull @ source; trust = .5 * np.minimum(1, pull.sum(1) * 2)[:, None]
origin = origin / origin.sum(1, keepdims=True); seen = seen / np.maximum(seen.sum(1, keepdims=True), 1e-9); origin = origin * (1 - trust) + seen * trust; origin /= origin.sum(1, keepdims=True)
mode_out = {m: survey['all', 'all adults', 'all days', m, 'not home, work or school'][0] for m in ('walk', 'transit', 'bike', 'car')}
whole = lambda M: np.round(M).astype(int).tolist()
json.dump({'about': 'Where adults who live in the city go besides work. Estimates from the 2024 NYC DOT mobility survey, MTA trip estimates, tax lots, jobs and attendance figures.',
           'why': WHY, 'income': by_income.tolist(), 'age': by_age.tolist(), 'days': days, 'daily': np.round(daily, 4).tolist(), 'hours': hours, 'modes': mode_out, 'named': [SAY.get(n[0], n[0]) for n in named], 'open': [n[5] for n in named],
           'points': [[round(x), round(y)] for x, y in points], 'foot': whole(foot), 'ride': whole(ride), 'car': whole(car), 'origin': np.round(origin * 1000).astype(int).tolist()}, open(out_file, 'w'), separators=(',', ':'))
print('income ratios', dict(zip(WHY, by_income[[0, -1]].T.tolist()))); print('age ratios', dict(zip(WHY, by_age[[0, 5]].T.tolist())))
print(f'{len(open(out_file).read()) / 1e6:.2f} MB; named places take', dict(zip(WHY, np.round(taken / (daily * ADULTS), 3))))
