"""Riders on Amtrak and NJ Transit: per train on each stretch of line, and per station. Adds them to rail_riders.json.

usage: python3 tools/rail_loads.py RAIL_JSON OUTSIDE_JSON DATA_DIR AMTRAK_GTFS_DIR RIDERS_JSON      (run after rail_riders.py; DATA_DIR is data/rail)

Neither railroad publishes riders per train, so all of this is an estimate, made the same way for both:
1. Published riders per station are turned into trips between pairs of stations. The trips add up to every station's figure and
   to the published mix of trip lengths (Amtrak), or to the count at the tunnels into Manhattan (NJ Transit).
2. Each pair's trips are shared among the trains that call at both stations. A train gets more of them at hours when the count
   at the tunnels (New York Metropolitan Transportation Council, one business day in fall 2024) found fuller trains.
Published: Amtrak riders by route (2026) and by route and station (2024), NJ Transit weekday boardings by station (2024) and riders by line
and kind of day. Not known, and so guessed: how Amtrak's riders differ by day of the week (we assume they don't), where NJ Transit riders
get off, and which riders change trains where. Light rail by station has no named source and is only used after scaling to the published totals.
"""
import collections
import csv
import datetime
import json
import math
import re
import sys

rail_file, outside_file, folder, gtfs, out = sys.argv[1:6]
rail, outside = json.load(open(rail_file)), json.load(open(outside_file)); read = lambda f: json.load(open(f'{folder}/{f}'))
DAYS = ('weekday', 'saturday', 'sunday'); PER_WEEK = (5, 1, 1); names = [s[1] for s in rail['stations']]
amtrak, tunnels, njt = read('amtrak_riders.json'), read('amtrak_by_hour_2024.json')['rows'], read('njt_riders.json')

# ---- every train once per kind of day, and on what share of those days it runs (two ordinary weeks of January 2027)
shares, dates = collections.defaultdict(collections.Counter), collections.Counter()
for date, services in rail['dates'].items():
    d = datetime.datetime.strptime(date, '%Y%m%d')
    if datetime.datetime(2027, 1, 4) <= d < datetime.datetime(2027, 1, 18):
        kind = DAYS[max(0, d.weekday() - 4)]; dates[kind] += 1
        for s in services: shares[s][kind] += 1


class Train:
    """One departure: its stops by name, those beyond the map included, and which of them are on the map."""
    def __init__(self, route, way, day, share, stops, times, before, after):
        self.route, self.way, self.day, self.share, self.stops, self.times = route, way, day, share, stops, times; own = [names[s] for s in stops]
        self.first, self.last = own[0] == '~edge', own[-1] == '~edge'; self.calls = before + own[self.first:len(own) - self.last] + after
        if route == 'NJ6': self.calls = [n.replace('Middletown', 'Middletown, New York') for n in self.calls]   # the other one is on the Coast Line
        self.at = len(before) - self.first; self.load = [0.0] * (len(self.calls) - 1); self.weight = 1.0; self.room = 0   # room: how many people fit, where that sets a limit

    def hour(self, name):
        """The hour at a station on the map, or at the nearest end when the train doesn't call there."""
        own = [names[s] for s in self.stops]; return self.times[own.index(name) if name in own else -1 if self.way == INBOUND.get(self.route[:2]) else 0] // 3600 % 24


INBOUND = {'NJ': 0}; trains = []
for service, groups in rail['services'].items():
    for k, starts in groups:
        p, gaps = rail['profiles'][k]; route, _, way, _, stops, *_ = rail['patterns'][p]
        if route[:2] not in ('NJ', 'AM'): continue
        for start in starts:
            t = [start]
            for g in gaps: t.append(t[-1] + g)
            for day, n in shares[service].items(): trains.append(Train(route, way, day, n / dates[day], stops, t, *map(list, outside[p])))


