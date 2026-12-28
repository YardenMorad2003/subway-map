"""What is on a sign, from the city's description of it. Used by pack.py.

A face is a letter for its make and its lines, with | between them; site/js/sign-faces.js draws each make:
    g h o   a street's name: green, brown (historic district), large and green over the road
    P B S X no parking, street cleaning, no standing, no stopping;  M a meter, C a meter for trucks (hours first);  L loading, T taxis, A authorised cars, O other rules
    u       a bus stop with its routes
    =       a traffic sign by its name in SYMBOLS;  t black words on white, w black words on a yellow diamond
"""
import re

# --- names of streets
SHORT = {'STREET': 'St', 'AVENUE': 'Av', 'AV': 'Av', 'AVE': 'Av', 'ROAD': 'Rd', 'BOULEVARD': 'Blvd', 'PLACE': 'Pl', 'PARKWAY': 'Pkwy', 'DRIVE': 'Dr', 'EXPRESSWAY': 'Expwy', 'EXPWY': 'Expwy', 'EXPY': 'Expwy', 'TURNPIKE': 'Tpke', 'TPK': 'Tpke', 'HIGHWAY': 'Hwy', 'LANE': 'La', 'LN': 'La', 'COURT': 'Ct', 'TERRACE': 'Terr', 'SQUARE': 'Sq'}
ENDS = {'NORTH', 'SOUTH', 'EAST', 'WEST', 'N', 'S', 'E', 'W', 'EXTENSION', 'EXT'}
PLAIN = {'STREET': 'ST', 'AVENUE': 'AV', 'AVE': 'AV', 'ROAD': 'RD', 'BOULEVARD': 'BLVD', 'PLACE': 'PL', 'PARKWAY': 'PKWY', 'DRIVE': 'DR', 'EAST': 'E', 'WEST': 'W', 'NORTH': 'N', 'SOUTH': 'S', 'EXPRESSWAY': 'EXPY', 'EXPWY': 'EXPY', 'TURNPIKE': 'TPKE', 'TPK': 'TPKE', 'HIGHWAY': 'HWY', 'LANE': 'LN', 'LA': 'LN', 'COURT': 'CT', 'TERRACE': 'TER', 'TERR': 'TER', 'FT': 'FORT', 'SQUARE': 'SQ', 'EXTENSION': 'EXT', 'SAINT': 'ST', 'BRDWAY': 'BROADWAY'}


def plain(s):
    """A street's name in one spelling, to find it in another list."""
    s = re.sub(r'\([^)]*\)?', ' ', (s or '').upper()); s = re.sub(r"'", '', s); s = re.sub(r'(\d)(ST|ND|RD|TH)\b', r'\1', re.sub(r'[^A-Z0-9 ]', ' ', s)); return ' '.join(PLAIN.get(w, w) for w in s.split())


def cased(w):
    if re.fullmatch(r"\d+\w*|[NSEW]|FDR|JFK|II|III|JR|[A-Z]", w): return {'JR': 'Jr'}.get(w, w)
    if w.startswith('MC') and len(w) > 4: return 'Mc' + w[2:].capitalize()
    return re.sub(r"[A-Z]+(?:'S\b)?", lambda m: m[0].capitalize(), w)


def name(s):
    """EAST   48 STREET as it stands on the sign: E 48 St."""
    w = re.sub(r'\([^)]*\)?', ' ', s.upper()).replace('.', '').split(); n = len(w); last = n - 1
    while last > 0 and w[last] in ENDS: last -= 1
    out = []
    for i, v in enumerate(w):
        if i == 0 and n > 2 and v in ('EAST', 'WEST', 'NORTH', 'SOUTH') and w[1][0].isdigit(): out.append(v[0])
        elif i > 0 and i == last and v in SHORT: out.append(SHORT[v])
        elif i == 0 and v in ('AVE', 'AV', 'AVENUE') and n == 2: out.append('Ave')
        elif i > 0 and v in ('OF', 'THE', 'AND'): out.append(v.lower())
        else: out.append(cased(v))
    return ' '.join(out)


# --- parking
DAYS = 'MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY'
DAY = '|'.join(d.capitalize() for d in DAYS.split('|'))
def clock(s): return re.sub(r'(\d)\s*(AM|PM)', lambda m: m[1] + m[2].lower(), s).replace(' - ', '-')
def words(s):
    s = ' '.join(w if re.match(r'\d', w) or w in ('DOT', 'NYPD', 'FDNY', 'HMP', 'DS', 'US', 'UN', 'NYS', 'NYC', 'MTA') else w.lower() if w in ('OF', 'THE', 'AND', 'TO', 'OR', 'ON', 'IN', 'FOR') else '-'.join(v.capitalize() for v in w.split('-')) for w in clock(s).split())
    s = re.sub(rf'\b({DAY}) ({DAY})\b(?! (?:{DAY}))', r'\1 & \2', s); return re.sub(r'\b(JAN|FEB|MAR|APR|JUN|JUL|AUG|SEP|SEPT|OCT|NOV|DEC)\b', lambda m: m[0].capitalize(), s)


