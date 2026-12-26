"""Makes site/data/planes.json: three airports, the paths planes follow, and one week of flights.

usage: python3 tools/planes/build.py data/airports AIRPORT_PIECES_JSON site/data/planes.json      (needs airportsdata)

AIRPORT_PIECES_JSON comes from fetch_airports.py. Flights inside the United States are real ones from the week of 19 October 2026, with the
minute they really used the runway. Flights to and from other countries are real routes, but their times are our estimate: the number of a
route's flights comes from the US DOT and the busy hours from passport control. Which runways are open at a given hour is also our estimate,
drawn so that every runway gets about its real share.
"""
import collections
import datetime
import json
import math
import random
import sys
import zoneinfo

import airportsdata

folder, pieces_file, out = sys.argv[1:]
read = lambda f: json.load(open(f'{folder}/{f}.json')); random.seed(7)
xy = lambda lat, lon: ((lon + 73.95) * 84478, (lat - 40.73) * 111049)
PLACES, HOME = airportsdata.load('IATA'), {'JFK': (40.6413, -73.7781), 'LGA': (40.7769, -73.8740), 'EWR': (40.6895, -74.1745)}
NAMES = {'JFK': 'JFK Airport', 'LGA': 'LaGuardia Airport', 'EWR': 'Newark Airport'}
WEEK = 7 * 1440

AIRLINES = {'AA': ('American', '#36495A'), 'DL': ('Delta', '#C8102E'), 'UA': ('United', '#005DAA'), 'B6': ('JetBlue', '#1546A0'), 'WN': ('Southwest', '#F9B612'), 'AS': ('Alaska', '#0B6E7F'), 'F9': ('Frontier', '#24804A'), 'G4': ('Allegiant', '#F58220'),
            'YX': ('Republic Airways', '#6E7F92'), 'OO': ('SkyWest', '#6E7F92'), '9E': ('Endeavor Air', '#C8102E'), 'QK': ('Air Canada Express', '#D8292F'), 'PD': ('Porter', '#1E3A5F'), 'P3': ('Porter', '#1E3A5F'), 'AC': ('Air Canada', '#D8292F'), 'RV': ('Air Canada Rouge', '#D8292F'), 'WS': ('WestJet', '#00838F'),
            'SK': ('SAS', '#1D3F94'), 'BW': ('Caribbean Airlines', '#7A2A8C'), 'LH': ('Lufthansa', '#0B2A5B'), 'EI': ('Aer Lingus', '#00836C'), 'LO': ('LOT Polish', '#14377D'), 'AI': ('Air India', '#B3282D'), 'AV': ('Avianca', '#D9232E'), 'BA': ('British Airways', '#1F3C88'), 'TP': ('TAP Air Portugal', '#3AA535'),
            'SQ': ('Singapore Airlines', '#1D3C6E'), 'LX': ('Swiss', '#D9232E'), 'B0': ('La Compagnie', '#5FA8C4'), 'TK': ('Turkish Airlines', '#C8102E'), 'AM': ('Aeromexico', '#1B365D'), 'EK': ('Emirates', '#C8102E'), 'IB': ('Iberia', '#D7192D'), 'N0': ('Norse Atlantic', '#5B7FA6'), 'LY': ('El Al', '#1C4E9C'), 'AF': ('Air France', '#1F3A7A'),
            'DM': ('Arajet', '#5B2C83'), 'OS': ('Austrian', '#D81E2C'), 'FI': ('Icelandair', '#16417C'), 'Y4': ('Volaris', '#8A1C7C'), 'ET': ('Ethiopian Airlines', '#3B8E3E'), 'VS': ('Virgin Atlantic', '#C2185B'), 'CX': ('Cathay Pacific', '#00645A'), 'KE': ('Korean Air', '#4C97C9'), 'VB': ('Viva', '#2B8A3E'), 'LA': ('LATAM', '#2B1A78'),
            'JJ': ('LATAM', '#2B1A78'), 'LP': ('LATAM', '#2B1A78'), 'LR': ('Avianca Costa Rica', '#D9232E'), 'TA': ('Avianca El Salvador', '#D9232E'), '2K': ('Avianca Ecuador', '#D9232E'), 'CA': ('Air China', '#C8102E'), 'SV': ('Saudia', '#12694A'), 'CI': ('China Airlines', '#8E3A80'), 'NOS': ('Neos', '#2C5FA8'), 'YP': ('Air Premia', '#24426E'),
            'BF': ('French bee', '#1E88C8'), 'AZ': ('ITA Airways', '#1557A8'), 'QR': ('Qatar Airways', '#6B1237'), 'EY': ('Etihad', '#A98B4C'), 'NH': ('ANA', '#143F8C'), 'JL': ('Japan Airlines', '#C8102E'), 'KL': ('KLM', '#1B9CD8'), 'OZ': ('Asiana', '#A33A2C'), 'CM': ('Copa', '#0B4A8F'), 'AT': ('Royal Air Maroc', '#B01F2E'), 'KU': ('Kuwait Airways', '#1C6FB5'),
            'BR': ('EVA Air', '#13713F'), 'Z0': ('Norse Atlantic UK', '#5B7FA6'), 'AY': ('Finnair', '#10357C'), 'CZ': ('China Southern', '#127DB3'), 'SN': ('Brussels Airlines', '#1D3C6E'), 'JU': ('Air Serbia', '#B2262F'), 'LL': ('Level', '#29A9C5'), 'QF': ('Qantas', '#D7192D'), 'UX': ('Air Europa', '#1E5DA8'), 'KQ': ('Kenya Airways', '#B5202E'),
            'HY': ('Uzbekistan Airways', '#1E7BB8'), 'RJ': ('Royal Jordanian', '#5B4B3A'), 'NZ': ('Air New Zealand', '#222222'), 'GF': ('Gulf Air', '#A48A4C'), 'PR': ('Philippine Airlines', '#1C3F94'), 'X7': ('Challenge Airlines', '#4A5A6A'), 'DE': ('Condor', '#E0A100'), 'MF': ('XiamenAir', '#1D6CB0'), 'MU': ('China Eastern', '#1D4E9E'), 'XL': ('LATAM Ecuador', '#2B1A78'), 'S4': ('SATA Azores', '#1C4E9C')}
