"""Turns the addresses in tax records into ones people would write, without apartment numbers."""
import re

ORDINAL = lambda n: f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
SIDES = {'N': 'North', 'S': 'South', 'E': 'East', 'W': 'West'}
KINDS = {'AVE': 'Avenue', 'AV': 'Avenue', 'ST': 'Street', 'PL': 'Place', 'RD': 'Road', 'BL': 'Boulevard', 'BLVD': 'Boulevard', 'DR': 'Drive', 'LN': 'Lane', 'LA': 'Lane', 'CT': 'Court', 'CIR': 'Circle', 'TER': 'Terrace', 'TERR': 'Terrace', 'TR': 'Trail', 'TRL': 'Trail',
         'PKWY': 'Parkway', 'PKY': 'Parkway', 'HWY': 'Highway', 'TPKE': 'Turnpike', 'TPK': 'Turnpike', 'SQ': 'Square', 'PLZ': 'Plaza', 'XING': 'Crossing', 'EXT': 'Extension', 'HTS': 'Heights', 'RDG': 'Ridge', 'CRES': 'Crescent', 'LNDG': 'Landing', 'WY': 'Way'}
UNIT = re.compile(r'\s*(?:#|\b(?:APT|APARTMENT|UNIT|UNITS|STE|SUITE|BLDG|BUILDING|SEC|SECTION|FL|FLOOR|PH|REAR|LOT|PARCEL|CONDO)\b|\bUN?-?\d|\bUN [A-Z\d]|\bUN[A-Z]$).*$')
LAST = re.compile(r'^(\D.*?) 0*(\d+)(?:-\d+)?[A-Z]?$')       # Greenwich writes BYRAM SHORE ROAD 0018
FIRST = re.compile(r'^0*(\d+)(?:-(\d+))?(?:-?[A-Z](?= ))?(?: \d/\d)? +(.+)$')


def word(w, i, n):
    if w.isdigit(): return ORDINAL(int(w)) if len(w) < 4 else w
    if re.fullmatch(r'\d+(ST|ND|RD|TH)', w): return w.lower()
    if w == 'BLVD': return 'Boulevard'
    if i == 0: return SIDES.get(w, 'St.' if w == 'ST' and n > 2 else 'Mount' if w == 'MT' else w.title()) if n > 1 else w.title()
    if w in ('SO', 'NO') and i == n - 1: return SIDES[w[0]]
    if w in SIDES or w in ('NE', 'NW', 'SE', 'SW'): return w
    if w in KINDS and (w not in ('LA', 'TR') or i == n - 1): return KINDS[w]
    if w in ('OF', 'THE', 'AND'): return w.lower()
    return 'Mc' + w[2:].title() if w.startswith('MC') and len(w) > 4 else re.sub(r"[A-Z]+(?:'S\b)?", lambda m: m[0].capitalize(), w)


def tidy(text):
    """(number, street) for 463 WEST 150 STREET; the number is None where the record has none. Queens numbers such as 107-12 are kept, and other ranges lose their second half."""
    text = UNIT.sub('', re.sub(r'[.,]', '', (text or '').upper())).strip(); n = None
    if m := FIRST.match(text): n, rest = (f'{m[1]}-{m[2]}' if m[2] and len(m[2]) == 2 and int(m[1]) < 256 and int(m[2]) < int(m[1]) else m[1]), m[3]
    elif m := LAST.match(text): rest, n = m[1], m[2]
    else: rest = text
    words = re.sub(r'[^A-Z0-9\' /&-]', '', rest).split()
    if not words or not re.search('[A-Z]', rest): return None
    return None if n is None or int(n.split('-')[0]) == 0 else n, ' '.join(word(w, i, len(words)) for i, w in enumerate(words))
