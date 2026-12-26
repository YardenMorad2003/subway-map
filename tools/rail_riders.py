"""Riders on the LIRR, Metro-North and PATH: per train on each stretch of line, and per station.

usage: python3 tools/rail_riders.py RAIL_JSON OUTSIDE_JSON DATA_DIR OUT_JSON      (run after build_rail.py; DATA_DIR is data/rail)

LIRR: average measured loads of October 2026, by stretch and hour; where a stretch wasn't measured, the nearest measured
trains that leave the same station or arrive at the next one, or, for the diesel trains in the east, ticket sales. Metro-North: riders counted at 60th Street by line and hour on
one 2024 workday, shared over each train's stops by how many tickets each station sells. For weekends there is a 2024 count by
line and day but not by hour, so the hours follow the LIRR's weekend trains. Trains that only run on a branch carry the riders
its stations' tickets suggest. Its lines west of the Hudson are in rail_loads.py. PATH: riders counted under the Hudson by branch and hour the same day, shared over the stops by the 2025 gate
counts, which also give Saturdays and Sundays. All of these are estimates for a typical train.
"""
import collections
import datetime
import json
import sys

rail_file, outside_file, folder, out = sys.argv[1:5]
rail, outside = json.load(open(rail_file)), json.load(open(outside_file)); read = lambda f: json.load(open(f'{folder}/{f}'))
DAYS = ('weekday', 'saturday', 'sunday'); plain = lambda s: s.replace(' Avenue', ' Av').replace(' Av.', ' Av').replace(' Boulevard', ' Blvd').replace(' St.', ' St').replace(' Street', ' St').replace('World Trade Center', 'WTC').strip()
names = [plain('Newark' if s[0].startswith('PA') and s[1] == 'Newark Penn Station' else s[1]) for s in rail['stations']]   # the PATH counts call it Newark

# ---- every train once per kind of day, with the hour it passes each stop
kinds = collections.defaultdict(set)
extra = collections.defaultdict(set)   # timetables outside those two weeks, such as the holidays
for date, services in rail['dates'].items():
    d = datetime.datetime.strptime(date, '%Y%m%d'); usual = datetime.datetime(2027, 1, 4) <= d < datetime.datetime(2027, 1, 18)
    for s in services: (kinds if usual else extra)[s].add(DAYS[max(0, d.weekday() - 4)])
trains, holiday = [], []
for service, groups in rail['services'].items():
    for k, starts in groups:
        p, gaps = rail['profiles'][k]; route, _, way, _, stops, *_ = rail['patterns'][p]; before, after = ([plain(n) for n in v] for v in outside[p])
        for start in starts:
            t = [start]
            for g in gaps: t.append(t[-1] + g)
            for day in kinds[service]: trains.append((route, way, day, stops, t, before, after))
            for day in extra[service] - kinds[service] if route[:2] in ('LI', 'MN') else (): holiday.append((route, way, day, stops, t, before, after))

sums, spare = (collections.defaultdict(lambda: [[0] * 24, [0] * 24]) for _ in range(2))   # (route, way, stop, stop, day) -> riders and trains by hour; spare is for the holiday timetables
def count(route, way, a, b, day, time, riders, into=sums): v = into[route, way, a, b, day]; h = time // 3600 % 24; v[0][h] += riders; v[1][h] += 1

CITY = {'Penn Station', 'Grand Central', 'Atlantic Terminal', 'Long Island City', 'Hunterspoint Av', 'Woodside', 'Jamaica'}
towards = lambda calls: calls[-1] in CITY   # whether a train ends in the city
# ---- LIRR: loads by stretch, matched on the two stations and the hour
data = read('lirr_train_loads.json'); code = {k: plain(v) for k, v in data['stations'].items()}; measured = collections.defaultdict(list)
for day, _, stops, times, _, seen, loads in data['trains']:
    if seen < (5 if day == 'weekday' else 2): continue   # a train measured once or twice can be a match day
    seq = [(code[s], t, v) for s, t, v in zip(stops, times, loads) if 'Facility' not in code.get(s, 'Facility')]; calls = tuple(s[0] for s in seq)
    for i in range(len(seq) - 1):
        if seq[i][2] is not None:
            h, m = map(int, seq[i][1].split(':')); measured[day, seq[i][0], seq[i + 1][0]].append((h * 60 + m, seq[i][2], calls))