# Airports are listed under the town they stand in; these are the names travellers use.
TOWNS = dict(AUA='Aruba', ANU='Antigua', BAH='Bahrain', BDA='Bermuda', BDL='Hartford', BEG='Belgrade', BGI='Barbados', BON='Bonaire', CUR='Curaçao', CVG='Cincinnati', DSS='Dakar', EZE='Buenos Aires', FRA='Frankfurt', GCM='Grand Cayman', GIG='Rio de Janeiro', GND='Grenada', GSP='Greenville', HHH='Hilton Head',
             IST='Istanbul', JAC='Jackson Hole', MDE='Medellín', NAP='Naples', PLS='Turks and Caicos', PMI='Mallorca', PTY='Panama City', RDU='Raleigh-Durham', SAL='San Salvador', SAP='San Pedro Sula', SCL='Santiago, Chile', SKB='St. Kitts', SNA='Orange County', SRQ='Sarasota', STI='Santiago, Dominican Republic', STT='St. Thomas', SVD='St. Vincent',
             SXM='St. Maarten', TAB='Tobago', UVF='St. Lucia', VCE='Venice', VPS='Destin', XNA='Northwest Arkansas', YUL='Montreal', YVR='Vancouver', YYZ='Toronto')
CARGO = {'5Y', 'FX', '5X', 'CK', 'KJ', 'KX', 'N8', 'KAQ', '1BQ', '3S', 'KLQ', '2T', 'N3', 'G7'}   # freight, charter, or a code we can't name: left out
PREFER = {'JFK': [({'DL', 'KL', 'AF', 'KE', 'VS', 'EK', 'SQ', 'LX', 'AV', 'CM', 'AM', '9E', 'SK', 'WN'}, lambda r: r[:1] in 'AB' and r[1:2].isdigit()), ({'B6'}, lambda r: len(r) == 3 and r[0] == '5'), ({'AA', 'BA', 'IB', 'JL', 'AS', 'QR', 'AY', 'CX', 'YX'}, lambda r: r[:2].isdigit() and 31 <= int(r[:2]) <= 47)],
          'LGA': [({'DL', '9E', 'WS'}, lambda r: r[:2].isdigit() and int(r[:2]) >= 61), ({'AA', 'UA', 'WN', 'B6', 'F9', 'AC', 'QK', 'PD', 'P3'}, lambda r: r[:2].isdigit() and int(r[:2]) < 61)],
          'EWR': [({'UA'}, lambda r: r[:1] == 'C'), ({'AA', 'B6', 'DL', 'AC', 'QK', 'YX'}, lambda r: r[:1] == 'A')]}