def parking(s):
    """The face of a parking sign, or None for one that is not worth drawing. Which way its arrow points is a matter for each sign."""
    s = re.sub(r'\b(?:STAR|TRUCK|CAR|CROSS|TAXI HAILING|HAND TRUCK|NLZ|FHV|HANDICAP|WHEELCHAIR|HOTEL|MOTORCYCLE) \(SYMBOLS?\)', ' ', s.upper()); s = re.sub(r'\((?:[^()]*\b(?:SUPERSEDE|SYMBOL|SIGN|REVISED|USE|REPLACE|SINGLE ARROW|TEXT)[^()]*)\)?', lambda m: ' {BROOM} ' if 'BROOM' in m[0] else ' {MOON} ' if 'MOON' in m[0] else ' ', s)
    s = re.sub(r'<?-{1,}>|<-{1,}>?|W/ ?SINGLE ARROW.*|SUPERSEDE.*|MOON & STARS|SYMBOLS?\b', ' ', s); s = re.sub(r'\bTO BE USED.*|\bREVISED.*', '', s); s = ' '.join(re.sub(r'[()]', ' ', s).split())
    s = re.sub(r'(?:W/ ACCESS ?- ?A ?- ?RIDE SYMBO|\bSUPER|\bSYPER|\bHARD ?HAT|\bTEMPORARY CONS|\bSEE SP|\bSINGLE ARROW|\bXYY|\bD/S DECAL|\bDELIVERY DECAL).*', '', s).strip(' /-&')   # notes to the sign makers
    if not s or re.search(r'PAY-BY-CELL|METERS ARE NOT|LOCATOR|DESCRIPTION NOT|APPROVAL|RIDER$', s): return None
    broom = '{BROOM}' in s; moon = '{MOON}' in s; s = ' '.join(s.replace('{BROOM}', '').replace('{MOON}', '').split())
    def rules(t):
        """Days and hours as lines: at most three."""
        t = re.sub(r'^\s*W?/|\+.*', '', t).replace('NOON', '12PM').replace('MIDNIGHT', '12AM'); two = re.findall(rf'((?:{DAYS})(?: ?-? ?(?:{DAYS}))*) (\d+(?::\d+)?[AP]M-\d+(?::\d+)?[AP]M)', t)
        if len(two) > 1: return [f'{words(re.sub(" - |-", "-", re.sub("([A-Z]{3})[A-Z]+", r"\1", d)))} {clock(h)}' for d, h in two][:3]
        hours = re.findall(r'\d+(?::\d+)?(?: ?[AP]M)? ?- ?\d+(?::\d+)? ?[AP]M', t); rest = t
        for h in hours: rest = rest.replace(h, ' ')
        rest = ' '.join(rest.split()); first = re.sub(r'\s*-\s*', ' - ', words(rest)).replace('Access - A - Ride', 'Access-A-Ride') if rest else ''; first = re.sub(r'\b(Including|Except) (.+)', r'|\1 \2', first).strip('| '); parts = [' '.join(p.split()) for p in first.split('|') if p.strip()]; h = [clock(' '.join(hours).replace(' - ', '-'))] if hours else []
        return parts[:1] + h + parts[1:] if parts and not re.match('Except|Including', parts[0]) else h + parts
    m = re.match(r'(\d+) ?(?:HMP|HOUR METERED PARKING|HR METERED PARKING)\b(.*)', s)
    if m:
        t = m[2]; c = 'COMMERCIAL' in t; t = re.sub(r'COMMERCIAL VEHICLES? ONLY|COMMERCIAL VEHICLES?|OTHERS? NO \w+', ' ', t); return '|'.join([('C' if c else 'M') + m[1], *rules(t)][:4])
    if broom: return '|'.join(['B', *rules(s.replace('NO PARKING', ''))][:4])
    if 'ROUTE' in s: return None
    for k, v in (('NO PARKING', 'P'), ('NO STANDING', 'S'), ('NO STOPPING', 'X')):
        if s.startswith(k): return '|'.join([v, *(rules(s[len(k):]) or ['Anytime'])][:4])
    if 'BUS' in s: return None
    if 'TAXI' in s and 'STAND' in s: return 'T|Taxi|Stand'
    if s.startswith('AVO') or 'AUTHORIZED VEH' in s: return '|'.join(['A', *rules(re.sub(r'^AVO|AUTHORIZED VEHICLES? ONLY', '', s))][:4])
    if 'LOADING' in s: t = re.split(r'LOADING(?: ONLY| ZONE)*', s, maxsplit=1); return '|'.join(['L', words((t[0].strip() + ' LOADING ONLY').strip()), *rules(re.sub(r'OTHERS? NO .*', '', t[1]))][:4])
    if len(s) < 60: return '|'.join(['O', *rules(s)][:4])