def fill(trips, among, adjust=None):
    """Share each pair's trips per week among the trains that serve it, by weight. Trains that get too full then hand some to the others;
    adjust can correct the weights as well."""
    serving = collections.defaultdict(list)
    for t in among:
        for i, a in enumerate(t.calls):
            for j in range(i + 1, len(t.calls)): serving[a, t.calls[j]].append((t, i, j))
    lost, already = 0, {t: t.load[:] for t in among}
    for again in range(12):
        lost = 0
        for t in among: t.load = already[t][:]
        for (a, b), n in trips.items():
            found = serving.get((a, b), ()); total = sum(t.share * PER_WEEK[DAYS.index(t.day)] * t.weight for t, _, _ in found)
            if not total: lost += n; continue
            for t, i, j in found:
                each = n * t.weight / total
                for s in range(i, j): t.load[s] += each
        if adjust: adjust()
        for t in among:
            if t.room and max(t.load) > t.room: t.weight *= max(.5, t.room / max(t.load))
    return lost


def fit(margins, allowed, seed, bands=None, rounds=200):
    """Trips between pairs, both ways together, that add up to every station's figure and, if given, to the mix of trip lengths."""
    pairs = {p: seed(*p) for p in allowed}; of = collections.defaultdict(list)
    for a, b in pairs: of[a].append((a, b)); of[b].append((a, b))
    for _ in range(rounds):
        if bands:
            for inside, share in bands:
                mine = [p for p in pairs if inside(*p)]; now = sum(pairs[p] for p in mine); all_ = sum(pairs.values())
                if now and share: k = share * all_ / now; pairs.update({p: pairs[p] * k for p in mine})
        for s, m in margins.items():
            now = sum(pairs[p] for p in of[s])
            if now: k = m / now; pairs.update({p: pairs[p] * k for p in of[s]})
    return pairs


# ---- Amtrak
CALLED = {'Penn Station': 'New York', 'Newark Penn Station': 'Newark', 'Newark Airport': 'Newark-EWR', 'Princeton Junction': 'Princeton Jct.', 'Washington Union Station': 'Washington', 'Baltimore Penn Station': 'Baltimore', 'Bwi Thurgood Marshall Airport Station': 'BWI Airport',
          'Kingston': 'West Kingston', 'Buffalo': 'Buffalo--Exch St', 'Buffalo Depew Station': 'Buffalo', 'Syracuse Regional Transportation Center': 'Syracuse', 'Richmond Staples Mill Road': 'Richmond', 'Richmond Main Street': 'Richmond--Main St', 'Raleigh Union Station': 'Raleigh', 'Selma': 'Selma--Smithfield',
          'Cornwells Heights': 'Cornwells Hgts', 'North Philadelphia': 'N. Philadelphia', 'Niagara Falls': 'Niagara Falls NY', 'Chicago Union Station': 'Chicago', 'Cincinnati Union Terminal': 'Cincinnati', 'New Orleans Union Passenger Terminal': 'New Orleans', 'Meridian Union Station': 'Meridian',
          'Montreal Central Station': 'Montreal', 'St-Lambert': 'St. Lambert', 'Essex Junction-Burlington': 'Essex Jct.', 'Montpelier-Berlin': 'Montpelier', 'White River Junction': 'White River Jct.', 'Windsor-Mt. Ascutney': 'Windsor--Mt. Ascutney', 'White Sulphur Springs': 'Wht Sulphur Spgs', 'South Portsmouth': 'S. Portsmouth',
          'Deland': 'DeLand', 'Ferrisburgh': 'Vergennes', 'Burke Centre': 'Burke'}
short = lambda n: re.sub(r' Amtrak( Station)?$', '', n); where = collections.defaultdict(list)
for r in csv.DictReader(open(f'{gtfs}/stops.txt', encoding='utf-8-sig')):
    n = {'Ny Moynihan Train Hall At Penn Station': 'Penn Station', 'Newark Liberty International Airport': 'Newark Airport', 'Newark': 'Newark Penn Station'}.get(short(r['stop_name'].strip()), short(r['stop_name'].strip()))
    where[CALLED.get(n, n)].append((float(r['stop_lat']), float(r['stop_lon'])))