WIDE, SMALL = {'767', '777', 'A330', '787'}, {'E170/E175', 'A220', '717'}

# Which runways are open together: (share of the time, {airport: (arrivals, departures)}), each with (runway, share).
FLOWS = [(.195, dict(JFK=([('4R', .9), ('4L', .1)], [('4L', .8), ('31L', .2)]), LGA=([('4', 1)], [('13', .6), ('4', .4)]), EWR=([('4R', .98), ('4L', .02)], [('4L', .98), ('4R', .02)]))),
         (.17, dict(JFK=([('31R', .84), ('31L', .16)], [('31L', 1)]), LGA=([('31', 1)], [('4', .8), ('31', .2)]), EWR=([('4R', .85), ('29', .15)], [('4L', 1)]))),
         (.15, dict(JFK=([('31R', .84), ('31L', .16)], [('31L', 1)]), LGA=([('22', 1)], [('31', 1)]), EWR=([('22L', .85), ('29', .15)], [('22R', .97), ('22L', .03)]))),
         (.30, dict(JFK=([('22L', .92), ('22R', .08)], [('22R', .86), ('31L', .14)]), LGA=([('22', 1)], [('13', .85), ('31', .15)]), EWR=([('22L', .98), ('22R', .02)], [('22R', .97), ('22L', .03)]))),
         (.11, dict(JFK=([('22L', .92), ('22R', .08)], [('22R', .86), ('31L', .14)]), LGA=([('31', .8), ('13', .2)], [('31', .7), ('13', .3)]), EWR=([('22L', .98), ('22R', .02)], [('22R', .97), ('22L', .03)]))),
         (.075, dict(JFK=([('13L', 1)], [('13R', 1)]), LGA=([('22', .8), ('13', .2)], [('13', 1)]), EWR=([('22L', 1)], [('22R', 1)])))]


def bearing(a, b):
    (la1, lo1), (la2, lo2) = [(math.radians(v[0]), math.radians(v[1])) for v in (a, b)]
    return math.atan2(math.sin(lo2 - lo1) * math.cos(la2), math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1))


def far(a, b):
    (la1, lo1), (la2, lo2) = [(math.radians(v[0]), math.radians(v[1])) for v in (a, b)]
    return 6371 * 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))


where = lambda code: (PLACES[code]['lat'], PLACES[code]['lon'])


def ahead(code):
    """Minutes the clock at another airport is ahead of New York in October."""
    day = datetime.datetime(2026, 10, 21, 12); return (zoneinfo.ZoneInfo(PLACES[code]['tz']).utcoffset(day) - zoneinfo.ZoneInfo('America/New_York').utcoffset(day)).total_seconds() / 60


# ---- flights: [airport, kind, minute of the week on the runway, minutes from schedule or None if the time is ours, other airport, airline, type, number]
flights = []
for airport, other, kind, weekday, planned, real, airline, number, plane in read('flights_us_week')['rows']:
    day = weekday - 1
    if kind == 'arr' and planned - (30 + far(HOME[airport], where(other)) / 13.3) + ahead(other) < 0: day += 1   # it left the evening before
    late = (real - planned + 720) % 1440 - 720; flights.append([airport, kind, (day * 1440 + planned + late) % WEEK, late, other, airline, plane, number])

abroad = read('flights_other'); seen = abroad['foreign_arrivals_by_weekday_and_hour']
EUROPE, ASIA, NORTH = (400, 699), (700, 899), (900, 999)
def liking(area, kind, h):
    """How well an hour suits a route, from the usual flight times and time zones."""
    if EUROPE[0] <= area <= EUROPE[1]: return (1 if 11 <= h <= 20 else .25 if h in (10, 21, 22) else .03) if kind == 'arr' else (1 if 17 <= h <= 23 else .25 if h in (0, 8, 9, 16) else .03)
    if ASIA[0] <= area <= ASIA[1]: return (1 if 6 <= h <= 21 else .3) if kind == 'arr' else (1 if h >= 10 or h < 2 else .1)
    if NORTH[0] <= area <= NORTH[1]: return (1 if 8 <= h <= 22 else .02) if kind == 'arr' else (1 if 6 <= h <= 21 else .02)
    return (1 if h >= 11 or h < 6 else .3) if kind == 'arr' else (1 if 5 <= h <= 20 else .15)