# --- traffic. After each name come the codes of the city's list; the sizes are in sign-faces.js.
SYMBOLS = {
    'stop': 'R1-1 R1-1A R1-1B SR-1263', 'allway': 'SR-731', 'oneway': 'R6-1', 'onewayR': 'R6-2R', 'onewayL': 'R6-2L', 'enter': 'R5-1 R5-1A SR-1823', 'yield': 'R1-2', 'stopahead': 'W3-1 W3-1A', 'signalahead': 'W3-3 W3-3A',
    '15mph': 'W13-1 W13-1-15', '20mph': 'W13-1-20', 'speed25': 'SR-2191 SR-2166 SR-2190A', 'speed30': 'SR-2148', 'speed35': 'SR-2149', 'speed20': 'SR-2736 SI-1327G', 'slow15': 'SR-2288', 'slow20': 'SR-2289 SR-2181 SR-2057', 'endslow': 'SR-2081',
    'school': 'W9-1 S1-1', 'schoolbar': 'SW-753', 'schoolhere': 'SW-577', 'dead': 'W14-4', 'noleft': 'R3-2 SR-652 SR-1906 SR-432', 'noright': 'R3-1 SR-1907', 'nou': 'R3-4', 'noleftu': 'SR-1711 SR-1712',
    'allright': 'R3-9R SR-1835', 'allleft': 'R3-9L', 'keepright': 'R4-6R R4-7R R4-8R', 'twoway': 'W6-3', 'walkers': 'SW-121 SW-681', 'play': 'W9-4', 'notruck': 'SR-511 SR-493 R5-2 SR-578', 'truckroute': 'SI-184G SI-185G',
    'camera': 'SR-2714 SR-2715', 'curveR': 'W1-2R W1-1R W1-4R', 'curveL': 'W1-2L W1-1L W1-4L', 'chevronR': 'SW-112R', 'chevronL': 'SW-112L', 'arrows': 'W1-7', 'arrowR': 'W1-6R', 'arrowL': 'W1-6L', 'stripesR': 'W14-7R', 'stripesL': 'W14-7L',
    'red': 'SW-931', 'fulllane': 'SR-2775', 'bikeroute': 'SI-329G SI-986G SI-985G SI-729G SR-1756', 'buslane': 'SR-1959 SR-1958 SR-1953 SR-2013', 'nowalk': 'SR-437 SR-436',
}
CODES = {c: '=' + k for k, v in SYMBOLS.items() for c in v.split()}
CODES |= {'SW-780': 'w|SPEED|BUMP', 'SW-867': 'w|RAISED|CROSS-|WALK', 'W14-4': 'w|DEAD|END', 'SW-243': 'w|NO|OUTLET', 'SW-834': 'w|END', 'SW-741': 'w|HILL|BLOCKS|VIEW', 'W12-2': 'w|LOW|CLEARANCE', 'SW-328': 'w|HIDDEN|DRIVE', 'W6-4': 'w|TWO WAY|TRAFFIC|AHEAD', 'W5-1': 'w|ROAD|NARROWS',
          'R3-3': 't|NO|TURNS', 'SR-568': 't|NO|TURNS', 'R3-14': 't|KEEP|INTERSECTION|CLEAR', 'R10-6A': 't|STOP|HERE ON|RED', 'R10-6AR': 't|STOP|HERE ON|RED', 'R3-12': 't|STOP|HERE ON|RED|SIGNAL', 'R3-7L': 't|LEFT LANE|MUST|TURN LEFT', 'R3-7R': 't|RIGHT LANE|MUST|TURN RIGHT',
          'SR-49': 't|WAIT FOR|GREEN|LIGHT', 'R5-2A': 't|PASSENGER|CARS|ONLY', 'SR-1259': 't|DELAYED|GREEN', 'SR-1837': 't|DELAYED|GREEN', 'SR-815': 't|LEFT TURN|FROM LEFT|TURN BAY|ONLY', 'SR-319': 't|NO TURNS|FOR TRUCKS', 'SR-54': 't|NO THRU|TRAFFIC', 'SR-26': 't|NO THRU|TRUCK|TRAFFIC', 'SR-2338': "t|DON'T|BLOCK|THE BOX"}