miles = lambda p, q: math.hypot((p[0] - q[0]) * 69, (p[1] - q[1]) * 69 * math.cos(math.radians((p[0] + q[0]) / 2)))
ours = [t for t in trains if t.route.startswith('AM')]; label = lambda t: rail['routes'][t.route]['name']
for t in ours:
    t.calls = [CALLED.get(n, n) for n in t.calls]
    for i in range(len(t.calls) - 1):   # two stations are called Boston: Back Bay is the one nearer Route 128
        if t.calls[i] == t.calls[i + 1] == 'Boston': t.calls[i if i else 1] = 'Back Bay'
    if t.calls[0] == 'New Haven-State St' or 'New Haven-State St' in t.calls: where['New Haven-State St'] = [(41.3047, -72.9218)]
    spots = []   # some town names come up twice, so take the one nearest to New York's side of the last stop
    for n in t.calls: spots.append(min(where.get(n) or where['Boston'], key=lambda p: miles(p, spots[-1] if spots else (40.75, -73.99))))
    t.mile = [0]
    for p, q in zip(spots, spots[1:]): t.mile.append(t.mile[-1] + miles(p, q) * 1.08)   # the track isn't straight

def fuller(crossings, way):
    """How full trains were each hour against the day's average, over three hours because there are few of them."""
    rows = [r for r in tunnels if r['direction'] == way and any(c in r['crossing'] for c in crossings)]; n, k = ([sum(r[f][h] for r in rows) for h in range(24)] for f in ('riders', 'trains')); mean = sum(n) / sum(k)
    return [(sum(n[(h + d) % 24] for d in (-1, 0, 1)) + mean) / (sum(k[(h + d) % 24] for d in (-1, 0, 1)) + 1) / mean for h in range(24)]
for t in ours:
    if t.day != 'weekday' or 'New York' not in t.calls: continue
    north = any(n in t.calls for n in ('Yonkers', 'Croton-Harmon', 'Poughkeepsie', 'Albany-Rensselaer')); h = t.hour('Penn Station')
    t.weight = fuller(['Empire'] if north else ['East River', 'Hudson River'], ('Inbound' if t.way else 'Outbound') if north else 'Outbound')[h]

# Seats on a usual train: the seat miles Amtrak reports for a route, over the miles its trains run in a year.
detail, newest = amtrak['route_detail_fy2024']['rows'], amtrak['routes_fy2026']['rows']
CORRIDOR = {'Boston', 'Back Bay', 'Route 128', 'Providence', 'New Haven', 'Springfield', 'New York', 'Newark', 'Trenton', 'Philadelphia', 'Wilmington', 'Baltimore', 'BWI Airport', 'Washington'}   # where the Northeast Regional's own figures apply
def seats(key, among, ends=None):
    run = 0
    for t in among:
        at = [m for n, m in zip(t.calls, t.mile) if not ends or n in ends]; run += (at[-1] - at[0] if at else 0) * t.share * PER_WEEK[DAYS.index(t.day)] * 52.18
    n = sum(newest[k]['seat_miles_millions'] for k in key) * 1e6 / run; return n

only = lambda *lines: [t for t in ours if label(t) in lines]
to = lambda city: [t for t in only('Northeast Regional') if city in (t.calls[0], t.calls[-1])]
regional = only('Northeast Regional', 'Vermonter', 'Carolinian')   # these two carry the Northeast Regional's riders between Washington and New Haven as well
POOLS = {'Acela': (only('Acela'), 'Acela'), 'Northeast Regional': (regional, 'Northeast Regional'), 'Keystone': (only('Keystone Service'), 'Keystone'),
         'Empire Service and Maple Leaf': (only('Empire Service', 'Maple Leaf'), ('Empire Service (New York-Albany)', 'Maple Leaf and Empire West')), 'Virginia: Roanoke': (to('Roanoke'), 'Virginia: Roanoke'),
         'Virginia: Newport News': (to('Newport News'), 'Virginia: Newport News'), 'Virginia: Norfolk': (to('Norfolk'), 'Virginia: Norfolk'), 'Virginia: Richmond': (to('Richmond'), 'Virginia: Richmond'),
         **{n: (only(n), n) for n in ('Ethan Allen Express', 'Vermonter', 'Adirondack', 'Pennsylvanian', 'Carolinian', 'Lake Shore Limited', 'Palmetto', 'Silver Meteor', 'Silver Star', 'Crescent', 'Cardinal')}}