room = {}
for a, v in abroad['airports'].items():
    room[a, 'arr'] = [sum(seen[a][d][h] for d in range(7)) + 1 if a in seen else (6 if 8 <= h <= 22 else 0) for h in range(24)]; room[a, 'dep'] = [7 * n + .3 for n in v['foreign_departures_by_hour_estimated']]
for airport, other, airline, area, october, june in sorted(abroad['routes'], key=lambda r: -r[4]):
    if airline in CARGO or airline not in AIRLINES: continue
    n = round(october * 7); plane = 'wide' if far(HOME[airport], where(other)) > 5600 else 'small' if airline in ('QK', 'P3', 'PD', 'YX', '9E') else 'narrow'
    for kind in ('arr', 'dep'):
        left = n
        while left > 0:   # one slot a day, kept through the week, for every daily flight
            fit = [max(.05, r) * liking(area, kind, h) for h, r in enumerate(room[airport, kind])]; h = random.choices(range(24), fit)[0]; minute = h * 60 + random.randrange(60); days = random.sample(range(7), min(7, left)); left -= len(days); room[airport, kind][h] -= len(days)
            for d in days: flights.append([airport, kind, (d * 1440 + minute + random.randint(-8, 12)) % WEEK, None, other, airline, plane, 0])

# ---- which way the airports are working, hour by hour
turns, spent, hour = [], [0] * len(FLOWS), 0
while hour < 168:
    k = max(range(len(FLOWS)), key=lambda i: FLOWS[i][0] * (hour + 9) - spent[i] - (1e9 if turns and turns[-1] == i else 0)); long = min(168 - hour, random.randint(6, 11)); turns += [k] * long; spent[k] += long; hour += long

# ---- the paths, and which one each flight takes
routes, paths, by_runway = read('paths')['rows'], [], collections.defaultdict(list)
for airport, kind, runway, side, _, seconds, pts in routes:
    x = y = 0; ends = [pts[0:2], None]; ends[1] = [sum(pts[0::4]), sum(pts[1::4])]; x, y = ends[0] if kind == 'arrival' else ends[1]; hx, hy = xy(*HOME[airport])
    by_runway[airport, 'arr' if kind == 'arrival' else 'dep', runway].append((math.atan2(x / 10 - hx, y / 10 - hy), len(paths))); paths.append([airport, 'arr' if kind == 'arrival' else 'dep', runway, seconds, pts])