leaving, arriving = collections.defaultdict(list), collections.defaultdict(list)   # the same loads by where the stretch begins, and by where it ends
for (day, a, b), some in measured.items():
    for m, v, calls in some: way = calls.index(a) < calls.index(b) and towards(calls); leaving[day, a, way].append((m, v)); arriving[day, b, way].append((m, v))
def closest(some, now, reach):
    """The average of the measured trains nearest in time, the nearest counting most."""
    near = sorted((min(abs(m - now), 1440 - abs(m - now)), v) for m, v in some)[:3]; near = [n for n in near if n[0] <= reach]
    return sum(v / (5 + d) for d, v in near) / sum(1 / (5 + d) for d, _ in near) if near else None
terminals = read('lirr_terminals_by_hour.json')['rows']
def fuller(day, inbound):
    """How full the LIRR's trains at its two large terminals are each hour, against the day's average."""
    rows = [r for r in terminals if r['days'] == day and (r['way'] == 'arrive') == inbound and r['terminal'] in ('Penn Station', 'Grand Central')]; n, k = ([sum(r[f][h] or 0 for r in rows) for h in range(24)] for f in ('riders', 'trains')); return [(n[h] + 50) / (k[h] + .2) / (sum(n) / sum(k)) if k[h] else 1 for h in range(24)]
full_by = {(day, inbound): fuller(day, inbound) for day in DAYS for inbound in (True, False)}
tally = collections.Counter(); sales = {plain(s[1]): s[6] / 340 for s in read('station_riders.json')['stations'] if s[0] == 'LIRR'}; often = collections.Counter()   # tickets a day, counting a weekend day as a little under half a workday
for route, way, day, stops, *_ in trains:
    if route.startswith('LI'):
        for s in stops: often[names[s], way, day] += 1
def by_tickets(seq, way, day, i):
    """Riders after stop i from the stations further out, a day's worth shared over the trains that call there: for the diesel trains in the east, which have no counters."""
    out = [m for m in (seq[i + 1:] if way == 0 else seq[:i + 1]) if m not in CITY]; return sum(sales.get(m, 0) * (1 if day == 'weekday' else .6) / max(1, often[m, way, day]) for m in out)