ROOM = {'Northeast Regional': seats(['Northeast Regional'], regional, CORRIDOR), 'Empire Service': seats(['Empire Service (New York-Albany)', 'Maple Leaf and Empire West'], only('Empire Service', 'Maple Leaf')),
        'Acela': amtrak['seats_per_train']['acela_old'], **{n: seats([n], only(n)) for n in ('Lake Shore Limited', 'Palmetto', 'Silver Meteor', 'Crescent')}}
# For the rest Amtrak seems to report only part of the train's trip, so these come from a 2014 estimate by train length.
older = amtrak['seats_per_train']['estimates_2014']; ROOM.update({n: older[k] for n, k in (('Keystone Service', 'Keystone'), ('Ethan Allen Express',) * 2, *((n, n) for n in ('Adirondack', 'Vermonter', 'Pennsylvanian', 'Carolinian', 'Cardinal', 'Silver Star'))) if k in older}); ROOM['Amtrak Hartford Line'] = 317
ROOM['Maple Leaf'], ROOM['Valley Flyer'] = ROOM['Empire Service'], ROOM['Amtrak Hartford Line']; print('seats', {k: round(v) for k, v in ROOM.items()})
def mix(name, apart):
    bands = []
    for band, share in detail[name]['trips_by_length_percent'].items():
        low, high = (int(band[:-1]), 1e9) if '+' in band else map(int, band.split('-')); bands.append((lambda a, b, low=low, high=high: low <= apart[a, b] < high + 1, share / 100))
    return bands
def add(name, among, margins, riders, bands=True):
    apart = {}
    for t in among:
        for i, a in enumerate(t.calls):
            for j in range(i + 1, len(t.calls)):
                b = t.calls[j]
                if a in margins and b in margins: apart[tuple(sorted((a, b)))] = t.mile[j] - t.mile[i]
    pairs = fit(margins, apart, lambda a, b: margins[a] * margins[b], mix(name, apart) if bands else None); k = riders / sum(pairs.values()) / 2 / 52.18
    lost = fill({q: n * k for (a, b), n in pairs.items() for q in ((a, b), (b, a))}, among); left = [s for s in margins if not any(s in p for p in apart)]
    print(f'{name}: {riders:,.0f} riders a year on {sum(t.share * PER_WEEK[DAYS.index(t.day)] for t in among):.0f} trains a week, trips of {sum(apart[p] * n for p, n in pairs.items()) / sum(pairs.values()):.0f} miles{", lost " + format(lost * 52, ".0f") if lost > 1 else ""}{", no trains to " + ", ".join(left) if left else ""}')
for t in ours: t.room = ROOM.get(label(t), 0)
for name, (among, key) in reversed(POOLS.items()):   # long-distance riders first, so the Northeast Regional's fill what is left
    if not among: continue
    now = sum(newest[k]['riders'] for k in ([key] if isinstance(key, str) else key) if k in newest) or detail[name]['passengers_fy2024']; add(name, among, detail[name]['stations_fy2024'], now)
springfield = {'New Haven': 245000, 'Hartford': 226313 - detail['Northeast Regional']['stations_fy2024'].get('Hartford', 0), 'Springfield': 226313, 'Meriden': 60000, 'Windsor Locks': 40000, 'Berlin': 45000, 'Wallingford': 35000, 'Windsor': 25000, 'New Haven-State St': 25000}   # no figures by station for the smaller ones: our guess
add('New Haven to Springfield', only('Amtrak Hartford Line', 'Valley Flyer'), springfield, newest['New Haven-Springfield']['riders'], False)

