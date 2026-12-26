"""Invent the people behind the walkers, cyclists and drivers.

    python build.py <persons folder> <blocks.csv> <site/data/persons.json>

Nobody in the output exists. Each invented person is put together from parts, and every part is drawn from a different
group of similar anonymous survey records (Census PUMS, 2020-2024): first age and sex, then birthplace and language,
then schooling, then the job, then pay, then the home, then the trip to work. Ages and money are shifted and rounded.
Anyone who still comes out close to one survey record is thrown away and invented again. Records never leave this script.
"""
import json
import re
import sys

import numpy as np
import pandas as pd

folder, blocks_file, out_file = sys.argv[1:4]
PER_AREA, COMMUTERS, FEWEST = 340, 2600, 12  # invented people per census area, commuters from outside, smallest donor group
rng = np.random.default_rng(20261224)
codes = json.load(open(f'{folder}/codes.json'))['codes']
areas = json.load(open(f'{folder}/areas.json'))
jobs = json.load(open(f'{folder}/jobs_by_tract.json'))

# ---- the survey, in the groups we match on
text = {c: str for c in ('STATE PUMA POWPUMA POWSP POBP LANP SCHL ESR COW OCCP NAICSP JWTRNS JWAP JWDP HISP RAC1P TEN MAR HUPAC').split()}
R = pd.read_csv(f'{folder}/pums.csv.gz', dtype=text, keep_default_na=True)
R = R[(R.AGEP >= 18) & (R.TYPEHUGQ != 2)].reset_index(drop=True)  # adults, and nobody in prisons or nursing homes
R['home'] = np.where(R.LIVES_NYC == 1, R.PUMA, 'x' + R.STATE)
R['homeboro'] = R.home.map({k: v['boro'] for k, v in areas['pumas'].items()}).fillna(0).astype(int)
R['band'] = np.digitize(R.AGEP, [25, 35, 45, 55, 65, 75])
R['origin'] = np.where(R.HISP != '01', 'h', R.RAC1P.map({'1': 'w', '2': 'b', '6': 'a'}).fillna('o'))
R['abroad'] = (R.NATIVITY == 2).astype(int)
school = R.SCHL.astype(float)
R['edu'] = np.select([school <= 15, school <= 17, school <= 19, school == 20, school == 21, school == 22], [0, 1, 2, 3, 4, 5], 6)
R['level'] = np.select([R.edu == 0, R.edu == 1, R.edu <= 3], [0, 1, 2], R.edu - 1)
R['student'] = (R.SCH.fillna(1) > 1).astype(int)
R['status'] = R.ESR.map({'1': 'w', '2': 'w', '4': 'w', '5': 'w', '3': 'u'}).fillna('n')
SECTOR = {'11': 1, '21': 2, '22': 3, '23': 4, '31': 5, '32': 5, '33': 5, '3M': 5, '42': 6, '44': 7, '45': 7, '4M': 7, '48': 8, '49': 8, '51': 9,
          '52': 10, '53': 11, '54': 12, '55': 13, '56': 14, '61': 15, '62': 16, '71': 17, '72': 18, '81': 19, '92': 20}
R['sector'] = np.where(R.status == 'w', R.NAICSP.str[:2].map(SECTOR).fillna(0), 0).astype(int)
R.loc[R.status != 'w', 'OCCP'] = ''
money = R.ADJINC / 1e6
R['pay'] = np.where((R.status == 'w') & (R.WAGP > 0), R.WAGP, R.PINCP.clip(lower=0)) * money
R['extra'] = np.where((R.status == 'w') & (R.WAGP > 0), (R.PINCP - R.WAGP).clip(lower=0), 0) * money  # income on top of a job's pay
R['together'] = R.HINCP * money  # the whole household
R['payband'] = np.digitize(R.pay, [15e3, 35e3, 60e3, 1e5, 1.8e5])
R['rent'] = R.GRNTP.fillna(0) * R.ADJHSG / 1e6
R['car'] = (R.VEH.fillna(0) > 0).astype(int)
R['mode'] = R.JWTRNS.fillna('')
boro = {k: v['boro'] for k, v in areas['powpuma'].items()}
R['workboro'] = np.where((R.WORKS_NYC == 1) & (R.POWSP == '036'), R.POWPUMA.map(boro), np.nan)
R['workboro'] = R.workboro.fillna(0).astype(int)
R['trip'] = (R['mode'] != '').astype(int)