last, used = {}, collections.Counter()
for f in sorted(flights, key=lambda f: f[2]):
    options = FLOWS[turns[f[2] // 60]][1][f[0]][f[1] == 'dep']; runway = random.choices([r for r, _ in options], [s for _, s in options])[0]
    if f[3] is None:   # planes using one runway keep their distance; only times that are ours may move
        while abs(f[2] - last.get((f[0], runway), -9)) < 1: f[2] += 1
    last[f[0], runway] = f[2]; f[2] %= WEEK; used[f[0], f[1], runway] += 1; to = bearing(HOME[f[0]], where(f[4]))
    f.append(min(by_runway[f[0], f[1], runway], key=lambda p: abs((p[0] - to + math.pi) % (2 * math.pi) - math.pi))[1])
# Two planes in the same minute on one runway get their own seconds.
flights.sort(key=lambda f: (f[2], f[0])); same = collections.Counter(); seconds = []
for f in flights: k = (f[0], paths[f[8]][2], f[2]); seconds.append(f[2] * 60 + same[k] * 28); same[k] += 1

# ---- the ground
pieces = json.load(open(pieces_file)); short = lambda pts: [v for p, q in zip([(0, 0)] + pts[:-1], pts) for v in (q[0] - p[0], q[1] - p[1])]; dm = lambda c: tuple(round(v * 10) for v in xy(c[1], c[0]))
airports, runways = {}, collections.defaultdict(dict)
for airport, name, x, y, hx, hy, long, wide, up, inset, *_ in read('runways')['rows']: runways[airport][name] = [x, y, round(hx, 5), round(hy, 5), long, wide, inset]
for a in HOME:
    mine = [p for p in pieces if p['airport'] == a]; gates = {}
    for p in mine:
        if p['cls'] == 'airport_gate': gates.setdefault(p['tags'].get('ref', '').replace(';', '/').split(' ')[0] or '?', dm(p['geo']['coordinates']))
    airports[a] = dict(name=NAMES[a], at=[round(v * 10) for v in xy(*HOME[a])], runways=runways[a], gates=[[k, *v] for k, v in sorted(gates.items())],
                       lines=[[{'runway': 0, 'taxiway': 1, 'taxilane': 2}[p['cls']], short([dm(c) for c in p['geo']['coordinates']])] for p in mine if p['cls'] in ('runway', 'taxiway', 'taxilane') and p['geo']['type'] == 'LineString'],
                       aprons=[short([dm(c) for c in p['geo']['coordinates'][0]]) for p in mine if p['cls'] == 'apron' and p['geo']['type'] == 'Polygon'])

# ---- gates: an arriving plane leaves again as the same airline's next departure where the times fit
gate, hold, stays = [0] * len(flights), [0] * len(flights), []; waiting = collections.defaultdict(list); shape = lambda p: 2 if p in WIDE or p == 'wide' else 0 if p in SMALL or p == 'small' else 1
for i, f in enumerate(flights):
    k = (f[0], f[5], shape(f[6]))
    if f[1] == 'arr': waiting[k].append(i); continue
    waiting[k] = [j for j in waiting[k] if f[2] - flights[j][2] < 260]; fit = [j for j in waiting[k] if f[2] - flights[j][2] > 55]
    if fit: j = fit[0]; waiting[k].remove(j); half = (flights[j][2] + f[2]) // 2; stays.append((flights[j][2] + 5, f[2] - 8, [j, i])); hold[j], hold[i] = half - flights[j][2], f[2] - half
    else: stays.append((f[2] - 50, f[2] - 8, [i])); hold[i] = 50
paired = {i for *_, who in stays for i in who}; stays += [(f[2] + 5, f[2] + 50, [i]) for i, f in enumerate(flights) if i not in paired]
for i, f in enumerate(flights):
    if i not in paired: hold[i] = 50
free, crowded = {a: [-1e9] * len(v['gates']) for a, v in airports.items()}, 0
for start, end, who in sorted(stays, key=lambda s: s[:2]):
    a, airline = flights[who[0]][0], flights[who[0]][5]; rule = next((r for names, r in PREFER[a] if airline in names), None); every = range(len(free[a])); first = [g for g in every if rule and rule(airports[a]['gates'][g][0])] or list(every)
    open_ = [g for g in first if free[a][g] < start] or [g for g in every if free[a][g] < start]
    if not open_: crowded += 1; open_ = [min(every, key=lambda g: free[a][g])]
    g = random.choice(open_); free[a][g] = end
    for i in who: gate[i] = g

# ---- write it down, one list per field so it packs well
lookup = lambda values: (lambda order: (order, {v: i for i, v in enumerate(order)}))(sorted(set(values)))
others, o = lookup(f[4] for f in flights); lines, l = lookup(f[5] for f in flights); types, t = lookup(f[6] for f in flights)
data = dict(week='19 to 25 October 2026', airports=airports, paths=paths, turns=turns, others=[[k, TOWNS.get(k) or PLACES[k]['city'] or PLACES[k]['name'], PLACES[k]['country']] for k in others], airlines=[[k, *AIRLINES[k]] for k in lines], types=[[k, shape(k)] for k in types],
            flights=dict(at=[b - a for a, b in zip([0] + seconds[:-1], seconds)], late=[f[3] if f[3] is not None else 9999 for f in flights], path=[f[8] for f in flights], other=[o[f[4]] for f in flights], airline=[l[f[5]] for f in flights], type=[t[f[6]] for f in flights], number=[f[7] for f in flights], gate=gate, hold=hold))
json.dump(data, open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(flights), 'flights,', len(paths), 'paths,', crowded, 'without a free gate,', round(len(json.dumps(data, separators=(',', ':'))) / 1024), 'KB')
real = {(a, r[0]): r[3:5] for a, v in read('runway_use')['airports'].items() for r in v['runways']}
for (a, kind, r), n in sorted(used.items()): print(f'{a} {kind} {r}: {n / sum(v for k, v in used.items() if k[:2] == (a, kind)):.2f}, really {real[a, r][kind == "dep"]:.2f}', end='; ')
print()