stations = {}
both = {**{k: v for k, v in amtrak['stations_fy2025_beyond_map'].items()}, **{v['name']: v['on_and_off'] for v in amtrak['stations_fy2025_on_map'].values()}}; both['Philadelphia'] = both.pop('Philadelphia 30th St'); both['N. Philadelphia'] = both.pop('North Philadelphia'); both['Cornwells Hgts'] = both.pop('Cornwells Heights')
for s in rail['stations']:
    if s[0].startswith('AM') and CALLED.get(s[1], s[1]) in both: n = both[CALLED.get(s[1], s[1])] / 2; stations[s[0]] = {'year': int(round(n, -3 if n > 1e4 else -2))}

# ---- NJ Transit's trains
ALSO = {'New York Penn': 'Penn Station', 'Newark Penn': 'Newark Penn Station', 'Secaucus Jct': 'Secaucus Junction', 'Jersey Ave': 'Jersey Avenue', 'Princeton Jct': 'Princeton Junction', 'Newark Broad St.': 'Newark Broad Street', 'Mountain Station': 'Mountain', 'Convent': 'Convent Station', 'Watsessing': 'Watsessing Avenue',
        'Montclair State U.': 'Montclair State University', 'Wayne Route 23': 'Wayne-Route 23', 'Ramsey Main St.': 'Ramsey', 'Glen Rock': 'Glen Rock Main Line'}
rows = [r for r in njt['station_weekday_boardings']['rows'] if r['line'] != 'ACL']; line_of = {ALSO.get(r['station'], r['station']): r['line'] for r in rows}; boards = {ALSO.get(r['station'], r['station']): r['jul_sep_2024'] for r in rows}
heavy = [t for t in trains if t.route.startswith('NJ') and t.route not in ('NJ4', 'NJ13', 'NJ9')]; known = {n for t in heavy for n in t.calls}
Q = 'Secaucus Junction'; whole = boards[Q]; boards[Q] = njt['busiest_stations_weekday_boardings_fy2025']['Secaucus Jct']   # without people changing trains
# Metro-North's stations west of the Hudson: people travelling towards the city on a weekday and on a weekend day in 2017 (https://www.mta.info/document/29041), scaled to each line's riders in 2024 (https://www.mta.info/document/170821)
WEST = {'PJ': (589453 / 965666, {'Port Jervis': (83, 155), 'Otisville': (18, 16), 'Middletown, New York': (269, 163), 'Campbell Hall': (110, 25), 'Salisbury Mills-Cornwall': (355, 89), 'Harriman': (561, 120), 'Tuxedo': (116, 117), 'Sloatsburg': (44, 40)}),
        'PV': (495890 / 650153, {'Spring Valley': (146, 130), 'Nanuet': (577, 173), 'Pearl River': (460, 180)})}
for line, (scale, some) in WEST.items(): line_of.update(dict.fromkeys(some, line)); boards.update({n: v[0] * scale for n, v in some.items()})
west = {n for _, some in WEST.values() for n in some}; print('NJ Transit stations without a figure:', sorted(known - set(boards)))
boards = {n: v for n, v in boards.items() if n in known}; HUBS = [Q, 'Newark Penn Station', 'Newark Broad Street', 'Summit', 'Princeton Junction', 'Long Branch', 'Dover', 'Hoboken', 'Rahway']
boards['Lyndhurst'] += next(r['jul_sep_2024'] for r in rows if r['station'] == 'Kingsland')   # closed since, and replaced by the new Lyndhurst station
boards['Glen Rock Boro Hall'] = boards['Glen Rock Main Line'] = boards['Glen Rock Main Line'] / 2; line_of['Glen Rock Boro Hall'] = 'MLBC'   # counted as one
served = {day: collections.defaultdict(dict) for day in DAYS}   # day -> pair -> its trains
for t in heavy:
    for i, a in enumerate(t.calls):
        for b in t.calls[i + 1:]: served[t.day][a, b][t] = t.share