def clock(column):
    """Survey time codes as quarter hours after midnight, -1 where there is none."""
    def quarter(label):
        m = re.match(r'(\d+):(\d+) (a|p)\.m\.', label or '')
        return -1 if not m else (int(m[1]) % 12 + (12 if m[3] == 'p' else 0)) * 4 + int(m[2]) // 15
    return R[column].map({k: quarter(v) for k, v in codes[column]['codes'].items()}).fillna(-1).astype(int)


R['leave'], R['arrive'] = clock('JWDP'), clock('JWAP')
R['group'] = R.OCCP.str[:2]
common = R[R.OCCP != ''].OCCP.value_counts()
R['rare'] = (R.OCCP != '') & (R.OCCP.map(common).fillna(0) < 40)
W = R.PWGTP.to_numpy(float)


def draw(people, take, levels, where=None):
    """Fill `take` for everyone in `people` from survey records alike on the first level that has enough of them."""
    pool = np.arange(len(R)) if where is None else np.flatnonzero(where)
    left, chosen = np.arange(len(people)), np.full(len(people), -1)
    for level in levels:
        groups = R.iloc[pool].groupby(level, sort=False).indices if level else {(): np.arange(len(pool))}
        wanted = people.iloc[left].groupby(level, sort=False).indices if level else {(): np.arange(len(left))}
        done = []
        for key, who in wanted.items():
            donors = groups.get(key)
            if donors is None or len(donors) < FEWEST:
                continue
            donors = pool[donors]
            chosen[left[who]] = rng.choice(donors, len(who), p=W[donors] / W[donors].sum())
            done.append(left[who])
        if done:
            left = np.setdiff1d(left, np.concatenate(done))
        if not len(left):
            break
    assert not len(left), (take, len(left))
    for column in take:
        people[column] = R[column].to_numpy()[chosen]


def invent(homes):
    P = pd.DataFrame({'home': homes})
    local = R.LIVES_NYC == 1
    P['homeboro'] = P.home.map({k: v['boro'] for k, v in areas['pumas'].items()}).fillna(0).astype(int)
    draw(P, ['AGEP', 'SEX', 'origin', 'abroad'], [['home']], local | (R.WORKS_NYC == 1))
    P['AGEP'] = (P.AGEP + rng.integers(-2, 3, len(P))).clip(18, 90)
    P['band'] = np.digitize(P.AGEP, [25, 35, 45, 55, 65, 75])
    draw(P, ['POBP', 'LANP'], [['home', 'origin', 'abroad', 'band'], ['home', 'origin', 'abroad'], ['homeboro', 'origin', 'abroad'], ['origin', 'abroad']])
    draw(P, ['edu', 'level', 'student'], [['home', 'band', 'origin', 'abroad', 'SEX'], ['home', 'band', 'origin'], ['homeboro', 'band', 'origin', 'abroad'], ['homeboro', 'band'], ['band']])
    keys = [['home', 'band', 'SEX', 'level', 'abroad', 'student'], ['home', 'band', 'SEX', 'level', 'student'], ['homeboro', 'band', 'SEX', 'level', 'origin', 'student'],
            ['homeboro', 'band', 'SEX', 'level', 'student'], ['band', 'SEX', 'level', 'student'], ['band', 'level'], ['band']]
    here = P.homeboro.to_numpy() > 0
    both = []
    for mask, where in ((here, local & ~R.rare), (~here, (R.homeboro == 0) & (R.status == 'w') & ~R.rare)):  # commuters all have jobs in the city
        part = P[mask].copy()
        if len(part):
            draw(part, ['status', 'OCCP', 'NAICSP', 'sector', 'COW'], keys + [[]], where)
            both.append(part)
    P = pd.concat(both).sort_index()
    P['group'] = P.OCCP.str[:2]
    draw(P, ['pay', 'extra', 'WKHP'], [['status', 'OCCP', 'home', 'level', 'band'], ['status', 'OCCP', 'homeboro', 'level', 'band', 'SEX'], ['status', 'OCCP', 'homeboro', 'level', 'band'], ['status', 'OCCP', 'level', 'band'],
                              ['status', 'OCCP', 'band'], ['status', 'group', 'level', 'band'], ['status', 'group', 'band'], ['status', 'level', 'band'], ['status', 'band']])
    P['pay'] *= np.exp(rng.normal(0, .06, len(P)))
    P['payband'] = np.digitize(P.pay, [15e3, 35e3, 60e3, 1e5, 1.8e5])
    draw(P, ['MAR', 'NP', 'HUPAC', 'TEN', 'rent', 'car', 'together'], [['home', 'band', 'payband', 'origin', 'status'], ['home', 'band', 'payband'], ['homeboro', 'band', 'payband', 'origin'], ['homeboro', 'band', 'payband'], ['band', 'payband'], ['band']])
    P['rent'] *= np.exp(rng.normal(0, .05, len(P)))
    P['trip'] = 0
    P.loc[P.status == 'w', 'trip'] = (rng.random((P.status == 'w').sum()) < .97).astype(int)
    P.loc[~here, 'trip'] = 1
    part, rest = P[P.trip == 1].copy(), P[P.trip == 0].copy()
    travels = (R['mode'] != '') & (local | (R.WORKS_NYC == 1))
    draw(part, ['mode', 'JWMNP', 'workboro', 'leave', 'arrive'], [['home', 'sector', 'car', 'payband'], ['home', 'sector', 'car'], ['home', 'car', 'payband'], ['homeboro', 'sector', 'car'], ['home', 'car'], ['homeboro', 'car'], []], travels)
    for column, value in (('mode', ''), ('JWMNP', 0), ('workboro', 0), ('leave', -1), ('arrive', -1)):
        rest[column] = value
    return pd.concat([part, rest]).sort_index().reset_index(drop=True)