for into, some in ((sums, trains), (spare, holiday)):
    for route, way, day, stops, t, before, after in some:
        if not route.startswith('LI'): continue
        seq = [names[s] for s in stops]; real = [n for n in before] + [n for n in seq if n != '~edge'] + after; ends, in_ = (real[0], real[-1]), towards(real); load = []
        for i in range(len(stops) - 1):
            a = before[-1] if seq[i] == '~edge' else seq[i]; b = after[0] if seq[i + 1] == '~edge' else seq[i + 1]; now = t[i] / 60 % 1440
            near = [(abs(m - now), v, (calls[0], calls[-1]) == ends) for m, v, calls in measured.get((day, a, b), []) if abs(m - now) <= 40]
            if any(n[2] for n in near): near = [n for n in near if n[2]]
            if near: w = [1 / (3 + n[0]) for n in near]; load.append(sum(x * n[1] for x, n in zip(w, near)) / sum(w)); tally['measured'] += 1; continue
            guess = closest([(m, v) for m, v, _ in measured.get((day, a, b), [])], now, 120)
            if guess is None: both = [v for v in (closest(leaving[day, a, in_], now, 90), closest(arriving[day, b, in_], now, 90)) if v is not None]; guess = sum(both) / len(both) if both else None
            tally['nearby' if guess is not None else 'none'] += 1; load.append(guess)
        for i, v in enumerate(load):
            if v is None: v = by_tickets(seq, way, day, i) * full_by[day, in_][t[-1 if in_ else 0] // 3600 % 24]
            count(route, way, stops[i], stops[i + 1], day, t[i], v, into)
print('LIRR stretches (none means from ticket sales):', dict(tally))

# ---- Metro-North and PATH: riders at the edge of Manhattan, shared over the stops
hub = {(r['line'], r['direction']): (r['riders'], r['trains']) for r in read('hub_bound_rail_2024.json')['rows']}
LINES = {'MN1': 'Metro-North Hudson Line', 'MN2': 'Metro-North Harlem Line', **{f'MN{i}': 'Metro-North New Haven Line' for i in (3, 4, 5, 6)}}
tickets = {plain(s[1]): s[6] for s in read('station_riders.json')['stations'] if s[0] == 'MNR'}
gates = {plain(s['station'].replace('St.', 'Street')): s for s in read('path_riders.json')['hourly']['stations']}; NEW_YORK = {plain(s) for s in ('Christopher Street', '9th Street', '14th Street', '23rd Street', '33rd Street', 'WTC')}
MAIN = {'Grand Central', plain('Harlem-125 St')}; crossing = collections.Counter()
branch = lambda seq: 'PATH to and from World Trade Center' if 'WTC' in seq else 'PATH to and from 33rd Street'
def when(seq, t, city):   # the hour a train crosses into or out of the city
    inside = [i for i, n in enumerate(seq) if n in city]; return t[inside[0] if inside[0] else inside[-1]] // 3600 % 24
for route, way, day, stops, t, *_ in trains:
    seq = [names[s] for s in stops]
    if route.startswith('PA'): crossing[branch(seq), way, day, when(seq, t, NEW_YORK)] += 1
WEEKEND = {'Metro-North Hudson Line': (29017, 23602), 'Metro-North Harlem Line': (27782, 21773), 'Metro-North New Haven Line': (46087, 37670)}   # riders at Grand Central on a Saturday and a Sunday in fall 2024, both ways: https://www.mta.info/document/170821, table 7
WORKDAY = {line: sum(sum(hub[line, w][0]) for w in ('Inbound', 'Outbound')) for line in WEEKEND}; grand = collections.Counter()
main = lambda route, seq: route.startswith('MN') and 'Grand Central' in seq
for route, way, day, stops, t, *_ in trains:
    seq = [names[s] for s in stops]
    if main(route, seq): grand[LINES[route], way, day] += full_by[day, way == 1][when(seq, t, {'Grand Central'})]
calls = collections.Counter()   # (station, way, day) -> trains, to share a branch's riders between its own trains and those to Grand Central
for route, way, day, stops, *_ in trains:
    if route.startswith('MN'):
        for s in stops: calls[names[s], way, day] += 1
part_of = {day: {line: 1 if day == 'weekday' else WEEKEND[line][DAYS.index(day) - 1] / WORKDAY[line] for line in WEEKEND} for day in DAYS}
def metro_north(route, way, day, stops, t, before, after, into):
    seq = [names[s] for s in stops]; inbound = way == 1; line = LINES[route]
    if 'Grand Central' in seq:
        h = when(seq, t, {'Grand Central'})
        if day == 'weekday': riders, n = hub[line, 'Inbound' if inbound else 'Outbound']; full = riders[h] / n[h] if n[h] else sum(riders) / sum(n) * .5
        else: full = WEEKEND[line][DAYS.index(day) - 1] / 2 * full_by[day, inbound][h] / grand[line, way, day]
        part = {i: tickets.get(m, 0) for i, m in enumerate(seq) if m not in MAIN and m != '~edge'}; beyond = sum(tickets.get(m, 0) for m in before + after); of = beyond + sum(part.values())
        if not of: part = {i: 1 for i, m in enumerate(seq) if m != 'Grand Central'}; of = len(part)   # the short trips to Harlem and Yankee Stadium
        for i in range(len(stops) - 1): count(route, way, stops[i], stops[i + 1], day, t[i], full * (beyond + sum(v for j, v in part.items() if (j <= i if inbound else j > i))) / of, into)
        return
    # Trains that stay on a branch: riders of the stations on the far side of each stretch, a day's worth shared over the trains that call there.
    year = 250 + 56 * part_of['saturday'][line] + 59 * part_of['sunday'][line]; h = t[len(t) // 2] // 3600 % 24; weight = full_by[day, inbound][h]
    one = [tickets.get(m, 0) / year * part_of[day][line] / max(1, calls[m, way, day]) * weight for m in seq]
    if tickets.get(seq[-1 if inbound else 0], 0) > max([tickets.get(m, 0) for m in (seq[:-1] if inbound else seq[1:])] + [0]): one[-1 if inbound else 0] = 0   # the junction itself
    for i in range(len(stops) - 1): count(route, way, stops[i], stops[i + 1], day, t[i], sum(one[:i + 1] if inbound else one[i + 1:]), into)
for into, some in ((sums, trains), (spare, holiday)):
    for route, way, day, stops, t, before, after in some:
        if route.startswith('MN'): metro_north(route, way, day, stops, t, before, after, into)
for route, way, day, stops, t, before, after in trains:
    seq = [names[s] for s in stops]
    if route.startswith('PA'):
        inbound = way == 0; line = branch(seq); h = when(seq, t, NEW_YORK); riders, _ = hub[line, 'Inbound' if inbound else 'Outbound']; city = [n for n in gates if n in NEW_YORK and (n == 'WTC') == ('WTC' in line or 'World' in line)]
        gate = lambda n, way_, d=day: gates[n][d + way_][h]; side = 'Out' if inbound else 'In'
        usual = sum(gate(n, side, 'weekday') for n in city); full = riders[h] * sum(gate(n, side) for n in city) / usual / crossing[line, way, day, h] if usual else 0
        weigh = lambda n: gate(n, side if n in NEW_YORK else 'In' if inbound else 'Out'); home, work = [i for i, n in enumerate(seq) if n not in NEW_YORK], [i for i, n in enumerate(seq) if n in NEW_YORK]
        H, W = sum(weigh(seq[i]) for i in home) or 1, sum(weigh(seq[i]) for i in work) or 1
        for i in range(len(stops) - 1):
            on = sum(weigh(seq[j]) for j in (home if inbound else work) if j <= i) / (H if inbound else W); off = sum(weigh(seq[j]) for j in (work if inbound else home) if j <= i) / (W if inbound else H)
            count(route, way, stops[i], stops[i + 1], day, t[i], full * max(0, on - off))

rows = collections.defaultdict(lambda: [[0] * 24 for _ in DAYS])
for route, way, a, b, day in {**sums, **spare}:
    (n, c), (n2, c2) = (v.get((route, way, a, b, day), [[0] * 24] * 2) for v in (sums, spare)); rows[route, way, a, b][DAYS.index(day)] = [round(x / y) if y else round(p / q) if q else 0 for x, y, p, q in zip(n, c, n2, c2)]
ids = [s[0] for s in rail['stations']]; loads = [[r, w, ids[a], ids[b], *v] for (r, w, a, b), v in rows.items()]

# ---- stations: PATH's gate counts by hour, the others' boardings in a year
sold = {({'LIRR': 'LI', 'MNR': 'MN'}[s[0]], plain(s[1])): s[6] for s in read('station_riders.json')['stations']}; stations, missing = {}, []
for s, n in zip(rail['stations'], names):
    if n == '~edge': continue
    if s[0].startswith('PA'): stations[s[0]] = {'hours': [gates[n][d + 'In'] for d in DAYS]}
    elif (s[0][:2], n) in sold: stations[s[0]] = {'year': round(sold[s[0][:2], n], -3 if sold[s[0][:2], n] < 1e6 else -5)}
    else: missing.append(n)
json.dump({'loads': loads, 'stations': stations}, open(out, 'w'), separators=(',', ':'))
print(f'{len(loads)} stretches, {len(stations)} stations, none for {missing}, {len(open(out).read()) // 1024} KB')
top = {}
for r, w, a, b, *v in loads: top[r[:2]] = max(top.get(r[:2], (0,)), (max(v[0]), r, rail['stations'][ids.index(a)][1], rail['stations'][ids.index(b)][1], v[0].index(max(v[0]))))
print('fullest:', top)