place = {'Middletown, New York' if s[1] == 'Middletown' and s[6] == ['NJ6'] else s[1]: (s[2] / 10, s[3] / 10) for s in rail['stations'] if s[0].startswith('NJ')}; apart = lambda a, b: math.dist(place[a], place[b])
def ways(a, b, day='weekday'):
    """Direct trains if there are enough, otherwise also the best place to change, shared by how many trains there are."""
    of = served[day]; many = lambda x, y, but=(): sum(v for t, v in of[x, y].items() if t not in but) if (x, y) in of else 0; n = min(many(a, b), many(b, a))
    if n >= 12: return {None: 1}
    own = of.get((a, b), {}); best = max(((min(many(a, h, own), many(h, b, own)) / (1 + max(0, apart(a, h) + apart(h, b) - apart(a, b)) / 5000), h) for h in HUBS if h not in (a, b)), default=(0, None))
    if n + best[0] < 1: return {None: 1} if n else {}
    return {k: v / (n + best[0]) for k, v in ((None, n), (best[1], best[0])) if v}
NYP = 'Penn Station'; order = sorted(boards); route = {(a, b): ways(a, b) for i, a in enumerate(order) for b in order[i + 1:]}; route = {p: w for p, w in route.items() if w}
# Each pair holds as many trips one way as the other, so a station's trips both ways are twice its boardings.
pairs = fit({n: 2 * v for n, v in boards.items()}, route, lambda a, b: boards[a] * boards[b] * math.exp(-apart(a, b) / 40000) * (route[a, b].get(None, 0) + .1 * (None not in route[a, b])),   # few people change trains, apart from
            [(lambda a, b: NYP in (a, b) and {line_of[a], line_of[b]} & {'MLBC', 'PVL', 'PJ', 'PV'}, (whole - boards[Q]) / sum(boards.values()))])   # those from the lines that end in Hoboken: the published number changing at Secaucus
hub = njt['manhattan_by_hour_fall_2024']['rows']; crossing = sum(sum(r['riders']) for r in hub); more = crossing / sum(n for p, n in pairs.items() if NYP in p); print(f'NJ Transit: {crossing:,} riders counted at the tunnels, {more:.2f} times the tickets')
kinds = {**njt['line_by_day_type_oct_dec_2024'], **{line: dict(zip(DAYS, (sum(v[0] for v in some.values()), *[sum(v[1] for v in some.values())] * 2))) for line, (_, some) in WEST.items()}}; END = {NYP, 'Hoboken', 'Newark Penn Station', Q}
def quieter(a, b, day): line = kinds[line_of[a] if a not in END else line_of[b] if b not in END else 'NEC']; return line[day] / line['weekday']
MIDTOWN, counted = {'NJ2', 'NJ3', 'NJ7', 'NJ8'}, {}   # (Midtown Direct or not, way) -> riders per train by hour, smoothed a little over the hours beside it
for midtown in (True, False):
    for way in ('Inbound', 'Outbound'):
        mine = [r for r in hub if r['direction'] == way and (r['line'] == 'Midtown Direct') == midtown]; riders, runs = ([sum(r[f][h] for r in mine) for h in range(24)] for f in ('riders', 'trains')); mean = sum(riders) / sum(runs)
        near = lambda v, h: v[h] + .15 * (v[h - 1] + v[(h + 1) % 24]); counted[midtown, way == 'Outbound'] = [(near(riders, h) + mean * .3) / (near(runs, h) + .3) for h in range(24)]
group = collections.defaultdict(list)
for t in heavy:
    t.at_city = t.hour(NYP if NYP in t.calls else 'Hoboken' if 'Hoboken' in t.calls else 'Newark Penn Station'); t.room = 1100   # a nine-car double-deck train holds about this many
    if t.day == 'weekday':
        full = counted[t.route in MIDTOWN, t.way]; t.weight = full[t.at_city] / (sum(full) / 24)
        if NYP in t.calls: group[t.route in MIDTOWN, t.way, t.at_city].append(t)