def copies(P):
    """People who match one survey record on where, age, sex, job, schooling and birthplace, with pay within a tenth."""
    keys = ['home', 'SEX', 'OCCP', 'edu', 'POBP']
    near = P.reset_index()[['index', 'AGEP', 'pay'] + keys].merge(R[keys + ['AGEP', 'pay', 'NP', 'mode']], on=keys, suffixes=('', '_r'))
    near = near[((near.AGEP - near.AGEP_r).abs() <= 1) & ((near.pay - near.pay_r).abs() <= .1 * near.pay_r.clip(lower=1))]
    near = near.merge(P.reset_index()[['index', 'NP', 'mode']], on='index', suffixes=('_r', ''))
    return near[(near.NP == near.NP_r) & (near['mode'] == near.mode_r)]['index'].unique()


pumas = sorted(areas['pumas'])
adults = R[R.LIVES_NYC == 1].groupby('home').PWGTP.sum()
outside = R[(R.LIVES_NYC == 0)].groupby('home').PWGTP.sum()
P = invent(np.concatenate([np.repeat(pumas, PER_AREA), rng.choice(outside.index, COMMUTERS, p=outside / outside.sum())]))
for round_ in range(12):
    bad = copies(P)
    print(f'round {round_}: {len(bad)} of {len(P)} too close to a survey record')
    if not len(bad):
        break
    fresh = invent(P.home.to_numpy()[bad])
    P.loc[bad, fresh.columns] = fresh.to_numpy()
assert not len(copies(P)), 'some are still too close to a survey record'
P = P.infer_objects()
P['weight'] = np.where(P.homeboro > 0, P.home.map(adults) / PER_AREA, outside.sum() / COMMUTERS)

# ---- checks against the survey itself
print('\ncheck                       invented   survey')


def compare(name, f, who=lambda d: d.homeboro > 0):
    values = []
    for d, w in ((P[who(P)], 'weight'), (R[who(R)], 'PWGTP')):
        values.append(f(d, d[w].to_numpy(float)))
    print(f'{name:26s} {values[0]:9.1f} {values[1]:9.1f}')


def middle(d, w, column):
    o = np.argsort(d[column].to_numpy()); c = np.cumsum(w[o]); return float(d[column].to_numpy()[o][np.searchsorted(c, c[-1] / 2)])


def share(test):
    return lambda d, w: 100 * w[test(d).to_numpy()].sum() / w.sum()


