"""Riders on the LIRR, Metro-North and PATH: per train on each stretch of line, and per station.

usage: python3 tools/rail_riders.py RAIL_JSON OUTSIDE_JSON DATA_DIR OUT_JSON      (run after build_rail.py; DATA_DIR is data/rail)

LIRR: average measured loads of October 2026, by stretch and hour. Metro-North: riders counted at 60th Street by line and
hour on one 2024 workday, shared over each train's stops by how many tickets each station sells; there is nothing for
weekends. PATH: riders counted under the Hudson by branch and hour the same day, shared over the stops by the 2025 gate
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
for date, services in rail['dates'].items():
    d = datetime.datetime.strptime(date, '%Y%m%d')
    if datetime.datetime(2027, 1, 4) <= d < datetime.datetime(2027, 1, 18):
        for s in services: kinds[s].add(DAYS[max(0, d.weekday() - 4)])
trains = []
for service, groups in rail['services'].items():
    for k, starts in groups:
        p, gaps = rail['profiles'][k]; route, _, way, _, stops, *_ = rail['patterns'][p]; before, after = ([plain(n) for n in v] for v in outside[p])
        for start in starts:
            t = [start]
            for g in gaps: t.append(t[-1] + g)
            for day in kinds[service]: trains.append((route, way, day, stops, t, before, after))

sums = collections.defaultdict(lambda: [[0] * 24, [0] * 24])   # (route, way, stop, stop, day) -> riders and trains by hour
def count(route, way, a, b, day, time, riders): v = sums[route, way, a, b, day]; h = time // 3600 % 24; v[0][h] += riders; v[1][h] += 1

# ---- LIRR: loads by stretch, matched on the two stations and the hour
data = read('lirr_train_loads.json'); code = {k: plain(v) for k, v in data['stations'].items()}; measured = collections.defaultdict(list)
for day, _, stops, times, _, seen, loads in data['trains']:
    if seen < (5 if day == 'weekday' else 2): continue   # a train measured once or twice can be a match day
    seq = [(code[s], t, v) for s, t, v in zip(stops, times, loads) if 'Facility' not in code.get(s, 'Facility')]; calls = tuple(s[0] for s in seq)
    for i in range(len(seq) - 1):
        if seq[i][2] is not None:
            h, m = map(int, seq[i][1].split(':')); measured[day, seq[i][0], seq[i + 1][0]].append((h * 60 + m, seq[i][2], calls))
unmatched = total = 0
for route, way, day, stops, t, before, after in trains:
    if not route.startswith('LI'): continue
    seq = [names[s] for s in stops]; real = [n for n in before] + [n for n in seq if n != '~edge'] + after; ends = (real[0], real[-1])
    for i in range(len(stops) - 1):
        a = before[-1] if seq[i] == '~edge' else seq[i]; b = after[0] if seq[i + 1] == '~edge' else seq[i + 1]; now = t[i] / 60 % 1440; total += 1
        near = [(abs(m - now), v, (calls[0], calls[-1]) == ends) for m, v, calls in measured.get((day, a, b), []) if abs(m - now) <= 40]
        if any(n[2] for n in near): near = [n for n in near if n[2]]
        if not near: unmatched += 1; continue
        w = [1 / (3 + n[0]) for n in near]; count(route, way, stops[i], stops[i + 1], day, t[i], sum(x * n[1] for x, n in zip(w, near)) / sum(w))
print(f'LIRR: {1 - unmatched / total:.0%} of stretches have a measured train within 40 minutes')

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
for route, way, day, stops, t, before, after in trains:
    seq = [names[s] for s in stops]
    if route.startswith('MN') and day == 'weekday' and 'Grand Central' in seq:
        inbound = way == 1; h = when(seq, t, {'Grand Central'}); riders, n = hub[LINES[route], 'Inbound' if inbound else 'Outbound']; full = riders[h] / n[h] if n[h] else 0
        part = {i: tickets.get(m, 0) for i, m in enumerate(seq) if m not in MAIN and m != '~edge'}; beyond = sum(tickets.get(m, 0) for m in before + after); of = beyond + sum(part.values())
        if not full or not of: continue
        for i in range(len(stops) - 1):
            share = (beyond + sum(v for j, v in part.items() if (j <= i if inbound else j > i))) / of; count(route, way, stops[i], stops[i + 1], day, t[i], full * share)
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
for (route, way, a, b, day), (n, c) in sums.items(): rows[route, way, a, b][DAYS.index(day)] = [round(x / y) if y else 0 for x, y in zip(n, c)]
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