def as_counted():
    """Bring each hour's trains at the tunnels closer to what was counted there. Trains with few stops would otherwise come out too empty."""
    for (midtown, way, h), some in group.items():
        now = sum(t.load[-1 if way == 0 else 0] * t.share for t in some) / sum(t.share for t in some)
        for t in some: t.weight *= min(2, max(.5, counted[midtown, way][h] / max(now, 1))) ** .8
on = {day: {p: ways(*p, day) for p in route} for day in DAYS}
legs = {day: collections.Counter() for day in DAYS}
for (a, b), n in pairs.items():
    n = n / 2 * (more if NYP in (a, b) else 1)   # one way
    for day in DAYS:
        for h, share in on[day][a, b].items():
            for x, y in ((a, b), (b, a)):
                for leg in ([(x, y)] if h is None else [(x, h), (h, y)]): legs[day][leg] += n * share * quieter(a, b, day)
for i, day in enumerate(DAYS): lost = fill({p: n * PER_WEEK[i] for p, n in legs[day].items()}, [t for t in heavy if t.day == day], as_counted if day == 'weekday' else None); print(f'{day}: {sum(legs[day].values()):,.0f} rides, {lost / PER_WEEK[i]:.0f} without a train')
print('changing at Secaucus:', round(sum(n for p, n in legs['weekday'].items() if p[0] == Q)), 'board there,', whole, 'published')