work = lambda d: (d.homeboro > 0) & (d.status == 'w')
trip = lambda d: (d.homeboro > 0) & (d['mode'] != '')
compare('median age', lambda d, w: middle(d, w, 'AGEP'))
compare('women %', share(lambda d: d.SEX == 2))
compare('born abroad %', share(lambda d: d.abroad == 1))
compare('degree or more %', share(lambda d: d.edu >= 4))
compare('has a job %', share(lambda d: d.status == 'w'))
compare('median pay, workers', lambda d, w: middle(d, w, 'pay'), work)
compare('median income, all', lambda d, w: middle(d.assign(all=d.pay + d.extra), w, 'all'))
compare('no income %', share(lambda d: d.pay + d.extra < 250))
compare('median household income', lambda d, w: middle(d, w, 'together'), lambda d: (d.homeboro > 0) & d.together.notna())
compare('median pay, women', lambda d, w: middle(d, w, 'pay'), lambda d: work(d) & (d.SEX == 2))
compare('median pay, degree', lambda d, w: middle(d, w, 'pay'), lambda d: work(d) & (d.edu >= 4))
compare('health jobs %', share(lambda d: d.sector == 16), work)
compare('finance jobs %', share(lambda d: d.sector == 10), work)
compare('subway to work %', share(lambda d: d['mode'] == '03'), trip)
compare('drives to work %', share(lambda d: d['mode'] == '01'), trip)
compare('cycles to work %', share(lambda d: d['mode'] == '09'), trip)
compare('from home %', share(lambda d: d['mode'] == '11'), trip)
compare('works in Manhattan %', share(lambda d: d.workboro == 1), trip)
compare('rents %', share(lambda d: d.TEN == '3'))
compare('lives alone %', share(lambda d: d.NP == 1))
compare('car at home %', share(lambda d: d.car == 1))
ours = [middle(d, d.weight.to_numpy(float), 'pay') for _, d in P[work(P)].groupby('home')]
true = [middle(d, d.PWGTP.to_numpy(float), 'pay') for _, d in R[work(R)].groupby('home')]
print(f'median pay by area: correlation {np.corrcoef(ours, true)[0, 1]:.3f}, typical gap {100 * np.median(np.abs(np.array(ours) / np.array(true) - 1)):.1f}%')
ours = [np.average(d.edu >= 4, weights=d.weight.astype(float)) for _, d in P[P.homeboro > 0].groupby('home')]
true = [np.average(d.edu >= 4, weights=d.PWGTP) for _, d in R[R.homeboro > 0].groupby('home')]
print(f'degree share by area: correlation {np.corrcoef(ours, true)[0, 1]:.3f}')

# ---- write the page's file
KEEP = {'TV', 'U.S.', 'K-12'}
SPECIAL = {'2100': 'Lawyer or judge', '4950': 'Street vendor or door-to-door seller', '9130': 'Truck or delivery driver', '4760': 'Shop salesperson', '4720': 'Cashier', '4055': 'Fast food or counter worker', '4110': 'Waiter or waitress',
           '0010': 'Chief executive', '3930': 'Security guard', '4230': 'Maid or housekeeper', '5740': 'Secretary or administrative assistant', '5710': 'Executive assistant', '3870': 'Police officer', '4220': 'Janitor or building cleaner',
           '4840': 'Sales representative, services', '4820': 'Securities or financial services sales agent', '2205': 'College or university teacher', '4600': 'Childcare worker', '4920': 'Real estate broker or agent', '9142': 'Taxi or app driver',
           '4120': 'Food server outside restaurants', '7315': 'Heating and air conditioning mechanic', '6442': 'Plumber or pipefitter', '7340': 'Maintenance and repair worker', '9620': 'Freight or stock mover', '5860': 'Office clerk', '0440': 'Manager', '1108': 'Computer specialist', '1240': 'Mathematician or data scientist', '2050': 'Religious education director', '2770': 'Entertainer or performer', '3258': 'Nurse practitioner or midwife',
           '3520': 'Optician', '3550': 'Healthcare practitioner', '4130': 'Dining room attendant or bartender helper', '4150': 'Restaurant or coffee shop host', '6600': 'Construction helper', '8950': 'Production helper', '9121': 'School bus driver', '9122': 'Bus driver',
           '9640': 'Hand packer', '5320': 'Library assistant', '5250': 'Government benefits interviewer', '5550': 'Mail carrier', '5540': 'Postal clerk', '5560': 'Mail sorter', '9830': 'Service member', '9825': 'Service member', '3500': 'Licensed practical nurse', '3430': 'Dietetic or eye care technician',
           '3725': 'Security supervisor', '0500': 'Agent or manager for artists and athletes', '4965': 'Sales worker', '4850': 'Wholesale sales representative', '1822': 'School psychologist', '5400': 'Receptionist', '9610': 'Vehicle or equipment cleaner', '8760': 'Dental or medical appliance technician'}
WHO = r".*(?:er|or|ist|ian|ant|ent|yst|eer|clerk|nurse|aide|guard|cook|chef|usher|editor|teller|mechanic|athlete|scout|coach|host|lead|operative|representative|executive|tailor|barber|hand|judge|magistrate|midwive|musician|bellhop|concierge|mason|cutter|technologist|physician|surgeon|pilot|captain|advisor|counselor|sorter|carrier|courier|messenger|machinist|smith|critic|therapist|embalmer|butcher|baker|roofer|referee|umpire|legislator|chauffeur|conductor|yardmaster|oiler|sailor|porter|undertaker|artist|designer|pathologist|hygienist|optometrist|podiatrist|dietitian|jockey|specialist|architect|paralegal|detective|guide|model|paramedic)s"


def plain(label):
    """A Census label in ordinary words: no group code, no exceptions, small letters."""
    label = re.sub(r'^[A-Z]{3}-', '', label)
    label = re.sub(r'\s*\(.*?\)|, All Other|, Except.*|, Including.*|, Not Specified.*|^Not Specified |^Miscellaneous ', '', label, flags=re.I)
    return ' '.join(w if w in KEEP else w.lower() for w in label.split())


def person(code):
    """One person's job title from a Census occupation, which names many people."""
    if code in SPECIAL:
        return SPECIAL[code]
    label = plain(codes['OCCP']['codes'][code]); head, of, tail = label.partition(' of ')
    single = lambda w: 'child' if w == 'children' else re.sub(r'ies$', 'y', w) if w in ('secretaries', 'attorneys') else w[:-1] if w not in ('others', 'sports', 'materials', 'patients') and re.fullmatch(WHO, w.split('-')[-1].split('/')[-1]) else {'orderlies': 'orderly', 'actuaries': 'actuary', 'opticians': 'optician', 'actors': 'actor', 'salespersons': 'salesperson', 'clergy': 'member of the clergy', 'waitresses': 'waitress', 'hostesses': 'hostess', 'actresses': 'actress', 'repairmen': 'repairer', 'midwives': 'midwife', 'bailiffs': 'bailiff', 'coaches': 'coach', 'welding,': 'welding'}.get(w, w)
    out = []
    for w in head.split():
        bare = w.rstrip(','); one = single(bare); out.append(('or' if w == 'and' and out and out[-1].endswith('\0') else one) + (',' if w.endswith(',') else '') + ('\0' if one != bare else ''))
    text = ' '.join(w.replace('\0', '') for w in out).replace(', or ', ' or ').replace(', and ', ' or ') + of + tail
    text = re.sub(r'^other |,? (or|and) related workers?$', '', re.sub(r'^first-line supervisor of ', 'supervisor of ', text))
    return text[0].upper() + text[1:]


def trade_name(code):
    label = re.sub(r', n\.e\.c\.( or not specified)?|, branch not specified', '', plain(codes['NAICSP']['codes'][code]))
    if len(label) > 52:  # the first part says enough
        label = re.split(r'; |, and |, (?=agents)', label)[0]
    return label[0].upper() + label[1:]


def numbered(column, label):
    kinds = sorted(set(column)); return [label(k) for k in kinds], column.map({k: i for i, k in enumerate(kinds)}).tolist()


place = lambda k: 'Georgia, US' if codes['POBP']['codes'][k] == 'Georgia/GA' else re.sub(r'/[A-Z]{2}$|, Not Specified$', '', codes['POBP']['codes'][k])


def tidy(v):
    step = np.where(v < 5e4, 500, np.where(v < 1.5e5, 1000, 5000)); return (np.round(v / step) * step).clip(upper=4e5)