# ---- light rail
CARS = {'8th Street': '', 'Warren Street/NJIT': 'Warren Street', 'NJPAC/Center Street': 'NJPAC-Centre Street', 'Park Avenue': 'Park Avenue Newark', 'Broad Street': 'Newark Broad Street', 'Newark Penn': 'Newark Penn Station', 'Hoboken Terminal': 'Hoboken', 'Martin Luther King Drive': 'MLK Drive', '9th Street-Congress Street': '9th Street'}; tram = {}
rush = [sum(r['riders'][h] for r in hub) / crossing for h in range(24)]
for code, line in (('NJ4', 'Hudson-Bergen Light Rail'), ('NJ13', 'Newark Light Rail')):
    among = [t for t in trains if t.route == code]; own = njt['light_rail_station_weekday_2024']['rows'][line]; total = njt['light_rail_average_day_fy2025'][line]; k = total['weekday'] / sum(own.values()); own = {CARS.get(n) or n: v * k for n, v in own.items()}; tram[code] = own
    print(line, 'without a match:', set(own) ^ {n for t in among for n in t.calls}); often = collections.Counter(q for t in among if t.day == 'weekday' for q in {tuple(sorted((a, b))) for i, a in enumerate(t.calls) for b in t.calls[i + 1:] if a != b}); served = {q for q, n in often.items() if n >= 40 and q[0] in own and q[1] in own}   # not the odd early train with its own route
    pairs = fit({n: 2 * v for n, v in own.items()}, served, lambda a, b: own[a] * own[b] * apart(a, b) * math.exp(-apart(a, b) / 2500))
    middle = lambda t: t.times[len(t.times) // 2] // 3600 % 24; run = collections.Counter()
    for t in among: run[middle(t)] += t.share * (t.day == 'weekday')
    for t in among:
        if t.day == 'weekday': t.weight = .5 + .5 * rush[middle(t)] * sum(run.values()) / run[middle(t)]   # half spread evenly, half by the hours of the trains into Manhattan: a guess
    for i, day in enumerate(DAYS): fill({q: n / 2 * PER_WEEK[i] * total[day] / total['weekday'] for (a, b), n in pairs.items() for q in ((a, b), (b, a))}, [t for t in among if t.day == day])

seen = set()
for s in rail['stations']:
    code = next((c for c in tram if s[6] == [c]), None); name = 'Middletown, New York' if s[1] == 'Middletown' and s[6] == ['NJ6'] else s[1]; v = tram[code].get(name) if code else boards.get(name) if s[0].startswith('NJ') else None
    if v is None or (code, name) in seen: continue
    seen.add((code, name)); stations[s[0]] = {'day': int(round(v, -2 if v > 1000 else -1)) or 10, **({'tram': 1} if code else {'mnr': 1} if name in west else {})}

# ---- write: the average for each stretch and hour. Trains to the Meadowlands only run for events, so they get none.
sums = collections.defaultdict(lambda: [[[0, 0] for _ in range(24)] for _ in DAYS])
for t in trains:
    if t.route == 'NJ9': continue
    for i in range(len(t.stops) - 1): c = sums[t.route, t.way, t.stops[i], t.stops[i + 1]][DAYS.index(t.day)][t.times[i] // 3600 % 24]; c[0] += t.load[t.at + i] * t.share; c[1] += t.share
ids = [s[0] for s in rail['stations']]; loads = [[r, w, ids[a], ids[b], *([round(x / n) if n else 0 for x, n in day] for day in v)] for (r, w, a, b), v in sums.items()]
data = json.load(open(out)); mine = lambda r: r[:2] in ('NJ', 'AM'); data['loads'] = [v for v in data['loads'] if not mine(v[0])] + loads; data['seats'] = {r: round(ROOM[v['name']]) for r, v in rail['routes'].items() if r[:2] == 'AM' and v['name'] in ROOM}; data['stations'] = {**{k: v for k, v in data['stations'].items() if not mine(k)}, **stations}
json.dump(data, open(out, 'w'), separators=(',', ':')); print(f'{len(loads)} stretches, {len(stations)} stations, {len(open(out).read()) // 1024} KB')

# ---- checks against the counts at the tunnels
def crossings(route, near):
    for way in (0, 1):
        n = [0] * 24; k = [0] * 24
        for t in trains:
            if t.day != 'weekday' or t.way != way or not route(t): continue
            here = [i for i in range(len(t.calls) - 1) if near(t.calls[i], t.calls[i + 1])]
            if here: h = t.hour(NYP); n[h] += t.load[here[0]] * t.share; k[h] += t.share
        print('  way', way, f'{sum(n):,.0f} riders on {sum(k):.0f} trains:', [round(x / y) if y else 0 for x, y in zip(n, k)])
heavy_set = set(heavy); print('NJ Transit into Penn Station, Northeast Corridor and Coast (counted 55,210 in, 51,849 out)'); crossings(lambda t: t in heavy_set and t.route not in MIDTOWN, lambda a, b: NYP in (a, b))
print('Midtown Direct (30,004 in, 25,710 out)'); crossings(lambda t: t in heavy_set and t.route in MIDTOWN, lambda a, b: NYP in (a, b))
print('Amtrak north (2,729 in, 2,590 out)'); crossings(lambda t: t.route[:2] == 'AM' and 'Yonkers' in t.calls or 'Croton-Harmon' in t.calls, lambda a, b: 'New York' in (a, b))
print('Amtrak Hudson tunnels (13,038 in, 13,607 out)'); crossings(lambda t: t.route[:2] == 'AM', lambda a, b: {a, b} & {'New York'} and {a, b} & {'Newark', 'Philadelphia', 'Metropark', 'Newark-EWR', 'Trenton'})
print('Amtrak Queens (6,018 in, 6,165 out)'); crossings(lambda t: t.route[:2] == 'AM', lambda a, b: {a, b} & {'New York'} and {a, b} & {'Stamford', 'New Rochelle', 'New Haven', 'Bridgeport'})
full = {}
for r, w, a, b, *v in loads: full[rail['routes'][r]['name']] = max(full.get(rail['routes'][r]['name'], (0,)), (max(v[0]), names[ids.index(a)], names[ids.index(b)], v[0].index(max(v[0]))))
print('fullest:', full)