extra = tidy(P.extra.astype(float) * np.exp(rng.normal(0, .06, len(P)))); P['pay'] = tidy(P.pay.astype(float)); P['income'] = tidy(P.pay + extra)
# A household has at least what this person brings in; people living alone have exactly that.
P['together'] = np.where(P.together.isna(), 0, np.where(P.NP == 1, P.income, np.maximum(P.income, tidy(P.together.astype(float).clip(lower=0) * np.exp(rng.normal(0, .06, len(P)))))))
P['rent'] = np.where(P.TEN == '3', np.round(P.rent.astype(float) / 50) * 50, 0)
homes = pumas + sorted(outside.index)
job, jobs_ = numbered(P.OCCP, lambda k: person(k) if k else '')
trade, trades = numbered(P.NAICSP.where(P.status == 'w', '').fillna(''), lambda k: trade_name(k) if k else '')
born, borns = numbered(P.POBP, place)
tongue, tongues = numbered(P.LANP.fillna(''), lambda k: codes['LANP']['codes'][k] if k else '')
B = pd.read_csv(blocks_file, dtype={'geoid': str}); B['tract'] = B.geoid.str[:11]
job_rows = {r[0]: r[8:] for r in jobs['rows']}


def spot(t, d):
    w = d.residents.to_numpy(float) + d.jobs.to_numpy(float)
    w = w if w.sum() else np.ones(len(d))
    return [round(np.average(d.x, weights=w) / 10), round(np.average(d.y, weights=w) / 10), pumas.index(areas['tracts'][t]), int(d.residents.sum())] + job_rows.get(t, [])


tracts = [spot(t, d) for t, d in B.groupby('tract') if t in areas['tracts']]
centre = {}
for i in range(len(pumas)):
    here = np.array([t[:4] for t in tracts if t[2] == i], float); centre[i] = [round(np.average(here[:, k], weights=here[:, 3] + 1)) for k in (0, 1)]
name = lambda k: re.sub(r'^NYC-.*?--', '', areas['pumas'][k]['name']).replace(' PUMA', '')
paid = R[(R.homeboro > 0) & (R.status == 'w') & (R.pay > 0)].sort_values('pay')
rank = np.cumsum(paid.PWGTP.to_numpy(float)); rank /= rank[-1]
data = {
    'about': 'Invented people. Made from census statistics; none is a real person or a survey record.',
    'homes': [[name(k), areas['pumas'][k]['boro'], *centre[i], round(adults[k] / PER_AREA)] for i, k in enumerate(pumas)]
             + [['New York State' if k == 'x36' else codes['STATE']['codes'][k[1:]].split('/')[0], 0, 0, 0, round(outside.sum() / COMMUTERS)] for k in homes[len(pumas):]],
    'jobs': job, 'trades': trade, 'born': born, 'tongues': tongue, 'tracts': tracts,
    'pay': [int(paid.pay.to_numpy()[np.searchsorted(rank, q / 100)] // 500 * 500) for q in range(1, 100)],
    'people': {
        'home': P.home.map({k: i for i, k in enumerate(homes)}).tolist(), 'age': P.AGEP.astype(int).tolist(), 'woman': (P.SEX == 2).astype(int).tolist(), 'born': borns, 'tongue': tongues,
        'edu': P.edu.astype(int).tolist(), 'student': P.student.astype(int).tolist(), 'status': P.status.map({'w': 0, 'u': 1, 'n': 2}).tolist(), 'job': jobs_, 'trade': trades, 'sector': P.sector.astype(int).tolist(),
        'own': P.COW.isin(['6', '7']).astype(int).tolist(), 'pay': (P.pay / 500).astype(int).tolist(), 'income': (P.income / 500).astype(int).tolist(), 'together': (P.together / 500).astype(int).tolist(), 'hours': P.WKHP.fillna(0).astype(int).tolist(),
        'married': (P.MAR == '1').astype(int).tolist(), 'size': P.NP.astype(int).clip(upper=8).tolist(), 'kids': P.HUPAC.isin(['1', '2', '3']).astype(int).tolist(),
        'tenure': P.TEN.map({'1': 1, '2': 1, '3': 2, '4': 3}).fillna(0).astype(int).tolist(), 'rent': (P.rent / 50).astype(int).tolist(), 'car': P.car.astype(int).tolist(),
        'mode': P['mode'].replace('', '0').astype(int).tolist(), 'minutes': (P.JWMNP.fillna(0).astype(float) / 5).round().astype(int).tolist(), 'work': P.workboro.astype(int).tolist(),
        'leave': P.leave.astype(int).tolist(), 'arrive': P.arrive.astype(int).tolist()}}
json.dump(data, open(out_file, 'w'), separators=(',', ':'))
print(f'\n{len(P)} invented people, {len(tracts)} tracts, {len(open(out_file).read()) / 1e6:.2f} MB')
